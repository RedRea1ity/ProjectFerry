"""命令行入口：argparse 与各 command_*。
"""

from __future__ import annotations

import argparse
import json
import sys

from pathlib import Path

from ferrycore import adapters as engine_adapters
from ferrycore.base import CONFIG_FILE, USER_GLOSSARY_FILE
from ferrycore.batch_api import (
    BATCH_PRESETS,
    BATCH_PROVIDERS,
    cancel_batch_job,
    collect_batch_results,
    list_batch_jobs,
    load_batch_job,
    poll_batch_job,
    prepare_batch_job,
    resolve_batch_endpoint,
    submit_batch_job,
)
from ferrycore.bridge import COLLECTED_MODID, COLLECTED_NAME, collected_entries, parse_collected_file, write_ferrybridge_external
from ferrycore.community import community_corpus, fetch_community_baseline
from ferrycore.config import DEFAULT_CONFIG, load_config, public_config, save_config, update_progress
from ferrycore.deps import REGISTRY as DEPENDENCIES, install as install_dependency, resolve as resolve_dependencies
from ferrycore.engine import ENGINES_WITH_KEY, resolve_translate_settings, translate_entries
from ferrycore.fontcheck import check_font, scan_fonts
from ferrycore.fontpatch import patch_game_font
from ferrycore.patchpack import export_patch_pack
from ferrycore.glossary import BUILTIN_GLOSSARY, DEFAULT_GLOSSARY_EN_URL, DEFAULT_GLOSSARY_ZH_URL, fetch_glossary, load_user_glossary
from ferrycore.localize import localize_game, localize_settings
from ferrycore.verify_note import STATUSES, describe_note, find_note, load_notes, remove_note, set_note
from ferrycore.models import LangFile, mod_status_label
from ferrycore.packio import load_pack_reverted, load_pack_sources, load_uninstalled_ai, merge_pack_translations, merged_sources, migrate_legacy_pack, write_pack, yield_to_community
from ferrycore.scan import _promote_disabled_packs, build_mod_status, entries_with_baseline, find_instance_dirs, load_pack_patchouli, missing_ftb_entries, missing_patchouli_entries, resolve_instance_path, scan_inputs, skip_ignored_entries, translated_ftb_components, translated_patchouli_files, ftb_source_map
from ferrycore.text import format_usage
from ferrycore.versions import detect_minecraft_version, pack_format_for_version


def include_modids_from_args(args: argparse.Namespace) -> set[str]:
    return {x.strip() for x in (args.include_modid or []) if x.strip()}


def only_modids_from_args(args: argparse.Namespace) -> set[str]:
    values = set()
    for item in (args.only_modid or []):
        for part in item.split(","):
            part = part.strip()
            if part:
                values.add(part.lower().replace("-", "_"))
    return values


def instance_dirs_from_args(args: argparse.Namespace) -> tuple[Path, Path, Path]:
    instance = resolve_instance_path(args.instance, interactive=args.interactive)
    mods = Path(args.mods) if args.mods else instance / "mods"
    resourcepacks = Path(args.resourcepacks) if args.resourcepacks else instance / "resourcepacks"
    return instance, mods, resourcepacks


def command_detect(args: argparse.Namespace) -> int:
    found = find_instance_dirs()
    if not found:
        print("没有自动找到实例。请用 --instance <实例目录> 手动指定。")
        return 1
    for index, path in enumerate(found, 1):
        print(f"{index}. {path}")
    return 0


def command_scan(args: argparse.Namespace) -> int:
    instance, mods, resourcepacks = instance_dirs_from_args(args)
    scan = scan_inputs(mods, resourcepacks, instance)
    config = load_config()
    output_dir = Path(config.get("output_dir") or instance / "resourcepacks")
    pack_name = config.get("pack_name") or DEFAULT_CONFIG["pack_name"]
    version = detect_minecraft_version(instance)
    if version and pack_format_for_version(version) <= 3 and migrate_legacy_pack(output_dir / pack_name, pack_format_for_version(version)):
        scan = scan_inputs(mods, resourcepacks, instance)
    yield_to_community(scan, output_dir / pack_name)
    include = include_modids_from_args(args)
    provenance = load_pack_sources(output_dir / pack_name)
    community_sources = {modid: {key for key, source in data.items() if source == "community"} for modid, data in provenance.items()}
    statuses = build_mod_status(scan.english, scan.community, scan.ai, include, scan.reverted, community_sources)
    only = only_modids_from_args(args)
    if only:
        statuses = [st for st in statuses if st.modid.lower().replace("-", "_") in only]
    print(f"英文语言文件: {len(scan.english)} 个；社区/官方汉化文件: {len(scan.community)} 个；AI 包文件: {len(scan.ai)} 个")
    ai_mods = sum(1 for st in statuses if not st.has_community)
    com_mods = sum(1 for st in statuses if st.has_community)
    print(f"待 AI 翻译模组: {ai_mods} 个；已有人工汉化（自动降级）: {com_mods} 个")
    for st in statuses:
        print(f"  {st.modid}: 缺 {st.missing} [{mod_status_label(st)}]")
    return 0


def command_bridge_collect(args: argparse.Namespace) -> int:
    """读取游戏内采集的未命中文本，批量翻译成摆渡桥的外部映射表。

    这是「大批量翻译」的入口：桥在游戏里采集（`ferrybridge-collected.txt`）
    → 这里翻译 → 写回游戏目录（`ferrybridge-mappings.json`），
    桥每秒比对 mtime 热重载生效，全程不用重启游戏。
    """
    # 英文区域的 Windows 控制台（cp1252）编不了中文提示：宁可显示成 ? 也不让 CLI 崩溃。
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass

    config = load_config()
    instance, _mods, _resourcepacks = instance_dirs_from_args(args)
    collected = instance / COLLECTED_NAME
    buckets = parse_collected_file(collected)
    if not buckets:
        print(f"没有找到可用的采集清单：{collected}")
        print("先在游戏里正常玩一圈（悬停物品、看聊天栏），桥会把没翻到的英文记下来。")
        return 1

    detail = "、".join(f"{name} {len(items)} 条" for name, items in sorted(buckets.items()))
    entries = collected_entries(buckets)
    print(f"采集清单：{detail}；去重后共 {len(entries)} 条")

    overrides = {
        "engine": args.engine,
        "base_url": args.base_url,
        "api_key": args.api_key,
        "model": args.model,
        "batch_size": args.batch_size,
        "timeout": args.timeout,
        "delay": args.delay,
        "concurrency": args.concurrency,
        "disable_thinking": getattr(args, "disable_thinking", None),
        # 桥接映射与资源包格式无关：给个兜底值，别让「版本认不出来」挡住翻译。
        "pack_format": args.pack_format if args.pack_format is not None else 15,
    }
    settings = resolve_translate_settings(config, instance, overrides)
    if settings["engine"] in ENGINES_WITH_KEY and not settings["api_key"]:
        print(
            f"{settings['engine']} 引擎需要 API key：请在 ferry_config.json 配置，或用 --api-key 传入。",
            file=sys.stderr,
        )
        return 2

    last = [0]

    def progress(done: int, total: int, _modid: str) -> None:
        if done != last[0]:
            last[0] = done
            print(f"\r翻译进度 {done}/{total}", end="", flush=True)

    translations, errors, _failed = translate_entries(entries, settings, progress=progress)
    print("\r" + " " * 24 + "\r", end="")

    pairs = {
        english: chinese
        for english, chinese in (translations.get(COLLECTED_MODID) or {}).items()
        if chinese and str(chinese).strip()
    }
    if errors:
        print(f"{len(errors)} 个批次失败（相关条目保留英文，下次重跑会自动重试）：", file=sys.stderr)
        for message in errors[:5]:
            print(f"  - {message}", file=sys.stderr)
    if not pairs:
        print("没有翻译出任何条目，未写出映射表。请检查翻译引擎配置（API key / 网络）。", file=sys.stderr)
        return 1

    target = write_ferrybridge_external(instance, pairs)
    print(f"已写出 {len(pairs)} 条 → {target}")
    print("游戏内每秒自动热重载，无需重启；按 F9 可查看桥的实时状态。")
    return 0


def command_translate(args: argparse.Namespace) -> int:
    # 英文区域的 Windows 控制台（cp1252）编不了中文提示：宁可显示成 ? 也不让 CLI 崩溃。
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    config = load_config()
    instance, mods, resourcepacks = instance_dirs_from_args(args)
    overrides = {
        "engine": args.engine,
        "base_url": args.base_url,
        "api_key": args.api_key,
        "model": args.model,
        "batch_size": args.batch_size,
        "timeout": args.timeout,
        "delay": args.delay,
        "concurrency": args.concurrency,
        "pack_format": args.pack_format,
        "pack_name": args.pack_name,
        "output_dir": args.output_dir,
        "fill_community": args.fill_community,
        "refine_community": args.refine_community,
        "disable_thinking": getattr(args, "disable_thinking", None),
    }
    try:
        settings = resolve_translate_settings(config, instance, overrides)
        version_unconfirmed = False
    except ValueError as exc:
        if not args.yes or "未检测到游戏版本" not in str(exc):
            raise
        print("警告：版本未确认，--yes 强制使用 pack_format 15；生成的包可能无法加载！")
        overrides["pack_format"] = 15
        settings = resolve_translate_settings(config, instance, overrides)
        version_unconfirmed = True
    if settings["engine"] in ENGINES_WITH_KEY and not settings["api_key"]:
        print(f"{settings['engine']} 引擎需要 API key：请在 ferry_config.json 配置对应字段，或用 --api-key 传入。", file=sys.stderr)
        return 2
    # 传入 instance 是必需的：scan_inputs 需要读 options.txt 判断哪些资源包
    # 真正启用。未启用包里的译文不抵扣缺口（否则会误报"已补全"而玩家看到英文），
    # 但会进 reference_only 当术语语料。
    # --trust-disabled-packs 让玩家手动推翻这一判断：把未启用的包也算人工汉化。
    scan = scan_inputs(mods, resourcepacks, instance)
    if not scan.ftb_localizer and (scan.ftb_localizer_installed or any(file.modid.lower().replace("-", "_") in {"ftbquests", "ftb_quests"} for file in scan.english)):
        expected = instance / "kubejs" / "assets" / "ftbquestlocalizer" / "lang" / "en_us.json"
        action = "请先在 CurseForge / Modrinth 安装 FTB Quest Localizer（与整合包版本对应的 jar），进游戏运行 /ftblang export。" if not scan.ftb_localizer_installed else "已检测到 FTB Quest Localizer；请进游戏运行 /ftblang export 生成导出文件。"
        print(f"未找到 FTB Quest Localizer 导出文件：{expected}\n{action} 摆渡不会读取或改写任何 SNBT。")
    if getattr(args, "trust_disabled_packs", None):
        _promote_disabled_packs(scan)
    if getattr(args, "ignore_disabled_packs", None):
        scan.reference_only.clear()
        scan.reference_only_components.clear()
    if migrate_legacy_pack(Path(settings["output_dir"]) / settings["pack_name"], settings["pack_format"]):
        scan = scan_inputs(mods, resourcepacks, instance)
        if getattr(args, "trust_disabled_packs", None):
            _promote_disabled_packs(scan)
        if getattr(args, "ignore_disabled_packs", None):
            scan.reference_only.clear()
            scan.reference_only_components.clear()
    yield_to_community(scan, Path(settings["output_dir"]) / settings["pack_name"])
    requested = only_modids_from_args(args)
    eligible = {file.modid for file in scan.english if (not requested or file.modid.lower().replace("-", "_") in requested) and file.modid not in load_uninstalled_ai(Path(settings["output_dir"]) / settings["pack_name"])}
    baseline = fetch_community_baseline(scan, config, Path(settings["cache_dir"]), eligible)
    baseline_files = [LangFile(modid, "zh_cn", "community-baseline", data) for modid, data in baseline.items()]
    entries = entries_with_baseline(scan, baseline, include_modids_from_args(args), only_modids_from_args(args), settings["fill_community"], settings["refine_community"])
    uninstalled = load_uninstalled_ai(Path(settings["output_dir"]) / settings["pack_name"])
    entries = [entry for entry in entries if entry.modid not in uninstalled]
    patch_entries = [entry for entry in missing_patchouli_entries(scan, only_modids_from_args(args)) if entry.modid not in uninstalled]
    ftb_entries = missing_ftb_entries(scan, Path(settings["output_dir"]) / settings["pack_name"], only_modids_from_args(args)) if settings["pack_format"] > 3 else []
    entries.extend(patch_entries)
    entries.extend(ftb_entries)
    entries = skip_ignored_entries(entries, config)
    if not entries and not baseline:
        print("没有需要翻译的 key（可能已由人工汉化覆盖、AI 汉化已卸载，或没有缺失）。不生成资源包。")
        return 0
    usage: dict[str, dict[str, int]] = {}
    all_translations, errors, failed = translate_entries(entries, settings, usage=usage, corpus=community_corpus(scan.english, scan.community + baseline_files, scan.reference_only) if settings["refine_community"] else None) if entries else ({}, [], {})
    update_progress(all_translations, failed)
    usage_text = format_usage(usage)
    if usage_text:
        print("各模型用量与省流统计：")
        print(usage_text)
    ftb_components = translated_ftb_components(scan, ftb_entries, all_translations, Path(settings["output_dir"]) / settings["pack_name"]) if settings["pack_format"] > 3 else {}
    if not all_translations and not baseline and not ftb_components:
        print("没有成功翻译任何 key，不生成资源包。")
        if errors:
            print(f"共 {len(errors)} 个批次失败：", file=sys.stderr)
            for message in errors:
                print(f"  - {message}", file=sys.stderr)
        return 1
    pack = Path(settings["output_dir"]) / settings["pack_name"]
    new_values = {modid: dict(data) for modid, data in baseline.items()}
    for modid, data in all_translations.items():
        new_values.setdefault(modid, {}).update({key: value for key, value in data.items() if not key.startswith(("patchouli:", "nbt:", "ftblocalizer:"))})
    merged = merge_pack_translations(pack, new_values, scan.community)
    pages = load_pack_patchouli(pack)
    pages.update(translated_patchouli_files(scan, patch_entries, all_translations))
    sources = {modid: {key: "community" for key in data} for modid, data in baseline.items()}
    if ftb_components:
        # 新译出的结构化条目登记为 AI；已有条目保留原来源，避免把社区来源洗成 AI。
        old_ftb_sources = load_pack_sources(pack).get("ftbquestlocalizer", {})
        sources.setdefault("ftbquestlocalizer", {}).update({key: old_ftb_sources.get(key, "ai") for key in ftb_components})
    write_pack(pack, merged, settings["pack_format"], load_pack_reverted(pack), version_unconfirmed=version_unconfirmed, patchouli=pages, sources=merged_sources(pack, merged, sources), ftb_components=ftb_components, ftb_sources=ftb_source_map(scan, ftb_components) or None)
    print(f"完成: {pack}")
    print(f"写入翻译: {sum(len(v) for v in all_translations.values())} 条；累计 {sum(len(v) for v in merged.values())} 条；缓存: {settings['cache_dir']}")
    ftb_done = len(all_translations.get("ftbquestlocalizer", {}))
    if ftb_done:
        print(f"FTB 任务书：本次翻译 {ftb_done} 段富文本，共 {len(ftb_components)} 个语言 key 写入资源包（未译完的部分保留英文）。")
    if errors:
        print(f"提示：{len(errors)} 个批次失败，相关 key 保留英文（下次运行会自动重试）。", file=sys.stderr)
        for message in errors:
            print(f"  - {message}", file=sys.stderr)
    return 0


def command_localize(args: argparse.Namespace) -> int:
    """非 Minecraft 游戏的汉化入口。

    跟 `translate` 分开而不是复用它，原因只有一个：`translate` 的每一步
    都假设自己在处理一个 MC 实例（mods 目录、resourcepacks、options.txt、
    pack_format）。硬塞进来会让两边的语义都变模糊。这里只共享翻译核心。
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass

    if args.list_adapters:
        print("已注册的引擎适配器：" + "、".join(engine_adapters.registered()))
        return 0

    root = Path(args.game)
    if not root.exists():
        print(f"路径不存在：{root}", file=sys.stderr)
        return 2

    adapter = None
    options: dict = {"include_samples": bool(getattr(args, "include_samples", False))}
    if getattr(args, "aes_key", None):
        options["aes_key"] = str(args.aes_key)
    if args.adapter:
        adapter = engine_adapters.get(args.adapter, **options)
        if adapter is None:
            print(f"没有这个适配器：{args.adapter}（可用：{'、'.join(engine_adapters.registered())}）", file=sys.stderr)
            return 2

    settings = None
    if not args.dry_run:
        config = load_config()
        overrides = {
            "engine": args.engine,
            "base_url": args.base_url,
            "api_key": args.api_key,
            "model": args.model,
            "batch_size": args.batch_size,
            "timeout": args.timeout,
            "delay": args.delay,
            "concurrency": args.concurrency,
            "disable_thinking": getattr(args, "disable_thinking", None),
            # 非 MC 游戏没有 pack_format 这个概念，只为满足内部校验而固定
            "pack_format": 15,
        }
        settings = localize_settings(config, root, overrides)
        if getattr(args, "worldbook", False):
            settings["auto_worldbook"] = True
        if settings["engine"] in ENGINES_WITH_KEY and not settings["api_key"]:
            print(f"{settings['engine']} 引擎需要 API key：请在 ferry_config.json 配置对应字段，或用 --api-key 传入。", file=sys.stderr)
            return 2

    result = localize_game(
        root,
        settings=settings,
        adapter=adapter,
        out=Path(args.out) if args.out else None,
        dry_run=args.dry_run,
        adapter_options=options,
    )
    print(result.summary())
    for conflict in result.conflicts[:20]:
        print(f"  冲突：{conflict}", file=sys.stderr)
    if args.dry_run:
        return 0 if result.probe.ready else 1
    if result.errors:
        for message in result.errors[:10]:
            print(f"  批次失败：{message}", file=sys.stderr)
    return 0 if result.ok else 1


def command_verify_note(args: argparse.Namespace) -> int:
    """登记用户自己进游戏看过的实机结论。

    刻意不叫「验证」：摆渡没有自动实机验证能力，这里存的每一条都是用户
    口述，报告里会原样标明「人工标注，非自动验证」。
    """
    if args.list:
        notes = load_notes()
        if not notes:
            print("还没有任何实机确认标注。")
            return 0
        print(f"共 {len(notes)} 条用户实机确认（全部为人工标注，非自动验证）：")
        for i, item in enumerate(notes, 1):
            print(f"  {i}. {describe_note(item)}")
            if item.note:
                print(f"     备注：{item.note}")
        return 0

    root = Path(args.game)
    if args.remove:
        ok = remove_note(root)
        print("已移除标注。" if ok else "没有找到该目录的标注。")
        return 0 if ok else 1

    # 改一条已有标注时，用户往往只想改备注或状态。没显式给的字段一律继承，
    # 否则 --alias / --label / --engine 会被空值顶掉，下次就匹配不到了。
    existing = find_note(root)
    if args.status is None and existing is None:
        print(
            "首次登记请指定 --status（ok / partial / extract_only / unknown / broken），或用 --list 查看。",
            file=sys.stderr,
        )
        return 2

    rec = set_note(
        root,
        args.status or (existing.status if existing else ""),
        label=args.label if args.label is not None else (existing.label if existing else ""),
        note=args.note if args.note is not None else (existing.note if existing else ""),
        engine=args.engine if args.engine is not None else (existing.engine if existing else ""),
        aliases=list(args.alias) if args.alias else (list(existing.aliases) if existing else []),
    )
    print(f"已登记：{describe_note(rec)}")
    print("这是人工标注，不是自动实机验证；报告会原样标明来源。")
    if rec.aliases:
        print(f"  保留 {len(rec.aliases)} 条别名路径：" + "、".join(rec.aliases))
    return 0


def command_revert(args: argparse.Namespace) -> int:
    """撤销上一次汉化：删副本，或把被原地改过的文件一个个还原。

    这条命令能存在，是因为 `apply` 动手之前先落了 `.ferry-undo.json`。
    没有那份记录就只能靠猜，而猜错等于删用户的游戏。
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass

    root = Path(args.game)
    if not root.is_dir():
        print(f"路径不存在或不是目录：{root}", file=sys.stderr)
        return 2

    report = engine_adapters.revert_game(root, dry_run=args.dry_run)
    print(report.summary())
    for note in report.notes:
        print(f"  {note}")
    for failure in report.failed:
        print(f"  失败：{failure}", file=sys.stderr)
    if args.dry_run:
        return 0
    return 0 if report.ok else 1


def command_fontcheck(args: argparse.Namespace) -> int:
    """只查字库：这个游戏装得下中文吗。

    单独一条命令而不是只塞进 `localize`，因为它能在一个字节都不碰的情况下
    回答「翻完会不会满屏方块」—— 这是唯一能在花掉第一个 token 之前否掉整单的检查。
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass

    root = Path(args.path)
    if not root.exists():
        print(f"路径不存在：{root}", file=sys.stderr)
        return 2

    if root.is_file():
        cov = check_font(root, level=args.level)
        print(cov.summary())
        if cov.level not in ("ok",) and cov.missing:
            print(f"缺字示例（前 40 个）：{''.join(cov.missing[:40])}")
        if cov.level == "unknown":
            return 1
        return 0 if cov.level in ("ok", "tight") else 1

    scan = scan_fonts(root)
    print(scan.summary())
    for row in scan.found:
        if row.level not in ("ok",) and row.missing:
            print(f"  {row.path.name} 缺字示例：{''.join(row.missing[:40])}")

    verdict = scan.verdict
    if verdict == "broken":
        print("结论：中文字形缺太多，翻完会满屏方块 —— 先换字体再开工。", file=sys.stderr)
        return 1
    if verdict == "unknown":
        # 返回 0 而不是 1：「没验成」不等于「验出问题」。
        # 内嵌字体的游戏占多数，当失败处理的话这命令就没法用在脚本里了。
        print("结论：静态看不到字体，无法判断。字体可能内嵌在资源包里。", file=sys.stderr)
        return 0
    if verdict == "tight":
        print("结论：能显示中文，但会有零星方块，挑个完整字体更好。", file=sys.stderr)
    return 0


def command_export_patch(args: argparse.Namespace) -> int:
    """导出纯净可分享的汉化补丁 ZIP（仅含补丁差异/译文协作包，不含原版游戏大文件）。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    root = Path(args.game)
    if not root.exists():
        print(f"路径不存在：{root}", file=sys.stderr)
        return 2
    out = Path(args.out) if getattr(args, "out", None) else None
    report = export_patch_pack(root, out_zip=out, include_source=not bool(getattr(args, "no_source", False)))
    print(report.summary())
    for note in report.notes:
        print(f"  · {note}")
    for sk in report.skipped[:15]:
        print(f"  跳过：{sk}")
    return 0 if report.ok else 1


def command_fontpatch(args: argparse.Namespace) -> int:
    """为高频引擎或缺字游戏一键注入中文字体回退（纳入 UndoLog，可随时撤销）。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    root = Path(args.game)
    if not root.exists():
        print(f"路径不存在：{root}", file=sys.stderr)
        return 2
    font_path = Path(args.font) if getattr(args, "font", None) else None
    report = patch_game_font(
        root,
        engine=str(getattr(args, "engine", "auto") or "auto"),
        font_path=font_path,
        dry_run=bool(getattr(args, "dry_run", False)),
    )
    print(report.summary())
    for note in report.notes:
        print(f"  · {note}")
    return 0 if report.ok else 1


def command_deps(args: argparse.Namespace) -> int:
    """查看 / 安装汉化依赖。

    故意设计成「不加 --install 就什么都不做」：一个汉化工具不该在用户
    只是想看看装了什么的时候，顺手往 D 盘写 1GB。
    """
    if args.dep is None:
        print("已知的汉化依赖（不是摆渡自己的依赖，只在特定游戏上才需要）：")
        for dep_id, dep in DEPENDENCIES.items():
            mark = "已装" if dep.installed else "未装"
            path = dep.locate()
            where = f" → {path}" if path else f" → {dep.target}"
            print(f"  {dep_id:8} [{mark}] {dep.name}  {dep.size_mb:.0f} MB{where}")
            print(f"           {dep.why}")
        return 0

    dep = DEPENDENCIES.get(args.dep)
    if dep is None:
        print(f"没有这个依赖：{args.dep}（可用：{'、'.join(DEPENDENCIES)}）", file=sys.stderr)
        return 2
    if dep.installed:
        print(f"{dep.name} 已经装好了：{dep.locate()}")
        return 0
    if not args.install:
        print(dep.prompt())
        print("\n（要真装就加 --install --yes）")
        return 0
    if not args.yes:
        print("非交互环境不替用户做决定：确认要装请加 --yes。", file=sys.stderr)
        return 2

    def progress(done: int, total: int) -> None:
        if total:
            pct = done * 100 // total
            print(f"\r  下载中 {pct:3d}%  {done / 2**20:.1f} / {total / 2**20:.1f} MB", end="", flush=True)

    print(f"开始安装 {dep.name} …")
    ok, message = install_dependency(dep, progress=progress)
    print()
    print(message)
    return 0 if ok else 1


def command_config(args: argparse.Namespace) -> int:
    if args.init:
        if CONFIG_FILE.exists():
            print(f"配置文件已存在: {CONFIG_FILE}")
        else:
            save_config(dict(DEFAULT_CONFIG))
            print(f"已生成默认配置: {CONFIG_FILE}")
        return 0
    config = load_config()
    print(f"配置文件: {CONFIG_FILE} ({'存在' if CONFIG_FILE.exists() else '未创建，使用默认值'})")
    print(json.dumps(public_config(config), ensure_ascii=False, indent=2))
    return 0


def command_glossary(args: argparse.Namespace) -> int:
    if args.update:
        en_url = args.en_url or DEFAULT_GLOSSARY_EN_URL
        zh_url = args.zh_url or DEFAULT_GLOSSARY_ZH_URL
        print("正在从官方语言文件下载并提取术语表……")
        try:
            glossary = fetch_glossary(en_url, zh_url, args.timeout)
        except RuntimeError as exc:
            print(f"术语表更新失败: {exc}", file=sys.stderr)
            return 1
        USER_GLOSSARY_FILE.write_text(json.dumps(glossary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"已更新术语表：{len(glossary)} 条 -> {USER_GLOSSARY_FILE}")
        return 0
    user = load_user_glossary()
    print(f"内置术语表: {len(BUILTIN_GLOSSARY)} 条")
    print(f"用户术语表 {USER_GLOSSARY_FILE}: {len(user)} 条（{'存在' if USER_GLOSSARY_FILE.exists() else '未创建'}）")
    if args.show and user:
        for en, zh in sorted(user.items()):
            print(f"  {en} -> {zh}")
    return 0


def command_batch(args: argparse.Namespace) -> int:
    """官方 Batch API（5 折异步批量翻译）CLI 开放入口。

    支持：
      - list              列出所有本地 Batch 任务
      - prepare           0 费用预览并生成待提交 JSONL
      - submit <job_id>   把已准备好的任务提交到云端
      - status <job_id>   查询云端进度
      - collect <job_id>  拉回结果写入条目缓存，并可选输出译文 JSON
      - cancel <job_id>   取消云端任务
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass

    config = load_config()
    cache_dir = config.get("cache_dir") or None
    action = args.batch_action

    if action == "list":
        jobs = list_batch_jobs(cache_dir)
        if not jobs:
            print("暂无本地 Batch API 任务。")
            return 0
        for job in jobs:
            print(f"  · {job.summary()}")
        return 0

    if action == "prepare":
        instance, mods, resourcepacks = instance_dirs_from_args(args)
        preset_name = getattr(args, "preset", None)
        preset = BATCH_PRESETS.get(preset_name or "") if preset_name else None
        engine_override = args.engine or (preset["provider"] if preset else None)
        base_url_override = args.base_url or (preset["base_url"] if preset else None)
        model_override = args.model or (preset["model"] if preset else None)
        overrides = {
            "engine": engine_override,
            "base_url": base_url_override,
            "api_key": args.api_key,
            "model": model_override,
            "batch_size": args.batch_size,
            "timeout": args.timeout,
            "pack_format": args.pack_format if args.pack_format is not None else 15,
            "fill_community": args.fill_community,
            "refine_community": args.refine_community,
            "disable_thinking": getattr(args, "disable_thinking", None),
        }
        settings = resolve_translate_settings(config, instance, overrides)
        if getattr(args, "batch_endpoint", None):
            settings["batch_endpoint"] = args.batch_endpoint
        elif preset:
            settings["batch_endpoint"] = preset["endpoint"]
        if settings["engine"] not in BATCH_PROVIDERS:
            print(
                "Batch API 支持 OpenAI 兼容平台（阿里云百炼 dashscope / 智谱 bigmodel / 硅基流动 siliconflow / 百度千帆 qianfan / openai）"
                f"及 anthropic / gemini，当前引擎：{settings['engine']}",
                file=sys.stderr,
            )
            return 2
        scan = scan_inputs(mods, resourcepacks, instance)
        baseline = fetch_community_baseline(scan, config, Path(settings["cache_dir"]))
        baseline_files = [LangFile(modid, "zh_cn", "community-baseline", data) for modid, data in baseline.items()]
        entries = entries_with_baseline(
            scan, baseline, include_modids_from_args(args), only_modids_from_args(args),
            settings["fill_community"], settings["refine_community"],
        )
        entries.extend(missing_patchouli_entries(scan, only_modids_from_args(args)))
        entries = skip_ignored_entries(entries, config)
        if not entries:
            print("没有待翻译的条目，无需创建 Batch 任务。")
            return 0
        corpus = community_corpus(scan.english, scan.community + baseline_files, scan.reference_only) if settings["refine_community"] else None
        job = prepare_batch_job(entries, settings, corpus=corpus, meta={"instance": str(instance)})
        print(job.summary())
        print(f"JSONL 预览文件：{job.jsonl_path}")
        if args.submit:
            job = submit_batch_job(job, settings)
            print("已提交到云端：" + job.summary())
        return 0

    job_id = getattr(args, "job_id", None)
    if not job_id:
        print("请提供任务 ID（可用 `batch list` 查看）。", file=sys.stderr)
        return 2
    saved_job = load_batch_job(job_id, cache_dir)
    if saved_job is None:
        print(f"找不到 Batch 任务：{job_id}", file=sys.stderr)
        return 1
    overrides = {
        "engine": args.engine or saved_job.provider,
        "base_url": args.base_url or saved_job.base_url,
        "api_key": args.api_key,
        "model": args.model or saved_job.model,
        "timeout": args.timeout,
        "pack_format": 15,
    }
    settings = resolve_translate_settings(config, Path("."), overrides)

    if action == "submit":
        job = submit_batch_job(saved_job, settings)
        print(job.summary())
        return 0
    if action == "status":
        job = poll_batch_job(saved_job, settings)
        print(job.summary())
        return 0
    if action == "cancel":
        job = cancel_batch_job(saved_job, settings)
        print(job.summary())
        return 0
    if action == "collect":
        translations, errors, failed, job = collect_batch_results(saved_job, settings)
        print(job.summary())
        total_ok = sum(len(v) for v in translations.values())
        total_fail = sum(len(v) for v in failed.values())
        print(f"已取回 {total_ok} 条译文（并写入本地条目缓存），失败 {total_fail} 条。")
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(translations, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"译文 JSON 已写出：{out_path}")
        for msg in errors[:10]:
            print(f"  错误：{msg}", file=sys.stderr)
        return 0 if total_ok or not errors else 1
    return 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="只基于英文原文生成 Minecraft 临时 AI 汉化资源包")
    sub = parser.add_subparsers(dest="command", required=True)
    detect = sub.add_parser("detect", help="自动寻找常见 Minecraft 实例")
    detect.set_defaults(func=command_detect)
    config_cmd = sub.add_parser("config", help="查看或生成配置文件")
    config_cmd.add_argument("--init", action="store_true", help="生成默认配置文件")
    config_cmd.set_defaults(func=command_config)
    glossary_cmd = sub.add_parser("glossary", help="查看或联网更新官方术语表")
    glossary_cmd.add_argument("--update", action="store_true", help="从官方语言文件下载并提取术语表")
    glossary_cmd.add_argument("--show", action="store_true", help="列出用户术语表条目")
    glossary_cmd.add_argument("--en-url", default=None, help="英文语言文件 URL（默认官方镜像）")
    glossary_cmd.add_argument("--zh-url", default=None, help="中文语言文件 URL（默认官方镜像）")
    glossary_cmd.add_argument("--timeout", type=int, default=180, help="下载超时（秒）")
    glossary_cmd.set_defaults(func=command_glossary)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--instance", help="Minecraft 实例目录；不填则自动检测")
    common.add_argument("--mods", help="自定义 mods 目录；默认使用实例下的 mods")
    common.add_argument("--resourcepacks", help="可选：资源包目录，用于识别已有 zh_cn 与人工汉化")
    common.add_argument("--interactive", action="store_true", help="检测到多个实例时让你选择")
    common.add_argument("--include-modid", action="append", help="强制纳入被默认过滤的 modid，可重复指定")
    common.add_argument("--only-modid", action="append", help="只处理指定 modid（可重复，也可逗号分隔）")
    scan = sub.add_parser("scan", parents=[common], help="只扫描并统计缺失 key 与人工汉化状态")
    scan.set_defaults(func=command_scan)
    translate = sub.add_parser("translate", parents=[common], help="调用翻译引擎并生成资源包")
    translate.add_argument("--engine", choices=["mymemory", "deepl", "openai", "anthropic", "gemini", "local"], default=None, help="翻译引擎；默认 mymemory（免费）")
    translate.add_argument("--base-url", default=None, help="覆盖当前引擎的 base URL")
    translate.add_argument("--api-key", default=None, help="覆盖当前引擎的 API key")
    translate.add_argument("--model", default=None, help="覆盖当前引擎的模型名")
    translate.add_argument("--output-dir", default=None, help="输出目录；默认写入实例 resourcepacks")
    translate.add_argument("--pack-name", default=None)
    translate.add_argument("--batch-size", type=int, default=None)
    translate.add_argument("--timeout", type=int, default=None)
    translate.add_argument("--delay", type=float, default=None)
    translate.add_argument("--concurrency", type=int, default=None, help="并发翻译线程数（多模型加速），默认 1")
    translate.add_argument("--disable-thinking", action=argparse.BooleanOptionalAction, default=None, help="是否关闭模型的深度思考链（省流提速）；不传则读配置文件")
    translate.add_argument("--pack-format", type=float, default=None, help="资源包格式；默认按实例版本自动检测（1.21.9+ 为小数，如 97.1）")
    translate.add_argument("--yes", action="store_true", help="版本无法识别时强制按 pack_format 15 生成，并在包内标记版本未确认")
    translate.add_argument("--fill-community", action="store_true", default=None, help="检测到人工汉化时仍用 AI 补缺失 key")
    translate.add_argument("--refine-community", action="store_true", default=None, help="用人工汉化作参考语料，仅补缺失 key，不覆盖已有译文（需支持上下文的模型）")
    translate.add_argument(
        "--trust-disabled-packs",
        action="store_true",
        default=None,
        help="把『在 resourcepacks 目录里但未在 options.txt 中启用』的资源包"
             "也算作人工汉化（抵扣缺口）。默认不启用：未启用的包在游戏里并不生效，"
             "抵扣会让摆渡误报『已补全』而玩家看到英文。",
    )
    translate.add_argument(
        "--ignore-disabled-packs",
        action="store_true",
        default=None,
        help="彻底忽略未启用的资源包，连术语语料也不参考。",
    )
    translate.set_defaults(func=command_translate)
    bridge_collect = sub.add_parser(
        "bridge-collect",
        parents=[common],
        help="读取游戏内采集的未命中文本，翻译成摆渡桥外部映射表（游戏内热重载生效）",
    )
    bridge_collect.add_argument("--engine", choices=["mymemory", "deepl", "openai", "anthropic", "gemini", "local"], default=None, help="翻译引擎；默认 mymemory（免费）")
    bridge_collect.add_argument("--base-url", default=None, help="覆盖当前引擎的 base URL")
    bridge_collect.add_argument("--api-key", default=None, help="覆盖当前引擎的 API key")
    bridge_collect.add_argument("--model", default=None, help="覆盖当前引擎的模型名")
    bridge_collect.add_argument("--batch-size", type=int, default=None)
    bridge_collect.add_argument("--timeout", type=int, default=None)
    bridge_collect.add_argument("--delay", type=float, default=None)
    bridge_collect.add_argument("--concurrency", type=int, default=None, help="并发翻译线程数（多模型加速），默认 1")
    bridge_collect.add_argument("--disable-thinking", action=argparse.BooleanOptionalAction, default=None, help="是否关闭模型的深度思考链（省流提速）；不传则读配置文件")
    bridge_collect.add_argument("--pack-format", type=float, default=None, help="仅用于满足内部校验；桥接映射与其无关")
    bridge_collect.set_defaults(func=command_bridge_collect)
    localize = sub.add_parser(
        "localize",
        help="汉化非 Minecraft 游戏（外挂引擎适配器，只产出副本）",
        description="先体检、再翻译、最后写回副本。原游戏一个字节都不动。",
    )
    localize.add_argument("game", nargs="?", default=".", help="游戏目录（含 exe，或已解包的 data/）")
    localize.add_argument("--list-adapters", action="store_true", help="列出已注册的引擎适配器")
    localize.add_argument("--adapter", default=None, help="强制指定适配器，不填则自动识别")
    localize.add_argument("--dry-run", action="store_true", help="只体检并统计条数，不翻译、不写文件")
    localize.add_argument("--include-samples", action="store_true", help="连引擎官方示例剧本一起翻（默认跳过，那不是游戏内容）")
    localize.add_argument("--aes-key", default=None, help="虚幻引擎加密 .pak 的 256 位 AES 密钥（0x+64位十六进制或 Base64）")
    localize.add_argument("--worldbook", action="store_true", help="翻译前先执行轻量剧本预分析，产出并注入 ferry_worldbook.json")
    localize.add_argument("--out", default=None, help="副本输出路径；默认 <游戏名>.cn.exe / <游戏名>.cn")
    localize.add_argument("--engine", choices=["mymemory", "deepl", "openai", "anthropic", "gemini", "local"], default=None, help="翻译引擎；默认 mymemory（免费）")
    localize.add_argument("--base-url", default=None, help="覆盖当前引擎的 base URL")
    localize.add_argument("--api-key", default=None, help="覆盖当前引擎的 API key")
    localize.add_argument("--model", default=None, help="覆盖当前引擎的模型名")
    localize.add_argument("--batch-size", type=int, default=None)
    localize.add_argument("--timeout", type=int, default=None)
    localize.add_argument("--delay", type=float, default=None)
    localize.add_argument("--concurrency", type=int, default=None, help="并发翻译线程数（多模型加速），默认 1")
    localize.add_argument("--disable-thinking", action=argparse.BooleanOptionalAction, default=None, help="是否关闭模型的深度思考链（省流提速）；不传则读配置文件")
    localize.set_defaults(func=command_localize)

    revert = sub.add_parser(
        "revert",
        help="撤销上一次汉化（删副本 / 还原被改的文件），游戏回到原样",
        description=(
            "只撤摆渡自己做过的事：照游戏目录里的 .ferry-undo.json 干活。"
            "没有记录就拒绝，不猜、不清理。还原后逐个校验 md5，对不上会报失败而不是假装成功。"
        ),
    )
    revert.add_argument("game", nargs="?", default=".", help="游戏目录（不是副本目录）")
    revert.add_argument("--dry-run", action="store_true", help="只说会做什么，不动文件")
    revert.set_defaults(func=command_revert)

    fontcheck = sub.add_parser(
        "fontcheck",
        help="只查字库：这个游戏的中文能不能显示出来（不翻译、不改文件）",
        description=(
            "读字体文件的字形表，算 GB2312 一级字（3755 个）的覆盖率。"
            "一级字覆盖日常文本 99% 以上，缺多少直接决定翻完是否满屏方块。"
            "找不到独立字体文件时不会给绿灯 —— 字体可能内嵌在资源包里，静态看不到。"
        ),
    )
    fontcheck.add_argument("path", nargs="?", default=".", help="游戏目录，或单个字体文件（.ttf/.otf/.ttc）")
    fontcheck.add_argument("--level", type=int, choices=[1, 2], default=1, help="用一级字（3755，默认）还是二级字（3008）做判据")
    fontcheck.set_defaults(func=command_fontcheck)

    fontpatch_cmd = sub.add_parser(
        "fontpatch",
        help="为高频引擎（Ren'Py / RM MV/MZ/Ace / Kirikiri / Godot / 缺字 TTF）一键注入中文字体回退",
    )
    fontpatch_cmd.add_argument("game", nargs="?", default=".", help="游戏目录")
    fontpatch_cmd.add_argument("--engine", default="auto", help="引擎名（auto/renpy/rpgmaker/rpgmaker_ace/kirikiri/godot/generic）")
    fontpatch_cmd.add_argument("--font", default=None, help="指定中文字体文件（.ttf/.otf）；默认优先选摆渡 fonts/ 或系统 CJK 字体")
    fontpatch_cmd.add_argument("--dry-run", action="store_true", help="预演模式，不实际写文件")
    fontpatch_cmd.set_defaults(func=command_fontpatch)

    export_patch_cmd = sub.add_parser(
        "export-patch",
        help="一键导出纯净可分享的汉化补丁 ZIP（仅含补丁差异 + 自动安装/还原脚本，不含原版游戏大文件）",
    )
    export_patch_cmd.add_argument("game", nargs="?", default=".", help="已汉化或已提取文本的游戏目录")
    export_patch_cmd.add_argument("--out", default=None, help="输出 ZIP 路径；默认放在游戏同级目录")
    export_patch_cmd.add_argument("--no-source", action="store_true", help="不附带 ferry_tl.json / ferry_tl.tsv 译文协作文件")
    export_patch_cmd.set_defaults(func=command_export_patch)

    deps = sub.add_parser(
        "deps",
        help="查看/安装汉化依赖（有些游戏的文本改动需要外部工具）",
        description=(
            "汉化依赖不是摆渡的依赖，是**某些游戏**的依赖。"
            "典型例子：HSP 游戏按 Shift-JIS 解码文本，要编 DLL 代理才能显示中文，那需要编译器。"
            "不装的话，那类游戏会明确报「缺依赖」，其它游戏完全不受影响。"
        ),
    )
    deps.add_argument("dep", nargs="?", default=None, help="要安装的依赖 id（不填则只列出状态）")
    deps.add_argument("--install", action="store_true", help="真的下载安装；不加这个只显示会做什么")
    deps.add_argument("--yes", action="store_true", help="跳过确认（非交互环境必须显式给出）")
    deps.set_defaults(func=command_deps)

    batch = sub.add_parser(
        "batch",
        parents=[common],
        help="官方 Batch API 开放接口（5 折异步批量：prepare/submit/list/status/collect/cancel）",
    )
    batch.add_argument("batch_action", choices=["list", "prepare", "submit", "status", "collect", "cancel"], help="要执行的 Batch 操作")
    batch.add_argument("job_id", nargs="?", default=None, help="本地任务 ID（submit/status/collect/cancel 需要）")
    batch.add_argument("--preset", choices=list(BATCH_PRESETS.keys()), default=None, help="国内/国际 Batch 平台预设（dashscope/bigmodel/siliconflow/qianfan/xai/openai/anthropic/gemini）")
    batch.add_argument("--engine", choices=["openai", "anthropic", "gemini"], default=None, help="Batch 协议类型")
    batch.add_argument("--base-url", default=None, help="覆盖接口地址")
    batch.add_argument("--batch-endpoint", default=None, help="覆盖 Batch endpoint 路径（智谱为 /v4/chat/completions）")
    batch.add_argument("--api-key", default=None, help="覆盖 API Key")
    batch.add_argument("--model", default=None, help="覆盖模型名")
    batch.add_argument("--batch-size", type=int, default=None)
    batch.add_argument("--timeout", type=int, default=None)
    batch.add_argument("--pack-format", type=float, default=None)
    batch.add_argument("--fill-community", action="store_true", default=None)
    batch.add_argument("--refine-community", action="store_true", default=None)
    batch.add_argument("--disable-thinking", action=argparse.BooleanOptionalAction, default=None)
    batch.add_argument("--submit", action="store_true", help="prepare 后直接提交到云端（默认仅 0 费用生成预览 JSONL）")
    batch.add_argument("--out", default=None, help="collect 时顺便导出完整译文 JSON 的路径")
    batch.set_defaults(func=command_batch)

    verify_note = sub.add_parser(
        "verify-note",
        help="登记用户自己进游戏确认过的实机结论（人工标注，非自动验证）",
    )
    verify_note.add_argument("game", nargs="?", default=".", help="游戏目录")
    verify_note.add_argument(
        "--status", choices=STATUSES, default=None,
        help="ok=成功 / partial=部分成功 / extract_only=只提取 / unknown=不清楚 / broken=启动失败/闪退",
    )
    verify_note.add_argument("--label", default=None, help="游戏别名，便于列表里认出来")
    verify_note.add_argument("--note", default=None, help="备注，例如「菜单还是英文」")
    verify_note.add_argument("--engine", default=None, help="引擎名，仅作标注")
    verify_note.add_argument(
        "--alias", action="append", default=[],
        help="额外路径（可重复），下探后的游戏根 / 副本目录也能命中",
    )
    verify_note.add_argument("--list", action="store_true", help="列出全部标注")
    verify_note.add_argument("--remove", action="store_true", help="移除该目录的标注")
    verify_note.set_defaults(func=command_verify_note)
    return parser
