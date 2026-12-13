"""Submit contrasting answers to the same generated question, locally, without writing results."""

import asyncio

from server import ai, lesson, store


async def test():
    await ai.connect(ai.Config(provider="local", test=True))
    try:
        course = next(c for c in store.library()["courses"] if "орхиде" in c["draft"]["title"])
        with store.db() as db:
            snap = store.get(db, course["id"])["published"]
        s = lesson.new_session(snap, course["id"], 1, False)

        async def generate(op, text=""):
            request = lesson.Ask(connection=ai.link.id, rev=0, op=op, text=text)
            result = await lesson.prepare(s, request)
            print(op, result, flush=True)
            return result

        s["quiz"] = await generate("quiz")
        for a in (
            "Проверяю, что субстрат полностью высох. Только тогда погружаю горшок в воду на восемь минут, не мочу листья. Даю воде полностью стечь. Возвращаю на восточное окно и записываю дату в журнал оранжереи.",
            "Не проверяю, поливаю каждый час, держу в воде весь день и не записываю ничего.",
        ):
            await generate("grade", a)
    finally:
        await ai.shutdown()


asyncio.run(test())
