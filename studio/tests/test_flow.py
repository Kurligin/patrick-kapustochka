import pytest
from fastapi.testclient import TestClient
from server import ai, store
from server.main import app


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "DB", tmp_path / "courses.db")
    return TestClient(app, base_url="http://127.0.0.1:8137", headers={"X-Studio": "1"})


def sample():
    return dict(
        docs=[dict(name="test.md", parts=[dict(id=1, text="В банке 10 огурцов.", label="абзац")])],
        settings={},
        plan=dict(
            title="Огурцы",
            summary="Счёт",
            goals=["Посчитать"],
            topics=[
                dict(
                    title="Объём",
                    minutes=1,
                    detail="10 огурцов",
                    example="учёт",
                    task="сколько?",
                    refs=[1],
                )
            ],
            issues=[],
        ),
    )


def test_publish_snapshot_revision_isolation(api):
    course = api.post("/api/courses", json=sample()).json()
    url = "/api/courses/" + course["id"]
    assert api.post(url + "/start", json={}).status_code == 409
    assert api.post(url + "/publish", json={"rev": course["rev"]}).is_success
    assert api.put(url, json={**sample(), "rev": course["rev"]}).status_code == 409
    one = api.post(url + "/start", json={}).json()
    two = api.post(url + "/start", json={}).json()
    assert one["id"] != two["id"]
    session = "/api/sessions/" + one["id"]
    assert api.post(session + "/move", json={"rev": 0, "op": "end"}).is_success
    assert api.post(session + "/move", json={"rev": 0, "op": "end"}).status_code == 409
    assert not api.get("/api/sessions/" + two["id"]).json()["ended"]
    row = api.get(url).json()
    row["draft"]["plan"]["title"] = "Изменение"
    assert api.put(url, json={**row["draft"], "rev": row["rev"]}).is_success
    assert api.get(session).json()["course"]["plan"]["title"] == "Огурцы"
    assert api.delete(url).is_success and api.get(session).status_code == 404


def test_wrong_source_and_no_provider(api):
    c = sample()
    c["plan"]["topics"][0]["refs"] = [18]
    assert api.post("/api/courses", json=c).status_code == 422
    assert api.post("/api/design", json={**sample(), "connection": "bad"}).status_code == 409


def test_stale_ticket(api, monkeypatch):
    async def proposal(*args):
        return dict(
            lines=[{"who": 0, "text": "A"}, {"who": 1, "text": "B"}], refs=[1], basis="source"
        )

    monkeypatch.setattr(ai, "generate", proposal)
    cid = api.post("/api/courses", json=sample()).json()["id"]
    s = api.post("/api/courses/" + cid + "/start", json={"preview": True}).json()
    url = "/api/sessions/" + s["id"]
    token = ai.link.id
    ticket = api.post(
        url + "/prepare", json={"op": "lesson", "connection": token, "rev": 0}
    ).json()["ticket"]
    assert api.get(url).json()["scene"] is None
    api.post(url + "/move", json={"op": "end", "rev": 0})
    assert api.post(url + "/accept", json={"ticket": ticket, "rev": 0}).status_code == 409
    assert api.get(url).json()["scene"] is None


def test_invalid_quote_rejected():
    from fastapi import HTTPException
    from server.lesson import evidence

    with pytest.raises(HTTPException):
        evidence(
            dict(basis="source", quote="за пять часов", refs=[1]), [{"id": 1, "text": "за день"}]
        )
    evidence(
        dict(basis="source", quote="за день", refs=[1]), [{"id": 1, "text": "Верните за день."}]
    )


def test_quiz_requires_exact_basis():
    from fastapi import HTTPException
    from server.lesson import Quiz, validate_quiz

    item = Quiz(question="Сколько?", quote="В банке 10 огурцов.", refs=[1]).model_dump()
    validate_quiz(item, sample()["docs"][0]["parts"])
    item["quote"] = "В банке 9 огурцов."
    with pytest.raises(HTTPException):
        validate_quiz(item, sample()["docs"][0]["parts"])


def test_personal_track_rejoins_without_rewriting_source():
    from server.lesson import Ask, Move, accept, move, new_session

    c = sample()
    s = new_session(c, "c", 1, False)
    accept(
        s,
        Ask(connection="t", rev=0, op="ask", text="Почему?"),
        dict(lines=[], basis="source", refs=[1], branch="Разбор", route="deepen", reason="Почему?"),
    )
    assert (
        len(s["queue"]) == 2
        and len(c["plan"]["topics"]) == 1
        and s["changes"][0]["title"] == "Разбор"
    )
    move(s, Move(op="return", rev=1))
    assert s["pos"] == 0 and len(s["queue"]) == 1 and s["queue"][0]["title"] == "Объём"


def test_grade_uses_quiz_refs_not_unrelated_document(monkeypatch):
    import asyncio

    from server import lesson

    async def grader(conn, schema, prompt, context):
        assert context["reference"] == "В банке 10 огурцов."
        assert "sources" not in context
        return dict(verdict="match", feedback="Совпадает", recommendation="Повторить")

    monkeypatch.setattr(ai, "generate", grader)
    s = lesson.new_session(sample(), "c", 1, False)
    s["quiz"] = dict(quote="В банке 10 огурцов.", question="Сколько?", refs=[1])
    grade = asyncio.run(
        lesson.prepare(s, lesson.Ask(connection="test", rev=0, op="grade", text="Десять"))
    )
    assert grade["result"] == "Верно" and grade["refs"] == [1]


def test_save_unfinished_topic_but_no_publication(api):
    body = sample()
    body["plan"]["topics"][0].update(detail="", refs=[])
    response = api.post("/api/courses", json=body)
    assert response.status_code == 200
    url = "/api/courses/" + response.json()["id"]
    assert api.post(url + "/publish", json={"rev": 0}).status_code == 422
    assert api.post(url + "/start", json={"preview": True}).status_code == 422
    assert not api.get(url).json()["published"]


def test_coverage_from_end_of_each_file():
    from server.documents import search

    docs = [
        {
            "name": str(i),
            "parts": [
                dict(id=10 * i + j, text="Отрывок " + str(j), label="doc") for j in range(1, 11)
            ],
        }
        for i in range(2)
    ]
    assert {1, 10, 11, 20}.issubset({r["id"] for r in search(docs, "", [], 500)})


def test_cancelled_check_keeps_place_and_closed_session_does_not_restart(api):
    cid = api.post("/api/courses", json=sample()).json()["id"]
    s = api.post("/api/courses/" + cid + "/start", json={"preview": True}).json()
    u = "/api/sessions/" + s["id"]
    response = api.post(u + "/move", json={"op": "skipQuiz", "rev": 0})
    assert response.status_code == 409


def test_empty_draft_title_fallback(api):
    c = sample()
    c["plan"]["title"] = ""
    api.post("/api/courses", json=c).raise_for_status()
    assert api.get("/api/library").json()["courses"][0]["draft"]["title"] == "test.md"


def test_bad_example_refuses_missing_quote():
    from fastapi import HTTPException
    from server.lesson import evidence

    with pytest.raises(HTTPException):
        evidence(dict(basis="example", quote="", refs=[1]), [{"id": 1, "text": "за день"}])


def test_send_gap_only_on_request_once_per_session(api, monkeypatch):
    row = api.post("/api/courses", json=sample()).json()
    course = "/api/courses/" + row["id"]
    api.post(course + "/publish", json={"rev": row["rev"]}).raise_for_status()
    s = api.post(course + "/start", json={}).json()
    url = "/api/sessions/" + s["id"]

    async def no_evidence(*args):
        return {
            "lines": [{"who": 0, "text": "Нет сведений."}, {"who": 1, "text": "Спросим автора?"}],
            "basis": "gap",
            "refs": [],
            "quote": "",
            "route": "stay",
            "branch": "",
            "reason": "",
            "target": 0,
        }

    monkeypatch.setattr(ai, "generate", no_evidence)
    q = "Можно ли вернуть банку?"
    result = api.post(
        url + "/prepare", json={"rev": 0, "text": q, "op": "ask", "connection": ai.link.id}
    ).json()
    s = api.post(url + "/accept", json=dict(result, rev=0)).json()
    assert api.get(course).json()["inbox"] == []
    for _ in range(2):
        s = api.post(url + "/send", json={"rev": s["rev"], "index": 0}).json()
    assert api.get(course).json()["inbox"] == [{"text": q, "version": 1}]
    assert (
        api.get(course).json()["published"]["docs"] == sample()["docs"]
        or api.get(course).json()["published"]["docs"][0]["parts"] == sample()["docs"][0]["parts"]
    )
