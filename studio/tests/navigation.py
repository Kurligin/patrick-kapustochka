"""Run on a test copy of a live course with an inbox and at least one result."""

import re

from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    p = browser.new_page(viewport=dict(width=1220, height=790))
    p.set_default_timeout(6200)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))

    def click(text):
        print(text, flush=True)
        p.get_by_role("button", name=text, exact=True).first.click()

    try:
        p.goto("http://127.0.0.1:8138")
        click("Удалить курс")
        click("Отмена")
        click("Редактировать")
        headers = p.locator(".topic > summary")
        headers.first.click()
        original = headers.all_inner_texts()
        click("Ниже")
        assert original != headers.all_inner_texts()
        headers.nth(1).click()
        p.locator(".topic").nth(1).get_by_role("button", name="Выше", exact=True).click()
        assert original == headers.all_inner_texts()
        click("Удалить тему")
        click("Отменить правку")
        p.get_by_role("button", name=re.compile("Вопросы автору")).first.click()
        click("Дополнить материалы")
        p.get_by_label("Содержимое").fill(
            "Проверенный ответ автора добавляется как отдельный документ."
        )
        click("Добавить материал")
        p.get_by_text("Ответ автора 1.txt", exact=True).first.wait_for()
        click("Сохранить черновик")
        p.get_by_text("Сохранено", exact=True).first.wait_for()
        click("Библиотека")
        click("Слушатель")
        p.locator("summary").first.click()
        click("Результат")
        click("На весь экран")
        p.wait_for_function("!!document.fullscreenElement")
        click("Выйти из полноэкранного режима")
        p.wait_for_function("!document.fullscreenElement")
        click("В библиотеку")
        click("Автор")
        click("Создать курс")
        p.get_by_role("button", name=re.compile("Взять пример")).first.click()
        click("Анализ AI")
        p.locator("dialog").first.wait_for()
        click("Готово")
        assert not errors, errors
        print("Navigation OK")
    except Exception:
        print(p.locator("body").inner_text()[:940], errors)
        raise
    finally:
        browser.close()
