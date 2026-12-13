"""Real studio: hold real results at the network boundary, without inventing content."""

import asyncio

import httpx
from playwright.async_api import async_playwright

base = "http://127.0.0.1:8138"


async def attempt():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            channel="chrome", headless=True, args=["--autoplay-policy=no-user-gesture-required"]
        )
        page = await browser.new_page(viewport=dict(width=1280, height=800))
        page.set_default_timeout(12000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.add_init_script(
            """window.audioStarts=[];const start=AudioBufferSourceNode.prototype.start;AudioBufferSourceNode.prototype.start=function(){window.audioStarts.push(performance.now());return start.apply(this,arguments)}"""
        )

        async def click(text):
            await page.get_by_role("button", name=text, exact=True).first.click()

        async def phase(name):
            await page.locator("[data-phase=" + name + "]").wait_for(timeout=100000)

        await page.goto(base)
        if not httpx.get(base + "/api/status").json()["verified"]:
            await click("Настройки")
            await click("На Mac")
            await click("Подключить и проверить")
            await page.get_by_text("Проверка пройдена", exact=False).wait_for(timeout=50000)
            await click("Готово")
        ready = asyncio.Event()
        late = asyncio.Event()
        voice = asyncio.Event()
        release = asyncio.Event()
        seen = []

        async def hold(route):
            if not ready.is_set():
                result = await route.fetch(timeout=95000)
                assert result.ok
                ready.set()
                await late.wait()
                await route.fulfill(response=result)
            else:
                await route.continue_()

        async def sound(route):
            if not voice.is_set():
                result = await route.fetch(timeout=95000)
                assert result.ok
                voice.set()
                await release.wait()
                await route.fulfill(response=result)
            else:
                await route.continue_()

        await page.route("**/prepare", hold)
        await page.route("**/speech", sound)
        page.on("request", lambda r: seen.append(r.url) if r.url.endswith("/accept") else None)
        await click("Слушатель")
        await click("Открыть")
        await click("Начать занятие")
        await phase("generate")
        await asyncio.wait_for(ready.wait(), 100)
        await click("Задать вопрос")
        await phase("question")
        late.set()
        await page.wait_for_timeout(1000)
        assert not seen and not await page.evaluate("audioStarts.length")
        print("late scene ignored", flush=True)
        await click("Отмена")
        await asyncio.wait_for(voice.wait(), 110)
        await click("Задать вопрос")
        await phase("question")
        release.set()
        await page.wait_for_timeout(1000)
        assert (
            not await page.evaluate("audioStarts.length")
            and await page.locator(".stage").get_attribute("data-sound") == "-1"
        )
        print("late WAV ignored", flush=True)
        await click("Отмена")
        await phase("play")
        host = await page.locator(".stage").get_attribute("data-sound")
        assert host in ("0", "1")
        await page.locator('.stage[data-sound="' + ("0" if host == "1" else "1") + '"]').wait_for(
            timeout=55000
        )
        print("speaker changed", host, await page.evaluate("audioStarts.length"), flush=True)
        await click("Звук")
        await click("Звук")
        await page.get_by_label("Громкость").press("ArrowLeft")
        if await page.get_by_label("На весь экран").count():
            await click("На весь экран")
            await click("Выйти из полноэкранного режима")
        await click("Задать вопрос")
        await phase("question")
        starts = await page.evaluate("audioStarts.length")
        await page.wait_for_timeout(4500)
        assert (
            starts == await page.evaluate("audioStarts.length")
            and await page.locator(".stage").get_attribute("data-sound") == "-1"
        )
        await click("Завершить")
        await click("Сохранить и выйти")
        await page.locator(".home").wait_for()
        await page.reload()
        await click("Продолжить")
        await phase("play")
        await click("Пауза")
        await click("В библиотеку")
        await click("Настройки")
        await click("Отключить")
        await page.get_by_text("Отключено", exact=True).wait_for()
        await click("Готово")
        assert httpx.get(base + "/api/status").json()["provider"] == "off"
        assert not errors, errors
        print("paused, resumed, disconnected", flush=True)
        await browser.close()


asyncio.run(attempt())
