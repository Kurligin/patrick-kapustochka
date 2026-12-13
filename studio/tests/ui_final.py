"""Exercise the local provider settings, document drop, program and real quote panel."""

from pathlib import Path

from playwright.sync_api import sync_playwright

base = "http://127.0.0.1:8138"
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    p = browser.new_page(viewport=dict(width=1360, height=820))
    errors = []
    p.set_default_timeout(12000)
    p.on("pageerror", lambda e: errors.append(str(e)))

    def click(text):
        p.get_by_role("button", name=text, exact=True).first.click()

    def snap(name):
        p.wait_for_timeout(200)
        p.screenshot(path=Path(".work") / (name + ".png"), full_page=True)
        assert p.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

    def phase(name):
        p.locator("[data-phase=" + name + "]").wait_for(timeout=100000)

    try:
        p.goto(base)
        click("Настройки")
        click("OpenAI API")
        click("Загрузить модели")
        p.get_by_text("Введите ключ API", exact=False).wait_for()
        click("На Mac")
        click("Подключить и проверить")
        p.get_by_text("Проверка пройдена", exact=False).wait_for(timeout=50000)
        click("Готово")
        print("Key absent, local success")
        click("Создать курс")
        data = p.evaluate_handle(
            """() => {let d=new DataTransfer();d.items.add(new File(['Курс для отдела продаж. Покупатель должен предъявить бумажный талон при возврате.'], 'Заявки.txt',{type:'text/plain'}));return d}"""
        )
        p.locator(".drop").dispatch_event("drop", {"dataTransfer": data})
        p.get_by_text("Заявки.txt", exact=True).wait_for()
        click("Читать")
        p.get_by_label("Найти в тексте").fill("талон")
        assert p.locator(".sources article").count() == 1
        click("Закрыть")
        click("Библиотека")
        click("Остаться")
        click("Библиотека")
        click("Выйти")
        print("Drop + text retrieval")
        click("Слушатель")
        click("Открыть")
        click("Материалы")
        p.get_by_role("dialog", name="Материалы курса").get_by_role(
            "button", name="Закрыть"
        ).click()
        click("Начать занятие")
        phase("generate")
        click("Проверка")
        phase("test")
        p.get_by_label("Ваш ответ").fill(
            "Проверяю, что субстрат полностью высох. Только тогда погружаю горшок в воду на восемь минут, не мочу листья. Даю стечь. Возвращаю на восточное окно и записываю дату в журнал."
        )
        click("Проверить ответ")
        phase("feedback")
        p.locator("blockquote").wait_for()
        snap("verdict")
        p.set_viewport_size(dict(width=390, height=844))
        snap("verdictPhone")
        p.set_viewport_size(dict(width=1040, height=750))
        print(p.locator(".caption").inner_text()[:380])
        click("Завершить занятие")
        phase("end")
        p.locator("blockquote").wait_for()
        click("В библиотеку")
        assert not errors, errors
        print("OK real quiz")
    except Exception:
        print(errors, p.locator("body").inner_text()[:860])
        snap("failedUi")
        raise
    finally:
        browser.close()
