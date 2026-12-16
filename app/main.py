"""HTTP-слой: проверка входа, коды ошибок, статика."""

import logging
import re
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Any

from fastapi import Depends, FastAPI, File, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints
from starlette.exceptions import HTTPException

from app.config import Settings
from app.documents import MAX_FILE_BYTES
from app.errors import AppError
from app.limits import Budget, Window
from app.llm import LLM
from app.models import (
    PRIVATE_COURSE,
    PRIVATE_QUESTION,
    PRIVATE_SESSION,
    Course,
    Cursor,
    Host,
    Session,
)
from app.presets import LOOKS, PAIRS
from app.service import Service
from app.speech import VOICES, Cloud, Piper, Speech, Synthesize
from app.store import Store
from app.teacher import Teacher

log = logging.getLogger(__name__)
MAX_STT_BYTES = 2 * 1024 * 1024
MAX_FILES = 20
MAX_UPLOAD_BYTES = 30 * 1024 * 1024


def Text(limit: int) -> Any:
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=limit)]


class HostsIn(BaseModel):
    hosts: list[Host]


class AnswerIn(BaseModel):
    answer: Text(1000)


class TopicIn(BaseModel):
    enabled: bool


class AskIn(BaseModel):
    text: Text(500)
    item_id: str


class TellNowIn(BaseModel):
    topic_id: str
    item_id: str


class QuizIn(BaseModel):
    choice: int | None = None
    text: Text(1000) | None = None
    skip: bool = False


class NotesIn(BaseModel):
    notes: Text(3000)


class ApproveIn(BaseModel):
    title: Text(120)
    text: Text(3000)


def public(record: BaseModel) -> dict[str, Any]:
    """Закрытые поля, в том числе верные ответы, наружу не уходят."""
    private = PRIVATE_QUESTION
    if isinstance(record, Course):
        private = PRIVATE_COURSE
    elif isinstance(record, Session):
        private = PRIVATE_SESSION
    return record.model_dump(exclude=private)


async def read_limited(request: Request, limit: int) -> bytes:
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            raise AppError("Запись слишком большая", 413)
    return bytes(body)


def create_app(
    settings: Settings | None = None, teacher: Teacher | None = None, speech: Speech | None = None
) -> FastAPI:
    settings = settings or Settings()
    audio_dir = settings.data_dir / "audio"
    demo = settings.demo_mode
    budget = Budget(settings.demo_daily_llm_calls if demo else None)
    questions_window = Window(settings.demo_ip_questions, 600)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        llm = LLM(settings, budget=budget)
        store = Store(settings.data_dir / "app.db")
        engines: dict[str, Synthesize] = {"piper": Piper(settings.voices_dir)}
        if settings.tts_model and settings.llm_api_key.get_secret_value():
            engines = {settings.tts_model: Cloud(settings, budget=budget)} | engines
        voice = speech or Speech(engines, audio_dir)
        service = Service(store, teacher or Teacher(llm), voice, warm=not demo)
        service.recover()
        app.state.service = service
        yield
        await service.stop()
        voice.close()
        await llm.close()
        store.close()

    app = FastAPI(title="Патрик Капусточка", lifespan=lifespan)

    def service() -> Service:
        return app.state.service

    def author(request: Request) -> None:
        """На открытом показе курс меняют и тратят деньги на модель только по паролю автора."""
        if not demo:
            return
        given = request.headers.get("X-Author-Password", "").encode()
        password = settings.demo_author_password.get_secret_value().encode()
        if not password or not secrets.compare_digest(given, password):
            raise AppError("Нужен пароль автора", 401)

    def often(request: Request) -> None:
        if demo:
            questions_window.hit(request.client.host if request.client else "")

    def no_uploads() -> None:
        if demo:
            raise AppError("Новые документы здесь не загружаются: откройте готовые курсы", 403)

    authored = [Depends(author)]

    @app.exception_handler(AppError)
    async def app_error(_: Request, error: AppError) -> JSONResponse:
        return JSONResponse({"detail": error.detail}, error.status)

    @app.exception_handler(RequestValidationError)
    async def bad_request(_: Request, error: RequestValidationError) -> JSONResponse:
        fields = ", ".join(sorted({str(e["loc"][-1]) for e in error.errors()}))
        return JSONResponse({"detail": f"Проверьте поля запроса: {fields}"}, 422)

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, error: HTTPException) -> JSONResponse:
        known = {404: "Страница не найдена", 405: "Такой запрос здесь не поддерживается"}
        detail = known.get(error.status_code, "Запрос не получилось выполнить")
        return JSONResponse({"detail": detail}, error.status_code)

    @app.exception_handler(Exception)
    async def crash(_: Request, error: Exception) -> JSONResponse:
        return JSONResponse({"detail": "Внутренняя ошибка сервера"}, 500)

    @app.get("/api/features")
    async def features() -> dict[str, bool]:
        return {"uploads": not demo, "voice": service().speech.can_recognize()}

    @app.get("/api/presets")
    async def presets() -> dict[str, Any]:
        voices = [{"id": k, "title": v.title, "gender": v.gender} for k, v in VOICES.items()]
        return {"voices": voices, "looks": LOOKS, "pairs": PAIRS}

    @app.get("/api/courses")
    async def courses() -> list[dict[str, str]]:
        return [
            {"id": c.id, "title": c.title, "status": c.status}
            for c in reversed(service().store.all(Course))
        ]

    @app.post("/api/courses", dependencies=[Depends(no_uploads)])
    async def upload(
        files: Annotated[list[UploadFile] | None, File()] = None,
        file: Annotated[UploadFile | None, File()] = None,
    ) -> dict[str, str]:
        uploads = [*(files or []), *([file] if file else [])]
        if not uploads:
            raise AppError("Выберите хотя бы один файл", 422)
        if len(uploads) > MAX_FILES:
            raise AppError(f"За раз можно загрузить до {MAX_FILES} файлов", 413)
        loaded: list[tuple[str, bytes]] = []
        for item in uploads:
            data = await item.read(MAX_FILE_BYTES + 1)
            if len(data) > MAX_FILE_BYTES:
                raise AppError(f"Файл «{item.filename}» больше 10 МБ", 413)
            loaded.append((item.filename or "документ", data))
            if sum(len(body) for _, body in loaded) > MAX_UPLOAD_BYTES:
                raise AppError("Все файлы вместе больше 30 МБ", 413)
        return {"id": service().create_course(loaded).id}

    @app.get("/api/courses/{course_id}")
    async def course(course_id: str) -> dict[str, Any]:
        return public(service().store.get(Course, course_id))

    @app.put("/api/courses/{course_id}/hosts", dependencies=authored)
    async def hosts(course_id: str, body: HostsIn) -> dict[str, Any]:
        return public(service().set_hosts(course_id, body.hosts))

    @app.put("/api/courses/{course_id}/issues/{issue_id}", dependencies=authored)
    async def issue(course_id: str, issue_id: str, body: AnswerIn) -> dict[str, Any]:
        return public(await service().answer_issue(course_id, issue_id, body.answer))

    @app.put("/api/courses/{course_id}/topics/{topic_id}", dependencies=authored)
    async def topic(course_id: str, topic_id: str, body: TopicIn) -> dict[str, Any]:
        return public(service().set_topic(course_id, topic_id, body.enabled))

    @app.post("/api/courses/{course_id}/publish", dependencies=authored)
    async def publish(course_id: str) -> dict[str, Any]:
        return public(service().publish(course_id))

    @app.post("/api/courses/{course_id}/sessions", dependencies=[Depends(often)])
    async def start(course_id: str) -> dict[str, Any]:
        return public(service().create_session(course_id))

    @app.get("/api/sessions/{session_id}")
    async def session(session_id: str) -> dict[str, Any]:
        return public(service().store.get(Session, session_id))

    @app.put("/api/sessions/{session_id}/cursor")
    async def cursor(session_id: str, body: Cursor) -> Cursor:
        return service().set_cursor(session_id, body)

    @app.post("/api/stt", dependencies=[Depends(often)])
    async def stt(request: Request) -> dict[str, str]:
        data = await read_limited(request, MAX_STT_BYTES)
        return {"text": await service().speech.recognize(data)}

    @app.post("/api/sessions/{session_id}/ask", dependencies=[Depends(often)])
    async def ask(session_id: str, body: AskIn) -> dict[str, Any]:
        return await service().ask(session_id, body.text, body.item_id)

    @app.post("/api/sessions/{session_id}/tell-now")
    async def tell_now(session_id: str, body: TellNowIn) -> dict[str, Any]:
        return service().tell_now(session_id, body.topic_id, body.item_id)

    @app.post("/api/sessions/{session_id}/quiz/{quiz_id}", dependencies=[Depends(often)])
    async def quiz(session_id: str, quiz_id: str, body: QuizIn) -> dict[str, Any]:
        return await service().answer_quiz(session_id, quiz_id, body.choice, body.text, body.skip)

    @app.get("/api/courses/{course_id}/questions")
    async def questions(course_id: str) -> list[dict[str, Any]]:
        return [public(question) for question in service().questions(course_id)]

    @app.post("/api/questions/{question_id}/draft", dependencies=authored)
    async def draft(question_id: str, body: NotesIn) -> dict[str, str | None]:
        return await service().draft(question_id, body.notes)

    @app.post("/api/questions/{question_id}/approve", dependencies=authored)
    async def approve(question_id: str, body: ApproveIn) -> dict[str, Any]:
        return public(await service().approve(question_id, body.title, body.text))

    @app.get("/api/courses/{course_id}/document.md")
    async def document(course_id: str) -> Response:
        return Response(
            service().document(course_id),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{course_id}.md"'},
        )

    @app.get("/audio/{name}.wav")
    async def audio(name: str) -> FileResponse:
        path = audio_dir / f"{name}.wav"
        if not re.fullmatch(r"[0-9a-f]{32}", name) or not path.is_file():
            raise AppError("Озвучка не найдена", 404)
        return FileResponse(path, media_type="audio/wav")

    # папку проверяем при запросе: интерфейс может появиться уже после запуска
    app.mount("/", StaticFiles(directory=settings.web_dir, html=True, check_dir=False), name="web")
    return app
