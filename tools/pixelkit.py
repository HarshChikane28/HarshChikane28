"""Shared look for every image on the profile: one palette, one pixelizer."""
import numpy as np
from PIL import Image

# night -> violet -> dusk rose -> lamp gold, plus wood and foam
PALETTE = [
    "#0f0a1e", "#1a1233", "#271a4a", "#372463", "#4c2f86", "#6536b0", "#7c3aed", "#9b6bf5", "#c0a2fb",
    "#5b2d6e", "#86407f", "#b8558a", "#e07a8b", "#f6a98a", "#ffd39a", "#fff1cf",
    "#2a1622", "#4a2633", "#744040", "#a3624d", "#cf8f63",
    "#223a6b", "#2f6a8f", "#58b7b5", "#f5f0ff", "#8a7fa8", "#544a75",
]
NIGHT, FOAM, VIOLET, LILAC, GOLD = "#1a1233", "#f5f0ff", "#7c3aed", "#c0a2fb", "#ffd39a"


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


PAL = np.array([rgb(h) for h in PALETTE], float)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47


def pixelize(src, w, h, dither=14):
    """Path/Image -> w x h RGB image using only PALETTE (ordered dither)."""
    im = src if isinstance(src, Image.Image) else Image.open(src)
    a = np.asarray(im.convert("RGB").resize((w, h), Image.BOX), float)
    a = a + np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w, None] * dither
    weights = np.array([0.8, 1.2, 0.9])
    d = (((a[:, :, None, :] - PAL) * weights) ** 2).sum(-1)
    return Image.fromarray(PAL[d.argmin(-1)].astype("uint8"))


def save(im, path, scale):
    """Nearest-neighbour upscale, so every pixel is a hard square."""
    im.resize((im.width * scale, im.height * scale), Image.NEAREST).save(path, optimize=True)
