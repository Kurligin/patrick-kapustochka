"""Playwright smoke on an empty isolated server at 8139. No paid inference."""

from pathlib import Path

from playwright.sync_api import sync_playwright

out = Path(".work")
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        channel="chrome", headless=True, args=["--autoplay-policy=no-user-gesture-required"]
    )
    p = browser.new_page(viewport=dict(width=1440, height=920), reduced_motion="reduce")
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))

    def shot(name):
        p.wait_for_timeout(350)
        p.screenshot(path=out / (name + ".png"), full_page=True)
        assert p.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), name

    def click(text):
        p.get_by_role("button", name=text, exact=True).first.click(timeout=5500)

    p.goto("http://127.0.0.1:8139")
    shot("home")
    click("Настройки")
    shot("settings")
    click("Готово")
    click("Создать курс")
    shot("new")
    click("Вставить текст")
    assert p.locator("textarea").count() > 0
    assert not errors, errors
