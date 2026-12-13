"""Read text only, never render a document or follow a reference."""

import logging
import math
import re
from collections import Counter, defaultdict
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fastapi import HTTPException
from pydantic import BaseModel, Field

logging.getLogger("pypdf").setLevel(logging.CRITICAL)
MAX_BYTES = 16 * 1024**2


class Part(BaseModel):
    id: int = Field(gt=0)
    label: str = Field(max_length=100)
    text: str = Field(min_length=1, max_length=1600)


class Source(BaseModel):
    name: str = Field(min_length=1, max_length=220)
    parts: list[Part] = Field(min_length=1, max_length=1400)
    warning: str = ""


def pages(ext, data):
    buf = BytesIO(data)
    if ext in (".md", ".markdown", ".txt"):
        text = data.decode("utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
        if re.search(r"[\x00-\x08\x0e-\x1f]", text):
            raise ValueError()
        yield "Текст", text
    elif ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(buf)
        if reader.is_encrypted:
            raise HTTPException(422, "PDF защищён паролем. Сохраните открытую копию.")
        for n, page in enumerate(reader.pages):
            yield f"Стр. {n + 1}", page.extract_text()
    elif ext in (".docx", ".pptx"):
        with ZipFile(buf) as z:
            if sum(i.file_size for i in z.infolist()) > 64 * 1024**2:
                raise HTTPException(422, "Слишком большой объём после распаковки.")
        if ext == ".docx":
            from docx import Document

            yield (
                "Документ",
                "\n".join(
                    block.text if hasattr(block, "text") else grid(block)
                    for block in Document(buf).iter_inner_content()
                ),
            )
        else:
            from pptx import Presentation

            def shapes(group):
                for shape in group.shapes:
                    if hasattr(shape, "shapes"):
                        yield from shapes(shape)
                    if shape.has_text_frame:
                        yield shape.text
                    if shape.has_table:
                        yield grid(shape.table)

            for i, slide in enumerate(Presentation(buf).slides):
                yield f"Слайд {i + 1}", "\n".join(shapes(slide))
    else:
        raise HTTPException(422, "Поддерживаются только PDF, DOCX, PPTX, TXT и Markdown.")


def grid(table):
    return "\n".join(" | ".join(c.text for c in r.cells) for r in table.rows)


def extract(name, data):
    if len(data) > MAX_BYTES:
        raise HTTPException(422, "Максимум 16 МБ на файл.")
    parts = []
    blank = 0
    total = 0
    try:
        for label, content in pages(Path(name).suffix.lower(), data):
            text = re.sub("[ \t]+", " ", content.replace("\r", "")).strip()
            if not text or not any(c.isalnum() for c in text):
                blank += 1
                continue
            total += len(text)
            if total > 1_000_000:
                raise HTTPException(422, "Разделите источник: максимум миллион символов.")
            while text:
                end = len(text)
                if end > 1300:
                    end = next(
                        (
                            k + 1
                            for delim in ("\n", ". ", " ")
                            if (k := text.rfind(delim, 720, 1300)) != -1
                        ),
                        1300,
                    )
                n = len(parts) + 1
                parts.append(dict(id=n, label=f"{label} · §{n}", text=text[:end].strip()))
                text = text[end:].lstrip()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            422, "Не удалось извлечь текст. Проверьте формат, целостность и кодировку UTF-8."
        ) from None
    if not parts:
        raise HTTPException(422, "Нет читаемого текста. Для скана сначала выполните OCR.")
    if len(parts) > 1400:
        raise HTTPException(422, "Слишком много фрагментов, разделите документ.")
    return dict(
        name=Path(name).name[:220],
        parts=parts,
        warning=f"Без текста: {blank} стр. или слайдов" if blank else "",
    )


def terms(text):
    return [
        t[:6]
        for t in re.findall(r"\w+", text.lower().replace("ё", "е"))
        if len(t) > 2 or t.isdigit()
    ]


@lru_cache(maxsize=6)
def index(pairs):
    postings = defaultdict(list)
    for i, text in pairs:
        words = terms(text)
        for t, n in Counter(words).items():
            postings[t].append((i, n, len(words)))
    return postings


def search(docs, q, pins, limit):
    """BM25 + author references + interleaved coverage across the source set."""
    rows = {p["id"]: {**p, "source": d["name"]} for d in docs for p in d["parts"]}
    db = index(tuple((k, v["text"]) for k, v in rows.items()))
    scores = Counter()
    for t in set(terms(q)):
        matches = db.get(t, [])
        for k, f, length in matches:
            scores[k] += (
                math.log((len(rows) + 1) / (len(matches) + 0.5))
                * 2.2
                * f
                / (f + 1.2 * (0.25 + 0.75 * length / 160))
            )
    order = [k for k, _ in scores.most_common()]
    coverage = []
    for level in range(10):
        for d in docs:
            ps = d["parts"]
            i = [0, -1, len(ps) // 2][level] if level < 3 else int((level - 2) * len(ps) / 8)
            coverage.append(ps[i]["id"])
    result = []
    for i in dict.fromkeys([*pins[:2], *order[:3], *coverage, *order, *rows]):
        p = rows.get(i)
        if p and len(p["text"]) <= limit:
            result.append(p)
            limit -= len(p["text"]) + 80
            if len(result) >= 40:
                break
    return result
