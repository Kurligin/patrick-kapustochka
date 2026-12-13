"""Local Chrome acceptance. No real microphone, external model requests or user profile."""

import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

url = os.getenv("STUDIO_URL", "http://127.0.0.1:8765")
art = Path(".work")
art.mkdir(exist_ok=True)


def start(page):
    page.set_default_timeout(5000)
    page.add_init_script("""
    window.audioLog=[]; window.peak=0; window.voiceStopped=false
    const proto=AudioBufferSourceNode.prototype, start=proto.start, stop=proto.stop;
    proto.start=function(t,offset,...args){
        window.audioLog.push(['start',this.buffer.duration, offset,performance.now()]);
        const meter=this.context.createAnalyser();this.connect(meter);const buf=new Float32Array(512)
        const id=setInterval(()=>{meter.getFloatTimeDomainData(buf);window.peak=Math.max(window.peak,...buf)},30)
        this.addEventListener('ended',()=>clearInterval(id));return start.call(this,t,offset,...args)
    };
    proto.stop=function(...args){window.audioLog.push(['stop',this.buffer.duration,performance.now()]);return stop.apply(this,args)};
    const finish=MediaStreamTrack.prototype.stop;
    MediaStreamTrack.prototype.stop=function(){window.voiceStopped=true;return finish.call(this)}
    """)
    page.goto(url, wait_until="networkidle")
    widths = page.locator(".portrait").evaluate_all(
        "(imgs)=>imgs.map(img=>img.naturalWidth&&img.clientWidth)"
    )
    assert len(widths) == 2 and min(widths) > 110, widths
    expect(button(page, "Начать эфир")).to_be_visible()


def wait(p, predicate):
    for _ in range(80):
        if p.evaluate(predicate):
            return
        p.wait_for_timeout(50)
    raise AssertionError(predicate)


def button(page, name):
    return page.get_by_role("button", name=name, exact=True)


def click(page, name):
    button(page, name).click()


def status(p, v, timeout=5000):
    expect(p.locator(".studio")).to_have_attribute("data-status", v, timeout=timeout)


def check(p, v):
    expect(p.locator(".studio")).to_have_attribute("data-ask", v)


def ask(p, q):
    f = p.get_by_role("textbox")
    f.click()
    f.fill(q)
    f.press("Enter")


def right(p, n=1):
    for _ in range(n):
        click(p, "Следующая реплика")


def title(p, v):
    expect(p.locator(".program h2")).to_contain_text(v)


def screen(p, name):
    p.wait_for_timeout(450)
    p.screenshot(path=art / (name + ".png"), full_page=True)


def accepted(pw):
    browser = pw.chromium.launch(channel="chrome", headless=True)
    errors = []
    web = []
    p = browser.new_page(viewport={"width": 1366, "height": 768})
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("console", lambda msg: errors.append(msg.text[:120]) if msg.type == "error" else None)
    p.on(
        "request",
        lambda r: (
            web.append(r.url)
            if r.url.startswith("http") and not r.url.startswith(url + "/")
            else None
        ),
    )
    start(p)
    click(p, "На весь экран")
    wait(p, "document.fullscreenElement!==null")
    click(p, "Выйти из полного экрана")
    wait(p, "document.fullscreenElement===null")
    click(p, "Начать эфир")
    status(p, "playing")
    title(p, "Клиент просит")
    wait(p, "window.peak>0.01")
    p.wait_for_timeout(550)
    click(p, "Пауза")
    status(p, "paused")
    click(p, "Воспроизвести")
    wait(p, "audioLog.length>=3")
    log = p.evaluate("audioLog")
    print("Web Audio:", log, "peak", p.evaluate("peak"))
    assert log[1][0] == "stop" and log[2][2] > 0.45
    expect(p.locator("main")).to_have_attribute("data-speaker", "max", timeout=8000)
    wait(p, "audioLog.length>=4")
    p.locator(".composer input").click()
    status(p, "edit")
    assert p.evaluate("audioLog.at(-1)[0]") == "stop"
    screen(p, "listen")
    caption = "А если доставка быстрая?"
    ask(p, caption)
    check(p, "clarify")
    title(p, "Что значит")
    click(p, "Пока не знаю")
    title(p, "Пока не будем")
    right(p)
    click(p, "Это название услуги")
    check(p, "confirm")
    click(p, "Исправить этот заказ")
    check(p, "regularCase")
    title(p, "отзываю")
    expect(p.locator(".timeline s")).to_have_text("Где кнопка?")
    right(p)
    title(p, "изменить дату нельзя")
    p.locator(".rule").click()
    status(p, "paused")
    expect(p.locator("blockquote.highlight")).to_contain_text("клику")
    click(p, "Закрыть")
    right(p, 2)
    title(p, "курьер едет быстро")
    screen(p, "practice")
    click(p, "Перенос невозможен")
    title(p, "слишком рано")
    right(p)
    click(p, "Проверить даты")
    check(p, "regularWhy")
    ask(p, "Услуга обычная, скорость не важна")
    check(p, "done")
    right(p, 2)
    status(p, "waiting")
    p.get_by_text("Мой итог", exact=True).click()
    expect(p.locator("dialog")).to_contain_text("слишком рано")
    screen(p, "memo")
    click(p, "Закрыть")
    p.reload(wait_until="networkidle")
    check(p, "done")
    status(p, "waiting")
    click(p, "Начать заново")
    status(p, "ready")
    check(p, "buttonCase")
    print(
        "OK fullscreen, pause, active speaker, cut, clarification, correction, source, retry, justification, recap, refresh, reset"
    )
    ask(p, "А что если в заказе написано «Быстрая доставка»?")
    check(p, "return")
    right(p, 2)
    click(p, "Вернуться к заказу")
    check(p, "buttonCase")
    title(p, "первому заказу")
    ask(p, "Можно вернуть товар?")
    title(p, "не нашла ответа")
    ask(p, "Что делать если кнопки нет?")
    check(p, "missingCase")
    title(p, "напиши в поддержку")
    right(p)
    click(p, "Написать в поддержку")
    check(p, "fastCase")
    right(p)
    click(p, "Перенос невозможен")
    check(p, "fastWhy")
    click(p, "Это название услуги")
    check(p, "done")
    click(p, "Начать заново")
    status(p, "ready")
    ask(p, "Курьер просто очень быстро едет")
    title(p, "Скорость курьера")
    ask(p, "Чем отличается быстрая доставка от обычной?")
    title(p, "В одном заказе")
    screen(p, "compare")
    click(p, "Маршрут")
    screen(p, "route")
    click(p, "Закрыть")
    click(p, "Начать заново")
    status(p, "ready")
    print("OK original branch, unknown, alternative action, named exception, speed, compare")
    p.add_init_script(
        """navigator.mediaDevices.getUserMedia=async()=>{throw new DOMException('blocked','NotAllowedError')}"""
    )
    p.reload(wait_until="networkidle")
    click(p, "Спросить голосом")
    expect(p.locator(".message")).to_contain_text(
        "Нет доступа"
        if p.request.get(url + "/api/show").json()["mic"]
        else "Распознавание недоступно"
    )
    ask(p, "быстрая?")
    check(p, "clarify")
    other = browser.new_page()
    start(other)
    check(other, "buttonCase")
    other.close()
    p.bring_to_front()
    check(p, "clarify")
    p.route("**/api/commit", lambda route: delay_commit(route, p))
    click(p, "Это название услуги")
    status(p, "edit")
    p.unroute("**/api/commit")
    ask(p, "Курьер едет быстро")
    title(p, "Скорость курьера")
    check(p, "buttonCase")
    p.reload(wait_until="networkidle")
    check(p, "buttonCase")
    title(p, "Скорость курьера")
    click(p, "Начать заново")
    status(p, "ready")
    assert not errors, errors
    assert not web, web
    print(
        "OK mic denial, two contexts, late commit cancelled, no internet in presentation, no JS errors"
    )
    if p.request.get(url + "/api/show").json()["provider"].startswith("Qwen"):
        p.locator(".mode").click()
        p.locator(".modes button").last.click()
        ask(p, "Мне бы иллюстрацию из жизни")
        status(p, "playing", 13000)
        print("Live:", p.locator(".message").inner_text(), p.locator(".speech h2").inner_text())
        if "недоступна" in p.locator(".message").inner_text():
            ask(p, "Мне бы иллюстрацию из жизни")
            status(p, "playing", 13000)
        title(p, "Представь два заказа")
        expect(p.locator(".message")).to_contain_text("Qwen")
    browser.close()


def delay_commit(route, p):
    response = route.fetch()
    assert response.ok
    p.locator(".composer input").click()
    route.fulfill(response=response)


def voice(pw):
    wav = Path(__file__).with_name("question.wav")
    browser = pw.chromium.launch(
        channel="chrome",
        headless=True,
        args=[
            "--use-fake-device-for-media-stream",
            "--use-file-for-fake-audio-capture=" + str(wav.resolve()) + "%noloop",
            "--use-fake-ui-for-media-stream",
        ],
    )
    p = browser.new_page()
    start(p)
    if not wav.exists() or not p.request.get(url + "/api/show").json()["mic"]:
        print("SKIP no local Whisper / wav")
        browser.close()
        return
    click(p, "Начать эфир")
    wait(p, "window.peak>0.01")
    click(p, "Спросить голосом")
    status(p, "recording")
    p.wait_for_timeout(2900)
    click(p, "Остановить запись")
    status(p, "transcribing")
    t = time.perf_counter()
    status(p, "edit", 23000)
    text = p.get_by_role("textbox").input_value()
    print(
        "Whisper fake mic:",
        text,
        p.locator(".message").inner_text(),
        round(time.perf_counter() - t, 2),
    )
    assert p.evaluate("voiceStopped") and "доставк" in text.lower() and "быстр" in text.lower()
    click(p, "Отправить")
    check(p, "clarify")
    browser.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        accepted(pw)
        voice(pw)
