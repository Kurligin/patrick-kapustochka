import asyncio
import secrets
import time

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from . import ai
from . import lesson as ls
from . import store as st

api = APIRouter(prefix="/api")
tickets = {}


class Revision(BaseModel):
    rev: int


class Ticket(Revision):
    ticket: str


class Start(BaseModel):
    preview: bool = False


class Gap(Revision):
    index: int


async def watched(req, coro):
    work = asyncio.create_task(coro)
    try:
        while not work.done():
            await asyncio.wait({work}, timeout=0.25)
            if await req.is_disconnected():
                raise HTTPException(499, "Запрос отменён.")
        return work.result()
    finally:
        if not work.done():
            work.cancel()


@api.post("/design")
async def design(req: Request, d: ls.Design):
    return await watched(req, ls.design(d))


@api.get("/library")
async def library():
    return st.library()


@api.post("/courses")
async def create(d: ls.Draft):
    with st.db() as c:
        return st.put(
            c, dict(draft=d.data(draft=True), published=None, version=0, inbox=[], changed=True)
        )


@api.get("/courses/{cid}")
async def course(cid: str):
    with st.db() as c:
        return st.get(c, cid)


@api.put("/courses/{cid}")
async def edit(cid: str, d: ls.Draft):
    with st.db() as c:
        row = st.get(c, cid)
        st.check(row, d.rev)
        draft = d.data(draft=True)
        row.update(draft=draft, changed=draft != row["published"])
        return st.put(c, row)


@api.delete("/courses/{cid}")
async def delete(cid: str):
    with st.db() as c:
        st.get(c, cid)
        c.execute("DELETE FROM items WHERE id=?", (cid,))
        return {"ok": True}


@api.post("/courses/{cid}/publish")
async def publish(cid: str, d: Revision):
    with st.db() as c:
        row = st.get(c, cid)
        st.check(row, d.rev)
        if not row["draft"]["plan"]:
            raise HTTPException(409, "Нет программы для публикации.")
        ls.Draft.model_validate(row["draft"]).data()
        row.update(published=row["draft"], changed=False, version=row["version"] + 1)
        return st.put(c, row)


@api.post("/courses/{cid}/start")
async def start(cid: str, d: Start):
    with st.db() as c:
        row = st.get(c, cid)
        data = row["draft"] if d.preview else row["published"]
        if not data or not data["plan"]:
            raise HTTPException(409, "Сначала опубликуйте курс.")
        ls.Draft.model_validate(data).data()
        return st.put(c, ls.new_session(data, cid, row["version"], d.preview))


@api.get("/sessions/{sid}")
async def session(sid: str):
    with st.db() as c:
        return st.get(c, sid, True)


@api.post("/sessions/{sid}/prepare")
async def prepare(req: Request, sid: str, d: ls.Ask):
    s = await session(sid)
    st.check(s, d.rev)
    if d.ahead:
        if d.op != "lesson" or not s["scene"] or ai.link.provider != "local":
            raise HTTPException(409, "Не предусмотрена подготовка наперёд.")
        while s["scene"]:
            ls.move(s, ls.Move(op="heard", rev=s["rev"]))
            s["rev"] += 1
        d.rev = s["rev"]
    result = await watched(req, ls.prepare(s, d))
    now = time.monotonic()
    for key in list(tickets):
        if tickets[key][0] < now:
            tickets.pop(key)
    if len(tickets) > 64:
        tickets.pop(next(iter(tickets)))
    key = secrets.token_urlsafe(24)
    tickets[key] = (
        now + 180,
        sid,
        d,
        result,
        (
            s["pos"],
            s["queue"][min(s["pos"], len(s["queue"]) - 1)]["played"],
            len(s["log"]),
            s["ended"],
        ),
    )
    return dict(ticket=key)


@api.post("/sessions/{sid}/accept")
async def accept(sid: str, t: Ticket):
    with st.db() as c:
        s = st.get(c, sid, True)
        st.check(s, t.rev)
        data = tickets.pop(t.ticket, None)
        if (
            not data
            or data[0] < time.monotonic()
            or data[1] != sid
            or data[2].connection != ai.link.id
        ):
            raise HTTPException(409, "Ответ устарел. Повторите запрос.")
        _, _, d, result, expected = data
        st.check(s, d.rev)
        fingerprint = (
            s["pos"],
            s["queue"][min(s["pos"], len(s["queue"]) - 1)]["played"],
            len(s["log"]),
            s["ended"],
        )
        if fingerprint != expected or s["ended"]:
            raise HTTPException(409, "План изменился, повторите запрос.")
        ls.accept(s, d, result)
        return st.put(c, s)


@api.post("/sessions/{sid}/move")
async def move(sid: str, m: ls.Move):
    with st.db() as c:
        s = st.get(c, sid, True)
        st.check(s, m.rev)
        ls.move(s, m)
        return st.put(c, s)


@api.post("/sessions/{sid}/send")
async def send(sid: str, d: Gap):
    with st.db() as c:
        s = st.get(c, sid, True)
        st.check(s, d.rev)
        if not 0 <= d.index < len(s["gaps"]):
            raise HTTPException(404, "Вопрос не найден.")
        gap = s["gaps"][d.index]
        if not gap["sent"]:
            row = st.get(c, s["cid"])
            gap["sent"] = True
            row["inbox"].append(dict(text=gap["text"], version=s["version"]))
            st.put(c, row)
        return st.put(c, s)
