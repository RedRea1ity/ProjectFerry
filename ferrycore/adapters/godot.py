"""Godot Engine 3.x / 4.x 适配器（.pck / Embed PCK .exe + .translation / .tscn）。

Godot 是近年来 Steam 与 itch.io 独立游戏增长最快的开源主流引擎（MIT 许可证）。
它的数据装法主要有三种：

1. **标准 `.pck` 归档或 Embed PCK `.exe`（魔数 `GDPC`）**：
   - Godot 3.x 用 Pack Format v1，Godot 4.x 用 Pack Format v2（含 `pack_flags`、`file_base` 与单文件 `flags`）。
   - Embed PCK 将整个 `GDPC` 包拼在 `.exe` 末尾，尾部附 12 字节 `<Q4s`（`pck_size + "GDPC"`）。
   - 本适配器流式解析并重建 v1 / v2 `.pck` 与 Embed PCK `.exe`（自动重算 64 位偏移、
     `file_base` 与 16 字节 MD5 摘要，保留 PE 前缀与 12 字节尾部签名；若检测到
     `pack_flags & 1` 目录加密，则在 `probe` 阶段如实告知不可静态改写）。
2. **官方多语种二进制语言包（`.translation` / `OptimizedTranslation`）**：
   - 导出后的 Godot 商业项目常将文本打包进 `RSRC` 格式的 `OptimizedTranslation`（可能经
     Smaz 短字符串压缩）。本适配器原生解压并按索引无损写回未压缩 UTF-8 中文（保持哈希表与桶结构不变）。
3. **散装或未编译场景（`.tscn`）**：
   - 扫描 `.tscn` 场景里的 UI 与对话属性（`text = "..."` / `title = "..."` / `tooltip_text = "..."` / `dialog_text = "..."`）。
"""

from __future__ import annotations

import hashlib
import io
import os
import re
import shutil
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from ..models import Entry
from .base import Adapter, ApplyReport, ProbeReport
from .undo import UNDO_NAME, UndoLog

GDPC_MAGIC = b"GDPC"
RSRC_MAGIC = b"RSRC"

_VARIANT_NIL = 1
_VARIANT_BOOL = 2
_VARIANT_INT = 3
_VARIANT_FLOAT = 4
_VARIANT_STRING = 5
_VARIANT_PACKED_BYTE_ARRAY = 31
_VARIANT_PACKED_INT32_ARRAY = 32
_VARIANT_INT64 = 40
_VARIANT_DOUBLE = 41
_VARIANT_STRING_NAME = 45

# antirez Smaz 254 项逆向码表（与 Godot thirdparty/misc/smaz.c 逐项一致）
_SMAZ_RCB: tuple[str, ...] = (
    " ", "the", "e", "t", "a", "of", "o", "and", "i", "n", "s", "e ", "r", " th",
    " t", "in", "he", "th", "h", "he ", "to", "\r\n", "l", "s ", "d", " a", "an",
    "er", "c", " o", "d ", "on", " of", "re", "of ", "t ", ", ", "is", "u", "at",
    "   ", "n ", "or", "which", "f", "m", "as", "it", "that", "\n", "was", "en",
    "  ", " w", "es", " an", " i", "\r", "f ", "g", "p", "nd", " s", "nd ", "ed ",
    "w", "ed", "http://", "for", "te", "ing", "y ", "The", " c", "ti", "r ", "his",
    "st", " in", "ar", "nt", ",", " to", "y", "ng", " h", "with", "le", "al", "to ",
    "b", "ou", "be", "were", " b", "se", "o ", "ent", "ha", "ng ", "their", '"',
    "hi", "from", " f", "in ", "de", "ion", "me", "v", ".", "ve", "all", "re ",
    "ri", "ro", "is ", "co", "f t", "are", "ea", ". ", "her", " m", "er ", " p",
    "es ", "by", "they", "di", "ra", "ic", "not", "s, ", "d t", "at ", "ce", "la",
    "h ", "ne", "as ", "tio", "on ", "n t", "io", "we", " a ", "om", ", a", "s o",
    "ur", "li", "ll", "ch", "had", "this", "e t", "g ", "e\r\n", " wh", "ere",
    " co", "e o", "a ", "us", " d", "ss", "\n\r\n", "\r\n\r", '="', " be", " e",
    "s a", "ma", "one", "t t", "or ", "but", "el", "so", "l ", "e s", "s,", "no",
    "ter", " wa", "iv", "ho", "e a", " r", "hat", "s t", "ns", "ch ", "wh", "tr",
    "ut", "/", "have", "ly ", "ta", " ha", " on", "tha", "-", " l", "ati", "en ",
    "pe", " re", "there", "ass", "si", " fo", "wa", "ec", "our", "who", "its", "z",
    "fo", "rs", ">", "ot", "un", "<", "im", "th ", "nc", "ate", "><", "ver", "ad",
    " we", "ly", "ee", " n", "id", " cl", "ac", "il", "</", "rt", " wi", "div",
    "e, ", " it", "whi", " ma", "ge", "x", "e c", "men", ".com",
)
_SMAZ_RCB_BYTES: tuple[bytes, ...] = tuple(s.encode("latin-1") for s in _SMAZ_RCB)

# .tscn 场景节点里真正给玩家看的文本属性名
_TSCN_PROP_RE = re.compile(
    r'^(?P<head>\s*(?:text|title|dialog_text|placeholder_text|tooltip_text|label|caption)\s*=\s*")'
    r'(?P<body>(?:\\.|[^"\\])*)'
    r'(?P<tail>"\s*)$'
)
# Gettext .po 简单行对
_PO_MSGID_RE = re.compile(r'^\s*msgid\s+"(?P<text>(?:\\.|[^"\\])*)"\s*$')
_PO_MSGSTR_RE = re.compile(r'^(?P<head>\s*msgstr\s+")(?P<body>(?:\\.|[^"\\])*)(?P<tail>"\s*)$')

_TRANSLATION_LOCALE_RE = re.compile(
    r"^(?P<base>.+)\.(?P<locale>[A-Za-z]{2,3}(?:[_-][A-Za-z0-9]{2,4})?)\.translation$",
    re.IGNORECASE,
)

_CJK_OR_WORD_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]|[A-Za-z]{2,}")
_RES_PATH_RE = re.compile(r"^(?:res://|user://|[A-Za-z0-9_./\\-]+\.(?:png|tres|tscn|gd|ogg|wav|ttf|otf|shader))$", re.I)


@dataclass
class PckEntry:
    path: str
    offset: int
    size: int
    md5: bytes
    flags: int = 0


@dataclass
class PckArchive:
    version: int
    engine_version: tuple[int, int, int]
    pack_flags: int
    file_base: int
    entries: list[PckEntry]
    pck_offset: int = 0
    is_embedded: bool = False

    @property
    def encrypted(self) -> bool:
        return bool(self.pack_flags & 1) or any(e.flags & 1 for e in self.entries)


@dataclass
class OptimizedTranslationEntry:
    index: int
    key_hash: int
    str_offset: int
    comp_size: int
    uncomp_size: int
    raw_bytes: bytes
    text: str
    has_nul: bool = False


@dataclass
class OptimizedTranslationData:
    endian: str
    locale: str
    hash_table: list[int]
    bucket_table: list[int]
    bucket_span: tuple[int, int]
    strings_span: tuple[int, int]
    importmd_ofs_pos: int
    importmd_ofs: int
    entries: list[OptimizedTranslationEntry]


def smaz_decompress(data: bytes) -> bytes:
    """解压 antirez Smaz 短字符串编码字节。"""
    out = bytearray()
    i = 0
    n = len(data)
    while i < n:
        code = data[i]
        if code == 254:
            if i + 1 >= n:
                raise ValueError("Smaz 数据截断（254 单字节）")
            out.append(data[i + 1])
            i += 2
        elif code == 255:
            if i + 1 >= n:
                raise ValueError("Smaz 数据截断（255 字符串长度）")
            run_len = data[i + 1] + 1
            if i + 2 + run_len > n:
                raise ValueError("Smaz 数据截断（255 字符串内容）")
            out.extend(data[i + 2 : i + 2 + run_len])
            i += 2 + run_len
        else:
            out.extend(_SMAZ_RCB_BYTES[code])
            i += 1
    return bytes(out)


def _locate_embedded_pck_stream(fh: BinaryIO, fsize: int) -> tuple[int, int] | None:
    if fsize < 100:
        return None
    fh.seek(fsize - 12)
    tail = fh.read(12)
    if len(tail) != 12:
        return None
    pck_size, tail_magic = struct.unpack("<Q4s", tail)
    if tail_magic != GDPC_MAGIC:
        return None
    pck_off = fsize - 12 - pck_size
    if pck_off <= 0 or pck_off + 88 > fsize - 12:
        return None
    fh.seek(pck_off)
    if fh.read(4) != GDPC_MAGIC:
        return None
    return pck_off, pck_size


def locate_embedded_pck(path: Path) -> tuple[int, int] | None:
    """定位嵌在 Godot 可执行文件末尾的 `GDPC` 包，返回 `(pck_offset, pck_size)`。"""
    path = Path(path)
    try:
        with path.open("rb") as fh:
            fh.seek(0, os.SEEK_END)
            fsize = fh.tell()
            return _locate_embedded_pck_stream(fh, fsize)
    except OSError:
        return None


def _parse_pck_stream(fh: BinaryIO, fsize: int) -> PckArchive:
    fh.seek(0)
    head_magic = fh.read(4)
    if head_magic == GDPC_MAGIC:
        pck_off = 0
        is_embedded = False
    else:
        located = _locate_embedded_pck_stream(fh, fsize)
        if located is None:
            raise ValueError("不是 Godot .pck 归档（缺少 GDPC 魔数）")
        pck_off, _pck_size = located
        is_embedded = True

    if fsize - pck_off < 88:
        raise ValueError("不是 Godot .pck 归档（体积过小）")

    fh.seek(pck_off + 4)
    ver_blob = fh.read(16)
    if len(ver_blob) != 16:
        raise ValueError("Godot .pck 版本头截断")
    version, major, minor, patch = struct.unpack("<IIII", ver_blob)
    if version not in (1, 2):
        raise ValueError(f"不支持的 Godot PCK 版本：{version}")

    if version == 1:
        pack_flags = 0
        file_base = 0
        fh.seek(pck_off + 20 + 64)
    else:
        v2_blob = fh.read(12)
        if len(v2_blob) != 12:
            raise ValueError("Godot .pck v2 头截断")
        pack_flags, file_base = struct.unpack("<IQ", v2_blob)
        fh.seek(pck_off + 32 + 64)

    if pack_flags & 1:
        return PckArchive(
            version,
            (major, minor, patch),
            pack_flags,
            file_base,
            [],
            pck_offset=pck_off,
            is_embedded=is_embedded,
        )

    cnt_blob = fh.read(4)
    if len(cnt_blob) != 4:
        raise ValueError("Godot .pck 目录头截断")
    file_count = struct.unpack("<I", cnt_blob)[0]
    entries: list[PckEntry] = []
    # Godot 4 Pack v2：所有条目偏移均相对于 file_base；
    # pack_flags & 2 (PACK_REL_FILEBASE) 只决定 file_base 本身相对 PCK 起点还是文件头。
    data_base = ((pck_off + file_base) if (pack_flags & 2) else file_base) if version == 2 else 0

    tail_size = 16 + 16 + (4 if version == 2 else 0)
    for _ in range(min(file_count, 200000)):
        plen_blob = fh.read(4)
        if len(plen_blob) != 4:
            break
        path_len = struct.unpack("<I", plen_blob)[0]
        if path_len <= 0 or path_len > 65536:
            break
        raw_path = fh.read(path_len)
        meta = fh.read(tail_size)
        if len(raw_path) != path_len or len(meta) != tail_size:
            break
        path = raw_path.rstrip(b"\x00").decode("utf-8", errors="replace")
        ofs, size = struct.unpack_from("<QQ", meta, 0)
        md5 = meta[16:32]
        flags = struct.unpack_from("<I", meta, 32)[0] if version == 2 else 0
        entries.append(
            PckEntry(
                path=path,
                offset=data_base + ofs,
                size=size,
                md5=md5,
                flags=flags,
            )
        )
    return PckArchive(
        version,
        (major, minor, patch),
        pack_flags,
        file_base,
        entries,
        pck_offset=pck_off,
        is_embedded=is_embedded,
    )


def parse_pck(blob: bytes) -> PckArchive:
    """解析 Godot 3 (v1) / Godot 4 (v2) 的 `.pck` 或 Embed PCK 字节流。"""
    return _parse_pck_stream(io.BytesIO(blob), len(blob))


def parse_pck_file(path: Path) -> PckArchive:
    """流式读取 `.pck` 或 Embed PCK `.exe` 的目录索引，避免把上百 MB 包整份读进内存。"""
    path = Path(path)
    with path.open("rb") as fh:
        fh.seek(0, os.SEEK_END)
        fsize = fh.tell()
        return _parse_pck_stream(fh, fsize)


def read_pck_entry(path: Path, entry: PckEntry) -> bytes:
    """按条目绝对偏移从 `.pck` 或 Embed PCK `.exe` 读取单文件字节。"""
    with Path(path).open("rb") as fh:
        fh.seek(entry.offset)
        return fh.read(entry.size)


def _rebuild_pck_stream(
    src_fh: BinaryIO,
    src_size: int,
    dst_fh: BinaryIO,
    replacements: dict[str, bytes],
) -> None:
    arc = _parse_pck_stream(src_fh, src_size)
    if arc.encrypted:
        raise ValueError("该 Godot .pck 已加密，无法静态重打包")

    if arc.pck_offset > 0:
        src_fh.seek(0)
        rem = arc.pck_offset
        while rem > 0:
            chunk = src_fh.read(min(rem, 1024 * 1024))
            if not chunk:
                raise ValueError("Embed PCK 的可执行文件前缀截断")
            dst_fh.write(chunk)
            rem -= len(chunk)

    header_len = (20 + 64 + 4) if arc.version == 1 else (32 + 64 + 4)
    dir_len = 0
    encoded_paths: list[bytes] = []
    for entry in arc.entries:
        raw_p = entry.path.encode("utf-8")
        pad_len = (len(raw_p) + 4) & ~3  # 至少留 1 字节 \0 并按 4 字节对齐
        padded_p = raw_p.ljust(pad_len, b"\x00")
        encoded_paths.append(padded_p)
        dir_len += 4 + len(padded_p) + 16 + 16 + (4 if arc.version == 2 else 0)

    data_start_in_pck = (header_len + dir_len + 15) & ~15
    if arc.version == 2:
        new_file_base = (
            data_start_in_pck
            if (arc.pack_flags & 2)
            else (arc.pck_offset + data_start_in_pck)
        )
    else:
        new_file_base = 0

    head_out = bytearray()
    head_out.extend(GDPC_MAGIC)
    head_out.extend(struct.pack("<IIII", arc.version, *arc.engine_version))
    if arc.version == 2:
        head_out.extend(struct.pack("<IQ", arc.pack_flags, new_file_base))
    head_out.extend(b"\x00" * 64)
    head_out.extend(struct.pack("<I", len(arc.entries)))

    cursor_in_data = 0
    for entry, padded_p in zip(arc.entries, encoded_paths):
        rep = replacements.get(entry.path)
        new_size = len(rep) if rep is not None else entry.size
        md5 = hashlib.md5(rep).digest() if rep is not None else entry.md5
        if arc.version == 2:
            rec_ofs = cursor_in_data
        else:
            rec_ofs = arc.pck_offset + data_start_in_pck + cursor_in_data
        head_out.extend(struct.pack("<I", len(padded_p)))
        head_out.extend(padded_p)
        head_out.extend(struct.pack("<QQ", rec_ofs, new_size))
        head_out.extend(md5)
        if arc.version == 2:
            head_out.extend(struct.pack("<I", entry.flags))
        cursor_in_data += new_size

    if len(head_out) < data_start_in_pck:
        head_out.extend(b"\x00" * (data_start_in_pck - len(head_out)))
    dst_fh.write(head_out)

    for entry in arc.entries:
        rep = replacements.get(entry.path)
        if rep is not None:
            dst_fh.write(rep)
        else:
            src_fh.seek(entry.offset)
            rem = entry.size
            while rem > 0:
                chunk = src_fh.read(min(rem, 1024 * 1024))
                if not chunk:
                    raise ValueError(f"PCK 条目内容截断：{entry.path}")
                dst_fh.write(chunk)
                rem -= len(chunk)

    if arc.is_embedded:
        end_pos = dst_fh.tell()
        pck_total_size = end_pos - arc.pck_offset
        dst_fh.write(struct.pack("<Q4s", pck_total_size, GDPC_MAGIC))


def rebuild_pck(blob: bytes, replacements: dict[str, bytes]) -> bytes:
    """按原格式版本（v1 或 v2，含 Embed PCK）重建 Godot `.pck` 归档。"""
    out = io.BytesIO()
    _rebuild_pck_stream(io.BytesIO(blob), len(blob), out, replacements)
    return out.getvalue()


def rebuild_pck_file(src_path: Path, dst_path: Path, replacements: dict[str, bytes]) -> None:
    """流式重建 `.pck` 或 Embed PCK `.exe` 到 `dst_path`。"""
    src_path = Path(src_path)
    dst_path = Path(dst_path)
    with src_path.open("rb") as sfh, dst_path.open("wb") as dfh:
        sfh.seek(0, os.SEEK_END)
        fsize = sfh.tell()
        _rebuild_pck_stream(sfh, fsize, dfh, replacements)


def parse_optimized_translation(blob: bytes) -> OptimizedTranslationData | None:
    """解析 Godot 二进制 `RSRC` 格式的 `OptimizedTranslation`（`.translation`）。"""
    if len(blob) < 64 or blob[:4] != RSRC_MAGIC:
        return None
    big_endian = struct.unpack_from("<I", blob, 4)[0] != 0
    end = ">" if big_endian else "<"
    use_real64, ver_major, ver_minor, ver_format = struct.unpack_from(f"{end}4I", blob, 8)
    _ = (ver_major, ver_minor)
    pos = 24

    def _read_u32() -> int:
        nonlocal pos
        if pos + 4 > len(blob):
            raise ValueError("RSRC 读取 uint32 越界")
        val = struct.unpack_from(f"{end}I", blob, pos)[0]
        pos += 4
        return val

    def _read_u64() -> int:
        nonlocal pos
        if pos + 8 > len(blob):
            raise ValueError("RSRC 读取 uint64 越界")
        val = struct.unpack_from(f"{end}Q", blob, pos)[0]
        pos += 8
        return val

    def _read_ustr() -> str:
        nonlocal pos
        slen = _read_u32()
        if slen > len(blob) - pos:
            raise ValueError("RSRC 字符串长度越界")
        raw = blob[pos : pos + slen]
        pos += slen
        return raw.rstrip(b"\x00").decode("utf-8", errors="replace")

    try:
        res_type = _read_ustr()
        if res_type != "OptimizedTranslation":
            return None
        importmd_ofs_pos = pos
        importmd_ofs = _read_u64()
        if ver_format >= 4:
            flags = _read_u32()
            _uid = _read_u64()
            if flags & 8:
                _read_ustr()
            pos += 11 * 4
        else:
            pos += 14 * 4

        str_tbl_count = _read_u32()
        string_table = [_read_ustr() for _ in range(str_tbl_count)]

        ext_count = _read_u32()
        for _ in range(ext_count):
            _read_ustr()
            _read_ustr()
            if ver_format >= 4 and (flags & 2):
                _read_u64()

        int_count = _read_u32()
        if int_count <= 0:
            return None
        int_resources: list[tuple[str, int]] = []
        for _ in range(int_count):
            int_resources.append((_read_ustr(), _read_u64()))

        target_ofs = int_resources[0][1]
        pos = target_ofs
        ir_type = _read_ustr()
        if ir_type != "OptimizedTranslation":
            return None
        prop_count = _read_u32()

        locale = ""
        hash_table: list[int] | None = None
        bucket_table: list[int] | None = None
        bucket_span: tuple[int, int] | None = None
        strings_blob: bytes | None = None
        strings_span: tuple[int, int] | None = None

        for _ in range(prop_count):
            name_idx = _read_u32()
            prop_name = string_table[name_idx] if name_idx < len(string_table) else ""
            vtype = _read_u32()

            if vtype == _VARIANT_NIL:
                continue
            if vtype in (_VARIANT_BOOL, _VARIANT_INT):
                _read_u32()
            elif vtype == _VARIANT_FLOAT:
                pos += 8 if use_real64 else 4
            elif vtype == _VARIANT_INT64:
                pos += 8
            elif vtype == _VARIANT_DOUBLE:
                pos += 8
            elif vtype in (_VARIANT_STRING, _VARIANT_STRING_NAME):
                sval = _read_ustr()
                if prop_name == "locale":
                    locale = sval
            elif vtype == _VARIANT_PACKED_BYTE_ARRAY:
                span_start = pos
                blen = _read_u32()
                if pos + blen > len(blob):
                    raise ValueError("RSRC PackedByteArray 越界")
                bval = blob[pos : pos + blen]
                pos += blen
                pad = (4 - (blen % 4)) % 4
                pos += pad
                if prop_name == "strings":
                    strings_blob = bval
                    strings_span = (span_start, pos)
            elif vtype == _VARIANT_PACKED_INT32_ARRAY:
                count = _read_u32()
                byte_len = count * 4
                if pos + byte_len > len(blob):
                    raise ValueError("RSRC PackedInt32Array 越界")
                arr_start = pos
                vals = list(struct.unpack_from(f"{end}{count}i", blob, pos))
                pos += byte_len
                if prop_name == "hash_table":
                    hash_table = vals
                elif prop_name == "bucket_table":
                    bucket_table = vals
                    bucket_span = (arr_start, pos)
            else:
                return None
    except (ValueError, struct.error):
        return None

    if (
        hash_table is None
        or bucket_table is None
        or bucket_span is None
        or strings_blob is None
        or strings_span is None
    ):
        return None

    # 验证 hash_table 非负槽位指向合法桶起点，并按顺序遍历全部桶条目
    bpos = 0
    blen = len(bucket_table)
    bucket_starts: set[int] = set()
    entries: list[OptimizedTranslationEntry] = []
    msg_idx = 0
    while bpos + 2 <= blen:
        bucket_starts.add(bpos)
        b_size = bucket_table[bpos]
        if b_size < 0 or bpos + 2 + b_size * 4 > blen:
            return None
        bpos += 2
        for _ in range(b_size):
            key_hash = bucket_table[bpos] & 0xFFFFFFFF
            str_ofs = bucket_table[bpos + 1] & 0xFFFFFFFF
            comp_sz = bucket_table[bpos + 2] & 0xFFFFFFFF
            uncomp_sz = bucket_table[bpos + 3] & 0xFFFFFFFF
            bpos += 4
            if str_ofs + comp_sz > len(strings_blob):
                return None
            raw_bytes = strings_blob[str_ofs : str_ofs + comp_sz]
            if comp_sz == uncomp_sz:
                raw_text = raw_bytes.decode("utf-8", errors="replace")
            else:
                try:
                    uncomp = smaz_decompress(raw_bytes)
                except ValueError:
                    return None
                if len(uncomp) != uncomp_sz:
                    return None
                raw_text = uncomp.decode("utf-8", errors="replace")
            has_nul = raw_text.endswith("\x00")
            text = raw_text[:-1] if has_nul else raw_text
            entries.append(
                OptimizedTranslationEntry(
                    index=msg_idx,
                    key_hash=key_hash,
                    str_offset=str_ofs,
                    comp_size=comp_sz,
                    uncomp_size=uncomp_sz,
                    raw_bytes=raw_bytes,
                    text=text,
                    has_nul=has_nul,
                )
            )
            msg_idx += 1

    for slot in hash_table:
        if slot >= 0 and slot not in bucket_starts:
            return None

    return OptimizedTranslationData(
        endian=end,
        locale=locale,
        hash_table=hash_table,
        bucket_table=bucket_table,
        bucket_span=bucket_span,
        strings_span=strings_span,
        importmd_ofs_pos=importmd_ofs_pos,
        importmd_ofs=importmd_ofs,
        entries=entries,
    )


def rebuild_optimized_translation(blob: bytes, replacements: dict[int, str]) -> tuple[bytes, int]:
    """按条目序号将 `{index: 译文}` 无损写回 `OptimizedTranslation`（译文写成未压缩 UTF-8）。"""
    parsed = parse_optimized_translation(blob)
    if parsed is None:
        return blob, 0

    end = parsed.endian
    new_bucket = list(parsed.bucket_table)
    new_strings = bytearray()
    applied = 0

    bpos = 0
    blen = len(new_bucket)
    msg_idx = 0
    while bpos + 2 <= blen:
        b_size = new_bucket[bpos]
        bpos += 2
        for _ in range(b_size):
            orig = parsed.entries[msg_idx]
            new_ofs = len(new_strings)
            rep = replacements.get(msg_idx)
            if rep is not None and rep.strip() and rep != orig.text:
                payload = rep.rstrip("\x00").encode("utf-8") + (b"\x00" if orig.has_nul else b"")
                comp_sz = len(payload)
                uncomp_sz = len(payload)
                applied += 1
            else:
                payload = orig.raw_bytes
                comp_sz = orig.comp_size
                uncomp_sz = orig.uncomp_size
            new_strings.extend(payload)
            # 按 uint32 比特模式回写到 signed int32 槽位（长度和不会改 bucket_table 尺寸）
            new_bucket[bpos + 1] = struct.unpack("<i", struct.pack("<I", new_ofs))[0]
            new_bucket[bpos + 2] = struct.unpack("<i", struct.pack("<I", comp_sz))[0]
            new_bucket[bpos + 3] = struct.unpack("<i", struct.pack("<I", uncomp_sz))[0]
            bpos += 4
            msg_idx += 1

    if applied == 0:
        return blob, 0

    out = bytearray(blob)
    bucket_bytes = struct.pack(f"{end}{len(new_bucket)}i", *new_bucket)
    b_start, b_end = parsed.bucket_span
    out[b_start:b_end] = bucket_bytes

    pad = (4 - (len(new_strings) % 4)) % 4
    new_strings_prop = struct.pack(f"{end}I", len(new_strings)) + bytes(new_strings) + (b"\x00" * pad)
    s_start, s_end = parsed.strings_span
    delta = len(new_strings_prop) - (s_end - s_start)
    out[s_start:s_end] = new_strings_prop

    if parsed.importmd_ofs and parsed.importmd_ofs >= s_end:
        struct.pack_into(f"{end}Q", out, parsed.importmd_ofs_pos, parsed.importmd_ofs + delta)

    return bytes(out), applied


def _worth_translating(text: str) -> bool:
    s = text.strip()
    if len(s) < 2 or _RES_PATH_RE.match(s):
        return False
    return bool(_CJK_OR_WORD_RE.search(s))


def _locale_rank(locale: str) -> int:
    low = locale.lower().replace("-", "_")
    if low == "en" or low.startswith("en_"):
        return 0
    if low == "ja" or low.startswith("ja_"):
        return 1
    if not low.startswith("zh"):
        return 2
    return 3


def _select_primary_translations(entries: list[PckEntry]) -> tuple[list[PckEntry], int]:
    """同一组多语种 `.translation` 只选首选源语种（en → ja → 其他），避免多倍重复翻译。"""
    tr_entries = [e for e in entries if e.path.lower().endswith(".translation")]
    if not tr_entries:
        return [], 0

    groups: dict[str, list[tuple[int, str, PckEntry]]] = {}
    for item in tr_entries:
        m = _TRANSLATION_LOCALE_RE.match(item.path)
        if m:
            base = m.group("base").lower()
            loc = m.group("locale")
            groups.setdefault(base, []).append((_locale_rank(loc), item.path.lower(), item))
        else:
            groups.setdefault(item.path.lower(), []).append((2, item.path.lower(), item))

    selected: list[PckEntry] = []
    for base in sorted(groups):
        candidates = sorted(groups[base], key=lambda t: (t[0], t[1]))
        selected.append(candidates[0][2])
    return selected, len(tr_entries)


def parse_tscn_lines(text: str) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    for idx, line in enumerate(text.splitlines(), start=1):
        m = _TSCN_PROP_RE.match(line)
        if not m:
            continue
        val = m.group("body").replace('\\"', '"').replace("\\n", "\n")
        if _worth_translating(val):
            out.append((idx, val))
    return out


def apply_tscn_lines(text: str, mapping: dict[int, str]) -> tuple[str, int]:
    newline = "\r\n" if "\r\n" in text else "\n"
    trailing = text.endswith(("\n", "\r\n"))
    lines = text.splitlines()
    applied = 0
    for idx, new_val in mapping.items():
        if not (1 <= idx <= len(lines)):
            continue
        m = _TSCN_PROP_RE.match(lines[idx - 1])
        if not m:
            continue
        escaped = new_val.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
        lines[idx - 1] = f"{m.group('head')}{escaped}{m.group('tail')}"
        applied += 1
    out = newline.join(lines)
    if trailing:
        out += newline
    return out, applied


class GodotAdapter(Adapter):
    """Godot Engine 3.x / 4.x 适配器。"""

    name = "godot"
    priority = 27

    def __init__(self, include_samples: bool = False) -> None:
        self.include_samples = include_samples

    def _pck_sources(self, root: Path) -> list[Path]:
        root = Path(root)
        if root.is_file():
            suf = root.suffix.lower()
            if suf == ".pck":
                return [root]
            if suf == ".exe" and locate_embedded_pck(root) is not None:
                return [root]
            return []
        if not root.is_dir():
            return []
        pcks = sorted(p for p in root.glob("*.pck") if p.is_file() and not p.stem.lower().endswith(".cn"))
        embedded = sorted(
            p
            for p in root.glob("*.exe")
            if p.is_file() and not p.stem.lower().endswith(".cn") and locate_embedded_pck(p) is not None
        )
        return pcks + embedded

    def _pck_files(self, root: Path) -> list[Path]:
        return self._pck_sources(root)

    def _is_godot_dir(self, root: Path) -> bool:
        root = Path(root)
        if self._pck_sources(root):
            return True
        if not root.is_dir():
            return False
        return (root / "project.godot").is_file() or any(root.rglob("*.tscn"))

    def probe(self, root: Path) -> ProbeReport:
        root = Path(root).resolve()
        if not self._is_godot_dir(root):
            return ProbeReport(engine=self.name, root=root, notes=["未发现 .pck 归档、Embed PCK .exe 或 project.godot / .tscn 场景"])

        sources = self._pck_sources(root)
        arcs: list[PckArchive] = []
        for src in sources:
            try:
                arc = parse_pck_file(src)
            except Exception as exc:
                return ProbeReport(engine="Godot Engine", root=root, notes=[f"解析 {src.name} 失败：{exc}"])
            if arc.encrypted:
                return ProbeReport(
                    engine=f"Godot Engine {arc.engine_version[0]}.{arc.engine_version[1]}",
                    root=root,
                    readable=False,
                    writable=False,
                    container="pck (encrypted)",
                    notes=[f"{src.name} 启用了 Godot 导出密钥加密，无法在不提供 256 位密钥的情况下静态改写"],
                )
            arcs.append(arc)

        entries = self.collect(root)
        ver_label = "Godot Engine"
        if arcs:
            ver_label = f"Godot Engine {arcs[0].engine_version[0]}.{arcs[0].engine_version[1]}"

        has_embedded = any(a.is_embedded for a in arcs)
        container = "exe (embedded pck)" if has_embedded else ("pck" if arcs else "folder")
        has_tr = any(e.kind == "translation" for e in entries)
        has_tscn = any(e.kind != "translation" for e in entries)
        if has_tr and has_tscn:
            text_format = ".translation + .tscn"
        elif has_tr:
            text_format = ".translation"
        else:
            text_format = ".tscn"

        notes = [f"抽出 {len(entries)} 条 Godot 文本单元"]
        total_tr = sum(_select_primary_translations(a.entries)[1] for a in arcs)
        selected_tr = sum(len(_select_primary_translations(a.entries)[0]) for a in arcs)
        if total_tr > selected_tr:
            notes.append(f"检测到 {total_tr} 个多语种 .translation 包，已只选取首选源语种（{selected_tr} 个）避免重复翻译")
        if any(e.path.lower().endswith(".fontdata") for a in arcs for e in a.entries):
            notes.append("包内自带 .fontdata 字体；若该语种缺少汉字字形，实机可能需要补充中文字体")

        return ProbeReport(
            engine=ver_label,
            root=root,
            readable=bool(entries),
            writable=bool(entries),
            unit_count=len(entries),
            container=container,
            text_format=text_format,
            unicode_engine=True,
            in_place=True,
            notes=notes,
        )

    def collect(self, root: Path) -> list[Entry]:
        root = Path(root).resolve()
        base = root.parent if root.is_file() else root
        entries: list[Entry] = []

        for src in self._pck_sources(root):
            try:
                arc = parse_pck_file(src)
            except Exception:
                continue

            selected_trs, _ = _select_primary_translations(arc.entries)
            with src.open("rb") as fh:
                for item in selected_trs:
                    fh.seek(item.offset)
                    raw = fh.read(item.size)
                    parsed_tr = parse_optimized_translation(raw)
                    if parsed_tr is None:
                        continue
                    rel = f"{src.name}::{item.path}"
                    for tr_ent in parsed_tr.entries:
                        if not _worth_translating(tr_ent.text):
                            continue
                        entries.append(
                            Entry(
                                modid=root.name,
                                key=f"{rel}#TR:{tr_ent.index}",
                                english=tr_ent.text,
                                source="game",
                                kind="translation",
                                rel_path=rel,
                                json_pointer=f"TR:{tr_ent.index}",
                            )
                        )

                for item in arc.entries:
                    if not item.path.lower().endswith(".tscn"):
                        continue
                    fh.seek(item.offset)
                    raw = fh.read(item.size)
                    try:
                        text = raw.decode("utf-8")
                    except UnicodeDecodeError:
                        continue
                    rel = f"{src.name}::{item.path}"
                    for line_no, val in parse_tscn_lines(text):
                        entries.append(self.make_entry(root, rel, line_no, val))

        if root.is_dir():
            for path in sorted(root.rglob("*.tscn")):
                if ".ferry-backup" in path.parts:
                    continue
                try:
                    text = path.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    continue
                rel = path.relative_to(base).as_posix()
                for line_no, val in parse_tscn_lines(text):
                    entries.append(self.make_entry(root, rel, line_no, val))
        return entries

    def apply(self, root: Path, translations: dict[str, str], out: Path | None = None) -> ApplyReport:
        root = Path(root).resolve()
        base = root.parent if root.is_file() else root
        report = ApplyReport(in_place=True, out_path=root if root.is_file() else base)
        if out is not None:
            report.notes.append("Godot 适配器采用原地改写（配合撤销备份），未启用 --out 独立副本。")
        undo = UndoLog.open(base, engine=self.name)

        # 1. 处理 .pck / Embed PCK .exe 内嵌资源（.translation 与 .tscn）
        for src in self._pck_sources(root):
            try:
                arc = parse_pck_file(src)
            except Exception:
                continue
            replacements: dict[str, bytes] = {}
            pck_applied = 0
            selected_trs, _ = _select_primary_translations(arc.entries)

            with src.open("rb") as fh:
                for item in selected_trs:
                    fh.seek(item.offset)
                    raw = fh.read(item.size)
                    parsed_tr = parse_optimized_translation(raw)
                    if parsed_tr is None:
                        continue
                    rel = f"{src.name}::{item.path}"
                    prefix = f"{rel}#"
                    idx_map: dict[int, str] = {}
                    for tr_ent in parsed_tr.entries:
                        if not _worth_translating(tr_ent.text):
                            continue
                        tr = translations.get(f"{prefix}TR:{tr_ent.index}") or translations.get(tr_ent.text)
                        if tr and tr.strip():
                            idx_map[tr_ent.index] = tr
                    if not idx_map:
                        continue
                    new_tr_blob, count = rebuild_optimized_translation(raw, idx_map)
                    if count > 0:
                        replacements[item.path] = new_tr_blob
                        pck_applied += count

                for item in arc.entries:
                    if not item.path.lower().endswith(".tscn"):
                        continue
                    rel = f"{src.name}::{item.path}"
                    prefix = f"{rel}#"
                    fh.seek(item.offset)
                    text = fh.read(item.size).decode("utf-8", errors="replace")
                    line_map: dict[int, str] = {}
                    for line_no, val in parse_tscn_lines(text):
                        tr = translations.get(f"{prefix}{line_no}") or translations.get(val)
                        if tr and tr.strip():
                            line_map[line_no] = tr
                    if not line_map:
                        continue
                    new_text, count = apply_tscn_lines(text, line_map)
                    if count > 0:
                        replacements[item.path] = new_text.encode("utf-8")
                        pck_applied += count

            if replacements:
                rel_pck = src.relative_to(base).as_posix()
                undo.will_modify(rel_pck)
                tmp_path = src.with_name(f".{src.name}.ferry.tmp")
                try:
                    rebuild_pck_file(src, tmp_path, replacements)
                    os.replace(tmp_path, src)
                except Exception:
                    if tmp_path.exists():
                        tmp_path.unlink(missing_ok=True)
                    raise
                undo.did_write(rel_pck)
                report.applied += pck_applied

        # 2. 处理散装 .tscn
        if root.is_dir():
            for path in sorted(root.rglob("*.tscn")):
                if ".ferry-backup" in path.parts:
                    continue
                rel = path.relative_to(base).as_posix()
                prefix = f"{rel}#"
                text = path.read_text(encoding="utf-8")
                line_map = {}
                for line_no, val in parse_tscn_lines(text):
                    tr = translations.get(f"{prefix}{line_no}") or translations.get(val)
                    if tr and tr.strip():
                        line_map[line_no] = tr
                if not line_map:
                    continue
                new_text, count = apply_tscn_lines(text, line_map)
                if count > 0:
                    undo.will_modify(rel)
                    path.write_text(new_text, encoding="utf-8")
                    undo.did_write(rel)
                    report.applied += count

        if report.applied > 0:
            report.undo_path = undo.finish()
        else:
            candidate = base / UNDO_NAME
            if candidate.is_file():
                report.undo_path = candidate
        return report
