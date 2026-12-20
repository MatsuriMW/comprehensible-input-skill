#!/usr/bin/env python3
"""Manage learner profiles, output format preferences, and word tracking."""

import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

VALID_FORMATS = ("html", "pdf", "obsidian", "chat")
VALID_GLOSS_STYLES = ("en_then_zh", "en_only", "bilingual")

LEVEL_ALIASES: Dict[str, Tuple[str, str]] = {
    # A1
    "a1": ("A1", "CEFR A1"),
    "小学": ("A1", "小学"),
    "入门": ("A1", "入门"),
    # A2
    "a2": ("A2", "CEFR A2"),
    "初中": ("A2", "初中"),
    "中考": ("A2", "中考"),
    "ket": ("A2", "KET"),
    # B1
    "b1": ("B1", "CEFR B1"),
    "高中": ("B1", "高中"),
    "高考": ("B1", "高考"),
    "pet": ("B1", "PET"),
    "四级门槛": ("B1", "四级门槛"),
    # B2
    "b2": ("B2", "CEFR B2"),
    "cet4": ("B2", "CET-4 / 四级"),
    "cet-4": ("B2", "CET-4 / 四级"),
    "四级": ("B2", "CET-4 / 四级"),
    "cet6": ("B2", "CET-6 / 六级"),
    "cet-6": ("B2", "CET-6 / 六级"),
    "六级": ("B2", "CET-6 / 六级"),
    "ielts6": ("B2", "IELTS 6.0"),
    "ielts6.5": ("B2", "IELTS 6.5"),
    "雅思6": ("B2", "雅思 6.0"),
    "雅思6.5": ("B2", "雅思 6.5"),
    "fce": ("B2", "FCE"),
    # C1
    "c1": ("C1", "CEFR C1"),
    "ielts7": ("C1", "IELTS 7.0"),
    "ielts7.5": ("C1", "IELTS 7.5"),
    "雅思7": ("C1", "雅思 7.0"),
    "雅思7.5": ("C1", "雅思 7.5"),
    "toefl": ("C1", "TOEFL / 托福"),
    "托福": ("C1", "TOEFL / 托福"),
    "cae": ("C1", "CAE"),
    "外刊": ("C1", "外刊"),
    # C2
    "c2": ("C2", "CEFR C2"),
    "gre": ("C2", "GRE"),
    "ielts8": ("C2", "IELTS 8.0+"),
    "雅思8": ("C2", "雅思 8.0+"),
    "cpe": ("C2", "CPE"),
    "原版深度": ("C2", "原版深度"),
}


def get_config_dir(override: Optional[str] = None) -> Path:
    if override:
        return Path(override).expanduser()
    env = os.environ.get("CI_CONFIG_DIR")
    if env:
        return Path(env).expanduser()
    return Path("~/.config/comprehensible-input").expanduser()


def _config_path(cfg_dir: Path) -> Path:
    return cfg_dir / "config.json"


def _profiles_dir(cfg_dir: Path) -> Path:
    return cfg_dir / "profiles"


def _profile_path(cfg_dir: Path, profile_id: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", profile_id):
        raise ValueError(f"Invalid profile id: {profile_id!r} (use letters, digits, _ or -)")
    return _profiles_dir(cfg_dir) / f"{profile_id}.json"


def _read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    tmp.replace(path)


def load_config(cfg_dir: Path) -> Dict[str, Any]:
    defaults = {
        "active_profile": "self",
        "short_word_threshold": 400,
        "default_out_dir": "~/Documents/Comprehensible-Input",
        "obsidian_dir": None,
        "obsidian_wikilinks": [],
        "flashcard_adapter": "generic",
    }
    cfg = _read_json(_config_path(cfg_dir), dict(defaults))
    for k, v in defaults.items():
        cfg.setdefault(k, v)
    return cfg


VOCAB_ZIPF_ANCHORS: List[Tuple[int, float]] = [
    (500, 5.05),
    (800, 4.85),    # A1
    (1800, 4.35),   # A2 / 中考
    (3500, 3.95),   # B1 / 高考
    (4500, 3.76),   # CET-4 / 四级
    (6000, 3.55),   # B2 / IELTS 6.0
    (6500, 3.50),   # CET-6 / 六级 / IELTS 6.5
    (10000, 3.15),  # C1 / TOEFL / IELTS 7-7.5
    (16000, 2.75),  # C2 / GRE
    (25000, 2.40),
]

ALIAS_DEFAULT_VOCAB: Dict[str, int] = {
    "a1": 800, "小学": 800, "入门": 800,
    "a2": 1800, "初中": 1800, "中考": 1800, "ket": 1800,
    "b1": 3500, "高中": 3500, "高考": 3500, "pet": 3500, "四级门槛": 3500,
    "cet4": 4500, "cet-4": 4500, "四级": 4500,
    "b2": 6000, "fce": 6000, "ielts6": 6000, "雅思6": 6000,
    "cet6": 6500, "cet-6": 6500, "六级": 6500, "ielts6.5": 6500, "雅思6.5": 6500,
    "c1": 10000, "ielts7": 10000, "ielts7.5": 10000, "雅思7": 10000, "雅思7.5": 10000,
    "toefl": 10000, "托福": 10000, "cae": 10000, "外刊": 10000,
    "c2": 16000, "gre": 16000, "ielts8": 16000, "雅思8": 16000, "cpe": 16000, "原版深度": 16000,
}


def clamp_vocab_size(vocab_size: int) -> int:
    return max(500, min(25000, int(vocab_size)))


def vocab_size_to_zipf(vocab_size: int) -> float:
    """Piecewise linear interpolation from estimated reading vocabulary size to Zipf cutoff."""
    v = clamp_vocab_size(vocab_size)
    for i in range(len(VOCAB_ZIPF_ANCHORS) - 1):
        v0, z0 = VOCAB_ZIPF_ANCHORS[i]
        v1, z1 = VOCAB_ZIPF_ANCHORS[i + 1]
        if v0 <= v <= v1:
            t = (v - v0) / (v1 - v0)
            return round(z0 + t * (z1 - z0), 2)
    return VOCAB_ZIPF_ANCHORS[-1][1]


def vocab_size_to_cefr(vocab_size: int) -> str:
    v = clamp_vocab_size(vocab_size)
    if v < 1300:
        return "A1"
    if v < 2600:
        return "A2"
    if v < 4200:
        return "B1"
    if v < 8000:
        return "B2"
    if v < 13000:
        return "C1"
    return "C2"


def default_vocab_for_alias(raw: str) -> int:
    key = re.sub(r"\s+", "", raw.strip().lower())
    if key in ALIAS_DEFAULT_VOCAB:
        return ALIAS_DEFAULT_VOCAB[key]
    level, _ = normalize_level(raw)
    return ALIAS_DEFAULT_VOCAB[level.lower()]


def normalize_level(raw: str) -> Tuple[str, str]:
    key = re.sub(r"\s+", "", raw.strip().lower())
    if key in LEVEL_ALIASES:
        return LEVEL_ALIASES[key]
    raise ValueError(
        f"Unknown level alias: {raw!r}. Supported CEFR levels: A1-C2 "
        "(or 中考/高考/四级/六级/雅思6.5/托福/GRE etc.)."
    )


def parse_formats(raw: str) -> List[str]:
    out: List[str] = []
    for part in raw.split(","):
        tok = part.strip().lower()
        if not tok:
            continue
        if tok not in VALID_FORMATS:
            raise ValueError(f"Invalid format {tok!r}; choose from {', '.join(VALID_FORMATS)}")
        if tok not in out:
            out.append(tok)
    if not out:
        raise ValueError("No valid output formats provided")
    return out


def parse_words(raw: Optional[str]) -> List[str]:
    if not raw:
        return []
    out: List[str] = []
    seen = set()
    for part in raw.split(","):
        w = part.strip().lower()
        if w and w not in seen:
            seen.add(w)
            out.append(w)
    return out


def resolve_profile_id(cfg_dir: Path, profile_id: Optional[str]) -> str:
    if profile_id:
        return profile_id
    return load_config(cfg_dir)["active_profile"]


def load_profile(cfg_dir: Path, profile_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    pid = resolve_profile_id(cfg_dir, profile_id)
    p = _profile_path(cfg_dir, pid)
    if not p.exists():
        return None
    return _read_json(p, None)


def save_profile(cfg_dir: Path, profile: Dict[str, Any]) -> None:
    _write_json(_profile_path(cfg_dir, profile["id"]), profile)


def cmd_list(args: argparse.Namespace) -> int:
    cfg_dir = get_config_dir(args.config_dir)
    cfg = load_config(cfg_dir)
    active = cfg["active_profile"]
    pdir = _profiles_dir(cfg_dir)
    profiles = []
    if pdir.exists():
        for f in sorted(pdir.glob("*.json")):
            data = _read_json(f, None)
            if isinstance(data, dict) and data.get("id"):
                profiles.append(
                    {
                        "id": data["id"],
                        "name": data.get("name", data["id"]),
                        "role": data.get("role", "self"),
                        "level": data.get("level", "B2"),
                        "vocab_size": data.get("vocab_size"),
                        "exam_alias": data.get("exam_alias", ""),
                        "output_prefs": data.get("output_prefs", {"short": None, "long": None}),
                        "active": data["id"] == active,
                    }
                )
    if args.json:
        print(json.dumps({"active_profile": active, "profiles": profiles}, ensure_ascii=False, indent=2))
        return 0
    if not profiles:
        print("No profiles found. Run `profile_mgr.py init ...` to create one.")
        return 0
    for p in profiles:
        mark = "*" if p["active"] else " "
        vtxt = f" | ~{p['vocab_size']}w" if p.get("vocab_size") else ""
        print(
            f"[{mark}] {p['id']} | {p['name']} ({p['role']}) | "
            f"{p['level']} ({p['exam_alias']}){vtxt} | prefs={p['output_prefs']}"
        )
    return 0


def cmd_get(args: argparse.Namespace) -> int:
    cfg_dir = get_config_dir(args.config_dir)
    pid = resolve_profile_id(cfg_dir, args.profile)
    prof = load_profile(cfg_dir, pid)
    if prof is None:
        payload = {"exists": False, "requested_profile": pid, "config_dir": str(cfg_dir)}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    payload = {"exists": True, "profile": prof}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        vtxt = f" | Vocab: ~{prof['vocab_size']}" if prof.get("vocab_size") else ""
        print(
            f"{prof['id']} ({prof['name']}, {prof['role']}) | Level: {prof['level']} ({prof.get('exam_alias', '')}){vtxt}\n"
            f"Short prefs (<= {prof.get('short_word_threshold', 400)}w): {prof.get('output_prefs', {}).get('short')}\n"
            f"Long prefs (> {prof.get('short_word_threshold', 400)}w): {prof.get('output_prefs', {}).get('long')}\n"
            f"Bionic: {prof.get('bionic')} | Gloss style: {prof.get('gloss_style')}\n"
            f"Known words: {len(prof.get('known_words', []))} | Stumbled words: {len(prof.get('stumbled_words', {}))}"
        )
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    cfg_dir = get_config_dir(args.config_dir)
    if not args.level and args.vocab_size is None:
        raise ValueError("Provide at least one of --level or --vocab-size.")
    if args.level:
        level, alias = normalize_level(args.level)
        vocab_size = clamp_vocab_size(args.vocab_size) if args.vocab_size is not None else default_vocab_for_alias(args.level)
    else:
        vocab_size = clamp_vocab_size(args.vocab_size)
        level = vocab_size_to_cefr(vocab_size)
        alias = f"约 {vocab_size} 词"
    existing = load_profile(cfg_dir, args.profile)
    if existing:
        existing["name"] = args.name
        existing["role"] = args.role
        existing["level"] = level
        existing["exam_alias"] = alias
        existing["vocab_size"] = vocab_size
        existing["short_word_threshold"] = args.short_threshold
        prof = existing
    else:
        prof = {
            "id": args.profile,
            "name": args.name,
            "role": args.role,
            "level": level,
            "exam_alias": alias,
            "vocab_size": vocab_size,
            "short_word_threshold": args.short_threshold,
            "output_prefs": {"short": None, "long": None},
            "bionic": {"enabled": True, "fixation": 0.4, "saccade": 1},
            "gloss_style": "en_then_zh",
            "known_words": [],
            "stumbled_words": {},
            "reading_history": [],
        }
    save_profile(cfg_dir, prof)
    cfg = load_config(cfg_dir)
    if args.activate or not _config_path(cfg_dir).exists():
        cfg["active_profile"] = args.profile
        cfg["short_word_threshold"] = args.short_threshold
        _write_json(_config_path(cfg_dir), cfg)
    print(json.dumps({"ok": True, "profile": prof, "active_profile": cfg["active_profile"]}, ensure_ascii=False, indent=2))
    return 0


def cmd_switch(args: argparse.Namespace) -> int:
    cfg_dir = get_config_dir(args.config_dir)
    prof = load_profile(cfg_dir, args.profile)
    if prof is None:
        print(f"Error: profile {args.profile!r} does not exist.", file=sys.stderr)
        return 1
    cfg = load_config(cfg_dir)
    cfg["active_profile"] = args.profile
    _write_json(_config_path(cfg_dir), cfg)
    print(json.dumps({"ok": True, "active_profile": args.profile}, ensure_ascii=False))
    return 0


def cmd_set_prefs(args: argparse.Namespace) -> int:
    cfg_dir = get_config_dir(args.config_dir)
    pid = resolve_profile_id(cfg_dir, args.profile)
    prof = load_profile(cfg_dir, pid)
    if prof is None:
        print(f"Error: profile {pid!r} does not exist.", file=sys.stderr)
        return 1
    prefs = prof.setdefault("output_prefs", {"short": None, "long": None})
    if args.short is not None:
        prefs["short"] = parse_formats(args.short)
    if args.long is not None:
        prefs["long"] = parse_formats(args.long)
    bionic = prof.setdefault("bionic", {"enabled": True, "fixation": 0.4, "saccade": 1})
    if args.fixation is not None:
        if not (0.0 <= args.fixation <= 0.7):
            print("Error: --fixation must be between 0.0 and 0.7", file=sys.stderr)
            return 1
        bionic["fixation"] = round(args.fixation, 2)
        bionic["enabled"] = args.fixation > 0
    if args.saccade is not None:
        bionic["saccade"] = args.saccade
    if args.gloss_style is not None:
        prof["gloss_style"] = args.gloss_style
    if args.vocab_size is not None:
        prof["vocab_size"] = clamp_vocab_size(args.vocab_size)
        prof["level"] = vocab_size_to_cefr(prof["vocab_size"])
        if str(prof.get("exam_alias", "")).startswith("约 "):
            prof["exam_alias"] = f"约 {prof['vocab_size']} 词"
    if args.adjust_vocab is not None:
        base_v = int(prof.get("vocab_size") or default_vocab_for_alias(prof.get("level", "B2")))
        prof["vocab_size"] = clamp_vocab_size(base_v + args.adjust_vocab)
        prof["level"] = vocab_size_to_cefr(prof["vocab_size"])
        if str(prof.get("exam_alias", "")).startswith("约 "):
            prof["exam_alias"] = f"约 {prof['vocab_size']} 词"
    save_profile(cfg_dir, prof)
    print(
        json.dumps(
            {
                "ok": True,
                "id": pid,
                "level": prof["level"],
                "vocab_size": prof.get("vocab_size"),
                "output_prefs": prefs,
                "bionic": bionic,
                "gloss_style": prof["gloss_style"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_mark(args: argparse.Namespace) -> int:
    cfg_dir = get_config_dir(args.config_dir)
    pid = resolve_profile_id(cfg_dir, args.profile)
    prof = load_profile(cfg_dir, pid)
    if prof is None:
        print(f"Error: profile {pid!r} does not exist.", file=sys.stderr)
        return 1
    today = dt.date.today().isoformat()
    known = set(prof.get("known_words", []))
    stumbled: Dict[str, Dict[str, Any]] = prof.setdefault("stumbled_words", {})

    added_known = []
    graduated = []
    for w in parse_words(args.known):
        known.add(w)
        added_known.append(w)
        if w in stumbled:
            graduated.append(w)
            stumbled.pop(w, None)

    added_stumbled = []
    for w in parse_words(args.stumbled):
        known.discard(w)
        entry = stumbled.get(w, {"count": 0, "first_seen": today, "last_seen": today, "contexts": []})
        entry["count"] = int(entry.get("count", 0)) + 1
        entry["last_seen"] = today
        if args.context:
            ctxs = entry.setdefault("contexts", [])
            if args.context not in ctxs:
                ctxs.append(args.context)
            entry["contexts"] = ctxs[-3:]
        stumbled[w] = entry
        added_stumbled.append(w)

    prof["known_words"] = sorted(known)
    prof["stumbled_words"] = stumbled
    save_profile(cfg_dir, prof)
    print(
        json.dumps(
            {
                "ok": True,
                "id": pid,
                "added_known": added_known,
                "graduated_from_stumbled": graduated,
                "added_stumbled": added_stumbled,
                "known_total": len(prof["known_words"]),
                "stumbled_total": len(stumbled),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_log_reading(args: argparse.Namespace) -> int:
    cfg_dir = get_config_dir(args.config_dir)
    pid = resolve_profile_id(cfg_dir, args.profile)
    prof = load_profile(cfg_dir, pid)
    if prof is None:
        print(f"Error: profile {pid!r} does not exist.", file=sys.stderr)
        return 1
    hist = prof.setdefault("reading_history", [])
    entry = {
        "date": dt.date.today().isoformat(),
        "title": args.title,
        "word_count": args.word_count,
        "coverage": round(args.coverage, 2),
        "mode": args.mode,
    }
    if args.source:
        entry["source"] = args.source
    hist.append(entry)
    prof["reading_history"] = hist[-100:]
    save_profile(cfg_dir, prof)
    print(json.dumps({"ok": True, "id": pid, "entry": entry, "history_total": len(prof["reading_history"])}, ensure_ascii=False, indent=2))
    return 0


def cmd_config(args: argparse.Namespace) -> int:
    cfg_dir = get_config_dir(args.config_dir)
    cfg = load_config(cfg_dir)
    changed = False
    if args.out_dir is not None:
        cfg["default_out_dir"] = args.out_dir
        changed = True
    if args.obsidian_dir is not None:
        cfg["obsidian_dir"] = args.obsidian_dir or None
        changed = True
    if args.obsidian_wikilinks is not None:
        links = [x.strip() for x in args.obsidian_wikilinks.split(",") if x.strip()]
        cfg["obsidian_wikilinks"] = links
        changed = True
    if args.flashcard_adapter is not None:
        cfg["flashcard_adapter"] = args.flashcard_adapter
        changed = True
    if args.short_threshold is not None:
        cfg["short_word_threshold"] = args.short_threshold
        changed = True
    if changed:
        _write_json(_config_path(cfg_dir), cfg)
    if args.json or changed:
        print(json.dumps(cfg, ensure_ascii=False, indent=2))
    else:
        print(
            f"active_profile: {cfg['active_profile']}\n"
            f"short_word_threshold: {cfg['short_word_threshold']}\n"
            f"default_out_dir: {cfg['default_out_dir']}\n"
            f"obsidian_dir: {cfg['obsidian_dir']}\n"
            f"obsidian_wikilinks: {cfg['obsidian_wikilinks']}\n"
            f"flashcard_adapter: {cfg['flashcard_adapter']}"
        )
    return 0


def cmd_export_anki(args: argparse.Namespace) -> int:
    cfg_dir = get_config_dir(args.config_dir)
    pid = resolve_profile_id(cfg_dir, args.profile)
    prof = load_profile(cfg_dir, pid)
    if prof is None:
        print(f"Error: profile {pid!r} does not exist.", file=sys.stderr)
        return 1
    items = []
    for word, meta in prof.get("stumbled_words", {}).items():
        cnt = int(meta.get("count", 0))
        if cnt >= args.min_count:
            items.append((word, " | ".join(meta.get("contexts", [])), cnt, meta.get("last_seen", "")))
    items.sort(key=lambda x: (-x[2], x[0]))

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Word", "Context", "StumbleCount", "LastSeen"])
    writer.writerows(items)
    content = buf.getvalue()

    if args.out:
        out_path = Path(args.out).expanduser()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(content, encoding="utf-8")
        print(json.dumps({"ok": True, "out": str(out_path), "rows": len(items)}, ensure_ascii=False))
    else:
        sys.stdout.write(content)
    return 0


def compute_stats(prof: Dict[str, Any]) -> Dict[str, Any]:
    hist = prof.get("reading_history", []) or []
    total_readings = len(hist)
    total_words = sum(int(h.get("word_count", 0) or 0) for h in hist)
    covs = [float(h["coverage"]) for h in hist if h.get("coverage") is not None]
    avg_cov = round(sum(covs) / len(covs), 2) if covs else None
    stumbled = prof.get("stumbled_words", {}) or {}
    top_stumbled = sorted(
        [{"word": w, "count": int(m.get("count", 1))} for w, m in stumbled.items()],
        key=lambda x: (-x["count"], x["word"]),
    )[:8]
    known = list(prof.get("known_words", []) or [])
    return {
        "id": prof["id"],
        "name": prof.get("name", prof["id"]),
        "level": prof.get("level", "B2"),
        "exam_alias": prof.get("exam_alias", ""),
        "vocab_size": prof.get("vocab_size") or default_vocab_for_alias(prof.get("level", "B2")),
        "total_readings": total_readings,
        "total_words_read": total_words,
        "avg_coverage": avg_cov,
        "known_count": len(known),
        "stumbled_active_count": len(stumbled),
        "recent_known": known[-8:],
        "top_stumbled": top_stumbled,
        "recent_readings": list(reversed(hist[-3:])),
    }


def cmd_stats(args: argparse.Namespace) -> int:
    cfg_dir = get_config_dir(args.config_dir)
    pid = resolve_profile_id(cfg_dir, args.profile)
    prof = load_profile(cfg_dir, pid)
    if prof is None:
        print(f"Error: profile {pid!r} does not exist.", file=sys.stderr)
        return 1
    st = compute_stats(prof)
    if args.json:
        print(json.dumps(st, ensure_ascii=False, indent=2))
    else:
        cov_txt = f"{st['avg_coverage']}%" if st["avg_coverage"] is not None else "—"
        print(
            f"{st['name']} ({st['level']} · {st['exam_alias']} · ~{st['vocab_size']} 词)\n"
            f"累计已读：{st['total_readings']} 篇 · {st['total_words_read']:,} 词 · 平均覆盖率 {cov_txt}\n"
            f"词汇追踪：已标熟 {st['known_count']} · 待复现卡壳 {st['stumbled_active_count']}"
        )
        if st["top_stumbled"]:
            print("高频待复现：" + ", ".join(f"{x['word']}×{x['count']}" for x in st["top_stumbled"][:5]))
    return 0


def cmd_candidates(args: argparse.Namespace) -> int:
    cfg_dir = get_config_dir(args.config_dir)
    pid = resolve_profile_id(cfg_dir, args.profile)
    prof = load_profile(cfg_dir, pid)
    if prof is None:
        print(f"Error: profile {pid!r} does not exist.", file=sys.stderr)
        return 1
    items = []
    for word, meta in prof.get("stumbled_words", {}).items():
        cnt = int(meta.get("count", 0))
        if cnt >= args.min_count:
            items.append(
                {
                    "word": word,
                    "count": cnt,
                    "first_seen": meta.get("first_seen"),
                    "last_seen": meta.get("last_seen"),
                    "contexts": meta.get("contexts", []),
                }
            )
    items.sort(key=lambda x: (-x["count"], x["word"]))
    print(json.dumps({"id": pid, "min_count": args.min_count, "candidates": items}, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Comprehensible Input learner profile manager")
    parser.add_argument("--config-dir", help="Override config directory (default: ~/.config/comprehensible-input)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List all profiles")
    p_list.add_argument("--json", action="store_true")
    p_list.set_defaults(func=cmd_list)

    p_get = sub.add_parser("get", help="Get active or named profile")
    p_get.add_argument("--profile")
    p_get.add_argument("--json", action="store_true")
    p_get.set_defaults(func=cmd_get)

    p_init = sub.add_parser("init", help="Create or update a profile")
    p_init.add_argument("--profile", required=True)
    p_init.add_argument("--name", required=True)
    p_init.add_argument("--role", choices=("self", "student"), default="self")
    p_init.add_argument("--level", help="CEFR A1-C2 or exam alias (optional if --vocab-size is given)")
    p_init.add_argument("--vocab-size", type=int, help="Estimated reading vocabulary size (500-25000)")
    p_init.add_argument("--short-threshold", type=int, default=400)
    p_init.add_argument("--activate", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_switch = sub.add_parser("switch", help="Switch active profile")
    p_switch.add_argument("--profile", required=True)
    p_switch.set_defaults(func=cmd_switch)

    p_prefs = sub.add_parser("set-prefs", help="Save output format & bionic preferences")
    p_prefs.add_argument("--profile")
    p_prefs.add_argument("--short", help="Comma-separated formats: html,pdf,obsidian,chat")
    p_prefs.add_argument("--long", help="Comma-separated formats: html,pdf,obsidian,chat")
    p_prefs.add_argument("--fixation", type=float)
    p_prefs.add_argument("--saccade", type=int, choices=(1, 2, 3))
    p_prefs.add_argument("--gloss-style", choices=VALID_GLOSS_STYLES)
    p_prefs.add_argument("--vocab-size", type=int, help="Set exact estimated reading vocab size (500-25000)")
    p_prefs.add_argument("--adjust-vocab", type=int, help="Nudge vocab size relatively, e.g. -500 or 800")
    p_prefs.set_defaults(func=cmd_set_prefs)

    p_mark = sub.add_parser("mark", help="Mark known or stumbled words")
    p_mark.add_argument("--profile")
    p_mark.add_argument("--known", help="Comma-separated mastered words")
    p_mark.add_argument("--stumbled", help="Comma-separated stumbled words")
    p_mark.add_argument("--context", help="Optional sentence or source note")
    p_mark.set_defaults(func=cmd_mark)

    p_log = sub.add_parser("log-reading", help="Append a completed reading session to history")
    p_log.add_argument("--profile")
    p_log.add_argument("--title", required=True)
    p_log.add_argument("--word-count", type=int, required=True)
    p_log.add_argument("--coverage", type=float, required=True)
    p_log.add_argument("--mode", required=True)
    p_log.add_argument("--source")
    p_log.set_defaults(func=cmd_log_reading)

    p_cfg = sub.add_parser("config", help="View or update global tool configuration")
    p_cfg.add_argument("--out-dir", help="Default output dir for html/pdf")
    p_cfg.add_argument("--obsidian-dir", help="Default Obsidian output directory")
    p_cfg.add_argument("--obsidian-wikilinks", help="Comma-separated header wikilinks (no brackets)")
    p_cfg.add_argument("--flashcard-adapter", choices=("generic", "vault-flashcard"))
    p_cfg.add_argument("--short-threshold", type=int)
    p_cfg.add_argument("--json", action="store_true")
    p_cfg.set_defaults(func=cmd_config)

    p_anki = sub.add_parser("export-anki", help="Export recurring stumbled words to Anki-ready CSV")
    p_anki.add_argument("--profile")
    p_anki.add_argument("--min-count", type=int, default=2)
    p_anki.add_argument("--out", help="Output CSV path (default: stdout)")
    p_anki.set_defaults(func=cmd_export_anki)

    p_stats = sub.add_parser("stats", help="Show cumulative reading progress and vocabulary stats")
    p_stats.add_argument("--profile")
    p_stats.add_argument("--json", action="store_true")
    p_stats.set_defaults(func=cmd_stats)

    p_cand = sub.add_parser("candidates", help="List recurring stumbled words for flashcard review")
    p_cand.add_argument("--profile")
    p_cand.add_argument("--min-count", type=int, default=2)
    p_cand.set_defaults(func=cmd_candidates)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
