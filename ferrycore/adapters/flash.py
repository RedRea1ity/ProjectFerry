"""Adobe / Macromedia Flash 游戏适配器（`.swf` `FWS`/`CWS`/`ZWS` + Flash Projector + MDM Zinc `.exe`）。

Flash 游戏（AS1/AS2 与 AS3 时代的海量网页/同人/独立游戏）常见三种分发封装：
1. **标准 `.swf` 文件**：
   - `FWS`（未压缩）、`CWS`（第 8 字节起标准 `zlib` 压缩）或 `ZWS`（SWF 13+ LZMA 压缩）。
2. **Flash Projector 独立 `.exe`（Macromedia / Adobe Flash Player 封装包）**：
   - 文件末尾最后 8 个字节固定为 `[0x56, 0x34, 0x12, 0xFA (魔数 0xFA123456)][uint32_le swf_size]`，
     紧挨在这 8 字节前面的就是完整的内嵌 `.swf`。
3. **MDM Zinc 封装 `.exe`（如《以撒的结合》经典 Flash 版 `Isaac.exe`）**：
   - PE 节尾后的 Overlay 以 8 字节魔数 `14 09 13 49 49 13 09 14` 开头，
     主 `.swf` 以 `[uint32_le swf_len][XOR 加密流]` 顺序存放，密钥流为：
     `k(i) = ((swf_len + 0x7A) + 0x21 * i) & 0xFF`。
   - 修改 `.swf` 后按新长度 `new_len` 重算初值 `(new_len + 0x7A) & 0xFF` 重新加密，
     并原样保留其后的 DLL / 启动图 / 版本尾段，即可无损生成可运行副本。

本模块纯标准库解析并重建 `.swf` 的字节码字符串常量池（**支持任意长度 UTF-8 中文，无定长截断**）：
- **ActionScript 1 / 2 (`DoAction` Tag 12 & `DoInitAction` Tag 59，含 `DefineSprite` Tag 39 递归嵌套)**：
  解析并重建 `ActionConstantPool` (`0x88`) C 字符串常量表；结合抽象栈字节码用途分析与
  SWF `ExportAssets`/`FrameLabel`/`DefineEditText` 符号表，自动避开变量/属性/方法/音效资源/成就 ID，
  只提取真正的显示文本；
- **ActionScript 3 (`DoABC` Tag 82 & `DoABCDefine` Tag 72)**：
  解析 AVM2 `abcFile` 常量池，重建 `string_info` (`u30` 长度前缀 UTF-8 表)；
- **中文字体自动兜底**：
  若回写含中文，自动新增零字形设备字体（`SimHei` 黑体，无顶部内边距导致下移）并将绑定西文嵌入字体的动态文本框
  (`DefineEditText` Tag 37) 切为设备字体、按原嵌入字体行高比例微调字号与竖向排版框余量，
  避免楼层名等动态文本框下移或底部裁切，同时保留原嵌入字体与静态 `DefineText` 不变。
"""

from __future__ import annotations

import lzma
import re
import struct
import zlib
from dataclasses import dataclass, field
from pathlib import Path

from ferrygame.rawbin import EN_MENU_TERMS, JP_MENU_TERMS

from ..models import Entry
from .base import Adapter, ApplyReport, ProbeReport, VerifyReport
from .container import unique_output
from .undo import UndoLog
from .unity import is_unity_translatable

FLASH_PROJECTOR_FOOTER_MAGIC = 0xFA123456
MDM_ZINC_OVERLAY_MAGIC = b"\x14\x09\x13II\x13\x09\x14"
MDM_ZINC_SWF_XOR_BASE = 0x7A
MDM_ZINC_XOR_STEP = 0x21
_FLASH_CJK_FONT_NAME = "SimHei"

_ASSET_EXT_RE = re.compile(
    r"\.(?:mp3?|wav|ogg|flv|f4v|swf|exe|dll|txt|xml|json|csv|ini|cfg|png|jpe?g|gif|bmp|ico|ttf|otf|as|js|html?|css|zip|dat|bin)\s*$",
    re.IGNORECASE,
)
_EXPORT_SUFFIX_RE = re.compile(r"^(?:\d*(?:\.[A-Za-z0-9]{1,5})|3)$")
_HTML_FONT_FACE_RE = re.compile(r'(<font\b[^>]*\bface\s*=\s*["\'])([^"\']*)(["\'])', re.IGNORECASE)
_HTML_FONT_SIZE_RE = re.compile(r'(<font\b[^>]*\bsize\s*=\s*["\'])(\d+(?:\.\d+)?)(["\'])', re.IGNORECASE)

_FLASH_SYSTEM_DENY = {
    "Sound",
    "Math",
    "Key",
    "Stage",
    "Mouse",
    "Array",
    "Object",
    "String",
    "Number",
    "Boolean",
    "Date",
    "MovieClip",
    "TextField",
    "TextFormat",
    "ColorTransform",
    "Transform",
    "SharedObject",
    "Event",
    " Event",
    "onEnterFrame",
    "onRelease",
    "onPress",
    "onMouseDown",
    "onMouseUp",
    "onLoad",
    "onKeyDown",
    "onKeyUp",
    "gotoAndPlay",
    "gotoAndStop",
    "type Function",
    "My App",
    "MainForm",
    "true",
    "false",
    "null",
    "undefined",
    "NaN",
}

_AS2_DANGEROUS_CALLS = {
    "attachMovie",
    "attachSound",
    "loadSound",
    "loadMovie",
    "loadMovieNum",
    "gotoAndPlay",
    "gotoAndStop",
    "exec",
    "loadFile",
    "saveFile",
    "getLocal",
    "fscommand",
    "getURL",
    "setParams",
    "setTitle",
    "createEmptyMovieClip",
    "duplicateMovieClip",
    "removeMovieClip",
    "addEventListener",
    "removeEventListener",
    "getChildByName",
    "registerClass",
    "loadVariables",
    "create",
}


@dataclass
class _SwfSymbols:
    export_names: set[str] = field(default_factory=set)
    frame_labels: set[str] = field(default_factory=set)
    var_names: set[str] = field(default_factory=set)


def _has_cjk(text: str) -> bool:
    for ch in text:
        cp = ord(ch)
        if 0x2E80 <= cp <= 0x9FFF or 0xF900 <= cp <= 0xFAFF or 0xFF00 <= cp <= 0xFFEF:
            return True
    return False


def _matches_export_asset(text: str, export_names: set[str]) -> bool:
    if not export_names:
        return False
    if text in export_names:
        return True
    stripped = text.strip()
    if stripped in export_names:
        return True
    if len(text) < 3:
        return False
    for en in export_names:
        if en.startswith(text):
            rem = en[len(text) :]
            if rem and _EXPORT_SUFFIX_RE.match(rem):
                return True
        if stripped != text and len(stripped) >= 3 and en.startswith(stripped):
            rem = en[len(stripped) :]
            if rem and _EXPORT_SUFFIX_RE.match(rem):
                return True
    return False


def _is_flash_translatable(
    text: str,
    *,
    pure_data: bool = False,
    symbols: _SwfSymbols | None = None,
) -> bool:
    s = text.strip()
    if not s or len(s) < 2 or len(s) > 2000:
        return False
    if s.startswith(
        (
            "_root",
            "_parent",
            "_level",
            "flash.",
            "fl.",
            "mx.",
            "com.",
            "org.",
            "http://",
            "https://",
            "file://",
            "mdm.",
        )
    ):
        return False
    if text in _FLASH_SYSTEM_DENY or s in _FLASH_SYSTEM_DENY:
        return False
    if _ASSET_EXT_RE.search(text):
        return False
    if "_" in s and not _has_cjk(s):
        return False
    if symbols is not None:
        if text in symbols.frame_labels or s in symbols.frame_labels:
            return False
        if text in symbols.var_names or s in symbols.var_names:
            return False
        if _matches_export_asset(text, symbols.export_names):
            return False
    if s in EN_MENU_TERMS or s in JP_MENU_TERMS:
        return True
    if _has_cjk(s):
        return True
    if not any("A" <= ch <= "Z" or "a" <= ch <= "z" for ch in s):
        return False
    if is_unity_translatable(s):
        return True
    if not pure_data:
        return False

    # 已通过 AS2 字节码抽象栈确认：从未作为变量/属性/方法/枚举比较/资源/成就 ID 使用。
    # 放宽对短物品名、属性提示、层名、塔罗牌等显示文本的识别，同时挡住纯小写内部词元。
    tokens = s.split()
    if len(tokens) >= 2:
        # 至少有一个词含 2 个及以上字母（或常见短冠词+实词 / 符号+实词，如 "A Pony", "+2 hearts", "50% off", "9 lives"）
        if any(sum(1 for c in tok if c.isalpha()) >= 2 for tok in tokens):
            # 排除全大写且像内部代码常量的短双词以外的情况（如 "WAKE UP", "IV Bag", "HP Up" 均放行）
            return True
        return False

    # 单词项：排除带尾部空格且无句内空格的命令前缀（如 "FlashAchievements "）
    if text != s and text.endswith(" ") and len(s) >= 8 and any(c.isupper() for c in s[1:]):
        return False
    # 单词项放行：
    # 1) 带 ! 或 ? 结尾的短叹词/效果（如 "MEAT!", "RAGE!", "Yuck!", "Boom!", "kamikaze!", "1up!", "Cursed?"）
    if s.endswith(("!", "?")) and len(s) >= 3:
        return True
    # 2) 首字母大写的名词/专名/带连字符名称（如 "Brimstone", "Polyphemus", "Cat-o-nine-tails", "Robo-Baby", "Xray-Vision", "D20", "PHD"）
    if s[0].isupper() and len(s) >= 3:
        # 拒绝典型小驼峰以外的全大写内部代号（如 "BOX"），保留常见短缩写如 "PHD" / "D20" 或含小写字母的名词
        if any(c.islower() for c in s):
            # 拒绝明显内部驼峰标识符（中间多次大小写切换且无连字符，如 "getBytesLoaded"）
            internal_uppers = sum(1 for c in s[1:] if c.isupper())
            if "-" not in s and internal_uppers >= 2:
                return False
            return True
        if any(c.isdigit() for c in s) and len(s) <= 6:  # 如 "D20"
            return True
    return False


# ============================================================================
# MDM Zinc 加密流与容器定位（PE Overlay 14 09 13 49 49 13 09 14）
# ============================================================================


def mdm_zinc_xor(data: bytes, key_base: int) -> bytes:
    """MDM Zinc 线性步进 XOR：`out[i] = data[i] ^ ((key_base + 0x21 * i) & 0xFF)`。

    利用周期 256 与 64 KB 块大整数异或加速，40+ MB SWF 仅需几十毫秒。
    """
    n = len(data)
    if n == 0:
        return b""
    cycle = bytes((key_base + MDM_ZINC_XOR_STEP * i) & 0xFF for i in range(256))
    block_size = 65536  # 256 * 256，确保每块起始相位恒为 0
    key_block = cycle * (block_size // 256)
    out = bytearray(n)
    mv = memoryview(data)
    for off in range(0, n, block_size):
        chunk = mv[off : off + block_size]
        clen = len(chunk)
        k_slice = key_block if clen == block_size else key_block[:clen]
        xored = int.from_bytes(chunk, "little") ^ int.from_bytes(k_slice, "little")
        out[off : off + clen] = xored.to_bytes(clen, "little")
    return bytes(out)


def _is_plausible_swf_header(hdr16: bytes, packed_len: int) -> bool:
    if len(hdr16) < 12:
        return False
    sig = hdr16[:3]
    if sig not in (b"FWS", b"CWS", b"ZWS"):
        return False
    ver = hdr16[3]
    if not (4 <= ver <= 50):
        return False
    ulen = struct.unpack_from("<I", hdr16, 4)[0]
    if not (16 <= ulen <= 512_000_000):
        return False
    if sig == b"FWS":
        return ulen == packed_len
    if sig == b"CWS":
        cmf, flg = hdr16[8], hdr16[9]
        return (cmf & 0x0F) == 8 and (cmf >> 4) <= 7 and ((cmf << 8) | flg) % 31 == 0
    if sig == b"ZWS":
        if packed_len < 17:
            return False
        comp_len = struct.unpack_from("<I", hdr16, 8)[0]
        return comp_len == packed_len - 17
    return False


def _pe_overlay_offset_bytes(blob: bytes) -> int | None:
    if len(blob) < 0x40 or blob[:2] != b"MZ":
        return None
    e_lfanew = struct.unpack_from("<I", blob, 0x3C)[0]
    if e_lfanew + 24 > len(blob) or blob[e_lfanew : e_lfanew + 4] != b"PE\x00\x00":
        return None
    n_sec = struct.unpack_from("<H", blob, e_lfanew + 6)[0]
    opt_sz = struct.unpack_from("<H", blob, e_lfanew + 20)[0]
    sec_off = e_lfanew + 24 + opt_sz
    if n_sec == 0 or sec_off + n_sec * 40 > len(blob):
        return None
    pe_end = 0
    for i in range(n_sec):
        rsize, rptr = struct.unpack_from("<II", blob, sec_off + i * 40 + 16)
        if rsize > 0:
            pe_end = max(pe_end, rptr + rsize)
    if pe_end <= 0 or pe_end >= len(blob):
        return None
    return pe_end


def _pe_overlay_offset_file(path: Path) -> tuple[int, int] | None:
    try:
        file_size = path.stat().st_size
        if file_size < 0x80:
            return None
        with path.open("rb") as fh:
            dos = fh.read(0x40)
            if len(dos) < 0x40 or dos[:2] != b"MZ":
                return None
            e_lfanew = struct.unpack_from("<I", dos, 0x3C)[0]
            if e_lfanew + 24 > file_size:
                return None
            fh.seek(e_lfanew)
            pe_hdr = fh.read(24)
            if len(pe_hdr) < 24 or pe_hdr[:4] != b"PE\x00\x00":
                return None
            n_sec = struct.unpack_from("<H", pe_hdr, 6)[0]
            opt_sz = struct.unpack_from("<H", pe_hdr, 20)[0]
            sec_off = e_lfanew + 24 + opt_sz
            if n_sec == 0 or sec_off + n_sec * 40 > file_size:
                return None
            fh.seek(sec_off)
            sec_tbl = fh.read(n_sec * 40)
    except OSError:
        return None
    pe_end = 0
    for i in range(n_sec):
        rsize, rptr = struct.unpack_from("<II", sec_tbl, i * 40 + 16)
        if rsize > 0:
            pe_end = max(pe_end, rptr + rsize)
    if pe_end <= 0 or pe_end >= file_size:
        return None
    return pe_end, file_size


def _scan_zinc_overlay_head(head: bytes, pe_end: int, file_size: int) -> tuple[int, int] | None:
    if len(head) < 32 or head[:8] != MDM_ZINC_OVERLAY_MAGIC:
        return None
    limit = min(len(head) - 16, 4096)
    for off in range(0x10, limit):
        plen = struct.unpack_from("<I", head, off)[0]
        if plen < 16 or pe_end + off + 4 + plen > file_size:
            continue
        key_base = (plen + MDM_ZINC_SWF_XOR_BASE) & 0xFF
        dec_hdr = mdm_zinc_xor(head[off + 4 : off + 20], key_base)
        if _is_plausible_swf_header(dec_hdr, plen):
            return pe_end + off, plen
    return None


def locate_mdm_zinc_swf(exe_blob: bytes) -> tuple[int, int] | None:
    """在内存 EXE 字节流中定位 MDM Zinc 内嵌 SWF，返回 `(len_field_offset, swf_size)`。"""
    pe_end = _pe_overlay_offset_bytes(exe_blob)
    if pe_end is None:
        return None
    return _scan_zinc_overlay_head(exe_blob[pe_end : pe_end + 4096], pe_end, len(exe_blob))


def locate_mdm_zinc_swf_file(path: Path) -> tuple[int, int] | None:
    """流式定位磁盘 EXE 中的 MDM Zinc 内嵌 SWF（不读整个 EXE）。"""
    info = _pe_overlay_offset_file(path)
    if info is None:
        return None
    pe_end, file_size = info
    try:
        with path.open("rb") as fh:
            fh.seek(pe_end)
            head = fh.read(4096)
    except OSError:
        return None
    return _scan_zinc_overlay_head(head, pe_end, file_size)


# ============================================================================
# SWF 解压/重压缩与 Tag 读写（FWS / CWS / ZWS）
# ============================================================================


def unpack_swf(blob: bytes) -> tuple[bytes, int, bytes]:
    """解开 `FWS`、`CWS` 或 `ZWS` `.swf`，返回 `(orig_magic, version, uncompressed_full_swf)`。"""
    if len(blob) < 12 or blob[:3] not in (b"FWS", b"CWS", b"ZWS"):
        raise ValueError("不是合法的 Flash SWF 文件（缺少 FWS/CWS/ZWS 头）")
    magic = blob[:3]
    version = blob[3]
    if magic == b"CWS":
        body = zlib.decompress(blob[8:])
    elif magic == b"ZWS":
        if len(blob) < 17:
            raise ValueError("ZWS SWF 头不完整")
        uncomp_total = struct.unpack_from("<I", blob, 4)[0]
        if uncomp_total < 8:
            raise ValueError("ZWS SWF 解压长度非法")
        props = blob[12:17]
        raw_stream = blob[17:]
        try:
            body = lzma.decompress(
                props + struct.pack("<Q", uncomp_total - 8) + raw_stream,
                format=lzma.FORMAT_ALONE,
            )
        except lzma.LZMAError:
            body = lzma.decompress(
                props + (b"\xff" * 8) + raw_stream,
                format=lzma.FORMAT_ALONE,
            )
    else:
        body = blob[8:]
    full = b"FWS" + bytes([version]) + struct.pack("<I", 8 + len(body)) + body
    return magic, version, full


def pack_swf(magic: bytes, version: int, uncompressed_full: bytes) -> bytes:
    """将修改后的未压缩 SWF 按原格式（`FWS`/`CWS`/`ZWS`）重新封装并更新 `file_length`。"""
    body = uncompressed_full[8:]
    total_len = 8 + len(body)
    if magic == b"CWS":
        return b"CWS" + bytes([version]) + struct.pack("<I", total_len) + zlib.compress(body, level=6)
    if magic == b"ZWS":
        comp = lzma.compress(body, format=lzma.FORMAT_ALONE)
        props = comp[:5]
        raw_stream = comp[13:]
        return (
            b"ZWS"
            + bytes([version])
            + struct.pack("<II", total_len, len(raw_stream))
            + props
            + raw_stream
        )
    return b"FWS" + bytes([version]) + struct.pack("<I", total_len) + body


def _swf_tag_stream_offset(uncompressed_swf: bytes) -> int:
    """跳过 8 字节文件头 + RECT 位域 + 4 字节帧率/帧数，返回第一个 SWF Tag 的字节偏移。"""
    nbits = uncompressed_swf[8] >> 3
    rect_bytes = (5 + nbits * 4 + 7) // 8
    return 8 + rect_bytes + 4


def _iter_tag_stream_raw(buf: bytes, start_pos: int):
    """遍历 SWF Tag 流，产出 `(tag_index, tag_type, tag_body_bytes, raw_tag_bytes, is_long)`。"""
    pos = start_pos
    n = len(buf)
    idx = 0
    while pos + 2 <= n:
        tag_start = pos
        code_len = struct.unpack_from("<H", buf, pos)[0]
        pos += 2
        tag_type = code_len >> 6
        tag_len = code_len & 0x3F
        is_long = tag_len == 0x3F
        if is_long:
            if pos + 4 > n:
                break
            tag_len = struct.unpack_from("<I", buf, pos)[0]
            pos += 4
        if pos + tag_len > n:
            break
        body = buf[pos : pos + tag_len]
        pos += tag_len
        yield idx, tag_type, body, buf[tag_start:pos], is_long
        idx += 1
        if tag_type == 0:  # End tag
            break


def _iter_tag_stream(buf: bytes, start_pos: int):
    """遍历 SWF Tag 流（顶层或 `DefineSprite` 内部），产出 `(tag_index, tag_type, tag_body_bytes)`。"""
    for idx, tag_type, body, _raw, _is_long in _iter_tag_stream_raw(buf, start_pos):
        yield idx, tag_type, body


def _iter_swf_tags(uncompressed_swf: bytes):
    """遍历 SWF 顶层 Tag，产出 `(tag_index, tag_type, tag_body_bytes)`。"""
    yield from _iter_tag_stream(uncompressed_swf, _swf_tag_stream_offset(uncompressed_swf))


def _encode_swf_tag(tag_type: int, body: bytes, *, force_long: bool = False) -> bytes:
    length = len(body)
    if not force_long and length < 0x3F and tag_type not in (12, 39, 59, 72, 82):
        return struct.pack("<H", (tag_type << 6) | length) + body
    return struct.pack("<HI", (tag_type << 6) | 0x3F, length) + body


# ============================================================================
# SWF 符号表与中文字体兜底（DefineFont2/3 + DefineFontName + DefineEditText）
# ============================================================================


def _decode_swf_rect(buf: bytes, pos: int) -> tuple[int, int, int, int, int]:
    """解码 SWF 位紧凑 `RECT`，返回 `(xmin, xmax, ymin, ymax, end_pos)`。"""
    if pos >= len(buf):
        raise ValueError("SWF RECT 越界")
    nb = buf[pos] >> 3
    total_bits = 5 + nb * 4
    total_bytes = (total_bits + 7) // 8
    end_pos = pos + total_bytes
    if end_pos > len(buf):
        raise ValueError("SWF RECT 数据不完整")
    if nb == 0:
        return 0, 0, 0, 0, end_pos
    val = int.from_bytes(buf[pos:end_pos], "big") >> (total_bytes * 8 - total_bits)
    mask = (1 << nb) - 1
    sign_bit = 1 << (nb - 1)
    coords: list[int] = []
    for shift in (3 * nb, 2 * nb, nb, 0):
        u = (val >> shift) & mask
        if u & sign_bit:
            u -= 1 << nb
        coords.append(u)
    return coords[0], coords[1], coords[2], coords[3], end_pos


def _encode_swf_rect(xmin: int, xmax: int, ymin: int, ymax: int) -> bytes:
    """将 `(xmin, xmax, ymin, ymax)` 编码为位紧凑 SWF `RECT`。"""
    if xmin == 0 and xmax == 0 and ymin == 0 and ymax == 0:
        return b"\x00"
    nb = max(((v if v >= 0 else -v - 1).bit_length() + 1) for v in (xmin, xmax, ymin, ymax))
    if nb > 31:
        raise ValueError("SWF RECT 坐标超出 31 位有符号范围")
    mask = (1 << nb) - 1
    val = nb
    for v in (xmin, xmax, ymin, ymax):
        val = (val << nb) | (v & mask)
    total_bits = 5 + nb * 4
    total_bytes = (total_bits + 7) // 8
    val <<= total_bytes * 8 - total_bits
    return val.to_bytes(total_bytes, "big")


def _parse_define_edit_text_layout(body: bytes) -> dict | None:
    """解析 `DefineEditText` (Tag 37) 结构，返回字段偏移与关键属性。"""
    if len(body) < 6:
        return None
    char_id = struct.unpack_from("<H", body, 0)[0]
    try:
        xmin, xmax, ymin, ymax, rect_end = _decode_swf_rect(body, 2)
    except ValueError:
        return None
    flags_pos = rect_end
    if flags_pos + 2 > len(body):
        return None
    f1, f2 = body[flags_pos], body[flags_pos + 1]
    has_text = bool(f1 & 0x80)
    has_color = bool(f1 & 0x04)
    has_maxlen = bool(f1 & 0x02)
    has_font = bool(f1 & 0x01)
    has_font_class = bool(f2 & 0x80)
    has_layout = bool(f2 & 0x20)
    is_html = bool(f2 & 0x02)
    use_outlines = bool(f2 & 0x01)

    p = flags_pos + 2
    font_id = None
    font_id_pos = None
    if has_font:
        if p + 2 > len(body):
            return None
        font_id_pos = p
        font_id = struct.unpack_from("<H", body, p)[0]
        p += 2
    if has_font_class:
        nul = body.find(b"\x00", p)
        if nul < 0:
            return None
        p = nul + 1
    font_height = None
    font_height_pos = None
    if has_font:
        if p + 2 > len(body):
            return None
        font_height_pos = p
        font_height = struct.unpack_from("<H", body, p)[0]
        p += 2
    if has_color:
        p += 4
    if has_maxlen:
        p += 2
    if has_layout:
        p += 9
    if p >= len(body):
        return None
    nul = body.find(b"\x00", p)
    if nul < 0:
        return None
    var_name = body[p:nul].decode("utf-8", errors="replace")
    p = nul + 1
    init_text_start = None
    init_text_end = None
    init_text = ""
    if has_text and p < len(body):
        nul2 = body.find(b"\x00", p)
        if nul2 >= 0:
            init_text_start = p
            init_text_end = nul2
            init_text = body[p:nul2].decode("utf-8", errors="replace")
    return {
        "char_id": char_id,
        "rect": (xmin, xmax, ymin, ymax),
        "rect_end": rect_end,
        "flags_pos": flags_pos,
        "f1": f1,
        "f2": f2,
        "has_text": has_text,
        "has_font": has_font,
        "has_font_class": has_font_class,
        "font_id": font_id,
        "font_id_pos": font_id_pos,
        "font_height": font_height,
        "font_height_pos": font_height_pos,
        "is_html": is_html,
        "use_outlines": use_outlines,
        "var_name": var_name,
        "init_text_start": init_text_start,
        "init_text_end": init_text_end,
        "init_text": init_text,
    }


_CHARACTER_DEFINING_TAGS = frozenset({
    2, 6, 7, 10, 11, 14, 20, 21, 22,
    32, 33, 34, 35, 36, 37, 39, 46, 48, 60,
    75, 83, 84, 87, 90, 91,
})


def _parse_define_font23_info(body: bytes, tag_type: int = 75) -> tuple[int, str, bool, int, float] | None:
    """解析 `DefineFont2` (48) / `DefineFont3` (75)，返回 `(font_id, font_name, has_cjk, num_glyphs, line_em)`。"""
    if len(body) < 8:
        return None
    font_id, flags, _lang, nlen = struct.unpack_from("<HBBB", body, 0)
    if 5 + nlen + 2 > len(body):
        return None
    font_name = body[5 : 5 + nlen].rstrip(b"\x00").decode("utf-8", errors="replace")
    p = 5 + nlen
    num_glyphs = struct.unpack_from("<H", body, p)[0]
    p += 2
    wide_off = bool(flags & 0x08)
    wide_codes = bool(flags & 0x04)
    has_layout = bool(flags & 0x80)
    has_cjk = False
    line_em = 1.0
    if num_glyphs > 0:
        off_sz = 4 if wide_off else 2
        ct_ptr_pos = p + num_glyphs * off_sz
        if ct_ptr_pos + off_sz <= len(body):
            ct_rel = struct.unpack_from("<I" if wide_off else "<H", body, ct_ptr_pos)[0]
            ct_pos = p + ct_rel
            code_sz = 2 if wide_codes else 1
            after_ct = ct_pos + num_glyphs * code_sz
            if wide_codes and after_ct <= len(body):
                for gi in range(num_glyphs):
                    code = struct.unpack_from("<H", body, ct_pos + gi * 2)[0]
                    if 0x4E00 <= code <= 0x9FFF:
                        has_cjk = True
                        break
            if has_layout and after_ct + 6 <= len(body):
                ascent, descent, _leading = struct.unpack_from("<hhh", body, after_ct)
                em_sq = 20480.0 if tag_type == 75 else 1024.0
                if ascent > 0 and ascent + max(0, descent) > 0:
                    line_em = max(0.70, min(1.25, (ascent + max(0, descent)) / em_sq))
    return font_id, font_name, has_cjk, num_glyphs, line_em


def _build_device_font_body(font_id: int, name: str) -> bytes:
    """构造零字形 `DefineFont2` (Tag 48) 设备字体定义体。"""
    enc = name.encode("utf-8") + b"\x00"
    return struct.pack("<HBBB", font_id, 0x04, 0, len(enc)) + enc + struct.pack("<H", 0)


def _max_character_id(tags: list[tuple[int, int, bytes, bytes | None, bool]]) -> int:
    max_id = 0
    for _idx, tt, body, _raw, _is_long in tags:
        if tt in _CHARACTER_DEFINING_TAGS and len(body) >= 2:
            cid = struct.unpack_from("<H", body, 0)[0]
            if cid > max_id:
                max_id = cid
    return max_id


def _patch_define_edit_text_cjk(
    body: bytes,
    latin_fonts: dict[int, tuple[str, float]] | dict[int, str],
    device_font_id: int,
    cjk_font: str = _FLASH_CJK_FONT_NAME,
) -> tuple[bytes, bool]:
    """将西文嵌入字体 `DefineEditText` 切为独立设备字体 (`UseOutlines=0`) 并对齐字号/竖向排版余量，返回 `(新字节, 是否修改)`。"""
    info = _parse_define_edit_text_layout(body)
    if info is None or not info["use_outlines"]:
        return body, False
    if info["has_font_class"] and not info["has_font"]:
        return body, False
    fid = info["font_id"]
    if info["has_font"] and fid not in latin_fonts:
        return body, False

    old_fname = ""
    line_em = 1.0
    if fid is not None and fid in latin_fonts:
        f_val = latin_fonts[fid]
        if isinstance(f_val, tuple):
            old_fname, line_em = f_val
        else:
            old_fname = f_val

    scale = max(0.80, min(1.0, line_em)) if line_em < 0.96 else 1.0

    rect_end = info["rect_end"]
    rest = bytearray(body[rect_end:])
    rest[1] &= ~0x01  # 清除 UseOutlines

    if info["has_font"] and info["font_id_pos"] is not None:
        struct.pack_into("<H", rest, info["font_id_pos"] - rect_end, device_font_id)

    new_fh = info["font_height"]
    if info["has_font"] and info["font_height_pos"] is not None and new_fh:
        if scale < 1.0:
            new_fh = max(120, int(round(new_fh * scale)))
            struct.pack_into("<H", rest, info["font_height_pos"] - rect_end, new_fh)

    if (
        info["is_html"]
        and info["init_text_start"] is not None
        and info["init_text_end"] is not None
        and info["init_text"]
    ):
        def _rep_face(m: re.Match[str]) -> str:
            cur = m.group(2)
            if not old_fname or cur.lower() == old_fname.lower():
                return f"{m.group(1)}{cjk_font}{m.group(3)}"
            return m.group(0)

        new_html = _HTML_FONT_FACE_RE.sub(_rep_face, info["init_text"])
        if scale < 1.0:
            def _rep_size(m: re.Match[str]) -> str:
                scaled = max(6, int(round(float(m.group(2)) * scale)))
                return f"{m.group(1)}{scaled}{m.group(3)}"

            new_html = _HTML_FONT_SIZE_RE.sub(_rep_size, new_html)
        if new_html != info["init_text"]:
            s_i = info["init_text_start"] - rect_end
            e_i = info["init_text_end"] - rect_end
            rest[s_i:e_i] = new_html.encode("utf-8")

    xmin, xmax, ymin, ymax = info["rect"]
    if new_fh is not None and (ymax - ymin) < new_fh + 120:
        pad = (new_fh + 120) - (ymax - ymin)
        top_pad = min(pad // 2, 40)
        ymin -= top_pad
        ymax += pad - top_pad
        new_rect = _encode_swf_rect(xmin, xmax, ymin, ymax)
        return body[:2] + new_rect + bytes(rest), True

    return body[:rect_end] + bytes(rest), True


def _collect_swf_symbols(uncompressed_swf: bytes) -> _SwfSymbols:
    """收集 SWF 全文件的导出资源名、帧标签与动态文本框变量名，供安全过滤使用。"""
    sym = _SwfSymbols()
    for _idx, tt, body in _iter_swf_tags(uncompressed_swf):
        if tt in (56, 76) and len(body) >= 2:  # ExportAssets / SymbolClass
            cnt = struct.unpack_from("<H", body, 0)[0]
            p = 2
            for _ in range(cnt):
                if p + 2 > len(body):
                    break
                p += 2
                nul = body.find(b"\x00", p)
                if nul < 0:
                    break
                sym.export_names.add(body[p:nul].decode("utf-8", errors="replace"))
                p = nul + 1
        elif tt == 43:  # FrameLabel
            nul = body.find(b"\x00")
            if nul > 0:
                sym.frame_labels.add(body[:nul].decode("utf-8", errors="replace"))
        elif tt == 37:  # DefineEditText
            info = _parse_define_edit_text_layout(body)
            if info and info["var_name"]:
                sym.var_names.add(info["var_name"])
        elif tt == 39 and len(body) >= 4:  # DefineSprite
            for _sidx, stt, sbody in _iter_tag_stream(body, 4):
                if stt == 43:
                    nul = sbody.find(b"\x00")
                    if nul > 0:
                        sym.frame_labels.add(sbody[:nul].decode("utf-8", errors="replace"))
    return sym


# ============================================================================
# AS2 ActionConstantPool (0x88) 字节码用途分析与重建
# ============================================================================


def _read_as2_pool_strings(action_bytes: bytes) -> tuple[int, list[str]] | None:
    if len(action_bytes) < 5 or action_bytes[0] != 0x88:
        return None
    pool_len, count = struct.unpack_from("<HH", action_bytes, 1)
    if 3 + pool_len > len(action_bytes):
        return None
    pos = 5
    end = 3 + pool_len
    pool: list[str] = []
    for _ in range(count):
        nul = action_bytes.find(b"\x00", pos, end)
        if nul < 0:
            break
        raw_s = action_bytes[pos:nul]
        pos = nul + 1
        try:
            text = raw_s.decode("utf-8")
        except UnicodeDecodeError:
            try:
                text = raw_s.decode("cp932")
            except UnicodeDecodeError:
                text = ""
        pool.append(text)
    return end, pool


def _analyze_as2_pool_usage(action_bytes: bytes) -> tuple[list[str], set[int], set[int]]:
    """分析 AS2 字节码对 `ActionConstantPool` 的引用角色，区分代码标识符与纯数据字面量。

    返回 `(pool_strings, code_indices, used_indices)`。
    """
    parsed = _read_as2_pool_strings(action_bytes)
    if parsed is None:
        return [], set(), set()
    end, pool = parsed
    code_idxs: set[int] = set()
    used_idxs: set[int] = set()
    stack: list[tuple[str, object]] = []

    pos = end
    n = len(action_bytes)
    while pos < n:
        code = action_bytes[pos]
        pos += 1
        if code == 0:
            stack.clear()
            continue
        payload = b""
        if code >= 0x80:
            if pos + 2 > n:
                break
            alen = struct.unpack_from("<H", action_bytes, pos)[0]
            pos += 2
            payload = action_bytes[pos : pos + alen]
            pos += alen

        if code == 0x96:  # ActionPush
            q = 0
            plen = len(payload)
            while q < plen:
                t = payload[q]
                q += 1
                if t == 0:
                    nul = payload.find(b"\x00", q)
                    if nul < 0:
                        break
                    stack.append(("str", payload[q:nul].decode("utf-8", errors="replace")))
                    q = nul + 1
                elif t == 1:
                    stack.append(("other", None))
                    q += 4
                elif t in (2, 3):
                    stack.append(("other", None))
                elif t in (4, 5):
                    stack.append(("other", None))
                    q += 1
                elif t == 6:
                    stack.append(("other", None))
                    q += 8
                elif t == 7 and q + 4 <= plen:
                    val = struct.unpack_from("<i", payload, q)[0]
                    stack.append(("int", val))
                    q += 4
                elif t == 8 and q < plen:
                    idx = payload[q]
                    q += 1
                    used_idxs.add(idx)
                    stack.append(("pool", idx))
                elif t == 9 and q + 2 <= plen:
                    idx = struct.unpack_from("<H", payload, q)[0]
                    q += 2
                    used_idxs.add(idx)
                    stack.append(("pool", idx))
                else:
                    break
        elif code in (0x1C, 0x4E, 0x3B, 0x20):  # GetVariable, GetMember, Delete2, SetTarget2
            if stack:
                kind, val = stack.pop()
                if kind == "pool" and isinstance(val, int):
                    code_idxs.add(val)
            if code in (0x1C, 0x4E, 0x3B):
                stack.append(("other", None))
        elif code == 0x3A:  # Delete: [obj, name] -> bool
            if stack:
                kind, val = stack.pop()
                if kind == "pool" and isinstance(val, int):
                    code_idxs.add(val)
            if stack:
                stack.pop()
            stack.append(("other", None))
        elif code == 0x1D:  # SetVariable: [name, value]
            if len(stack) >= 2:
                stack.pop()
                kind, val = stack.pop()
                if kind == "pool" and isinstance(val, int):
                    code_idxs.add(val)
            else:
                stack.clear()
        elif code == 0x4F:  # SetMember: [obj, name, value]
            if len(stack) >= 3:
                stack.pop()
                kind, val = stack.pop()
                stack.pop()
                if kind == "pool" and isinstance(val, int):
                    code_idxs.add(val)
            else:
                stack.clear()
        elif code == 0x42:  # InitArray: [..., elem_n-1, ..., elem_0, count] -> [array]
            if stack and stack[-1][0] == "int" and isinstance(stack[-1][1], int):
                cnt = stack.pop()[1]
                if 0 <= cnt <= len(stack):
                    elems = [stack.pop() for _ in range(cnt)]
                    # 若数组内大量元素含下划线（如成就 API 名表 acnam），整表视作代码键值而非显示文本
                    pool_elems = [
                        (val, pool[val])
                        for k, val in elems
                        if k == "pool" and isinstance(val, int) and 0 <= val < len(pool)
                    ]
                    if len(pool_elems) >= 4:
                        us_cnt = sum(1 for _, txt in pool_elems if "_" in txt)
                        if us_cnt * 5 >= len(pool_elems) * 2:  # >= 40%
                            for idx, _ in pool_elems:
                                code_idxs.add(idx)
                    stack.append(("array", None))
                else:
                    stack.clear()
            else:
                stack.clear()
        elif code == 0x43:  # InitObject: [..., k, v, ..., count] -> [obj]
            if stack and stack[-1][0] == "int" and isinstance(stack[-1][1], int):
                cnt = stack.pop()[1]
                if 0 <= cnt * 2 <= len(stack):
                    for _ in range(cnt):
                        stack.pop()  # value
                        k_kind, k_val = stack.pop()  # key
                        if k_kind == "pool" and isinstance(k_val, int):
                            code_idxs.add(k_val)
                    stack.append(("object", None))
                else:
                    stack.clear()
            else:
                stack.clear()
        elif code in (0x3D, 0x40):  # CallFunction / NewObject: [..., args..., numArgs, name]
            cname = ""
            if stack:
                kind, val = stack.pop()
                if kind == "pool" and isinstance(val, int):
                    code_idxs.add(val)
                    cname = pool[val] if 0 <= val < len(pool) else ""
            if stack and stack[-1][0] == "int" and isinstance(stack[-1][1], int):
                argc = stack.pop()[1]
                if 0 <= argc <= len(stack):
                    args = [stack.pop() for _ in range(argc)]
                    if cname in _AS2_DANGEROUS_CALLS:
                        for ak, av in args:
                            if ak == "pool" and isinstance(av, int):
                                code_idxs.add(av)
                else:
                    stack.clear()
            else:
                stack.clear()
            stack.append(("other", None))
        elif code in (0x52, 0x53):  # CallMethod / NewMethod: [..., args..., numArgs, obj, methodName]
            cname = ""
            if stack:
                kind, val = stack.pop()
                if kind == "pool" and isinstance(val, int):
                    code_idxs.add(val)
                    cname = pool[val] if 0 <= val < len(pool) else ""
            if stack:
                stack.pop()  # obj
            if stack and stack[-1][0] == "int" and isinstance(stack[-1][1], int):
                argc = stack.pop()[1]
                if 0 <= argc <= len(stack):
                    args = [stack.pop() for _ in range(argc)]
                    if cname in _AS2_DANGEROUS_CALLS:
                        for ak, av in args:
                            if ak == "pool" and isinstance(av, int):
                                code_idxs.add(av)
                else:
                    stack.clear()
            else:
                stack.clear()
            stack.append(("other", None))
        elif code in (0x0E, 0x49, 0x66):  # Equals / Equals2 / StrictEquals
            for _ in range(2):
                if stack:
                    kind, val = stack.pop()
                    if kind == "pool" and isinstance(val, int):
                        code_idxs.add(val)
            stack.append(("other", None))
        elif code == 0x9F:  # GotoFrame2
            if stack:
                kind, val = stack.pop()
                if kind == "pool" and isinstance(val, int):
                    code_idxs.add(val)
            stack.clear()
        elif code == 0x17:  # Pop
            if stack:
                stack.pop()
        elif code == 0x4C:  # PushDuplicate
            if stack:
                stack.append(stack[-1])
        elif code == 0x4D:  # StackSwap
            if len(stack) >= 2:
                stack[-1], stack[-2] = stack[-2], stack[-1]
        elif code == 0x87:  # StoreRegister (peeks top)
            pass
        elif code in (0x12, 0x18, 0x44, 0x4A, 0x4B, 0x50, 0x51):  # unary ops (1->1)
            if stack:
                stack.pop()
            stack.append(("other", None))
        elif code in (0x0A, 0x0B, 0x0C, 0x0D, 0x0F, 0x10, 0x11, 0x13, 0x21, 0x22, 0x47, 0x48, 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x67, 0x68):
            # binary ops (2->1)
            if len(stack) >= 2:
                stack.pop()
                stack.pop()
            else:
                stack.clear()
            stack.append(("other", None))
        elif code == 0x23:  # SetProperty (3->0)
            for _ in range(3):
                if stack:
                    stack.pop()
        elif code in (0x99, 0x9D, 0x3E, 0x8C, 0x9B, 0x8E):
            # 分支/函数边界清空抽象栈（注意不跳过函数体，继续分析内部字节码）
            stack.clear()
        else:
            stack.clear()

    return pool, code_idxs, used_idxs


def _extract_as2_pool(action_bytes: bytes, symbols: _SwfSymbols | None = None) -> list[tuple[int, str]]:
    """在 AS1/AS2 ActionRecord 流 `ActionConstantPool` (`0x88`) 中安全抽取可翻译字符串。"""
    pool, code_idxs, used_idxs = _analyze_as2_pool_usage(action_bytes)
    if not pool:
        return []
    has_bytecode = bool(used_idxs)
    out: list[tuple[int, str]] = []
    for s_idx, text in enumerate(pool):
        if has_bytecode:
            if s_idx not in used_idxs or s_idx in code_idxs:
                continue
        if _is_flash_translatable(text, pure_data=has_bytecode, symbols=symbols):
            out.append((s_idx, text))
    return out


def _rebuild_as2_pool(
    action_bytes: bytes,
    replacements: dict[str, str],
    loc_prefix: str,
) -> tuple[bytes, int, bool]:
    """重建 AS2 `ActionConstantPool`，返回 `(new_action_bytes, applied_count, has_cjk_written)`。"""
    if len(action_bytes) < 5 or action_bytes[0] != 0x88:
        return action_bytes, 0, False
    pool_len, count = struct.unpack_from("<HH", action_bytes, 1)
    if 3 + pool_len > len(action_bytes):
        return action_bytes, 0, False
    pos = 5
    end = 3 + pool_len
    new_pool_body = bytearray(struct.pack("<H", count))
    applied = 0
    wrote_cjk = False

    for s_idx in range(count):
        nul = action_bytes.find(b"\x00", pos, end)
        if nul < 0:
            return action_bytes, 0, False
        raw_s = action_bytes[pos:nul]
        pos = nul + 1
        try:
            src_text = raw_s.decode("utf-8")
        except UnicodeDecodeError:
            src_text = raw_s.decode("cp932", errors="replace")

        # 精确 locator 优先；仅当未命中精确定位时才允许按原文查表（兼容旧调用方传 {english: zh}）
        tr = replacements.get(f"{loc_prefix}:{s_idx}")
        if tr is None:
            tr = replacements.get(src_text)
        if tr and tr.strip() and tr != src_text:
            raw_s = tr.encode("utf-8")
            applied += 1
            if _has_cjk(tr):
                wrote_cjk = True
        new_pool_body.extend(raw_s + b"\x00")

    if applied == 0 or len(new_pool_body) > 65535:
        return action_bytes, 0, False
    rebuilt_pool = b"\x88" + struct.pack("<H", len(new_pool_body)) + bytes(new_pool_body)
    return rebuilt_pool + action_bytes[end:], applied, wrote_cjk


# ============================================================================
# AS3 AVM2 DoABC string_info 解析与重建
# ============================================================================


def _read_u30(buf: bytes, pos: int) -> tuple[int, int]:
    result = 0
    shift = 0
    for _ in range(5):
        b = buf[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if (b & 0x80) == 0:
            break
        shift += 7
    return result, pos


def _write_u30(val: int) -> bytes:
    out = bytearray()
    while True:
        b = val & 0x7F
        val >>= 7
        if val > 0:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def _locate_abc_string_pool(abc: bytes) -> tuple[int, int, list[bytes]]:
    """定位 AVM2 `abcFile` 中 `string_count` 的起止偏移与所有原始 UTF-8 字符串项。"""
    if len(abc) < 10:
        raise ValueError("abcFile 过短")
    minor, major = struct.unpack_from("<HH", abc, 0)
    if major != 46:
        raise ValueError(f"不支持的 AVM2 版本: {major}.{minor}")
    pos = 4
    int_count, pos = _read_u30(abc, pos)
    for _ in range(max(0, int_count - 1)):
        _, pos = _read_u30(abc, pos)
    uint_count, pos = _read_u30(abc, pos)
    for _ in range(max(0, uint_count - 1)):
        _, pos = _read_u30(abc, pos)
    double_count, pos = _read_u30(abc, pos)
    pos += max(0, double_count - 1) * 8

    str_start = pos
    str_count, pos = _read_u30(abc, pos)
    strings: list[bytes] = []
    for _ in range(max(0, str_count - 1)):
        s_len, pos = _read_u30(abc, pos)
        if pos + s_len > len(abc):
            raise ValueError("AVM2 string_info 越界")
        strings.append(abc[pos : pos + s_len])
        pos += s_len
    return str_start, pos, strings


def _extract_as3_abc(
    tag_type: int,
    tag_body: bytes,
    symbols: _SwfSymbols | None = None,
) -> list[tuple[int, str]]:
    if tag_type == 82:  # DoABC: uint32 flags + C-string name + abcFile
        nul = tag_body.find(b"\x00", 4)
        if nul < 0:
            return []
        abc = tag_body[nul + 1 :]
    else:
        abc = tag_body
    try:
        _s_start, _s_end, raw_strings = _locate_abc_string_pool(abc)
    except Exception:
        return []
    out: list[tuple[int, str]] = []
    for idx, raw_s in enumerate(raw_strings, start=1):
        try:
            text = raw_s.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if _is_flash_translatable(text, symbols=symbols):
            out.append((idx, text))
    return out


def _rebuild_as3_abc(
    tag_type: int,
    tag_body: bytes,
    replacements: dict[str, str],
    tag_idx: int,
) -> tuple[bytes, int, bool]:
    if tag_type == 82:
        nul = tag_body.find(b"\x00", 4)
        if nul < 0:
            return tag_body, 0, False
        prefix = tag_body[: nul + 1]
        abc = tag_body[nul + 1 :]
    else:
        prefix = b""
        abc = tag_body

    try:
        s_start, s_end, raw_strings = _locate_abc_string_pool(abc)
    except Exception:
        return tag_body, 0, False

    new_str_pool = bytearray(_write_u30(len(raw_strings) + 1 if raw_strings else 0))
    applied = 0
    wrote_cjk = False
    for idx, raw_s in enumerate(raw_strings, start=1):
        try:
            src_text = raw_s.decode("utf-8")
        except UnicodeDecodeError:
            src_text = ""
        tr = replacements.get(f"AS3:{tag_idx}:{idx}")
        if tr is None and src_text:
            tr = replacements.get(src_text)
        if tr and tr.strip() and tr != src_text:
            raw_s = tr.encode("utf-8")
            applied += 1
            if _has_cjk(tr):
                wrote_cjk = True
        new_str_pool.extend(_write_u30(len(raw_s)))
        new_str_pool.extend(raw_s)

    if applied == 0:
        return tag_body, 0, False
    return prefix + abc[:s_start] + bytes(new_str_pool) + abc[s_end:], applied, wrote_cjk


# ============================================================================
# SWF 顶层抽取与无损重建（含 DefineSprite 递归与 CJK 设备字体自动兜底）
# ============================================================================


def extract_swf_strings(swf_blob: bytes) -> list[tuple[str, str]]:
    """从 `.swf` 字节流抽取所有安全可翻 AS2 / AS3 字符串常量（含 `DefineSprite` 嵌套），返回 `[(locator, text)]`。"""
    _magic, _ver, uncomp = unpack_swf(swf_blob)
    symbols = _collect_swf_symbols(uncomp)
    out: list[tuple[str, str]] = []
    for tag_idx, tag_type, body in _iter_swf_tags(uncomp):
        if tag_type == 12:  # DoAction
            for s_idx, text in _extract_as2_pool(body, symbols=symbols):
                out.append((f"AS2:{tag_idx}:{s_idx}", text))
        elif tag_type == 59 and len(body) > 2:  # DoInitAction (前 2 字节为 SpriteID)
            for s_idx, text in _extract_as2_pool(body[2:], symbols=symbols):
                out.append((f"AS2:{tag_idx}:{s_idx}", text))
        elif tag_type == 39 and len(body) >= 4:  # DefineSprite (SpriteID + FrameCount + subtags)
            for sub_idx, stt, sbody in _iter_tag_stream(body, 4):
                if stt == 12:
                    for s_idx, text in _extract_as2_pool(sbody, symbols=symbols):
                        out.append((f"AS2S:{tag_idx}:{sub_idx}:{s_idx}", text))
        elif tag_type in (72, 82):  # DoABCDefine / DoABC
            for s_idx, text in _extract_as3_abc(tag_type, body, symbols=symbols):
                out.append((f"AS3:{tag_idx}:{s_idx}", text))
    return out


def _rebuild_swf_with_stats(
    swf_blob: bytes,
    replacements: dict[str, str],
) -> tuple[bytes, int, int]:
    """写回 `.swf` 并自动处理中文字体兜底，返回 `(new_swf_blob, applied_count, patched_edit_fields)`。

    未修改的 Tag 原样逐字节透传，不改写原始短/长头格式，规避 Flash Player 对特定资源 Tag 头的历史怪癖。
    """
    magic, ver, uncomp = unpack_swf(swf_blob)
    tag_start = _swf_tag_stream_offset(uncomp)
    header_part = uncomp[:tag_start]
    tags = list(_iter_tag_stream_raw(uncomp, tag_start))

    # 扫描缺少中文字形的嵌入字体（DefineFont2 / DefineFont3，跳过零字形设备字体）
    latin_fonts: dict[int, tuple[str, float]] = {}
    for _idx, tt, body, _raw, _is_long in tags:
        if tt in (48, 75):
            finfo = _parse_define_font23_info(body, tt)
            if finfo is not None:
                fid, fname, has_cjk, num_glyphs, line_em = finfo
                if num_glyphs > 0 and not has_cjk:
                    latin_fonts[fid] = (fname, line_em)

    # (tag_idx, tag_type, body, raw_or_None_if_modified, is_long)
    rebuilt_tags: list[tuple[int, int, bytes, bytes | None, bool]] = []
    total_applied = 0
    wrote_cjk = False

    for tag_idx, tag_type, body, raw, is_long in tags:
        changed = False
        if tag_type == 12:
            new_body, c, cjk = _rebuild_as2_pool(body, replacements, f"AS2:{tag_idx}")
            if c > 0:
                body = new_body
                changed = True
                total_applied += c
                wrote_cjk = wrote_cjk or cjk
        elif tag_type == 59 and len(body) > 2:
            new_act, c, cjk = _rebuild_as2_pool(body[2:], replacements, f"AS2:{tag_idx}")
            if c > 0:
                body = body[:2] + new_act
                changed = True
                total_applied += c
                wrote_cjk = wrote_cjk or cjk
        elif tag_type == 39 and len(body) >= 4:
            sub_tags_buf = bytearray()
            spr_changed = False
            for sub_idx, stt, sbody, sraw, sis_long in _iter_tag_stream_raw(body, 4):
                if stt == 12:
                    new_sbody, c, cjk = _rebuild_as2_pool(
                        sbody,
                        replacements,
                        f"AS2S:{tag_idx}:{sub_idx}",
                    )
                    if c > 0:
                        sub_tags_buf.extend(_encode_swf_tag(stt, new_sbody, force_long=sis_long))
                        spr_changed = True
                        total_applied += c
                        wrote_cjk = wrote_cjk or cjk
                        continue
                sub_tags_buf.extend(sraw)
            if spr_changed:
                body = body[:4] + bytes(sub_tags_buf)
                changed = True
        elif tag_type in (72, 82):
            new_body, c, cjk = _rebuild_as3_abc(tag_type, body, replacements, tag_idx)
            if c > 0:
                body = new_body
                changed = True
                total_applied += c
                wrote_cjk = wrote_cjk or cjk
        rebuilt_tags.append((tag_idx, tag_type, body, None if changed else raw, is_long))

    if total_applied == 0:
        return swf_blob, 0, 0

    # 若回写含中文，新增独立零字形设备字体（DefineFont2）并切换绑定西文嵌入字体的动态文本框（避免占位数字如楼层框漏切）
    patched_edit_fields = 0
    if wrote_cjk and latin_fonts:
        device_id = _max_character_id(rebuilt_tags) + 1
        if device_id <= 65535:
            pass1: list[tuple[int, int, bytes, bytes | None, bool]] = []
            first_patched_idx: int | None = None
            for tag_idx, tag_type, body, raw, is_long in rebuilt_tags:
                if tag_type == 37:
                    new_body, patched = _patch_define_edit_text_cjk(
                        body, latin_fonts, device_id, _FLASH_CJK_FONT_NAME
                    )
                    if patched:
                        body = new_body
                        raw = None
                        if first_patched_idx is None:
                            first_patched_idx = len(pass1)
                        patched_edit_fields += 1
                pass1.append((tag_idx, tag_type, body, raw, is_long))

            if patched_edit_fields > 0 and first_patched_idx is not None:
                dev_font_tag = (-1, 48, _build_device_font_body(device_id, _FLASH_CJK_FONT_NAME), None, False)
                pass1.insert(first_patched_idx, dev_font_tag)
            rebuilt_tags = pass1

    out_tags = bytearray()
    for _tag_idx, tag_type, body, raw, is_long in rebuilt_tags:
        if raw is not None:
            out_tags.extend(raw)
        else:
            out_tags.extend(_encode_swf_tag(tag_type, body, force_long=is_long))

    return pack_swf(magic, ver, header_part + bytes(out_tags)), total_applied, patched_edit_fields


def rebuild_swf_strings(swf_blob: bytes, replacements: dict[str, str]) -> tuple[bytes, int]:
    """将 `{locator_or_src: translated}` 写回 `.swf`，支持任意长度的 UTF-8 中文并自动重封装。"""
    new_swf, applied, _ = _rebuild_swf_with_stats(swf_blob, replacements)
    return new_swf, applied


# ============================================================================
# Flash Projector 定位（流式 & 内存）
# ============================================================================


def locate_projector_swf(exe_blob: bytes) -> tuple[int, int] | None:
    """检查 EXE 尾部是否带有 Flash Projector 的 `0xFA123456` + `uint32 swf_size` 封尾。"""
    if len(exe_blob) < 32:
        return None
    magic, swf_size = struct.unpack_from("<II", exe_blob, len(exe_blob) - 8)
    if magic != FLASH_PROJECTOR_FOOTER_MAGIC:
        return None
    start = len(exe_blob) - 8 - swf_size
    if start < 0 or exe_blob[start : start + 3] not in (b"FWS", b"CWS", b"ZWS"):
        return None
    return start, swf_size


def locate_projector_swf_file(path: Path) -> tuple[int, int] | None:
    """流式检查磁盘 EXE 尾部是否为标准 Flash Projector（只读 8+3 字节）。"""
    try:
        size = path.stat().st_size
        if size < 32:
            return None
        with path.open("rb") as fh:
            fh.seek(size - 8)
            tail = fh.read(8)
            if len(tail) != 8:
                return None
            magic, swf_size = struct.unpack_from("<II", tail, 0)
            if magic != FLASH_PROJECTOR_FOOTER_MAGIC:
                return None
            start = size - 8 - swf_size
            if start < 0 or swf_size < 12:
                return None
            fh.seek(start)
            sig = fh.read(3)
            if sig not in (b"FWS", b"CWS", b"ZWS"):
                return None
            return start, swf_size
    except OSError:
        return None


def _read_swf_from_target(path: Path, mode: str) -> bytes | None:
    if mode == "swf":
        return path.read_bytes()
    if mode == "projector":
        span = locate_projector_swf_file(path)
        if span is None:
            return None
        with path.open("rb") as fh:
            fh.seek(span[0])
            return fh.read(span[1])
    if mode == "zinc":
        span = locate_mdm_zinc_swf_file(path)
        if span is None:
            return None
        len_off, plen = span
        with path.open("rb") as fh:
            fh.seek(len_off + 4)
            enc = fh.read(plen)
        if len(enc) != plen:
            return None
        return mdm_zinc_xor(enc, (plen + MDM_ZINC_SWF_XOR_BASE) & 0xFF)
    return None


def _inspect_swf_integrity(swf_blob: bytes) -> tuple[bool, dict]:
    """结构校验 SWF：验证解压、Tag 链正常终止、统计 CJK 译文数与未切设备字体的动态文本框。"""
    magic, ver, uncomp = unpack_swf(swf_blob)
    reached_end = False
    tag_count = 0
    latin_fonts: set[int] = set()
    edit_outline_latin = 0
    edit_device_count = 0
    cjk_pool_strings = 0
    total_pool_strings = 0

    for _idx, tt, body in _iter_swf_tags(uncomp):
        tag_count += 1
        if tt == 0:
            reached_end = True
            break
        if tt in (48, 75):
            finfo = _parse_define_font23_info(body, tt)
            if finfo is not None:
                fid, _fname, has_cjk, num_glyphs, _line_em = finfo
                if num_glyphs > 0 and not has_cjk:
                    latin_fonts.add(fid)
        elif tt == 37:
            einfo = _parse_define_edit_text_layout(body)
            if einfo is not None:
                if (
                    einfo["use_outlines"]
                    and not (einfo["has_font_class"] and not einfo["has_font"])
                    and (not einfo["has_font"] or einfo["font_id"] in latin_fonts)
                ):
                    edit_outline_latin += 1
                elif not einfo["use_outlines"]:
                    edit_device_count += 1
        elif tt == 12:
            parsed = _read_as2_pool_strings(body)
            if parsed is not None:
                total_pool_strings += len(parsed[1])
                cjk_pool_strings += sum(1 for s in parsed[1] if _has_cjk(s))
        elif tt == 59 and len(body) > 2:
            parsed = _read_as2_pool_strings(body[2:])
            if parsed is not None:
                total_pool_strings += len(parsed[1])
                cjk_pool_strings += sum(1 for s in parsed[1] if _has_cjk(s))
        elif tt == 39 and len(body) >= 4:
            sub_end = False
            for _sidx, stt, sbody in _iter_tag_stream(body, 4):
                if stt == 0:
                    sub_end = True
                    break
                if stt == 12:
                    parsed = _read_as2_pool_strings(sbody)
                    if parsed is not None:
                        total_pool_strings += len(parsed[1])
                        cjk_pool_strings += sum(1 for s in parsed[1] if _has_cjk(s))
            if not sub_end:
                return False, {"reason": "DefineSprite 内部缺少 End Tag"}
        elif tt in (72, 82):
            for _sidx, txt in _extract_as3_abc(tt, body):
                total_pool_strings += 1
                if _has_cjk(txt):
                    cjk_pool_strings += 1

    return reached_end, {
        "magic": magic.decode("ascii"),
        "version": ver,
        "uncompressed_size": len(uncomp),
        "tag_count": tag_count,
        "cjk_strings": cjk_pool_strings,
        "total_pool_strings": total_pool_strings,
        "edit_outline_latin": edit_outline_latin,
        "edit_device_count": edit_device_count,
    }


class FlashAdapter(Adapter):
    """Adobe / Macromedia Flash (`.swf`、Projector `.exe`、MDM Zinc `.exe`) 游戏适配器。"""

    name = "flash"
    priority = 16

    def _find_targets(self, root: Path, *, include_cn: bool = False) -> list[tuple[Path, str]]:
        """返回 `[(文件路径, 'swf' | 'projector' | 'zinc')]`。"""
        root = Path(root)
        candidates = (
            [root]
            if root.is_file()
            else ([p for p in sorted(root.glob("*")) if p.is_file()] if root.is_dir() else [])
        )
        targets: list[tuple[Path, str]] = []
        for p in candidates:
            if not include_cn and ".cn" in p.stem.lower():
                continue
            suf = p.suffix.lower()
            if suf == ".swf":
                try:
                    with p.open("rb") as fh:
                        sig = fh.read(3)
                except OSError:
                    continue
                if sig in (b"FWS", b"CWS", b"ZWS"):
                    targets.append((p, "swf"))
            elif suf == ".exe":
                if locate_projector_swf_file(p) is not None:
                    targets.append((p, "projector"))
                elif locate_mdm_zinc_swf_file(p) is not None:
                    targets.append((p, "zinc"))
        return targets

    def probe(self, root: Path) -> ProbeReport:
        root = Path(root).resolve()
        targets = self._find_targets(root)
        if not targets:
            return ProbeReport(
                engine=self.name,
                root=root,
                notes=["未找到 .swf、Flash Projector 或 MDM Zinc 封装 .exe"],
            )

        entries = self.collect(root)
        modes = {k for _, k in targets}
        if "zinc" in modes:
            container = "mdm-zinc-exe"
        elif "projector" in modes:
            container = "projector-exe"
        else:
            container = "swf"

        if not entries:
            return ProbeReport(
                engine="Adobe / Macromedia Flash",
                root=root,
                readable=False,
                writable=False,
                container=container,
                notes=["检测到 Flash 游戏，但未在 AS2 ActionConstantPool 或 AS3 DoABC 中检出可翻译文本"],
            )

        notes = [
            f"从 {len(targets)} 个 Flash 文件中安全抽出 {len(entries)} 条 AS2/AS3 显示文本（已过滤代码标识符、帧标签与音效资源名）。",
        ]
        if "zinc" in modes:
            notes.append(
                "识别为 MDM Zinc 封装 EXE：回写时自动重建 SWF、按新长度重算 XOR 密钥流并保留全部附带 DLL/启动图。"
            )
        else:
            notes.append(
                "回写直接重建 SWF 字节码字符串常量池（支持任意长度 UTF-8 中文，自动重压缩并重算 Projector 0xFA123456 封尾）。"
            )
        notes.append(
            f"若回写含中文，自动新增零字形设备字体（{_FLASH_CJK_FONT_NAME}）并将绑定西文嵌入字体的动态文本框切为设备字体、对齐字号与框高余量，同时保留原嵌入字体与静态 DefineText 不变。"
        )

        return ProbeReport(
            engine="Adobe / Macromedia Flash (AS2 / AS3)",
            root=root,
            readable=True,
            writable=True,
            verifiable=True,
            unit_count=len(entries),
            container=container,
            text_format="SWF ActionConstantPool / AVM2 DoABC",
            unicode_engine=True,
            in_place=False,
            notes=notes,
        )

    def collect(self, root: Path) -> list[Entry]:
        root = Path(root).resolve()
        base = root.parent if root.is_file() else root
        entries: list[Entry] = []

        for path, mode in self._find_targets(root):
            rel = path.relative_to(base).as_posix()
            try:
                swf_blob = _read_swf_from_target(path, mode)
                if not swf_blob:
                    continue
                extracted = extract_swf_strings(swf_blob)
            except Exception:
                continue

            for loc, text in extracted:
                entries.append(
                    Entry(
                        modid=path.stem,
                        key=f"{rel}#{loc}",
                        english=text,
                        source="game",
                        kind="swf",
                        rel_path=rel,
                        json_pointer=loc,
                    )
                )
        return entries

    def apply(self, root: Path, translations: dict[str, str], out: Path | None = None) -> ApplyReport:
        root = Path(root).resolve()
        base = root.parent if root.is_file() else root
        targets = self._find_targets(root)
        entries = self.collect(root)
        report = ApplyReport()
        if not entries or not targets:
            report.notes.append("未找到可回写的 Flash 文本单元")
            return report

        by_file: dict[str, list[Entry]] = {}
        for e in entries:
            by_file.setdefault(e.rel_path, []).append(e)

        undo = UndoLog.open(base, engine=self.name)
        for path, mode in targets:
            rel = path.relative_to(base).as_posix()
            file_entries = by_file.get(rel, [])
            if not file_entries:
                continue
            # 仅按精确 json_pointer 映射，绝不按原文盲替换，避免同词在代码标识符槽位被误改
            swf_map: dict[str, str] = {}
            for e in file_entries:
                tr = translations.get(e.key) or translations.get(e.english)
                if tr and tr.strip():
                    swf_map[e.json_pointer] = tr
                else:
                    report.missed += 1
            if not swf_map:
                continue

            if mode == "projector":
                blob = path.read_bytes()
                span = locate_projector_swf(blob)
                if span is None:
                    continue
                swf_blob = blob[span[0] : span[0] + span[1]]
                new_swf, count, font_patched = _rebuild_swf_with_stats(swf_blob, swf_map)
                if count == 0:
                    continue
                out_blob = (
                    blob[: span[0]]
                    + new_swf
                    + struct.pack("<II", FLASH_PROJECTOR_FOOTER_MAGIC, len(new_swf))
                )
            elif mode == "zinc":
                blob = path.read_bytes()
                span = locate_mdm_zinc_swf(blob)
                if span is None:
                    continue
                len_off, old_plen = span
                swf_blob = mdm_zinc_xor(
                    blob[len_off + 4 : len_off + 4 + old_plen],
                    (old_plen + MDM_ZINC_SWF_XOR_BASE) & 0xFF,
                )
                new_swf, count, font_patched = _rebuild_swf_with_stats(swf_blob, swf_map)
                if count == 0:
                    continue
                enc_new = mdm_zinc_xor(new_swf, (len(new_swf) + MDM_ZINC_SWF_XOR_BASE) & 0xFF)
                out_blob = (
                    blob[:len_off]
                    + struct.pack("<I", len(new_swf))
                    + enc_new
                    + blob[len_off + 4 + old_plen :]
                )
            else:
                blob = path.read_bytes()
                new_swf, count, font_patched = _rebuild_swf_with_stats(blob, swf_map)
                if count == 0:
                    continue
                out_blob = new_swf

            default_out = path.with_name(f"{path.stem}.cn{path.suffix}")
            if out is not None:
                out_path = Path(out)
                target_out = unique_output(out_path / default_out.name if out_path.is_dir() else out_path)
            else:
                target_out = unique_output(default_out)
            target_out.write_bytes(out_blob)
            undo.did_copy(target_out)
            report.applied += count
            report.out_path = target_out
            extra = f"；已为 {font_patched} 个文字文本框新增中文字体（{_FLASH_CJK_FONT_NAME}）" if font_patched else ""
            if mode == "zinc":
                report.notes.append(
                    f"已生成 MDM Zinc Flash 汉化副本：{target_out.name}（{count} 条{extra}）。可直接运行该副本，或备份原 {path.name} 后替换。"
                )
            else:
                report.notes.append(f"已生成 Flash 汉化副本：{target_out.name}（{count} 条{extra}）。")

        if report.applied > 0:
            report.undo_path = undo.finish()
        report.in_place = False
        return report

    def verify(self, root: Path) -> VerifyReport:
        """结构校验生成的 Flash 汉化副本（或目标文件）：验证容器解包、SWF 解压、Tag 链完整性与中文字体兜底。"""
        root = Path(root).resolve()
        all_targets = self._find_targets(root, include_cn=True)
        cn_targets = [(p, m) for p, m in all_targets if ".cn" in p.stem.lower()]
        check_targets = cn_targets or all_targets
        if not check_targets:
            return VerifyReport(
                ok=False,
                ran=False,
                notes=["未找到可校验的 .swf / Flash Projector / MDM Zinc 文件"],
            )

        evidence: list[str] = []
        notes: list[str] = []
        all_ok = True
        for path, mode in check_targets:
            try:
                swf_blob = _read_swf_from_target(path, mode)
                if not swf_blob:
                    all_ok = False
                    notes.append(f"{path.name}（{mode}）：无法定位内嵌 SWF")
                    continue
                ok, info = _inspect_swf_integrity(swf_blob)
            except Exception as exc:
                all_ok = False
                notes.append(f"{path.name}（{mode}）：SWF 解析失败（{exc}）")
                continue

            if not ok:
                all_ok = False
                notes.append(f"{path.name}（{mode}）：SWF Tag 链异常（{info.get('reason', '未遇到 End Tag')}）")
                continue

            evidence.append(
                f"{path.name} [{mode}/{info['magic']} v{info['version']}]: "
                f"{info['tag_count']} tags, uncomp={info['uncompressed_size']}B, "
                f"CJK={info['cjk_strings']}/{info['total_pool_strings']}, "
                f"edit_device={info['edit_device_count']}, edit_latin_outline={info['edit_outline_latin']}"
            )
            if info["cjk_strings"] > 0 and info["edit_outline_latin"] > 0:
                notes.append(
                    f"警告：{path.name} 含有中文译文，但仍有 {info['edit_outline_latin']} 个动态文本框启用了西文嵌入字形"
                )

        return VerifyReport(ok=all_ok, ran=True, evidence=evidence, notes=notes)
