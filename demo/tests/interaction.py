"""Camera and input details in a second isolated Chrome session."""

from browser import *

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    p = browser.new_page(viewport={"width": 1366, "height": 768})
    start(p)
    p.evaluate(
        """window.angles=[];new MutationObserver((rows)=>rows.forEach(x=>angles.push(x.target.src))).observe(document.querySelector('.lera .portrait'),{attributes:true, attributeFilter:['src']})"""
    )
    click(p, "Начать эфир")
    right(p, 5)
    check(p, "buttonCase")
    title(p, "Где проверить")
    p.wait_for_timeout(600)
    p.get_by_role("textbox").click()
    title(p, "Где проверить")
    status(p, "edit")
    assert len(set(p.evaluate("angles"))) >= 4
    ask(p, "В данных заказа")
    right(p)
    check(p, "fastCase")
    click(p, "Источник")
    expect(p.locator(".highlight")).to_contain_text("клику")
    click(p, "Закрыть")
    click(p, "Перенос невозможен")
    check(p, "fastWhy")
    p.get_by_role("textbox").click()
    title(p, "Почему")
    screen(p, "answering")
    p.get_by_role("textbox").fill("Это название услуги")
    p.keyboard.press("Enter")
    check(p, "done")
    right(p, 2)
    assert not p.locator(".message button").count()
    click(p, "Начать заново")
    status(p, "ready")
    p.wait_for_timeout(500)
    p.emulate_media(reduced_motion="reduce")
    p.evaluate("angles.length=0")
    ask(p, "А если доставка быстрая?")
    check(p, "clarify")
    p.wait_for_timeout(600)
    assert len(set(p.evaluate("angles"))) == 1, p.evaluate("angles")
    p.locator(".composer input").click()
    title(p, "Что значит")
    p.keyboard.press("Escape")
    click(p, "Это название услуги")
    check(p, "confirm")
    click(p, "Исправить этот заказ")
    check(p, "regularCase")
    right(p, 3)
    title(p, "курьер едет быстро")
    click(p, "Источник")
    expect(p.locator(".highlight")).to_contain_text("Изменить")
    click(p, "Закрыть")
    p.get_by_role("textbox").click()
    title(p, "курьер едет быстро")
    expect(p.locator(".stop.current")).to_contain_text("Тип доставки")
    screen(p, "answering2")
    p.keyboard.press("Escape")
    for w, h in [
        (1440, 900),
        (1280, 720),
        (1024, 768),
        (820, 1180),
        (768, 1024),
        (390, 844),
        (360, 700),
        (320, 620),
    ]:
        p.set_viewport_size(dict(width=w, height=h))
        p.wait_for_timeout(130)
        assert p.evaluate("document.documentElement.scrollWidth===innerWidth"), w
        boxes = p.evaluate(
            """() => ['.program','.timeline','.deck','.answers'].map(sel=>document.querySelector(sel).getBoundingClientRect())"""
        )
        assert boxes[3]["bottom"] < boxes[1]["top"] and boxes[2]["right"] <= w, (w, boxes)
        if w in (1280, 768, 390):
            screen(p, "new" + str(w))
    print(
        "OK camera path, sticky task, focus/escape, active source, reduced motion, widths 320–1440"
    )
    browser.close()
