#!/usr/bin/env python3
"""Generate the three sibling-board visual packs from local source assets.

Run from any directory: python site/make-board-assets.py
Outputs are committed; the Pages build only needs the generated files.
"""
from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "assets-src"
OUT = ROOT / "public" / "boards"

FONT_CANDIDATES = [
    Path("C:/Windows/Fonts/msyhbd.ttc"),
    Path("C:/Windows/Fonts/msyh.ttc"),
    Path("C:/Windows/Fonts/simhei.ttf"),
]
MONO_CANDIDATES = [
    Path("C:/Windows/Fonts/consola.ttf"),
    Path("C:/Windows/Fonts/cour.ttf"),
]


def font(size: int, mono: bool = False):
    for p in (MONO_CANDIDATES if mono else FONT_CANDIDATES):
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def hexrgb(value: str):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def canvas(size, color="#14171b"):
    return Image.new("RGB", size, hexrgb(color))


def fit(img: Image.Image, size, contain=True):
    if contain:
        return ImageOps.contain(img, size, Image.Resampling.LANCZOS)
    return ImageOps.fit(img, size, Image.Resampling.LANCZOS)


def text_center(draw, box, text, fnt, fill, spacing=4, align="center"):
    x0, y0, x1, y1 = box
    bb = draw.multiline_textbbox((0, 0), text, font=fnt, spacing=spacing, align=align)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    draw.multiline_text(((x0 + x1 - w) / 2, (y0 + y1 - h) / 2 - bb[1]), text,
                        font=fnt, fill=fill, spacing=spacing, align=align)


def scanlines(img, alpha=26, gap=4):
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    for y in range(0, img.height, gap):
        d.line((0, y, img.width, y), fill=(0, 0, 0, alpha))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def corner_marks(draw, color, inset=10, length=20, width=2):
    w, h = draw._image.size
    for x, y, sx, sy in [(inset, inset, 1, 1), (w - inset, inset, -1, 1),
                         (inset, h - inset, 1, -1), (w - inset, h - inset, -1, -1)]:
        draw.line((x, y, x + sx * length, y), fill=color, width=width)
        draw.line((x, y, x, y + sy * length), fill=color, width=width)


def rounded_panel(draw, box, fill, outline, radius=8, width=2):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def load_sources():
    tentacle = Image.open(SRC / "tentacle.jpg").convert("RGB")
    bee = Image.open(SRC / "bee.png").convert("RGBA")
    package = Image.open(SRC / "package.png").convert("RGBA")
    honey = Image.open(SRC / "honey.png").convert("RGBA")
    # Existing committed stickers carry the two Trails SD portraits in their
    # upper 145 px. Reuse those portraits, not the ferry artwork.
    rean = Image.open(ROOT / "public" / "stamp-kiseki-1.png").convert("RGB").crop((0, 0, 220, 145))
    estelle = Image.open(ROOT / "public" / "stamp-kiseki-2.png").convert("RGB").crop((0, 0, 220, 145))
    return tentacle, bee, package, honey, rean, estelle


def tinted(src: Image.Image, color, strength=0.45):
    base = src.convert("RGB")
    wash = Image.new("RGB", base.size, hexrgb(color))
    return Image.blend(base, wash, strength)


def sticker(src: Image.Image, caption: str, tag: str, accent: str, bg="#171a1f"):
    im = canvas((220, 220), bg)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 219, 219), outline=hexrgb(accent), width=3)
    top = fit(src, (204, 142), contain=True)
    im.paste(top, ((220 - top.width) // 2, 4))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 146, 219, 219), fill="#090b0d")
    d.line((0, 146, 219, 146), fill=hexrgb(accent), width=2)
    text_center(d, (4, 148, 216, 194), caption, font(30), "#f5f7fa")
    text_center(d, (4, 194, 216, 217), tag, font(15, mono=True), hexrgb(accent))
    return scanlines(im, 18, 4)


def banner(board: str, srcs):
    tentacle, bee, package, honey, rean, estelle = srcs
    if board == "scipnet":
        bg, accent = "#0b1712", "#7ee787"
    elif board == "alison":
        bg, accent = "#17121d", "#f3c969"
    else:
        bg, accent = "#1b1407", "#ffc857"
    im = canvas((600, 150), bg)
    d = ImageDraw.Draw(im)
    for x in range(0, 600, 30):
        d.line((x, 0, x, 150), fill=hexrgb(accent) + (18,), width=1)
    d.rectangle((0, 0, 599, 149), outline=hexrgb(accent), width=3)
    if board == "scipnet":
        im.paste(fit(tentacle, (130, 130)), (10, 10))
        d = ImageDraw.Draw(im)
        rounded_panel(d, (152, 16, 584, 132), "#07100c", "#2c5c3b", 6, 2)
        d.text((168, 26), "RAISA // SECURE TERMINAL", font=font(20, mono=True), fill=hexrgb(accent))
        d.text((168, 57), "> ACCESS GRANTED", font=font(18, mono=True), fill="#d8ffe3")
        d.text((168, 84), "> 13 BRANCHES / 17 DIVISIONS", font=font(15, mono=True), fill="#8abf98")
        d.text((168, 108), "LEVEL 3  [RECORDING]", font=font(13, mono=True), fill="#e6b86a")
    elif board == "alison":
        # Strict 2:1: two Trails portraits, one contaminated postbox.
        im.paste(fit(rean, (122, 128)), (14, 10))
        im.paste(fit(estelle, (122, 128)), (142, 10))
        postbox = tinted(tentacle, "#ff6fb5", 0.42)
        im.paste(fit(postbox, (128, 128)), (446, 10))
        d = ImageDraw.Draw(im)
        d.rectangle((272, 18, 438, 130), fill="#21162a", outline="#b98fd6", width=2)
        text_center(d, (278, 24, 432, 76), "台面上不过\n两套工具", font(26), "#fff2c8", 2)
        d.text((287, 96), "轨 2 : 艾 1", font=font(18, mono=True), fill="#ff8fc8")
        d.line((14, 142, 574, 142), fill=hexrgb(accent), width=2)
    else:
        postbox = tinted(tentacle, "#ffc857", 0.38)
        im.paste(fit(postbox, (128, 128)), (12, 10))
        im.paste(fit(bee, (72, 72)), (150, 12))
        im.paste(fit(honey, (64, 64)), (148, 78))
        im.paste(fit(package, (68, 68)), (236, 42))
        d = ImageDraw.Draw(im)
        d.line((310, 76, 350, 76), fill=hexrgb(accent), width=4)
        d.polygon([(350, 76), (338, 66), (338, 86)], fill=hexrgb(accent))
        rounded_panel(d, (360, 34, 432, 118), "#0c0903", "#8a5a00", 4, 2)
        d.text((374, 46), "0 B", font=font(26, mono=True), fill="#fff1c7")
        d.text((370, 86), "EMPTY", font=font(14, mono=True), fill="#ffc857")
        d.text((448, 30), "SCP-3045", font=font(22, mono=True), fill="#ffe6ad")
        d.text((448, 65), "压到长而无物", font=font(24), fill="#fff7df")
        d.text((448, 103), "TEMPEST CERTIFIED", font=font(14, mono=True), fill="#d6a94a")
    return scanlines(im, 20, 4)


def cover(board: str, srcs):
    tentacle, bee, package, honey, rean, estelle = srcs
    im = canvas((256, 256), "#0d1117")
    d = ImageDraw.Draw(im)
    accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
    d.rectangle((0, 0, 255, 255), outline=hexrgb(accent), width=5)
    if board == "scipnet":
        im.paste(fit(tentacle, (190, 190)), (33, 20))
        d = ImageDraw.Draw(im)
        rounded_panel(d, (18, 196, 238, 240), "#07100c", "#2c5c3b", 4, 2)
        text_center(d, (20, 196, 236, 240), "RAISA // LV.3", font(20, mono=True), "#a9f5b9")
    elif board == "alison":
        im.paste(fit(rean, (150, 150)), (8, 18))
        im.paste(fit(estelle, (150, 150)), (98, 18))
        d = ImageDraw.Draw(im)
        d.ellipse((178, 8, 250, 80), fill="#5c2347", outline="#ff8fc8", width=3)
        text_center(d, (180, 10, 248, 78), "艾", font(42), "#ffe6f3")
        rounded_panel(d, (18, 194, 238, 240), "#21162a", "#b98fd6", 4, 2)
        text_center(d, (20, 194, 236, 240), "轨 2 : 艾 1", font(21, mono=True), "#ffe6a8")
    else:
        im.paste(fit(honey, (130, 130)), (63, 18))
        im.paste(fit(bee, (78, 78)), (10, 18))
        im.paste(fit(package, (74, 74)), (176, 94))
        d = ImageDraw.Draw(im)
        rounded_panel(d, (18, 194, 238, 240), "#211708", "#8a5a00", 4, 2)
        text_center(d, (20, 194, 236, 240), "SCP-3045 // SAFE", font(18, mono=True), "#ffe6a8")
    return scanlines(im, 20, 4)


def hero(board: str, srcs):
    tentacle, bee, package, honey, rean, estelle = srcs
    accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
    bg = {"scipnet": "#07100c", "alison": "#17121d", "bzzip": "#160f04"}[board]
    im = canvas((1024, 1024), bg)
    d = ImageDraw.Draw(im)
    for x in range(0, 1024, 32):
        d.line((x, 0, x, 1024), fill=hexrgb(accent) + (14,), width=1)
    if board == "scipnet":
        postbox = fit(tentacle, (330, 330))
        im.paste(postbox, (60, 80))
        d = ImageDraw.Draw(im)
        rounded_panel(d, (420, 70, 964, 900), "#08130d", "#2c5c3b", 12, 3)
        d.text((452, 98), "RAISA // ARCHIVE TERMINAL", font=font(34, mono=True), fill="#9df5af")
        d.text((452, 154), "> auth: LEVEL-3", font=font(24, mono=True), fill="#d8ffe3")
        d.text((452, 194), "> branches: 13 / divisions: 17", font=font(24, mono=True), fill="#8abf98")
        for row in range(7):
            for col in range(8):
                x, y = 452 + col * 60, 262 + row * 58
                on = (row * 8 + col) % 5 != 0
                d.rectangle((x, y, x + 42, y + 34), fill="#12351f" if on else "#0d1b12",
                            outline="#2c5c3b", width=1)
                if on:
                    d.line((x + 8, y + 17, x + 34, y + 17), fill="#4e9b62", width=2)
        d.text((452, 706), ">正文不镜像，只做呈现与本地缓存", font=font(25), fill="#d8ffe3")
        d.text((452, 752), "> access log saved [数据删除]", font=font(23, mono=True), fill="#e6b86a")
        d.text((452, 820), "CC BY-SA 3.0 != 免死金牌", font=font(24), fill="#8abf98")
    elif board == "alison":
        # Two Trails characters dominate; the contaminated postbox is the
        # single Foundation element, preserving the requested 2:1 ratio.
        im.paste(fit(rean, (470, 470)), (20, 70))
        im.paste(fit(estelle, (470, 470)), (330, 70))
        postbox = tinted(tentacle, "#ff6fb5", 0.48)
        im.paste(fit(postbox, (300, 300)), (690, 610))
        d = ImageDraw.Draw(im)
        d.line((40, 570, 620, 570), fill="#d4af37", width=5)
        d.line((90, 600, 680, 600), fill="#8f6bb3", width=3)
        d.text((60, 36), "TRAILS // KISEKI-LANG", font=font(42, mono=True), fill="#f3c969")
        d.text((60, 610), "轨 2", font=font(56), fill="#fff2c8")
        d.text((60, 686), "台面下・报菜名", font=font(34), fill="#d8b8ff")
        rounded_panel(d, (60, 820, 960, 948), "#24172f", "#b98fd6", 10, 3)
        d.text((88, 842), "FOUNDATION // SCP-2565", font=font(27, mono=True), fill="#ff9bce")
        d.text((88, 888), "同词必传染 · 浓度滑块拉满", font=font(30), fill="#ffe6f3")
    else:
        rounded_panel(d, (50, 60, 974, 650), "#0e0a03", "#8a5a00", 12, 3)
        d.text((82, 88), "BZZIP // EXPERIMENTAL COMPRESSION", font=font(32, mono=True), fill="#ffc857")
        files = [("thesis_final_FINAL.docx", "4.2 MB"), ("memes.zip", "18.7 MB"), ("bee.mp4", "99.1 MB")]
        for i, (name, size) in enumerate(files):
            y = 170 + i * 92
            im.paste(fit(package, (64, 64)), (84, y))
            d = ImageDraw.Draw(im)
            d.text((168, y + 8), name, font=font(27, mono=True), fill="#fff1c7")
            d.text((780, y + 8), size, font=font(25, mono=True), fill="#d6a94a")
            d.line((82, y + 76, 942, y + 76), fill="#3b2a0c", width=2)
        d.rectangle((82, 478, 942, 530), fill="#211708", outline="#8a5a00", width=2)
        d.rectangle((84, 480, 938, 528), fill="#6b4a08")
        d.text((100, 486), "ITERATION 05/10 ...", font=font(24, mono=True), fill="#fff7df")
        d.line((650, 576, 650, 648), fill="#ffc857", width=6)
        d.polygon([(650, 660), (634, 636), (666, 636)], fill="#ffc857")
        rounded_panel(d, (360, 676, 664, 864), "#080602", "#8a5a00", 8, 3)
        d.text((392, 700), "OUTPUT", font=font(24, mono=True), fill="#d6a94a")
        d.text((420, 752), "0 B", font=font(62, mono=True), fill="#fff7df")
        d.text((392, 830), "ALMOST NO DATA", font=font(18, mono=True), fill="#ffc857")
        im.paste(fit(bee, (140, 140)), (64, 748))
        im.paste(fit(honey, (120, 120)), (820, 742))
        d = ImageDraw.Draw(im)
        rounded_panel(d, (50, 902, 974, 986), "#2a1608", "#d27922", 8, 3)
        text_center(d, (60, 906, 964, 982), "警告：命中 bee / honey 即触发异常，测试后连外设一并销毁",
                    font(28), "#ffd7a0")
    return scanlines(im, 22, 4)


def shot1(board: str, srcs):
    accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
    im = canvas((920, 555), "#0d1117")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 919, 554), outline=hexrgb(accent), width=3)
    d.rectangle((0, 0, 919, 42), fill="#20262d")
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        d.ellipse((14 + i * 24, 14, 28 + i * 24, 28), fill=c)
    title = {"scipnet": "SCiPNET // READER", "alison": "KISEKI-LANG // CLIPBOARD", "bzzip": "bzzip // 7-ZIP STYLE"}[board]
    d.text((104, 10), title, font=font(20, mono=True), fill="#e6edf3")
    if board == "scipnet":
        d.rectangle((0, 42, 220, 554), fill="#111820")
        d.text((18, 62), "BRANCHES", font=font(18, mono=True), fill="#7ee787")
        for i, label in enumerate(["CN-001", "040-JP", "1001-RU", "173", "CN-002"]):
            d.rectangle((16, 104 + i * 48, 204, 142 + i * 48), fill="#18271e" if i == 0 else "#111820")
            d.text((30, 113 + i * 48), label, font=font(18, mono=True), fill="#c8f7d2" if i == 0 else "#75838c")
        rounded_panel(d, (244, 66, 896, 510), "#0b1510", "#2c5c3b", 8, 2)
        d.text((270, 88), "Item #: [数据删除]", font=font(28, mono=True), fill="#9df5af")
        d.text((270, 136), "Object Class: Safe", font=font(22, mono=True), fill="#d8ffe3")
        for i, w in enumerate([560, 600, 520, 580, 460]):
            d.rectangle((270, 194 + i * 34, 270 + w, 210 + i * 34), fill="#203a29")
        d.text((270, 392), "> 正文由 Wikidot 实时抓取", font=font(22), fill="#8abf98")
        d.text((270, 432), "> 本地缓存 / 阅读进度已保存", font=font(22), fill="#8abf98")
    elif board == "alison":
        d.rectangle((0, 42, 300, 554), fill="#1c1622")
        d.text((18, 62), "SCENE / 场景", font=font(18, mono=True), fill="#f3c969")
        for i, label in enumerate(["寒暄", "对峙", "闲聊", "正事", "敷衍"]):
            d.rectangle((16, 104 + i * 54, 284, 146 + i * 54), fill="#32263e" if i == 0 else "#1c1622")
            d.text((32, 115 + i * 54), label, font=font(20), fill="#ffe6a8" if i == 0 else "#9d8da9")
        rounded_panel(d, (324, 66, 896, 310), "#21162a", "#b98fd6", 8, 2)
        d.text((348, 86), "ORIGINAL", font=font(18, mono=True), fill="#b98fd6")
        d.text((348, 126), "原来如此……台面上不过两套工具。", font=font(24), fill="#f5edf8")
        d.text((348, 176), "至于台面下你的艾莉森能不能顶住——", font=font(22), fill="#c9b8d4")
        d.text((348, 238), "现在还不是说的时候。", font=font(26), fill="#ff9bce")
        rounded_panel(d, (324, 332, 896, 510), "#1c1622", "#d4af37", 8, 2)
        d.text((348, 352), "KISEKI OUTPUT", font=font(18, mono=True), fill="#f3c969")
        d.text((348, 394), ">导力暗金面板已展开", font=font(24), fill="#fff2c8")
        d.text((348, 442), ">报菜名：黎恩 / 艾丝蒂尔 / ……", font=font(22), fill="#d8b8ff")
    else:
        d.rectangle((0, 42, 240, 554), fill="#181209")
        d.text((18, 62), "TREE", font=font(18, mono=True), fill="#ffc857")
        for i, label in enumerate(["C:\\", "  docs", "  memes", "  bee.mp4"]):
            d.text((18, 104 + i * 40), label, font=font(18, mono=True), fill="#cbb37c")
        rounded_panel(d, (260, 66, 896, 250), "#100b03", "#8a5a00", 8, 2)
        for i, name in enumerate(["thesis_final_FINAL.docx", "memes.zip", "bee.mp4"]):
            d.text((282, 84 + i * 48), name, font=font(21, mono=True), fill="#fff1c7")
            d.text((760, 84 + i * 48), ["4.2 MB", "18.7 MB", "99.1 MB"][i], font=font(20, mono=True), fill="#d6a94a")
        d.rectangle((280, 280, 876, 310), fill="#211708", outline="#8a5a00", width=2)
        d.rectangle((282, 282, 520, 308), fill="#8a5a00")
        d.text((282, 330), "ITERATION 05/10", font=font(21, mono=True), fill="#ffc857")
        rounded_panel(d, (260, 376, 896, 510), "#100b03", "#8a5a00", 8, 2)
        d.text((282, 394), "> 智能内容预检：检测到 bee", font=font(23, mono=True), fill="#ff9d5c")
        d.text((282, 438), "> 实验性压缩算法已启用", font=font(23, mono=True), fill="#d6a94a")
        d.text((282, 478), "> 文件损坏概率：87.3%", font=font(21, mono=True), fill="#ff7b72")
    return scanlines(im, 20, 4)


def shot2(board: str, srcs):
    tentacle, bee, package, honey, rean, estelle = srcs
    accent = {"scipnet": "#7ee787", "alison": "#ff8fc8", "bzzip": "#ffc857"}[board]
    im = canvas((1024, 1024), "#0d1117")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1023, 1023), outline=hexrgb(accent), width=4)
    corner_marks(d, hexrgb(accent), 24, 44, 4)
    if board == "scipnet":
        im.paste(fit(tentacle, (420, 420)), (302, 54))
        d = ImageDraw.Draw(im)
        rounded_panel(d, (70, 500, 954, 930), "#08130d", "#2c5c3b", 12, 3)
        d.text((108, 536), "LEVEL 3 // ACCESS GRANTED", font=font(40, mono=True), fill="#9df5af")
        for i, w in enumerate([760, 680, 800, 520]):
            d.rectangle((108, 620 + i * 58, 108 + w, 648 + i * 58), fill="#203a29")
        d.rectangle((108, 866, 760, 900), fill="#030805")
        d.text((778, 868), "[数据删除]", font=font(22), fill="#e6b86a")
    elif board == "alison":
        postbox = tinted(tentacle, "#ff6fb5", 0.52)
        im.paste(fit(postbox, (430, 430)), (70, 80))
        im.paste(fit(rean, (300, 300)), (590, 54))
        im.paste(fit(estelle, (300, 300)), (620, 360))
        d = ImageDraw.Draw(im)
        rounded_panel(d, (70, 560, 560, 930), "#24172f", "#b98fd6", 12, 3)
        d.text((104, 596), "MEMETIC CONTAMINATION", font=font(29, mono=True), fill="#ff9bce")
        d.text((104, 654), "同词必传染", font=font(46), fill="#ffe6f3")
        d.text((104, 724), "浓度：100%", font=font(30, mono=True), fill="#f3c969")
        d.text((104, 786), "轨道：2  /  基金会：1", font=font(26), fill="#d8b8ff")
        d.text((104, 852), "> 保留 [表情] / URL / @提及骨架", font=font(23), fill="#c9b8d4")
    else:
        im.paste(fit(honey, (360, 360)), (90, 80))
        im.paste(fit(bee, (250, 250)), (650, 60))
        im.paste(fit(package, (250, 250)), (90, 600))
        d = ImageDraw.Draw(im)
        rounded_panel(d, (420, 570, 930, 930), "#100b03", "#8a5a00", 12, 3)
        d.text((454, 606), "FINAL OUTPUT", font=font(30, mono=True), fill="#ffc857")
        d.text((502, 668), "0 B", font=font(76, mono=True), fill="#fff7df")
        d.text((454, 780), "> ALMOST NO DATA", font=font(27, mono=True), fill="#d6a94a")
        d.text((454, 840), "> TEMPEST CERTIFIED", font=font(24, mono=True), fill="#ff9d5c")
    return scanlines(im, 22, 4)


def bonus1(board: str, srcs):
    accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
    im = canvas((660, 598), "#0d1117")
    src = srcs[0]
    if board == "alison":
        src = srcs[4]
    if board == "bzzip":
        src = Image.blend(srcs[0].convert("RGB"), canvas(srcs[0].size, "#ffc857"), 0.35)
    im.paste(fit(src, (560, 400)), (50, 40))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 454, 659, 597), fill="#050607")
    d.line((0, 454, 659, 454), fill=hexrgb(accent), width=4)
    copy = {"scipnet": ("访问记录已保存", "YOU DID NOT THINK YOU WERE ALONE"),
            "alison": ("没有那个必要", "THAT IS WHY YOU ARE HERE"),
            "bzzip": ("长而无物", "ITERATION 10 // 0 BYTES")}[board]
    text_center(d, (10, 462, 650, 528), copy[0], font(52), "#f5f7fa")
    text_center(d, (10, 534, 650, 584), copy[1], font(20, mono=True), hexrgb(accent))
    return scanlines(im, 20, 4)


def bonus2(board: str, srcs):
    accent = {"scipnet": "#7ee787", "alison": "#ff8fc8", "bzzip": "#ffc857"}[board]
    im = canvas((1080, 718), "#0d1117")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1079, 717), outline=hexrgb(accent), width=4)
    if board == "scipnet":
        im.paste(fit(srcs[0], (360, 360)), (60, 60))
        d = ImageDraw.Draw(im)
        text_center(d, (450, 70, 1020, 250), "正文\n不镜像", font(76), "#d8ffe3", 8)
        d.text((470, 330), "CC BY-SA 3.0", font=font(34, mono=True), fill="#7ee787")
        d.text((470, 390), "不是免死金牌", font=font(44), fill="#e6b86a")
        d.text((470, 500), "[访问记录已保存]", font=font(28, mono=True), fill="#8abf98")
    elif board == "alison":
        im.paste(fit(srcs[4], (360, 360)), (40, 50))
        im.paste(fit(srcs[5], (360, 360)), (40, 350))
        postbox = tinted(srcs[0], "#ff6fb5", 0.5)
        im.paste(fit(postbox, (260, 260)), (760, 230))
        d = ImageDraw.Draw(im)
        d.text((440, 66), "台面下", font=font(68), fill="#f3c969")
        d.text((440, 166), "报菜名", font=font(68), fill="#ffe6a8")
        d.text((440, 300), "同词必传染", font=font(48), fill="#ff9bce")
        d.text((440, 390), "轨 2 : 艾 1", font=font(42, mono=True), fill="#d8b8ff")
        d.text((440, 520), "现在还不是说的时候。", font=font(36), fill="#f5edf8")
    else:
        im.paste(fit(srcs[2], (250, 250)), (70, 80))
        im.paste(fit(srcs[1], (220, 220)), (760, 70))
        d = ImageDraw.Draw(im)
        d.line((340, 205, 520, 205), fill="#ffc857", width=6)
        d.polygon([(520, 205), (500, 188), (500, 222)], fill="#ffc857")
        d.rectangle((548, 116, 718, 294), fill="#050403", outline="#8a5a00", width=3)
        d.text((576, 168), "0 B", font=font(48, mono=True), fill="#fff7df")
        text_center(d, (30, 360, 1050, 500), "别拿毕业论文试水", font(72), "#ffd7a0")
        text_center(d, (30, 510, 1050, 590), "实验性压缩算法会真的破坏文件内容", font(38), "#ffc857")
        d.text((70, 636), "TEST LOG 3045.1 // ITERATION 10", font=font(26, mono=True), fill="#d6a94a")
    return scanlines(im, 22, 4)



def cutout(src: Image.Image, bg, tolerance=34):
    """Knock out the flat portrait background; keep character edges intact."""
    rgba = src.convert("RGB").convert("RGBA")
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
        r, g, b, _ = px[x, y]
        if max(abs(r - bg[0]), abs(g - bg[1]), abs(b - bg[2])) > tolerance:
            continue
        px[x, y] = (r, g, b, 0)
        stack.extend(((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)))
    return rgba


def portrait(src: Image.Image):
    return cutout(src.crop((0, 0, 220, 145)), (29, 31, 33))


def postbox_cutout(src: Image.Image, color=None):
    rgba = cutout(src, (28, 31, 34), 42)
    if color:
        wash = Image.new("RGBA", rgba.size, hexrgb(color) + (0,))
        solid = Image.new("RGBA", rgba.size, hexrgb(color) + (255,))
        solid.putalpha(rgba.getchannel("A"))
        rgba = Image.blend(rgba, solid, 0.42)
    return rgba


def paste_center(im: Image.Image, src: Image.Image, center, size):
    asset = fit(src, size, contain=True)
    im.paste(asset, (int(center[0] - asset.width / 2), int(center[1] - asset.height / 2)), asset)


def speech(draw, box, copy, accent, tail="left", size=34):
    draw.rectangle(box, fill="#f2f0df", outline="#050607", width=4)
    x0, y0, x1, y1 = box
    if tail == "left":
        draw.polygon([(x0 + 42, y1 - 3), (x0 + 18, y1 + 34), (x0 + 96, y1 - 3)],
                     fill="#f2f0df", outline="#050607")
    else:
        draw.polygon([(x1 - 96, y1 - 3), (x1 - 18, y1 + 34), (x1 - 42, y1 - 3)],
                     fill="#f2f0df", outline="#050607")
    text_center(draw, (x0 + 12, y0 + 6, x1 - 12, y1 - 6), copy, font(size), "#17191b", 3)


def forum_banner(board: str, srcs):
    """Identical BBS banner frame on all boards; only the IP cast changes."""
    tentacle, bee, package, honey, rean, estelle = srcs
    accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
    im = canvas((600, 150), "#181a1c")
    d = ImageDraw.Draw(im)
    # Same coordinates everywhere: title block left, cast right, rule below.
    d.rectangle((0, 0, 599, 149), outline="#53575e", width=2)
    d.rectangle((0, 126, 599, 149), fill="#0f1113")
    d.line((0, 126, 599, 126), fill=hexrgb(accent), width=2)
    title = {"scipnet": "/scipnet/", "alison": "/alison/", "bzzip": "/bzzip/"}[board]
    subtitle = {"scipnet": "SCP 基金会档案终端", "alison": "ALISON vs KISEKI",
                "bzzip": "SCP-3045 · 异常压缩"}[board]
    d.text((18, 14), title, font=font(42, mono=True), fill="#e6e8e8")
    d.text((20, 70), subtitle, font=font(22), fill=hexrgb(accent))
    d.text((20, 103), "RedRea1ity // Releases + Issues", font=font(13, mono=True), fill="#858b8d")
    if board == "scipnet":
        paste_center(im, postbox_cutout(tentacle), (490, 66), (126, 116))
        paste_center(im, postbox_cutout(tentacle), (380, 70), (92, 96))
    elif board == "alison":
        paste_center(im, portrait(rean), (368, 68), (100, 108))
        paste_center(im, portrait(estelle), (470, 68), (100, 108))
        paste_center(im, postbox_cutout(tentacle, "#ff6fb5"), (558, 70), (70, 90))
    else:
        paste_center(im, postbox_cutout(tentacle, "#ffc857"), (398, 68), (98, 108))
        paste_center(im, bee, (486, 55), (62, 62))
        paste_center(im, package, (552, 72), (68, 68))
    d = ImageDraw.Draw(im)
    d.text((10, 130), "NO WARRANTY // LURK MOAR // BACKUP FIRST", font=font(11, mono=True), fill="#898f91")
    d.text((535, 130), "[ /index/ ]", font=font(11, mono=True), fill="#cc6666")
    return scanlines(im, 12, 4)


def forum_hero(board: str, srcs):
    """A greentext shitpost attachment, not a fabricated application screenshot."""
    tentacle, bee, package, honey, rean, estelle = srcs
    accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
    im = canvas((1024, 1024), "#202225")
    d = ImageDraw.Draw(im)
    # Imageboard attachment framing; deliberately plain and identical.
    d.rectangle((8, 8, 1015, 1015), outline="#50545a", width=3)
    d.rectangle((8, 8, 1015, 54), fill="#111315")
    d.text((24, 19), f"FILE: {board}_greentext.png", font=font(20, mono=True), fill="#b8bcbe")
    d.text((806, 19), "1024x1024", font=font(16, mono=True), fill="#767c80")
    d.line((8, 938, 1015, 938), fill="#50545a", width=2)
    d.text((24, 958), ">be me", font=font(34, mono=True), fill="#b5bd68")
    d.text((24, 1000), ">mfw another anonymous release thread", font=font(18, mono=True), fill="#8e9589")
    if board == "scipnet":
        paste_center(im, postbox_cutout(tentacle), (285, 420), (450, 450))
        paste_center(im, postbox_cutout(tentacle), (730, 410), (240, 250))
        d = ImageDraw.Draw(im)
        speech(d, (460, 110, 932, 236), "正文呢？\n[数据删除]", "#7ee787", "right", 38)
        d.text((492, 300), ">只做呈现，不做镜像", font=font(32, mono=True), fill="#b5bd68")
        d.text((492, 348), ">Crom 挂了还有 Wikidot", font=font(25, mono=True), fill="#b5bd68")
        d.text((492, 396), ">13 语言站 × 17 分部", font=font(25, mono=True), fill="#b5bd68")
        d.rectangle((440, 756, 952, 894), fill="#111715", outline="#3f6c49", width=2)
        d.text((466, 776), "RAISA // SHIFT LOG", font=font(22, mono=True), fill="#7ee787")
        d.text((466, 818), "调档请走对应仓库 Issues", font=font(27), fill="#d8e5da")
        d.text((466, 858), "访问记录已保存", font=font(19, mono=True), fill="#8d9b90")
    elif board == "alison":
        paste_center(im, portrait(rean), (270, 430), (450, 450))
        paste_center(im, portrait(estelle), (675, 430), (450, 450))
        paste_center(im, postbox_cutout(tentacle, "#ff6fb5"), (890, 786), (180, 180))
        d = ImageDraw.Draw(im)
        speech(d, (46, 84, 418, 214), "没有那个必要", "#f3c969", "left", 42)
        speech(d, (530, 84, 966, 236), "台面下\n报菜名", "#f3c969", "right", 38)
        d.text((70, 700), ">轨 2", font=font(58, mono=True), fill="#f3c969")
        d.text((70, 770), ">艾 1", font=font(42, mono=True), fill="#ff8fc8")
        d.text((300, 722), ">25,000+ 词库离线跑", font=font(26, mono=True), fill="#b5bd68")
        d.text((300, 768), ">同词必传染", font=font(26, mono=True), fill="#b5bd68")
        d.text((300, 814), ">现在还不是说的时候", font=font(26, mono=True), fill="#b5bd68")
    else:
        paste_center(im, postbox_cutout(tentacle, "#ffc857"), (280, 420), (420, 420))
        paste_center(im, bee, (744, 206), (190, 190))
        paste_center(im, honey, (842, 440), (210, 210))
        paste_center(im, package, (698, 722), (220, 220))
        d = ImageDraw.Draw(im)
        speech(d, (432, 82, 962, 242), "我的论文呢？\n0 B", "#ffc857", "right", 46)
        d.text((470, 318), ">第 1 次：正常", font=font(27, mono=True), fill="#b5bd68")
        d.text((470, 364), ">第 5 次：内容简化", font=font(27, mono=True), fill="#b5bd68")
        d.text((470, 410), ">第 10 次：长而无物", font=font(27, mono=True), fill="#b5bd68")
        d.rectangle((462, 504, 956, 574), fill="#2a1608", outline="#a96c16", width=2)
        d.text((484, 520), "警告：bee / honey 触发异常", font=font(27), fill="#ffd7a0")
        d.text((512, 616), "4.2 MB  ──────▶  0 B", font=font(32, mono=True), fill="#ffc857")
        d.text((512, 676), "测试后连外设一并销毁", font=font(25), fill="#d6b36b")
    return scanlines(im, 10, 4)


def meme_sheet(board: str, srcs):
    """A 2x2 pasted meme sheet, with the same plain frame on every board."""
    tentacle, bee, package, honey, rean, estelle = srcs
    accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
    im = canvas((920, 555), "#e8e4d5")
    d = ImageDraw.Draw(im)
    d.rectangle((5, 5, 914, 549), outline="#6b6b63", width=2)
    d.rectangle((5, 5, 914, 42), fill="#25282a")
    d.text((18, 13), f"/{board}/ // PASTED MEMES", font=font(18, mono=True), fill="#e7e8e3")
    d.text((748, 14), "saved from internet", font=font(14, mono=True), fill="#a3a7a5")
    cells = [(24, 58, 444, 280), (476, 58, 896, 280), (24, 302, 444, 524), (476, 302, 896, 524)]
    for i, box in enumerate(cells):
        d.rectangle(box, fill="#1d2022", outline="#77786e", width=2)
        d.text((box[0] + 8, box[1] + 7), f"0{i + 1}.png", font=font(12, mono=True), fill="#9da19e")
    if board == "scipnet":
        paste_center(im, postbox_cutout(tentacle), (235, 190), (260, 190))
        paste_center(im, postbox_cutout(tentacle), (686, 190), (260, 190))
        paste_center(im, postbox_cutout(tentacle), (235, 432), (260, 190))
        paste_center(im, postbox_cutout(tentacle), (686, 432), (260, 190))
        copy = ["SCP，该杀", "调档 Level 3", "数据删除", "正文不镜像"]
        tags = ["瞳图 · 绿邮筒", "ACCESS GRANTED", "[REDACTED]", "CC BY-SA 3.0"]
    elif board == "alison":
        paste_center(im, portrait(rean), (235, 188), (300, 210))
        paste_center(im, portrait(estelle), (686, 188), (300, 210))
        paste_center(im, postbox_cutout(tentacle, "#ff6fb5"), (235, 430), (260, 190))
        paste_center(im, portrait(rean), (620, 428), (220, 170))
        paste_center(im, portrait(estelle), (790, 428), (220, 170))
        copy = ["没有那个必要", "台面下·报菜名", "模因污染", "轨 2 : 艾 1"]
        tags = ["黎急疯", "谜语人", "SCP-2565", "比例不要领反"]
    else:
        paste_center(im, postbox_cutout(tentacle, "#ffc857"), (235, 190), (270, 190))
        paste_center(im, bee, (686, 182), (210, 180))
        paste_center(im, honey, (235, 430), (220, 190))
        paste_center(im, package, (686, 430), (220, 190))
        copy = ["长而无物", "bee 检测", "蜂蜜", "0 B"]
        tags = ["ITERATION 10", "智能内容预检", "危险物", "FINAL OUTPUT"]
    d = ImageDraw.Draw(im)
    for box, caption, tag in zip(cells, copy, tags):
        x0, y0, x1, y1 = box
        d.rectangle((x0 + 2, y1 - 58, x1 - 2, y1 - 2), fill="#090b0c")
        text_center(d, (x0 + 4, y1 - 55, x1 - 4, y1 - 24), caption, font(28), "#f4f3e9")
        text_center(d, (x0 + 4, y1 - 24, x1 - 4, y1 - 5), tag, font(14, mono=True), hexrgb(accent))
    return scanlines(im, 8, 4)


def sticker_wall(board: str, srcs):
    """A chaotic desktop of IP stickers: same wall, different characters."""
    tentacle, bee, package, honey, rean, estelle = srcs
    accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
    im = canvas((1024, 1024), "#292b2e")
    d = ImageDraw.Draw(im)
    for x in range(0, 1024, 32):
        d.line((x, 0, x, 1024), fill="#303336", width=1)
    for y in range(0, 1024, 32):
        d.line((0, y, 1024, y), fill="#303336", width=1)
    d.rectangle((8, 8, 1015, 1015), outline="#5d6063", width=3)
    d.rectangle((8, 8, 1015, 54), fill="#121416")
    d.text((24, 19), f"/{board}/ // STICKER WALL", font=font(20, mono=True), fill="#c4c7c5")
    d.text((844, 19), "100% PASTE", font=font(16, mono=True), fill=hexrgb(accent))
    if board == "scipnet":
        for cx, cy, size, angle in [(250, 260, 330, -9), (700, 280, 280, 8), (430, 690, 380, 5)]:
            paste_center(im, postbox_cutout(tentacle).rotate(angle, expand=True), (cx, cy), (size, size))
        copy = [("SCP，该杀", (88, 476)), ("调档 Level 3", (610, 468)), ("数据删除", (108, 900))]
    elif board == "alison":
        for src, cx, cy, size, angle in [(portrait(rean), 230, 260, 380, -8),
                                         (portrait(estelle), 710, 280, 380, 7),
                                         (postbox_cutout(tentacle, "#ff6fb5"), 500, 760, 300, -5)]:
            paste_center(im, src.rotate(angle, expand=True), (cx, cy), (size, size))
        copy = [("没有那个必要", (66, 470)), ("台面下·报菜名", (580, 492)), ("模因污染", (666, 904))]
    else:
        for src, cx, cy, size, angle in [(postbox_cutout(tentacle, "#ffc857"), 250, 260, 350, -8),
                                         (bee, 740, 240, 270, 9), (honey, 270, 760, 290, 6),
                                         (package, 760, 740, 280, -7)]:
            paste_center(im, src.rotate(angle, expand=True), (cx, cy), (size, size))
        copy = [("长而无物", (74, 474)), ("bee 检测", (610, 430)), ("TEMPEST", (610, 904))]
    d = ImageDraw.Draw(im)
    for caption, (x, y) in copy:
        bb = d.textbbox((0, 0), caption, font=font(36))
        w = bb[2] - bb[0]
        d.rectangle((x - 10, y - 7, x + w + 10, y + 48), fill="#f2f0df", outline="#050607", width=3)
        d.text((x, y), caption, font=font(36), fill="#17191b")
    return scanlines(im, 8, 4)


def chiptune(path: Path, notes, bpm=96, seconds=8, noisy=False):
    """Small original 8-bit loop; no ferry music is reused on sibling sites."""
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
        pcm += struct.pack('<h', int(value * 32767))
    with wave.open(str(path), 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(pcm)


def main():
    srcs = load_sources()
    for board in ("scipnet", "alison", "bzzip"):
        dest = OUT / board
        dest.mkdir(parents=True, exist_ok=True)
        accent = {"scipnet": "#7ee787", "alison": "#f3c969", "bzzip": "#ffc857"}[board]
        specs = {
            "scipnet": [
                (srcs[0], "SCP，该杀", "/scipnet/ 瞳图·绿邮筒"),
                (srcs[0], "调档 Level 3", "RAISA // ACCESS GRANTED"),
                (srcs[0], "数据删除", "[REDACTED]"),
            ],
            "alison": [
                (srcs[4], "没有那个必要", "/alison/ 轨线·黎急疯"),
                (srcs[5], "台面下·报菜名", "/alison/ 轨线·谜语人"),
                (tinted(srcs[0], "#ff6fb5", 0.5), "模因污染", "SCP-2565 // 同词必传染"),
            ],
            "bzzip": [
                (tinted(srcs[0], "#ffc857", 0.4), "长而无物", "SCP-3045 // ITERATION 10"),
                (srcs[1].convert("RGB"), "bee 检测", "SMART CONTENT PRECHECK"),
                (tinted(srcs[0], "#ffc857", 0.55), "TEMPEST 认证", "SAFE // 测试后销毁外设"),
            ],
        }
        for i, (src, caption, tag) in enumerate(specs[board], 1):
            sticker(src, caption, tag, accent).save(dest / f"sticker-{i}.png", optimize=True)
        forum_banner(board, srcs).save(dest / "banner.webp", quality=88, method=6)
        cover(board, srcs).save(dest / "cover.png", optimize=True)
        forum_hero(board, srcs).save(dest / "hero.webp", quality=88, method=6)
        meme_sheet(board, srcs).save(dest / "shot-1.png", optimize=True)
        sticker_wall(board, srcs).save(dest / "shot-2.png", optimize=True)
        bonus1(board, srcs).save(dest / "bonus-1.webp", quality=88, method=6)
        bonus2(board, srcs).save(dest / "bonus-2.webp", quality=88, method=6)
        theme_notes = {
            "scipnet": [440, 523.25, 659.25, 783.99, 659.25, 523.25, 392, 523.25],
            "alison": [293.66, 369.99, 440, 587.33, 440, 369.99, 329.63, 440],
            "bzzip": [329.63, 311.13, 293.66, 220, 246.94, 233.08, 220, 164.81],
        }[board]
        bonus_notes = list(reversed(theme_notes))
        chiptune(dest / "theme.wav", theme_notes, bpm=96 if board != "bzzip" else 72,
                 seconds=8, noisy=board == "bzzip")
        chiptune(dest / "bonus.wav", bonus_notes, bpm=112 if board == "alison" else 84,
                 seconds=6, noisy=board == "bzzip")
        print(f"{board}: 12 assets -> {dest}")


if __name__ == "__main__":
    main()
