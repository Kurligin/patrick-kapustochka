"""Проверка собранной защиты без сети, API и данных приложений."""

import sys
from io import BytesIO
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from pypdf import PdfReader

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent


def check_pdf(source):
    pdf = PdfReader(source)
    assert len(pdf.pages) == 14, f"В PDF должно быть 14 страниц, получено {len(pdf.pages)}"
    for i, page in enumerate(pdf.pages, 1):
        if i in (3, 4):
            assert page.images.keys(), f"Нет кадра на странице {i}"
        else:
            assert len(page.extract_text().strip()) > 60, f"Нет текста на странице {i}"


def check_demo(page):
    page.clock.install()
    page.goto((ROOT / "index.html").as_uri() + "#3")
    page.clock.pause_at(page.evaluate("Date.now() + 1000"))
    frame = page.frame_locator("iframe")
    # «Автоматический» аванс уже напечатан, но слушатель выбирает другой вопрос.
    page.keyboard.press("Space")
    page.clock.run_for(2660)
    expect(frame.locator("#say")).to_contain_text("авансом")
    frame.locator("[data-q=fine]").click()
    page.clock.run_for(3500)
    expect(frame.locator("#ttl")).to_contain_text("штраф")
    expect(frame.locator("#src")).to_contain_text("Ответа нет")
    frame.get_by_role("button", name="Автор", exact=True).click()
    frame.locator("textarea").focus()
    page.keyboard.press("ArrowLeft")
    page.clock.run_for(200)
    assert page.url.endswith("#3"), "Стрелка в поле автора перелистнула слайд"
    frame.get_by_role("button", name="Слушатель").click()
    page.keyboard.press("ArrowLeft")
    page.wait_for_url("**#2")
    page.keyboard.press("ArrowRight")
    page.wait_for_url("**#3")
    page.clock.run_for(250)
    # Возврат на слайд должен начинать чистую репетицию.
    frame.get_by_role("button", name="Играть").click()
    page.clock.run_for(5000)
    expect(frame.locator(".dest.on")).to_contain_text("Обычный маршрут")
    page.keyboard.press("Space")
    page.clock.run_for(5000)
    expect(frame.locator("#pre_")).to_contain_text("10 %")
    expect(frame.locator(".dest.on")).to_contain_text("Финансовый контролёр")
    expect(frame.locator("#src")).to_contain_text("§ 2")
    frame.get_by_text("Разобрать сейчас", exact=True).click()
    expect(frame.locator("#tl")).to_contain_text("Уже разобрали")
    for i in range(4, 14):
        page.keyboard.press("ArrowRight")
        page.wait_for_url(f"**#{i}")
        expect(page.locator("section.on")).to_have_count(1)
    page.clock.resume()
    check_pdf(BytesIO(page.pdf(print_background=True, prefer_css_page_size=True)))


def run():
    check_pdf(ROOT / "Патрик Капусточка.pdf")
    errors = []
    with sync_playwright() as pw:
        opts = {} if Path(pw.chromium.executable_path).exists() else {"channel": "chrome"}
        browser = pw.chromium.launch(**opts)
        page = browser.new_page(offline=True, viewport={"width": 1366, "height": 768})
        page.set_default_timeout(5000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("requestfailed", lambda r: errors.append(r.url[:100]))
        check_demo(page)
        browser.close()
    assert not errors, errors
    print("OK: офлайн-показ, смена вопроса, возврат, план, 13 слайдов и обе версии PDF")


if __name__ == "__main__":
    run()
