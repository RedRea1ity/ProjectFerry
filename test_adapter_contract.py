"""适配器契约测试：遍历注册表，静态校验每个 adapter 的签名与承诺是否属实。

为什么需要这个文件
------------------
`gamemaker.py` 的 ``apply`` 曾经是 ``(self, root, translations)``，而生产调用方
``ferrycore/localize.py`` 一直是 ``adapter.apply(root, flat, out)`` —— 三个位置参数。
测试全绿，因为 ``test_gamemaker.py`` 里九处调用**全部只用两个参数**。

这就是签名漂移：写测试的人照着**函数定义**写，写调用的人照着**调用方**写，
两边永远对不上，直到真游戏跑起来才炸 —— 而那时翻译已经做完、API 的钱已经花了。

所以这里不再逐个 adapter 测行为，而是用 ``inspect.signature().bind()`` 把
生产调用方的**真实调用形状**套到每个 adapter 上。签名对不上就在测试期炸，
而不是在用户的游戏目录里炸。

另一类被这个文件挡住的是「承诺说谎」：adapter 在 ``probe`` 里答了
``verifiable=True``，但 ``verify`` 其实是继承自基类的空桩（``ran=False``）。
那等于告诉用户「我验证过了」，实际上一行都没验 —— 比不验证更危险。
"""

from __future__ import annotations

import ast
import inspect
import textwrap
import unittest
from pathlib import Path

from ferrycore import adapters
from ferrycore.adapters.base import Adapter, ApplyReport, ProbeReport, VerifyReport


def _all_adapters() -> list[type[Adapter]]:
    """返回完整注册表（包含延迟加载的 PC98Adapter / RawBinaryAdapter）。"""
    return list(adapters._ensure_extra_adapters())


def _bind(method, *args, **kwargs):
    """按生产调用方的形状绑定实参；绑不上就说明签名漂移了。"""
    try:
        inspect.signature(method).bind(*args, **kwargs)
    except TypeError as exc:
        return str(exc)
    return None


class AdapterSignatureContractTests(unittest.TestCase):
    """注册表里每个 adapter 都必须能吃下生产调用方的实参形状。"""

    def test_registry_is_not_empty(self):
        all_cls = _all_adapters()
        self.assertGreaterEqual(
            len(all_cls),
            35,
            "注册表数量不足 35 —— 先查 import 或延迟加载是否异常",
        )

    def test_every_adapter_takes_the_production_apply_call_shape(self):
        """localize.py:442 是 `adapter.apply(root, flat, out)` —— 三个位置参数。

        这是本文件存在的首要原因。少一个 `out` 参数的 adapter 会在
        「写回游戏文件」阶段抛 TypeError，而那时翻译已经花钱跑完了。
        """
        broken = []
        for cls in _all_adapters():
            problem = _bind(cls.apply, None, Path("x"), {"k": "v"}, None)
            if problem:
                broken.append(f"{cls.__name__} ({cls.__module__})：{problem}")
        self.assertEqual(
            broken,
            [],
            "以下 adapter 的 apply 吃不下 localize.py 的三参调用：\n  " + "\n  ".join(broken),
        )

    def test_every_adapter_takes_the_production_apply_call_with_keyword_out(self):
        """ferrygame/pipeline.py:228 用的是 `apply(root, flat, out=out)` 关键字形态。"""
        broken = []
        for cls in _all_adapters():
            problem = _bind(cls.apply, None, Path("x"), {"k": "v"}, out=None)
            if problem:
                broken.append(f"{cls.__name__} ({cls.__module__})：{problem}")
        self.assertEqual(
            broken,
            [],
            "以下 adapter 的 apply 不接受 out= 关键字：\n  " + "\n  ".join(broken),
        )

    def test_probe_collect_verify_all_take_a_single_root(self):
        """probe / collect / verify 生产上都是单参调用（root）。"""
        broken = []
        for cls in _all_adapters():
            for name in ("probe", "collect", "verify"):
                method = getattr(cls, name, None)
                if method is None:
                    broken.append(f"{cls.__name__}.{name} 不存在")
                    continue
                problem = _bind(method, None, Path("x"))
                if problem:
                    broken.append(f"{cls.__name__}.{name}：{problem}")
        self.assertEqual(
            broken,
            [],
            "以下方法不接受 (self, root)：\n  " + "\n  ".join(broken),
        )

    def test_revert_is_never_narrower_than_the_base_contract(self):
        """revert 默认实现是 `revert(root, dry_run=False)`；覆盖它的必须更保守，不能更窄。"""
        broken = []
        for cls in _all_adapters():
            if cls.revert is Adapter.revert:
                continue  # 用基类实现，符合「绝大多数适配器不要覆盖」
            problem = _bind(cls.revert, None, Path("x"), dry_run=True)
            if problem:
                broken.append(f"{cls.__name__}.revert：{problem}")
        self.assertEqual(
            broken,
            [],
            "以下 adapter 覆盖了 revert 但签名比基类窄：\n  " + "\n  ".join(broken),
        )

    def test_names_are_unique_and_non_empty(self):
        """name 是进度文件、verify_note、history 里的引擎标识，撞名会互相覆盖。"""
        seen: dict[str, str] = {}
        dupes = []
        for cls in _all_adapters():
            name = getattr(cls, "name", "")
            if not name or name == "unknown":
                dupes.append(f"{cls.__name__} 的 name 是 {name!r}")
                continue
            if name in seen:
                dupes.append(f"name={name!r} 同时被 {seen[name]} 和 {cls.__name__} 占用")
            seen[name] = cls.__name__
        self.assertEqual(dupes, [], "引擎名有问题：\n  " + "\n  ".join(dupes))

    def test_priority_is_an_int(self):
        """detect() 靠 priority 排序抢认领；非数字会让排序静默乱掉。"""
        broken = []
        for cls in _all_adapters():
            prio = getattr(cls, "priority", None)
            if not isinstance(prio, int) or isinstance(prio, bool):
                broken.append(f"{cls.__name__}.priority = {prio!r}")
        self.assertEqual(broken, [], "priority 必须是 int：\n  " + "\n  ".join(broken))


class VerifyHonestyTests(unittest.TestCase):
    """答了 verifiable=True 的引擎，必须真的有一条验证通道。"""

    def _class_claims_verifiable(self, cls: type[Adapter]) -> bool:
        """通过 AST 检视类定义源码，判断是否存在非 False 的 `verifiable=...` 调用参数。"""
        tree = ast.parse(textwrap.dedent(inspect.getsource(cls)))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            for kw in node.keywords:
                if kw.arg == "verifiable" and not (
                    isinstance(kw.value, ast.Constant) and kw.value.value is False
                ):
                    return True
        return False

    def test_no_adapter_claims_verifiable_without_implementing_verify(self):
        """`probe` 答 verifiable=True（或动态非 False 表达式）但 verify 继承基类空桩 == 对用户说谎。

        只解析适配器自身类的 AST（不扫整文件），避免同文件多适配器互相误报，
        同时能抓出 `verifiable=bool(strg)` 这类非字面量表达。
        """
        liars = []
        for cls in _all_adapters():
            if cls.verify is not Adapter.verify:
                continue
            if self._class_claims_verifiable(cls):
                liars.append(
                    f"{cls.__name__} ({cls.__module__}) 声明了非 False 的 verifiable，"
                    "但 verify 是继承来的空桩"
                )
        self.assertEqual(
            liars,
            [],
            "以下 adapter 宣称可验证却没有验证通道：\n  " + "\n  ".join(liars),
        )

    def test_verify_overrides_that_never_run_must_admit_being_a_stub(self):
        """覆盖了 verify 但没有 ran=True 分支，就必须在 docstring 里承认自己是桩。

        tyrano 的 verify 曾经 docstring 写「这条冒烟测试已经能挡住最贵的一类事故」，
        而两条 return 都是 ran=False，一行进程都没起 —— 读代码的人（或未来的 AI）
        会误判这条链路是活的。

        允许占位桩存在（不是每个引擎都起得了进程），但**不允许占位桩冒充实现**。
        """
        suspicious = []
        for cls in _all_adapters():
            if cls.verify is Adapter.verify:
                continue
            try:
                body = inspect.getsource(cls.verify)
            except (OSError, TypeError):
                continue
            if "ran=True" in body:
                continue
            doc = (cls.verify.__doc__ or "").replace(" ", "")
            admits = any(
                word in doc
                for word in ("占位", "桩", "待接入", "尚未", "未接入", "预留", "stub", "TODO")
            )
            if not admits:
                suspicious.append(
                    f"{cls.__name__} ({cls.__module__})：verify 永远 ran=False，"
                    "docstring 却没承认自己是占位桩"
                )
        self.assertEqual(
            suspicious,
            [],
            "以下 verify 是永不运行的桩，但 docstring 没说实话：\n  " + "\n  ".join(suspicious),
        )


class VerifyReportShapeTests(unittest.TestCase):
    """VerifyReport 的字段是 localize.py 往外报证据时依赖的。"""

    def test_verify_report_has_evidence_field(self):
        """gamemaker 的 verify 会填 evidence；字段不存在就是 AttributeError。"""
        fields = set(VerifyReport.__dataclass_fields__)
        for required in ("ok", "ran", "evidence", "notes"):
            self.assertIn(required, fields, f"VerifyReport 缺 {required}")

    def test_probe_report_has_verifiable_field(self):
        fields = set(ProbeReport.__dataclass_fields__)
        for required in ("engine", "readable", "writable", "verifiable", "unit_count"):
            self.assertIn(required, fields, f"ProbeReport 缺 {required}")

    def test_apply_report_shape(self):
        fields = set(ApplyReport.__dataclass_fields__)
        for required in ("applied", "out_path", "in_place", "undo_path"):
            self.assertIn(required, fields, f"ApplyReport 缺 {required}")


class CiManifestContractTests(unittest.TestCase):
    """CI 两份测试清单必须一致，且列出的模块必须真实存在。

    `.github/workflows/tests.yml` 和 `release.yml` 各自手写一份 unittest 清单。
    两份手写清单必然会漂移 —— `test_verify_note` 就漏在 release.yml 里过：
    tests.yml 跑它、release.yml 不跑，于是打 tag 发 exe 时那 31 项根本没执行，
    而 release 的绿灯看起来一切正常。

    这条测试把「别忘了同步」从人脑记忆变成机器检查。
    """

    WORKFLOWS = (".github/workflows/tests.yml", ".github/workflows/release.yml")

    def _repo_root(self) -> Path:
        return Path(__file__).resolve().parent

    def _manifest(self, rel: str) -> list[str]:
        """从 workflow 里抽出 `python -m unittest ...` 的模块清单。"""
        path = self._repo_root() / rel
        if not path.is_file():
            self.skipTest(f"{rel} 不存在（可能是打包后的运行环境）")
        modules: list[str] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped.startswith("run:"):
                continue
            command = stripped[len("run:") :].strip()
            if "unittest" not in command:
                continue
            tokens = command.split()
            modules.extend(t for t in tokens if t.startswith("test_"))
        return modules

    def test_both_workflows_run_the_same_tests(self):
        """两份清单必须逐项相同 —— release 少跑一项，发的 exe 就少一层保险。"""
        manifests = {rel: self._manifest(rel) for rel in self.WORKFLOWS}
        for rel, modules in manifests.items():
            self.assertTrue(modules, f"{rel} 里没解析到 unittest 清单，解析逻辑或文件格式变了")

        base = self.WORKFLOWS[0]
        for rel in self.WORKFLOWS[1:]:
            missing = [m for m in manifests[base] if m not in manifests[rel]]
            extra = [m for m in manifests[rel] if m not in manifests[base]]
            self.assertEqual(
                (missing, extra),
                ([], []),
                f"{rel} 与 {base} 的测试清单不一致：\n"
                f"  {rel} 少跑: {missing}\n"
                f"  {rel} 多跑: {extra}\n"
                "两份清单要保持一致，否则 release 会在少跑测试的情况下发 exe。",
            )

    def test_every_listed_module_exists(self):
        """清单里写了不存在的模块，unittest 会直接报错 —— 提前在这里拦住。"""
        root = self._repo_root()
        missing = []
        for rel in self.WORKFLOWS:
            for module in self._manifest(rel):
                if not (root / f"{module}.py").is_file():
                    missing.append(f"{rel} -> {module}.py")
        self.assertEqual(missing, [], "清单里有不存在的测试模块：\n  " + "\n  ".join(missing))

    def test_contract_test_is_listed_first(self):
        """契约测试放最前面：它一红说明签名漂移了，后面的行为测试全都不用看。"""
        for rel in self.WORKFLOWS:
            modules = self._manifest(rel)
            self.assertEqual(
                modules[0] if modules else None,
                "test_adapter_contract",
                f"{rel} 的清单应该以 test_adapter_contract 开头",
            )


if __name__ == "__main__":
    unittest.main()
