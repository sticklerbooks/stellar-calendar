"""
Extract the asterism photographs from the source workbook and render two sets:

  web/img/wall/<slug>.jpg   1200 x 670  -- top panel of the printed wall calendar
  web/img/app/<slug>.jpg     800 x 450  -- banners and backdrops in the app

Sources whose aspect is far from the target are centred over a blurred,
enlarged copy of themselves so the whole asterism stays visible.

Run: python prep_images.py
"""

import io
import os
import zipfile

from PIL import Image, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(os.path.expanduser("~"), "Downloads", "Stellar Calendar.xlsx")

# workbook media file -> month slug (mapping read from the sheet's drawing XML)
MEDIA = {
    "image4.png": "sirius",
    "image14.png": "gemini",
    "image2.png": "leo",
    "image3.png": "spica",
    "image10.png": "arcturus",
    "image5.png": "scorpio",
    "image7.png": "sagittarius",
    "image9.png": "altair",
    "image16.png": "aquarius",
    "image6.png": "pegasus",
    "image11.png": "aries",
    "image15.png": "pleiades",
    "image13.png": "orion",
}

TARGETS = {"wall": (1200, 670), "app": (800, 450)}


def render(src, size):
    tw, th = size
    target_aspect = tw / th
    src_aspect = src.width / src.height

    if src_aspect >= target_aspect * 0.92:
        # wide enough: scale to cover and centre-crop
        scale = max(tw / src.width, th / src.height)
        img = src.resize((max(1, round(src.width * scale)),
                          max(1, round(src.height * scale))), Image.LANCZOS)
        left = (img.width - tw) // 2
        top = (img.height - th) // 2
        out = img.crop((left, top, left + tw, top + th))
    else:
        # too narrow: blurred bleed behind the full, sharp image
        scale = max(tw / src.width, th / src.height)
        bg = src.resize((max(1, round(src.width * scale)),
                         max(1, round(src.height * scale))), Image.LANCZOS)
        left = (bg.width - tw) // 2
        top = (bg.height - th) // 2
        bg = bg.crop((left, top, left + tw, top + th))
        bg = bg.filter(ImageFilter.GaussianBlur(radius=tw * 0.03))
        bg = ImageEnhance.Brightness(bg).enhance(0.72)
        fs = th / src.height
        fg = src.resize((max(1, round(src.width * fs)), th), Image.LANCZOS)
        # feather the vertical edges so the sharp plate melts into the bleed
        feather = max(8, fg.width // 6)
        mask = Image.new("L", fg.size, 255)
        px = mask.load()
        for x in range(feather):
            v = round(255 * (x / feather))
            for y in range(fg.height):
                px[x, y] = v
                px[fg.width - 1 - x, y] = v
        bg.paste(fg, ((tw - fg.width) // 2, 0), mask)
        out = bg

    # gentle lift so the stars carry on paper as well as on screen
    out = ImageEnhance.Contrast(out).enhance(1.08)
    out = ImageEnhance.Brightness(out).enhance(1.05)
    return out.convert("RGB")


def main():
    if not os.path.exists(SOURCE):
        raise SystemExit(f"source workbook not found: {SOURCE}")
    z = zipfile.ZipFile(SOURCE)
    for kind, size in TARGETS.items():
        os.makedirs(os.path.join(HERE, "web", "img", kind), exist_ok=True)

    for media, slug in MEDIA.items():
        src = Image.open(io.BytesIO(z.read("xl/media/" + media)))
        if src.mode != "RGB":
            src = src.convert("RGB")
        for kind, size in TARGETS.items():
            out = render(src, size)
            path = os.path.join(HERE, "web", "img", kind, slug + ".jpg")
            out.save(path, "JPEG", quality=82, optimize=True, progressive=True)
        print(f"{slug:12s} {src.width}x{src.height} -> wall+app")

    total = 0
    for kind in TARGETS:
        d = os.path.join(HERE, "web", "img", kind)
        total += sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d))
    print(f"total image payload: {total/1024:.0f} KB")


if __name__ == "__main__":
    main()
