"""用户实机确认标注：把「人进游戏看过」和「机器验证过」分开存。

摆渡目前没有任何适配器真正接了自动实机验证（``VerifyReport.ran`` 普遍是
False 的桩）。但维护者会自己进游戏 / 模拟器看中文是否显示 —— 那是一手证据，
比静态链路更值钱，**却不是机器验证**。这一层专存这类口述结论，让报告能诚实
引用，而不是永远只会说「未进行」。

三层证据，措辞互不冒充::

    verify.ran=True    → 机器跑过，报告可写「自动验证：已执行」
    VerifyNote         → 人看过，报告必须写「人工标注，非自动验证」
    两者都没有        → 只证明能读能写，实机状态未知

刻意不塞进 ``ferry_localize_history.json``：那份是「汉化产物登记」，语义是
「这里有可玩的汉化结果」；而「只提取过」「暂时不清楚」根本不是产物，混进去
会把表弄脏，而且它上限 40 条、跑测试时的临时夹具记录还会把真实条目挤掉。
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from .base import app_dir

NOTE_NAME = "ferry_verify_notes.json"
# 来源恒为这一个值：目前不存在「机器自动实机验证」这条录入路径，
# 也不允许手改 JSON 把口述伪装成机器结论。
SOURCE_USER = "user_reported"

STATUS_OK = "ok"                      # 用户进游戏确认，中文显示正常
STATUS_PARTIAL = "partial"            # 部分成功，仍有缺口
STATUS_EXTRACT_ONLY = "extract_only"  # 只做了文本提取，没进汉化流程
STATUS_UNKNOWN = "unknown"            # 用户暂不清楚
STATUS_BROKEN = "broken"              # 用户实测启动失败 / 闪退，当前产物不可用
STATUSES = (
    STATUS_OK, STATUS_PARTIAL, STATUS_EXTRACT_ONLY, STATUS_UNKNOWN, STATUS_BROKEN,
)

_HEADLINES = {
    STATUS_OK: "用户已进游戏确认，中文显示正常",
    STATUS_PARTIAL: "用户确认部分成功，仍有缺口",
    STATUS_EXTRACT_ONLY: "只做过文本提取，尚未进入汉化流程",
    STATUS_UNKNOWN: "用户暂未确认",
    STATUS_BROKEN: "用户实测启动失败（闪退），当前产物不可用",
}

# detect 会保守下探；用户给的路径可能是外层包装目录，反之亦然。
# 超过这个层数就不认，免得把「合集目录」误判成其中某个游戏。
_MAX_DESCENT = 3


@dataclass
class VerifyNote:
    root: str
    status: str = STATUS_UNKNOWN
    label: str = ""
    note: str = ""
    engine: str = ""
    source: str = SOURCE_USER
    reported_at: str = ""
    aliases: list[str] = field(default_factory=list)

    def to_json(self) -> dict:
        return asdict(self)

    @classmethod
    def from_json(cls, data: dict) -> "VerifyNote | None":
        if not isinstance(data, dict):
            return None
        root = str(data.get("root") or "").strip()
        if not root:
            return None
        status = str(data.get("status") or STATUS_UNKNOWN)
        if status not in STATUSES:
            status = STATUS_UNKNOWN
        aliases = data.get("aliases") or []
        if not isinstance(aliases, list):
            aliases = []
        return cls(
            root=root,
            status=status,
            label=str(data.get("label") or ""),
            note=str(data.get("note") or ""),
            engine=str(data.get("engine") or ""),
            source=SOURCE_USER,
            reported_at=str(data.get("reported_at") or ""),
            aliases=[str(a) for a in aliases if str(a).strip()],
        )

    def headline(self) -> str:
        return _HEADLINES.get(self.status, _HEADLINES[STATUS_UNKNOWN])

    def paths(self) -> list[str]:
        return [self.root, *self.aliases]


def _notes_path() -> Path:
    return app_dir() / NOTE_NAME


def _norm(path: str | Path) -> str:
    try:
        return str(Path(path).resolve()).lower()
    except (OSError, ValueError):
        return str(path).lower()


def _matches(note: VerifyNote, target: str) -> bool:
    """精确命中，或 target 落在标注路径之下（兼容 detect 下探）。

    **只做单向**：不允许「标注路径在 target 之下」。否则传一个合集父目录
    会命中它下面某个子游戏的标注，等于把没确认过的东西报成已确认 ——
    跟 detect「宁可认不出也不认错」的规矩冲突。用户传外层包装目录时，
    localize_game 下探后会拿真正的游戏根再查一次，所以不需要反向兜底。
    """
    for raw in note.paths():
        base = _norm(raw)
        if not base:
            continue
        if target == base:
            return True
        try:
            t, b = Path(target), Path(base)
            if t.is_relative_to(b) and len(t.relative_to(b).parts) <= _MAX_DESCENT:
                return True
        except (ValueError, OSError):
            continue
    return False


def load_notes() -> list[VerifyNote]:
    path = _notes_path()
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeError):
        return []
    if not isinstance(raw, list):
        return []
    out: list[VerifyNote] = []
    for item in raw:
        rec = VerifyNote.from_json(item)
        if rec is not None:
            out.append(rec)
    return out


def save_notes(notes: list[VerifyNote]) -> None:
    path = _notes_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [n.to_json() for n in notes]
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def find_note(root: str | Path) -> VerifyNote | None:
    target = _norm(root)
    for note in load_notes():
        if _matches(note, target):
            return note
    return None


def set_note(
    root: str | Path,
    status: str,
    *,
    label: str = "",
    note: str = "",
    engine: str = "",
    aliases: list[str] | None = None,
) -> VerifyNote:
    if status not in STATUSES:
        raise ValueError(f"未知状态 {status!r}；可用：{', '.join(STATUSES)}")
    key = _norm(root)
    rec = VerifyNote(
        root=str(Path(root).resolve()),
        status=status,
        label=label,
        note=note,
        engine=engine,
        source=SOURCE_USER,
        reported_at=datetime.now().isoformat(timespec="seconds"),
        aliases=[str(a) for a in (aliases or []) if str(a).strip()],
    )
    remaining = [
        n for n in load_notes()
        if _norm(n.root) != key and not any(_norm(a) == key for a in n.aliases)
    ]
    remaining.insert(0, rec)
    save_notes(remaining)
    return rec


def remove_note(root: str | Path) -> bool:
    target = _norm(root)
    notes = load_notes()
    kept = [n for n in notes if _norm(n.root) != target]
    if len(kept) == len(notes):
        return False
    save_notes(kept)
    return True


def describe_note(note: VerifyNote) -> str:
    label = note.label or Path(note.root).name
    eng = f" [{note.engine}]" if note.engine else ""
    when = note.reported_at or "时间未记录"
    return f"{label}{eng} — {note.headline()}（{when}）\n    路径：{note.root}"
