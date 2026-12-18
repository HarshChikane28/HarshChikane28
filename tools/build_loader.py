"""assets/*.png -> assets/live/*.png: the same pictures as play-once animated PNGs.

Code characters sweep in from the top-left corner and resolve into pixels.
Browsers start a picture when it scrolls into view, so waits stay short.
"""
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import sys
sys.path.insert(0, str(Path(__file__).parent))
from pixelfont import FONT
from pixelkit import FOAM, LILAC, NIGHT, PALETTE, VIOLET, rgb

A = Path(__file__).parent.parent / "assets"
CW, CH, MS = 6, 8, 60
GLYPHS = [g for k, g in FONT.items() if k != " "]
CHAR_COL = [VIOLET, VIOLET, LILAC, LILAC, "#58b7b5", FOAM]
PAL = [(0, 0, 0)] + [rgb(c) for c in dict.fromkeys(PALETTE)]
IDX = {c: i for i, c in enumerate(PAL) if i}


def index(path, scale):
    """Static asset -> small array of palette indexes (0 = transparent)."""
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im.resize((im.width // scale, im.height // scale), Image.NEAREST))
    out = np.zeros(a.shape[:2], "uint8")
    for y in range(a.shape[0]):
        for x in range(a.shape[1]):
            if a[y, x, 3]:
                out[y, x] = IDX[tuple(int(v) for v in a[y, x, :3])]
    return out


def frames(final, steps, seed, solid):
    rnd = random.Random(seed)
    h, w = final.shape
    cells = []
    for cy in range(0, h, CH):
        for cx in range(0, w, CW):
            t = (cx / w + cy / h) / 2 * .72 + rnd.random() * .09
            cells.append((cx, cy, t))
    night = IDX[rgb(NIGHT)]
    for f in range(steps + 1):
        p = f / steps
        fr = np.where(final > 0, night if solid else 0, 0).astype("uint8")
        for cx, cy, t in cells:
            age = p - t
            part = final[cy:cy + CH, cx:cx + CW]
            if f == steps or age > .17:
                fr[cy:cy + CH, cx:cx + CW] = part
            elif age > 0:
                box = np.where(part > 0, night, 0).astype("uint8")
                col = IDX[rgb(rnd.choice(CHAR_COL))]
                if age > .10:  # the character takes on the colour of what is behind it
                    v = part[part > 0]
                    col = int(np.bincount(v).argmax()) if len(v) else col
                    col = col if col != night else IDX[rgb(VIOLET)]
                for j, row in enumerate(rnd.choice(GLYPHS)[:7]):
                    for i, c in enumerate(row):
                        if c == "#" and j < box.shape[0] and i < box.shape[1] and box[j, i]:
                            box[j, i] = col
                fr[cy:cy + CH, cx:cx + CW] = box
        yield fr


def write(frs, path, scale, delay):
    flat = [v for c in PAL for v in c]
    ims = []
    for f in frs:
        im = Image.fromarray(np.kron(f, np.ones((scale, scale), "uint8")), "P")
        im.putpalette(flat)
        im.info["transparency"] = 0
        ims.append(im)
    path.parent.mkdir(parents=True, exist_ok=True)
    ims[0].save(path, save_all=True, append_images=ims[1:], loop=1, transparency=0,
                duration=[max(MS, delay)] + [MS] * (len(ims) - 1), blend=0, disposal=0, optimize=False)


def job(a):
    name, scale, steps, delay, solid = a
    fin = index(A / f"{name}.png", scale)
    frs = list(frames(fin, steps, name, solid))
    if name == "voyage":  # five clickable islands
        w = fin.shape[1] // 5
        for i in range(5):
            part = [f[:, i * w:(i + 1) * w] for f in frs]
            write(part, A / f"live/voyage-{i + 1}.png", scale, delay)
            Image.open(A / "voyage.png").crop((i * w * scale, 0, (i + 1) * w * scale, fin.shape[0] * scale)).save(A / f"voyage-{i + 1}.png")
    else:
        write(frs, A / f"live/{name}.png", scale, delay)
    return name


CHIPS = ("python typescript javascript sql pytorch scikit-learn ollama gemini react tailwind fastapi flask "
         "supabase postgresql redis celery docker playwright blender").split()
JOBS = [("hero", 6, 34, 60, True), ("head-skills", 8, 12, 400, False)]
JOBS += [(f"chips/{c}", 6, 11, 450 + 55 * i, False) for i, c in enumerate(CHIPS)]
JOBS += [("head-projects", 8, 12, 80, False), ("project-entryloc", 4, 22, 150, True), ("project-tiji", 4, 22, 400, True),
         ("head-interests", 8, 12, 80, False), ("interest-robotics", 4, 22, 150, True), ("interest-ai", 4, 22, 400, True),
         ("head-voyage", 8, 12, 80, False), ("voyage", 6, 30, 200, True)]

if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        print(len(list(ex.map(job, JOBS))), "animated")
