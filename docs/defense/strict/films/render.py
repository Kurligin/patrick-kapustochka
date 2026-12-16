"""Покадровый рендер роликов: таймлайн GSAP на паузе, seek на каждый кадр, кадры в ffmpeg.

Запуск из strict/films:
  nice -n 15 uv run -q --no-project --with playwright python render.py f1 f2 f3
  ... python render.py f2 --stills 3,7.5,11 OUT_DIR   # отдельные кадры для проверки
"""

import subprocess
import sys
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

FPS = 30
HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
# кадр кульминации для постера, с
POSTER = {"f1": 8.4, "f2": 11.6, "f3": 14.6}


def open_film(page: Page, name: str) -> float:
    page.on("pageerror", lambda e: print(f"{name}: {e}", file=sys.stderr))
    page.goto((HERE / f"{name}.html").as_uri())
    page.wait_for_function("!!(window.__timelines && window.__timelines.main)")
    page.evaluate(
        "Promise.all([document.fonts.ready,...[...document.images].map(i=>i.decode())])"
    )
    return float(page.evaluate("document.querySelector('#root').dataset.duration"))


def seek(page: Page, t: float) -> bytes:
    page.evaluate(f"void window.__timelines.main.seek({t:.4f},false)")
    return page.screenshot(type="png")


def render(page: Page, name: str) -> None:
    duration = open_film(page, name)
    out = ASSETS / f"{name}.mp4"
    ff = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
         "-threads", "4", "-c:v", "libx264", "-crf", "20", "-preset", "slow",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(out)],
        stdin=subprocess.PIPE,
    )
    assert ff.stdin
    for n in range(round(duration * FPS)):
        ff.stdin.write(seek(page, n / FPS))
    ff.stdin.close()
    if ff.wait():
        sys.exit(f"ffmpeg упал на {name}")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", str(POSTER[name]), "-i", str(out),
         "-frames:v", "1", "-q:v", "3", str(ASSETS / f"{name}.jpg")],
        check=True,
    )
    print(out, f"{duration:.1f} с")


def main() -> None:
    args = sys.argv[1:]
    stills = None
    if "--stills" in args:
        i = args.index("--stills")
        stills, outdir = [float(x) for x in args[i + 1].split(",")], Path(args[i + 2])
        args = args[:i]
    with sync_playwright() as p:
        options = {} if Path(p.chromium.executable_path).exists() else {"channel": "chrome"}
        browser = p.chromium.launch(**options)
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        for name in args:
            if stills is None:
                render(page, name)
                continue
            open_film(page, name)
            outdir.mkdir(parents=True, exist_ok=True)
            # кадры по порядку: так твины берут начальные значения как при обычном проигрывании
            for t in sorted(stills):
                (outdir / f"{name}-{t:05.2f}.png").write_bytes(seek(page, t))
        browser.close()


if __name__ == "__main__":
    main()
