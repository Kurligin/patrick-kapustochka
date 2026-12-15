"""Фон тёмных слайдов: OMP_NUM_THREADS=1 uv run -q --no-project --with numpy --with pillow python bg.py

Тёмно-синий градиент МИРЭА, синее и фиолетовое («Лоция») свечение, перспективная сетка у горизонта.
Чужих данных нет: всё строится из формул.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

D = Path(__file__).resolve().parent / "assets"
W, H, Q = 1920, 1080, 2
rng = np.random.default_rng(26)


def hx(h: str) -> np.ndarray:
    return np.array([int(h[i : i + 2], 16) for i in (0, 2, 4)], np.float32)


DEEP, NAVY, BLUE, SKY, VIOLET = map(hx, ("051729", "0B2D50", "2F74B9", "A9CBEA", "7B37F2"))
yy, xx = np.mgrid[0 : H * Q, 0 : W * Q].astype(np.float32) / Q


def blob(cx: float, cy: float, rx: float, ry: float) -> np.ndarray:
    return np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))


def mesh(blobs, base=NAVY, dark=0.6) -> np.ndarray:
    im = np.ones((H * Q, W * Q, 3), np.float32) * base
    v = np.clip(np.hypot((xx - 1250) / 1500, (yy - 520) / 900) - 0.35, 0, 1) * dark
    im = im * (1 - v[..., None]) + DEEP * v[..., None]
    for b, c, a in blobs:
        k = (b * a)[..., None]
        im = im * (1 - k) + c * k
    return im


def grid(horizon: float, cx: float) -> np.ndarray:
    """Пол в перспективе: лучи из точки схода и поперечные линии, сгущающиеся к горизонту."""
    L = Image.new("L", (W * Q, H * Q))
    d = ImageDraw.Draw(L)
    for k in range(-40, 41):
        d.line([(cx * Q, horizon * Q), ((cx + k * 150) * Q, (H + 400) * Q)], fill=255, width=Q)
    for z in np.geomspace(1, 40, 26):
        y = horizon + 700 / z
        d.line([(0, y * Q), (W * Q, y * Q)], fill=255, width=Q)
    v = np.asarray(L, np.float32) / 255
    fade = np.clip((yy - horizon - 20) / 420, 0, 1) ** 0.8  # у горизонта сетка растворяется
    left = np.clip((xx - 560) / 760, 0, 1) ** 1.3  # под текстом спокойно
    return v * fade * (0.12 + 0.88 * left)


def glow(v: np.ndarray, r: float) -> np.ndarray:
    im = Image.fromarray((np.clip(v, 0, 1) * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(r * Q))
    return np.asarray(im, np.float32) / 255


def add(im: np.ndarray, v: np.ndarray, c: np.ndarray, a: float) -> np.ndarray:
    k = (np.clip(v, 0, 1) * a)[..., None]
    return im * (1 - k) + c * k


def save(im: np.ndarray, name: str) -> None:
    im = im + rng.normal(0, 1.1, (H * Q, W * Q, 1))  # шум убирает полосы градиента на проекторе
    out = Image.fromarray(np.clip(im, 0, 255).astype("uint8")).resize((W, H), Image.LANCZOS)
    out.save(D / name, quality=90, optimize=True)


HZ = 640
g = grid(HZ, 1380)
cover = mesh(
    [
        (blob(1450, HZ, 1000, 130), BLUE, 0.6),
        (blob(1500, HZ - 50, 600, 200), VIOLET, 0.36),
        (blob(1820, 120, 520, 380), VIOLET, 0.22),
        (blob(60, 1120, 760, 420), BLUE, 0.28),
    ],
    base=NAVY * 0.7,
)
save(add(add(cover, g, SKY, 0.16), glow(g, 6), BLUE * 1.3, 0.35), "bg-cover.jpg")

# Слайд 2: та же сцена спокойнее, свечение уходит в правый верхний угол к карточке заявки.
calm = mesh(
    [
        (blob(1560, 300, 900, 500), BLUE, 0.42),
        (blob(1700, 380, 520, 360), VIOLET, 0.26),
        (blob(200, 1100, 800, 380), BLUE, 0.2),
    ],
    base=NAVY * 0.72,
    dark=0.7,
)
save(add(calm, grid(820, 1500) * 0.6, SKY, 0.12), "bg-dark.jpg")
