"""Builds the pixel-lettered skill chips and section headers for the README.

Run:  python tools/build_labels.py [contact_sheet_dir]
Writes assets/chips/<slug>.png and assets/head-*.png. If contact_sheet_dir is
given, also writes labels_white.png and labels_dark.png there, one sheet of
every output on a white and on a #0d1117 background.

Every output is a 1x RGBA canvas (one font pixel = one image pixel) with a
1 px VIOLET border whose four corner pixels are transparent, then upscaled
with nearest neighbour. No antialiasing, no system fonts, no animation.
"""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from pixelfont import draw_text, text_size  # noqa: E402
from pixelkit import FOAM, NIGHT, VIOLET  # noqa: E402

ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "assets")
CHIP_DIR = os.path.join(ASSETS, "chips")

CHIP_SCALE = 6
HEAD_SCALE = 8

CHIPS = [
    "Python", "TypeScript", "JavaScript", "SQL", "React", "Tailwind", "FastAPI",
    "Flask", "Supabase", "PostgreSQL", "Redis", "Celery", "Docker", "Playwright",
    "PyTorch", "scikit-learn", "Ollama", "Gemini", "Blender",
]

HEADERS = [
    ("head-skills.png", "Skills"),
    ("head-projects.png", "Projects"),
    ("head-interests.png", "Interests"),
    ("head-voyage.png", "The voyage so far"),
]

# Chip: 5 px side padding, 4 px top, 3 px bottom, 8-row text box, 1 px border.
CHIP_H = 2 + 4 + 8 + 3  # 17 px, identical for every chip

# Header: 8 px side padding, 5 px top/bottom, 1 px shadow, 1 px border.
HEAD_H = 2 + 5 + 8 + 1 + 5  # 21 px


def _rgba(hex_colour):
    return tuple(int(hex_colour[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def _frame(w, h):
    """NIGHT canvas with a 1 px VIOLET border and transparent corners."""
    im = Image.new("RGBA", (w, h), _rgba(NIGHT))
    ImageDraw.Draw(im).rectangle([0, 0, w - 1, h - 1], outline=VIOLET)
    for cx, cy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        im.putpixel((cx, cy), (0, 0, 0, 0))
    return im


def make_chip(text):
    tw, _ = text_size(text)
    im = _frame(tw + 12, CHIP_H)
    # left pad 5 (cols 1-5), text starts at col 6; top pad 4 (rows 1-4), text at row 5
    draw_text(im, text, 6, 5, 1, FOAM)
    return im


def make_header(text):
    tw, _ = text_size(text)
    im = _frame(tw + 19, HEAD_H)
    # left pad 8 (cols 1-8), text at col 9; top pad 5 (rows 1-5), text at row 6
    draw_text(im, text, 9, 6, 1, FOAM, shadow="#4c2f86")
    return im


def _upscale(im, scale):
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def _contact_sheet(items, bg, path, margin=32, gap=24, row_max=1500):
    """items: list of upscaled RGBA images. Headers first, chips flow after."""
    rows, cur, cur_w, cur_h = [], [], 0, 0
    for im in items:
        if cur and cur_w + gap + im.width > row_max:
            rows.append((cur, cur_w, cur_h))
            cur, cur_w, cur_h = [], 0, 0
        cur_w += (gap if cur else 0) + im.width
        cur_h = max(cur_h, im.height)
        cur.append(im)
    if cur:
        rows.append((cur, cur_w, cur_h))
    W = max(r[1] for r in rows) + 2 * margin
    H = sum(r[2] for r in rows) + gap * (len(rows) - 1) + 2 * margin
    sheet = Image.new("RGBA", (W, H), bg)
    y = margin
    for row, row_w, row_h in rows:
        x = margin
        for im in row:
            sheet.paste(im, (x, y), im)
            x += im.width + gap
        y += row_h + gap
    sheet.save(path, optimize=True)


def main(sheet_dir=None):
    os.makedirs(CHIP_DIR, exist_ok=True)
    head_items = []
    for fname, text in HEADERS:
        small = make_header(text)
        big = _upscale(small, HEAD_SCALE)
        big.save(os.path.join(ASSETS, fname), optimize=True)
        head_items.append(big)

    chip_items = []
    for text in CHIPS:
        slug = text.lower()
        small = make_chip(text)
        big = _upscale(small, CHIP_SCALE)
        big.save(os.path.join(CHIP_DIR, slug + ".png"), optimize=True)
        chip_items.append(big)

    if sheet_dir:
        os.makedirs(sheet_dir, exist_ok=True)
        items = head_items + chip_items
        _contact_sheet(items, (255, 255, 255, 255), os.path.join(sheet_dir, "labels_white.png"))

        _contact_sheet(items, _rgba("#0d1117"), os.path.join(sheet_dir, "labels_dark.png"))

    print(f"wrote {len(head_items)} headers and {len(chip_items)} chips")
    print("chip height:", chip_items[0].height, "px")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
