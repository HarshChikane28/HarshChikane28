"""assets/voyage.png: the route so far, drawn as a night sea chart."""
import math
import random
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from pixelfont import draw_text, text_cells
from pixelkit import FOAM, GOLD, LILAC, NIGHT, rgb, save

W, H = 320, 112
random.seed(5)
img = Image.new("RGB", (W, H), rgb(NIGHT))
px = img.load()


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        px[int(x), int(y)] = rgb(c)


for _ in range(95):  # little wave marks
    x, y = random.randrange(6, W - 10), random.randrange(6, H - 6)
    for dx, dy in ((0, 0), (1, -1), (2, -1), (3, 0)):
        put(x + dx, y + dy, "#372463")

# stop: x, y, label lines, radius, sprite
STOPS = [
    (32, 74, ["Design"], 11, "pencil"), (96, 36, ["Tiji AI"], 12, "light"), (160, 74, ["Voice agent"], 12, "mic"),
    (224, 36, ["Entryloc"], 12, "book"), (286, 72, ["The final", "act"], 12, None),
]
SPR = {
    "pencil": ["....pp", "...oop", "..ooo.", ".ooo..", "coo...", "kc...."],
    "mic": [".ccc.", ".cpc.", ".cpc.", "kccck", ".kkk.", "..k..", ".kkk."],
    "light": ["..o..", ".ooo.", "..c..", "..p..", "..c..", ".ppp.", ".ccc."],
    "book": ["ccc.ccc", "cvcccvc", "cccvccc", "cvcccvc", "ooo.ooo"],
}
COL = dict(p="#e07a8b", o=GOLD, c="#fff1cf", k="#2a1622", v="#7c3aed")


def route(a, b, color, step):
    (x1, y1), (x2, y2) = a, b
    for i in range(0, 61, step):
        t = i / 60
        x = x1 + (x2 - x1) * t
        y = y1 + (y2 - y1) * (t * t * (3 - 2 * t))
        for dx in (0, 1):
            put(round(x) + dx, round(y), color)


for i in range(4):
    route(STOPS[i][:2], STOPS[i + 1][:2], GOLD if i < 3 else "#8a7fa8", 4 if i < 3 else 7)


def island(cx, cy, r, known):
    ph = random.random() * 6
    for y in range(cy - r - 3, cy + r + 4):
        for x in range(cx - r - 7, cx + r + 8):
            a = math.atan2((y - cy) * 1.5, x - cx)
            d = math.hypot((x - cx) / 1.25, (y - cy) * 1.35) / (r * (1 + .10 * math.sin(3 * a + ph) + .06 * math.sin(5 * a)))
            if known:
                if d < .74:
                    put(x, y, "#2f6a8f" if d > .6 and y > cy else "#58b7b5")
                elif d < 1:
                    put(x, y, "#cf8f63" if y > cy + 2 else GOLD)
                elif d < 1.2:
                    put(x, y, "#4c2f86")
            elif d < 1.02:
                put(x, y, LILAC if d > .88 and (x + y) % 4 < 2 else "#271a4a")


for x, y, label, r, spr in STOPS:
    island(x, y, r, spr is not None)
    if spr:
        rows = SPR[spr]
        for j, row in enumerate(rows):
            for i, c in enumerate(row):
                if c != ".":
                    put(x - len(row) // 2 + i, y - len(rows) // 2 - 1 + j, COL[c])
    else:
        draw_text(img, "?", x - 2, y - 4, 1, LILAC)
    for k, line in enumerate(label):
        w = text_cells(line)[1]
        X, Y = x - w // 2, y + r + 5 + k * 10
        for yy in range(Y - 1, Y + 10):
            for xx in range(X - 2, X + w + 2):
                put(xx, yy, NIGHT)
        draw_text(img, line, X, Y, 1, FOAM if spr else LILAC)

# the ship, just leaving the latest island
SHIP = ["....k......", "...ck.cc...", "..cck.ccc..", ".ccck.cccc.", "....k.k....", "wwwwwwwwwww", ".wwowowoww.", "..wwwwwww.."]
for j, row in enumerate(SHIP):
    for i, c in enumerate(row):
        if c != ".":
            put(250 + i, 46 + j, {"k": "#cf8f63", "c": "#fff1cf", "w": "#a3624d", "o": GOLD}[c])
for x in range(W):  # frame
    for y in range(H):
        if x in (0, W - 1) or y in (0, H - 1):
            put(x, y, "#7c3aed")
save(img, Path(__file__).parent.parent / "assets/voyage.png", 6)
