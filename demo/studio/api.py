"""Loopback single-process demo: short SQLite transactions, no generation inside a lock."""

import asyncio
import hashlib
import json
import secrets
import sqlite3
import time
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Depends, Header, HTTPException, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import lesson, speech, providers
from .script import CLIPS, PROMPTS, SOURCE, FACTS


class Epoch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    epoch: int = Field(ge=1, le=2**52)


class Cut(Epoch):
    base: int = Field(ge=0, le=2**52)


class Query(Epoch):
    text: str = Field(min_length=1, max_length=400)
    at: str | None = Field(default=None, max_length=60)
    mode: Literal["presentation", "live"]


class Commit(Epoch):
    ticket: str = Field(max_length=100)


def conflict():
    raise HTTPException(409, "Ход уже закрыт")


def digest(key):
    return hashlib.sha256(key.encode()).hexdigest()


def create_app(db=Path(".data/sessions.sqlite"), provider=None):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    db.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(db, check_same_thread=False)
    con.row_factory = sqlite3.Row
    with con:
        con.execute("""CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY, epoch INTEGER, rev INTEGER, state TEXT,
            previous_rev INTEGER, previous TEXT, updated INTEGER)""")
        con.execute("DELETE FROM sessions WHERE updated < unixepoch()-604800")
    provider = provider or providers.configured()
    # Only the event loop touches SQLite and these dictionaries. No await during a write.
    candidates, running = {}, {}

    @app.middleware("http")
    async def same_origin(request: Request, call_next):
        origin = request.headers.get("origin")
        if origin and origin != "http://" + request.headers.get("host", ""):
            return Response(status_code=403)
        if request.method == "POST" and int(request.headers.get("content-length", "0")) > 700000:
            return Response(status_code=413)
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; font-src 'self' data:; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'"
        )
        return response

    async def auth(authorization: str = Header("")):
        key = digest(authorization.removeprefix("Bearer "))
        if not con.execute("SELECT 1 FROM sessions WHERE id=?", (key,)).fetchone():
            raise HTTPException(401)
        return key

    def snapshot(key):
        row = con.execute("SELECT * FROM sessions WHERE id=?", (key,)).fetchone()
        if row is None:
            raise HTTPException(401)
        return row

    def check(key, epoch):
        row = snapshot(key)
        if epoch != row["epoch"] or row["rev"] == epoch:
            conflict()
        return row

    def view(key):
        row = snapshot(key)
        return dict(epoch=row["epoch"], rev=row["rev"], state=json.loads(row["state"]))

    def cancel(key):
        candidates.pop(key, None)
        if task := running.pop(key, None):
            task.cancel()

    @app.get("/api/show")
    async def show():
        return dict(
            clips=CLIPS,
            prompts=PROMPTS,
            source=SOURCE,
            facts=FACTS,
            provider=provider.name,
            mic=bool(speech.whisper_path()),
        )

    @app.post("/api/session")
    async def session():
        secret = secrets.token_urlsafe(32)
        key = digest(secret)
        with con:
            con.execute(
                "INSERT INTO sessions VALUES (?,0,0,?,NULL,NULL,unixepoch())",
                (key, json.dumps(lesson.start(), ensure_ascii=False)),
            )
        return dict(key=secret, **view(key))

    @app.post("/api/current")
    async def current(key=Depends(auth)):
        return view(key)

    @app.post("/api/reset")
    async def reset(key=Depends(auth)):
        cancel(key)
        with con:
            con.execute("DELETE FROM sessions WHERE id=?", (key,))
        return await session()

    @app.post("/api/cut")
    async def cut(data: Cut, key=Depends(auth)):
        # The browser may have cut between a successful commit and receiving its reply.
        with con:
            row = snapshot(key)
            if data.epoch <= row["epoch"]:
                conflict()
            if data.base == row["rev"]:
                state = row["state"]
            elif data.base == row["previous_rev"]:
                state = row["previous"]
            else:
                conflict()
            cancel(key)
            con.execute(
                """UPDATE sessions SET epoch=?,rev=?,state=?,previous_rev=NULL,
                        previous=NULL,updated=unixepoch() WHERE id=?""",
                (data.epoch, data.base, state, key),
            )
        return view(key)

    @app.post("/api/turn")
    async def turn(data: Query, key=Depends(auth)):
        now = time.monotonic()
        row = check(key, data.epoch)
        if key in running or key in candidates:
            conflict()
        text = data.text.strip()
        if not text:
            raise HTTPException(422, "Пустой вопрос")
        state = json.loads(row["state"])
        if data.at and data.at not in state["lines"]:
            conflict()
        result = lesson.turn(state, text, at=data.at)
        via = "Сценарий"
        if (
            data.mode == "live"
            and result["lines"][0] == "unknown"
            and providers.eligible(text)
            and not isinstance(provider, providers.Scripted)
        ):
            task = running[key] = asyncio.create_task(provider.classify(text))
            try:
                hint = await asyncio.wait_for(task, timeout=8)
                if hint in providers.CODES.values():
                    result = lesson.turn(state, text, hint, at=data.at)
                via = provider.name
            except asyncio.CancelledError:
                conflict()
            except Exception:
                via = "Модель недоступна · сценарий"
            finally:
                if running.get(key) is task:
                    running.pop(key, None)
        check(key, data.epoch)
        ticket = secrets.token_urlsafe(24)
        candidates[key] = (ticket, json.dumps(result, ensure_ascii=False))
        return dict(ticket=ticket, via=via, ms=round((time.monotonic() - now) * 1000, 1))

    @app.post("/api/commit")
    async def commit(data: Commit, key=Depends(auth)):
        check(key, data.epoch)
        if key not in candidates or candidates[key][0] != data.ticket:
            conflict()
        with con:
            _, state = candidates.pop(key)
            changed = con.execute(
                """UPDATE sessions SET previous_rev=rev, previous=state,
                state=?,rev=epoch,updated=unixepoch() WHERE id=? AND epoch=? AND rev < epoch""",
                (state, key, data.epoch),
            )
            if changed.rowcount != 1:
                conflict()
        return view(key)

    @app.post("/api/listen")
    async def listen(request: Request, epoch: int, key=Depends(auth)):
        check(key, epoch)
        if key in running:
            conflict()
        if not speech.whisper_path():
            raise HTTPException(503)
        if not 6400 <= int(request.headers.get("content-length", "0")) <= 640000:
            raise HTTPException(413)
        body = await request.body()
        if len(body) % 2 or len(body) > 640000:
            raise HTTPException(422)
        check(key, epoch)
        if key in running:
            conflict()
        now = time.monotonic()
        task = running[key] = asyncio.create_task(speech.on_device(speech.transcribe, body))
        try:
            text = await asyncio.wait_for(task, timeout=18)
        except asyncio.CancelledError:
            conflict()
        except Exception:
            raise HTTPException(503, "Распознавание недоступно") from None
        finally:
            if running.get(key) is task:
                running.pop(key, None)
        check(key, epoch)
        return dict(text=text, ms=round(1000 * (time.monotonic() - now)))

    if Path("dist").is_dir():
        app.mount("/", StaticFiles(directory="dist", html=True))
    return app
