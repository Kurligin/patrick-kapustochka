"""SQLite: каждая запись хранится как JSON, изменения идут внутри одной транзакции."""

import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TypeVar

from app.errors import AppError
from app.models import Course, Question, Session

Record = TypeVar("Record", Course, Session, Question)
NOT_FOUND = {
    Course: "Курс не найден",
    Session: "Сессия не найдена",
    Question: "Вопрос не найден",
}


class Store:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS records ("
            "seq INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, id TEXT, course_id TEXT, "
            "data TEXT, UNIQUE(kind, id))"
        )
        self._lock = threading.RLock()

    @contextmanager
    def tx(self) -> Iterator[None]:
        """Чтение, изменение и запись одним шагом. Внутри нельзя ждать (await)."""
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                yield
            except BaseException:
                self._db.execute("ROLLBACK")
                raise
            self._db.execute("COMMIT")

    def get(self, kind: type[Record], record_id: str) -> Record:
        with self._lock:
            row = self._db.execute(
                "SELECT data FROM records WHERE kind = ? AND id = ?", (kind.__name__, record_id)
            ).fetchone()
        if row is None:
            raise AppError(NOT_FOUND[kind], 404)
        return kind.model_validate_json(row[0])

    def all(self, kind: type[Record], course_id: str | None = None) -> list[Record]:
        query, args = "SELECT data FROM records WHERE kind = ?", [kind.__name__]
        if course_id is not None:
            query, args = query + " AND course_id = ?", [*args, course_id]
        with self._lock:
            rows = self._db.execute(query + " ORDER BY seq", args).fetchall()
        return [kind.model_validate_json(row[0]) for row in rows]

    def save(self, record: Course | Session | Question) -> None:
        course_id = record.id if isinstance(record, Course) else record.course_id
        with self._lock:
            self._db.execute(
                "INSERT INTO records (kind, id, course_id, data) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(kind, id) DO UPDATE SET data = excluded.data",
                (type(record).__name__, record.id, course_id, record.model_dump_json()),
            )

    def close(self) -> None:
        self._db.close()
