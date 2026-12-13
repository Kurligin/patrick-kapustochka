"""Realtime pitch rehearsal. No seeks, default speed, only real browser interactions."""

from browser import *

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    p = browser.new_page(viewport={"width": 1440, "height": 900})
    start(p)
    screen(p, "studio")

    def until(fragment):
        expect(p.locator(".program h2")).to_contain_text(fragment, timeout=30000)
        print(round(time.monotonic() - t, 1), fragment)

    t = time.monotonic()
    click(p, "Начать эфир")
    until("«Изменить»")
    p.wait_for_timeout(3100)
    p.locator(".composer input").click()
    p.wait_for_timeout(600)
    screen(p, "third-chair")
    p.get_by_role("textbox").press_sequentially("А если доставка быстрая?", delay=95)
    p.keyboard.press("Enter")
    until("Что значит")
    status(p, "waiting", 10000)
    click(p, "Это название услуги")
    until("Что меняем")
    status(p, "waiting", 10000)
    click(p, "Исправить этот заказ")
    until("отзываю")
    p.wait_for_timeout(1100)
    screen(p, "withdrawn")
    until("изменить дату нельзя")
    p.wait_for_timeout(800)
    screen(p, "rule")
    until("курьер едет быстро")
    status(p, "waiting", 11000)
    click(p, "Проверить даты")
    until("Почему стоит")
    status(p, "waiting", 7000)
    p.get_by_role("textbox").press_sequentially("Услуга обычная, быстро едет курьер.", delay=60)
    p.keyboard.press("Enter")
    until("Сначала услуга")
    p.get_by_text("Мой итог", exact=True).click()
    expect(p.locator("dialog")).to_contain_text("Практика пройдена")
    print(
        "Pitch OK, elapsed",
        round(time.monotonic() - t, 1),
        "audio starts",
        p.evaluate('audioLog.filter(x=>x[0]==="start").length'),
    )
    browser.close()
