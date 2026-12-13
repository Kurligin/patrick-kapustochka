"""Exercise the editor end to end on the test database; never write to the user's DB."""

from pathlib import Path

from playwright.sync_api import sync_playwright

out = Path(".work")
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        channel="chrome", headless=True, args=["--autoplay-policy=no-user-gesture-required"]
    )
    p = browser.new_page(viewport=dict(width=390, height=844))
    errors = []
    p.set_default_timeout(10000)
    p.on("pageerror", lambda e: errors.append(str(e)))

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
        assert p.evaluate("document.documentElement.scrollWidth<=window.innerWidth"), name

    def click(text):
        print("click", text, flush=True)
        p.get_by_role("button", name=text, exact=True).first.click()

    def size(w, h):
        p.set_viewport_size(dict(width=w, height=h))

    def wait():
        p.locator(".busy").wait_for(state="hidden", timeout=200000)
        assert p.locator("[role=alert]").count() == 0, p.locator("body").inner_text()[:1000]

    try:
        p.goto("http://127.0.0.1:8138")
        shot("libraryMobile")
        click("Создать курс")
        shot("newMobile")
        click("Вставить текст")
        p.get_by_label("Содержимое").fill(
            "Мастерская печати. Макет отправляйте в типографию в формате PDF. Оставляйте вылеты по три миллиметра со всех сторон. Перед печатью тиража получите письменное согласование пробного экземпляра от клиента."
        )
        click("Добавить материал")
        p.get_by_text("Извлечено", exact=False).first.wait_for()
        shot("loadedMobile")
        size(1300, 830)
        p.locator("input[type=file]").set_input_files(
            [
                dict(name="error.pdf", mimeType="application/pdf", buffer=b"not pdf"),
                dict(
                    name="files.md",
                    mimeType="text/plain",
                    buffer="Пробная страница печатается в одном экземпляре.".encode(),
                ),
            ]
        )
        p.get_by_text("files.md", exact=True).first.wait_for()
        shot("extract")
        click("Скрыть ошибку")
        click("Удалить files.md")
        click("Читать")
        click("Закрыть")
        click("Далее")
        p.get_by_label("Длительность").fill("3")
        shot("settingsCourse")
        click("Далее")
        click("Аналитик и скептик")
        click("Проверить голос")
        click("Сгенерировать курс")
        wait()
        shot("newProgram")
        click("Сохранить черновик")
        wait()
        click("Библиотека")
        click("Редактировать")
        p.get_by_placeholder("Например: сократи", exact=False).fill(
            "Измени название курса на «Школа печати» и удели отдельную тему сдаче тиража."
        )
        click("Переработать")
        wait()
        shot("diff")
        click("Применить")
        click("Отменить правку")
        p.locator("details.topic summary").first.click()
        p.locator(".topicTop input").first.fill("Подготовка макета")
        click("Проверить источники · 1")
        click("Закрыть")
        click("Добавить тему")
        p.locator("details.topic>summary").last.click()
        p.locator("details.topic").last.get_by_text("Удалить тему").click()
        click("Предпросмотр")
        p.locator(".studio").wait_for()
        click("В библиотеку")
        click("Редактировать")
        click("Опубликовать")
        click("В библиотеку")
        shot("published")
        click("Удалить курс")
        click("Удалить")
        p.get_by_role("dialog").wait_for(state="hidden")
        print("FINISHED", errors)
        assert not errors, errors
    except Exception:
        print("PAGE", p.locator("body").inner_text()[:1000], errors, flush=True)
        shot("authorProblem")
        raise
    finally:
        browser.close()
