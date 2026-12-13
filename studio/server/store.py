import json
import sqlite3
import time
import uuid
from contextlib import closing, contextmanager

from fastapi import HTTPException

from .auth import ROOT

DB = ROOT / "studio.sqlite"


@contextmanager
def db():
    with closing(sqlite3.connect(DB)) as c, c:
        c.execute("PRAGMA foreign_keys=ON")
        c.execute(
            "CREATE TABLE IF NOT EXISTS items (id TEXT PRIMARY KEY, parent TEXT REFERENCES items(id) ON DELETE CASCADE, rev INTEGER, data TEXT, updated REAL)"
        )
        c.execute("BEGIN IMMEDIATE")
        yield c


def unpack(row):
    return dict(json.loads(row[3]), id=row[0], rev=row[2], updated=row[4])


def check(row, rev):
    if rev != row["rev"]:
        raise HTTPException(409, "Новая версия уже сохранена. Откройте её из библиотеки.")


def get(c, key, session=False):
    row = c.execute("SELECT * FROM items WHERE id=?", (key,)).fetchone()
    if not row or bool(row[1]) != session:
        raise HTTPException(404, "Запись не найдена в библиотеке.")
    return unpack(row)


def put(c, data):
    now = time.time()
    if "id" not in data:
        data.update(rev=0, id=uuid.uuid4().hex)
        c.execute(
            "INSERT INTO items VALUES (?,?,?,?,?)",
            (data["id"], data.get("cid"), 0, json.dumps(data, ensure_ascii=False), now),
        )
    else:
        data["rev"] += 1
        c.execute(
            "UPDATE items SET rev=?,data=?,updated=? WHERE id=?",
            (data["rev"], json.dumps(data, ensure_ascii=False), now, data["id"]),
        )
    data["updated"] = now
    return data


def library():
    out = []
    sessions = []
    with db() as c:
        for row in c.execute("SELECT * FROM items ORDER BY updated DESC"):
            item = unpack(row)
            if row[1]:
                sessions.append(
                    {
                        **{
                            k: item[k]
                            for k in ("id", "cid", "version", "updated", "ended", "preview")
                        },
                        "title": item["course"]["plan"]["title"],
                        "done": sum(t["key"] in item["done"] for t in item["queue"]),
                        "count": len(item["queue"]),
                    }
                )
            else:

                def info(d):
                    if not d:
                        return None
                    plan = d["plan"]
                    topics = plan["topics"] if plan else []
                    return dict(
                        title=(plan["title"] if plan else "")
                        or d["settings"]["title"]
                        or d["docs"][0]["name"],
                        summary=plan["summary"] if plan else "",
                        minutes=sum(t["minutes"] for t in topics),
                        topics=len(topics),
                        docs=len(d["docs"]),
                    )

                out.append(
                    {
                        **{k: item[k] for k in ("id", "version", "updated", "changed", "inbox")},
                        "draft": info(item["draft"]),
                        "published": info(item["published"]),
                    }
                )
    return dict(courses=out, sessions=sessions)
