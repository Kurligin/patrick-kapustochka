"""Light sculptures. Only head/upper neck of CC0 MakeHuman mesh used; no photographs.
Run from demo/. Output is staged as compressed, screen-blended portrait planes.
"""

from pathlib import Path
import urllib.request
import cv2
import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter as blur

BASE = "https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data/"


def geometry(female):
    Path(".work").mkdir(exist_ok=True)
    name = "female" if female else "male"
    for key, source in (
        ("hm.obj", "3dobjs/base.obj"),
        (name, "targets/macrodetails/caucasian-" + name + "-young.target"),
    ):
        f = Path(".work") / key
        if not f.exists():
            urllib.request.urlretrieve(BASE + source, f)
    v, faces = [], []
    group = None
    for line in open(".work/hm.obj"):
        if line.startswith("v "):
            v.append(list(map(float, line.split()[1:])))
        if line.startswith("g "):
            group = line.split()[1]
        if line.startswith("f ") and group == "body":
            faces.append([int(p.split("/")[0]) - 1 for p in line.split()[1:]])
    v = np.array(v)
    faces = np.array(faces)
    m = np.loadtxt(".work/" + name)
    v[m[:, 0].astype(int)] += m[:, 1:]
    v -= np.array([0, 6.722, 0.556]) if female else np.array([0, 8.107, 0.604])
    v /= 1 if female else 1.075
    if female:
        v[:, 0] *= 0.972
    i = v[faces][:, :, 1].max(axis=1) > -2.3
    return v, faces[i]


@njit(cache=True)
def raster(vertices, triangles, H):
    out = np.full((H, H), -5.0, dtype=np.float32)
    for face in triangles:
        x1, y1, z1 = vertices[face[0]]
        x2, y2, z2 = vertices[face[1]]
        x3, y3, z3 = vertices[face[2]]
        a = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
        if abs(a) < 1.0e-6:
            continue
        for y in range(max(0, int(min(y1, y2, y3))), min(H, 1 + int(max(y1, y2, y3)))):
            for x in range(max(0, int(min(x1, x2, x3))), min(H, 1 + int(max(x1, x2, x3)))):
                u = ((y2 - y3) * (x - x3) + (x3 - x2) * (y - y3)) / a
                v = ((y3 - y1) * (x - x3) + (x1 - x3) * (y - y3)) / a
                if u >= 0 and v >= 0 and u + v <= 1.00001:
                    z = z1 * u + z2 * v + z3 * (1 - u - v)
                    if z > out[y, x]:
                        out[y, x] = z
    return out


def smooth(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def render(female, angle, H=1200):
    v, q = geometry(female)
    u = H / 3.94
    a = np.deg2rad(angle)
    c = np.cos(a)
    s = np.sin(a)
    projected = np.array(
        [
            (v[:, 0] * c + v[:, 2] * s) * u + H * 0.47,
            H * 0.411 - v[:, 1] * u,
            -v[:, 0] * s + v[:, 2] * c,
        ]
    ).T
    z = raster(projected, np.vstack([q[:, [0, 1, 2]], q[:, [2, 3, 0]]]), H)
    # Bridge the empty eye sockets and lip seam of the unrigged base mesh.
    closed = cv2.morphologyEx(
        z, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 51))
    )
    row = np.arange(H, dtype=np.float32)[:, None] / H
    z += np.maximum(0, closed - z) * np.maximum(
        smooth((0.053 - abs(row - 0.408)) * 50), smooth((0.028 - abs(row - 0.54)) * 75)
    )
    mask = (z > -4).astype(np.float32)
    z = blur(z * mask, 2) / (1e-8 + blur(mask, 2))
    ny, nx = np.gradient(z * -u)
    nz = 1 / np.sqrt(1 + nx * nx + ny * ny)
    nx *= nz
    ny *= -nz
    y, x = np.indices((H, H), np.float32)
    x = (x - H * 0.47) / u
    y = (H * 0.411 - y) / u
    X = x * c - z * s
    Z = x * s + z * c
    # High-pass curvature and thin displaced wave fronts create the facial relief.
    sharp = z - blur(z, 7)
    ao = smooth((sharp + 0.029) * 22 + 0.24)
    rim = (1 - nz) ** 2
    spec = np.clip(nx * 0.37 + ny * 0.39 + nz * 0.84, 0, 1) ** 17
    key = np.maximum(0, nx * 0.66 + ny * 0.60 + nz * 0.41)
    back = np.maximum(0, -nx * 0.96 + ny * 0.33) ** 2
    r = np.random.default_rng(2026)
    mark = r.uniform(size=z.shape).astype("float32")
    ax = np.abs(X)
    hairline = smooth((y - 0.61 + ax**2 * 0.92) * 11) + smooth((0.32 - Z) * 5)
    t = (
        y
        + 0.073 * np.sin(z * 3.1 + x * 1.1 + y * 2.7)
        + 0.043 * x
        + 0.064 * z
        + 0.03 * np.sin(z * 8 - y * 2)
    ) * 44
    f = np.cos(t * 6.283)
    lines = (0.5 + 0.5 * f) ** 6
    particles = lines * (0.5 + 0.5 * np.cos((x * 43 + z * 19 + y * 11) * 6.283)) ** 3
    lit = (0.065 + key**1.5 * 0.45 + rim * 0.36 + spec * 0.18 + back * 0.36) * (0.57 + 0.43 * ao)
    lit *= 1 - 0.69 * np.minimum(1, hairline) * smooth((y + 0.66) * 2)
    lit *= 0.52 + 0.6 * mark + 0.56 * lines + particles * 3.4
    lit += 0.56 * (mark > 0.956) * (0.15 + key * 0.69 + rim * 0.54)
    lit += 0.36 * rim
    # Conceal the mesh openings behind a dark eyelash arc; no literal glass eyeball.
    eye = (ax - 0.315) / 0.152
    ey = 0.009 + 0.037 * eye**2 + 0.009 * eye
    loc = smooth((1.33 - abs(eye)) * 3) * smooth((Z - 0.49) * 9)
    if angle > 40:
        lit *= 1 - 0.89 * np.exp(-(((y - ey) / 0.048) ** 2)) * loc
        lit += 0.38 * np.exp(-(((y - ey + 0.014) / 0.008) ** 2)) * loc
    else:
        # A low glow across the eye like light falling on the opposite surface.
        side = np.sign(X)
        mid = 0.018 + eye * 0.012
        h = 0.051 * (1.16 - eye**2)
        pupil = (eye + 0.27 * side - 0.06) ** 2 + ((y - mid) / 0.153) ** 2
        lit *= 1 - 0.86 * np.exp(-(((y - mid) / 0.071) ** 2)) * loc
        inside = smooth(105 * (h - np.abs(y - mid))) * loc
        lit += inside * (0.235 - 0.133 * eye**2 + 0.09 * mark) * smooth((pupil - 0.145) * 10)
        lit += 0.125 * np.exp(-(((pupil - 0.128) / 0.049) ** 2)) * inside
        lit += (
            0.84
            * np.exp(
                -(((eye + 0.27 * side - 0.06 - 0.12 * side) / 0.074) ** 2)
                - ((y - mid - 0.017) / 0.012) ** 2
            )
            * inside
        )
        lit += 0.16 * np.exp(-(((y - mid + h + 0.019) / 0.01) ** 2)) * loc
    lit *= 1 - 0.64 * np.exp(-(((y - 0.177 + eye**2 * 0.036) / 0.032) ** 2)) * loc
    lit *= 1 - 0.55 * np.exp(-(((y + 0.514 + (0.07 if not female else 0)) / 0.025) ** 2)) * smooth(
        (0.24 - ax) * 13
    ) * smooth((Z - 0.7) * 12)
    mask *= smooth((y + 1.94) * 1.3 - 0.47 * (1 - np.exp(-x * x)) - 0.24 * mark)
    # Refracted points breaking loose toward the back and the neck.
    wt = smooth((0.29 - Z) * 1.2) + smooth((-y - 1.10) * 1.38)
    radius = (wt * wt) * 0.15 * u
    yy, xx = np.where((mark > 0.972) & (mask > 0))
    j = (yy + radius[yy, xx] * r.normal(size=len(yy))).astype(int).clip(0, H - 1)
    k = (xx + radius[yy, xx] * r.normal(-0.48, 1, size=len(yy))).astype(int).clip(0, H - 1)
    dust = np.zeros_like(lit)
    dust[j, k] = r.uniform(size=len(j)) * 0.76
    lit = lit * mask + blur(dust, 0.69) * 1.44
    # Streamlines in object space. Comb to a long wave on the left and a short quiff on the right.
    strands = np.zeros_like(lit)

    def drawhair(n, back=False):
        u0 = r.uniform(-1.6, 1.6, (n, 1))
        d = np.abs(u0) / 1.6
        v0 = r.random((n, 1))
        V = r.normal(0, 0.034, (n, 1))
        wave = r.normal(size=(n, 1))
        t = np.linspace(0, 1, 400)[None, :]
        b0 = (1 - t) ** 3
        b1 = 3 * t * (1 - t) ** 2
        b2 = 3 * t * t * (1 - t)
        b3 = t**3
        a0 = np.sin(u0)
        a1 = np.cos(u0)
        top = 1 - d**1.6

        def path(p0, p1, p2, p3):
            return b0 * p0 + b1 * p1 + b2 * p2 + b3 * p3

        drift = V * np.sin(np.pi * t) + 0.019 * np.sin(t * 7 + u0 * 4 + wave)
        if female and back:
            px = path(0.72 * a0, 0.93 * a0 + V, 1.12 * a0, 0.9 * a0 + wave * 0.15) + drift * 1.4
            py = path(0.22 + top * 0.5, 1.2 + top * 0.46, -1.36, -2.16) + drift
            pz = (
                path(
                    -0.58 * a1,
                    -1.56 - 0.48 * a1 + v0 * 0.25,
                    -0.78 - a1 * 0.47 - v0 * 0.45,
                    -1.24 - 0.31 * wave,
                )
                + drift * 3
            )
        else:
            highest = 1.0 if female else 1.06
            px = (
                path(
                    0.663 * a0,
                    (0.88 + 0.12 * v0) * a0 + wave * 0.024,
                    (0.9 + V + 0.10 * v0) * a0,
                    0.48 * a0 + 0.1 * wave,
                )
                + drift
            )
            py = (
                path(
                    0.12 + top * 0.49 - 0.07 * d**3,
                    0.46 + top * highest + 0.19 * v0,
                    0.33 + top * 0.98 + 0.21 * v0,
                    -0.54 + 0.61 * top,
                )
                + drift
            )
            pz = (
                path(
                    0.80 * a1 + 0.035,
                    0.72 * a1 + 0.03 + (0.08 if female else 0.26) * v0,
                    -1.3 + 0.094 * wave,
                    -0.87 - 0.32 * v0,
                )
                + drift * 1.9
            )
            if not female:
                px += 0.16 * top * np.sin(t * 5 + u0) + 0.026 * v0 * np.sin(t * 20)
                py += 0.10 * top * np.sin(t * 7 + u0 * 1.5) + 0.032 * np.sin(t * 9 + wave)
        h1 = px * c + pz * s
        h2 = -px * s + pz * c
        ix = (H * 0.47 + u * h1).astype(int).clip(0, H - 1)
        iy = (H * 0.411 - u * py).astype(int).clip(0, H - 1)
        visible = (h2 > z[iy, ix] - 0.036) | (mask[iy, ix] < 0.01)
        strength = (
            (r.random((n, 1)) ** 6 * 0.84 + 0.035)
            * (0.62 + 0.38 * np.cos(t * 16 + u0 * 9))
            * (np.sin(t * 3.14) ** 0.64 + 0.07)
        )
        strength *= 0.2 + 0.8 * r.random(t.shape) + 0.64 * (r.random(visible.shape) > 0.96)
        strength *= visible * smooth((py + 2.01) * 1.2) * (1 - 0.66 * smooth((h1 - 1.43) * 3))
        np.maximum.at(strands, (iy, ix), strength)

    if female:
        drawhair(3700, True)
    drawhair(4700)
    lit = lit * (1 - np.minimum(0.74, blur(strands, 4) * 2.6)) + strands * 1.5
    lit *= smooth((y + 2.05) * 1.58) * smooth((x + 1.78) * 4) * smooth((1.595 - y) * 8)
    lit = blur(lit, 0.53) * 1.14
    # Two inks, clipped silver in the brightest points. Screen-blended at runtime.
    grain = blur(lit, 2.3) * 0.26 + blur(lit, 9) * 0.18
    inks = (
        ([0.26, 0.83, 1.45], [0.055, 0.51, 1.06], [0.24, 0.5, 1.13])
        if female
        else ([1.52, 0.71, 0.29], [1.22, 0.21, 0.046], [1.26, 0.33, 0.13])
    )
    out = np.stack(
        [
            lit * rgb
            + grain * edge
            + np.maximum(0, lit - 0.47) * 1.43
            + blur(lit, 18) * tint * 0.11
            for rgb, edge, tint in zip(*inks)
        ],
        axis=-1,
    )
    return np.clip(out[:, :, ::-1] * 255, 0, 255).astype("uint8")


if __name__ == "__main__":
    for female in (True, False):
        for angle in (61, 56, 50, 45, 40, 35, 30, 26, 22):
            name = ("lera" if female else "max") + str(angle)
            bgr = render(female, angle)
            if not female:
                bgr = bgr[:, ::-1]
            hold = angle in (22, 61)
            if not hold:
                bgr = cv2.resize(bgr, (740, 740), interpolation=cv2.INTER_AREA)
            cv2.imwrite(
                "public/studio/" + name + ".webp",
                bgr,
                [cv2.IMWRITE_WEBP_QUALITY, 94 if hold else 84],
            )
