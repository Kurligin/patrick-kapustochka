import io
import wave
from pathlib import Path

import pytest

from app.models import (
    Issue,
    IssueOption,
    Line,
    Plan,
    Point,
    Quiz,
    QuizKey,
    Retry,
    Scene,
    Section,
    Source,
    Spot,
    Topic,
    Visual,
)
from app.speech import Speech
from app.teacher import FoundAnswer, Teacher, TopicContent, verify

SECTIONS = [
    Section(id="s1", title="Пропуск", text="Пропуск выдаёт служба безопасности на первом этаже."),
    Section(id="s2", title="Отпуск", text="Заявление на отпуск подают за 14 календарных дней."),
    Section(id="s3", title="Поездки", text="Авансовый отчёт сдают в течение трёх рабочих дней."),
    Section(id="s4", title="Столовая", text="Обед в столовой начинается ровно в полдень."),
]


def line(text: str, speaker: str = "expert") -> Line:
    return Line(speaker=speaker, text=text, duration=1.0)


def scene(scene_id: str, topic_id: str, kind: str = "lesson") -> Scene:
    section = next(s for s in SECTIONS if s.id == topic_id)
    return Scene(
        id=scene_id,
        kind=kind,
        topic_id=topic_id,
        title=scene_id,
        bullets=["тезис"],
        source=Source(section_id=topic_id, title=section.title, quote=section.text),
        lines=[line(f"реплика {scene_id}")],
    )


def choice(quiz_id: str, topic_id: str) -> Quiz:
    return Quiz(
        id=quiz_id,
        topic_id=topic_id,
        mode="choice",
        intro=[line("вопрос", "host")],
        question="вопрос",
        options=["да", "нет", "не знаю"],
    )


def choice_key(topic_id: str, retry: bool = True) -> QuizKey:
    key = QuizKey(correct=1, right=[line("верно")], wrong=[line("секретный разбор")])
    if retry:
        key.retry = Retry(
            scene=scene("other", topic_id, "insert"),
            quiz=choice("other-quiz", topic_id),
            key=choice_key(topic_id, retry=False),
        )
    return key


def topic_content(topic_id: str, situation: bool) -> TopicContent:
    quiz, key = choice(f"{topic_id}-quiz", topic_id), choice_key(topic_id)
    if situation:
        quiz = quiz.model_copy(update={"mode": "situation", "options": []})
        key = QuizKey(twist=[line("секретная вводная")], twist_question="А теперь?")
        key.source = scene("x", topic_id).source
    items = [scene(f"{topic_id}-a", topic_id), scene(f"{topic_id}-b", topic_id), quiz]
    return TopicContent(items=items, keys={quiz.id: key}, recap=line("итог", "host"))


@pytest.fixture
def plan() -> Plan:
    items = [item for topic in ("s1", "s2", "s3") for item in topic_content(topic, False).items]
    return Plan(topics=[Topic(id=s.id, title=s.title) for s in SECTIONS[:3]], items=items)


class FakeTeacher(Teacher):
    """Ответы по словарю: вопрос -> (раздел, цитата)."""

    def __init__(self) -> None:
        self.known = {
            "где пропуск": ("s1", "пропуск выдаёт служба безопасности"),
            "когда отчёт": ("s3", "отчёт сдают в течение трёх рабочих дней"),
            "где обед": ("s4", "обед в столовой начинается ровно в полдень"),
            "выдумка": ("s1", "пропуск выдаёт лично директор завода"),
        }

    async def warm(self) -> None: ...

    async def find_conflicts(self, sections):
        return []

    async def find_gaps(self, sections):
        return []

    async def rule(self, issue, answer):
        return f"Уточнено: {answer}."

    async def visual(self, title, text):
        return Visual(kind="facts", items=[Point(title="1", text="а"), Point(title="2", text="б")])

    async def outline(self, sections):
        return "Общий курс", [Topic(id=s.id, title=s.title) for s in sections[:3]], "s2"

    async def topic(self, topic, section, situation):
        return topic_content(topic.id, situation)

    async def answer(self, sections, topic, question):
        section_id, quote = self.known.get(question, ("s1", ""))
        source = verify(sections, section_id, quote)
        return FoundAnswer(
            sources=[source] if source else [], answer="Ответ.", about_work=question != "погода"
        )

    async def same_question(self, question, known):
        return next((i for i, text in enumerate(known) if text[:5] == question[:5]), None)

    async def discuss(self, section, situation, reply):
        return [line("за"), line("против", "host")]

    async def mark(self, section, situation, reply):
        return "договор" in reply, line("разбор")

    async def draft(self, question, notes, may_ask):
        return notes, "Уточните срок?" if may_ask else None


def silence(text: str, voice: str) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setparams((1, 2, 22050, 0, "NONE", ""))
        audio.writeframes(b"\0\0" * 22050)
    return buffer.getvalue()


def conflict() -> Issue:
    """Отпуск: 14 дней в s2 и 7 дней в s4, раздел s4 в урок не входит."""
    quotes = [SECTIONS[1].text, "Заявление на отпуск подают за 7 календарных дней."]
    return Issue(
        section_id="s2",
        title="Разные сроки",
        text="14 или 7?",
        options=[
            IssueOption(text=f"{days} календарных дней", section_title="Отпуск") for days in (14, 7)
        ],
        spots=[
            Spot(section_id="s2", quote=quotes[0]),
            Spot(section_id="s4", quote=quotes[1]),
        ],
        originals=quotes,
    )


@pytest.fixture
def speech(tmp_path: Path) -> Speech:
    return Speech({"fake": silence}, tmp_path / "audio")
