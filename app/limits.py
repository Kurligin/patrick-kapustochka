"""Ограничения открытого показа: суточный бюджет платных вызовов и частота вопросов с адреса."""

import threading
import time
from collections import deque
from datetime import date

from app.errors import AppError

SPENT = "На сегодня ведущие ответили на все вопросы, какие могли. Загляните завтра"
TOO_OFTEN = "Вы спрашиваете слишком часто. Передохните пару минут и спросите снова"


class Budget:
    """Платные вызовы модели и озвучки за сутки на весь сервер. None — без ограничения."""

    # shortcut: счётчик в памяти, обнуляется при перезапуске; хранить в базе для общего стенда
    def __init__(self, limit: int | None = None) -> None:
        self._limit = limit
        self._day = date.today()
        self._used = 0
        self._lock = threading.Lock()  # озвучка тратит из потоков

    def spend(self) -> None:
        if self._limit is None:
            return
        with self._lock:
            if self._day != date.today():
                self._day, self._used = date.today(), 0
            if self._used >= self._limit:
                raise AppError(SPENT, 429)
            self._used += 1


class Window:
    """Не больше count событий за seconds с одного ключа."""

    def __init__(self, count: int, seconds: float) -> None:
        self._count, self._seconds = count, seconds
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()  # синхронные зависимости FastAPI идут в пуле потоков

    def hit(self, key: str) -> None:
        with self._lock:
            self._hit(key)

    def _hit(self, key: str) -> None:
        now = time.monotonic()
        for name in [k for k, v in self._hits.items() if v[-1] < now - self._seconds]:
            del self._hits[name]  # старые адреса не копим
        hits = self._hits.setdefault(key, deque())
        while hits and hits[0] < now - self._seconds:
            hits.popleft()
        if len(hits) >= self._count:
            raise AppError(TOO_OFTEN, 429)
        hits.append(now)
