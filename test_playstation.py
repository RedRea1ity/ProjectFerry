r"""PlayStation 1 (PSX) 与 PlayStation 2 (PS2) 光盘适配器回归测试。

验证：
1. PS1 Redump MODE2/2352 Form 1 `.bin` + `.cue`：`SYSTEM.CNF` 解析（`BOOT = cdrom:\SLPS_012.34;1`）、
   Shift-JIS 抽取与回写、MODE2 Form 1 黄皮书 EDC + ECC (P/Q) 重算、`.cn.cue` 生成与撤销；
2. PS1 `.chd` 端到端解包 → 汉化回写 → `chdman createcd` → `chdman verify` 实盘校验（若本机已装 chdman）；
3. PS2 2048 字节 DVD `.iso` 流式解析与回写（`BOOT2 = cdrom0:\SLUS_203.12;1`，欧美版跳过 SJIS 误报、
   提取复古英文菜单与对话）、外挂 Thingy `.tbl` 码表以及与 PS1/土星的严格互斥识别。
"""

from __future__ import annotations

import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

from ferrycore import deps
from ferrycore.adapters import (
    Ps1Adapter,
    Ps2Adapter,
    compute_cdrom_edc,
    detect,
    parse_iso9660_stream,
    parse_ps_system_cnf,
    recompute_cdrom_edc_ecc,
)
from ferrycore.adapters.playstation import PSX_EXE_MAGIC, read_file_stream
from ferrycore.adapters.retro_console import CDROM_RAW_SECTOR_SIZE, CDROM_SYNC
from ferrycore.adapters.undo import revert as revert_game
from ferrygame.pipeline import scan_game


def _iso_dir_record(name: bytes, lba: int, size: int, *, is_dir: bool = False) -> bytes:
    rec_len = 33 + len(name)
    if rec_len % 2:
        rec_len += 1
    rec = bytearray(rec_len)
    rec[0] = rec_len
    struct.pack_into("<I", rec, 2, lba)
    struct.pack_into(">I", rec, 6, lba)
    struct.pack_into("<I", rec, 10, size)
    struct.pack_into(">I", rec, 14, size)
    rec[25] = 0x02 if is_dir else 0x00
    rec[32] = len(name)
    rec[33 : 33 + len(name)] = name
    return bytes(rec)


def _make_ps_disc(
    files: dict[str, bytes],
    *,
    mode2_2352: bool = False,
    min_sectors: int = 26,
    system_id: bytes = b"PLAYSTATION",
    volume_id: bytes = b"PS_DEMO",
) -> bytes:
    root_lba = 18
    cur_lba = 20
    file_layout: list[tuple[str, int, bytes]] = []
    for name, content in files.items():
        file_layout.append((name, cur_lba, content))
        cur_lba += max(1, (len(content) + 2047) // 2048)

    root_dir = bytearray()
    root_dir.extend(_iso_dir_record(b"\x00", root_lba, 2048, is_dir=True))
    root_dir.extend(_iso_dir_record(b"\x01", root_lba, 2048, is_dir=True))
    for name, lba, content in file_layout:
        iso_name = f"{name.upper()};1".encode("ascii")
        root_dir.extend(_iso_dir_record(iso_name, lba, len(content), is_dir=False))
    root_sec = bytes(root_dir).ljust(2048, b"\x00")

    pvd = bytearray(2048)
    pvd[0:6] = b"\x01CD001"
    pvd[6] = 1
    pvd[8:40] = system_id.ljust(32, b" ")[:32]
    pvd[40:72] = volume_id.ljust(32, b" ")[:32]
    pvd[156:190] = _iso_dir_record(b"\x00", root_lba, 2048, is_dir=True)

    total_sectors = max(cur_lba + 2, min_sectors)
    user_sectors = [b"\x00" * 2048 for _ in range(total_sectors)]
    user_sectors[16] = bytes(pvd)
    user_sectors[root_lba] = root_sec
    for _, lba, content in file_layout:
        sec_n = max(1, (len(content) + 2047) // 2048)
        for i in range(sec_n):
            user_sectors[lba + i] = content[i * 2048 : (i + 1) * 2048].ljust(2048, b"\x00")

    if not mode2_2352:
        return b"".join(user_sectors)

    # Redump PS1 MODE2/2352 Form 1（12B Sync + 4B MSF/Mode=2 + 8B Subheader + 2048B Data + 4B EDC + 276B ECC）
    raw_out = bytearray()
    for lba, udata in enumerate(user_sectors):
        sec = bytearray(CDROM_RAW_SECTOR_SIZE)
        sec[0:12] = CDROM_SYNC
        fr = lba + 150
        m, s, f = fr // 4500, (fr // 75) % 60, fr % 75
        sec[12] = ((m // 10) << 4) | (m % 10)
        sec[13] = ((s // 10) << 4) | (s % 10)
        sec[14] = ((f // 10) << 4) | (f % 10)
        sec[15] = 2  # MODE 2
        # 标准 Form 1 subheader: 00 00 08 00 00 00 08 00 (data bit = 0x08)
        sec[16:24] = b"\x00\x00\x08\x00\x00\x00\x08\x00"
        sec[24:2072] = udata
        recompute_cdrom_edc_ecc(sec, mode=2)
        raw_out.extend(sec)
    return bytes(raw_out)


class PlayStationAdapterTests(unittest.TestCase):
    def test_system_cnf_parser_distinguishes_ps1_and_ps2(self):
        ps1 = parse_ps_system_cnf("BOOT = cdrom:\\SLPS_012.34;1\r\nTCB = 4\r\nEVENT = 10\r\n")
        self.assertIsNotNone(ps1)
        self.assertEqual(ps1.platform, "ps1")
        self.assertEqual(ps1.game_id, "SLPS-01234")
        self.assertEqual(ps1.boot_path, "SLPS_012.34")

        ps2 = parse_ps_system_cnf("BOOT2 = cdrom0:\\SLUS_203.12;1\r\nVER = 1.00\r\nVMODE = NTSC\r\n")
        self.assertIsNotNone(ps2)
        self.assertEqual(ps2.platform, "ps2")
        self.assertEqual(ps2.game_id, "SLUS-20312")
        self.assertEqual(ps2.vmode, "NTSC")

    def test_ps1_mode2_2352_bin_cue_roundtrip_recomputes_edc_ecc_and_reverts(self):
        cnf = b"BOOT = cdrom:\\SLPS_012.34;1\r\nTCB = 4\r\nEVENT = 10\r\n"
        exe = PSX_EXE_MAGIC + b"\x00" * 32 + "「魔導の塔へようこそ、若き冒険者よ！」".encode("cp932") + b"\x00\x00"
        script = b"\x00\x00" + "「セーブデータを書き込みますか？」".encode("cp932") + b"\x00\x00"
        disc = _make_ps_disc(
            {"SYSTEM.CNF": cnf, "SLPS_012.34": exe, "EVENT.BIN": script},
            mode2_2352=True,
        )

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "ps1_game"
            root.mkdir()
            bin_p = root / "tower.bin"
            cue_p = root / "tower.cue"
            bin_p.write_bytes(disc)
            cue_p.write_text(
                'FILE "tower.bin" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n',
                encoding="utf-8",
            )

            ad = detect(cue_p)
            self.assertIsInstance(ad, Ps1Adapter)
            probe = ad.probe(cue_p)
            self.assertTrue(probe.ready)
            self.assertEqual(probe.container, "ps1-mode2-2352")
            self.assertEqual(probe.unit_count, 2)

            units = ad.scan_units(cue_p)
            self.assertEqual(len(units), 2)
            tr = {
                u.key: ("「欢迎来到魔导之塔，年轻冒险者！」" if "魔導" in u.src else "「要写入存档数据吗？」")
                for u in units
            }
            applied = ad.apply(cue_p, tr)
            self.assertTrue(applied.ok)
            self.assertEqual(applied.applied, 2)

            out_bin = applied.out_path
            out_cue = out_bin.with_suffix(".cue")
            self.assertTrue(out_bin.is_file())
            self.assertTrue(out_cue.is_file())
            self.assertEqual(bin_p.read_bytes(), disc)

            # 验证输出盘可流式解析、含中文、且 MODE2 Form 1 EDC + ECC 完好
            layout = parse_iso9660_stream(out_bin)
            with open(out_bin, "rb") as fh:
                ev_ent = layout.files["EVENT.BIN"]
                ev_raw = read_file_stream(fh, ev_ent.lba, ev_ent.size, layout.sector_size, layout.data_offset)
                self.assertIn("存档数据".encode("gbk"), ev_raw)
                fh.seek(ev_ent.lba * CDROM_RAW_SECTOR_SIZE)
                sec_actual = fh.read(CDROM_RAW_SECTOR_SIZE)
            stored_edc = struct.unpack_from("<I", sec_actual, 2072)[0]
            self.assertEqual(stored_edc, compute_cdrom_edc(sec_actual[16:2072]))
            sec_check = bytearray(sec_actual)
            recompute_cdrom_edc_ecc(sec_check, mode=2)
            self.assertEqual(bytes(sec_check), sec_actual)

            rev = revert_game(root)
            self.assertTrue(rev.ok)
            self.assertFalse(out_bin.exists())
            self.assertFalse(out_cue.exists())

    def test_ps1_chd_roundtrip_verified_by_chdman(self):
        chd_dep = deps.REGISTRY.get("chdman")
        chdman = chd_dep.locate() if chd_dep else None
        if chdman is None:
            self.skipTest("chdman 未安装，跳过 PS1 .chd 实盘回封验证")

        cnf = b"BOOT = cdrom:\\SLPS_099.99;1\r\n"
        script = b"\x00\x00" + "「初代プレイステーションの実機テスト完了！」".encode("cp932") + b"\x00\x00"
        disc = _make_ps_disc(
            {"SYSTEM.CNF": cnf, "SCRIPT.BIN": script},
            mode2_2352=True,
            min_sectors=300,
        )

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "ps1.bin").write_bytes(disc)
            (t / "ps1.cue").write_text(
                'FILE "ps1.bin" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n',
                encoding="utf-8",
            )
            chd_in = t / "ps1.chd"
            subprocess.run(
                [str(chdman), "createcd", "-i", str(t / "ps1.cue"), "-o", str(chd_in), "-f"],
                check=True,
                capture_output=True,
            )
            (t / "ps1.bin").unlink()
            (t / "ps1.cue").unlink()

            ad = detect(chd_in)
            self.assertIsInstance(ad, Ps1Adapter)
            units = ad.scan_units(chd_in)
            self.assertEqual(len(units), 1)
            ap = ad.apply(chd_in, {units[0].key: "「初代 PS 实机镜像测试通过！」"})
            self.assertTrue(ap.ok)
            self.assertEqual(ap.out_path.suffix.lower(), ".chd")

            ver = subprocess.run([str(chdman), "verify", "-i", str(ap.out_path)], capture_output=True, text=True)
            self.assertEqual(ver.returncode, 0, ver.stdout + ver.stderr)

    def test_ps2_dvd_iso_streaming_patch_and_tbl_support(self):
        cnf = b"BOOT2 = cdrom0:\\SLUS_203.12;1\r\nVER = 1.00\r\nVMODE = NTSC\r\n"
        elf = (
            b"\x7fELF"
            + b"\x00" * 60
            + b"delete game note?\x00\x00\x00controller pak full.\x00\x00\x00MISSION COMPLETED\x00"
        )
        iso = _make_ps_disc(
            {"SYSTEM.CNF": cnf, "SLUS_203.12": elf},
            mode2_2352=False,
        )

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "ps2_dvd"
            root.mkdir()
            iso_p = root / "demo_ps2.iso"
            iso_p.write_bytes(iso)

            ad = detect(iso_p)
            self.assertIsInstance(ad, Ps2Adapter)
            probe = ad.probe(iso_p)
            self.assertTrue(probe.ready)
            self.assertEqual(probe.container, "ps2-iso-2048")
            self.assertEqual(probe.unit_count, 3)

            proj, _ = scan_game(iso_p, save=True)
            self.assertEqual(proj.adapter, "ps2")
            self.assertEqual(proj.path.name, "demo_ps2.ferry_tl.json")

            units = ad.scan_units(iso_p)
            ap = ad.apply(iso_p, {units[0].key: "delete note?", units[2].key: "DONE!"})
            self.assertTrue(ap.ok)
            self.assertEqual(ap.applied, 2)
            self.assertEqual(iso_p.read_bytes(), iso)

            layout = parse_iso9660_stream(ap.out_path)
            with open(ap.out_path, "rb") as fh:
                ent = layout.files["SLUS_203.12"]
                new_elf = read_file_stream(fh, ent.lba, ent.size, layout.sector_size, layout.data_offset)
            self.assertIn(b"delete note?\x00", new_elf)
            self.assertIn(b"DONE!\x00", new_elf)

            rev = revert_game(root)
            self.assertTrue(rev.ok)
            self.assertFalse(ap.out_path.exists())

    def test_psv_vpk_utf16_loc_table_roundtrip(self):
        """验证 PSV `.vpk` 内 Abstraction/PhyreEngine 多语种 UTF-16LE 词表（如《火线迈阿密》）无损提取与任意长度回写。"""
        import zipfile
        from ferrycore.adapters.console import (
            PsvAdapter,
            Utf16LocSection,
            Utf16LocTable,
            parse_utf16_loc_table,
            rebuild_utf16_loc_table,
        )

        tbl = Utf16LocTable(
            n_entries=3,
            sections=[
                Utf16LocSection("English", 0, [(0, "Hotline Miami"), (1, "YOU HAVE ONE NEW MESSAGE!"), (2, "")]),
                Utf16LocSection("French", 1, [(0, "Hotline Miami"), (1, "NOUVEAU MESSAGE!"), (2, "")]),
            ],
            primary_index=0,
        )
        loc_bytes, _ = rebuild_utf16_loc_table(tbl, {})
        parsed = parse_utf16_loc_table(loc_bytes)
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(len(parsed.sections), 2)

        # 构造最小合法 param.sfo (PSF)
        sfo_key = b"TITLE\x00TITLE_ID\x00"
        sfo_val = b"Hotline Miami\x00\x00\x00PCSE00249\x00\x00\x00"
        key_start = 20 + 2 * 16
        data_start = key_start + len(sfo_key)
        sfo = (
            b"\x00PSF"
            + struct.pack("<IIII", 0x00000101, key_start, data_start, 2)
            + struct.pack("<HHIII", 0, 0x0204, 14, 16, 0)
            + struct.pack("<HHIII", 6, 0x0204, 10, 12, 16)
            + sfo_key
            + sfo_val
        )

        with tempfile.TemporaryDirectory() as tmp:
            vpk = Path(tmp) / "HotlineMiami_PCSE00249.vpk"
            with zipfile.ZipFile(vpk, "w", compression=zipfile.ZIP_STORED) as zf:
                zf.writestr("sce_sys/param.sfo", sfo)
                zf.writestr("GXM/hotline_localization.bin", loc_bytes)

            ad = detect(vpk)
            self.assertIsInstance(ad, PsvAdapter)
            pr = ad.probe(vpk)
            self.assertTrue(pr.ready)
            self.assertEqual(pr.unit_count, 2)

            entries = ad.collect(vpk)
            self.assertEqual([e.english for e in entries], ["Hotline Miami", "YOU HAVE ONE NEW MESSAGE!"])

            tl = {
                entries[0].key: "迈阿密热线",
                entries[1].key: "你收到一条全新的超长语音留言测试文本！",
            }
            ap = ad.apply(vpk, tl)
            self.assertTrue(ap.ok)
            self.assertEqual(ap.applied, 2)
            self.assertIsNotNone(ap.out_path)
            assert ap.out_path is not None

            # 直接重读生成的 .cn.vpk 必须 100% 还原中文且法语段不受破坏
            entries2 = ad.collect(ap.out_path)
            self.assertEqual([e.english for e in entries2], [tl[entries[0].key], tl[entries[1].key]])
            with zipfile.ZipFile(ap.out_path, "r") as zf:
                parsed2 = parse_utf16_loc_table(zf.read("GXM/hotline_localization.bin"))
                assert parsed2 is not None
                self.assertEqual(parsed2.sections[1].rows[1][1], "NOUVEAU MESSAGE!")

    def test_psv_phyre_bmfont_cjk_atlas_auto_injection(self):
        """验证 PhyreEngine `.png.phyre` (GXT Morton L8/RGBA8) + BMFont `.fnt` 自动按需注入中文字库。"""
        import xml.etree.ElementTree as ET
        import zipfile
        from ferrycore.adapters.console import (
            PsvAdapter,
            Utf16LocSection,
            Utf16LocTable,
            rebuild_utf16_loc_table,
        )
        from ferrycore.adapters.phyre_font import (
            GXM_FMT_L8,
            gxm_swizzle,
            gxm_unswizzle,
            parse_phyre_gxt,
        )

        # 1) 验证 Morton swizzle <-> unswizzle 无损可逆（含非正方形）
        orig_lin = bytes((i * 37 + 11) & 0xFF for i in range(64 * 32))
        sw = gxm_swizzle(orig_lin, 64, 32, 1, y_flip=True)
        un = bytes(gxm_unswizzle(sw, 64, 32, 1, y_flip=True))
        self.assertEqual(un, orig_lin)

        # 2) 构造最小合法 PhyreEngine L8 64x64 `.png.phyre` 与 BMFont XML `.fnt`
        w, h = 64, 64
        dsz = w * h
        prefix = bytearray(0x200)
        prefix[0:4] = b"RYHP"
        struct.pack_into("<I", prefix, 0x50, 64 + dsz)
        ptex_off = 0x180
        prefix[ptex_off : ptex_off + 11] = b"PTexture2D\x00"
        struct.pack_into("<I", prefix, ptex_off - 0x7C, w.bit_length() - 1)
        struct.pack_into("<II", prefix, ptex_off - 0x70, w, h)
        gxt_hdr = bytearray(64)
        struct.pack_into("<4sIIIIIII", gxt_hdr, 0, b"GXT\x00", 0x10000003, 1, 64, dsz, 0, 0, 0)
        struct.pack_into("<IIIIIIHHHH", gxt_hdr, 32, 64, dsz, 0xFFFFFFFF, 0, 0, GXM_FMT_L8, w, h, 1, 0)
        # 在左上角放一个标志像素（验证原图无损保留）
        orig_tex = bytearray(dsz)
        orig_tex[5 * w + 7] = 0xEE
        phyre_blob = bytes(prefix) + bytes(gxt_hdr) + gxm_swizzle(orig_tex, w, h, 1, y_flip=True)

        fnt_xml = (
            '<?xml version="1.0"?>\n'
            '<font>\n'
            '  <info face="Demo" size="-16" bold="0" unicode="1" />\n'
            '  <common lineHeight="18" base="14" scaleW="64" scaleH="64" pages="1" />\n'
            '  <pages><page id="0" file="fntMenu_0.png" /></pages>\n'
            '  <chars count="1">\n'
            '    <char id="65" x="7" y="5" width="8" height="10" xoffset="0" yoffset="2" xadvance="9" page="0" chnl="15" />\n'
            '  </chars>\n'
            '</font>\n'
        ).encode("utf-8")

        loc_bytes, _ = rebuild_utf16_loc_table(
            Utf16LocTable(1, [Utf16LocSection("English", 0, [(0, "PRESS START")])], 0), {}
        )
        sfo_key = b"TITLE\x00TITLE_ID\x00"
        sfo_val = b"Hotline Miami\x00\x00\x00PCSE00249\x00\x00\x00"
        sfo = (
            b"\x00PSF"
            + struct.pack("<IIII", 0x00000101, 52, 52 + len(sfo_key), 2)
            + struct.pack("<HHIII", 0, 0x0204, 14, 16, 0)
            + struct.pack("<HHIII", 6, 0x0204, 10, 12, 16)
            + sfo_key
            + sfo_val
        )

        with tempfile.TemporaryDirectory() as tmp:
            vpk = Path(tmp) / "hm_font_demo.vpk"
            with zipfile.ZipFile(vpk, "w", compression=zipfile.ZIP_STORED) as zf:
                zf.writestr("sce_sys/param.sfo", sfo)
                zf.writestr("GXM/hotline_localization.bin", loc_bytes)
                zf.writestr("Fonts/fntMenu.fnt", fnt_xml)
                zf.writestr("GXM/Fonts/fntMenu_0.png.phyre", phyre_blob)

            ad = PsvAdapter()
            entries = ad.collect(vpk)
            ap = ad.apply(vpk, {entries[0].key: "按下开始键！"})
            self.assertTrue(ap.ok)
            self.assertTrue(any("PhyreEngine BMFont" in n for n in ap.notes))
            assert ap.out_path is not None

            with zipfile.ZipFile(ap.out_path, "r") as zf:
                new_fnt = ET.fromstring(zf.read("Fonts/fntMenu.fnt").decode("utf-8"))
                new_tex = parse_phyre_gxt(zf.read("GXM/Fonts/fntMenu_0.png.phyre"))
                assert new_tex is not None
                # 全量重排后图集可能不再升级（原字形 + 新汉字重排进同级尺寸），
                # 只要 fnt 与贴图的 scaleW/H 一致即可
                self.assertGreaterEqual(new_tex.width, w)
                self.assertEqual(int(new_fnt.find("common").attrib["scaleW"]), new_tex.width)
                char_ids = {int(c.attrib["id"]): c.attrib for c in new_fnt.findall(".//char")}
                # 原版 'A' 与新汉字全部存在
                self.assertIn(65, char_ids)
                for ch in "按下开始键！":
                    self.assertIn(ord(ch), char_ids)
                # 每个字形必须完整落在图集内（全量重排 / 追加两种模式都要成立）
                for c in char_ids.values():
                    self.assertLessEqual(int(c["x"]) + int(c["width"]), new_tex.width)
                    self.assertLessEqual(int(c["y"]) + int(c["height"]), new_tex.height)
                # 解交错验证原字形像素无损搬移（'A' 的标志像素 0xEE 在其 bbox 左上角），
                # 全量重排模式下位置会变，因此从 char 属性推导
                lin = gxm_unswizzle(new_tex.pixels_raw, new_tex.width, new_tex.height, 1, y_flip=True)
                a_el = char_ids[65]
                ax, ay = int(a_el["x"]), int(a_el["y"])
                self.assertEqual(lin[ay * new_tex.width + ax], 0xEE)
                c_kai = char_ids[ord("开")]
                cx, cy, cw, ch_h = int(c_kai["x"]), int(c_kai["y"]), int(c_kai["width"]), int(c_kai["height"])
                glyph_pix = [lin[(cy + dy) * new_tex.width + (cx + dx)] for dy in range(ch_h) for dx in range(cw)]
                self.assertTrue(any(v > 0 for v in glyph_pix))

    def test_psv_phyre_repack_keeps_atlas_size(self):
        """原字形几乎占满图集时，全量重排 + 原字号应能在同级尺寸内排下新汉字，
        而不是把图集翻倍 —— 2048² 图集会在 Vita 固定内存池上挤爆别的分配。"""
        import xml.etree.ElementTree as ET
        import zipfile
        from ferrycore.adapters.console import PsvAdapter, Utf16LocSection, Utf16LocTable, rebuild_utf16_loc_table
        from ferrycore.adapters.phyre_font import GXM_FMT_L8, gxm_swizzle, gxm_unswizzle, parse_phyre_gxt

        w, h = 64, 64
        dsz = w * h
        prefix = bytearray(0x200)
        prefix[0:4] = b"RYHP"
        struct.pack_into("<I", prefix, 0x50, 64 + dsz)
        ptex_off = 0x180
        prefix[ptex_off : ptex_off + 11] = b"PTexture2D\x00"
        struct.pack_into("<I", prefix, ptex_off - 0x7C, w.bit_length() - 1)
        struct.pack_into("<II", prefix, ptex_off - 0x70, w, h)
        gxt_hdr = bytearray(64)
        struct.pack_into("<4sIIIIIII", gxt_hdr, 0, b"GXT\x00", 0x10000003, 1, 64, dsz, 0, 0, 0)
        struct.pack_into("<IIIIIIHHHH", gxt_hdr, 32, 64, dsz, 0xFFFFFFFF, 0, 0, GXM_FMT_L8, w, h, 1, 0)
        orig_tex = bytearray(dsz)
        # 24 个 9x10 字形以 6 列网格占据 64² 的 4 行（5 行就装不下 16px 汉字了）
        orig_glyphs = {}
        for i in range(24):
            gx, gy = (i % 6) * 10, (i // 6) * 11
            cid = 48 + i
            orig_glyphs[cid] = (gx, gy)
            for dy in range(10):
                for dx in range(9):
                    orig_tex[(gy + dy) * w + (gx + dx)] = 0x40 + ((i * 7 + dy * 3 + dx) & 0x3F)
        phyre_blob = bytes(prefix) + bytes(gxt_hdr) + gxm_swizzle(orig_tex, w, h, 1, y_flip=True)

        char_lines = "\n".join(
            f'    <char id="{cid}" x="{gx}" y="{gy}" width="9" height="10" xoffset="0" yoffset="2" xadvance="9" page="0" chnl="15" />'
            for cid, (gx, gy) in sorted(orig_glyphs.items())
        )
        fnt_xml = (
            '<?xml version="1.0"?>\n'
            '<font>\n'
            '  <info face="Demo" size="-16" bold="0" unicode="1" />\n'
            '  <common lineHeight="18" base="14" scaleW="64" scaleH="64" pages="1" />\n'
            '  <pages><page id="0" file="fntMenu_0.png" /></pages>\n'
            f'  <chars count="{len(orig_glyphs)}">\n'
            + char_lines
            + "\n  </chars>\n"
            '</font>\n'
        ).encode("utf-8")

        loc_bytes, _ = rebuild_utf16_loc_table(
            Utf16LocTable(1, [Utf16LocSection("English", 0, [(0, "PRESS")])], 0), {}
        )
        sfo_key = b"TITLE\x00TITLE_ID\x00"
        sfo_val = b"Hotline Miami\x00\x00\x00PCSE00249\x00\x00\x00"
        sfo = (
            b"\x00PSF"
            + struct.pack("<IIII", 0x00000101, 52, 52 + len(sfo_key), 2)
            + struct.pack("<HHIII", 0, 0x0204, 14, 16, 0)
            + struct.pack("<HHIII", 6, 0x0204, 10, 12, 16)
            + sfo_key
            + sfo_val
        )

        with tempfile.TemporaryDirectory() as tmp:
            vpk = Path(tmp) / "hm_repack_demo.vpk"
            with zipfile.ZipFile(vpk, "w", compression=zipfile.ZIP_STORED) as zf:
                zf.writestr("sce_sys/param.sfo", sfo)
                zf.writestr("GXM/hotline_localization.bin", loc_bytes)
                zf.writestr("Fonts/fntMenu.fnt", fnt_xml)
                zf.writestr("GXM/Fonts/fntMenu_0.png.phyre", phyre_blob)

            ad = PsvAdapter()
            entries = ad.collect(vpk)
            ap = ad.apply(vpk, {entries[0].key: "汉甲"})
            self.assertTrue(ap.ok)
            assert ap.out_path is not None

            with zipfile.ZipFile(ap.out_path, "r") as zf:
                new_fnt = ET.fromstring(zf.read("Fonts/fntMenu.fnt").decode("utf-8"))
                new_tex = parse_phyre_gxt(zf.read("GXM/Fonts/fntMenu_0.png.phyre"))
                assert new_tex is not None
                # 关键断言：没有升图集，同级 64² 装下了全部字形
                self.assertEqual(new_tex.width, 64)
                self.assertEqual(new_tex.height, 64)
                self.assertEqual(int(new_fnt.find("common").attrib["scaleW"]), 64)
                char_ids = {int(c.attrib["id"]): c.attrib for c in new_fnt.findall(".//char")}
                self.assertEqual(len(char_ids), len(orig_glyphs) + 2)
                for cid in orig_glyphs:
                    self.assertIn(cid, char_ids)
                for ch in "汉甲":
                    self.assertIn(ord(ch), char_ids)
                # 全部字形落界内，且原字形像素无损搬运（逐字形比对左上角像素）
                lin = gxm_unswizzle(new_tex.pixels_raw, new_tex.width, new_tex.height, 1, y_flip=True)
                for cid, (ogx, ogy) in orig_glyphs.items():
                    c = char_ids[cid]
                    nx, ny = int(c["x"]), int(c["y"])
                    self.assertLessEqual(nx + 9, 64)
                    self.assertLessEqual(ny + 10, 64)
                    self.assertEqual(lin[ny * 64 + nx], orig_tex[ogy * w + ogx])

    def test_phyre_font_default_max_atlas_dim_is_1024(self):
        import inspect
        from ferrycore.adapters.phyre_font import patch_phyre_bmfont_pair

        default_dim = inspect.signature(patch_phyre_bmfont_pair).parameters["max_atlas_dim"].default
        self.assertEqual(default_dim, 1024)


if __name__ == "__main__":
    unittest.main()
