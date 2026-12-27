"""Regenerate the images in branding/. Needs Pillow and the DejaVu fonts."""
import pathlib
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "branding/res"
NAME = next(l.split('"')[1] for l in (ROOT / "config.env").read_text().splitlines() if l.startswith("APP_NAME"))
TEAL, WHITE, INK = (14, 124, 123, 255), (255, 255, 255, 255), (32, 33, 36, 255)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def icon(size, radius=0.5):
    s = size * 4
    im = Image.new("RGBA", (s, s))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, s - 1, s - 1), radius * s, fill=TEAL)
    k, w = s / 60, 7 * s / 60  # Same shape as ic_launcher_foreground.xml, cropped to its middle 60 units.
    p = lambda x, y: ((x - 24) * k, (y - 24) * k)
    lines = [[p(40, 46), p(61, 46)], [p(61, 70), p(46, 70)], [p(50, 36), p(40, 46), p(50, 56)]]
    for line in lines:
        d.line(line, WHITE, round(w))
        for x, y in line:
            d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=WHITE)
    (x0, y0), (x1, y1) = p(49, 46), p(73, 70)
    d.arc((x0 - w / 2, y0 - w / 2, x1 + w / 2, y1 + w / 2), -90, 90, WHITE, round(w))
    return im.resize((size, size), Image.LANCZOS)


def text(size, color, pad=0):
    im = Image.new("RGBA", size)
    d = ImageDraw.Draw(im)
    pt = size[1]
    while d.textbbox((0, 0), NAME, ImageFont.truetype(FONT, pt))[2] > size[0] - pad or pt > size[1] * 0.75:
        pt -= 1
    d.text((pad, size[1] / 2), NAME, color, ImageFont.truetype(FONT, pt), anchor="lm")
    return im


def save(im, path):
    path = RES / path
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, lossless=True)


for dpi, k in {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}.items():
    save(icon(int(48 * k), 0.22), f"mipmap-{dpi}/ic_launcher.webp")
    save(icon(int(48 * k)), f"mipmap-{dpi}/ic_launcher_round.webp")
    w, h = int(276 * k), int(80 * k)
    for mode, color in (("normal", INK), ("private", WHITE)):
        im = Image.new("RGBA", (w, h))
        im.paste(icon(h), (0, 0))
        im.paste(text((w - h, h), color, int(12 * k)), (h, 0))
        save(im, f"drawable-{dpi}/ic_logo_wordmark_{mode}.webp")
    if dpi != "xxxhdpi":
        w, h = int(338 * k), int(60 * k)
        im = Image.new("RGBA", (w, h))
        ImageDraw.Draw(im).rounded_rectangle((0, 0, w - 1, h - 1), h // 4, fill=WHITE)
        i = icon(int(h * 0.6))
        im.paste(i, (h // 5, h // 5), i)
        save(im, f"drawable-{dpi}/fenix_search_widget.webp")
save(icon(160).crop((0, 0, 160, 160)), "drawable-nodpi/ic_wordmark_logo.webp")
save(text((419, 93), INK), "drawable-nodpi/ic_wordmark_text_normal.webp")
save(text((419, 93), WHITE), "drawable-nodpi/ic_wordmark_text_private.webp")
