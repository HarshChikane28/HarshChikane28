"""plan render -> hero, drawn straight on the page (transparent), dark and light.

python tools/build_hero.py plan.png      (plan.png: blender_plan.py -- plan.png 32 8 2800 6)
"""
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import build_loader as L
from pixelfont import FONT, text_cells
from pixelkit import FOAM, GOLD, LILAC, NIGHT, VIOLET, rgb

A = Path(__file__).parent.parent / "assets"
W, H, X0, Y0 = 1920, 1100, 215, 0
THEMES = {
    "dark": dict(ink=FOAM, hull="#1a1233", sail=VIOLET, light=GOLD, lead=LILAC, part="#8a7fa8", role=LILAC),
    "light": dict(ink=NIGHT, hull="#f5f0ff", sail="#9b6bf5", light=GOLD, lead=VIOLET, part="#544a75", role=VIOLET),
}
# part, what it holds, point on the ship (0..1 of the render), label x, label y, side
CALLS = [
    ("Crow's nest", "Robotics + AI", (.378, .335), 0, 290, "L"),
    ("Lanterns", "Tiji AI", (.098, .505), 0, 500, "L"),
    ("Cabin", "Entryloc", (.128, .645), 0, 700, "L"),
    ("Bow", "The final act", (.888, .535), 1530, 548, "R"),
    ("Lower deck", "Voice agent", (.497, .832), 1530, 878, "R"),
]


def compose(plan, t):
    ix = {k: L.IDX[rgb(v)] for k, v in t.items()}
    out = np.zeros((H, W), "uint8")
    p = np.asarray(Image.open(plan).convert("RGBA").resize((1400, 1120), Image.BOX)).astype(int)
    r, g, b, al = (p[..., i] for i in range(4))
    part = np.zeros(al.shape, "uint8")
    on, top = al > 110, np.maximum(np.maximum(r, g), b)
    part[on & (r == top)] = ix["hull"]
    part[on & (g == top)] = ix["sail"]
    part[on & (b == top)] = ix["light"]
    part[on & (top < 128)] = ix["ink"]
    h, w = part.shape
    h = min(h, H - Y0)
    view = out[Y0:Y0 + h, X0:X0 + w]
    view[:] = np.where(part[:h] > 0, part[:h], view)

    def block(x, y, s, c):
        out[max(0, y):y + s, max(0, x):x + s] = c

    def text(s, x, y, px, c):
        for cx, cy in text_cells(s)[0]:
            block(x + cx * px, y + cy * px, px, c)

    for name, what, (fx, fy), lx, ly, side in CALLS:
        x, y = X0 + int(fx * w), Y0 + int(fy * p.shape[0])
        text(name, lx, ly, 5, ix["part"])
        text(what, lx, ly + 50, 5, ix["ink"])
        ey = ly + 17
        ex = lx + text_cells(name)[1] * 5 + 20 if side == "L" else lx - 20
        step = 1 if ex > x else -1
        elbow = x + step * abs(ey - y)  # 45 degrees, then level
        for i in range(0, abs(ey - y), 5):
            for k in (0, 5):  # overlap, so the diagonal is as heavy as the level part
                block(x + step * i + k, y + (i if ey > y else -i), 5, ix["lead"])
        for xx in range(min(elbow, ex), max(elbow, ex), 5):
            block(xx, ey, 5, ix["lead"])
        block(x - 10, y - 10, 25, ix["ink"])
        block(x - 5, y - 5, 15, ix["lead"])
    text("Harsh", W - text_cells("Harsh")[1] * 16, 24, 16, ix["ink"])
    text("Software Engineer", W - text_cells("Software Engineer")[1] * 6, H - 66, 6, ix["role"])
    return out


def loading(final, t, steps=36, px=5):
    """Characters sweep from the top-left corner and leave the drawing behind."""
    rnd = random.Random(28)
    cw, ch = 6 * px, 8 * px
    cells = [(x, y, (x / W + y / H) / 2 * .76 + rnd.random() * .07, final[y:y + ch, x:x + cw].any())
             for y in range(0, H, ch) for x in range(0, W, cw)]
    cols = [L.IDX[rgb(c)] for c in (t["sail"], t["sail"], t["lead"], t["part"], t["ink"])]
    for f in range(steps + 1):
        fr = np.zeros_like(final)
        for x, y, start, full in cells:
            age = f / steps - start
            if f == steps or age > .15:
                fr[y:y + ch, x:x + cw] = final[y:y + ch, x:x + cw]
            elif age > 0 and (full or rnd.random() < .4):
                c = rnd.choice(cols)
                for j, row in enumerate(rnd.choice(L.GLYPHS)[:7]):
                    for i, v in enumerate(row):
                        if v == "#":
                            fr[y + j * px:y + (j + 1) * px, x + i * px:x + (i + 1) * px] = c
        yield fr


if __name__ == "__main__":
    for theme, t in THEMES.items():
        fin = compose(sys.argv[1], t)
        L.write([fin], A / f"hero-{theme}.png", 1, 60)
        L.write(list(loading(fin, t)), A / f"live/hero-{theme}.png", 1, 60)
