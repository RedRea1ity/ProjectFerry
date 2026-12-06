"""用户实机确认标注的闭环测试。

守两条底线：
1. 人工口述永远是「人工标注，非自动验证」——报告不许替用户把结论升级成
   机器验证；只有 verify.ran=True 才能写「自动验证：已执行」。
2. 路径匹配宁可认不出也不认错——合集父目录不能命中子游戏的标注。

测试全部落在临时目录，绝不读写工作区里那份真实的 ferry_verify_notes.json。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ferrycore import verify_note as vn
from ferrycore.adapters.base import ProbeReport, VerifyReport
from ferrycore.localize import LocalizeResult, localize_game


class _Isolated(unittest.TestCase):
    """把落盘位置重定向到临时目录，patch 打在调用者所在模块上。"""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.game = self.tmp / "MyGame"
        self.game.mkdir()
        self.notes_file = self.tmp / vn.NOTE_NAME
        patcher = patch("ferrycore.verify_note._notes_path", return_value=self.notes_file)
        self.addCleanup(patcher.stop)
        patcher.start()


class TestStorage(_Isolated):
    def test_set_then_find_exact_path(self) -> None:
        vn.set_note(self.game, vn.STATUS_OK, label="我的游戏", note="进游戏看过了")
        found = vn.find_note(self.game)
        self.assertIsNotNone(found)
        self.assertEqual(found.label, "我的游戏")
        self.assertEqual(found.status, vn.STATUS_OK)
        self.assertEqual(found.source, vn.SOURCE_USER)
        self.assertTrue(found.reported_at)

    def test_setting_same_root_replaces_not_appends(self) -> None:
        vn.set_note(self.game, vn.STATUS_UNKNOWN)
        vn.set_note(self.game, vn.STATUS_OK, label="改口了")
        self.assertEqual(len(vn.load_notes()), 1)
        self.assertEqual(vn.find_note(self.game).label, "改口了")

    def test_alias_path_also_matches(self) -> None:
        copy = self.tmp / "MyGame.cn"
        vn.set_note(self.game, vn.STATUS_OK, aliases=[str(copy)])
        self.assertEqual(vn.find_note(copy).status, vn.STATUS_OK)

    def test_parent_collection_dir_must_not_match(self) -> None:
        """传合集目录时，不能把它下面某个游戏的标注报出来。"""
        vn.set_note(self.game, vn.STATUS_OK)
        self.assertIsNone(vn.find_note(self.tmp))
        self.assertIsNone(vn.find_note(self.tmp.parent))

    def test_child_dir_matches_within_depth_but_not_beyond(self) -> None:
        vn.set_note(self.game, vn.STATUS_OK)
        self.assertIsNotNone(vn.find_note(self.game / "data" / "script"))
        self.assertIsNone(vn.find_note(self.game / "a" / "b" / "c" / "d"))

    def test_unknown_path_returns_none(self) -> None:
        vn.set_note(self.game, vn.STATUS_OK)
        self.assertIsNone(vn.find_note(self.tmp / "OtherGame"))

    def test_corrupt_file_is_tolerated(self) -> None:
        self.notes_file.write_text("{ not json", encoding="utf-8")
        self.assertEqual(vn.load_notes(), [])
        self.assertIsNone(vn.find_note(self.game))

    def test_bad_status_falls_back_to_unknown(self) -> None:
        self.notes_file.write_text(
            json.dumps([{"root": str(self.game), "status": "machine_verified",
                         "source": "machine", "aliases": "not-a-list"}], ensure_ascii=False),
            encoding="utf-8",
        )
        found = vn.find_note(self.game)
        self.assertEqual(found.status, vn.STATUS_UNKNOWN)
        # 来源不接受文件里伪造的值：只有用户口述这一条路
        self.assertEqual(found.source, vn.SOURCE_USER)
        self.assertEqual(found.aliases, [])

    def test_invalid_status_raises(self) -> None:
        with self.assertRaises(ValueError):
            vn.set_note(self.game, "verified")

    def test_remove_note(self) -> None:
        vn.set_note(self.game, vn.STATUS_OK)
        self.assertTrue(vn.remove_note(self.game))
        self.assertIsNone(vn.find_note(self.game))
        self.assertFalse(vn.remove_note(self.game))

    def test_chinese_survives_roundtrip(self) -> None:
        vn.set_note(self.game, vn.STATUS_PARTIAL, label="苏联神游", note="菜单还是英文")
        self.assertIn("苏联神游", self.notes_file.read_text(encoding="utf-8"))
        self.assertEqual(vn.find_note(self.game).note, "菜单还是英文")


class _ResultTest(unittest.TestCase):
    @staticmethod
    def result(note=None, *, verify=None) -> LocalizeResult:
        return LocalizeResult(
            probe=ProbeReport(engine="ags", root=Path(".")),
            entries=120,
            applied=120,
            out_path=Path("."),
            verify_note=note,
            verify=verify,
        )

    def test_ok_note_never_claims_auto_verification(self) -> None:
        text = self.result(vn.VerifyNote(root="x", status=vn.STATUS_OK)).summary()
        self.assertIn("人工标注，非自动验证", text)
        self.assertIn("用户已进游戏确认", text)
        self.assertNotIn("自动验证：已执行", text)

    def test_partial_note_flags_the_gap(self) -> None:
        text = self.result(vn.VerifyNote(root="x", status=vn.STATUS_PARTIAL,
                                         note="菜单还是英文")).summary()
        self.assertIn("仍有未成功部分", text)
        self.assertIn("菜单还是英文", text)
        self.assertNotIn("自动验证：已执行", text)

    def test_extract_only_is_not_reported_as_localized(self) -> None:
        text = self.result(vn.VerifyNote(root="x", status=vn.STATUS_EXTRACT_ONLY)).summary()
        self.assertIn("未汉化完成", text)
        self.assertNotIn("实机验证：用户", text)
        self.assertNotIn("自动验证：已执行", text)

    def test_broken_note_reports_failure_not_partial(self) -> None:
        """启动闪退必须单独一类：不能含糊成「部分成功」。"""
        text = self.result(vn.VerifyNote(
            root="x", status=vn.STATUS_BROKEN, note="Vita3K 启动闪退",
        )).summary()
        self.assertIn("实机验证：未通过", text)
        self.assertIn("当前产物不可用", text)
        self.assertIn("Vita3K 启动闪退", text)
        self.assertIn("人工标注，非自动验证", text)
        self.assertNotIn("仍有未成功部分", text)
        self.assertNotIn("自动验证：已执行", text)

    def test_unknown_note_still_says_not_done(self) -> None:
        text = self.result(vn.VerifyNote(root="x", status=vn.STATUS_UNKNOWN)).summary()
        self.assertIn("实机验证：未进行", text)
        self.assertIn("暂时不清楚", text)

    def test_no_note_keeps_plain_warning(self) -> None:
        text = self.result().summary()
        self.assertIn("实机验证：未进行", text)
        self.assertNotIn("人工标注", text)

    def test_real_auto_verification_takes_precedence(self) -> None:
        text = self.result(
            vn.VerifyNote(root="x", status=vn.STATUS_OK),
            verify=VerifyReport(ran=True, ok=True, evidence="回读 120 条一致"),
        ).summary()
        self.assertIn("自动验证：已执行，通过", text)
        self.assertIn("回读 120 条一致", text)
        self.assertNotIn("人工标注", text)


class TestLocalizeGameWiring(unittest.TestCase):
    def test_localize_game_attaches_the_note(self) -> None:
        """编排层接线：正常识别引擎的 dry-run 报告里应带上人工标注。"""
        from ferrycore.fontcheck import FontScanResult

        class _FakeAdapter:
            name = "ags"

            def probe(self, root):
                return ProbeReport(
                    engine="ags", root=root, readable=True, writable=True,
                    unit_count=1, container="dir", text_format="tra",
                )

            def collect(self, root):
                return ["one"]

        fake = vn.VerifyNote(root="x", status=vn.STATUS_OK, label="已确认")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "Game"
            root.mkdir()
            with (
                patch("ferrycore.localize.find_note", return_value=fake),
                patch("ferrycore.localize.find_localized", return_value=[]),
                patch("ferrycore.localize.scan_fonts", return_value=FontScanResult()),
                patch("ferrycore.localize.load_job", return_value=None),
                patch("ferrycore.localize.adapter_registry.resolve_game_target",
                      return_value=(root, _FakeAdapter())),
            ):
                result = localize_game(root, dry_run=True)
            self.assertIs(result.verify_note, fake)
            self.assertIn("人工标注，非自动验证", result.summary())


class TestCliInheritance(_Isolated):
    """CLI 改单条标注时不能把没提的字段（尤其 aliases）顶掉。"""

    @staticmethod
    def args(**kw):
        from argparse import Namespace
        base = dict(game="", list=False, remove=False, status=None,
                    label=None, note=None, engine=None, alias=[])
        base.update(kw)
        return Namespace(**base)

    def call(self, args) -> int:
        import io
        from contextlib import redirect_stderr, redirect_stdout
        from ferrycore.cli import command_verify_note
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return command_verify_note(args)

    def test_editing_only_note_keeps_everything_else(self) -> None:
        aliases = [str(self.tmp / "Game.vpk"), str(self.tmp / "extracted")]
        self.assertEqual(self.call(self.args(
            game=str(self.game), status="partial", label="火线迈阿密",
            note="部分成功", engine="psv", alias=aliases,
        )), 0)
        # 只改备注，其余一律不传 —— 别名、引擎、标签、状态都得原样留着
        self.assertEqual(self.call(self.args(
            game=str(self.game), note="Vita3K 内实测可玩，部分汉化",
        )), 0)
        found = vn.find_note(self.game)
        self.assertEqual(found.aliases, aliases)
        self.assertEqual(found.status, vn.STATUS_PARTIAL)
        self.assertEqual(found.engine, "psv")
        self.assertEqual(found.label, "火线迈阿密")
        self.assertEqual(found.note, "Vita3K 内实测可玩，部分汉化")
        # 别名仍要能命中
        self.assertIsNotNone(vn.find_note(self.tmp / "Game.vpk"))

    def test_first_registration_still_requires_status(self) -> None:
        self.assertEqual(self.call(self.args(game=str(self.game), note="只改备注")), 2)
        self.assertIsNone(vn.find_note(self.game))


if __name__ == "__main__":
    unittest.main()
