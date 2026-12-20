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
    for c in candidates:
        p = Path(c)
        if p.is_file():
            return str(p)
    return None

# Match protected spans first so they are never bionic-bolded
PROTECTED_PAT = re.compile(
    r"(`[^`]+`)"                                         # inline code
    r"|(\[([^\]]+)\]\(([^)]+)\))"                        # markdown link [text](url)
    r"|(https?://[^\s<>)\]]+)"                           # bare URL
    r"|([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})" # email
    r"|(&[A-Za-z0-9#]+;)"                                # HTML entity
)
TOKEN_WORD_PAT = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*")
CJK_OR_NON_ASCII_PAT = re.compile(r"[^\x00-\x7F]")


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


def _build_gloss_matcher(glosses: List[Dict[str, Any]]) -> Tuple[Optional[re.Pattern], Dict[str, int]]:
    """Build single longest-match-first regex mapping lowercase phrase -> 1-based gloss index."""
    if not glosses:
        return None, {}
    form_to_idx: Dict[str, int] = {}
    patterns: List[str] = []
    for i, g in enumerate(glosses, start=1):
        candidates = [g.get("term", "")]
        for f in g.get("forms", []) or []:
            candidates.append(f)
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
    regex = re.compile(r"(?<![A-Za-z])(?:" + "|".join(patterns) + r")(?![A-Za-z])", re.IGNORECASE)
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
        elif m.group(2):  # markdown link [label](url)
            label, url = m.group(3), m.group(4)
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
        "glosses": ordered_glosses,
        "reflection": data.get("reflection", []) or [],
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
        elif kind in ("h1", "h2", "h3"):
            lines.append(f"#### {render_paragraph(body, fixation, saccade, gloss_regex, form_to_idx, seen, wrap_word, wrap_gloss, esc, link, code, bionic_enabled)}")
        elif kind == "quote":
            lines.append(f"> {render_paragraph(body, fixation, saccade, gloss_regex, form_to_idx, seen, wrap_word, wrap_gloss, esc, link, code, bionic_enabled)}")
        else:
            lines.append(render_paragraph(body, fixation, saccade, gloss_regex, form_to_idx, seen, wrap_word, wrap_gloss, esc, link, code, bionic_enabled))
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
        lines.append("**读后微巩固**")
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
        return s

    def link(label: str, url: str) -> str:
        return f'<a href="{html.escape(url, quote=True)}">{label}</a>'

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
        lines.append("> [!question]- 读后微巩固")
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
        return f'<a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener">{label}</a>'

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
    gloss_json = json.dumps(glosses, ensure_ascii=False).replace("</", "<\\/")
    profile_id = json.dumps(learner.get("profile_id", "self"), ensure_ascii=False)
    storage_key = json.dumps(f"ci_reader::{session['title']}::{learner.get('profile_id', 'self')}", ensure_ascii=False)
    init_state_json = json.dumps(
        {"enabled": bionic_enabled, "fixation": fixation, "saccade": saccade},
        ensure_ascii=False,
    )
    reflection_html = ""
    if session["reflection"]:
        items = "".join(f"<li>{html.escape(q)}</li>" for q in session["reflection"])
        reflection_html = f"""
        <section class="card reflection-card">
          <details open>
            <summary>读后微巩固 <span class="muted">（1–2 题，用英文简短复述即可）</span></summary>
            <ol class="reflection-list">{items}</ol>
            <textarea id="notes-box" placeholder="在这里写下你的 1–2 句英文复述或想法（自动保存在本地浏览器）..."></textarea>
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
    --bg: #FAF8F3;
    --surface: #FFFFFF;
    --surface-soft: #F3EFE6;
    --border: #E5DFD3;
    --ink: #181B20;
    --ink-soft: #596270;
    --muted: #7C8594;
    --accent: #B45309;
    --accent-bg: #FEF3C7;
    --sage: #2F6F4E;
    --sage-bg: #E6F4EC;
    --danger: #B91C1C;
    --danger-bg: #FEE2E2;
    --font-size: 19px;
    --line-height: 1.85;
    --reading-font: "Georgia", "Songti SC", "STSong", "PingFang SC", serif;
    --ui-font: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Helvetica Neue", sans-serif;
  }}
  [data-theme="sepia"] {{
    --bg: #F3ECD8;
    --surface: #FAF4E6;
    --surface-soft: #EAE1C8;
    --border: #D9CCA8;
    --ink: #2B241B;
    --ink-soft: #635747;
    --muted: #847662;
  }}
  [data-theme="night"] {{
    --bg: #15181E;
    --surface: #1D2129;
    --surface-soft: #252A34;
    --border: #323946;
    --ink: #E8ECF2;
    --ink-soft: #9CA6B8;
    --muted: #7D8799;
    --accent: #F59E0B;
    --accent-bg: rgba(245, 158, 11, 0.16);
    --sage: #4ADE80;
    --sage-bg: rgba(74, 222, 128, 0.14);
    --danger: #F87171;
    --danger-bg: rgba(248, 113, 113, 0.16);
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
    width: 15%; /* 95%-98% */
    top: 0;
    bottom: 0;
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
  .br {{ font-weight: 400; color: color-mix(in srgb, var(--ink) 78%, var(--bg)); }}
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
  @media print {{
    .topbar, #progress-bar, #popover, .feedback-card {{ display: none !important; }}
    .container {{ max-width: none; padding: 0; }}
    body {{ background: #fff; color: #000; }}
  }}
</style>
</head>
<body class="{'' if bionic_enabled else 'bionic-off'}">
<div id="progress-bar"></div>
<header class="topbar">
  <div class="topbar-inner">
    <div class="ctrl-group">
      <button id="btn-bionic" class="{'active' if bionic_enabled else ''}">仿生 {'开' if bionic_enabled else '关'}</button>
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
    <div class="ctrl-group">
      <span class="ctrl-label">提示</span>
      <select id="sel-gloss" aria-label="词块提示">
        <option value="all">全部提示</option>
        <option value="first">仅首次</option>
        <option value="hide">纯净隐藏</option>
      </select>
      <button id="btn-default-zh" title="弹窗默认展开中文">中文默认关</button>
      <button id="btn-pick-mode" title="开启后点击任意单词标卡壳（或按住 Option 点击）">自由点词</button>
    </div>
    <div class="ctrl-group">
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
        <div class="stat"><div class="stat-k">FK 年级</div><div class="stat-v">{diag.get("fk_grade", "—")}</div></div>
        <div class="stat"><div class="stat-k">FRE 易读度</div><div class="stat-v">{diag.get("fre", "—")}</div></div>
        <div class="stat"><div class="stat-k">标注词块</div><div class="stat-v">{len(glosses)}</div></div>
      </div>
      <div class="sweet-bar-wrap">
        <div class="sweet-bar-labels"><span>80%</span><span>90%</span><span style="color:var(--sage);font-weight:600">95%–98% 甜点区</span><span>100%</span></div>
        <div class="sweet-bar">
          <div class="sweet-zone"></div>
          <div class="sweet-marker" style="left:{bar_pct:.1f}%"></div>
        </div>
      </div>
      <div class="diag-note">{html.escape(diag.get("note", "点击带虚线词块先看英英解释；按住 Option 点击任意单词也可标记卡壳。"))}</div>
    </details>
  </section>

  <article id="article-body">
    {body_html}
  </article>

  {reflection_html}

  <section class="card feedback-card">
    <div class="feedback-row">
      <div><strong>本次词汇反馈：</strong>卡壳 <span id="cnt-stumbled">0</span> · 已标熟 <span id="cnt-known">0</span></div>
      <div>
        <button id="btn-copy-fb">复制反馈给 AI</button>
        <span id="copy-toast"></span>
      </div>
    </div>
    <div id="word-chips" class="word-chips"></div>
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
  const INIT_BIONIC = {init_state_json};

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
  }}, (() => {{
    try {{ return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{{}}"); }} catch {{ return {{}}; }}
  }})());

  const save = () => {{ try {{ localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); }} catch {{}} }};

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

  document.addEventListener("click", (e) => {{
    if (!pop.contains(e.target) && !e.target.closest(".gl")) pop.classList.remove("open");
  }});
  document.addEventListener("keydown", (e) => {{
    if (e.key === "Escape") pop.classList.remove("open");
  }});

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
          <h2>读后微巩固 <span class="sub">（用 1–2 句英文简短复述）</span></h2>
          <ol>{items}</ol>
          <div class="write-lines">
            <div class="wline"></div>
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
    margin: 18mm 18mm 20mm 18mm;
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
    border-bottom: 1.5px solid #181B20;
    padding-bottom: 10pt;
    margin-bottom: 16pt;
  }}
  .eyebrow {{
    font-size: 8.5pt;
    color: #B45309;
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
    font-size: 11.2pt;
    line-height: 1.78;
    color: #111317;
  }}
  article p {{ margin: 0 0 10.5pt; orphans: 3; widows: 3; }}
  article h2 {{ font-size: 13.5pt; margin: 14pt 0 6pt; break-after: avoid; }}
  article h3 {{ font-size: 11.8pt; margin: 11pt 0 5pt; break-after: avoid; }}
  article blockquote {{
    margin: 10pt 0;
    padding: 5pt 11pt;
    border-left: 2.5pt solid #B45309;
    background: #FAF8F3;
    color: #374151;
  }}
  .bf {{ font-weight: 700; color: #111317; }}
  .br {{ font-weight: 400; color: #4B5563; }}
  .gl-print {{
    border-bottom: 1pt dotted #B45309;
    padding-bottom: 0.5pt;
  }}
  .gl-print.recycled {{ border-bottom-color: #2F6F4E; }}
  .gn-print {{
    font-family: -apple-system, "PingFang SC", sans-serif;
    font-size: 6.5pt;
    color: #B45309;
    font-weight: 700;
    margin-left: 1pt;
    vertical-align: super;
  }}
  .gl-print.recycled .gn-print {{ color: #2F6F4E; }}
  .glossary-section, .reflection-section {{
    margin-top: 18pt;
    padding-top: 10pt;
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
    gap: 7pt 12pt;
  }}
  .g-card {{
    border: 0.6pt solid #E5E7EB;
    border-radius: 4pt;
    padding: 6pt 8pt;
    background: #FAF8F3;
    break-inside: avoid;
    font-size: 8.5pt;
    line-height: 1.42;
  }}
  .g-head {{ margin-bottom: 2pt; }}
  .g-num {{
    display: inline-block;
    min-width: 12pt;
    text-align: center;
    background: #B45309;
    color: #fff;
    border-radius: 2pt;
    font-size: 7pt;
    font-weight: 700;
    padding: 0 2pt;
    margin-right: 3pt;
  }}
  .g-ipa {{ font-size: 7.8pt; color: #6B7280; margin-left: 3pt; }}
  .g-pos {{ color: #B45309; font-style: italic; font-size: 8pt; }}
  .rec-tag {{
    font-size: 6.8pt;
    color: #2F6F4E;
    background: #E6F4EC;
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
    height: 19pt;
    border-bottom: 0.6pt solid #D1D5DB;
  }}
</style>
</head>
<body>
  <header class="doc-header">
    <div class="eyebrow">可理解输入 · 仿生阅读讲义</div>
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
    parser.add_argument("--title", default="Comprehensible Input Reading")
    parser.add_argument("--formats", default="html", help="Comma-separated: html,pdf,obsidian,chat")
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

    if args.input:
        raw_data = json.loads(Path(args.input).expanduser().read_text(encoding="utf-8"))
    else:
        txt = Path(args.text_file).expanduser().read_text(encoding="utf-8")
        raw_data = {
            "title": args.title,
            "mode": "bionic",
            "paragraphs": [p.strip() for p in re.split(r"\n{2,}", txt) if p.strip()],
            "glosses": [],
            "reflection": [],
        }

    session = _normalize_session(raw_data)
    formats = [x.strip().lower() for x in args.formats.split(",") if x.strip()]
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
        else:
            print(f"Error: unknown format {fmt!r}", file=sys.stderr)
            return 1

    print(json.dumps({"ok": True, "outputs": written}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
