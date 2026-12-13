"""Данные курса, сессии и вопросов. Публичная часть совпадает с контрактом API."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field

Speaker = Literal["expert", "host"]
Route = Literal["now", "later", "insert", "missing", "off"]


class Line(BaseModel):
    speaker: Speaker
    text: str
    audio_url: str | None = None  # до озвучки пусто
    duration: float = 0.0


class Source(BaseModel):
    section_id: str
    title: str
    quote: str


class Point(BaseModel):
    title: str
    text: str


class Side(BaseModel):
    title: str
    lines: list[str]


class Visual(BaseModel):
    """Картинка сцены. Для vs ровно две стороны: сначала «нельзя», потом «можно»."""

    kind: Literal["facts", "flow", "line", "vs"]
    items: list[Point] | list[Side]


class Scene(BaseModel):
    id: str
    type: Literal["scene"] = "scene"
    kind: Literal["lesson", "recap", "insert", "answer"]
    topic_id: str
    title: str
    bullets: list[str] = []
    visual: Visual | None = None  # нет картинки — показываем bullets
    source: Source | None = None
    lines: list[Line]
    duration: float = 0.0
    status: Literal["todo", "covered"] = "todo"


class Quiz(BaseModel):
    id: str
    type: Literal["quiz"] = "quiz"
    topic_id: str
    mode: Literal["choice", "situation"]
    intro: list[Line]
    question: str
    options: list[str] = []
    status: Literal["todo", "done", "skipped"] = "todo"


Item = Annotated[Scene | Quiz, Field(discriminator="type")]


class Topic(BaseModel):
    id: str  # совпадает с id раздела документа
    title: str
    enabled: bool = True
    files: list[str] = []


class Plan(BaseModel):
    version: int = 1
    topics: list[Topic]
    items: list[Item]


class Host(BaseModel):
    id: Speaker
    name: str = Field(min_length=1, max_length=40)
    role: str = Field(max_length=80)
    voice: str
    look: str


class Section(BaseModel):
    id: str
    title: str
    text: str
    file: str = ""


class IssueOption(BaseModel):
    text: str
    section_title: str


class Spot(BaseModel):
    """Место в документе, которое правит ответ владельца. Пустая цитата — дописать в конец."""

    section_id: str
    quote: str


class Issue(BaseModel):
    id: str = ""
    kind: Literal["conflict", "gap"] = "conflict"
    section_id: str
    topic_id: str | None = None  # раздела может не быть среди тем урока
    title: str
    text: str
    options: list[IssueOption] = []
    answer: str | None = None
    # закрытое
    spots: list[Spot] = []
    originals: list[str] = []  # предложения, из которых выбирает владелец, по порядку options


class QuizKey(BaseModel):
    """Закрытая часть вопроса: наружу не отдаётся."""

    correct: int | None = None
    right: list[Line] = []
    wrong: list[Line] = []
    source: Source | None = None
    retry: "Retry | None" = None
    twist: list[Line] = []
    twist_question: str = ""
    returned: bool = False  # пропущенный вопрос уже возвращали


class Retry(BaseModel):
    """Другое объяснение и повторный вопрос после ошибки."""

    scene: Scene
    quiz: Quiz
    key: QuizKey


class Change(BaseModel):
    at: str
    text: str


class Course(BaseModel):
    id: str
    title: str
    status: Literal["processing", "draft", "voicing", "published", "failed"] = "processing"
    stage: str = ""
    error: str | None = None
    sections: list[Section] = []
    issues: list[Issue] = []
    hosts: list[Host] = []
    plan: Plan | None = None
    ready_topics: list[str] = []  # темы с готовой озвучкой
    # закрытое
    keys: dict[str, QuizKey] = {}
    recaps: dict[str, Line] = {}
    changes: list[Change] = []


class Cursor(BaseModel):
    item_id: str
    offset: float = Field(default=0.0, ge=0)


class Notice(BaseModel):
    id: str
    question: str
    item_id: str


class SessionQuestion(BaseModel):
    id: str
    text: str
    status: Literal["open", "answered"] = "open"


class Session(BaseModel):
    id: str
    course_id: str
    title: str
    hosts: list[Host]
    plan: Plan
    cursor: Cursor
    notices: list[Notice] = []
    questions: list[SessionQuestion] = []
    # закрытое
    keys: dict[str, QuizKey] = {}
    recaps: dict[str, Line] = {}


class Ask(BaseModel):
    session_id: str
    text: str


class Question(BaseModel):
    id: str
    course_id: str
    text: str
    variants: list[str]
    count: int = 1
    topic_id: str
    topic_title: str
    status: Literal["open", "answered"] = "open"
    # закрытое
    asks: list[Ask] = []
    follow_up_used: bool = False


PRIVATE_COURSE = {
    "keys": True,
    "recaps": True,
    "changes": True,
    "issues": {"__all__": {"spots", "originals"}},
}
PRIVATE_SESSION = {"keys", "recaps"}
PRIVATE_QUESTION = {"course_id", "asks", "follow_up_used"}
