"""Draws every AKIVPN icon for Windows, Android and the web from one mark: a shield with an A cut out.

    python tool/logo/make_logo.py      (needs Pillow; run from the repository's root)

The same path is written into assets/images/logo.svg and the Android vectors. Two copies are kept by
hand: eclipse_button_painter.dart (the connect button) and phone_import_page.dart.
"""
import os
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SHIELD = (
    "M30.4 1.9C31.4 1.5 32.6 1.5 33.6 1.9L54.6 9.6C56.4 10.3 57.6 12 57.6 13.9V30.5"
    "C57.6 45.8 47.6 57.6 33.5 62.2C32.5 62.5 31.5 62.5 30.5 62.2C16.4 57.6 6.4 45.8 6.4 30.5"
    "V13.9C6.4 12 7.6 10.3 9.4 9.6L30.4 1.9Z"
)
LETTER = "M28.2 15.5L35.8 15.5L47.5 46.5L39.9 46.5L37.4 39.6L26.6 39.6L24.1 46.5L16.5 46.5Z"
COUNTER = "M32 24.4L35.3 33.6L28.7 33.6Z"
MARK = SHIELD + LETTER + COUNTER

BLUE = "#455FE9"
TILE_TOP, TILE_BOTTOM = (91, 119, 255), (45, 66, 214)
TILE = "#3F58E8"
SS = 8  # supersampling
RES = Path("android/app/src/main/res")
IMAGES = Path("assets/images")


def full(path):
    """Windows needs the \\\\?\\ form for paths over 260 characters."""
    path = os.path.abspath(path)
    os.makedirs(("\\\\?\\" if os.name == "nt" else "") + os.path.dirname(path), exist_ok=True)
    return ("\\\\?\\" if os.name == "nt" else "") + path


def polygons(d):
    out, pts, x, y, cmd = [], [], 0.0, 0.0, ""
    tok = re.findall(r"[MLVHCZ]|-?\d*\.?\d+", d)
    i = 0

    def take(n):
        nonlocal i
        i += n
        return [float(t) for t in tok[i - n : i]]

    while i < len(tok):
        if tok[i].isalpha():
            cmd = tok[i]
            i += 1
        if cmd == "M":
            x, y = take(2)
            pts, cmd = [(x, y)], "L"
        elif cmd == "L":
            x, y = take(2)
            pts.append((x, y))
        elif cmd == "V":
            (y,) = take(1)
            pts.append((x, y))
        elif cmd == "C":
            a, b, c, e, x2, y2 = take(6)
            for s in range(1, 33):
                t, u = s / 32, 1 - s / 32
                pts.append((
                    u**3 * x + 3 * u * u * t * a + 3 * u * t * t * c + t**3 * x2,
                    u**3 * y + 3 * u * u * t * b + 3 * u * t * t * e + t**3 * y2,
                ))
            x, y = x2, y2
        elif cmd == "Z":
            out.append(pts)
    return out


def mask(size, scale, dx, dy, d=MARK):
    """The mark at [scale] pixels a unit, its 64-unit box at (dx, dy). Holes alternate, as even-odd."""
    w, h = size
    m = Image.new("L", (w * SS, h * SS), 0)
    draw = ImageDraw.Draw(m)
    for n, poly in enumerate(polygons(d)):
        draw.polygon([((px * scale + dx) * SS, (py * scale + dy) * SS) for px, py in poly], fill=0 if n % 2 else 255)
    return m


def down(m, size):
    return m.resize(size, Image.LANCZOS)


def colored(m, color):
    im = Image.new("RGBA", m.size, color)
    im.putalpha(m)
    return im


def mark(px, color, part=1.0):
    """The mark alone, centred, taking [part] of the picture."""
    s = px * part / 64
    o = (px - 64 * s) / 2
    return colored(down(mask((px, px), s, o, o), (px, px)), color)


def tile(px, shape, part=0.62, margin=0.0):
    """The white mark on the blue tile: `square`, `round` (corners) or `circle`."""
    grad = Image.new("RGB", (1, 256))
    for y in range(256):
        grad.putpixel((0, y), tuple(round(a + (b - a) * y / 255) for a, b in zip(TILE_TOP, TILE_BOTTOM)))
    im = grad.resize((px, px), Image.BICUBIC).convert("RGBA")
    a = Image.new("L", (px * SS, px * SS), 0)
    d = ImageDraw.Draw(a)
    e = margin * px * SS
    box = (e, e, px * SS - e - 1, px * SS - e - 1)
    if shape == "square":
        d.rectangle(box, fill=255)
    elif shape == "round":
        d.rounded_rectangle(box, radius=(box[2] - box[0]) * 0.22, fill=255)
    else:
        d.ellipse(box, fill=255)
    im.putalpha(down(a, (px, px)))
    im.alpha_composite(mark(px, "white", part * (1 - 2 * margin)))
    return im


def tray(px, fill, line=None, letter=None, halo=None):
    """A tray icon: the mark in [fill], edged with [line]; [letter] is the mode's badge, top left."""
    s = px * (0.90 if line else 0.97) / 64
    o = (px - 64 * s) / 2
    dy = o + (px * 0.03 if letter else 0)
    big = (px * SS, px * SS)
    im = Image.new("RGBA", big, (0, 0, 0, 0))
    body = mask((px, px), s, o, dy)
    shield = mask((px, px), s, o, dy, SHIELD)

    def grown(by):
        # a stroke along the outline, joined to the shield
        g = shield.copy()
        poly = [((x * s + o) * SS, (y * s + dy) * SS) for x, y in polygons(SHIELD)[0]]
        ImageDraw.Draw(g).line(poly + poly[:2], fill=255, width=round(2 * by * SS), joint="curve")
        return g

    unit = px / 128
    if halo:
        im.paste(Image.new("RGBA", big, halo), (0, 0), grown(6 * unit))
    if line:
        # the dark edge, and the letter in the same dark colour: it stays readable on any taskbar
        im.paste(Image.new("RGBA", big, line), (0, 0), grown(3.5 * unit))
    im.paste(Image.new("RGBA", big, fill), (0, 0), body)
    if letter:
        d = ImageDraw.Draw(im)
        r, c = 31 * unit * SS, 32 * unit * SS
        d.ellipse((c - r, c - r, c + r, c + r), fill=line)
        r2 = r - 5 * unit * SS
        d.ellipse((c - r2, c - r2, c + r2, c + r2), fill=fill)
        font = ImageFont.truetype(FONT, round(46 * unit * SS))
        d.text((c, c), letter, font=font, fill=line, anchor="mm")
    return im.resize((px, px), Image.LANCZOS)


FONT = next(
    f for f in ("C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf") if os.path.exists(f)
)


def ico(path, draw, sizes=(16, 32, 48, 64, 128, 256)):
    ims = [draw(s) for s in sizes]
    ims[-1].save(full(path), format="ICO", sizes=[(s, s) for s in sizes], append_images=ims[:-1])


def vector(path, viewport, scale, x, y, color, width, note):
    full(path)
    text = f"""<?xml version="1.0" encoding="utf-8"?>
<!-- {note} Made by tool/logo/make_logo.py. -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="{width}dp"
    android:height="{width}dp"
    android:viewportWidth="{viewport}"
    android:viewportHeight="{viewport}">
    <group
        android:scaleX="{scale}"
        android:scaleY="{scale}"
        android:translateX="{x}"
        android:translateY="{y}">
        <path
            android:fillColor="{color}"
            android:fillType="evenOdd"
            android:pathData="{MARK}" />
    </group>
</vector>
"""
    Path(full(path)).write_text(text, encoding="utf-8", newline="\n")


def main():
    svg = (
        '<svg width="64" height="64" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">\n'
        f'<path fill-rule="evenodd" clip-rule="evenodd" d="{MARK}" fill="{BLUE}"/>\n</svg>\n'
    )
    Path(IMAGES / "logo.svg").write_text(svg, encoding="utf-8", newline="\n")

    # tray: blue while off, green when connected (with the mode's letter), red on an error
    green, green_line = "#7CFF99", "#00632C"
    red, red_line = "#FF8A8A", "#7D1F1F"
    kinds = {
        "tray_icon": dict(fill="#0096FF"),
        "tray_icon_dark": dict(fill=BLUE, line="#FFFFFF"),
        "tray_icon_connected": dict(fill=green, line=green_line),
        "tray_icon_connected_light": dict(fill=green, line=green_line),
        "tray_icon_connected_dark": dict(fill=green, line=green_line),
        "tray_icon_connected_outlined": dict(fill="#00D447", line="#262626", halo="#FFFFFF"),
        "tray_icon_connected_vpn": dict(fill=green, line=green_line, letter="V"),
        "tray_icon_connected_proxy": dict(fill=green, line=green_line, letter="P"),
        "tray_icon_connected_system_proxy": dict(fill=green, line=green_line, letter="S"),
        "tray_icon_connected_router": dict(fill=green, line=green_line, letter="R"),
        "tray_icon_disconnected": dict(fill=red, line=red_line),
    }
    for name, k in kinds.items():
        tray(128, **k).save(full(IMAGES / f"{name}.png"))
        if os.path.exists(full(IMAGES / f"{name}.ico")):
            ico(IMAGES / f"{name}.ico", lambda s, k=k: tray(s, **k), (16, 32, 48, 64, 128))

    # Windows, the web, the 1024 px source
    ico("windows/runner/resources/app_icon.ico", lambda s: tile(s, "round", 0.74 if s <= 32 else 0.66))
    tile(1024, "round").save(full("web/icon.png"))
    tile(1024, "round").save(full(IMAGES / "source/ic_launcher_border.png"))

    # Android
    vector(RES / "drawable/ic_launcher_foreground.xml", 108, 0.8, 28.4, 28.4, "#FFFFFFFF", 108, "The launcher icon's shield.")
    vector(RES / "drawable/android12splash.xml", 108, 0.8, 28.4, 28.4, BLUE, 108, "The splash of Android 12 and newer.")
    vector(RES / "drawable/widget_hi.xml", 64, 1, 0, 0, "#FFFFFFFF", 24, "The connect button's mark, white: the widget tints it.")
    for dpi, k in {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}.items():
        px = round(48 * k)
        tile(px, "round", margin=0.06).save(full(RES / f"mipmap-{dpi}/ic_launcher.webp"), lossless=True)
        tile(px, "circle", 0.58, margin=0.03).save(full(RES / f"mipmap-{dpi}/ic_launcher_round.webp"), lossless=True)
        if dpi != "xxxhdpi":
            mark(round(24 * k), "white", 0.92).save(full(RES / f"drawable-{dpi}/ic_stat_logo.png"))
    mark(324, BLUE, 0.80).save(full(RES / "drawable-xxxhdpi/splash.png"))
    tile(512, "square").save(full("android/app/src/main/ic_launcher-playstore.png"))

    # Android TV's banner: the mark and the name
    banner = Image.new("RGBA", (320, 180), "#F0F3FA")
    banner.alpha_composite(mark(76, BLUE), (30, 52))
    big = Image.new("L", (320 * SS, 180 * SS), 0)
    ImageDraw.Draw(big).text((118 * SS, 90 * SS), "AKIVPN", font=ImageFont.truetype(FONT, 44 * SS), fill=255, anchor="lm")
    banner.alpha_composite(colored(down(big, (320, 180)), "#2B3245"))
    banner.convert("RGB").save(full(RES / "mipmap-xhdpi/ic_banner.png"))


if __name__ == "__main__":
    main()
