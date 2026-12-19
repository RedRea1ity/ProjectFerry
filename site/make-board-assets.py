#!/usr/bin/env python3
"""Generate per-board visual & audio packs for the sibling imageboards.

Run from anywhere: py -3 site/make-board-assets.py
Outputs live in site/public/boards/<board>/ and site/public/boards/scp/.
"""
from __future__ import annotations

import math
import random
import shutil
import struct
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "assets-src"
SCP_SRC = SRC / "scp"
KISEKI_SRC = SRC / "kiseki"
PUBLIC = ROOT / "public"
OUT = PUBLIC / "boards"

FONT_CANDIDATES = [
    Path("C:/Windows/Fonts/msyhbd.ttc"),
    Path("C:/Windows/Fonts/msyh.ttc"),
    Path("C:/Windows/Fonts/simhei.ttf"),
]
MONO_CANDIDATES = [
    Path("C:/Windows/Fonts/consola.ttf"),
    Path("C:/Windows/Fonts/cour.ttf"),
]
_FONT_CACHE: dict[tuple[bool, int], ImageFont.FreeTypeFont] = {}


def font(size: int, mono: bool = False):
    key = (mono, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    for p in (MONO_CANDIDATES if mono else FONT_CANDIDATES):
        if p.exists():
            f = ImageFont.truetype(str(p), size)
            _FONT_CACHE[key] = f
            return f
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def pick_font(text: str, size: int, prefer_mono: bool = False):
    """Never render non-ASCII text with Consola (prevents tofu boxes)."""
    has_non_ascii = any(ord(c) > 127 for c in (text or ""))
    return font(size, mono=(prefer_mono and not has_non_ascii))


def hexrgb(value: str):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def canvas(size, color="#14171b"):
    return Image.new("RGB", size, hexrgb(color))


def fit(img: Image.Image, size, contain=True, nearest=False):
    resample = Image.Resampling.NEAREST if nearest else Image.Resampling.LANCZOS
    if contain:
        return ImageOps.contain(img, size, resample)
    return ImageOps.fit(img, size, resample)


def text_center(draw, box, text, size: int, fill, prefer_mono=False, spacing=4, align="center"):
    fnt = pick_font(text, size, prefer_mono=prefer_mono)
    x0, y0, x1, y1 = box
    bb = draw.multiline_textbbox((0, 0), text, font=fnt, spacing=spacing, align=align)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    draw.multiline_text(
        ((x0 + x1 - w) / 2, (y0 + y1 - h) / 2 - bb[1]),
        text,
        font=fnt,
        fill=fill,
        spacing=spacing,
        align=align,
    )


def scanlines(img: Image.Image, alpha=20, gap=4):
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    for y in range(0, img.height, gap):
        d.line((0, y, img.width, y), fill=(0, 0, 0, alpha))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def corner_marks(draw, color, inset=10, length=20, width=2):
    w, h = draw._image.size
    for x, y, sx, sy in [
        (inset, inset, 1, 1),
        (w - inset, inset, -1, 1),
        (inset, h - inset, 1, -1),
        (w - inset, h - inset, -1, -1),
    ]:
        draw.line((x, y, x + sx * length, y), fill=color, width=width)
        draw.line((x, y, x, y + sy * length), fill=color, width=width)


def rounded_panel(draw, box, fill, outline, radius=8, width=2):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def cutout(src: Image.Image, bg, tolerance=38) -> Image.Image:
    """Knock out flat edge-connected background; preserve character interiors."""
    rgba = src.convert("RGBA")
    px = rgba.load()
    seen = set()
    stack = []
    for x in range(rgba.width):
        stack.extend(((x, 0), (x, rgba.height - 1)))
    for y in range(rgba.height):
        stack.extend(((0, y), (rgba.width - 1, y)))
    while stack:
        x, y = stack.pop()
        if (x, y) in seen or not (0 <= x < rgba.width and 0 <= y < rgba.height):
            continue
        seen.add((x, y))
        r, g, b, a = px[x, y]
        if a == 0:
            stack.extend(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))
            continue
        if max(abs(r - bg[0]), abs(g - bg[1]), abs(b - bg[2])) > tolerance:
            continue
        px[x, y] = (r, g, b, 0)
        stack.extend(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))
    return rgba


def tint_rgba(rgba: Image.Image, color: str, strength: float = 0.45) -> Image.Image:
    base = rgba.convert("RGBA")
    solid = Image.new("RGBA", base.size, hexrgb(color) + (255,))
    solid.putalpha(base.getchannel("A"))
    blended = Image.blend(base, solid, strength)
    blended.putalpha(base.getchannel("A"))
    return blended


def colorize_emblem(emblem_rgba: Image.Image, color: str, alpha_scale: float = 1.0) -> Image.Image:
    em = emblem_rgba.convert("RGBA")
    a = em.getchannel("A")
    if alpha_scale < 1.0:
        a = a.point(lambda v: int(v * alpha_scale))
    solid = Image.new("RGBA", em.size, hexrgb(color) + (255,))
    solid.putalpha(a)
    return solid


def paste_center(im: Image.Image, src: Image.Image, center, size, nearest=False):
    asset = fit(src.convert("RGBA"), size, contain=True, nearest=nearest)
    x = int(center[0] - asset.width / 2)
    y = int(center[1] - asset.height / 2)
    if im.mode == "RGBA":
        im.alpha_composite(asset, (x, y))
    else:
        im.paste(asset, (x, y), asset)


def crop_subject(img: Image.Image, pad=4) -> Image.Image:
    rgba = img.convert("RGBA")
    bb = rgba.getbbox()
    if not bb:
        return rgba
    x0 = max(0, bb[0] - pad)
    y0 = max(0, bb[1] - pad)
    x1 = min(rgba.width, bb[2] + pad)
    y1 = min(rgba.height, bb[3] + pad)
    return rgba.crop((x0, y0, x1, y1))


def load_sources():
    tentacle_raw = Image.open(SRC / "tentacle.jpg").convert("RGB")
    postbox_rgba = cutout(tentacle_raw, (28, 31, 34), 44)
    ferry_portrait_raw = Image.open(PUBLIC / "ferry-portrait-l10n.webp").convert("RGBA")
    ferry_lastboat_raw = Image.open(PUBLIC / "ferry-last-boat-l10n.webp").convert("RGBA")
    return {
        "postbox": postbox_rgba,
        "bee": Image.open(SRC / "bee.png").convert("RGBA"),
        "honey": Image.open(SRC / "honey.png").convert("RGBA"),
        "package": Image.open(SRC / "package.png").convert("RGBA"),
        "scp_emblem": Image.open(SCP_SRC / "ic_scp_emblem.png").convert("RGBA"),
        "scp_3d": Image.open(SCP_SRC / "scp-logo-3d.png").convert("RGBA"),
        "rean_sd": crop_subject(Image.open(KISEKI_SRC / "rean_sd.png")),
        "rean_acad": crop_subject(Image.open(KISEKI_SRC / "rean_academy.png")),
        "estelle_acad": crop_subject(Image.open(KISEKI_SRC / "estelle_academy.png")),
        "estelle_p2": crop_subject(Image.open(KISEKI_SRC / "estelle_p2.png")),
        "estelle_p5": crop_subject(Image.open(KISEKI_SRC / "estelle_p5.png")),
        "estelle_p7": crop_subject(Image.open(KISEKI_SRC / "estelle_p7.png")),
        "estelle_p8": crop_subject(Image.open(KISEKI_SRC / "estelle_p8.png")),
        "tita": Image.open(KISEKI_SRC / "tita_pixel.png").convert("RGBA"),
        "alison_ae": Image.open(KISEKI_SRC / "alison_ae.png").convert("RGBA"),
        "ferry_icon": Image.open(PUBLIC / "ferry-icon.png").convert("RGBA"),
        "ferry_chibi": crop_subject(Image.open(PUBLIC / "ferry-chibi-disc.webp")),
        "ferry_portrait_bust": ferry_portrait_raw.crop((140, 20, 884, 764)),
        "ferry_lastboat_bust": ferry_lastboat_raw.crop((140, 40, 884, 784)),
        "marsey_smug": crop_subject(Image.open(PUBLIC / "marsey-charon-smug.webp")),
        "marsey_panic": crop_subject(Image.open(PUBLIC / "marsey-charon-panic.webp")),
        "marsey_shill": crop_subject(Image.open(PUBLIC / "marsey-charon-shill.webp")),
    }


def postbox_variant(srcs, mode: str) -> Image.Image:
    """Create genuinely distinct Green Postbox (绿邮筒 / 瞳图) meme variants."""
    base = srcs["postbox"].copy()
    w, h = base.size  # 175x175 roughly
    sx, sy = w / 175.0, h / 175.0

    def pt(x, y):
        return (int(x * sx), int(y * sy))

    def box(x0, y0, x1, y1):
        return (int(x0 * sx), int(y0 * sy), int(x1 * sx), int(y1 * sy))

    if mode == "pb_approve":
        pb = tint_rgba(base, "#30ff88", 0.18)
        d = ImageDraw.Draw(pb)
        # Pixel Deal-With-It sunglasses over visor
        d.rectangle(box(20, 56, 112, 74), fill="#060809", outline="#7ee787", width=2)
        d.rectangle(box(24, 59, 64, 71), fill="#0e1418")
        d.rectangle(box(70, 59, 108, 71), fill="#0e1418")
        # White specular glint
        d.line([pt(28, 62), pt(38, 69)], fill="#ffffff", width=2)
        d.line([pt(74, 62), pt(84, 69)], fill="#ffffff", width=2)
        # Sunglasses arm
        d.line([pt(110, 62), pt(142, 54)], fill="#060809", width=4)
        # Small +1 pill
        d.rectangle(box(122, 10, 170, 42), fill="#134e2a", outline="#7ee787", width=2)
        text_center(d, box(122, 10, 170, 42), "+1", 18, "#c8ffd8", prefer_mono=True)
        return pb

    if mode == "pb_kill":
        pb = tint_rgba(base, "#d92638", 0.34)
        d = ImageDraw.Draw(pb)
        # Glowing laser eyes & beams
        for ex, ey in [(50, 66), (82, 66)]:
            d.ellipse(box(ex - 11, ey - 11, ex + 11, ey + 11), fill="#ff2a3c")
            d.ellipse(box(ex - 5, ey - 5, ex + 5, ey + 5), fill="#fff4a8")
            d.polygon([pt(ex, ey - 4), pt(0, ey - 18), pt(0, ey + 18)], fill=(255, 55, 70, 220))
            d.polygon([pt(ex, ey - 2), pt(w, ey - 10), pt(w, ey + 10)], fill=(255, 55, 70, 180))
        d.line([pt(28, 48), pt(62, 58)], fill="#100507", width=5)
        d.line([pt(104, 48), pt(70, 58)], fill="#100507", width=5)
        return pb

    if mode == "pb_redact":
        pb = tint_rgba(base, "#7e8a84", 0.25)
        d = ImageDraw.Draw(pb)
        d.rectangle(box(14, 51, 122, 83), fill="#030405", outline="#7ee787", width=2)
        text_center(d, box(14, 51, 122, 83), "REDACTED", 17, "#f0f5f2", prefer_mono=True)
        d.rectangle(box(38, 108, 106, 130), fill="#030405")
        return pb

    if mode == "pb_shittai":
        pb = tint_rgba(base, "#6bd4ff", 0.14)
        d = ImageDraw.Draw(pb)
        # Blue anime shock sweat drops
        d.polygon([pt(138, 30), pt(128, 54), pt(148, 54)], fill="#5cc8ff", outline="#0e2a3d")
        d.ellipse(box(128, 47, 148, 63), fill="#5cc8ff", outline="#0e2a3d")
        d.polygon([pt(152, 62), pt(145, 78), pt(159, 78)], fill="#5cc8ff", outline="#0e2a3d")
        # Shock streaks at top right
        for ang_pt in [(126, 22, 148, 8), (138, 34, 166, 24), (112, 16, 126, 2)]:
            d.line([pt(ang_pt[0], ang_pt[1]), pt(ang_pt[2], ang_pt[3])], fill="#ffdf70", width=3)
        return pb.rotate(-10, resample=Image.Resampling.BICUBIC, expand=True)

    if mode == "pb_level3":
        pb = tint_rgba(base, "#2ecc71", 0.22)
        em = colorize_emblem(srcs["scp_emblem"], "#7ee787")
        paste_center(pb, em, pt(138, 134), (58, 58))
        d = ImageDraw.Draw(pb)
        d.rectangle(box(8, 8, 72, 34), fill="#091a10", outline="#7ee787", width=2)
        text_center(d, box(8, 8, 72, 34), "LV.3", 15, "#a8ffbf", prefer_mono=True)
        return pb

    if mode == "pb_cry":
        pb = tint_rgba(base, "#4ca6ff", 0.20)
        d = ImageDraw.Draw(pb)
        # Waterfall tears from visor
        for ex in (48, 80):
            d.rectangle(box(ex - 9, 68, ex + 9, 165), fill=(76, 185, 255, 220))
            d.rectangle(box(ex - 4, 72, ex + 2, 165), fill=(210, 242, 255, 230))
        d.ellipse(box(38, 152, 92, 173), fill=(110, 200, 255, 190))
        return pb

    if mode == "pb_nomirror":
        pb = base.copy()
        d = ImageDraw.Draw(pb)
        # Red prohibition stamp on bottom-right corner
        d.ellipse(box(108, 108, 168, 168), fill=(18, 8, 10, 220), outline="#ff4d4d", width=5)
        d.line([pt(120, 120), pt(156, 156)], fill="#ff4d4d", width=5)
        return pb

    if mode == "bzz_up":
        pb = tint_rgba(base, "#ffc857", 0.36)
        paste_center(pb, srcs["honey"], pt(140, 132), (60, 60))
        d = ImageDraw.Draw(pb)
        d.rectangle(box(8, 8, 60, 34), fill="#291a04", outline="#ffc857", width=2)
        text_center(d, box(8, 8, 60, 34), "+1", 17, "#ffe48c", prefer_mono=True)
        return pb

    if mode == "bzz_flat":
        # Squashed flat (0 bytes!)
        sq = tint_rgba(base, "#f0a030", 0.40).resize((w, max(64, int(h * 0.56))), Image.Resampling.LANCZOS)
        out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        out.alpha_composite(sq, (0, h - sq.height - 6))
        d = ImageDraw.Draw(out)
        d.rectangle(box(52, 16, 130, 52), fill="#1b0707", outline="#ff6b6b", width=2)
        text_center(d, box(52, 16, 130, 52), "0 B", 22, "#ff9f9f", prefer_mono=True)
        return out

    if mode == "bzz_bee":
        pb = tint_rgba(base, "#ffbe3b", 0.35)
        paste_center(pb, srcs["bee"], pt(140, 40), (62, 62))
        d = ImageDraw.Draw(pb)
        d.line([pt(28, 48), pt(62, 56)], fill="#241604", width=4)
        d.line([pt(102, 48), pt(70, 56)], fill="#241604", width=4)
        return pb

    if mode == "bzz_tempest":
        pb = tint_rgba(base, "#ff8b2c", 0.42)
        d = ImageDraw.Draw(pb)
        # Caution hazard stripe across lower half
        d.rectangle(box(8, 122, 167, 152), fill="#181206", outline="#ffc857", width=2)
        for sx0 in range(12, 164, 18):
            d.polygon([(sx0, 150), (sx0 + 9, 150), (sx0 + 16, 124), (sx0 + 7, 124)], fill="#ffc857")
        d.rectangle(box(38, 124, 136, 150), fill="#110b03")
        text_center(d, box(38, 124, 136, 150), "TEMPEST", 16, "#ffdf80", prefer_mono=True)
        return pb

    if mode == "bzz_ghost":
        # Desaturated ghosted 10th-iteration empty postbox
        gray = ImageOps.grayscale(base).convert("RGBA")
        alpha = base.getchannel("A").point(lambda a: int(a * 0.45))
        gray.putalpha(alpha)
        pb = tint_rgba(gray, "#ffe596", 0.25)
        d = ImageDraw.Draw(pb)
        d.rectangle(box(98, 14, 168, 46), fill="#140f05", outline="#ffc857", width=2)
        text_center(d, box(98, 14, 168, 46), "#10", 16, "#ffc857", prefer_mono=True)
        return pb

    return base


def alison_anomaly_badge(srcs, mode: str = "pink") -> Image.Image:
    """Non-postbox SCP-2565 Alison Eckhart memetic/infohazard emblem (zero Green Postbox)."""
    im = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
    bg_col = "#241022" if mode == "pink" else "#2c0b1a"
    bd_col = "#ff8fc8" if mode == "pink" else "#ff4769"
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, 209, 209), radius=18, fill=hexrgb(bg_col) + (245,), outline=hexrgb(bd_col) + (255,), width=4)
    wm = colorize_emblem(srcs["scp_emblem"], bd_col, 0.24)
    paste_center(im, wm, (110, 106), (170, 170))
    ae = srcs["alison_ae"].copy()
    if mode == "keter":
        ae = tint_rgba(ae, "#ff4769", 0.28)
    paste_center(im, ae, (110, 96), (132, 132))
    # Subtle chromatic glitch slice across middle
    band = im.crop((14, 78, 206, 108))
    shifted = Image.new("RGBA", im.size, (0, 0, 0, 0))
    shifted.alpha_composite(band, (20, 78))
    im = Image.alpha_composite(im, shifted)
    d = ImageDraw.Draw(im)
    if mode == "keter":
        d.polygon([(164, 130), (132, 188), (196, 188)], fill=hexrgb("#3d0b24") + (255,), outline=hexrgb("#ff6fb5") + (255,), width=3)
        text_center(d, (144, 148, 184, 188), "!", 28, "#ffe6f3", prefer_mono=True)
        d.rectangle((20, 166, 126, 194), fill=hexrgb("#180610") + (255,), outline=hexrgb("#ff4769") + (255,), width=2)
        text_center(d, (20, 166, 126, 194), "KETER", 16, "#ff8fc8", prefer_mono=True)
    else:
        d.rectangle((22, 164, 198, 194), fill=hexrgb("#1a0916") + (245,), outline=hexrgb("#ff8fc8") + (255,), width=2)
        text_center(d, (22, 164, 198, 194), "SCP-2565 // AE", 15, "#ffd6eb", prefer_mono=True)
    return im


def make_ferry_duo(girl: Image.Image, marsey: Image.Image, rounded_girl: bool = False) -> Image.Image:
    """Compose blue-haired glasses girl (Charon) + Marsey cat duo on a clean 4chan blue-white stage."""
    stage = Image.new("RGBA", (204, 136), hexrgb("#eef2ff") + (255,))
    d = ImageDraw.Draw(stage)
    # Subtle 4chan blue-white grid accent
    for gx in range(0, 204, 18):
        d.line((gx, 0, gx, 136), fill=hexrgb("#e0e6f8") + (255,), width=1)
    for gy in range(0, 136, 18):
        d.line((0, gy, 204, gy), fill=hexrgb("#e0e6f8") + (255,), width=1)
    g = fit(girl.convert("RGBA"), (116, 122), contain=True)
    if rounded_girl:
        mask = Image.new("L", g.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, g.width - 1, g.height - 1), radius=14, fill=255)
        g = g.copy()
        g.putalpha(mask)
    paste_center(stage, g, (66, 68), (116, 122))
    paste_center(stage, marsey, (150, 74), (104, 108))
    return stage


def make_ferry_sticker(girl: Image.Image, marsey: Image.Image, caption: str, tag: str, rounded_girl: bool = False) -> Image.Image:
    """Minimalist 4chan blue-white /ferry/ small sticker combining blue-haired glasses girl + Marsey cat."""
    im = canvas((220, 220), "#eef2ff")
    duo = make_ferry_duo(girl, marsey, rounded_girl=rounded_girl)
    im.paste(duo, (8, 8), duo)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 219, 219), outline=hexrgb("#b7c5d9"), width=3)
    d.rectangle((0, 146, 219, 219), fill=hexrgb("#d6daf0"))
    d.line((0, 146, 219, 146), fill=hexrgb("#b7c5d9"), width=2)
    cap_size = 24 if len(caption) >= 6 else 28
    text_center(d, (4, 148, 216, 190), caption, cap_size, "#0f0c5d", prefer_mono=False)
    text_center(d, (4, 190, 216, 216), tag, 12, "#34345c", prefer_mono=True)
    return im


def make_ferry_emote(girl: Image.Image, marsey: Image.Image, border_hex: str = "#34345c", bg_hex: str = "#eef2ff", rounded_girl: bool = False) -> Image.Image:
    im = canvas((96, 96), bg_hex)
    g = fit(girl.convert("RGBA"), (58, 62), contain=True)
    if rounded_girl:
        mask = Image.new("L", g.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, g.width - 1, g.height - 1), radius=8, fill=255)
        g = g.copy()
        g.putalpha(mask)
    paste_center(im, g, (34, 46), (58, 62))
    paste_center(im, marsey, (66, 54), (54, 56))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 95, 95), outline=hexrgb(border_hex), width=4)
    return im


def make_icon(board: str, srcs) -> Image.Image:
    if board == "alison":
        im = Image.new("RGBA", (128, 128), hexrgb("#1b1424") + (255,))
        paste_center(im, srcs["tita"], (60, 66), (108, 108), nearest=True)
        paste_center(im, srcs["alison_ae"], (102, 26), (42, 42))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 127, 127), outline=hexrgb("#f3c969"), width=4)
        return im
    if board == "bzzip":
        im = Image.new("RGBA", (128, 128), hexrgb("#161005") + (255,))
        em = colorize_emblem(srcs["scp_emblem"], "#ffc857")
        paste_center(im, em, (64, 64), (102, 102))
        paste_center(im, srcs["bee"], (96, 94), (48, 48))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 127, 127), outline=hexrgb("#ffc857"), width=4)
        return im
    # scipnet (/raisa/)
    im = Image.new("RGBA", (128, 128), hexrgb("#08130d") + (255,))
    em = colorize_emblem(srcs["scp_emblem"], "#7ee787")
    paste_center(im, em, (64, 64), (106, 106))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 127, 127), outline=hexrgb("#7ee787"), width=4)
    return im


def make_sticker(src: Image.Image, caption: str, tag: str, accent: str, bg="#171a1f", nearest=False) -> Image.Image:
    im = canvas((220, 220), bg)
    paste_center(im, src, (110, 74), (196, 134), nearest=nearest)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 219, 219), outline=hexrgb(accent), width=3)
    d.rectangle((0, 146, 219, 219), fill=hexrgb("#090b0d"))
    d.line((0, 146, 219, 146), fill=hexrgb(accent), width=2)
    cap_size = 24 if len(caption) >= 6 else 28
    text_center(d, (4, 148, 216, 192), caption, cap_size, "#f5f7fa", prefer_mono=False)
    text_center(d, (4, 192, 216, 216), tag, 13, hexrgb(accent), prefer_mono=True)
    return scanlines(im, 14, 4)


def make_emote_badge(src: Image.Image, border_hex: str, bg_hex: str, nearest=False) -> Image.Image:
    im = canvas((96, 96), bg_hex)
    paste_center(im, src, (48, 48), (82, 82), nearest=nearest)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 95, 95), outline=hexrgb(border_hex), width=4)
    return im


def speech(draw, box, copy, tail="left", size=32):
    draw.rectangle(box, fill="#f2f0df", outline="#050607", width=4)
    x0, y0, x1, y1 = box
    if tail == "left":
        draw.polygon([(x0 + 42, y1 - 3), (x0 + 18, y1 + 34), (x0 + 96, y1 - 3)], fill="#f2f0df", outline="#050607")
    else:
        draw.polygon([(x1 - 96, y1 - 3), (x1 - 18, y1 + 34), (x1 - 42, y1 - 3)], fill="#f2f0df", outline="#050607")
    text_center(draw, (x0 + 10, y0 + 6, x1 - 10, y1 - 6), copy, size, "#17191b", prefer_mono=False, spacing=3)


def make_banner(board: str, srcs) -> Image.Image:
    accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
    bg = {"scipnet": "#0d1612", "alison": "#18141e", "bzzip": "#17120a"}[board]
    im = canvas((600, 150), bg)
    if board == "scipnet":
        wm = colorize_emblem(srcs["scp_emblem"], "#7ee787", 0.16)
        paste_center(im, wm, (305, 65), (150, 150))
        paste_center(im, postbox_variant(srcs, "pb_approve"), (420, 66), (98, 104))
        paste_center(im, postbox_variant(srcs, "pb_kill"), (528, 66), (112, 112))
    elif board == "alison":
        wm = colorize_emblem(srcs["scp_emblem"], "#ff8fc8", 0.14)
        paste_center(im, wm, (552, 65), (120, 120))
        paste_center(im, srcs["rean_sd"], (356, 68), (114, 118))
        paste_center(im, srcs["estelle_acad"], (458, 68), (114, 118))
        paste_center(im, alison_anomaly_badge(srcs, "pink"), (548, 70), (80, 80))
    else:
        wm = colorize_emblem(srcs["scp_emblem"], "#ffc857", 0.15)
        paste_center(im, wm, (315, 65), (140, 140))
        paste_center(im, postbox_variant(srcs, "bzz_bee"), (414, 68), (104, 108))
        paste_center(im, srcs["honey"], (498, 68), (64, 64))
        paste_center(im, srcs["package"], (558, 72), (66, 66))

    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 599, 149), outline="#53575e", width=2)
    d.rectangle((0, 126, 599, 149), fill="#0c0e10")
    d.line((0, 126, 599, 126), fill=hexrgb(accent), width=2)
    title = {"scipnet": "/raisa/ · /scipnet/", "alison": "/alison/ · KISEKI", "bzzip": "/bzzip/ · 3045"}[board]
    sub = {"scipnet": "SCP 基金会档案终端", "alison": "轨 2 : 艾 1 // 2565-K", "bzzip": "SCP-3045 · 异常压缩"}[board]
    d.text((16, 14), title, font=pick_font(title, 30, prefer_mono=True), fill="#edf2ee")
    d.text((18, 62), sub, font=pick_font(sub, 22), fill=hexrgb(accent))
    meta = "RedRea1ity // Releases + Issues"
    d.text((18, 98), meta, font=pick_font(meta, 13, prefer_mono=True), fill="#8e9892")
    d.text((10, 130), "NO WARRANTY // LURK MOAR // BACKUP FIRST", font=font(11, mono=True), fill="#898f91")
    d.text((535, 130), "[ /index/ ]", font=font(11, mono=True), fill="#cc6666")
    return scanlines(im, 12, 4)


def make_cover(board: str, srcs) -> Image.Image:
    accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
    im = canvas((256, 256), "#0e1214")
    if board == "scipnet":
        paste_center(im, colorize_emblem(srcs["scp_emblem"], "#7ee787"), (128, 108), (168, 168))
        paste_center(im, postbox_variant(srcs, "pb_approve"), (188, 136), (86, 86))
    elif board == "alison":
        paste_center(im, srcs["rean_sd"], (76, 102), (144, 144))
        paste_center(im, srcs["estelle_acad"], (174, 102), (144, 144))
        paste_center(im, srcs["alison_ae"], (214, 42), (68, 68))
    else:
        paste_center(im, colorize_emblem(srcs["scp_emblem"], "#ffc857", 0.35), (128, 106), (176, 176))
        paste_center(im, srcs["honey"], (128, 104), (118, 118))
        paste_center(im, srcs["bee"], (52, 62), (76, 76))
        paste_center(im, srcs["package"], (204, 132), (74, 74))

    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 255, 255), outline=hexrgb(accent), width=5)
    label = {"scipnet": "RAISA // LV.3", "alison": "轨 2 : 艾 1", "bzzip": "SCP-3045 // SAFE"}[board]
    panel_bg = {"scipnet": "#07100c", "alison": "#21162a", "bzzip": "#211708"}[board]
    panel_bd = {"scipnet": "#2c5c3b", "alison": "#b98fd6", "bzzip": "#8a5a00"}[board]
    rounded_panel(d, (18, 194, 238, 240), panel_bg, panel_bd, 4, 2)
    text_center(d, (20, 194, 236, 240), label, 20, "#e6f5ea" if board == "scipnet" else "#ffe6a8", prefer_mono=True)
    return scanlines(im, 16, 4)


def make_hero(board: str, srcs) -> Image.Image:
    accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
    im = canvas((1024, 1024), "#1d2023")
    d = ImageDraw.Draw(im)
    d.rectangle((8, 8, 1015, 1015), outline="#50545a", width=3)
    d.rectangle((8, 8, 1015, 54), fill="#111315")
    d.text((24, 19), f"FILE: {board}_dossier.png", font=font(20, mono=True), fill="#b8bcbe")
    d.text((840, 19), "1024x1024", font=font(16, mono=True), fill="#767c80")
    d.line((8, 938, 1015, 938), fill="#50545a", width=2)
    d.text((24, 954), ">be me", font=font(32, mono=True), fill="#b5bd68")
    d.text((24, 992), ">mfw another anonymous release thread", font=font(18, mono=True), fill="#8e9589")

    if board == "scipnet":
        wm = colorize_emblem(srcs["scp_emblem"], "#7ee787", 0.14)
        paste_center(im, wm, (720, 480), (420, 420))
        paste_center(im, postbox_variant(srcs, "pb_approve"), (250, 390), (360, 360))
        paste_center(im, postbox_variant(srcs, "pb_kill"), (760, 460), (260, 260))
        d = ImageDraw.Draw(im)
        speech(d, (460, 104, 948, 232), "正文呢？\n[数据删除]", "right", 36)
        lines = [
            (">只做呈现，不做镜像", 300),
            (">Crom 挂了还有 Wikidot", 348),
            (">13 语言站 x 17 分部", 396),
        ]
        for txt, yy in lines:
            d.text((488, yy), txt, font=pick_font(txt, 28, prefer_mono=True), fill="#b5bd68")
        d.rectangle((440, 740, 956, 892), fill="#0d1812", outline="#3f6c49", width=2)
        d.text((466, 758), "RAISA // LEVEL-3 TERMINAL", font=font(22, mono=True), fill="#7ee787")
        t1 = "调档请走对应仓库 Issues"
        t2 = "访问记录已保存 · 绿邮筒盯着你"
        d.text((466, 804), t1, font=pick_font(t1, 26), fill="#d8e5da")
        d.text((466, 848), t2, font=pick_font(t2, 20), fill="#8d9b90")

    elif board == "alison":
        paste_center(im, srcs["rean_sd"], (255, 425), (420, 420))
        paste_center(im, srcs["estelle_acad"], (675, 425), (420, 420))
        paste_center(im, alison_anomaly_badge(srcs, "pink"), (870, 790), (200, 200))
        paste_center(im, srcs["tita"], (110, 770), (120, 120), nearest=True)
        d = ImageDraw.Draw(im)
        speech(d, (46, 84, 422, 214), "没有那个必要", "left", 40)
        speech(d, (530, 84, 966, 234), "台面下\n报菜名", "right", 36)
        d.text((210, 695), "轨 2 : 艾 1", font=pick_font("轨", 46), fill="#f3c969")
        d.text((210, 760), ">25,000+ 词库离线跑 · 多方报菜名", font=pick_font("词", 25), fill="#b5bd68")
        d.text((210, 804), ">SCP-2565 同词必传染（链接免疫同化）", font=pick_font("同", 25), fill="#ff8fc8")
        d.text((210, 848), ">现在还不是说的时候 (2565-K)", font=pick_font("现", 25), fill="#d8b8ff")

    else:
        wm = colorize_emblem(srcs["scp_emblem"], "#ffc857", 0.14)
        paste_center(im, wm, (720, 500), (420, 420))
        paste_center(im, postbox_variant(srcs, "bzz_bee"), (255, 395), (360, 360))
        paste_center(im, srcs["bee"], (760, 310), (160, 160))
        paste_center(im, srcs["honey"], (855, 495), (170, 170))
        paste_center(im, srcs["package"], (705, 815), (170, 170))
        d = ImageDraw.Draw(im)
        speech(d, (430, 82, 962, 238), "我的论文呢？\n0 B", "right", 42)
        for txt, yy in [(">第 1 次：正常", 320), (">第 5 次：内容简化", 368), (">第 10 次：长而无物", 416)]:
            d.text((462, yy), txt, font=pick_font(txt, 26), fill="#b5bd68")
        d.rectangle((454, 498, 956, 566), fill="#2a1608", outline="#a96c16", width=2)
        wtxt = "警告：bee / honey 触发异常"
        d.text((476, 514), wtxt, font=pick_font(wtxt, 26), fill="#ffd7a0")
        arrow_txt = "4.2 MB  --->  0 B"
        d.text((494, 600), arrow_txt, font=font(32, mono=True), fill="#ffc857")
        d.text((494, 654), "测试后连外设一并销毁", font=pick_font("测", 25), fill="#d6b36b")

    return scanlines(im, 10, 4)


def make_shot1(board: str, srcs) -> Image.Image:
    """2x2 meme sheet with 4 genuinely distinct memes (zero tofu boxes)."""
    accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
    im = canvas((920, 555), "#e8e4d5")
    d = ImageDraw.Draw(im)
    d.rectangle((5, 5, 914, 549), outline="#6b6b63", width=2)
    d.rectangle((5, 5, 914, 42), fill="#25282a")
    hdr = f"/{board}/ // MEME EVIDENCE BOARD"
    d.text((18, 13), hdr, font=font(18, mono=True), fill="#e7e8e3")
    d.text((748, 14), "RAISA ARCHIVE" if board != "alison" else "2565-K ARCHIVE", font=font(14, mono=True), fill="#a3a7a5")
    cells = [(24, 58, 444, 280), (476, 58, 896, 280), (24, 302, 444, 524), (476, 302, 896, 524)]
    for i, box in enumerate(cells):
        d.rectangle(box, fill="#1d2022", outline="#77786e", width=2)
        d.text((box[0] + 8, box[1] + 7), f"0{i + 1}.png", font=font(12, mono=True), fill="#9da19e")

    if board == "scipnet":
        paste_center(im, postbox_variant(srcs, "pb_kill"), (235, 168), (220, 152))
        paste_center(im, postbox_variant(srcs, "pb_approve"), (686, 168), (220, 152))
        paste_center(im, postbox_variant(srcs, "pb_shittai"), (235, 410), (220, 152))
        paste_center(im, postbox_variant(srcs, "pb_cry"), (686, 410), (220, 152))
        copy = ["SCP，该杀", "批准调档 +1", "何等失态啊", "Crom 又炸了"]
        tags = ["瞳图 · 激光眼", "DEAL WITH IT", "绿邮筒震惊", "STATELESS FALLBACK"]
    elif board == "alison":
        paste_center(im, srcs["rean_sd"], (235, 165), (260, 152))
        paste_center(im, srcs["estelle_acad"], (686, 165), (260, 152))
        paste_center(im, alison_anomaly_badge(srcs, "pink"), (235, 404), (144, 144))
        paste_center(im, srcs["estelle_p7"], (620, 405), (160, 148))
        paste_center(im, srcs["tita"], (778, 410), (110, 110), nearest=True)
        copy = ["没有那个必要", "台面下·报菜名", "艾莉森·埃卡尔特", "轨 2 : 艾 1"]
        tags = ["轨迹线 · 黎急疯", "轨迹线 · 谜语人", "SCP-2565 GLITCH", "RATIO FIXED 2:1"]
    else:
        paste_center(im, postbox_variant(srcs, "bzz_flat"), (235, 168), (220, 152))
        paste_center(im, postbox_variant(srcs, "bzz_bee"), (686, 168), (220, 152))
        paste_center(im, postbox_variant(srcs, "bzz_tempest"), (235, 410), (220, 152))
        paste_center(im, postbox_variant(srcs, "bzz_ghost"), (686, 410), (220, 152))
        copy = ["长而无物", "bee / honey 命中", "TEMPEST 销毁", "迭代第 10 次 = 0 B"]
        tags = ["SQUASHED TO ZERO", "CONTAMINATION", "DESTROY PERIPHERALS", "EMPTY ARCHIVE"]

    d = ImageDraw.Draw(im)
    for box, caption, tag in zip(cells, copy, tags):
        x0, y0, x1, y1 = box
        d.rectangle((x0 + 2, y1 - 56, x1 - 2, y1 - 2), fill="#090b0c")
        text_center(d, (x0 + 4, y1 - 54, x1 - 4, y1 - 24), caption, 24, "#f4f3e9", prefer_mono=False)
        text_center(d, (x0 + 4, y1 - 24, x1 - 4, y1 - 4), tag, 13, hexrgb(accent), prefer_mono=True)
    return scanlines(im, 8, 4)


def make_shot2(board: str, srcs) -> Image.Image:
    accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
    im = canvas((1024, 1024), "#24272b")
    d = ImageDraw.Draw(im)
    for x in range(0, 1024, 32):
        d.line((x, 0, x, 1024), fill="#2d3136", width=1)
    for y in range(0, 1024, 32):
        d.line((0, y, 1024, y), fill="#2d3136", width=1)
    d.rectangle((8, 8, 1015, 1015), outline="#5d6063", width=3)
    d.rectangle((8, 8, 1015, 54), fill="#121416")
    d.text((24, 19), f"/{board}/ // STICKER WALL", font=font(20, mono=True), fill="#c4c7c5")
    d.text((820, 19), "100% NATIVE", font=font(16, mono=True), fill=hexrgb(accent))

    if board == "scipnet":
        paste_center(im, colorize_emblem(srcs["scp_emblem"], "#7ee787", 0.25), (512, 512), (620, 620))
        items = [
            (postbox_variant(srcs, "pb_kill"), 230, 250, 290, -8),
            (postbox_variant(srcs, "pb_approve"), 750, 250, 290, 7),
            (postbox_variant(srcs, "pb_redact"), 250, 740, 290, 6),
            (postbox_variant(srcs, "pb_shittai"), 760, 740, 300, 0),
        ]
        labels = [("SCP，该杀", (84, 430)), ("批准调档 +1", (615, 430)), ("[数据删除]", (100, 910)), ("何等失态啊", (630, 910))]
    elif board == "alison":
        items = [
            (srcs["rean_sd"], 220, 260, 340, -7),
            (srcs["estelle_acad"], 740, 260, 340, 6),
            (srcs["rean_acad"], 230, 740, 320, 5),
            (alison_anomaly_badge(srcs, "pink"), 750, 750, 270, -6),
        ]
        labels = [("没有那个必要", (62, 460)), ("台面下·报菜名", (586, 460)), ("原来如此", (96, 915)), ("SCP-2565 污染", (618, 915))]
    else:
        paste_center(im, colorize_emblem(srcs["scp_emblem"], "#ffc857", 0.22), (512, 512), (560, 560))
        items = [
            (postbox_variant(srcs, "bzz_flat"), 240, 260, 300, -7),
            (postbox_variant(srcs, "bzz_bee"), 750, 250, 300, 8),
            (srcs["honey"], 250, 740, 260, 6),
            (postbox_variant(srcs, "bzz_tempest"), 750, 740, 300, -6),
        ]
        labels = [("长而无物", (96, 450)), ("bee 警告", (640, 440)), ("HONEY TRAP", (110, 905)), ("TEMPEST", (645, 905))]

    for src, cx, cy, sz, ang in items:
        paste_center(im, src.rotate(ang, expand=True) if ang else src, (cx, cy), (sz, sz))
    d = ImageDraw.Draw(im)
    for caption, (x, y) in labels:
        fnt = pick_font(caption, 32)
        bb = d.textbbox((0, 0), caption, font=fnt)
        w = bb[2] - bb[0]
        d.rectangle((x - 10, y - 6, x + w + 10, y + 46), fill="#f2f0df", outline="#050607", width=3)
        d.text((x, y), caption, font=fnt, fill="#17191b")
    return scanlines(im, 8, 4)


def make_bonus1(board: str, srcs) -> Image.Image:
    accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
    im = canvas((660, 598), "#0d1117")
    src = {
        "scipnet": postbox_variant(srcs, "pb_kill"),
        "alison": srcs["rean_sd"],
        "bzzip": postbox_variant(srcs, "bzz_flat"),
    }[board]
    paste_center(im, src, (330, 232), (420, 360))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 454, 659, 597), fill="#050607")
    d.line((0, 454, 659, 454), fill=hexrgb(accent), width=4)
    copy = {
        "scipnet": ("访问记录已保存", "YOU DID NOT THINK YOU WERE ALONE"),
        "alison": ("没有那个必要", "THAT IS WHY YOU ARE HERE"),
        "bzzip": ("长而无物", "ITERATION 10 // 0 BYTES"),
    }[board]
    text_center(d, (10, 462, 650, 526), copy[0], 46, "#f5f7fa", prefer_mono=False)
    text_center(d, (10, 532, 650, 584), copy[1], 19, hexrgb(accent), prefer_mono=True)
    return scanlines(im, 16, 4)


def make_bonus2(board: str, srcs) -> Image.Image:
    accent = {"scipnet": "#7ee787", "alison": "#ff8fc8", "bzzip": "#ffc857"}[board]
    im = canvas((1080, 718), "#0d1117")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1079, 717), outline=hexrgb(accent), width=4)
    if board == "scipnet":
        paste_center(im, postbox_variant(srcs, "pb_nomirror"), (240, 270), (340, 340))
        paste_center(im, colorize_emblem(srcs["scp_emblem"], "#7ee787", 0.25), (240, 560), (220, 220))
        d = ImageDraw.Draw(im)
        text_center(d, (450, 70, 1020, 250), "正文\n不镜像", 72, "#d8ffe3", spacing=8)
        d.text((470, 330), "CC BY-SA 3.0", font=font(34, mono=True), fill="#7ee787")
        d.text((470, 390), "不是免死金牌", font=pick_font("不", 42), fill="#e6b86a")
        d.text((470, 500), "[访问记录已保存]", font=pick_font("访", 28), fill="#8abf98")
    elif board == "alison":
        paste_center(im, srcs["rean_acad"], (210, 210), (320, 320))
        paste_center(im, srcs["estelle_p5"], (210, 520), (280, 280))
        paste_center(im, alison_anomaly_badge(srcs, "keter"), (890, 360), (240, 240))
        d = ImageDraw.Draw(im)
        d.text((430, 66), "台面下", font=pick_font("台", 66), fill="#f3c969")
        d.text((430, 166), "报菜名", font=pick_font("报", 66), fill="#ffe6a8")
        d.text((430, 300), "同词必传染", font=pick_font("同", 46), fill="#ff9bce")
        d.text((430, 390), "轨 2 : 艾 1", font=pick_font("轨", 42), fill="#d8b8ff")
        d.text((430, 520), "现在还不是说的时候。", font=pick_font("现", 34), fill="#f5edf8")
    else:
        paste_center(im, srcs["package"], (200, 200), (240, 240))
        paste_center(im, srcs["bee"], (880, 195), (210, 210))
        d = ImageDraw.Draw(im)
        d.line((340, 205, 520, 205), fill="#ffc857", width=6)
        d.polygon([(520, 205), (500, 188), (500, 222)], fill="#ffc857")
        d.rectangle((548, 116, 718, 294), fill="#050403", outline="#8a5a00", width=3)
        d.text((576, 168), "0 B", font=font(48, mono=True), fill="#fff7df")
        text_center(d, (30, 360, 1050, 500), "别拿毕业论文试水", 68, "#ffd7a0")
        text_center(d, (30, 510, 1050, 590), "实验性压缩算法会真的破坏文件内容", 36, "#ffc857")
        d.text((70, 636), "TEST LOG 3045.1 // ITERATION 10", font=font(26, mono=True), fill="#d6a94a")
    return scanlines(im, 18, 4)


def chiptune(path: Path, notes, bpm=96, seconds=8, noisy=False):
    rate = 22050
    total = int(rate * seconds)
    beat = 60.0 / bpm
    pcm = bytearray()
    for n in range(total):
        t = n / rate
        step = int(t / (beat / 2)) % len(notes)
        freq = notes[step]
        phase = (t * freq) % 1.0
        lead = (1.0 if phase < 0.5 else -1.0) * 0.16
        bass_freq = notes[(step // 4) % len(notes)] / 4
        bass = math.sin(2 * math.pi * bass_freq * t) * 0.08
        gate = 0.45 if (t % beat) > beat * 0.82 else 1.0
        hiss = (random.random() * 2 - 1) * 0.018 if noisy else 0.0
        value = max(-1.0, min(1.0, (lead + bass + hiss) * gate))
        pcm += struct.pack("<h", int(value * 32767))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(pcm)


def copy_scp_svgs():
    scp_out = OUT / "scp"
    scp_out.mkdir(parents=True, exist_ok=True)
    for name in ("raisa-logo.svg", "acs-safe.svg", "acs-euclid.svg", "acs-keter.svg", "acs-notice.svg"):
        src = SCP_SRC / name
        if src.exists():
            shutil.copy2(src, scp_out / name)


def build_ferry_stickers(srcs):
    """Generate /ferry/ small stickers + emotes + stamp combining blue-haired glasses girl & Marsey cat."""
    dest = OUT / "ferry"
    dest.mkdir(parents=True, exist_ok=True)
    ferry_stickers = [
        ("sticker-1.png", srcs["ferry_chibi"], srcs["marsey_smug"], "自翻过河", "CHARON x MARSEY", False),
        ("sticker-2.png", srcs["ferry_portrait_bust"], srcs["marsey_panic"], "炸档红温", "BACKUP FIRST", True),
        ("sticker-3.png", srcs["ferry_icon"], srcs["marsey_shill"], "速速上船", "GET IN THE BOAT", False),
        ("sticker-4.png", srcs["ferry_lastboat_bust"], srcs["marsey_smug"], "渡口交稿", "L10N // ZERO QUOTA", True),
    ]
    for fname, girl, marsey, cap, tag, rnd in ferry_stickers:
        make_ferry_sticker(girl, marsey, cap, tag, rounded_girl=rnd).save(dest / fname, optimize=True)

    ferry_emotes = {
        "react-up.png": (srcs["ferry_chibi"], srcs["marsey_smug"], "#34345c", "#eef2ff", False),
        "react-down.png": (srcs["ferry_portrait_bust"], srcs["marsey_panic"], "#af0a0f", "#f6eef0", True),
        "react-1.png": (srcs["ferry_icon"], srcs["marsey_shill"], "#34345c", "#eef2ff", False),
        "react-2.png": (srcs["ferry_portrait_bust"], srcs["marsey_panic"], "#af0a0f", "#f6eef0", True),
        "react-3.png": (srcs["ferry_lastboat_bust"], srcs["marsey_smug"], "#0f0c5d", "#e6ecff", True),
    }
    for fname, (girl, marsey, bd, bg, rnd) in ferry_emotes.items():
        make_ferry_emote(girl, marsey, bd, bg, rounded_girl=rnd).save(dest / fname, optimize=True)

    make_ferry_sticker(
        srcs["ferry_chibi"], srcs["marsey_smug"], "摆渡计划", "/ferry/ // CHARON", rounded_girl=False
    ).save(PUBLIC / "stamp-ferry.png", optimize=True)
    print(f"ferry: stickers + emotes + stamp -> {dest}")


def main():
    srcs = load_sources()
    copy_scp_svgs()
    build_ferry_stickers(srcs)

    for board in ("scipnet", "alison", "bzzip"):
        dest = OUT / board
        dest.mkdir(parents=True, exist_ok=True)
        accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]

        make_icon(board, srcs).save(dest / "icon.png", optimize=True)
        make_banner(board, srcs).save(dest / "banner.webp", quality=88, method=6)
        make_cover(board, srcs).save(dest / "cover.png", optimize=True)
        make_hero(board, srcs).save(dest / "hero.webp", quality=88, method=6)
        make_shot1(board, srcs).save(dest / "shot-1.png", optimize=True)
        make_shot2(board, srcs).save(dest / "shot-2.png", optimize=True)
        make_bonus1(board, srcs).save(dest / "bonus-1.webp", quality=88, method=6)
        make_bonus2(board, srcs).save(dest / "bonus-2.webp", quality=88, method=6)

        if board == "scipnet":
            sticker_specs = [
                (postbox_variant(srcs, "pb_kill"), "SCP，该杀", "POSTBOX // RED EYES", False),
                (postbox_variant(srcs, "pb_approve"), "批准调档", "RAISA // ACCESS +1", False),
                (postbox_variant(srcs, "pb_shittai"), "何等失态啊", "POSTBOX // SHOCKED", False),
                (postbox_variant(srcs, "pb_redact"), "数据删除", "[REDACTED]", False),
                (postbox_variant(srcs, "pb_cry"), "Crom 又炸了", "WIKIDOT FALLBACK", False),
            ]
            emote_specs = {
                "react-up.png": (postbox_variant(srcs, "pb_approve"), "#7ee787", "#0a170f", False),
                "react-down.png": (postbox_variant(srcs, "pb_kill"), "#ff5566", "#1a0a0d", False),
                "react-1.png": (postbox_variant(srcs, "pb_redact"), "#9aa59e", "#101312", False),
                "react-2.png": (postbox_variant(srcs, "pb_shittai"), "#5cc8ff", "#0b141a", False),
                "react-3.png": (postbox_variant(srcs, "pb_level3"), "#7ee787", "#08140d", False),
                "react-4.png": (postbox_variant(srcs, "pb_cry"), "#78c0ff", "#0a111a", False),
                "react-5.png": (postbox_variant(srcs, "pb_nomirror"), "#e6b86a", "#161108", False),
            }
        elif board == "bzzip":
            sticker_specs = [
                (postbox_variant(srcs, "bzz_flat"), "长而无物", "SCP-3045 // 0 B", False),
                (postbox_variant(srcs, "bzz_bee"), "蜜蜂警报", "BEE DETECTED", False),
                (postbox_variant(srcs, "bzz_tempest"), "连外设销毁", "TEMPEST CERTIFIED", False),
                (postbox_variant(srcs, "bzz_up"), "挺好用压缩", "7-ZIP MIMIC", False),
            ]
            emote_specs = {
                "react-up.png": (postbox_variant(srcs, "bzz_up"), "#ffc857", "#1a1306", False),
                "react-down.png": (postbox_variant(srcs, "bzz_flat"), "#ff6b6b", "#1a0b08", False),
                "react-1.png": (postbox_variant(srcs, "bzz_bee"), "#ffb84d", "#1c1205", False),
                "react-2.png": (postbox_variant(srcs, "bzz_tempest"), "#ff8b2c", "#1a0e05", False),
                "react-3.png": (tint_rgba(postbox_variant(srcs, "pb_kill"), "#ffb84d", 0.25), "#ff5555", "#1c0a06", False),
                "react-4.png": (postbox_variant(srcs, "bzz_ghost"), "#d6a94a", "#141007", False),
            }
        else:  # alison (Trails majority : SCP-2565 minority, zero Green Postbox)
            sticker_specs = [
                (srcs["rean_sd"], "没有那个必要", "KISEKI // REAN SD", False),
                (srcs["estelle_acad"], "台面下·报菜名", "KISEKI // ESTELLE", False),
                (srcs["rean_acad"], "原来如此", "KISEKI // SCENE 5", False),
                (srcs["tita"], "导力终端", "TITA PIXEL APP", True),
                (alison_anomaly_badge(srcs, "pink"), "艾莉森·埃卡尔特", "SCP-2565 // BREACH", False),
            ]
            emote_specs = {
                "react-up.png": (srcs["estelle_p8"], "#f3c969", "#1d1624", False),
                "react-down.png": (srcs["rean_sd"], "#e06c75", "#1a1218", False),
                "react-1.png": (srcs["estelle_acad"], "#f3c969", "#1a1522", False),
                "react-2.png": (srcs["estelle_p7"], "#b98fd6", "#17121e", False),
                "react-3.png": (srcs["tita"], "#f3c969", "#1c1512", True),
                "react-4.png": (alison_anomaly_badge(srcs, "pink"), "#ff8fc8", "#23121e", False),
                "react-5.png": (alison_anomaly_badge(srcs, "keter"), "#ff4769", "#240c16", False),
            }
            make_sticker(
                alison_anomaly_badge(srcs, "pink"), "艾莉森·2565", "SCP-2565 // AE", "#ff8fc8", bg="#1c101a"
            ).save(PUBLIC / "stamp-alison.png", optimize=True)

        for i, (src, cap, tag, is_near) in enumerate(sticker_specs, 1):
            make_sticker(src, cap, tag, accent, nearest=is_near).save(dest / f"sticker-{i}.png", optimize=True)
        for fname, (src, bd, bg, is_near) in emote_specs.items():
            make_emote_badge(src, bd, bg, nearest=is_near).save(dest / fname, optimize=True)

        if board == "alison":
            theme_notes = [293.66, 369.99, 440, 587.33, 440, 369.99, 329.63, 440]
            bonus_notes = list(reversed(theme_notes))
            chiptune(dest / "theme.wav", theme_notes, bpm=96, seconds=8, noisy=False)
            chiptune(dest / "bonus.wav", bonus_notes, bpm=112, seconds=6, noisy=False)
        print(f"{board}: assets + emotes -> {dest}")


if __name__ == "__main__":
    main()
