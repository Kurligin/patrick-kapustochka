"""Разбор загруженных файлов в разделы. Содержимое — данные, на диск ничего не распаковываем."""

import io
import re
import zipfile
from pathlib import PurePosixPath

from app.errors import AppError
from app.models import Section

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_UNPACKED_BYTES = 50 * 1024 * 1024
MAX_ZIP_FILES = 500
MAX_PDF_PAGES = 200
MAX_TEXT_CHARS = 150_000
MAX_SECTION_CHARS = 3000
TEXT_TYPES = {".md", ".txt"}
DOC_TYPES = {".pdf", ".docx", ".pptx", *TEXT_TYPES}
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*$")
NUMBERED = re.compile(r"^\d+(\.\d+)*[.)]?\s+[А-ЯЁA-Z][^.!?;]{2,80}$")


def parse_documents(files: list[tuple[str, bytes]]) -> tuple[str, list[Section]]:
    """Название и разделы всех файлов с общей нумерацией. Название берём у первого файла."""
    texts = [text for name, data in files for text in _texts(name, data)]
    if sum(len(text) for _, text in texts) > MAX_TEXT_CHARS:
        raise AppError("Материалов слишком много: оставьте до 150 тысяч знаков", 413)
    title = ""
    sections: list[Section] = []
    for name, text in texts:
        own_title, found = split_sections(text)
        if not found:
            raise AppError(
                f"В файле «{name}» не нашлось текста. Скан без распознавания не подойдёт"
            )
        title = title or own_title or PurePosixPath(name).stem or "Документ"
        sections += [section.model_copy(update={"file": name}) for section in found]
    for number, section in enumerate(sections, 1):
        section.id = f"s{number}"
    return title[:120], sections


def _texts(filename: str, data: bytes) -> list[tuple[str, str]]:
    """Имя и текст каждого файла: у архива их несколько."""
    if len(data) > MAX_FILE_BYTES:
        raise AppError(f"Файл «{filename}» больше 10 МБ", 413)
    suffix = PurePosixPath(filename.lower()).suffix
    if suffix not in {*DOC_TYPES, ".zip"}:
        raise AppError(
            f"Файл «{filename}» не подходит. Нужны pdf, docx, pptx, md, txt или zip с ними", 415
        )
    try:
        if suffix == ".zip":
            files = [(PurePosixPath(name).name, name, body) for name, body in _unzip(data)]
            return [(short, _to_text(name, body)) for short, name, body in files]
        return [(PurePosixPath(filename.replace("\\", "/")).name, _to_text(filename, data))]
    except AppError:
        raise
    except Exception as error:  # библиотеки разбора бросают что угодно на битых файлах
        detail = f"Не получилось прочитать файл «{filename}»: он повреждён или защищён"
        raise AppError(detail) from error


def _check_zip(archive: zipfile.ZipFile) -> None:
    files = archive.infolist()
    if len(files) > MAX_ZIP_FILES or sum(f.file_size for f in files) > MAX_UNPACKED_BYTES:
        raise AppError("Архив слишком большой после распаковки", 413)


def _zip_name(info: zipfile.ZipInfo) -> str:
    """Архиватор мака пишет имена в UTF-8, но не помечает это, а Windows — в cp866."""
    if info.flag_bits & 0x800:
        return info.filename
    raw = info.filename.encode("cp437")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp866")


def _unzip(data: bytes) -> list[tuple[str, bytes]]:
    result: list[tuple[str, bytes]] = []
    left = MAX_UNPACKED_BYTES
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        _check_zip(archive)
        for info in sorted(archive.infolist(), key=lambda f: f.filename):
            name = _zip_name(info).replace("\\", "/")
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or re.match(r"^[A-Za-z]:", name):
                raise AppError("В архиве недопустимые пути к файлам")
            if path.suffix.lower() not in DOC_TYPES or "__MACOSX" in path.parts:
                continue
            with archive.open(info) as file:
                body = file.read(left + 1)
            left -= len(body)
            if left < 0:
                raise AppError("Архив слишком большой после распаковки", 413)
            result.append((name, body))
    if not result:
        raise AppError("В архиве нет файлов pdf, docx, pptx, md или txt")
    return result


def _to_text(filename: str, data: bytes) -> str:
    """Любой формат приводим к тексту, где заголовки отмечены решёткой."""
    suffix = PurePosixPath(filename.lower()).suffix
    if suffix in TEXT_TYPES:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1251")
        return text if suffix == ".md" else _mark_numbered(text)
    if suffix == ".pdf":
        return _pdf(data)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:  # docx и pptx внутри тоже zip
        _check_zip(archive)
    return _docx(data) if suffix == ".docx" else _pptx(data)


def _mark_numbered(text: str) -> str:
    """«1. Общие положения» — заголовок, только если дальше идёт текст, а не следующий пункт."""
    lines = [line.strip() for line in text.splitlines()]
    marked: list[str] = []
    for index, line in enumerate(lines):
        below = next((other for other in lines[index + 1 :] if other), "")
        heading = NUMBERED.match(line) and below and not NUMBERED.match(below)
        after_item = any(NUMBERED.match(other) for other in lines[index - 1 : index] if index)
        marked.append(f"## {line}" if heading and not after_item else line)
    return "\n".join(marked)


def _pdf(data: bytes) -> str:
    from pypdf import PdfReader

    pages = PdfReader(io.BytesIO(data)).pages
    if len(pages) > MAX_PDF_PAGES:
        raise AppError(f"В файле больше {MAX_PDF_PAGES} страниц", 413)
    return _mark_numbered("\n".join(page.extract_text() for page in pages))


def _table(rows: list[list[str]]) -> str:
    return "\n".join(" — ".join(cell.strip() for cell in row if cell.strip()) for row in rows)


def _docx(data: bytes) -> str:
    from docx import Document
    from docx.table import Table

    parts: list[str] = []
    for block in Document(io.BytesIO(data)).iter_inner_content():
        if isinstance(block, Table):
            parts.append(_table([[cell.text for cell in row.cells] for row in block.rows]))
            continue
        text = block.text.strip()
        style = (block.style.name or "").lower() if block.style else ""
        if text and style in {"title", "название"}:
            parts.append(f"# {text}")
        elif text and style.startswith(("heading", "заголовок")):
            parts.append(f"## {text}")
        elif text:
            parts.append(text)
    return "\n".join(parts)


def _pptx(data: bytes) -> str:
    from pptx import Presentation

    parts: list[str] = []
    for number, slide in enumerate(Presentation(io.BytesIO(data)).slides, 1):
        title = slide.shapes.title
        heading = title.text_frame.text if title is not None else ""
        parts.append(f"## {' '.join(heading.split()) or f'Слайд {number}'}")
        for shape in slide.shapes:
            if shape.has_text_frame and (title is None or shape.shape_id != title.shape_id):
                parts.append(shape.text_frame.text)
            elif getattr(shape, "has_table", False):
                parts.append(_table([[c.text for c in row.cells] for row in shape.table.rows]))
    return "\n".join(parts)


def split_sections(text: str) -> tuple[str, list[Section]]:
    title = ""
    found: list[tuple[str, list[str]]] = [("Введение", [])]
    for line in text.splitlines():
        heading = HEADING.match(line.strip())
        if not heading:
            found[-1][1].append(line)
            continue
        name = heading.group(2).strip()
        if heading.group(1) == "#" and not title:
            title = name
        elif len(found) > 1 and not "".join(found[-1][1]).strip():
            found[-1] = (f"{found[-1][0]}. {name}", [])  # заголовок без текста: общий для вложенных
        else:
            found.append((name, []))
    sections: list[Section] = []
    for name, lines in found:
        for number, chunk in enumerate(_chunks("\n".join(lines))):
            suffix = f" ({number + 1})" if number else ""
            sections.append(
                Section(id=f"s{len(sections) + 1}", title=f"{name[:120]}{suffix}", text=chunk)
            )
    return title, sections


def _chunks(text: str) -> list[str]:
    """Длинный раздел режем по абзацам, а сплошной текст — по предложениям."""
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) <= MAX_SECTION_CHARS:
        return [text] if text else []
    chunks = [""]
    for part in re.split(r"(?<=\n)|(?<=[.!?])(?= )", text):
        for start in range(0, len(part), MAX_SECTION_CHARS):
            piece = part[start : start + MAX_SECTION_CHARS]
            if len(chunks[-1]) + len(piece) > MAX_SECTION_CHARS:
                chunks.append("")
            chunks[-1] += piece
    return [chunk.strip() for chunk in chunks if chunk.strip()]
