"""Снимает экраны продукта для роликов: uv run -q --no-project --with playwright python shoot.py [имя ...]

Каждый *.html этой папки → ../a/<имя>.png, 2880×1800 (кадр 1920×1200, масштаб 1.5).
Рядом пишет ../a/boxes.json: рамки элементов с data-k в пикселях кадра 1920×1200,
по ним ролики ставят кольца и наезды камеры. Падает, если текст вылез за свой блок,
панель переполнена, картинка не загрузилась или на экране служебное слово.
"""

import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

D = Path(__file__).resolve().parent
OUT = D.parent / "a"
SCREENS = ("doc", "lesson", "ask", "replan", "gap", "author", "notice")
BANNED = ("макет", "тест", "демо", "пример", "lorem", "без микрофона", "в плане")

# Как CHECK в strict/build.py: каждая строка текста лежит внутри ближайшего блока-владельца.
CHECK = """(banned) => {
  const bad = [], walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; n = walker.nextNode(); ) {
    if (!n.textContent.trim()) continue;
    const owner = n.parentElement.closest('.req,.route,.src,.field,.toast,.item,.answer,.pn,body');
    const box = owner.getBoundingClientRect(), r = document.createRange();
    r.selectNodeContents(n);
    for (const a of r.getClientRects())
      if (a.top < box.top - 2 || a.bottom > box.bottom + 2 || a.left < box.left - 2 || a.right > box.right + 2)
        bad.push('вылез: ' + n.textContent.trim().slice(0, 50));
  }
  for (const e of document.querySelectorAll('.pn,.seg span,.route b'))
    if (e.scrollHeight > e.clientHeight + 2 || e.scrollWidth > e.clientWidth + 2)
      bad.push('переполнен: ' + (e.className || e.tagName) + ' ' + e.textContent.trim().slice(0, 40));
  for (const i of document.images) if (!i.naturalWidth) bad.push('нет картинки: ' + i.src);
  const text = document.body.innerText.toLowerCase();
  for (const w of banned) if (text.includes(w)) bad.push('служебное слово: ' + w);
  return bad;
}"""

BOXES = """() => Object.fromEntries([...document.querySelectorAll('[data-k]')].map(e => {
  const r = e.getBoundingClientRect();
  return [e.dataset.k, [r.x, r.y, r.width, r.height].map(Math.round)];
}))"""


def main(names):
    OUT.mkdir(exist_ok=True)
    boxes_path = OUT / "boxes.json"
    boxes = json.loads(boxes_path.read_text()) if boxes_path.exists() else {}
    failed = {}
    with sync_playwright() as pw:
        # Системный Chrome подходит и без загрузки отдельного Chromium.
        options = {} if Path(pw.chromium.executable_path).exists() else {"channel": "chrome"}
        browser = pw.chromium.launch(**options)
        page = browser.new_page(viewport={"width": 1920, "height": 1200}, device_scale_factor=1.5)
        for name in names:
            page.goto((D / f"{name}.html").as_uri())
            page.evaluate("document.fonts.ready")
            page.wait_for_load_state("load")
            if bad := page.evaluate(CHECK, list(BANNED)):
                failed[name] = bad
                continue
            page.screenshot(path=OUT / f"{name}.png")
            boxes[name] = page.evaluate(BOXES)
            print(f"{name}.png")
        browser.close()
    boxes_path.write_text(json.dumps(boxes, ensure_ascii=False, indent=1))
    if failed:
        sys.exit("\n".join(f"{k}: {v}" for k, b in failed.items() for v in b))


if __name__ == "__main__":
    main(sys.argv[1:] or [n for n in SCREENS if (D / f"{n}.html").exists()])
