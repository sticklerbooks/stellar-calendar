"""Builds the app icon from the Orion asterism photo already in web/img/app/.
Produces: icon-192.png, icon-512.png (any-purpose) and icon-512-maskable.png
(safe-zone padded, for Android adaptive icon masks). Run: python make_icons.py
"""
import math
import os
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "web", "img", "app", "orion.jpg")
OUT = os.path.join(HERE, "web")

NIGHT = (11, 16, 38)
GOLD = (240, 201, 107)


def star_points(cx, cy, r_out, r_in, n=4, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


# Crop box hand-picked from the source photo (800x450): the hunter's shoulders,
# belt, and feet, tight enough to still read at a 40px tab-bar size.
CROP = (150, 0, 600, 450)  # -> 450x450, square already
# The belt's position inside that crop, used to place an aligned glow — not an
# invented mark, the actual three stars, just made to survive shrinking.
BELT_CENTER = (255 / 450, 235 / 450)


def square_crop(im):
    return im.crop(CROP)


def bloom(im, threshold=170, blur=10, strength=1.6):
    """Screen-blend a blurred bright-pass over the image so the real stars
    gain a glow that survives being shrunk to icon sizes."""
    gray = im.convert("L")
    bright = gray.point(lambda p: 255 if p > threshold else 0)
    mask = Image.merge("RGB", (bright, bright, bright)).filter(
        ImageFilter.GaussianBlur(blur))
    # screen blend: 255 - (255-a)(255-b)/255
    import numpy as np
    a = np.asarray(im).astype(float)
    b = np.asarray(mask).astype(float) * strength
    b = b.clip(0, 255)
    out = 255 - (255 - a) * (255 - b) / 255
    return Image.fromarray(out.clip(0, 255).astype("uint8"))


def base_tile(size, inset_frac=0.0):
    """The square photo tile, toned to the app's night-sky palette, at `size`
    px, optionally inset by inset_frac (for the maskable safe zone)."""
    im = square_crop(Image.open(SRC)).convert("RGB")
    content = int(size * (1 - 2 * inset_frac))
    im = im.resize((content, content), Image.LANCZOS)

    # punch up the real stars so the constellation shape survives shrinking
    im = ImageEnhance.Brightness(im).enhance(1.35)
    im = ImageEnhance.Contrast(im).enhance(1.45)
    im = ImageEnhance.Color(im).enhance(1.25)
    im = bloom(im, threshold=150, blur=max(2, content // 45), strength=1.5)

    tile = Image.new("RGB", (size, size), NIGHT)
    off = (size - content) // 2
    tile.paste(im, (off, off))

    # light vignette at the very edges only, to blend into rounded corners
    veil = Image.new("L", (size, size), 0)
    vd = ImageDraw.Draw(veil)
    cx = cy = size / 2
    for r in range(int(size * 0.72), int(size * 0.55), -1):
        t = (r - size * 0.55) / (size * 0.17)
        vd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=int(140 * t))
    dark = Image.new("RGB", (size, size), NIGHT)
    tile = Image.composite(dark, tile, veil)
    return tile


def add_belt_glow(tile, size, inset_frac=0.0):
    """A soft gold glow aligned to the belt's actual position in the crop —
    the emotional center of the mark, reinforced rather than invented."""
    content = size * (1 - 2 * inset_frac)
    off = (size - content) / 2
    cx = off + BELT_CENTER[0] * content
    cy = off + BELT_CENTER[1] * content
    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    r = content * 0.16
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD + (60,))
    glow = glow.filter(ImageFilter.GaussianBlur(r * 0.5))
    tile = Image.alpha_composite(tile.convert("RGBA"), glow).convert("RGB")
    return tile


def rounded(im, radius_frac=0.22):
    size = im.size[0]
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, size - 1, size - 1], radius=int(size * radius_frac), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, (0, 0), mask)
    return out


def make_icon(size, path, maskable=False):
    if maskable:
        # Android keeps only the inner ~66% safe zone visible through the mask,
        # so the photo must be inset well beyond that to survive any mask shape.
        tile = base_tile(size, inset_frac=0.14)
        tile = add_belt_glow(tile, size, inset_frac=0.14)
        tile.save(path, "PNG")
    else:
        tile = base_tile(size)
        tile = add_belt_glow(tile, size)
        tile = rounded(tile)
        tile.save(path, "PNG")
    print("wrote", path, tile.size)


if __name__ == "__main__":
    make_icon(192, os.path.join(OUT, "icon-192.png"))
    make_icon(512, os.path.join(OUT, "icon-512.png"))
    make_icon(512, os.path.join(OUT, "icon-512-maskable.png"), maskable=True)
