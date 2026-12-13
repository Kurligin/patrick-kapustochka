import io
import zipfile
from pathlib import Path

import pytest
from docx import Document
from pptx import Presentation

from app import documents
from app.conflicts import amount_phrase, amounts, numeric_conflicts, with_amount
from app.documents import parse_documents
from app.errors import AppError
from app.quotes import find_quote

DEMO = Path(__file__).parent.parent / "demo" / "onboarding.md"


def parse_document(name: str, data: bytes):
    return parse_documents([(name, data)])


def zipped(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, body in files.items():
            archive.writestr(name, body)
    return buffer.getvalue()


def test_markdown_sections():
    title, sections = parse_document("onboarding.md", DEMO.read_bytes())
    assert title == "Первые дни в «Северном складе»"
    assert [s.title for s in sections][:3] == ["Введение", "Первый день", "Доступы и безопасность"]
    assert len({s.id for s in sections}) == len(sections) == 8


def test_docx_and_pptx_in_zip():
    word, slides = Document(), Presentation()
    word.add_heading("Отпуск", 1)
    word.add_paragraph("Заявление подают заранее.")
    table = word.add_table(1, 2)
    table.cell(0, 0).text, table.cell(0, 1).text = "Срок", "14 дней"
    slide = slides.slides.add_slide(slides.slide_layouts[1])
    slide.shapes.title.text, slide.placeholders[1].text = "Пропуск", "Нужен паспорт."
    files = {}
    for name, document in (("a.docx", word), ("b.pptx", slides)):
        buffer = io.BytesIO()
        document.save(buffer)
        files[name] = buffer.getvalue()
    _, sections = parse_document("all.zip", zipped({**files, "skip.exe": b"MZ"}))
    assert [(s.title, s.text) for s in sections] == [
        ("Отпуск", "Заявление подают заранее.\nСрок — 14 дней"),
        ("Пропуск", "Нужен паспорт."),
    ]


def test_several_files_share_numbering_and_keep_names():
    archive = zipped({"папка/b.md": "## Пропуск\nНужен паспорт.".encode()})
    files = [("a.md", "# Курс\n## Отпуск\nЗаранее.".encode()), ("all.zip", archive)]
    title, sections = parse_documents(files)
    assert title == "Курс"
    assert [(s.id, s.title, s.file) for s in sections] == [
        ("s1", "Отпуск", "a.md"),
        ("s2", "Пропуск", "b.md"),
    ]


def test_empty_file_among_several_is_named():
    with pytest.raises(AppError, match="пустой.md"):
        parse_documents([("a.md", b"## A\ntext"), ("пустой.md", b" ")])


def test_txt_cp1251_and_numbered_headings():
    text = "1. Отпуск\nЗаявление подают заранее.\n2. Пропуск\nНужен паспорт."
    _, sections = parse_document("правила.txt", text.encode("cp1251"))
    assert [s.title for s in sections] == ["1. Отпуск", "2. Пропуск"]


def test_long_text_is_split_without_loss():
    text = "Это предложение повторяется много раз. " * 300
    _, sections = parse_document("a.txt", text.encode())
    assert all(len(s.text) <= documents.MAX_SECTION_CHARS for s in sections)
    assert "".join("".join(s.text.split()) for s in sections) == "".join(text.split())


@pytest.mark.parametrize("name", ["../evil.md", "/etc/evil.md", "a/../../evil.md", "C:\\evil.md"])
def test_zip_path_escape_is_rejected(name):
    with pytest.raises(AppError, match="пути"):
        parse_document("a.zip", zipped({name: b"text"}))


@pytest.mark.parametrize("name", ["a.zip", "a.docx", "a.pptx"])
def test_zip_bomb_is_rejected(name, monkeypatch):
    monkeypatch.setattr(documents, "MAX_UNPACKED_BYTES", 1000)
    with pytest.raises(AppError, match="большой"):
        parse_document(name, zipped({"a.md": b"0" * 5000}))


@pytest.mark.parametrize(
    ("name", "data"),
    [("a.exe", b"MZ"), ("a.pdf", b"broken"), ("a.docx", b"broken"), ("a.md", b" \n "), ("a", b"")],
)
def test_bad_files_get_clear_error(name, data):
    with pytest.raises(AppError):
        parse_document(name, data)


def test_file_size_limit():
    with pytest.raises(AppError, match="10 МБ"):
        parse_document("a.md", b"a" * (documents.MAX_FILE_BYTES + 1))


SECTION = "Пропуск выдаёт служба\nбезопасности  на первом этаже. С собой нужен паспорт."


@pytest.mark.parametrize(
    ("quote", "found"),
    [
        ("пропуск ВЫДАЁТ служба безопасности на первом этаже", SECTION[:53].rstrip()),
        ("«С собой нужен паспорт»", "С собой нужен паспорт."),
        ("Пропуск выдаёт администратор офиса", None),
        ("Пропуск выдаёт служба безопасности на втором этаже", None),
        ("паспорт", None),  # слишком коротко, чтобы что-то доказать
        ("уск выдаёт служба безопасности", None),  # середина слова
        ("", None),
    ],
)
def test_find_quote(quote, found):
    assert find_quote(SECTION, quote) == found


def test_amounts():
    assert amounts("за 14 календарных дней") == amounts("за четырнадцать дней") == {(14, "дн")}
    assert amounts("в течение трёх рабочих дней") == amounts("за три рабочих дня") == {(3, "дн")}
    assert amounts("требование сотрудника, семья и страна") == set()


def test_demo_conflict_is_found_once():
    _, sections = parse_document("onboarding.md", DEMO.read_bytes())
    pairs = numeric_conflicts(sections)
    assert [(a.title, b.title) for a, b in pairs] == [("Отпуск", "Памятка по срокам")]


def test_change_only_amount():
    long = "Заявление подают на портале не позднее чем за 14 календарных дней."
    assert amount_phrase(long) == "14 календарных дней"
    assert with_amount(long, "7 календарных дней") == long.replace("14", "7")
    assert with_amount("Отчёт сдают в течение трёх рабочих дней.", "пять рабочих дней") is None
    assert with_amount("Срок не указан.", "7 дней") is None


def test_numbered_list_is_not_lost():
    text = (
        "1. Общие правила\nПропуск носят с собой.\nПри увольнении:\n"
        "1. Сдать ноутбук\n2. Сдать пропуск\n"
    )
    _, sections = parse_document("a.txt", text.encode())
    assert [s.title for s in sections] == ["1. Общие правила"]
    assert "1. Сдать ноутбук\n2. Сдать пропуск" in sections[0].text


@pytest.mark.parametrize("encoding", ["utf-8", "cp866"])
def test_russian_names_in_zip(encoding):
    name = "Отпуск.md".encode(encoding)
    data = zipped({"x" * len(name): "Заявление подают заранее.".encode()})
    _, sections = parse_document("a.zip", data.replace(b"x" * len(name), name))
    assert sections[0].file == "Отпуск.md"
