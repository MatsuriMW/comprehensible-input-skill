#!/usr/bin/env python3
"""Deterministic Bionic Reading + i+1 gloss renderer (html, pdf, obsidian, chat)."""

import argparse
import datetime as dt
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import profile_mgr  # noqa: E402

SUP_DIGITS = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def find_chromium() -> Optional[str]:
    env_bin = os.environ.get("CI_CHROME_BIN")
    if env_bin is not None:
        if env_bin.strip().lower() in ("", "none", "off"):
            return None
        p = Path(env_bin).expanduser()
        return str(p) if p.is_file() and os.access(p, os.X_OK) else None

    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "msedge", "chrome"):
        found = shutil.which(name)
        if found:
            return found

    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates.append(str(Path(local_app_data) / "Google" / "Chrome" / "Application" / "chrome.exe"))
        candidates.append(str(Path(local_app_data) / "Microsoft" / "Edge" / "Application" / "msedge.exe"))
    for c in candidates:
        p = Path(c)
        if p.is_file():
            return str(p)
    return None


def _safe_json_for_script(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")


def _safe_href(url: str) -> str:
    u = (url or "").strip()
    if u.startswith(("http://", "https://", "mailto:", "#", "/")):
        return u
    return "#"


# Match protected spans first so they are never bionic-bolded
PROTECTED_PAT = re.compile(
    r"(`[^`]+`)"                                         # 1: inline code
    r"|(!\[[^\]]*\]\([^)]+\))"                           # 2: markdown image ![alt](url)
    r"|(\[([^\]]+)\]\(([^)]+)\))"                        # 3,4,5: markdown link [text](url)
    r"|(https?://[^\s<>)\]]+)"                           # 6: bare URL
    r"|([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})" # 7: email
    r"|(&[A-Za-z0-9#]+;)"                                # 8: HTML entity
)
TOKEN_WORD_PAT = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*")


def to_sup(n: int) -> str:
    return str(n).translate(SUP_DIGITS)


def fixation_len(word_len: int, fixation: float = 0.4) -> int:
    if fixation <= 0 or word_len <= 0:
        return 0
    if word_len == 1:
        return 1 if fixation >= 0.4 else 0
    if word_len == 2:
        return 1
    if word_len == 3:
        return 2 if fixation >= 0.55 else 1
    return max(2, min(word_len - 1, math.ceil(word_len * fixation)))


def split_bionic_segment(seg: str, fixation: float) -> Tuple[str, str]:
    k = fixation_len(len(seg), fixation)
    return seg[:k], seg[k:]


def format_word_token(
    token: str,
    word_idx: int,
    fixation: float,
    saccade: int,
    wrap_fn: Callable[[str, str, str], str],
    bionic_enabled: bool = True,
) -> str:
    """Format one English word token (handles hyphens and contractions/possessives)."""
    apply_bionic = bionic_enabled and fixation > 0 and (word_idx % max(1, saccade) == 0)
    if not apply_bionic:
        return wrap_fn("", token, token)

    # Split hyphenated parts while preserving hyphens
    if "-" in token:
        out_parts: List[str] = []
        for piece in re.split(r"(-)", token):
            if piece == "-" or not piece:
                out_parts.append(piece)
            else:
                out_parts.append(_format_simple_word(piece, fixation, wrap_fn))
        return "".join(out_parts)
    return _format_simple_word(token, fixation, wrap_fn)


def _format_simple_word(
    piece: str,
    fixation: float,
    wrap_fn: Callable[[str, str, str], str],
) -> str:
    # Contraction / possessive: bold prefix of stem before apostrophe
    m = re.fullmatch(r"([A-Za-z]+)([’'][A-Za-z]+)", piece)
    if m:
        stem, suffix = m.group(1), m.group(2)
        bf, br = split_bionic_segment(stem, fixation)
        return wrap_fn(bf, br + suffix, piece)
    if not piece.isascii() or not piece.isalpha():
        return piece
    bf, br = split_bionic_segment(piece, fixation)
    return wrap_fn(bf, br, piece)


def _tokenize_plain_segment(
    text: str,
    start_idx: int,
    fixation: float,
    saccade: int,
    wrap_fn: Callable[[str, str, str], str],
    escape_fn: Callable[[str], str],
    bionic_enabled: bool = True,
) -> Tuple[str, int]:
    """Apply bionic formatting only to pure ASCII English word tokens inside a plain segment."""
    out: List[str] = []
    pos = 0
    idx = start_idx
    for m in TOKEN_WORD_PAT.finditer(text):
        if m.start() > pos:
            out.append(escape_fn(text[pos : m.start()]))
        tok = m.group(0)
        # Check whether token is immediately attached to digits (e.g. "v2", "3D", "UTF8")
        left_ch = text[m.start() - 1] if m.start() > 0 else ""
        right_ch = text[m.end()] if m.end() < len(text) else ""
        if (left_ch.isdigit()) or (right_ch.isdigit()):
            out.append(escape_fn(tok))
        else:
            out.append(format_word_token(tok, idx, fixation, saccade, wrap_fn, bionic_enabled))
            idx += 1
        pos = m.end()
    if pos < len(text):
        out.append(escape_fn(text[pos:]))
    return "".join(out), idx


def _expand_simple_inflections(term: str) -> List[str]:
    """Generate common regular inflections for a single-word gloss term."""
    t = term.strip()
    if not t or not re.fullmatch(r"[A-Za-z]+", t) or len(t) < 3:
        return []
    out = [t + "s", t + "es", t + "ed", t + "ing"]
    if t.endswith("e"):
        out.extend([t + "d", t[:-1] + "ing"])
    elif t.endswith("y") and len(t) > 3 and t[-2].lower() not in "aeiou":
        out.extend([t[:-1] + "ies", t[:-1] + "ied"])
    return out


def _build_gloss_matcher(glosses: List[Dict[str, Any]]) -> Tuple[Optional[re.Pattern], Dict[str, int]]:
    """Build single longest-match-first regex mapping lowercase phrase -> 1-based gloss index."""
    if not glosses:
        return None, {}
    form_to_idx: Dict[str, int] = {}
    patterns: List[str] = []
    for i, g in enumerate(glosses, start=1):
        term = str(g.get("term", "")).strip()
        candidates = [term]
        for f in g.get("forms", []) or []:
            candidates.append(f)
        candidates.extend(_expand_simple_inflections(term))
        for c in candidates:
            c = c.strip()
            if not c:
                continue
            low = c.lower().replace("’", "'")
            if low not in form_to_idx:
                form_to_idx[low] = i
                # Match flexible straight/curly apostrophe
                esc = re.escape(c).replace(r"'", r"['’]").replace(r"\’", r"['’]")
                patterns.append(esc)
    if not patterns:
        return None, {}
    patterns.sort(key=len, reverse=True)
    regex = re.compile(r"(?<![A-Za-z-])(?:" + "|".join(patterns) + r")(?![A-Za-z-])", re.IGNORECASE)
    return regex, form_to_idx


def _render_chunk_with_glosses(
    text: str,
    word_idx: int,
    fixation: float,
    saccade: int,
    gloss_regex: Optional[re.Pattern],
    form_to_idx: Dict[str, int],
    seen_glosses: Set[int],
    wrap_word_fn: Callable[[str, str, str], str],
    wrap_gloss_fn: Callable[[str, int, bool], str],
    escape_fn: Callable[[str], str],
    bionic_enabled: bool = True,
) -> Tuple[str, int]:
    if not gloss_regex:
        return _tokenize_plain_segment(text, word_idx, fixation, saccade, wrap_word_fn, escape_fn, bionic_enabled)
    out: List[str] = []
    pos = 0
    idx = word_idx
    for m in gloss_regex.finditer(text):
        if m.start() > pos:
            part, idx = _tokenize_plain_segment(
                text[pos : m.start()], idx, fixation, saccade, wrap_word_fn, escape_fn, bionic_enabled
            )
            out.append(part)
        matched = m.group(0)
        g_idx = form_to_idx.get(matched.lower().replace("’", "'"), 0)
        is_first = g_idx not in seen_glosses
        if g_idx > 0:
            seen_glosses.add(g_idx)
        inner, idx = _tokenize_plain_segment(
            matched, idx, fixation, saccade, wrap_word_fn, escape_fn, bionic_enabled
        )
        if g_idx > 0:
            out.append(wrap_gloss_fn(inner, g_idx, is_first))
        else:
            out.append(inner)
        pos = m.end()
    if pos < len(text):
        part, idx = _tokenize_plain_segment(
            text[pos:], idx, fixation, saccade, wrap_word_fn, escape_fn, bionic_enabled
        )
        out.append(part)
    return "".join(out), idx


def render_paragraph(
    para: str,
    fixation: float,
    saccade: int,
    gloss_regex: Optional[re.Pattern],
    form_to_idx: Dict[str, int],
    seen_glosses: Set[int],
    wrap_word_fn: Callable[[str, str, str], str],
    wrap_gloss_fn: Callable[[str, int, bool], str],
    escape_fn: Callable[[str], str],
    link_fn: Callable[[str, str], str],
    code_fn: Callable[[str], str],
    bionic_enabled: bool = True,
) -> str:
    """Render a paragraph while leaving code, URLs, emails, and entities untouched."""
    out: List[str] = []
    pos = 0
    idx = 0
    for m in PROTECTED_PAT.finditer(para):
        if m.start() > pos:
            part, idx = _render_chunk_with_glosses(
                para[pos : m.start()], idx, fixation, saccade, gloss_regex, form_to_idx,
                seen_glosses, wrap_word_fn, wrap_gloss_fn, escape_fn, bionic_enabled
            )
            out.append(part)
        if m.group(1):  # inline code
            out.append(code_fn(m.group(1)))
        elif m.group(2):  # markdown image ![alt](url)
            out.append(escape_fn(m.group(2)))
        elif m.group(3):  # markdown link [label](url)
            label, url = m.group(4), m.group(5)
            label_rendered, idx = _render_chunk_with_glosses(
                label, idx, fixation, saccade, gloss_regex, form_to_idx,
                seen_glosses, wrap_word_fn, wrap_gloss_fn, escape_fn, bionic_enabled
            )
            out.append(link_fn(label_rendered, url))
        else:  # URL, email, HTML entity
            out.append(escape_fn(m.group(0)))
        pos = m.end()
    if pos < len(para):
        part, idx = _render_chunk_with_glosses(
            para[pos:], idx, fixation, saccade, gloss_regex, form_to_idx,
            seen_glosses, wrap_word_fn, wrap_gloss_fn, escape_fn, bionic_enabled
        )
        out.append(part)
    return "".join(out)


def _split_block(text: str) -> Tuple[str, str]:
    """Detect optional Markdown heading or fenced code block."""
    s = text.strip()
    if s.startswith("```") and s.endswith("```"):
        return "code", s
    if s.startswith("### "):
        return "h3", s[4:].strip()
    if s.startswith("## "):
        return "h2", s[3:].strip()
    if s.startswith("# "):
        return "h1", s[2:].strip()
    if s.startswith("> "):
        return "quote", s[2:].strip()
    return "p", s


def _order_glosses(paragraphs: List[str], glosses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return glosses ordered by first appearance in text, keeping unused ones at the end."""
    if not glosses:
        return []
    regex, form_to_idx = _build_gloss_matcher(glosses)
    if not regex:
        return glosses
    order: List[int] = []
    seen: Set[int] = set()
    for p in paragraphs:
        kind, body = _split_block(p)
        if kind == "code":
            continue
        for m in regex.finditer(body):
            idx = form_to_idx.get(m.group(0).lower().replace("’", "'"), 0)
            if idx > 0 and idx not in seen:
                seen.add(idx)
                order.append(idx)
    for i in range(1, len(glosses) + 1):
        if i not in seen:
            order.append(i)
    return [glosses[i - 1] for i in order]


def _normalize_session(data: Dict[str, Any]) -> Dict[str, Any]:
    paragraphs = data.get("paragraphs", [])
    if isinstance(paragraphs, str):
        paragraphs = [p.strip() for p in re.split(r"\n{2,}", paragraphs) if p.strip()]
    orig_paras = data.get("original_paragraphs", []) or []
    if isinstance(orig_paras, str):
        orig_paras = [p.strip() for p in re.split(r"\n{2,}", orig_paras) if p.strip()]
    raw_glosses = data.get("glosses", []) or []
    ordered_glosses = _order_glosses(paragraphs, raw_glosses)
    return {
        "title": data.get("title", "Comprehensible Input"),
        "subtitle": data.get("subtitle", ""),
        "source": data.get("source", ""),
        "date": data.get("date", dt.date.today().isoformat()),
        "learner": data.get("learner", {"profile_id": "self", "name": "我（自学）", "level": "B2"}),
        "mode": data.get("mode", "scaffold"),
        "diagnosis": data.get("diagnosis", {}),
        "paragraphs": paragraphs,
        "original_paragraphs": orig_paras,
        "glosses": ordered_glosses,
        "reflection": data.get("reflection", []) or [],
        "takeaway": data.get("takeaway", ""),
        "graduated_words": data.get("graduated_words", []) or [],
        "stumbled_words": data.get("stumbled_words", []) or [],
        "key_chunks": data.get("key_chunks", []) or [],
        "stats": data.get("stats") or {},
    }


def _mode_label(mode: str) -> str:
    return {
        "scaffold": "原文轻量脚手架",
        "adapt": "i+1 降维改写",
        "scaffold_or_light_adapt": "挑战区精读 / 轻度改写",
        "generate": "原创 i+1 定制",
        "extensive_or_level_up": "流畅泛读",
        "bionic": "仿生排版预览",
    }.get(mode, mode)


def _unwrap_inline_emphasis_for_bionic(text: str) -> str:
    """Strip pre-existing Markdown **bold** / __bold__ / *italic* outside protected spans."""
    out: List[str] = []
    pos = 0
    for m in PROTECTED_PAT.finditer(text):
        if m.start() > pos:
            seg = text[pos : m.start()]
            seg = re.sub(r"\*\*([^*]+)\*\*", r"\1", seg)
            seg = re.sub(r"__([^_]+)__", r"\1", seg)
            seg = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"\1", seg)
            out.append(seg)
        out.append(m.group(0))
        pos = m.end()
    if pos < len(text):
        seg = text[pos:]
        seg = re.sub(r"\*\*([^*]+)\*\*", r"\1", seg)
        seg = re.sub(r"__([^_]+)__", r"\1", seg)
        seg = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"\1", seg)
        out.append(seg)
    return "".join(out)


def render_chat(session: Dict[str, Any], fixation: float, saccade: int, bionic_enabled: bool) -> str:
    """Chat-ready Markdown using **prefix**suffix with punctuation safely outside."""
    glosses = session["glosses"]
    gloss_regex, form_to_idx = _build_gloss_matcher(glosses)
    seen: Set[int] = set()

    def wrap_word(bf: str, br: str, raw: str) -> str:
        return f"**{bf}**{br}" if bf else raw

    def wrap_gloss(inner: str, g_idx: int, is_first: bool) -> str:
        return f"{inner}{to_sup(g_idx)}" if is_first else inner

    def esc(s: str) -> str:
        return s

    def link(label: str, url: str) -> str:
        return f"[{label}]({url})"

    def code(c: str) -> str:
        return c

    diag = session["diagnosis"]
    learner = session["learner"]
    meta_parts = [f"等级 `{learner.get('level', 'B2')}`", _mode_label(session["mode"])]
    if diag.get("word_count"):
        meta_parts.append(f"{diag['word_count']} 词")
    if diag.get("known_coverage_pct") is not None:
        meta_parts.append(f"覆盖率 **{diag['known_coverage_pct']}%**")
    if diag.get("fk_grade") is not None:
        meta_parts.append(f"FK `{diag['fk_grade']}`")
    if diag.get("fre") is not None:
        meta_parts.append(f"FRE `{diag['fre']}`")

    lines = [
        f"### {session['title']}",
        f"> {' · '.join(meta_parts)}",
        "",
    ]

    for p in session["paragraphs"]:
        kind, body = _split_block(p)
        if kind == "code":
            lines.append(body)
        else:
            safe_body = _unwrap_inline_emphasis_for_bionic(body) if bionic_enabled else body
            if kind in ("h1", "h2", "h3"):
                lines.append(f"#### {render_paragraph(safe_body, fixation, saccade, gloss_regex, form_to_idx, seen, wrap_word, wrap_gloss, esc, link, code, bionic_enabled)}")
            elif kind == "quote":
                lines.append(f"> {render_paragraph(safe_body, fixation, saccade, gloss_regex, form_to_idx, seen, wrap_word, wrap_gloss, esc, link, code, bionic_enabled)}")
            else:
                lines.append(render_paragraph(safe_body, fixation, saccade, gloss_regex, form_to_idx, seen, wrap_word, wrap_gloss, esc, link, code, bionic_enabled))
        lines.append("")

    if glosses:
        lines.append("---")
        lines.append("**i+1 词块注释（先看英英，再看中文兜底）**")
        for i, g in enumerate(glosses, start=1):
            badge = " ♻️" if g.get("recycled") else ""
            pos = f"*{g['pos']}* " if g.get("pos") else ""
            ipa = f"`{g['ipa']}` " if g.get("ipa") else ""
            en = g.get("en_gloss", "")
            zh_plain = f" — 〔中文：{g['zh_gloss']}〕" if g.get("zh_gloss") else ""
            note = f"（{g['note']}）" if g.get("note") else ""
            lines.append(f"{to_sup(i)} **{g['term']}**{badge} {ipa}{pos}{en}{zh_plain}{note}")
        lines.append("")

    if session["reflection"]:
        lines.append("**读后随记（可选）**")
        for q in session["reflection"]:
            lines.append(f"- {q}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_obsidian(
    session: Dict[str, Any],
    fixation: float,
    saccade: int,
    bionic_enabled: bool,
    wikilinks: Optional[List[str]] = None,
) -> str:
    """Obsidian Markdown: uses <b> and <u><sup>n</sup>, zero ==cloze==, zero #tags."""
    glosses = session["glosses"]
    gloss_regex, form_to_idx = _build_gloss_matcher(glosses)
    seen: Set[int] = set()

    def wrap_word(bf: str, br: str, raw: str) -> str:
        return f"<b>{html.escape(bf)}</b>{html.escape(br)}" if bf else html.escape(raw)

    def wrap_gloss(inner: str, g_idx: int, is_first: bool) -> str:
        return f"<u>{inner}</u><sup>{g_idx}</sup>" if is_first else inner

    def esc(s: str) -> str:
        return s.replace("<", "&lt;").replace(">", "&gt;")

    def link(label: str, url: str) -> str:
        return f'<a href="{html.escape(_safe_href(url), quote=True)}">{label}</a>'

    def code(c: str) -> str:
        return c

    diag = session["diagnosis"]
    learner = session["learner"]
    safe_title = json.dumps(session["title"], ensure_ascii=False)
    safe_source = json.dumps(session.get("source", ""), ensure_ascii=False)
    lines = [
        "---",
        "type: comprehensible-input",
        f"title: {safe_title}",
        f"source: {safe_source}",
        f"level: {learner.get('level', 'B2')}",
        f"mode: {session['mode']}",
        f"word_count: {diag.get('word_count', 0)}",
        f"coverage: {diag.get('known_coverage_pct', '')}",
        f"fk_grade: {diag.get('fk_grade', '')}",
        f"created: {session['date']}",
        "---",
        "",
    ]
    clean_links = [f"[[{x.strip()}]]" for x in (wikilinks or []) if x.strip()]
    if clean_links:
        lines.extend([" · ".join(clean_links), ""])
    lines.extend([
        f"# {session['title']}",
        "",
    ])
    if session.get("subtitle"):
        lines.extend([f"*{session['subtitle']}*", ""])

    meta = [f"学习者：{learner.get('name', '我')}（{learner.get('level', 'B2')}）", f"模式：{_mode_label(session['mode'])}"]
    if diag.get("known_coverage_pct") is not None:
        meta.append(f"已知词覆盖率：{diag['known_coverage_pct']}%")
    if diag.get("fk_grade") is not None:
        meta.append(f"FK Grade：{diag['fk_grade']}")
    if diag.get("fre") is not None:
        meta.append(f"FRE：{diag['fre']}")
    lines.extend([f"> {' · '.join(meta)}", ""])

    for p in session["paragraphs"]:
        kind, body = _split_block(p)
        if kind == "code":
            lines.append(body)
        elif kind in ("h1", "h2", "h3"):
            prefix = "#" * (2 if kind in ("h1", "h2") else 3)
            lines.append(f"{prefix} {render_paragraph(body, fixation, saccade, gloss_regex, form_to_idx, seen, wrap_word, wrap_gloss, esc, link, code, bionic_enabled)}")
        elif kind == "quote":
            lines.append(f"> {render_paragraph(body, fixation, saccade, gloss_regex, form_to_idx, seen, wrap_word, wrap_gloss, esc, link, code, bionic_enabled)}")
        else:
            lines.append(render_paragraph(body, fixation, saccade, gloss_regex, form_to_idx, seen, wrap_word, wrap_gloss, esc, link, code, bionic_enabled))
        lines.append("")

    if glosses:
        lines.append("> [!info]- i+1 词块与释义（点击展开，先看英英）")
        for i, g in enumerate(glosses, start=1):
            rec = "（复现卡壳词）" if g.get("recycled") else ""
            pos = f"*{g['pos']}* " if g.get("pos") else ""
            ipa = f"`{g['ipa']}` " if g.get("ipa") else ""
            zh = f" · 中文：{g['zh_gloss']}" if g.get("zh_gloss") else ""
            note = f" — {g['note']}" if g.get("note") else ""
            lines.append(f"> {i}. **{g['term']}**{rec} {ipa}{pos}{g.get('en_gloss', '')}{zh}{note}")
        lines.append("")

    if session["reflection"]:
        lines.append("> [!note]- 读后随记（可选）")
        for q in session["reflection"]:
            lines.append(f"> - {q}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _html_body_blocks(
    session: Dict[str, Any],
    fixation: float,
    saccade: int,
    bionic_enabled: bool,
    interactive: bool,
) -> str:
    glosses = session["glosses"]
    gloss_regex, form_to_idx = _build_gloss_matcher(glosses)
    seen: Set[int] = set()

    def wrap_word(bf: str, br: str, raw: str) -> str:
        if interactive:
            safe_raw = html.escape(raw, quote=True)
            return (
                f'<span class="bw" data-w="{safe_raw}">'
                f'<b class="bf">{html.escape(bf)}</b>'
                f'<span class="br">{html.escape(br)}</span>'
                f"</span>"
            )
        return f'<b class="bf">{html.escape(bf)}</b><span class="br">{html.escape(br)}</span>' if bf else f'<span class="br">{html.escape(br)}</span>'

    def wrap_gloss(inner: str, g_idx: int, is_first: bool) -> str:
        g = glosses[g_idx - 1]
        rec_cls = " recycled" if g.get("recycled") else ""
        first_cls = " first" if is_first else " repeat"
        if interactive:
            return (
                f'<span class="gl{first_cls}{rec_cls}" data-g="{g_idx}" tabindex="0" role="button">'
                f"{inner}"
                f'<sup class="gn">{g_idx}</sup>'
                f"</span>"
            )
        if is_first:
            return f'<span class="gl-print{rec_cls}">{inner}<sup class="gn-print">{g_idx}</sup></span>'
        return inner

    def esc(s: str) -> str:
        return html.escape(s)

    def link(label: str, url: str) -> str:
        return f'<a href="{html.escape(_safe_href(url), quote=True)}" target="_blank" rel="noopener">{label}</a>'

    def code(c: str) -> str:
        return f"<code>{html.escape(c.strip('`'))}</code>"

    blocks: List[str] = []
    for p in session["paragraphs"]:
        kind, body = _split_block(p)
        if kind == "code":
            inner_code = re.sub(r"^```[^\n]*\n?|\n?```$", "", body)
            blocks.append(f"<pre><code>{html.escape(inner_code)}</code></pre>")
        elif kind in ("h1", "h2", "h3"):
            tag = "h2" if kind in ("h1", "h2") else "h3"
            rendered = render_paragraph(body, fixation, saccade, gloss_regex, form_to_idx, seen, wrap_word, wrap_gloss, esc, link, code, bionic_enabled)
            blocks.append(f"<{tag}>{rendered}</{tag}>")
        elif kind == "quote":
            rendered = render_paragraph(body, fixation, saccade, gloss_regex, form_to_idx, seen, wrap_word, wrap_gloss, esc, link, code, bionic_enabled)
            blocks.append(f"<blockquote>{rendered}</blockquote>")
        else:
            rendered = render_paragraph(body, fixation, saccade, gloss_regex, form_to_idx, seen, wrap_word, wrap_gloss, esc, link, code, bionic_enabled)
            blocks.append(f"<p>{rendered}</p>")
    return "\n".join(blocks)


def render_html(session: Dict[str, Any], fixation: float, saccade: int, bionic_enabled: bool) -> str:
    """Standalone zero-CDN interactive editorial HTML reader."""
    diag = session["diagnosis"]
    learner = session["learner"]
    glosses = session["glosses"]
    cov = diag.get("known_coverage_pct")
    cov_num = float(cov) if cov is not None else 96.0
    cov_clamped = max(0.0, min(100.0, cov_num))
    # Map 80%..100% into visual bar 0%..100% so 95%-98% sweet spot is super legible
    bar_pct = max(0.0, min(100.0, (cov_clamped - 80.0) / 20.0 * 100.0))

    body_html = _html_body_blocks(session, fixation, saccade, bionic_enabled, interactive=True)
    gloss_json = _safe_json_for_script(glosses)
    profile_id = _safe_json_for_script(learner.get("profile_id", "self"))
    storage_key = _safe_json_for_script(f"ci_reader::{session['title']}::{learner.get('profile_id', 'self')}")
    init_state_json = _safe_json_for_script(
        {"enabled": bionic_enabled, "fixation": fixation, "saccade": saccade},
    )
    card_meta_json = _safe_json_for_script({
        "title": session["title"],
        "date": session["date"],
        "learnerName": learner.get("name", "我"),
        "level": learner.get("level", "B2"),
        "examAlias": learner.get("exam_alias", ""),
        "wordCount": diag.get("word_count", 0),
        "coverage": cov_num if cov is not None else None,
        "takeaway": session.get("takeaway", ""),
        "modeLabel": _mode_label(session["mode"]),
        "keyChunks": (session.get("key_chunks") or [g["term"] for g in glosses])[:4],
        "stats": session.get("stats") or {},
    })
    syntax_warn_html = (
        f'<div class="diag-note" style="color:var(--accent);font-weight:600">⚠ {html.escape(diag["syntax_warning"])}</div>'
        if diag.get("syntax_warning") else ""
    )
    fk_val = diag.get("fk_grade")
    if diag.get("syntax_label"):
        syntax_label = str(diag["syntax_label"])
    elif diag.get("syntax_ok") is False:
        syntax_label = "偏长难"
    elif fk_val is not None:
        syntax_label = "轻松" if float(fk_val) <= 8.5 else ("适中" if float(fk_val) <= 12.0 else "偏长难")
    else:
        syntax_label = "适中"
    syntax_sub = f' <span class="muted" style="font-size:11px;font-weight:400">FK {fk_val}</span>' if fk_val is not None else ""

    orig_html = ""
    if session.get("original_paragraphs"):
        op_items = "".join(f"<p>{html.escape(p)}</p>" for p in session["original_paragraphs"] if p.strip())
        orig_html = f"""
  <section class="card orig-card">
    <details>
      <summary>对照原文 <span class="muted">（建议读完后再展开核对原意）</span></summary>
      <div class="orig-body">{op_items}</div>
    </details>
  </section>"""

    reflection_html = ""
    if session["reflection"]:
        items = "".join(f"<li>{html.escape(q)}</li>" for q in session["reflection"])
        reflection_html = f"""
        <section class="card reflection-card">
          <details open>
            <summary>读后随记 <span class="muted">（可选：随手记一句想法或吐槽，中英文皆可）</span></summary>
            <ol class="reflection-list">{items}</ol>
            <textarea id="notes-box" placeholder="写一句你最认同、有启发或想反驳的点（中英文皆可，自动保存在本地浏览器）..."></textarea>
          </details>
        </section>
        """

    subtitle_html = f'<p class="subtitle">{html.escape(session["subtitle"])}</p>' if session.get("subtitle") else ""
    source_html = (
        f'<div class="meta-source">来源：{html.escape(session["source"])}</div>'
        if session.get("source") else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en" data-theme="paper" data-font="serif" data-gloss="all">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(session["title"])} — 可理解输入仿生阅读</title>
<style>
  :root {{
    --bg: #F2EFEA;
    --surface: #F7F5F0;
    --surface-soft: #EFECE6;
    --border: #DDD8CE;
    --ink: #2E3033;
    --ink-soft: #5C5E62;
    --muted: #8A8A86;
    --accent: #9A7463;
    --accent-bg: #F0E6E0;
    --sage: #6E8578;
    --sage-bg: #E6ECE8;
    --danger: #A36B6B;
    --danger-bg: #F3E7E7;
    --font-size: 19px;
    --line-height: 1.85;
    --reading-font: "Georgia", "Songti SC", "STSong", "PingFang SC", serif;
    --ui-font: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Helvetica Neue", sans-serif;
  }}
  [data-theme="sepia"] {{
    --bg: #EFEAE0;
    --surface: #F6F2E9;
    --surface-soft: #E6E0D3;
    --border: #D6CEBE;
    --ink: #33302B;
    --ink-soft: #67625A;
    --muted: #8E877B;
  }}
  [data-theme="night"] {{
    --bg: #1B1D21;
    --surface: #23262B;
    --surface-soft: #2B2F36;
    --border: #383D45;
    --ink: #E2E0DC;
    --ink-soft: #A5A4A0;
    --muted: #828380;
    --accent: #C29F8F;
    --accent-bg: rgba(194, 159, 143, 0.16);
    --sage: #88A394;
    --sage-bg: rgba(136, 163, 148, 0.14);
    --danger: #C99595;
    --danger-bg: rgba(201, 149, 149, 0.16);
  }}
  [data-font="sans"] {{
    --reading-font: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Hiragino Sans GB", sans-serif;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font-family: var(--ui-font);
    transition: background .2s ease, color .2s ease;
    -webkit-font-smoothing: antialiased;
  }}
  #progress-bar {{
    position: fixed;
    top: 0;
    left: 0;
    height: 3px;
    width: 0%;
    background: var(--accent);
    z-index: 100;
    transition: width .08s linear;
  }}
  .topbar {{
    position: sticky;
    top: 0;
    z-index: 50;
    background: var(--bg);
    background: color-mix(in srgb, var(--bg) 92%, transparent);
    backdrop-filter: blur(10px);
    border-bottom: 1px solid var(--border);
  }}
  .topbar-inner {{
    max-width: 960px;
    margin: 0 auto;
    padding: 10px 20px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px 14px;
    font-size: 13px;
  }}
  .ctrl-group {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }}
  .ctrl-label {{
    color: var(--muted);
    font-size: 12px;
  }}
  button, select {{
    font-family: var(--ui-font);
    font-size: 12.5px;
    color: var(--ink);
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 7px;
    padding: 4px 9px;
    cursor: pointer;
    transition: border-color .15s, background .15s, color .15s;
  }}
  button:hover, select:hover {{ border-color: var(--accent); }}
  button.active {{
    background: var(--accent);
    color: #fff;
    border-color: var(--accent);
  }}
  input[type="range"] {{
    accent-color: var(--accent);
    width: 78px;
    cursor: pointer;
  }}
  .container {{
    max-width: 740px;
    margin: 0 auto;
    padding: 36px 24px 88px;
  }}
  .header-block {{ margin-bottom: 24px; }}
  .eyebrow {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 12px;
    color: var(--accent);
    font-weight: 600;
    letter-spacing: .04em;
    text-transform: uppercase;
    margin-bottom: 8px;
  }}
  h1 {{
    margin: 0 0 8px;
    font-family: var(--reading-font);
    font-size: 32px;
    line-height: 1.25;
    letter-spacing: -0.015em;
  }}
  .subtitle {{
    margin: 0 0 10px;
    color: var(--ink-soft);
    font-size: 15.5px;
  }}
  .meta-source {{
    font-size: 12.5px;
    color: var(--muted);
    word-break: break-all;
  }}
  .card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 14px 18px;
    margin-bottom: 24px;
  }}
  summary {{
    cursor: pointer;
    font-size: 13.5px;
    font-weight: 600;
    list-style: none;
    display: flex;
    align-items: center;
    gap: 8px;
  }}
  summary::-webkit-details-marker {{ display: none; }}
  summary::before {{
    content: "▸";
    color: var(--muted);
    transition: transform .15s;
  }}
  details[open] > summary::before {{ transform: rotate(90deg); }}
  .muted {{ color: var(--muted); font-weight: 400; font-size: 12.5px; }}
  .diag-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
    gap: 10px;
    margin-top: 12px;
  }}
  .stat {{
    background: var(--surface-soft);
    border-radius: 8px;
    padding: 8px 10px;
  }}
  .stat-k {{ font-size: 11px; color: var(--muted); }}
  .stat-v {{ font-size: 16px; font-weight: 700; margin-top: 2px; }}
  .sweet-bar-wrap {{ margin-top: 12px; }}
  .sweet-bar-labels {{
    display: flex;
    justify-content: space-between;
    font-size: 11px;
    color: var(--muted);
    margin-bottom: 4px;
  }}
  .sweet-bar {{
    position: relative;
    height: 10px;
    border-radius: 99px;
    background: var(--surface-soft);
    overflow: hidden;
  }}
  .sweet-zone {{
    position: absolute;
    left: 75%;  /* 95% on 80-100 scale */
    width: 17%; /* 95%-98.4% */
    top: 0;
    bottom: 0;
    background: rgba(110, 133, 120, 0.35);
    background: color-mix(in srgb, var(--sage) 35%, transparent);
  }}
  .sweet-marker {{
    position: absolute;
    top: 0;
    bottom: 0;
    width: 4px;
    border-radius: 2px;
    background: var(--accent);
    transform: translateX(-2px);
  }}
  .diag-note {{
    margin-top: 8px;
    font-size: 12.5px;
    color: var(--ink-soft);
  }}
  article {{
    font-family: var(--reading-font);
    font-size: var(--font-size);
    line-height: var(--line-height);
    color: var(--ink);
  }}
  article p {{ margin: 0 0 1.25em; }}
  article h2 {{ font-size: 1.38em; margin: 1.7em 0 0.65em; line-height: 1.35; }}
  article h3 {{ font-size: 1.18em; margin: 1.4em 0 0.55em; }}
  article blockquote {{
    margin: 1.2em 0;
    padding: 0.4em 1em;
    border-left: 3px solid var(--accent);
    color: var(--ink-soft);
    background: var(--surface-soft);
    border-radius: 0 8px 8px 0;
  }}
  article pre {{
    background: var(--surface-soft);
    padding: 12px 14px;
    border-radius: 8px;
    overflow-x: auto;
    font-size: 0.8em;
    line-height: 1.5;
  }}
  article code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 0.86em;
    background: var(--surface-soft);
    padding: 1px 5px;
    border-radius: 4px;
  }}
  article a {{ color: var(--accent); text-decoration: underline; text-underline-offset: 3px; }}
  /* Bionic hierarchy: strong prefix vs slightly softer suffix */
  .bf {{ font-weight: 700; color: var(--ink); }}
  .br {{ font-weight: 400; color: var(--ink-soft); color: color-mix(in srgb, var(--ink) 78%, var(--bg)); }}
  body.bionic-off .bf {{ font-weight: 400; color: inherit; }}
  body.bionic-off .br {{ color: inherit; }}
  /* Non-intrusive i+1 gloss styling */
  .gl {{
    cursor: pointer;
    border-bottom: 1.5px dotted var(--accent);
    padding-bottom: 1px;
    border-radius: 2px;
    transition: background .15s;
  }}
  .gl:hover {{ background: var(--accent-bg); }}
  .gl.recycled {{ border-bottom-color: var(--sage); }}
  .gl.recycled::before {{
    content: "";
    display: inline-block;
    width: 5px;
    height: 5px;
    border-radius: 50%;
    background: var(--sage);
    margin-right: 3px;
    vertical-align: middle;
  }}
  .gn {{
    font-family: var(--ui-font);
    font-size: 0.6em;
    color: var(--accent);
    margin-left: 1px;
    font-weight: 600;
    vertical-align: super;
  }}
  .gl.recycled .gn {{ color: var(--sage); }}
  html[data-gloss="first"] .gl.repeat {{ border-bottom-color: transparent; }}
  html[data-gloss="first"] .gl.repeat .gn {{ display: none; }}
  html[data-gloss="first"] .gl.repeat.recycled::before {{ display: none; }}
  html[data-gloss="hide"] .gl {{ border-bottom-color: transparent; }}
  html[data-gloss="hide"] .gl .gn {{ display: none; }}
  html[data-gloss="hide"] .gl.recycled::before {{ display: none; }}
  /* Stumbled / known word feedback states */
  .is-stumbled {{
    background: var(--danger-bg) !important;
    border-bottom: 1.5px solid var(--danger) !important;
    border-radius: 3px;
  }}
  .is-known {{
    border-bottom-color: transparent !important;
    opacity: 0.96;
  }}
  .is-known .gn {{ display: none; }}
  body.pick-mode .bw {{
    cursor: crosshair;
    border-radius: 3px;
  }}
  body.pick-mode .bw:hover {{ background: var(--surface-soft); }}
  /* Popover */
  #popover {{
    position: fixed;
    z-index: 200;
    width: 310px;
    max-width: calc(100vw - 24px);
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.14);
    padding: 13px 15px;
    font-family: var(--ui-font);
    font-size: 13.5px;
    line-height: 1.5;
    display: none;
  }}
  #popover.open {{ display: block; }}
  .pop-head {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
    margin-bottom: 4px;
  }}
  .pop-term {{ font-size: 16px; font-weight: 700; color: var(--ink); }}
  .pop-ipa {{ font-size: 12px; color: var(--muted); font-family: ui-monospace, monospace; }}
  .pop-pos {{
    display: inline-block;
    font-size: 11px;
    color: var(--accent);
    background: var(--accent-bg);
    border-radius: 4px;
    padding: 1px 6px;
    margin-bottom: 6px;
  }}
  .pop-en {{ color: var(--ink); margin: 4px 0 6px; }}
  .pop-note {{ font-size: 12px; color: var(--ink-soft); margin-bottom: 8px; }}
  .pop-zh {{
    padding: 5px 8px;
    background: var(--surface-soft);
    border-radius: 6px;
    color: var(--ink);
    font-size: 13px;
    margin-bottom: 8px;
  }}
  .pop-zh.hidden {{ display: none; }}
  .pop-actions {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .pop-actions button {{ font-size: 12px; padding: 4px 8px; }}
  .btn-stumble.on {{ background: var(--danger); color: #fff; border-color: var(--danger); }}
  .btn-known.on {{ background: var(--sage); color: #fff; border-color: var(--sage); }}
  /* Bottom reflection & feedback */
  .reflection-list {{ margin: 10px 0 12px; padding-left: 20px; font-size: 14px; color: var(--ink); }}
  .reflection-list li {{ margin-bottom: 6px; }}
  #notes-box {{
    width: 100%;
    min-height: 76px;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px;
    background: var(--bg);
    color: var(--ink);
    font-family: var(--ui-font);
    font-size: 13.5px;
    resize: vertical;
  }}
  .feedback-row {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    font-size: 13.5px;
  }}
  .word-chips {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }}
  .chip {{
    font-size: 12px;
    padding: 2px 8px;
    border-radius: 99px;
    background: var(--surface-soft);
  }}
  .chip.stumbled {{ background: var(--danger-bg); color: var(--danger); }}
  .chip.known {{ background: var(--sage-bg); color: var(--sage); }}
  #copy-toast {{ font-size: 12px; color: var(--sage); margin-left: 8px; }}
  .mobile-settings-btn {{ display: none; }}
  .speaking-para {{ background: var(--sage-bg); border-radius: 6px; padding: 2px 6px; margin-left: -6px; margin-right: -6px; }}
  .orig-body {{ margin-top: 12px; font-family: var(--reading-font); font-size: 0.92em; line-height: 1.72; color: var(--ink-soft); }}
  .orig-body p {{ margin: 0 0 0.9em; }}
  body.focus-mode .diag-card,
  body.focus-mode .reflection-card,
  body.focus-mode .orig-card {{ display: none; }}
  @media (max-width: 640px) {{
    .mobile-settings-btn {{ display: inline-flex; }}
    .ctrl-extra {{ display: none; }}
    .topbar.expanded .ctrl-extra {{ display: inline-flex; flex-wrap: wrap; }}
    .container {{ padding: 20px 14px 72px; }}
    h1 {{ font-size: 25px; }}
  }}
  @media print {{
    .topbar, #progress-bar, #popover, .feedback-card {{ display: none !important; }}
    .container {{ max-width: none; padding: 0; }}
    body {{ background: #fff; color: #000; }}
  }}
</style>
</head>
<body class="{'' if bionic_enabled else 'bionic-off'}">
<div id="progress-bar"></div>
<header class="topbar" id="topbar">
  <div class="topbar-inner">
    <div class="ctrl-group">
      <button id="btn-bionic" class="{'active' if bionic_enabled else ''}">仿生 {'开' if bionic_enabled else '关'}</button>
      <button id="btn-tts-all" title="朗读全文（离线浏览器语音）">🔊 朗读</button>
      <button id="btn-focus" title="隐藏诊断卡片与随记栏，专注阅读">专注</button>
      <button id="btn-mobile-settings" class="mobile-settings-btn">设置 ▾</button>
    </div>
    <div class="ctrl-group ctrl-extra">
      <span class="ctrl-label">强度</span>
      <select id="sel-fixation" aria-label="仿生强度">
        <option value="0">0%</option>
        <option value="0.3">30%</option>
        <option value="0.4">40%</option>
        <option value="0.5">50%</option>
        <option value="0.6">60%</option>
      </select>
      <span class="ctrl-label">间隔</span>
      <select id="sel-saccade" aria-label="眼跳间隔">
        <option value="1">每词</option>
        <option value="2">隔 1</option>
        <option value="3">隔 2</option>
      </select>
    </div>
    <div class="ctrl-group ctrl-extra">
      <span class="ctrl-label">提示</span>
      <select id="sel-gloss" aria-label="词块提示">
        <option value="all">全部提示</option>
        <option value="first">仅首次</option>
        <option value="hide">纯净隐藏</option>
      </select>
      <button id="btn-default-zh" title="弹窗默认展开中文">中文默认关</button>
      <button id="btn-pick-mode" title="开启后点击任意单词标卡壳（或按住 Alt / Option 点击）">自由点词</button>
    </div>
    <div class="ctrl-group ctrl-extra">
      <select id="sel-theme" aria-label="主题">
        <option value="paper">暖纸</option>
        <option value="sepia">羊皮</option>
        <option value="night">夜间</option>
      </select>
      <button id="btn-font">衬线</button>
      <span class="ctrl-label">字号</span>
      <input id="rng-size" type="range" min="15" max="26" value="19">
      <span class="ctrl-label">行距</span>
      <input id="rng-lh" type="range" min="1.6" max="2.2" step="0.05" value="1.85">
    </div>
  </div>
</header>

<main class="container">
  <div class="header-block">
    <div class="eyebrow">
      <span>{html.escape(_mode_label(session["mode"]))}</span>
      <span>·</span>
      <span>{html.escape(learner.get("name", "我"))} ({html.escape(learner.get("level", "B2"))})</span>
      <span>·</span>
      <span>{html.escape(session["date"])}</span>
    </div>
    <h1>{html.escape(session["title"])}</h1>
    {subtitle_html}
    {source_html}
  </div>

  <section class="card diag-card">
    <details>
      <summary>i+1 难度体检 · 已知词覆盖率 {cov_num:.1f}% <span class="muted">（目标甜点区 95%–98%）</span></summary>
      <div class="diag-grid">
        <div class="stat"><div class="stat-k">学习者等级</div><div class="stat-v">{html.escape(learner.get("level", "B2"))}</div></div>
        <div class="stat"><div class="stat-k">词数</div><div class="stat-v">{diag.get("word_count", "—")}</div></div>
        <div class="stat"><div class="stat-k">句法体感</div><div class="stat-v">{html.escape(syntax_label)}{syntax_sub}</div></div>
        <div class="stat"><div class="stat-k">标注词块</div><div class="stat-v">{len(glosses)}</div></div>
      </div>
      <div class="sweet-bar-wrap">
        <div class="sweet-bar-labels"><span>80%</span><span>90%</span><span style="color:var(--sage);font-weight:600">95%–98.4% 甜点区</span><span>100%</span></div>
        <div class="sweet-bar">
          <div class="sweet-zone"></div>
          <div class="sweet-marker" style="left:{bar_pct:.1f}%"></div>
        </div>
      </div>
      <div class="diag-note">{html.escape(diag.get("note", "点击带虚线词块先看英英解释；按住 Alt / Option 点击任意单词也可标记卡壳。"))}</div>
      {syntax_warn_html}
    </details>
  </section>

  <article id="article-body">
    {body_html}
  </article>

  {orig_html}

  {reflection_html}

  <section class="card feedback-card">
    <div class="feedback-row">
      <div><strong>本次词汇反馈：</strong>卡壳 <span id="cnt-stumbled">0</span> · 已标熟 <span id="cnt-known">0</span></div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
        <button id="btn-dl-card" class="active">下载阅读档案卡 PNG</button>
        <button id="btn-copy-fb">复制反馈给 AI</button>
        <span id="copy-toast"></span>
      </div>
    </div>
    <div id="word-chips" class="word-chips"></div>
    <div id="card-preview-wrap" style="display:none;margin-top:12px;text-align:center">
      <div class="muted" style="margin-bottom:6px">手机 / 微信如未自动下载，请<strong>长按下方图片保存到相册</strong>：</div>
      <img id="card-preview-img" alt="阅读档案卡预览" style="width:100%;max-width:340px;border-radius:10px;border:1px solid var(--border)">
    </div>
  </section>
</main>

<div id="popover" role="dialog" aria-modal="false">
  <div class="pop-head">
    <span class="pop-term" id="pop-term"></span>
    <span class="pop-ipa" id="pop-ipa"></span>
  </div>
  <div id="pop-pos-wrap"></div>
  <div class="pop-en" id="pop-en"></div>
  <div class="pop-note" id="pop-note"></div>
  <div class="pop-zh hidden" id="pop-zh"></div>
  <div class="pop-actions">
    <button id="btn-pop-speak" title="朗读该词块">🔊 朗读</button>
    <button id="btn-pop-zh">显示中文</button>
    <button id="btn-pop-stumble" class="btn-stumble">标记卡壳</button>
    <button id="btn-pop-known" class="btn-known">我已认识</button>
  </div>
</div>

<script>
(() => {{
  const GLOSSES = {gloss_json};
  const PROFILE_ID = {profile_id};
  const STORAGE_KEY = {storage_key};
  const PREFS_KEY = "ci_reader_prefs_v1";
  const INIT_BIONIC = {init_state_json};
  const CARD_META = {card_meta_json};

  const savedPrefs = (() => {{
    try {{ return JSON.parse(localStorage.getItem(PREFS_KEY) || "{{}}"); }} catch {{ return {{}}; }}
  }})();
  const savedArticle = (() => {{
    try {{ return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{{}}"); }} catch {{ return {{}}; }}
  }})();
  const state = Object.assign({{
    bionic: INIT_BIONIC.enabled,
    fixation: INIT_BIONIC.fixation,
    saccade: INIT_BIONIC.saccade,
    defaultZh: false,
    pickMode: false,
    theme: "paper",
    font: "serif",
    glossView: "all",
    fontSize: 19,
    lineHeight: 1.85,
    stumbled: [],
    known: [],
    notes: ""
  }}, savedPrefs, {{
    stumbled: Array.isArray(savedArticle.stumbled) ? savedArticle.stumbled : [],
    known: Array.isArray(savedArticle.known) ? savedArticle.known : [],
    notes: typeof savedArticle.notes === "string" ? savedArticle.notes : ""
  }});

  const save = () => {{
    try {{
      localStorage.setItem(PREFS_KEY, JSON.stringify({{
        bionic: state.bionic,
        fixation: state.fixation,
        saccade: state.saccade,
        defaultZh: state.defaultZh,
        theme: state.theme,
        font: state.font,
        glossView: state.glossView,
        fontSize: state.fontSize,
        lineHeight: state.lineHeight
      }}));
      localStorage.setItem(STORAGE_KEY, JSON.stringify({{
        stumbled: state.stumbled,
        known: state.known,
        notes: state.notes
      }}));
    }} catch {{}}
  }};

  function fixLen(n, fix) {{
    if (fix <= 0 || n <= 0) return 0;
    if (n === 1) return fix >= 0.4 ? 1 : 0;
    if (n === 2) return 1;
    if (n === 3) return fix >= 0.55 ? 2 : 1;
    return Math.max(2, Math.min(n - 1, Math.ceil(n * fix)));
  }}

  function splitWordPieces(token, fix) {{
    // Returns array of [boldText, restText]
    const parts = token.split(/(-)/);
    const out = [];
    for (const p of parts) {{
      if (p === "-" || !p) {{ out.push(["", p]); continue; }}
      const m = p.match(/^([A-Za-z]+)([’'][A-Za-z]+)$/);
      if (m) {{
        const k = fixLen(m[1].length, fix);
        out.push([m[1].slice(0, k), m[1].slice(k) + m[2]]);
      }} else if (/^[A-Za-z]+$/.test(p)) {{
        const k = fixLen(p.length, fix);
        out.push([p.slice(0, k), p.slice(k)]);
      }} else {{
        out.push(["", p]);
      }}
    }}
    return out;
  }}

  // Live Bionic recomputation WITHOUT touching gloss nodes or listeners
  function safeApplyBionic() {{
    document.body.classList.toggle("bionic-off", !state.bionic || state.fixation <= 0);
    const blocks = document.querySelectorAll("#article-body p, #article-body h2, #article-body h3, #article-body blockquote");
    blocks.forEach(block => {{
      let idx = 0;
      block.querySelectorAll(".bw").forEach(span => {{
        const raw = span.dataset.w || span.textContent;
        const apply = state.bionic && state.fixation > 0 && (idx % state.saccade === 0);
        idx++;
        const frag = document.createDocumentFragment();
        if (!apply) {{
          const bEl = document.createElement("b"); bEl.className = "bf"; bEl.textContent = "";
          const rEl = document.createElement("span"); rEl.className = "br"; rEl.textContent = raw;
          frag.append(bEl, rEl);
        }} else {{
          splitWordPieces(raw, state.fixation).forEach(([b, r]) => {{
            if (b) {{ const bEl = document.createElement("b"); bEl.className = "bf"; bEl.textContent = b; frag.append(bEl); }}
            if (r) {{ const rEl = document.createElement("span"); rEl.className = "br"; rEl.textContent = r; frag.append(rEl); }}
          }});
        }}
        span.replaceChildren(frag);
      }});
    }});
    const btn = document.getElementById("btn-bionic");
    btn.classList.toggle("active", state.bionic);
    btn.textContent = state.bionic ? "仿生 开" : "仿生 关";
  }}

  function syncUI() {{
    document.documentElement.dataset.theme = state.theme;
    document.documentElement.dataset.font = state.font;
    document.documentElement.dataset.gloss = state.glossView;
    document.documentElement.style.setProperty("--font-size", state.fontSize + "px");
    document.documentElement.style.setProperty("--line-height", state.lineHeight);
    document.getElementById("sel-fixation").value = String(state.fixation);
    document.getElementById("sel-saccade").value = String(state.saccade);
    document.getElementById("sel-gloss").value = state.glossView;
    document.getElementById("sel-theme").value = state.theme;
    document.getElementById("btn-font").textContent = state.font === "serif" ? "衬线" : "无衬线";
    document.getElementById("rng-size").value = String(state.fontSize);
    document.getElementById("rng-lh").value = String(state.lineHeight);
    const zhBtn = document.getElementById("btn-default-zh");
    zhBtn.textContent = state.defaultZh ? "中文默认开" : "中文默认关";
    zhBtn.classList.toggle("active", state.defaultZh);
    const pickBtn = document.getElementById("btn-pick-mode");
    pickBtn.classList.toggle("active", state.pickMode);
    document.body.classList.toggle("pick-mode", state.pickMode);
    const nb = document.getElementById("notes-box");
    if (nb) nb.value = state.notes || "";
    renderMarks();
  }}

  function renderMarks() {{
    const stSet = new Set(state.stumbled);
    const knSet = new Set(state.known);
    document.querySelectorAll(".gl").forEach(el => {{
      const g = GLOSSES[Number(el.dataset.g) - 1];
      if (!g) return;
      const key = g.term.toLowerCase();
      el.classList.toggle("is-stumbled", stSet.has(key));
      el.classList.toggle("is-known", knSet.has(key));
    }});
    document.querySelectorAll(".bw").forEach(el => {{
      if (el.closest(".gl")) return;
      const key = (el.dataset.w || "").toLowerCase();
      el.classList.toggle("is-stumbled", stSet.has(key));
    }});
    document.getElementById("cnt-stumbled").textContent = String(state.stumbled.length);
    document.getElementById("cnt-known").textContent = String(state.known.length);
    const chips = document.getElementById("word-chips");
    chips.replaceChildren();
    state.stumbled.forEach(w => {{
      const s = document.createElement("span");
      s.className = "chip stumbled";
      s.textContent = "卡壳：" + w;
      chips.appendChild(s);
    }});
    state.known.forEach(w => {{
      const s = document.createElement("span");
      s.className = "chip known";
      s.textContent = "已熟：" + w;
      chips.appendChild(s);
    }});
  }}

  function toggleWord(listKey, otherKey, word) {{
    const key = word.toLowerCase();
    const arr = new Set(state[listKey]);
    const other = new Set(state[otherKey]);
    if (arr.has(key)) {{
      arr.delete(key);
    }} else {{
      arr.add(key);
      other.delete(key);
    }}
    state[listKey] = [...arr].sort();
    state[otherKey] = [...other].sort();
    save();
    renderMarks();
  }}

  // Popover logic
  const pop = document.getElementById("popover");
  let activeTerm = null;
  function openPopover(el, g) {{
    activeTerm = g.term;
    document.getElementById("pop-term").textContent = g.term + (g.recycled ? " ♻" : "");
    document.getElementById("pop-ipa").textContent = g.ipa || "";
    const posWrap = document.getElementById("pop-pos-wrap");
    posWrap.replaceChildren();
    if (g.pos) {{
      const pEl = document.createElement("span");
      pEl.className = "pop-pos";
      pEl.textContent = g.pos;
      posWrap.appendChild(pEl);
    }}
    document.getElementById("pop-en").textContent = g.en_gloss || "(no English gloss)";
    document.getElementById("pop-note").textContent = g.note || "";
    const zhEl = document.getElementById("pop-zh");
    zhEl.textContent = g.zh_gloss || "（无中文释义）";
    const showZh = state.defaultZh;
    zhEl.classList.toggle("hidden", !showZh);
    document.getElementById("btn-pop-zh").textContent = showZh ? "隐藏中文" : "显示中文";
    updatePopButtons();
    pop.classList.add("open");
    const rect = el.getBoundingClientRect();
    const top = Math.min(window.innerHeight - pop.offsetHeight - 12, rect.bottom + 8);
    const left = Math.max(12, Math.min(window.innerWidth - pop.offsetWidth - 12, rect.left));
    pop.style.top = Math.max(12, top) + "px";
    pop.style.left = left + "px";
  }}
  function updatePopButtons() {{
    if (!activeTerm) return;
    const k = activeTerm.toLowerCase();
    document.getElementById("btn-pop-stumble").classList.toggle("on", state.stumbled.includes(k));
    document.getElementById("btn-pop-known").classList.toggle("on", state.known.includes(k));
  }}

  document.getElementById("article-body").addEventListener("click", (e) => {{
    const gl = e.target.closest(".gl");
    const bw = e.target.closest(".bw");
    if (bw && (state.pickMode || e.altKey)) {{
      e.preventDefault();
      e.stopPropagation();
      const raw = (bw.dataset.w || "").replace(/^[’']+|[’']+$/g, "");
      if (raw) toggleWord("stumbled", "known", raw);
      return;
    }}
    if (gl) {{
      e.stopPropagation();
      const g = GLOSSES[Number(gl.dataset.g) - 1];
      if (g) openPopover(gl, g);
      return;
    }}
    pop.classList.remove("open");
  }});

  document.getElementById("article-body").addEventListener("keydown", (e) => {{
    if (e.key !== "Enter" && e.key !== " ") return;
    const gl = e.target.closest(".gl");
    if (!gl) return;
    e.preventDefault();
    const g = GLOSSES[Number(gl.dataset.g) - 1];
    if (g) openPopover(gl, g);
  }});

  document.addEventListener("click", (e) => {{
    if (!pop.contains(e.target) && !e.target.closest(".gl")) pop.classList.remove("open");
  }});
  document.addEventListener("keydown", (e) => {{
    if (e.key === "Escape") pop.classList.remove("open");
  }});

  // Offline Web Speech API TTS
  const hasTTS = ("speechSynthesis" in window) && (typeof SpeechSynthesisUtterance !== "undefined");
  const ttsBtn = document.getElementById("btn-tts-all");
  const popSpeakBtn = document.getElementById("btn-pop-speak");
  if (!hasTTS) {{
    if (ttsBtn) ttsBtn.style.display = "none";
    if (popSpeakBtn) popSpeakBtn.style.display = "none";
  }}
  let isSpeakingAll = false;
  function stopSpeech() {{
    isSpeakingAll = false;
    document.querySelectorAll(".speaking-para").forEach(el => el.classList.remove("speaking-para"));
    if (hasTTS) try {{ window.speechSynthesis.cancel(); }} catch {{}}
    if (ttsBtn) {{ ttsBtn.classList.remove("active"); ttsBtn.textContent = "🔊 朗读"; }}
  }}
  function speakWord(text) {{
    if (!hasTTS || !text) return;
    stopSpeech();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = "en-US";
    u.rate = 0.92;
    try {{ window.speechSynthesis.speak(u); }} catch {{}}
  }}
  if (popSpeakBtn) popSpeakBtn.onclick = () => {{ if (activeTerm) speakWord(activeTerm); }};
  if (ttsBtn) ttsBtn.onclick = () => {{
    if (!hasTTS) return;
    if (isSpeakingAll) {{ stopSpeech(); return; }}
    stopSpeech();
    const paras = [...document.querySelectorAll("#article-body p, #article-body h2, #article-body h3, #article-body blockquote")].filter(el => el.textContent.trim());
    if (!paras.length) return;
    isSpeakingAll = true;
    ttsBtn.classList.add("active");
    ttsBtn.textContent = "⏹ 停止";
    let pi = 0;
    const next = () => {{
      if (!isSpeakingAll || pi >= paras.length) {{ stopSpeech(); return; }}
      document.querySelectorAll(".speaking-para").forEach(el => el.classList.remove("speaking-para"));
      const el = paras[pi++];
      el.classList.add("speaking-para");
      const cleanTxt = el.textContent.replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹]+/g, "").replace(/\s+/g, " ").trim();
      const u = new SpeechSynthesisUtterance(cleanTxt);
      u.lang = "en-US";
      u.rate = 0.95;
      u.onend = next;
      u.onerror = () => stopSpeech();
      try {{ window.speechSynthesis.speak(u); }} catch {{ stopSpeech(); }}
    }};
    next();
  }};

  const mobBtn = document.getElementById("btn-mobile-settings");
  if (mobBtn) mobBtn.onclick = () => {{
    const exp = document.getElementById("topbar").classList.toggle("expanded");
    mobBtn.textContent = exp ? "收起 ▴" : "设置 ▾";
  }};
  const focusBtn = document.getElementById("btn-focus");
  if (focusBtn) focusBtn.onclick = () => {{
    const on = document.body.classList.toggle("focus-mode");
    focusBtn.classList.toggle("active", on);
    focusBtn.textContent = on ? "退出专注" : "专注";
  }};

  document.getElementById("btn-pop-zh").onclick = () => {{
    const zh = document.getElementById("pop-zh");
    const hidden = zh.classList.toggle("hidden");
    document.getElementById("btn-pop-zh").textContent = hidden ? "显示中文" : "隐藏中文";
  }};
  document.getElementById("btn-pop-stumble").onclick = () => {{
    if (!activeTerm) return;
    toggleWord("stumbled", "known", activeTerm);
    updatePopButtons();
  }};
  document.getElementById("btn-pop-known").onclick = () => {{
    if (!activeTerm) return;
    toggleWord("known", "stumbled", activeTerm);
    updatePopButtons();
  }};

  // Toolbar events
  document.getElementById("btn-bionic").onclick = () => {{ state.bionic = !state.bionic; save(); safeApplyBionic(); }};
  document.getElementById("sel-fixation").onchange = (e) => {{ state.fixation = Number(e.target.value); state.bionic = state.fixation > 0; save(); safeApplyBionic(); }};
  document.getElementById("sel-saccade").onchange = (e) => {{ state.saccade = Number(e.target.value); save(); safeApplyBionic(); }};
  document.getElementById("sel-gloss").onchange = (e) => {{ state.glossView = e.target.value; save(); document.documentElement.dataset.gloss = state.glossView; }};
  document.getElementById("btn-default-zh").onclick = () => {{ state.defaultZh = !state.defaultZh; save(); syncUI(); }};
  document.getElementById("btn-pick-mode").onclick = () => {{ state.pickMode = !state.pickMode; save(); syncUI(); }};
  document.getElementById("sel-theme").onchange = (e) => {{ state.theme = e.target.value; save(); document.documentElement.dataset.theme = state.theme; }};
  document.getElementById("btn-font").onclick = () => {{ state.font = state.font === "serif" ? "sans" : "serif"; save(); syncUI(); }};
  document.getElementById("rng-size").oninput = (e) => {{ state.fontSize = Number(e.target.value); save(); document.documentElement.style.setProperty("--font-size", state.fontSize + "px"); }};
  document.getElementById("rng-lh").oninput = (e) => {{ state.lineHeight = Number(e.target.value); save(); document.documentElement.style.setProperty("--line-height", state.lineHeight); }};

  const nb = document.getElementById("notes-box");
  if (nb) nb.oninput = (e) => {{ state.notes = e.target.value; save(); }};

  function downloadProfileCardPNG() {{
    const W = 1080, H = 1440;
    const canvas = document.createElement("canvas");
    canvas.width = W; canvas.height = H;
    const ctx = canvas.getContext("2d");

    const rrect = (x, y, w, h, r) => {{
      ctx.beginPath();
      ctx.moveTo(x + r, y);
      ctx.arcTo(x + w, y, x + w, y + h, r);
      ctx.arcTo(x + w, y + h, x, y + h, r);
      ctx.arcTo(x, y + h, x, y, r);
      ctx.arcTo(x, y, x + w, y, r);
      ctx.closePath();
    }};
    const wrapLines = (text, maxW, maxLines) => {{
      const s = String(text || "").trim();
      if (!s) return [];
      const tokens = s.match(/[A-Za-z0-9'’-]+|[\u4e00-\u9fff]|[^\sA-Za-z0-9\u4e00-\u9fff]+|\s+/g) || [s];
      const lines = [];
      let cur = "";
      const pushLine = (line) => {{
        lines.push(line.trimEnd());
        return lines.length >= maxLines;
      }};
      for (const tok of tokens) {{
        if (/^\s+$/.test(tok) && !cur) continue;
        const test = cur + tok;
        if (ctx.measureText(test).width > maxW && cur) {{
          if (pushLine(cur)) break;
          cur = tok.trimStart();
          while (cur && ctx.measureText(cur).width > maxW) {{
            let cut = cur.length - 1;
            while (cut > 1 && ctx.measureText(cur.slice(0, cut)).width > maxW) cut--;
            if (pushLine(cur.slice(0, cut))) {{ cur = ""; break; }}
            cur = cur.slice(cut);
          }}
          if (lines.length >= maxLines) break;
        }} else {{
          cur = test;
        }}
      }}
      if (cur.trim() && lines.length < maxLines) lines.push(cur.trimEnd());
      else if (cur.trim() && lines.length === maxLines) {{
        let last = lines[maxLines - 1];
        while (last.length > 1 && ctx.measureText(last + "…").width > maxW) last = last.slice(0, -1);
        lines[maxLines - 1] = last.trimEnd() + "…";
      }}
      return lines;
    }};
    const drawPills = (label, items, yStart, bg, fg, dotColor) => {{
      if (!items.length || yStart + 52 > H - 155) return yStart;
      ctx.font = '600 22px -apple-system, "PingFang SC", sans-serif';
      ctx.fillStyle = "#7B7265";
      ctx.fillText(label, 96, yStart + 28);
      let x = 260, y = yStart;
      ctx.font = '500 24px -apple-system, "PingFang SC", sans-serif';
      for (const raw of items.slice(0, 6)) {{
        const txt = String(raw);
        const tw = ctx.measureText(txt).width;
        const pw = tw + 42;
        if (x + pw > W - 96 && x > 260) {{
          x = 260; y += 54;
          if (y + 42 > H - 155) break;
        }}
        rrect(x, y, pw, 42, 21);
        ctx.fillStyle = bg; ctx.fill();
        ctx.fillStyle = dotColor;
        ctx.beginPath(); ctx.arc(x + 17, y + 21, 4.5, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = fg;
        ctx.fillText(txt, x + 30, y + 29);
        x += pw + 12;
      }}
      return y + 72;
    }};

    // Background linen & archival ivory card (Morandi palette)
    ctx.fillStyle = "#E7E4DF"; ctx.fillRect(0, 0, W, H);
    rrect(36, 36, W - 72, H - 72, 32);
    ctx.fillStyle = "#F7F5F0"; ctx.fill();
    ctx.strokeStyle = "#DDD8CE"; ctx.lineWidth = 2; ctx.stroke();

    // Top Morandi gradient accent bar inside card clip
    ctx.save(); rrect(36, 36, W - 72, H - 72, 32); ctx.clip();
    const topGrad = ctx.createLinearGradient(36, 36, W - 36, 36);
    topGrad.addColorStop(0, "#A98B7C");
    topGrad.addColorStop(0.55, "#98A39B");
    topGrad.addColorStop(1, "#8D99A2");
    ctx.fillStyle = topGrad; ctx.fillRect(36, 36, W - 72, 7);
    ctx.restore();

    // Masthead
    ctx.fillStyle = "#9A7463";
    ctx.font = '700 20px -apple-system, "PingFang SC", sans-serif';
    ctx.fillText("COMPREHENSIBLE INPUT  ·  阅读档案卡", 96, 118);
    ctx.fillStyle = "#8A8A86";
    ctx.font = '500 20px -apple-system, "PingFang SC", sans-serif';
    const dStr = (CARD_META.date || "").replace(/-/g, ".");
    const dW = ctx.measureText(dStr).width;
    ctx.fillText(dStr, W - 186 - dW, 118);
    rrect(W - 166, 90, 70, 38, 8);
    ctx.strokeStyle = "#9A7463"; ctx.lineWidth = 2.5; ctx.stroke();
    ctx.fillStyle = "#9A7463";
    ctx.font = '700 20px Georgia, serif';
    ctx.fillText("i+1", W - 148, 116);

    // Hairline
    ctx.fillStyle = "#DDD8CE"; ctx.fillRect(96, 148, W - 192, 2);

    // Learner Identity
    ctx.fillStyle = "#2E3033";
    ctx.font = '700 44px -apple-system, "PingFang SC", sans-serif';
    ctx.fillText(CARD_META.learnerName, 96, 224);
    const st = CARD_META.stats || {{}};
    const vocab = st.vocab_size || 0;
    const badgeTxt = [CARD_META.level, CARD_META.examAlias, vocab ? ("~" + vocab.toLocaleString() + " 词") : ""].filter(Boolean).join(" · ");
    ctx.font = '600 22px -apple-system, "PingFang SC", sans-serif';
    const bW = ctx.measureText(badgeTxt).width + 34;
    rrect(96, 246, bW, 42, 21);
    ctx.fillStyle = "#E8EAEB"; ctx.fill();
    ctx.fillStyle = "#4C5257";
    ctx.fillText(badgeTxt, 113, 275);

    // 3 KPI cards
    const kpis = [
      ["累计阅读", (st.total_readings || 1) + " 篇", ((st.total_words_read || CARD_META.wordCount || 0).toLocaleString()) + " 词"],
      ["本次覆盖率", CARD_META.coverage != null ? CARD_META.coverage.toFixed(1) + "%" : "—", (CARD_META.coverage >= 95 && CARD_META.coverage < 98.5) ? "i+1 甜点区" : CARD_META.modeLabel],
      ["词汇标定", vocab ? "~" + vocab.toLocaleString() : CARD_META.level, "熟 " + state.known.length + " · 卡 " + state.stumbled.length]
    ];
    const kw = (W - 192 - 28) / 3;
    kpis.forEach(([k, v, sub], i) => {{
      const kx = 96 + i * (kw + 14);
      rrect(kx, 326, kw, 148, 20);
      ctx.fillStyle = "#EFECE6"; ctx.fill();
      ctx.strokeStyle = "#DDD8CE"; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.fillStyle = "#8A8A86"; ctx.font = '600 20px -apple-system, "PingFang SC", sans-serif';
      ctx.fillText(k, kx + 24, 368);
      ctx.fillStyle = i === 1 ? "#4E6659" : "#2E3033";
      ctx.font = '700 38px Georgia, "PingFang SC", serif';
      ctx.fillText(v, kx + 24, 418);
      ctx.fillStyle = "#5C5E62"; ctx.font = '500 19px -apple-system, "PingFang SC", sans-serif';
      ctx.fillText(sub, kx + 24, 452);
    }});

    // Sweet-spot bar
    ctx.fillStyle = "#8A8A86"; ctx.font = '500 18px -apple-system, "PingFang SC", sans-serif';
    ctx.fillText("80%", 96, 514);
    ctx.fillStyle = "#4E6659"; ctx.font = '600 18px -apple-system, "PingFang SC", sans-serif';
    ctx.fillText("95%–98.4% 甜点区", 96 + (W - 192) * 0.72, 514);
    rrect(96, 526, W - 192, 16, 8);
    ctx.fillStyle = "#E5E2DB"; ctx.fill();
    rrect(96 + (W - 192) * 0.75, 526, (W - 192) * 0.17, 16, 4);
    ctx.fillStyle = "rgba(110, 133, 120, 0.42)"; ctx.fill();
    const covVal = CARD_META.coverage != null ? CARD_META.coverage : 96.5;
    const markerX = 96 + Math.max(0, Math.min(1, (covVal - 80) / 20)) * (W - 192);
    rrect(markerX - 5, 519, 10, 30, 5);
    ctx.fillStyle = "#9A7463"; ctx.fill();

    // Content takeaway box
    rrect(96, 586, W - 192, 268, 22);
    ctx.fillStyle = "#F1EEE8"; ctx.fill();
    ctx.fillStyle = "#9A7463";
    rrect(96, 586, 7, 268, 3.5); ctx.fill();
    ctx.fillStyle = "#9A7463"; ctx.font = '700 20px -apple-system, "PingFang SC", sans-serif';
    ctx.fillText("本次收获  ·  TAKEAWAY", 132, 632);
    ctx.fillStyle = "#2E3033"; ctx.font = 'italic 700 30px Georgia, "Songti SC", serif';
    const titleLines = wrapLines(CARD_META.title, W - 268, 2);
    titleLines.forEach((l, i) => ctx.fillText(l, 132, 678 + i * 38));
    const noteText = (state.notes && state.notes.trim()) || CARD_META.takeaway || "在 95%–98% 可理解甜点区完成本次仿生阅读。";
    ctx.fillStyle = "#5C5E62"; ctx.font = '400 24px -apple-system, "PingFang SC", sans-serif';
    const noteLines = wrapLines(noteText, W - 268, 3);
    noteLines.forEach((l, i) => ctx.fillText(l, 132, 764 + i * 34));

    // Vocab delta rows
    let vy = 900;
    vy = drawPills("今日拿下", state.known, vy, "#E6ECE8", "#4E6659", "#6E8578");
    vy = drawPills("核心词块", CARD_META.keyChunks || [], vy, "#E8EAEB", "#4C5257", "#8E969C");
    vy = drawPills("待复现词", state.stumbled, vy, "#F0E6E0", "#785648", "#9A7463");

    // Footer
    ctx.fillStyle = "#DDD8CE"; ctx.fillRect(96, H - 140, W - 192, 2);
    ctx.fillStyle = "#8A8A86"; ctx.font = '500 20px -apple-system, "PingFang SC", sans-serif';
    ctx.fillText("Comprehensible Input + Bionic Reading", 96, H - 96);
    const fr = "95%–98% i+1 Sweet Spot";
    ctx.fillText(fr, W - 96 - ctx.measureText(fr).width, H - 96);

    const dataUrl = canvas.toDataURL("image/png");
    const prevImg = document.getElementById("card-preview-img");
    const prevWrap = document.getElementById("card-preview-wrap");
    if (prevImg && prevWrap) {{ prevImg.src = dataUrl; prevWrap.style.display = "block"; }}
    const a = document.createElement("a");
    a.download = "reading-card-" + (PROFILE_ID || "learner") + "-" + (CARD_META.date || "today") + ".png";
    a.href = dataUrl;
    a.click();
    document.getElementById("copy-toast").textContent = "已生成 1080×1440 阅读档案卡 PNG（微信可长按保存）";
  }}

  const dlBtn = document.getElementById("btn-dl-card");
  if (dlBtn) dlBtn.onclick = downloadProfileCardPNG;

  document.getElementById("btn-copy-fb").onclick = async () => {{
    const text = [
      `【可理解输入阅读反馈】${{document.title}}`,
      `profile: ${{PROFILE_ID}}`,
      `卡壳词: ${{state.stumbled.join(", ") || "无"}}`,
      `已标熟: ${{state.known.join(", ") || "无"}}`,
      state.notes ? `读后笔记: ${{state.notes}}` : "",
      "请帮我把以上生词同步更新到我的可理解输入学习档案。"
    ].filter(Boolean).join("\\n");
    try {{
      await navigator.clipboard.writeText(text);
      document.getElementById("copy-toast").textContent = "已复制！直接粘贴给 AI 即可更新档案";
    }} catch {{
      window.prompt("复制以下反馈：", text);
    }}
  }};

  window.addEventListener("scroll", () => {{
    const max = document.documentElement.scrollHeight - window.innerHeight;
    const pct = max > 0 ? (window.scrollY / max) * 100 : 0;
    document.getElementById("progress-bar").style.width = pct.toFixed(1) + "%";
  }}, {{ passive: true }});

  syncUI();
  safeApplyBionic();
}})();
</script>
</body>
</html>
"""


def render_print_html(session: Dict[str, Any], fixation: float, saccade: int, bionic_enabled: bool) -> str:
    """A4 print-optimized HTML for Chrome headless PDF export."""
    diag = session["diagnosis"]
    learner = session["learner"]
    glosses = session["glosses"]
    body_html = _html_body_blocks(session, fixation, saccade, bionic_enabled, interactive=False)

    gloss_items_html = ""
    if glosses:
        cards = []
        for i, g in enumerate(glosses, start=1):
            rec = ' <span class="rec-tag">复现</span>' if g.get("recycled") else ""
            pos = f'<span class="g-pos">{html.escape(g["pos"])}</span> ' if g.get("pos") else ""
            ipa = f'<span class="g-ipa">{html.escape(g["ipa"])}</span>' if g.get("ipa") else ""
            zh = f'<div class="g-zh">{html.escape(g["zh_gloss"])}</div>' if g.get("zh_gloss") else ""
            note = f'<div class="g-note">{html.escape(g["note"])}</div>' if g.get("note") else ""
            cards.append(
                f'<div class="g-card">'
                f'<div class="g-head"><span class="g-num">{i}</span> <strong>{html.escape(g["term"])}</strong>{rec} {ipa}</div>'
                f'<div class="g-en">{pos}{html.escape(g.get("en_gloss", ""))}</div>'
                f"{note}{zh}</div>"
            )
        gloss_items_html = f"""
        <section class="glossary-section">
          <h2>i+1 词汇与词块表 <span class="sub">（English First · 中文浅色兜底）</span></h2>
          <div class="gloss-grid">{''.join(cards)}</div>
        </section>
        """

    reflection_html = ""
    if session["reflection"]:
        items = "".join(f"<li>{html.escape(q)}</li>" for q in session["reflection"])
        reflection_html = f"""
        <section class="reflection-section">
          <h2>读后随记 · Notes <span class="sub">（可选：随手记下启发或摘录）</span></h2>
          <ol>{items}</ol>
          <div class="write-lines">
            <div class="wline"></div>
            <div class="wline"></div>
            <div class="wline"></div>
          </div>
        </section>
        """

    meta_items = [
        f"学习者：{learner.get('name', '我')}（{learner.get('level', 'B2')}）",
        f"模式：{_mode_label(session['mode'])}",
    ]
    if diag.get("word_count"):
        meta_items.append(f"{diag['word_count']} 词")
    if diag.get("known_coverage_pct") is not None:
        meta_items.append(f"覆盖率 {diag['known_coverage_pct']}%")
    if diag.get("fk_grade") is not None:
        meta_items.append(f"FK {diag['fk_grade']}")
    if diag.get("fre") is not None:
        meta_items.append(f"FRE {diag['fre']}")
    meta_items.append(session["date"])

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{html.escape(session["title"])}</title>
<style>
  @page {{
    size: A4;
    margin: 15mm 16mm 16mm 16mm;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    color: #111317;
    background: #FFFFFF;
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Helvetica Neue", sans-serif;
    line-height: 1.5;
  }}
  .doc-header {{
    border-bottom: 1.5px solid #2E3033;
    padding-bottom: 8pt;
    margin-bottom: 12pt;
  }}
  .eyebrow {{
    font-size: 8.5pt;
    color: #9A7463;
    font-weight: 700;
    letter-spacing: 0.06em;
    margin-bottom: 5pt;
  }}
  h1 {{
    margin: 0 0 6pt;
    font-family: "Georgia", "Songti SC", "PingFang SC", serif;
    font-size: 20pt;
    line-height: 1.25;
    color: #111317;
  }}
  .meta-row {{
    font-size: 8.8pt;
    color: #4B5563;
  }}
  .diag-note {{
    margin-top: 4pt;
    font-size: 8.5pt;
    color: #6B7280;
  }}
  article {{
    font-family: "Georgia", "Songti SC", "PingFang SC", serif;
    font-size: 10.8pt;
    line-height: 1.72;
    color: #111317;
  }}
  article p {{ margin: 0 0 9pt; orphans: 3; widows: 3; }}
  article h2 {{ font-size: 13.5pt; margin: 14pt 0 6pt; break-after: avoid; }}
  article h3 {{ font-size: 11.8pt; margin: 11pt 0 5pt; break-after: avoid; }}
  article blockquote {{
    margin: 10pt 0;
    padding: 5pt 11pt;
    border-left: 2.5pt solid #9A7463;
    background: #F7F5F0;
    color: #4C5257;
  }}
  .bf {{ font-weight: 700; color: #2E3033; }}
  .br {{ font-weight: 400; color: #5C5E62; }}
  .gl-print {{
    border-bottom: 1pt dotted #9A7463;
    padding-bottom: 0.5pt;
  }}
  .gl-print.recycled {{ border-bottom-color: #6E8578; }}
  .gn-print {{
    font-family: -apple-system, "PingFang SC", sans-serif;
    font-size: 6.5pt;
    color: #9A7463;
    font-weight: 700;
    margin-left: 1pt;
    vertical-align: super;
  }}
  .gl-print.recycled .gn-print {{ color: #6E8578; }}
  .glossary-section, .reflection-section {{
    margin-top: 13pt;
    padding-top: 8pt;
    border-top: 1pt solid #D1D5DB;
    break-inside: avoid-page;
  }}
  .glossary-section h2, .reflection-section h2 {{
    font-family: -apple-system, "PingFang SC", "Hiragino Sans GB", sans-serif;
    font-size: 11pt;
    margin: 0 0 9pt;
    color: #111317;
  }}
  .sub {{ font-size: 8.5pt; color: #6B7280; font-weight: 400; }}
  .gloss-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 5pt 10pt;
  }}
  .g-card {{
    border: 0.6pt solid #DDD8CE;
    border-radius: 4pt;
    padding: 5pt 7pt;
    background: #F7F5F0;
    break-inside: avoid;
    font-size: 8.2pt;
    line-height: 1.38;
  }}
  .g-head {{ margin-bottom: 2pt; }}
  .g-num {{
    display: inline-block;
    min-width: 12pt;
    text-align: center;
    background: #9A7463;
    color: #fff;
    border-radius: 2pt;
    font-size: 7pt;
    font-weight: 700;
    padding: 0 2pt;
    margin-right: 3pt;
  }}
  .g-ipa {{ font-size: 7.8pt; color: #8A8A86; margin-left: 3pt; }}
  .g-pos {{ color: #9A7463; font-style: italic; font-size: 8pt; }}
  .rec-tag {{
    font-size: 6.8pt;
    color: #4E6659;
    background: #E6ECE8;
    border-radius: 2pt;
    padding: 0 3pt;
    margin-left: 3pt;
  }}
  .g-en {{ color: #1F2937; }}
  .g-note {{ color: #6B7280; font-size: 7.8pt; margin-top: 2pt; }}
  .g-zh {{ color: #6B7280; font-size: 8pt; margin-top: 2pt; }}
  .reflection-section ol {{
    margin: 0 0 10pt;
    padding-left: 16pt;
    font-size: 9.5pt;
    color: #1F2937;
  }}
  .reflection-section li {{ margin-bottom: 4pt; }}
  .write-lines {{ margin-top: 8pt; }}
  .wline {{
    height: 16pt;
    border-bottom: 0.6pt solid #D1D5DB;
  }}
</style>
</head>
<body>
  <header class="doc-header">
    <div class="eyebrow">可理解输入 · 英文沉浸阅读单</div>
    <h1>{html.escape(session["title"])}</h1>
    <div class="meta-row">{' &nbsp;·&nbsp; '.join(html.escape(x) for x in meta_items)}</div>
    {f'<div class="diag-note">{html.escape(diag["note"])}</div>' if diag.get("note") else ''}
  </header>
  <article>
    {body_html}
  </article>
  {gloss_items_html}
  {reflection_html}
</body>
</html>
"""


def _format_stumbled_pill(item: Any) -> str:
    if isinstance(item, dict):
        w = str(item.get("word", "")).strip()
        c = int(item.get("count", 1) or 1)
        return f"{w} ×{c}" if c > 1 else w
    return str(item).strip()


def render_card_html(session: Dict[str, Any], for_screenshot: bool = True) -> str:
    """Editorial Paper Atelier 3:4 Reading Profile Card (540x720 CSS -> 1080x1440 @2x PNG)."""
    learner = session["learner"]
    diag = session["diagnosis"]
    stats = session.get("stats") or {}

    name = learner.get("name") or stats.get("name") or "Reader"
    level = learner.get("level") or stats.get("level") or "B2"
    exam_alias = learner.get("exam_alias") or stats.get("exam_alias") or ""
    vocab_size = stats.get("vocab_size") or diag.get("vocab_size") or 0
    total_readings = stats.get("total_readings") or 1
    total_words = stats.get("total_words_read") or diag.get("word_count") or 0
    cov = diag.get("known_coverage_pct")
    if cov is None:
        cov = stats.get("avg_coverage")
    cov_num = float(cov) if cov is not None else 96.5
    bar_pct = max(0.0, min(100.0, (cov_num - 80.0) / 20.0 * 100.0))
    in_sweet = 95.0 <= cov_num < 98.5
    cov_sub = "i+1 甜点区" if in_sweet else _mode_label(session["mode"])
    cov_sub_cls = "kpi-badge sage" if in_sweet else "kpi-badge amber"

    date_display = session["date"].replace("-", ".")
    identity_bits = [level]
    if exam_alias and exam_alias != level and not exam_alias.startswith("约 "):
        identity_bits.append(exam_alias)
    if vocab_size and not any("词" in b for b in identity_bits):
        identity_bits.append(f"~{int(vocab_size):,} 词")
    identity_tag = " · ".join(identity_bits)

    takeaway = session.get("takeaway") or session.get("subtitle") or "在 95%–98% 已知词甜点区完成一次流畅的仿生阅读。"
    graduated = [str(w).strip() for w in (session.get("graduated_words") or []) if str(w).strip()][:6]
    if not graduated and stats.get("recent_known"):
        graduated = [str(w).strip() for w in stats["recent_known"][:6]]
    chunks = [str(w).strip() for w in (session.get("key_chunks") or [g["term"] for g in session["glosses"]]) if str(w).strip()][:4]
    stumbled_raw = session.get("stumbled_words") or stats.get("top_stumbled") or []
    stumbled = [_format_stumbled_pill(x) for x in stumbled_raw if _format_stumbled_pill(x)][:6]

    def _pill_row(label: str, items: List[str], cls: str) -> str:
        if not items:
            return ""
        pills = "".join(f'<span class="pill {cls}"><i class="dot"></i>{html.escape(x)}</span>' for x in items)
        return f'<div class="delta-row"><div class="delta-label">{html.escape(label)}</div><div class="delta-pills">{pills}</div></div>'

    delta_html = "".join([
        _pill_row("今日拿下", graduated, "pill-sage"),
        _pill_row("核心词块", chunks, "pill-stone"),
        _pill_row("下篇待复现", stumbled, "pill-amber"),
    ])

    dl_bar_html = ""
    if not for_screenshot:
        dl_bar_html = (
            '<div class="dl-bar">'
            '<button onclick="window.print()">打印 / 另存为 PDF</button>'
            '<span class="dl-tip">提示：使用本机 Chrome/Chromium/Edge 自动导出 1080×1440 PNG</span>'
            '</div>'
        )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{html.escape(name)} — 阅读档案卡</title>
<style>
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 0;
    width: {'540px' if for_screenshot else 'auto'};
    height: {'720px' if for_screenshot else 'auto'};
    background: #E7E4DF;
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Helvetica Neue", sans-serif;
    color: #2E3033;
    -webkit-font-smoothing: antialiased;
    overflow: {'hidden' if for_screenshot else 'auto'};
  }}
  .frame {{
    width: 540px;
    height: 720px;
    padding: 18px;
    margin: 0 auto;
    background: #E7E4DF;
  }}
  .card {{
    position: relative;
    width: 100%;
    height: 100%;
    background: #F7F5F0;
    border: 1px solid #DDD8CE;
    border-radius: 16px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    padding: 24px 28px 20px;
    box-shadow: 0 10px 26px rgba(46, 48, 51, 0.06);
  }}
  .card::before {{
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 3.5px;
    background: linear-gradient(90deg, #A98B7C 0%, #98A39B 55%, #8D99A2 100%);
  }}
  .masthead {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-bottom: 12px;
    border-bottom: 1px solid #DDD8CE;
    margin-bottom: 16px;
  }}
  .eyebrow {{
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.12em;
    color: #9A7463;
    text-transform: uppercase;
  }}
  .mast-right {{
    display: flex;
    align-items: center;
    gap: 8px;
  }}
  .date-txt {{
    font-size: 10.5px;
    color: #8A8A86;
    font-variant-numeric: tabular-nums;
  }}
  .seal {{
    font-family: Georgia, serif;
    font-size: 10.5px;
    font-weight: 700;
    color: #9A7463;
    border: 1.5px solid #9A7463;
    border-radius: 5px;
    padding: 1px 6px;
    line-height: 1.3;
  }}
  .identity {{
    margin-bottom: 16px;
  }}
  .learner-name {{
    font-size: 23px;
    font-weight: 700;
    letter-spacing: -0.015em;
    margin: 0 0 6px;
    color: #2E3033;
  }}
  .level-pill {{
    display: inline-block;
    font-size: 11px;
    font-weight: 600;
    color: #4C5257;
    background: #E8EAEB;
    border-radius: 99px;
    padding: 3px 11px;
  }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    margin-bottom: 13px;
  }}
  .kpi {{
    background: #EFECE6;
    border: 1px solid #DDD8CE;
    border-radius: 10px;
    padding: 10px 11px;
  }}
  .kpi-k {{
    font-size: 9.5px;
    font-weight: 600;
    color: #8A8A86;
    margin-bottom: 4px;
    letter-spacing: 0.03em;
  }}
  .kpi-v {{
    font-family: Georgia, "PingFang SC", serif;
    font-size: 19px;
    font-weight: 700;
    color: #2E3033;
    line-height: 1.15;
    margin-bottom: 4px;
  }}
  .kpi-v.sage-txt {{ color: #4E6659; }}
  .kpi-sub {{
    font-size: 9.5px;
    color: #5C5E62;
  }}
  .kpi-badge {{
    display: inline-block;
    font-size: 9px;
    font-weight: 600;
    border-radius: 4px;
    padding: 1px 5px;
  }}
  .kpi-badge.sage {{ background: #E6ECE8; color: #4E6659; }}
  .kpi-badge.amber {{ background: #F0E6E0; color: #785648; }}
  .gauge-wrap {{
    margin-bottom: 16px;
  }}
  .gauge-labels {{
    display: flex;
    justify-content: space-between;
    font-size: 9px;
    color: #8A8A86;
    margin-bottom: 4px;
  }}
  .gauge-labels .sweet-lbl {{
    color: #4E6659;
    font-weight: 600;
  }}
  .gauge-bar {{
    position: relative;
    height: 8px;
    background: #E5E2DB;
    border-radius: 99px;
  }}
  .gauge-zone {{
    position: absolute;
    left: 75%;
    width: 17%;
    top: 0;
    bottom: 0;
    border-radius: 3px;
    background: rgba(110, 133, 120, 0.42);
  }}
  .gauge-marker {{
    position: absolute;
    top: -3px;
    bottom: -3px;
    width: 5px;
    border-radius: 3px;
    background: #9A7463;
    transform: translateX(-2.5px);
    box-shadow: 0 0 0 1.5px #F7F5F0;
  }}
  .takeaway-box {{
    background: #F1EEE8;
    border-left: 3px solid #9A7463;
    border-radius: 0 10px 10px 0;
    padding: 12px 15px;
    margin-bottom: 16px;
  }}
  .takeaway-kicker {{
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: #9A7463;
    margin-bottom: 5px;
  }}
  .takeaway-title {{
    font-family: Georgia, "Songti SC", serif;
    font-style: italic;
    font-weight: 700;
    font-size: 14.5px;
    line-height: 1.32;
    color: #2E3033;
    margin: 0 0 6px;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }}
  .takeaway-body {{
    font-size: 11.8px;
    line-height: 1.58;
    color: #5C5E62;
    margin: 0;
    display: -webkit-box;
    -webkit-line-clamp: 4;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }}
  .delta-section {{
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 9px;
  }}
  .delta-row {{
    display: grid;
    grid-template-columns: 74px 1fr;
    align-items: start;
    gap: 8px;
    padding-bottom: 8px;
    border-bottom: 1px dashed #DDD8CE;
  }}
  .delta-row:last-child {{ border-bottom: none; }}
  .delta-label {{
    font-size: 10.5px;
    font-weight: 600;
    color: #8A8A86;
    padding-top: 4px;
  }}
  .delta-pills {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }}
  .pill {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 11px;
    font-weight: 500;
    padding: 3px 10px;
    border-radius: 99px;
    line-height: 1.35;
  }}
  .dot {{
    width: 5px;
    height: 5px;
    border-radius: 50%;
    display: inline-block;
  }}
  .pill-sage {{ background: #E6ECE8; color: #4E6659; }}
  .pill-sage .dot {{ background: #6E8578; }}
  .pill-stone {{ background: #E8EAEB; color: #4C5257; }}
  .pill-stone .dot {{ background: #8E969C; }}
  .pill-amber {{ background: #F0E6E0; color: #785648; }}
  .pill-amber .dot {{ background: #9A7463; }}
  .footer {{
    margin-top: auto;
    padding-top: 11px;
    border-top: 1px solid #DDD8CE;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 9.5px;
    color: #8A8A86;
    letter-spacing: 0.02em;
  }}
  .dl-bar {{
    max-width: 540px;
    margin: 12px auto 24px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    font-size: 12px;
    color: #5C5E62;
  }}
  .dl-bar button {{
    background: #9A7463;
    color: #fff;
    border: none;
    border-radius: 8px;
    padding: 7px 14px;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
  }}
  @media print {{ .dl-bar {{ display: none !important; }} }}
</style>
</head>
<body>
  <div class="frame">
    <div class="card">
      <div class="masthead">
        <span class="eyebrow">Comprehensible Input · 阅读档案卡</span>
        <div class="mast-right">
          <span class="date-txt">{html.escape(date_display)}</span>
          <span class="seal">i+1</span>
        </div>
      </div>

      <div class="identity">
        <h1 class="learner-name">{html.escape(name)}</h1>
        <span class="level-pill">{html.escape(identity_tag)}</span>
      </div>

      <div class="kpi-grid">
        <div class="kpi">
          <div class="kpi-k">累计阅读</div>
          <div class="kpi-v">{int(total_readings)} 篇</div>
          <div class="kpi-sub">{int(total_words):,} 词</div>
        </div>
        <div class="kpi">
          <div class="kpi-k">本次覆盖率</div>
          <div class="kpi-v sage-txt">{cov_num:.1f}%</div>
          <div><span class="{cov_sub_cls}">{html.escape(cov_sub)}</span></div>
        </div>
        <div class="kpi">
          <div class="kpi-k">词汇标定</div>
          <div class="kpi-v">{f'~{int(vocab_size):,}' if vocab_size else html.escape(level)}</div>
          <div class="kpi-sub">熟 {int(stats.get('known_count', len(graduated)))} · 卡 {int(stats.get('stumbled_active_count', len(stumbled)))}</div>
        </div>
      </div>

      <div class="gauge-wrap">
        <div class="gauge-labels">
          <span>80%</span><span>90%</span><span class="sweet-lbl">95%–98.4% 甜点区</span><span>100%</span>
        </div>
        <div class="gauge-bar">
          <div class="gauge-zone"></div>
          <div class="gauge-marker" style="left:{bar_pct:.1f}%"></div>
        </div>
      </div>

      <div class="takeaway-box">
        <div class="takeaway-kicker">本次收获 · TAKEAWAY</div>
        <div class="takeaway-title">{html.escape(session["title"])}</div>
        <p class="takeaway-body">{html.escape(takeaway)}</p>
      </div>

      <div class="delta-section">
        {delta_html}
      </div>

      <div class="footer">
        <span>Comprehensible Input + Bionic Reading</span>
        <span>95%–98% i+1 Sweet Spot</span>
      </div>
    </div>
  </div>
  {dl_bar_html}
</body>
</html>
"""


def export_card_png(card_html: str, out_png: Path, fallback_html: str) -> Dict[str, Any]:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    browser = find_chromium()
    if not browser:
        fallback_path = out_png.with_suffix(".card.html")
        fallback_path.write_text(fallback_html, encoding="utf-8")
        return {
            "fallback": True,
            "path": str(fallback_path),
            "note": "No headless Chrome/Chromium/Edge found; open this HTML card in any browser to view or print/save.",
        }
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_html = Path(tmpdir) / "card.html"
        tmp_html.write_text(card_html, encoding="utf-8")
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--window-size=540,720",
            "--force-device-scale-factor=2",
            "--hide-scrollbars",
            f"--screenshot={out_png}",
            tmp_html.resolve().as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode != 0 or not out_png.exists() or out_png.stat().st_size < 10000:
            raise RuntimeError(f"Headless card PNG export failed: rc={res.returncode} stderr={res.stderr}")
    with out_png.open("rb") as f:
        head = f.read(8)
    if head != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"Generated card file is not a valid PNG: header={head!r}")
    return {
        "fallback": False,
        "path": str(out_png),
        "width_hint": 1080,
        "height_hint": 1440,
        "size_bytes": out_png.stat().st_size,
    }


def export_pdf(print_html: str, out_pdf: Path) -> Dict[str, Any]:
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    browser = find_chromium()
    if not browser:
        fallback_path = out_pdf.with_suffix(".print.html")
        fallback_path.write_text(print_html, encoding="utf-8")
        return {
            "fallback": True,
            "path": str(fallback_path),
            "note": "No headless Chrome/Chromium/Edge found; open this print HTML in any browser and Save as PDF (Cmd/Ctrl+P).",
        }
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_html = Path(tmpdir) / "print.html"
        tmp_html.write_text(print_html, encoding="utf-8")
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={out_pdf}",
            tmp_html.resolve().as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode != 0 or not out_pdf.exists() or out_pdf.stat().st_size == 0:
            raise RuntimeError(f"Headless browser PDF export failed: rc={res.returncode} stderr={res.stderr}")
    return {"fallback": False, "path": str(out_pdf), "browser": browser}


def verify_pdf_with_pdfkit(pdf_path: Path, png_dir: Optional[Path] = None) -> Dict[str, Any]:
    if sys.platform != "darwin" or not shutil.which("swift"):
        size = pdf_path.stat().st_size if pdf_path.exists() else 0
        with pdf_path.open("rb") as f:
            head = f.read(5)
        if size <= 1000 or head != b"%PDF-":
            raise RuntimeError(f"PDF header verification failed: size={size}, header={head!r}")
        return {"verified_by": "header_only", "size_bytes": size}

    swift_code = r"""
import Foundation
import PDFKit
import AppKit

let args = CommandLine.arguments
let pdfPath = args[1]
let pngDir = args.count > 2 ? args[2] : ""
guard let doc = PDFDocument(url: URL(fileURLWithPath: pdfPath)) else {
    fputs("ERROR: could not open PDF\n", stderr)
    exit(1)
}
var allText = ""
for i in 0..<doc.pageCount {
    guard let page = doc.page(at: i) else { continue }
    let t = page.string ?? ""
    allText += t + "\n"
    if !pngDir.isEmpty {
        let bounds = page.bounds(for: .mediaBox)
        let scale: CGFloat = 2.0
        let w = Int(bounds.width * scale)
        let h = Int(bounds.height * scale)
        let colorSpace = CGColorSpaceCreateDeviceRGB()
        guard let ctx = CGContext(
            data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
            space: colorSpace, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
        ) else { exit(2) }
        ctx.setFillColor(NSColor.white.cgColor)
        ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
        ctx.scaleBy(x: scale, y: scale)
        page.draw(with: .mediaBox, to: ctx)
        guard let cgImg = ctx.makeImage() else { exit(3) }
        let rep = NSBitmapImageRep(cgImage: cgImg)
        guard let data = rep.representation(using: .png, properties: [:]) else { exit(4) }
        let outURL = URL(fileURLWithPath: pngDir).appendingPathComponent("page_\(i + 1).png")
        try data.write(to: outURL)
    }
}
let hasChinese = allText.range(of: "\\p{Han}", options: .regularExpression) != nil
let hasEnglish = allText.range(of: "[A-Za-z]{3,}", options: .regularExpression) != nil
let summary: [String: Any] = [
    "pages": doc.pageCount,
    "char_count": allText.count,
    "has_chinese": hasChinese,
    "has_english": hasEnglish
]
let json = try JSONSerialization.data(withJSONObject: summary, options: [])
print(String(data: json, encoding: .utf8)!)
"""
    cmd = ["swift", "-", str(pdf_path)]
    if png_dir:
        png_dir.mkdir(parents=True, exist_ok=True)
        cmd.append(str(png_dir))
    res = subprocess.run(cmd, input=swift_code, capture_output=True, text=True, timeout=60)
    if res.returncode != 0:
        raise RuntimeError(f"PDFKit verification failed: {res.stderr.strip()}")
    info = json.loads(res.stdout.strip().splitlines()[-1])
    if png_dir:
        info["png_files"] = sorted(str(p) for p in png_dir.glob("page_*.png"))
    return info


def slugify(text: str) -> str:
    s = re.sub(r"[^\w\u4e00-\u9fff-]+", "-", text.strip().lower()).strip("-")
    return s[:64] or "reading"


def main() -> int:
    parser = argparse.ArgumentParser(description="Render Comprehensible Input + Bionic Reading outputs")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--input", help="Path to structured session JSON")
    src.add_argument("--text-file", help="Path to plain English text file (quick bionic preview)")
    src.add_argument("--card-only", action="store_true", help="Render Reading Profile Card PNG straight from --profile")
    parser.add_argument("--profile", help="Profile id to enrich cumulative stats (required with --card-only)")
    parser.add_argument("--title", default="Comprehensible Input Reading")
    parser.add_argument("--formats", default="html", help="Comma-separated: html,pdf,obsidian,chat,card")
    parser.add_argument("--config-dir", help="Override profile/config directory")
    parser.add_argument("--out-dir", help="Output dir for html/pdf (default: config.default_out_dir)")
    parser.add_argument("--obsidian-dir", help="Override directory for Obsidian .md output")
    parser.add_argument("--wikilinks", help="Comma-separated Obsidian header wikilinks (overrides config)")
    parser.add_argument("--slug", help="Output filename stem (without extension)")
    parser.add_argument("--fixation", type=float, default=0.4)
    parser.add_argument("--saccade", type=int, choices=(1, 2, 3), default=1)
    parser.add_argument("--no-bionic", action="store_true")
    parser.add_argument("--verify-pdf", action="store_true")
    parser.add_argument("--pdf-png-dir", help="Optional dir to save 2x PDFKit PNG renders")
    args = parser.parse_args()

    cfg_dir = profile_mgr.get_config_dir(args.config_dir)
    cfg = profile_mgr.load_config(cfg_dir)

    prof_stats: Dict[str, Any] = {}
    prof_obj = None
    if args.profile or (args.card_only):
        prof_obj = profile_mgr.load_profile(cfg_dir, args.profile)
        if args.card_only and prof_obj is None:
            print(f"Error: profile {args.profile!r} not found for --card-only.", file=sys.stderr)
            return 1
        if prof_obj is not None:
            prof_stats = profile_mgr.compute_stats(prof_obj)

    if args.card_only:
        latest = (prof_stats.get("recent_readings") or [{}])[0]
        raw_data = {
            "title": latest.get("title") or "Comprehensible Input Reading Log",
            "date": latest.get("date") or dt.date.today().isoformat(),
            "learner": {
                "profile_id": prof_obj["id"],
                "name": prof_obj.get("name", prof_obj["id"]),
                "level": prof_obj.get("level", "B2"),
                "exam_alias": prof_obj.get("exam_alias", ""),
            },
            "mode": latest.get("mode", "scaffold"),
            "diagnosis": {
                "word_count": latest.get("word_count", 0),
                "known_coverage_pct": latest.get("coverage"),
                "vocab_size": prof_stats.get("vocab_size"),
            },
            "paragraphs": [],
            "glosses": [],
            "graduated_words": prof_stats.get("recent_known", []),
            "stumbled_words": prof_stats.get("top_stumbled", []),
            "stats": prof_stats,
        }
        formats = ["card"]
    elif args.input:
        raw_data = json.loads(Path(args.input).expanduser().read_text(encoding="utf-8"))
        if not prof_stats:
            pid = (raw_data.get("learner") or {}).get("profile_id")
            if pid and cfg_dir.exists():
                p = profile_mgr.load_profile(cfg_dir, pid)
                if p:
                    prof_stats = profile_mgr.compute_stats(p)
        if prof_stats and not raw_data.get("stats"):
            raw_data["stats"] = prof_stats
        formats = [x.strip().lower() for x in args.formats.split(",") if x.strip()]
    else:
        txt = Path(args.text_file).expanduser().read_text(encoding="utf-8")
        raw_data = {
            "title": args.title,
            "mode": "bionic",
            "paragraphs": [p.strip() for p in re.split(r"\n{2,}", txt) if p.strip()],
            "glosses": [],
            "reflection": [],
            "stats": prof_stats,
        }
        formats = [x.strip().lower() for x in args.formats.split(",") if x.strip()]

    session = _normalize_session(raw_data)
    out_dir_raw = args.out_dir if args.out_dir is not None else cfg.get("default_out_dir", "~/Documents/Comprehensible-Input")
    out_dir = Path(out_dir_raw).expanduser()
    obs_raw = args.obsidian_dir if args.obsidian_dir is not None else (cfg.get("obsidian_dir") or out_dir_raw)
    obs_dir = Path(obs_raw).expanduser()
    if args.wikilinks is not None:
        wikilinks = [x.strip() for x in args.wikilinks.split(",") if x.strip()]
    else:
        wikilinks = list(cfg.get("obsidian_wikilinks") or [])
    slug = args.slug or slugify(session["title"])
    bionic_enabled = not args.no_bionic

    written: Dict[str, Any] = {}
    for fmt in formats:
        if fmt == "html":
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / f"{slug}.html"
            path.write_text(render_html(session, args.fixation, args.saccade, bionic_enabled), encoding="utf-8")
            written["html"] = str(path)
        elif fmt == "pdf":
            path = out_dir / f"{slug}.pdf"
            phtml = render_print_html(session, args.fixation, args.saccade, bionic_enabled)
            pdf_res = export_pdf(phtml, path)
            if pdf_res["fallback"]:
                written["pdf_fallback"] = pdf_res
            else:
                written["pdf"] = pdf_res["path"]
                if args.verify_pdf or args.pdf_png_dir:
                    png_dir = Path(args.pdf_png_dir).expanduser() if args.pdf_png_dir else None
                    written["pdf_check"] = verify_pdf_with_pdfkit(path, png_dir)
        elif fmt == "obsidian":
            obs_dir.mkdir(parents=True, exist_ok=True)
            path = obs_dir / f"{slug}.md"
            path.write_text(
                render_obsidian(session, args.fixation, args.saccade, bionic_enabled, wikilinks=wikilinks),
                encoding="utf-8",
            )
            written["obsidian"] = str(path)
        elif fmt == "chat":
            chat_md = render_chat(session, args.fixation, args.saccade, bionic_enabled)
            if len(formats) == 1 and args.out_dir is None:
                print(chat_md)
                return 0
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / f"{slug}.chat.md"
            path.write_text(chat_md, encoding="utf-8")
            written["chat"] = str(path)
        elif fmt == "card":
            out_dir.mkdir(parents=True, exist_ok=True)
            png_path = out_dir / f"{slug}-card.png"
            card_html = render_card_html(session, for_screenshot=True)
            fb_html = render_card_html(session, for_screenshot=False)
            card_res = export_card_png(card_html, png_path, fb_html)
            if card_res["fallback"]:
                written["card_fallback"] = card_res
            else:
                written["card"] = card_res["path"]
                written["card_info"] = card_res
        else:
            print(f"Error: unknown format {fmt!r}", file=sys.stderr)
            return 1

    print(json.dumps({"ok": True, "outputs": written}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
