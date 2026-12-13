import io

import pytest
from docx import Document
from fastapi.testclient import TestClient
from pptx import Presentation
from pypdf import PdfWriter
from server import auth
from server.documents import search
from server.main import app


@pytest.fixture
def api(monkeypatch, tmp_path):
    monkeypatch.setattr(auth, "PROFILE", tmp_path / "oauth.json")
    monkeypatch.setattr(auth, "PENDING", {})
    return TestClient(app, base_url="http://127.0.0.1:8137", headers={"X-Studio": "1"})


def test_source_formats(api):
    a = Document()
    a.add_paragraph("Тема урока")
    a.add_table(1, 1).cell(0, 0).text = "Из таблицы"
    b = Presentation()
    b.slides.add_slide(b.slide_layouts[0]).shapes.title.text = "Тема урока"
    for name, obj in [
        ("план.docx", a),
        ("показ.pptx", b),
        ("данные.md", "## Тема урока"),
        ("книга.txt", "Тема урока"),
    ]:
        buf = io.BytesIO()
        if isinstance(obj, str):
            buf.write(obj.encode("utf8"))
        else:
            obj.save(buf)
        res = api.post("/api/extract", files={"file": (name, buf.getvalue())})
        assert res.status_code == 200, res.text
        text = res.json()["parts"][0]["text"]
        assert "Тема урока" in text
        if name.endswith("docx"):
            assert "Из таблицы" in text


def test_blank_scan_bad_file_and_binary(api):
    b = io.BytesIO()
    w = PdfWriter()
    w.add_blank_page(80, 50)
    w.write(b)
    for n, d in [
        ("scan.pdf", b.getvalue()),
        ("bad.docx", b"abc"),
        ("bad.txt", b"\x00\x01" * 100),
        ("empty.md", b"  "),
        ("data.js", b"alert(1)"),
    ]:
        assert api.post("/api/extract", files={"file": (n, d)}).status_code == 422


def test_retrieval(api):
    doc = api.post(
        "/api/extract",
        files={
            "file": (
                "notes.txt",
                ("Кошки и собаки. " * 600 + "Правила перевозки чемоданов.").encode(),
            )
        },
    ).json()
    assert len(doc["parts"]) > 5
    assert "чемоданов" in search([doc], "перевозка чемодана", [], 1700)[0]["text"]


def test_local_only(api):
    assert (
        api.post(
            "/api/connect", json={"provider": "api"}, headers={"Origin": "https://example.org"}
        ).status_code
        == 403
    )
    assert api.get("/api/status", headers={"Host": "evil.example"}).status_code == 403
    assert api.post("/api/connect", json={"provider": "api", "key": ""}).status_code == 400
    assert api.get("/api/status").json()["provider"] == "off"
    assert (
        api.post("/api/login", json={})
        .json()["url"]
        .startswith("https://auth.openai.com/api/accounts/authorize?")
    )
    assert api.get("/auth/callback?state=wrong&code=test").status_code == 400
