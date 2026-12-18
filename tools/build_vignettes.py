"""Turn the Blender renders into the four pixel-art vignettes.

python tools/build_vignettes.py <render_dir>
"""
import json
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pixelkit import pixelize, rgb, save

W, H = 200, 112
ASSETS = Path(__file__).resolve().parent.parent / "assets"
SRC = Path(sys.argv[1])
META = json.loads((SRC / "meta.json").read_text())
YY, XX = np.mgrid[0:H, 0:W]


def gradient(stops):
    """Vertical gradient from [(row, colour), ...]."""
    rows = [s[0] for s in stops]
    cols = np.array([rgb(s[1]) for s in stops], float)
    line = np.stack([np.interp(np.arange(H), rows, cols[:, i]) for i in range(3)], -1)
    return np.repeat(line[:, None], W, 1)


def glow(a, x, y, radius, colour, strength):
    d = np.hypot(XX - x, YY - y)
    k = (np.clip(1 - d / radius, 0, 1) ** 1.6 * strength)[..., None]
    a += (np.array(rgb(colour)) - a) * k


def layer(name):
    """Render shrunk to the pixel grid: premultiplied colour + hard-edged mask."""
    im = Image.open(SRC / f"{name}.png").convert("RGBa").resize((W, H), Image.BOX)
    alpha = np.asarray(im)[..., 3]
    return np.asarray(im.convert("RGBA"), float)[..., :3], alpha > 110


def put(a, name):
    colour, mask = layer(name)
    a[mask] = colour[mask]
    return mask


def finish(a, dither=10):
    return pixelize(Image.fromarray(np.clip(a, 0, 255).astype("uint8")), W, H, dither)


def stars(d, seed, count, height, avoid=lambda x, y: False):
    rnd = random.Random(seed)
    for i in range(count):
        x, y = rnd.randrange(3, W - 3), rnd.randrange(3, height)
        if avoid(x, y):
            continue
        d.point((x, y), rgb(rnd.choice(["#f5f0ff", "#c0a2fb", "#8a7fa8"])))
        if i % 11 == 0:
            for p in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                d.point(p, rgb("#9b6bf5"))


def ledger():
    a = gradient([(0, "#1a1233"), (H - 1, "#271a4a")])
    lx, ly = META["ledger"]["lamp"]
    put(a, "ledger")
    glow(a, lx, ly + 4, 34, "#ffd39a", 0.28)
    return finish(a, 8)


def lighthouse():
    m = META["lighthouse"]
    lx, ly = m["lamp"]
    horizon = int(m["sea"])
    a = gradient([(0, "#1a1233"), (horizon - 40, "#271a4a"), (horizon - 14, "#4c2f86"),
                  (horizon - 1, "#b8558a"), (horizon, "#223a6b"), (H - 1, "#1a1233")])
    # beams: a strong one out to sea, a short one behind
    for sign, length, spread, power in ((1, 175, 0.17, 0.85), (-1, 70, 0.15, 0.55)):
        t = (XX - lx) * sign
        half = 3 + np.clip(t, 0, None) * spread
        off = np.abs(YY - ly - np.clip(t, 0, None) * 0.02) / half
        k = np.where((t > 0) & (off < 1), power * np.clip(1 - t / length, 0, 1), 0)
        k = k * np.where(off < 0.5, 1.0, 0.6)
        a += (np.array(rgb("#ffd39a")) - a) * k[..., None]
    glow(a, lx, ly, 26, "#ffd39a", 0.6)
    base = Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(base)
    stars(d, 7, 70, horizon - 22, lambda x, y: abs(y - ly) < 6 + abs(x - lx) * 0.18 or np.hypot(x - lx, y - ly) < 32)
    rnd = random.Random(2)
    for y in range(horizon + 2, H, 3):
        for _ in range(9):
            x, n = rnd.randrange(W), rnd.randrange(3, 10)
            d.line([(x, y), (x + n, y)], rgb(rnd.choice(["#2f6a8f", "#372463", "#4c2f86"])))
        # warm reflection under the beam
        x = int(lx + 62 + rnd.randrange(-10, 10))
        d.line([(x, y), (x + rnd.randrange(4, 14), y)], rgb("#e07a8b" if y < horizon + 12 else "#86407f"))
    a = np.asarray(base, float).copy()
    mask = put(a, "lighthouse")
    im = Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    # water lapping over the foot of the rocks
    x0, x1 = m["rocks"]
    water = int(m["water"])
    for y in range(water, water + 7):
        x = x0 - 4
        while x < x1:
            n = rnd.randrange(3, 9)
            colour = "#c0a2fb" if y == water and rnd.random() < 0.3 else rnd.choice(["#223a6b", "#2f6a8f", "#223a6b"])
            if y > water and y < water + 3 and rnd.random() < 0.18:
                colour = "#58b7b5"
            if mask[min(y, H - 1), int(min(max(x, 0), W - 1))] or y < water + 2:
                d.line([(x, y), (x + n, y)], rgb(colour))
            x += n + (1 if y == water else 0)
    out = finish(np.asarray(im, float).copy(), 9)
    # three signal arcs, drawn after quantising so they stay crisp
    d = ImageDraw.Draw(out)
    for r, colour in ((19, "#fff1cf"), (26, "#ffd39a"), (33, "#f6a98a")):
        d.arc([lx - r, ly - r, lx + r, ly + r], 222, 318, rgb(colour), 2)
    return out


def robot():
    a = gradient([(0, "#1a1233"), (H - 1, "#1a1233")])
    put(a, "robot")
    cx, cy = META["robot"]["cube"]
    lx, ly = META["robot"]["lamp"]
    glow(a, cx, cy, 24, "#58b7b5", 0.45)
    glow(a, lx, ly, 34, "#ffd39a", 0.3)
    return finish(a, 8)


def moon():
    x0, y0, x1, y1 = (round(v) for v in META["moon"]["box"])
    base = Image.fromarray(gradient([(0, "#0f0a1e"), (30, "#1a1233"), (60, "#372463")]).astype("uint8"))
    d = ImageDraw.Draw(base)
    stars(d, 21, 95, 60)
    a = np.asarray(base, float).copy()
    # ringed planet
    px_, py_, r = 156, 23, 15
    glow(a, px_, py_, 27, "#6536b0", 0.45)
    dist = np.hypot(XX - px_, YY - py_)
    lit = np.hypot(XX - px_ + 6, YY - py_ + 5)
    for limit, colour in ((99, "#86407f"), (19, "#b8558a"), (14, "#e07a8b"), (8, "#f6a98a")):
        a[(dist <= r) & (lit <= limit)] = rgb(colour)
    u, v = (XX - px_) * 0.96 + (YY - py_) * 0.28, (YY - py_) * 0.96 - (XX - px_) * 0.28
    ring = np.hypot(u / 26, v / 6.5)
    a[(ring < 1.0) & (ring > 0.78) & ((v > 0) | (dist > r))] = rgb("#ffd39a")
    put(a, "moon")
    out = finish(a, 10)
    # classifier-style corner frame around the big crater
    d = ImageDraw.Draw(out)
    x0, y0, x1, y1 = x0 - 2, y0 - 3, min(x1 + 2, W - 4), min(y1 + 2, H - 4)
    for x, sx in ((x0, 1), (x1, -1)):
        for y, sy in ((y0, 1), (y1, -1)):
            d.rectangle([min(x, x + 11 * sx), min(y, y + sy), max(x, x + 11 * sx), max(y, y + sy)], rgb("#58b7b5"))
            d.rectangle([min(x, x + sx), min(y, y + 9 * sy), max(x, x + sx), max(y, y + 9 * sy)], rgb("#58b7b5"))
    d.rectangle([x0, y0 - 6, x0 + 18, y0 - 2], rgb("#58b7b5"))  # label tab
    for x in (2, 6, 10, 14):
        d.rectangle([x0 + x, y0 - 5, x0 + x + 1, y0 - 3], rgb("#1a1233"))
    return out


for name, fn in (("project-entryloc", ledger), ("project-tiji", lighthouse),
                 ("interest-robotics", robot), ("interest-ai", moon)):
    save(fn(), ASSETS / f"{name}.png", 4)
    print("wrote", name)
