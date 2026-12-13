"""Playwright: real local AI, local media, microphone fed from real Silero output."""

import wave
from pathlib import Path

from playwright.sync_api import sync_playwright

out = Path(".work")
with wave.open(str(out / "mic.wav"), "wb") as sound:
    sound.setparams((1, 2, 16000, 0, "NONE", ""))
    sound.writeframes(bytes(32000) + (out / "kseniya.pcm").read_bytes() + bytes(32000))
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        channel="chrome",
        headless=True,
        args=[
            "--autoplay-policy=no-user-gesture-required",
            "--use-fake-device-for-media-stream",
            "--use-fake-ui-for-media-stream",
            "--use-file-for-fake-audio-capture=" + str((out / "mic.wav").resolve()),
        ],
    )
    p = browser.new_page(viewport=dict(width=1400, height=900))
    p.set_default_timeout(12000)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("console", lambda m: print("CONSOLE", m.text[:140]) if m.type == "error" else None)

    def shot(name):
        p.wait_for_timeout(300)
        p.screenshot(path=out / (name + ".png"), full_page=True)
        print(
            name,
            p.evaluate(
                "[document.documentElement.scrollWidth,window.innerWidth,document.documentElement.scrollHeight]"
            ),
            flush=True,
        )
        assert p.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), name

    def click(text):
        print("click", text, flush=True)
        p.get_by_role("button", name=text, exact=True).first.click()

    def phase(name):
        print("want", name, flush=True)
        p.locator("[data-phase=" + name + "]").wait_for(timeout=125000)

    def size(w, h):
        p.set_viewport_size(dict(width=w, height=h))

    try:
        p.goto("http://127.0.0.1:8138")
        click("Настройки")
        click("На Mac")
        click("Подключить и проверить")
        p.get_by_text("Проверка пройдена", exact=False).wait_for(timeout=50000)
        shot("local")
        click("Готово")
        shot("library")
        click("Редактировать")
        shot("program")
        click("03Ведущие" if False else "03 Ведущие")
        shot("cast")
        click("Библиотека")
        click("Слушатель")
        click("Открыть")
        shot("detail")
        click("Начать занятие")
        shot("generating")
        phase("play")
        shot("air")
        click("Пауза")
        phase("pause")
        shot("airpause")
        size(390, 844)
        shot("airmobile")
        size(1400, 900)
        click("Продолжить")
        phase("play")
        p.wait_for_timeout(520)
        click("Задать вопрос")
        phase("question")
        shot("interrupt")
        p.wait_for_timeout(1600)
        assert p.locator(".stage").get_attribute("data-sound") == "-1"
        click("Записать вопрос")
        phase("mic")
        p.wait_for_timeout(6100)
        click("Остановить запись")
        phase("question")
        print("STT", p.locator("textarea").input_value(), flush=True)
        p.locator("textarea").fill(
            "Можно ли подробнее разобрать первый шаг на новом примере? Давайте углубимся в него."
        )
        click("Отправить вопрос")
        phase("play")
        shot("answer")
        click("Пауза")
        p.locator(".airTabs button").first.click()
        shot("route")
        click("Закрыть")
        click("Текст эфира")
        shot("log")
        click("Закрыть")
        click("Источники")
        shot("sources")
        click("Закрыть")
        click("Текст")
        click("Продолжить")
        phase("read")
        click("Дальше")
        phase("read")
        shot("silent")
        click("Проверка")
        phase("test")
        shot("check")
        p.locator("textarea").fill(
            "Проверяю, что субстрат полностью высох. Погружаю горшок в воду на восемь минут, не мочу листья, даю воде полностью стечь. Возвращаю на восточное окно и записываю дату в журнал оранжереи."
        )
        click("Проверить ответ")
        phase("feedback")
        shot("feedback")
        click("Завершить занятие")
        phase("end")
        shot("report")
        click("Конспект")
        click("В библиотеку")
        shot("resume")
        assert not errors, errors
    except Exception:
        print("PAGE", p.locator("body").inner_text()[:1000], errors, flush=True)
        shot("problem")
        raise
    finally:
        browser.close()
