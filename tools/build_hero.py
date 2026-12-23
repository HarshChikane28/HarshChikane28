"""Hero: a figure under a wide violet sky, smooth picture, pixel lettering.

python tools/build_hero.py source.webp      (736 x 1308 portrait)
Writes assets/hero.webp (still) and assets/live/hero.webp (plays once).
"""
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
from pixelfont import FONT, text_cells
from pixelkit import FOAM, LILAC, NIGHT, VIOLET, rgb

A = Path(__file__).parent.parent / "assets"
W, H, K = 1920, 960, 1.25          # K: source -> hero scale
TOP, CX = 498, 770                 # source row at hero top, hero x of the figure's centre
rng = np.random.default_rng(4)
src = Image.open(sys.argv[1]).convert("RGB")


HZ = 748                           # horizon, hero px


def norm_hsv(a):
    mx, mn = a.max(2), a.min(2)
    d = np.maximum(mx - mn, 1e-6)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    hue = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return hue, d / np.maximum(mx, 1e-6), (a * [.299, .587, .114]).sum(2)


def ramp(v, stops):
    c = np.array([rgb(x[1]) for x in stops], float)
    return np.stack([np.interp(v, [x[0] for x in stops], c[:, i]) for i in range(3)], -1)


# ---- cut the figure out: everything inside a loose outline that background cannot reach
m = Image.new("L", (736, 1308), 0)
ImageDraw.Draw(m).polygon([(303, 720), (330, 684), (410, 684), (436, 730), (434, 846), (530, 872), (594, 1000), (582, 1130), (575, 1150),
                           (600, 1196), (470, 1200), (255, 1200), (170, 1140), (142, 1010), (215, 872), (306, 846)], fill=255)
zone = np.asarray(m) > 0
hue, sat, lum = norm_hsv(np.asarray(src.filter(ImageFilter.MedianFilter(3)), float) / 255)
yy = np.arange(1308)[:, None]
sky_like = (yy < 1092) & (lum > .40) & (((hue > 165) & (hue < 345) & (sat < .42)) | (sat < .10))
green = (yy > 1040) & (hue > 66) & (hue < 170) & (sat > .16)
rock = (yy > 1168) & (np.abs(np.arange(736)[None] - 370) > 118)
bg = Image.fromarray(np.where(~zone, 128, np.where(sky_like | green | rock, 255, 0)).astype("uint8"))
reach = np.asarray(bg) == 128
open_ = np.asarray(bg) == 255
for _ in range(400):  # grow the outside inwards through background-looking pixels
    g = reach.copy()
    g[1:] |= reach[:-1]; g[:-1] |= reach[1:]; g[:, 1:] |= reach[:, :-1]; g[:, :-1] |= reach[:, 1:]
    g = (g & open_) | reach
    if (g == reach).all():
        break
    reach = g
gaps = np.zeros_like(zone)  # the two see-through gaps between arm and body
gaps[1000:1066, 225:280] = gaps[1000:1066, 464:516] = gaps[752:852, 306:344] = gaps[752:852, 396:434] = True
hole = gaps & (lum > .5) & ((hue > 150) | (sat < .14))
hole = np.asarray(Image.fromarray((hole * 255).astype("uint8")).filter(ImageFilter.MaxFilter(3))) > 0
figure = zone & ~reach & ~hole
mask = Image.fromarray((figure * 255).astype("uint8")).filter(ImageFilter.MedianFilter(5))
x0, y0 = int(CX - 370 * K), int(-TOP * K)
size = (int(736 * K), int(1308 * K))
fig_rgb = np.asarray(src, float) / 255
gold = 255 * fig_rgb ** 1.10 * np.array([.98, .90, .92]) + np.array([4, 1, 14])
fig_im = Image.fromarray(np.clip(gold, 0, 255).astype("uint8")).resize(size, Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 70, 2))
fig_a = mask.resize(size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.1)).point(lambda v: max(0, min(255, int((v - 128) * 2.6))))

# ---- sky: the picture's own upper sky across the full width, in muted dusk colours
sky = src.crop((0, 70, 736, 70 + int(736 * HZ / W * 1.25))).filter(ImageFilter.GaussianBlur(2.2)).resize((W, HZ + 40), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))
sa = np.asarray(sky, float) / 255
sl = norm_hsv(sa)[2]
Y, X = np.mgrid[0:HZ + 40, 0:W]
low = np.clip(Y / HZ, 0, 1)
v = sl * (1 - .30 * low ** 2) + .30 * low ** 2 * .84           # haze towards the horizon
SUN = (300, 292)
dist = np.hypot(X - SUN[0], Y - SUN[1])
nearsun = np.exp(-(dist / 260) ** 2)
v = v * (1 - nearsun) + np.minimum(v, .80) * nearsun
v = v + .13 * np.exp(-(dist / 170) ** 2) + .26 * np.exp(-(dist / 58) ** 2)
toned = ramp(v, [(.42, "#1c1838"), (.55, "#332c5c"), (.66, "#5a4e8a"), (.76, "#8b7fb4"), (.86, "#c9b6d2"), (.96, "#f6e2dc"), (1.05, "#fff8ee")])
skyc = toned * .86 + sa * 255 * .14
warm = (low ** 5)[..., None] * .42
skyc = skyc * (1 - warm) + np.array(rgb("#e3b1b4")) * warm
skyc += rng.normal(0, 1.6, skyc.shape[:2])[..., None]
hero = Image.new("RGB", (W, H), "#1f2a4a")
hero.paste(Image.fromarray(np.clip(skyc, 0, 255).astype("uint8")), (0, 0))

# ---- grass: drawn blade by blade, far to near, so it can overlap the figure
SS = 2
wave = np.asarray(Image.fromarray((rng.random((9, 22)) * 255).astype("uint8")).resize((W, H), Image.BICUBIC), float) / 255
GR = [(0, "#100e26"), (.25, "#211f47"), (.5, "#3b3a6d"), (.75, "#65649b"), (1, "#b3aed6")]


def blades(ya, yb, n):
    lay = Image.new("RGBA", (W * SS, (H + 60) * SS), (0, 0, 0, 0))
    dr = ImageDraw.Draw(lay)
    for y in np.sort(ya + (yb - ya) * rng.random(n) ** .9):
        d = (y - HZ) / (H - HZ)
        x = rng.uniform(-60, W + 30)
        q = wave[min(H - 1, max(0, int(y))), min(W - 1, max(0, int(x)))]
        ln = (9 + 74 * d ** 1.05) * rng.uniform(.65, 1.2)
        lean = ln * (.22 + .75 * q + rng.normal(0, .16))
        tone = np.clip(.80 - .52 * d + .42 * (q - .5) + rng.normal(0, .13), 0, 1)
        c = tuple(int(u) for u in ramp(np.array(tone), GR))
        wd = (1.0 + 4.0 * d) * SS / 2
        bx, by, tx, ty = x * SS, y * SS, (x + lean) * SS, (y - ln) * SS
        mxx, myy = bx + (tx - bx) * .35, by + (ty - by) * .62
        shape = [(bx - wd, by), (mxx - wd * .8, myy), (tx, ty), (mxx + wd * .8, myy), (bx + wd, by)]
        dr.polygon(shape, fill=c + (255,))
        if d > .22 and rng.random() < .55:
            dr.line([(bx + wd, by), (mxx + wd * .8, myy), (tx, ty)], fill=tuple(int(u * .45) for u in c) + (255,), width=max(1, int(d * 3)))
    return lay.resize((W, H + 60), Image.LANCZOS)


gr = np.linspace(0, 1, H - HZ)[:, None] * np.ones((1, W))
hero.paste(Image.fromarray(ramp(.70 - .55 * gr, GR).astype("uint8")), (0, HZ))
back = blades(HZ + 3, 872, 15000)
hero.paste(back, (0, 0), back)
sh = Image.new("L", (W, H), 0)
ImageDraw.Draw(sh).ellipse([CX - 330, 826, CX + 330, 906], fill=150)
hero.paste(Image.new("RGB", (W, H), "#0f1128"), (0, 0), sh.filter(ImageFilter.GaussianBlur(18)))
hero.paste(fig_im, (x0, y0), fig_a)
front = blades(872, H + 50, 5600)
hero.paste(front, (0, 0), front)


def text(im, s, x, y, px, c):
    dr = ImageDraw.Draw(im)
    for cx, cy in text_cells(s)[0]:
        dr.rectangle([x + cx * px, y + cy * px, x + cx * px + px - 1, y + cy * px + px - 1], fill=c)


for s, y, px, c in (("Harsh", 60, 13, FOAM), ("Software Engineer", H - 100, 6, LILAC)):
    x = W - 60 - text_cells(s)[1] * px
    text(hero, s, x + px // 2, y + px // 2, px, NIGHT)
    text(hero, s, x, y, px, c)
hero.save(A / "hero.webp", quality=90, method=6)

# ---- characters sweep in from the top-left corner and leave the picture behind
rnd, F = random.Random(28), np.asarray(hero)
px, steps = 5, 36
cw, ch = 6 * px, 8 * px
glyphs = [np.kron(np.array([[c == "#" for c in row] for row in g[:7]]), np.ones((px, px), bool)) for kk, g in FONT.items() if kk != " "]
cols = [np.array(rgb(c)) for c in (VIOLET, VIOLET, LILAC, "#544a75", FOAM)]
cells = [(x, y, (x / W + y / H) / 2 * .76 + rnd.random() * .07) for y in range(0, H, ch) for x in range(0, W, cw)]
frames = []
for f in range(steps + 1):
    fr = np.zeros_like(F)
    fr[:] = rgb(NIGHT)
    for x, y, start in cells:
        age = f / steps - start
        if f == steps or age > .15:
            fr[y:y + ch, x:x + cw] = F[y:y + ch, x:x + cw]
        elif age > 0:
            tile = fr[y:y + 7 * px, x:x + 5 * px]
            tile[rnd.choice(glyphs)] = F[y:y + ch, x:x + cw].mean((0, 1)) if age > .09 else rnd.choice(cols)
    frames.append(Image.fromarray(fr))
(A / "live").mkdir(exist_ok=True)
frames[0].save(A / "live/hero.webp", save_all=True, append_images=frames[1:], loop=1, duration=60, quality=78, method=4)
