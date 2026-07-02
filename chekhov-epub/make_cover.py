#!/usr/bin/env python3
"""Render an elegant cover PNG for the Chekhov collection using Pillow."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 2400
SERIF        = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
SERIF_BOLD   = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
SERIF_ITALIC = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"

# palette -- deep antique teal with warm gold and aged-cream text
TEAL_TOP = (18, 49, 47)
TEAL_BOT = (9, 30, 29)
GOLD     = (201, 162, 75)
GOLD_DIM = (150, 122, 62)
CREAM    = (238, 230, 208)
CREAM_DIM= (198, 188, 165)


def font(path, size):
    return ImageFont.truetype(path, size)


def text_width(f, s, tracking=0):
    return sum(f.getlength(c) for c in s) + tracking * max(len(s) - 1, 0)


def draw_tracked(d, cx, y, s, f, fill, tracking=0, anchor_top=True):
    """Draw horizontally-centred text with optional letter tracking."""
    total = text_width(f, s, tracking)
    x = cx - total / 2
    asc, desc = f.getmetrics()
    for c in s:
        d.text((x, y), c, font=f, fill=fill)
        x += f.getlength(c) + tracking
    return asc + desc


def gradient(img):
    top, bot = TEAL_TOP, TEAL_BOT
    px = img.load()
    for y in range(H):
        t = y / (H - 1)
        r = int(top[0] + (bot[0] - top[0]) * t)
        g = int(top[1] + (bot[1] - top[1]) * t)
        b = int(top[2] + (bot[2] - top[2]) * t)
        for x in range(W):
            px[x, y] = (r, g, b)


def vignette(img):
    """Soft darkening toward the edges."""
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    cx, cy = W / 2, H / 2
    maxd = (cx ** 2 + cy ** 2) ** 0.5
    # coarse radial fill (step for speed)
    step = 4
    for y in range(0, H, step):
        for x in range(0, W, step):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 / maxd
            v = int(max(0, (d - 0.55)) * 235)
            md.rectangle([x, y, x + step, y + step], fill=min(v, 235))
    dark = Image.new("RGB", (W, H), (0, 0, 0))
    img.paste(dark, (0, 0), mask)


def diamond(d, cx, cy, r, fill):
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=fill)


def fleuron(d, cx, y, scale=1.0, color=GOLD):
    """A small horizontal flourish: rules + central diamond + flanking dots."""
    w = int(150 * scale)
    r = int(9 * scale)
    d.line([(cx - w, y), (cx - int(26 * scale), y)], fill=color, width=max(1, int(2 * scale)))
    d.line([(cx + int(26 * scale), y), (cx + w, y)], fill=color, width=max(1, int(2 * scale)))
    diamond(d, cx, y, r, color)
    diamond(d, cx - int(w * 0.72), y, int(4 * scale), color)
    diamond(d, cx + int(w * 0.72), y, int(4 * scale), color)
    dd = int(4.5 * scale)
    d.ellipse([cx - int(18 * scale) - dd, y - dd, cx - int(18 * scale) + dd, y + dd], fill=color)
    d.ellipse([cx + int(18 * scale) - dd, y - dd, cx + int(18 * scale) + dd, y + dd], fill=color)


def frame(d):
    m = 70
    d.rectangle([m, m, W - m, H - m], outline=GOLD, width=3)
    d.rectangle([m + 14, m + 14, W - m - 14, H - m - 14], outline=GOLD_DIM, width=1)
    # corner diamonds
    for cx in (m, W - m):
        for cy in (m, H - m):
            diamond(d, cx, cy, 12, GOLD)


def main():
    img = Image.new("RGB", (W, H), TEAL_TOP)
    gradient(img)
    vignette(img)
    d = ImageDraw.Draw(img)
    frame(d)

    cx = W // 2
    fleuron(d, cx, 360, scale=1.15)

    # author
    fa = font(SERIF, 92)
    draw_tracked(d, cx, 430, "ANTON CHEKHOV", fa, GOLD, tracking=14)

    # thin rule
    d.line([(cx - 250, 560), (cx + 250, 560)], fill=GOLD_DIM, width=2)

    # main title
    ft = font(SERIF_BOLD, 220)
    draw_tracked(d, cx, 620, "FIVE", ft, CREAM, tracking=10)
    draw_tracked(d, cx, 850, "STORIES", ft, CREAM, tracking=10)

    # subtitle
    fs = font(SERIF_ITALIC, 74)
    draw_tracked(d, cx, 1120, "Selected Short Fiction", fs, CREAM_DIM)

    fleuron(d, cx, 1290, scale=1.0)

    # contents list
    titles = [
        "The Lady with the Dog",
        "The Bet",
        "Gooseberries",
        "The Death of a Government Clerk",
        "Vanka",
    ]
    fl = font(SERIF_ITALIC, 66)
    y = 1440
    for t in titles:
        draw_tracked(d, cx, y, t, fl, CREAM, tracking=1)
        y += 118

    fleuron(d, cx, y + 40, scale=1.0)

    # foot
    ff = font(SERIF, 48)
    draw_tracked(d, cx, H - 250, "1883 – 1899", ff, GOLD, tracking=8)

    img.save("build/OEBPS/images/cover.png", "PNG")
    # small thumbnail sanity
    print("cover.png written", img.size)


if __name__ == "__main__":
    import os
    os.makedirs("build/OEBPS/images", exist_ok=True)
    main()
