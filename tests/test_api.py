import asyncio
import io
import json
import time
import wave

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.errors import AppError
from app.limits import Budget
from app.llm import LLM
from app.main import create_app
from app.models import Course, Issue, Source, Spot
from app.speech import Cloud, Speech
from app.store import Store
from app.teacher import (
    BOTH,
    FoundAnswer,
    GenClaims,
    GenLesson,
    GenSame,
    GenVisual,
    Teacher,
    to_visual,
)
from tests.conftest import SECTIONS, FakeTeacher, conflict, silence

DOCUMENT = "\n".join(f"## {s.title}\n{s.text}" for s in SECTIONS)


def settings(tmp_path, **extra) -> Settings:
    return Settings(_env_file=None, data_dir=tmp_path, web_dir=tmp_path, **extra)


def wait(client, course_id, status):
    for _ in range(200):
        course = client.get(f"/api/courses/{course_id}").json()
        if course["status"] in (status, "failed"):
            break
        time.sleep(0.02)
    assert course["status"] == status, course
    return course


@pytest.fixture
def client(tmp_path, speech):
    with TestClient(create_app(settings(tmp_path), FakeTeacher(), speech)) as client:
        yield client


@pytest.fixture
def course_id(client):
    reply = client.post("/api/courses", files={"file": ("doc.md", DOCUMENT.encode())})
    course_id = reply.json()["id"]
    wait(client, course_id, "draft")
    client.post(f"/api/courses/{course_id}/publish")
    wait(client, course_id, "published")
    return course_id


def start(client, course_id):
    return client.post(f"/api/courses/{course_id}/sessions").json()


def ask(client, session, text, item_id="s1-a"):
    reply = client.post(
        f"/api/sessions/{session['id']}/ask", json={"text": text, "item_id": item_id}
    )
    assert reply.status_code == 200, reply.text
    return reply.json()


def test_published_course_is_voiced_and_hides_answers(client, course_id):
    course = client.get(f"/api/courses/{course_id}").json()
    first = course["plan"]["items"][0]
    assert first["duration"] == 1.0
    assert client.get(first["lines"][0]["audio_url"]).status_code == 200
    raw = json.dumps([course, start(client, course_id)], ensure_ascii=False)
    assert "секретн" not in raw and '"keys"' not in raw and '"correct"' not in raw


def test_ask_routes(client, course_id):
    session = start(client, course_id)
    assert ask(client, session, "где пропуск")["route"] == "now"
    later = ask(client, session, "когда отчёт")
    assert (later["route"], later["later"]["item_id"]) == ("later", "s3-a")
    inserted = ask(client, session, "где обед")
    assert inserted["route"] == "insert"
    assert inserted["plan"]["items"][1]["kind"] == "insert"
    assert inserted["plan"]["version"] == session["plan"]["version"] + 1
    assert all(line["audio_url"] for line in inserted["plan"]["items"][1]["lines"])


def test_invented_quote_goes_to_owner(client, course_id):
    reply = ask(client, start(client, course_id), "выдумка")
    assert (reply["route"], reply["source"]) == ("missing", None)
    assert all("Ответ." not in line["text"] for line in reply["lines"])


def test_approved_answer_reaches_only_those_who_asked(client, course_id):
    first, second, silent = (start(client, course_id) for _ in range(3))
    client.put(f"/api/sessions/{first['id']}/cursor", json={"item_id": "s2-b", "offset": 1})
    ask(client, first, "можно из дома?")
    ask(client, second, "можно удалённо?")
    questions = client.get(f"/api/courses/{course_id}/questions").json()
    assert len(questions) == 1
    assert (questions[0]["count"], len(questions[0]["variants"])) == (2, 2)

    body = {"title": "Удалённая работа", "text": "По пятницам можно. Предупредите руководителя."}
    url = f"/api/questions/{questions[0]['id']}/approve"
    assert client.post(url, json=body).status_code == 200
    assert client.post(url, json=body).status_code == 409

    got = {}
    for session in (first, second, silent):
        fresh = client.get(f"/api/sessions/{session['id']}").json()
        items = [item["id"] for item in fresh["plan"]["items"]]
        got[session["id"]] = (fresh["notices"], items)
    notices, items = got[first["id"]]
    assert notices[0]["question"] == "можно из дома?"
    assert items.index(notices[0]["item_id"]) == items.index("s2-b") + 1  # впереди курсора
    assert got[second["id"]][0][0]["question"] == "можно удалённо?"
    assert got[silent["id"]][0] == [] and not any("answer" in i for i in got[silent["id"]][1])

    document = client.get(f"/api/courses/{course_id}/document.md").text
    assert "## Удалённая работа\n" + body["text"] in document
    assert "можно из дома?" in document.split("## История изменений")[1]
    fresh = start(client, course_id)["plan"]["items"]
    assert sum(item["id"].startswith("answer") for item in fresh) == 1


class WithIssues(FakeTeacher):
    async def find_conflicts(self, sections):
        return [conflict()]

    async def find_gaps(self, sections):
        spot = Spot(section_id="s3", quote="")
        gap = Issue(kind="gap", section_id="s3", title="Кому", text="Кому?", spots=[spot])
        repeat = gap.model_copy(update={"originals": conflict().originals[:1]})
        return [repeat, gap]  # первое повторяет противоречие и должно отсеяться


@pytest.fixture
def issues_client(tmp_path, speech):
    with TestClient(create_app(settings(tmp_path), WithIssues(), speech)) as client:
        document = DOCUMENT + "\n" + conflict().originals[1]
        files = {"file": ("doc.md", document.encode())}
        course_id = client.post("/api/courses", files=files).json()["id"]
        yield client, wait(client, course_id, "draft")


def section(course, section_id):
    return next(s["text"] for s in course["sections"] if s["id"] == section_id)


def test_conflict_blocks_publish_until_answered(issues_client):
    client, course = issues_client
    url = f"/api/courses/{course['id']}"
    first, gap = course["issues"]
    assert (first["kind"], first["topic_id"], first["answer"]) == ("conflict", "s2", None)
    assert (gap["kind"], gap["topic_id"], gap["options"]) == ("gap", "s3", [])
    assert "spots" not in first and "originals" not in first
    assert client.post(f"{url}/publish").status_code == 409

    seven = first["options"][1]["text"]
    course = client.put(f"{url}/issues/{first['id']}", json={"answer": seven}).json()
    assert course["issues"][0]["answer"] == seven
    assert "за 7 календарных" in section(course, "s2") and "14" not in section(course, "s2")
    # передумал: выбираем другой вариант, правка ложится на то же место
    fourteen = first["options"][0]["text"]
    course = client.put(f"{url}/issues/{first['id']}", json={"answer": fourteen}).json()
    assert "за 14 календарных" in section(course, "s2")
    assert "за 14 календарных" in section(course, "s4") and "за 7 " not in section(course, "s4")
    assert section(course, "s4").startswith(SECTIONS[3].text)

    client.post(f"{url}/publish")  # незакрытый gap не мешает
    wait(client, course["id"], "published")
    history = client.get(f"{url}/document.md").text.split("## История изменений")[1]
    assert seven in history and fourteen in history


def test_gap_answer_extends_section(issues_client):
    client, course = issues_client
    url = f"/api/courses/{course['id']}/issues/{course['issues'][1]['id']}"
    for answer in ("бухгалтеру", "кассиру"):
        course = client.put(url, json={"answer": answer}).json()
    assert section(course, "s3") == SECTIONS[2].text + " Уточнено: кассиру."


def test_disabled_topic_is_not_in_lesson(client, course_id):
    url = f"/api/courses/{course_id}"
    course = client.put(f"{url}/topics/s2", json={"enabled": False}).json()
    assert course["status"] == "draft"
    assert [t["enabled"] for t in course["plan"]["topics"]] == [True, False, True]
    assert course["plan"]["topics"][0]["files"] == ["doc.md"]
    client.post(f"{url}/publish")
    assert wait(client, course_id, "published")["ready_topics"] == ["s1", "s3"]
    plan = start(client, course_id)["plan"]
    assert {item["topic_id"] for item in plan["items"]} == {"s1", "s3"}
    assert [topic["id"] for topic in plan["topics"]] == ["s1", "s3"]
    client.put(f"{url}/topics/s1", json={"enabled": False})
    assert client.put(f"{url}/topics/s3", json={"enabled": False}).status_code == 409


def test_several_files_and_general_title(client):
    files = [("files", (f"{s.id}.md", f"## {s.title}\n{s.text}".encode())) for s in SECTIONS]
    course_id = client.post("/api/courses", files=files).json()["id"]
    course = wait(client, course_id, "draft")
    assert course["title"] == "Общий курс"
    assert [t["files"] for t in course["plan"]["topics"]] == [["s1.md"], ["s2.md"], ["s3.md"]]
    assert client.post("/api/courses").status_code == 422


def test_ready_topics_can_be_watched_while_voicing(client, course_id):
    store = client.app.state.service.store
    course = store.get(Course, course_id)
    course.status, course.ready_topics = "voicing", ["s1"]
    store.save(course)
    assert {item["topic_id"] for item in start(client, course_id)["plan"]["items"]} == {"s1"}


def visual(kind, *items):
    made = [{"title": t, "text": x, "lines": lines} for t, x, lines in items]
    return to_visual(GenVisual.model_validate({"kind": kind, "items": made}))


def test_visual_shapes():
    sides = visual("vs", ("Нельзя", "", ["устно"]), ("Можно", "", ["письменно"]))
    assert sides.model_dump()["items"][0] == {"title": "Нельзя", "lines": ["устно"]}
    broken = visual("vs", ("А", "", ["1"]), ("Б", "", ["2"]), ("В", "", ["3"]))
    assert (broken.kind, len(broken.items)) == ("facts", 3)
    assert visual("flow", ("Шаг", "", []), ("Шаг", "дальше", [])) is None


def test_owner_gets_one_follow_up(client, course_id):
    ask(client, start(client, course_id), "можно из дома?")
    question = client.get(f"/api/courses/{course_id}/questions").json()[0]
    url = f"/api/questions/{question['id']}/draft"
    replies = [client.post(url, json={"notes": "можно"}).json() for _ in range(2)]
    assert [reply["follow_up"] for reply in replies] == ["Уточните срок?", None]


def test_rewritten_notes_replace_the_old_ones(client, course_id):
    ask(client, start(client, course_id), "можно из дома?")
    question = client.get(f"/api/courses/{course_id}/questions").json()[0]
    url = f"/api/questions/{question['id']}/draft"
    client.post(url, json={"notes": "по пятницам"})
    assert client.post(url, json={"notes": "не по пятницам"}).json()["text"] == "не по пятницам"


def test_off_topic_question_does_not_reach_the_owner(client, course_id):
    reply = ask(client, start(client, course_id), "погода")
    assert (reply["route"], reply["source"], len(reply["lines"])) == ("off", None, 1)
    assert client.get(f"/api/courses/{course_id}/questions").json() == []


def test_situation_round(client, course_id):
    session = start(client, course_id)
    url = f"/api/sessions/{session['id']}/quiz/s2-quiz"
    first = client.post(url, json={"text": "начну сразу"}).json()
    assert (first["done"], first["correct"], first["source"]) == (False, None, None)
    second = client.post(url, json={"text": "подпишу договор"}).json()
    assert (second["done"], second["correct"]) == (True, True)
    assert second["source"]["section_id"] == "s2"
    assert client.post(url, json={"text": "ещё"}).status_code == 409


def test_voice_change_needs_new_publish(client, course_id):
    hosts = client.get("/api/presets").json()["pairs"][1]["hosts"]
    url = f"/api/courses/{course_id}/hosts"
    assert client.put(url, json={"hosts": hosts}).json()["status"] == "draft"
    assert client.post(f"/api/courses/{course_id}/sessions").status_code == 409
    assert client.put(url, json={"hosts": hosts[:1]}).status_code == 422


def test_errors_are_russian_strings(client, course_id):
    session = start(client, course_id)
    ask_url = f"/api/sessions/{session['id']}/ask"
    for reply in (
        client.get("/api/courses/none"),
        client.get("/nothing"),
        client.get("/audio/..%2Fapp.wav"),
        client.post(ask_url, json={"text": "  ", "item_id": "s1-a"}),
        client.post(ask_url, json={"text": "где пропуск", "item_id": "нет"}),
        client.post("/api/stt", content=b"not wav"),
    ):
        assert 400 <= reply.status_code < 500
        assert any("а" <= char <= "я" for char in reply.json()["detail"])


def test_stt_rejects_wrong_format(client):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setparams((2, 2, 44100, 0, "NONE", ""))
        audio.writeframes(b"\0" * 44100)
    assert client.post("/api/stt", content=buffer.getvalue()).status_code == 400


def test_stt_accepts_streamed_wav_header(client, speech, monkeypatch):
    monkeypatch.setattr(speech, "_recognize", lambda frames: str(len(frames)))
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", ""))
        audio.writeframes(b"\0" * 32000)
    data = bytearray(buffer.getvalue())
    data[4:8] = data[40:44] = b"\xff" * 4
    assert client.post("/api/stt", content=bytes(data)).json() == {"text": "32000"}


def test_model_failure_fails_course(tmp_path, speech):
    class Broken(FakeTeacher):
        async def outline(self, sections):
            raise AppError("Языковая модель недоступна", 503)

    with TestClient(create_app(settings(tmp_path), Broken(), speech)) as client:
        files = {"file": ("doc.md", DOCUMENT.encode())}
        course_id = client.post("/api/courses", files=files).json()["id"]
        assert wait(client, course_id, "failed")["error"] == "Языковая модель недоступна"


def test_restart_does_not_leave_course_hanging(tmp_path, speech):
    store = Store(tmp_path / "app.db")
    store.save(Course(id="a", title="a", status="processing"))
    store.save(Course(id="b", title="b", status="voicing"))
    store.close()
    with TestClient(create_app(settings(tmp_path), FakeTeacher(), speech)) as client:
        statuses = {c["id"]: c["status"] for c in client.get("/api/courses").json()}
    assert statuses == {"a": "failed", "b": "draft"}


async def run_llm(tmp_path, handler):
    llm = LLM(settings(tmp_path, llm_api_key="secret-key"), httpx.MockTransport(handler))
    try:
        return await llm.ask("s", "u", GenSame)
    finally:
        await llm.close()


def completion(text: str) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})


@pytest.mark.parametrize("rejected", ["reasoning", "json_schema"])
def test_llm_drops_only_rejected_field(tmp_path, rejected):
    seen = []

    def handler(request):
        seen.append(request.content.decode())
        if f'"{rejected}"' in seen[-1]:
            return httpx.Response(400, json={"error": "unknown field"})
        return completion('```json\n{"number": 2}\n```')

    assert asyncio.run(run_llm(tmp_path, handler)).number == 2
    other = {"reasoning": "json_schema", "json_schema": "reasoning"}[rejected]
    assert f'"{other}"' in seen[-1]


@pytest.mark.parametrize(
    ("reply", "status"),
    [(completion("не JSON"), 502), (httpx.Response(401, text="secret-key"), 502)],
)
def test_llm_failures_are_clear_and_keep_key_out_of_logs(tmp_path, caplog, reply, status):

    with pytest.raises(AppError) as caught:
        asyncio.run(run_llm(tmp_path, lambda _: reply))
    assert caught.value.status == status
    assert "secret-key" not in caplog.text + caught.value.detail


def test_not_found_is_said_only_after_a_second_try():
    class Flaky(Teacher):
        replies = [([], True), (["s1"], True), ([], False)]

        async def _answer(self, sections, topic, question):
            sources, about_work = self.replies.pop(0)
            made = [Source(section_id=s, title="", quote="") for s in sources]
            return FoundAnswer(sources=made, answer="Ответ.", about_work=about_work)

    teacher = Flaky(None)
    assert asyncio.run(teacher.answer([], "", "первый")).sources  # нашлось со второй попытки
    assert not asyncio.run(teacher.answer([], "", "погода")).about_work  # без повтора
    assert teacher.replies == []


@pytest.mark.parametrize(("status", "tries", "seconds"), [(200, 1, 0.5), (503, 2, 1.0)])
def test_cloud_voice_falls_back_to_local(tmp_path, status, tries, seconds):
    calls = []

    def handler(request):
        calls.append(json.loads(request.content))
        return httpx.Response(status, content=b"\0\0" * 12000)

    cloud = Cloud(settings(tmp_path, llm_api_key="k"), httpx.MockTransport(handler))
    speech = Speech({"cloud": cloud, "piper": silence}, tmp_path / "audio")
    url, duration = asyncio.run(speech.say("Привет", "boris"))
    speech.close()
    assert (len(calls), duration) == (tries, seconds)
    assert calls[0]["voice"] == "george"
    assert (tmp_path / "audio" / url.removeprefix("/audio/")).is_file()


def test_both_rules_can_be_right(issues_client):
    client, course = issues_client
    url = f"/api/courses/{course['id']}"
    before = [s["text"] for s in course["sections"]]
    issue = f"{url}/issues/{course['issues'][0]['id']}"
    client.put(issue, json={"answer": "14 календарных дней"})
    course = client.put(issue, json={"answer": BOTH}).json()
    assert [s["text"].strip() for s in course["sections"]] == [text.strip() for text in before]
    assert client.post(f"{url}/publish").status_code == 200


def test_question_survives_failed_comparison(client, course_id, monkeypatch):
    async def fail(*_):
        raise AppError("нет связи", 503)

    session = start(client, course_id)
    ask(client, session, "можно из дома?")
    monkeypatch.setattr(FakeTeacher, "same_question", fail)
    assert ask(client, session, "где парковка?")["route"] == "missing"
    assert len(client.get(f"/api/courses/{course_id}/questions").json()) == 2


def test_llm_survives_one_failure_and_keeps_mode(tmp_path, monkeypatch):
    monkeypatch.setattr("app.llm.RETRY_PAUSE", 0)
    replies = [httpx.Response(429), completion('{"number": 3}')]
    assert asyncio.run(run_llm(tmp_path, lambda _: replies.pop(0))).number == 3


def test_wrong_scene_is_rewritten_once(tmp_path):
    claim = {"said": "все части", "rule": "одна", "difference": "строже", "wrong": True}
    made = [
        {"scenes": [], "recap": "плохо"},
        GenClaims(claims=[claim]),
        {"scenes": [], "recap": "хорошо"},
    ]

    class Model:
        async def ask(self, system, user, schema, **_):
            reply = made.pop(0)
            return schema.model_construct(**reply) if isinstance(reply, dict) else reply

    assert asyncio.run(Teacher(Model())._checked("s", "u", GenLesson)).recap == "хорошо"
    assert made == []


def test_demo_mode_closes_uploads_and_guards_author(tmp_path, speech):
    demo = settings(tmp_path, demo_mode=True, demo_author_password="pw", demo_ip_questions=2)
    with TestClient(create_app(demo, FakeTeacher(), speech)) as client:
        assert client.get("/api/features").json()["uploads"] is False
        files = {"file": ("doc.md", DOCUMENT.encode())}
        assert client.post("/api/courses", files=files).status_code == 403
        assert client.post("/api/courses/x/publish").status_code == 401
        wrong = {"X-Author-Password": "nope"}
        assert client.post("/api/courses/x/publish", headers=wrong).status_code == 401
        right = {"X-Author-Password": "pw"}
        assert client.post("/api/courses/x/publish", headers=right).status_code == 404
        body = {"text": "где пропуск", "item_id": "s1-a"}
        codes = [client.post("/api/sessions/x/ask", json=body).status_code for _ in range(3)]
        assert codes == [404, 404, 429]


def test_demo_mode_without_password_lets_anyone_be_author(tmp_path, speech):
    demo = settings(tmp_path, demo_mode=True)
    with TestClient(create_app(demo, FakeTeacher(), speech)) as client:
        assert client.post("/api/courses/x/publish").status_code == 404


def test_budget_stops_paid_calls_for_the_day():
    budget = Budget(2)
    budget.spend()
    budget.spend()
    with pytest.raises(AppError) as error:
        budget.spend()
    assert error.value.status == 429
    Budget().spend()  # без лимита не мешает
