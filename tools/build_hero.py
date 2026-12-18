"""raw Blender render -> assets/hero.png.   python tools/build_hero.py hero_raw.png"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from pixelfont import draw_text, text_cells
from pixelkit import FOAM, LILAC, NIGHT, pixelize, rgb, save

W, H = 320, 160
img = pixelize(sys.argv[1], W, H, dither=16)

# the mouse is only a few pixels wide, so it is placed by hand
MOUSE = ["...kkkkk..", "..kfffkfk.", ".kfffkfffk", "klfffffffk", "klllfffkk.", ".kkkkkkk.."]
for j, row in enumerate(MOUSE):
    for i, c in enumerate(row):
        if c != ".":
            img.putpixel((138 + i, 124 + j), rgb({"k": NIGHT, "f": FOAM, "l": LILAC}[c]))

random.seed(11)  # a few stars in the dark part of the sky only
px = img.load()
for _ in range(34):
    x, y = random.randrange(4, W - 4), int(random.random() ** 1.6 * 34) + 2
    if sum(px[x, y]) < 330 and not (240 < x and y < 26):
        px[x, y] = rgb(FOAM if random.random() < .35 else LILAC)

name, role = "Harsh", "Software Engineer"
draw_text(img, name, W - 10 - text_cells(name)[1] * 2, 9, 2, FOAM, shadow=NIGHT)
rw = text_cells(role)[1]
x0, y0 = W - 10 - rw, H - 17
for dx in (-1, 0, 1):  # dark outline keeps the role readable on the water
    for dy in (-1, 0, 1, 2):
        draw_text(img, role, x0 + dx, y0 + dy, 1, NIGHT)
draw_text(img, role, x0, y0, 1, LILAC)
save(img, Path(__file__).parent.parent / "assets/hero.png", 6)
