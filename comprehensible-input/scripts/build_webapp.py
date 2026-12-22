#!/usr/bin/env python3
"""Build a self-contained offline Morandi HTML web app (zero CDN, zero API key).

Single source of truth: imports analyze.py and profile_mgr.py directly and encodes
the full 71k+ Zipf + CEFR-core wordlist as front-coded ASCII ([A-Z][a-z]*\\d{3}).
No DecompressionStream required — works instantaneously on older iOS Safari,
WeChat X5 WebView, Android, and desktop browsers completely offline.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
DEFAULT_OUT = SKILL_ROOT / "dist" / "comprehensible-input-reader.html"

sys.path.insert(0, str(SCRIPT_DIR))
import analyze  # noqa: E402
import profile_mgr  # noqa: E402

DEMO_LIBRARY = [
    {
        "id": "ai",
        "tag": "🤖 AI 科技",
        "mode": "adapt",
        "vocab": 3200,
        "badge": "日常重启 · 95.8%",
        "title": "Why AI Makes 'Average' Work Harder to Spot",
        "orig": """Generative artificial intelligence has precipitated a subtle paradox across knowledge-intensive workplaces: producing syntactically immaculate memos, analytical briefs, and boilerplate code has become virtually frictionless, yet discerning genuine rigor beneath that polished veneer has grown markedly harder. When fluent prose can be synthesized instantaneously, superficial plausibility routinely masquerades as substantive insight, inundating managers and engineers alike with plausible-sounding artifacts that conceal brittle assumptions. Consequently, the scarcest professional asset is no longer rapid drafting speed, but calibrated editorial judgment—the capacity to interrogate premises, identify missing constraints, and distinguish persuasive rhetoric from verifiable truth.""",
        "sweet": """New AI tools have created a quiet paradox in modern offices. Writing clean memos, neat summaries, and basic code now takes almost no effort. Yet learning to distinguish real thinking from polished noise has become much harder.

When software generates fluent paragraphs in seconds, weak ideas easily hide behind confident wording. Busy teams soon face a flood of handsome reports that look solid on the surface, while resting on superficial facts underneath. Reading through all that extra text adds real friction and drains attention from work that actually matters.

Because drafting is now cheap, the most valuable skill at work is shifting fast. Speed at the keyboard matters less than calm judgment. Strong professionals spend more energy questioning assumptions, spotting hidden constraints, and testing whether a neat claim holds up in real life.

AI works best when you treat it like a fast first draft rather than a final answer. Keep your own taste sharp, ask sharper questions, and do not let smooth wording replace clear thinking.

---GLOSSES---
paradox | n. | a situation with two true sides that seem to fight each other | 悖论、反常现象 | a quiet ~ / modern ~
distinguish | v. | to clearly tell the difference between two similar things | 区分、辨别 | ~ A from B
fluent | adj. | smooth, natural, and easy to read or speak | 流畅的 | ~ prose / ~ reader
superficial | adj. | only on the surface, without real depth | 肤浅的、表面的 | ~ facts / ~ analysis
friction | n. | small resistance or effort that slows work down | 阻力、摩擦 | add ~ / reduce ~
constraints | n. | real-world limits or rules that shape a choice | 约束、限制条件 | hidden ~ / budget ~""",
    },
    {
        "id": "biz",
        "tag": "💼 商业职场",
        "mode": "adapt",
        "vocab": 3200,
        "badge": "日常重启 · 97.0%",
        "title": "Why Smart Teams Still Make Bad Decisions",
        "orig": """High-performing organizations frequently succumb to flawed strategic initiatives not because executives lack analytical acumen, but because institutional incentives quietly penalize candid dissent during pivotal planning reviews. Once a senior sponsor champions an ambitious roadmap with polished slides and optimistic projections, psychological conformity takes hold: skeptical peers soften their reservations to preserve collegial harmony, while uncomfortable operational bottlenecks are deferred as minor execution details. To counteract this structural blind spot, behavioral economists advocate running a brief pre-mortem before committing resources—inviting the team to assume the project has already failed twelve months later and work backward to diagnose every plausible cause.""",
        "sweet": """Smart teams still launch bad projects, and the reason is rarely a lack of talent. More often, office habits quietly reward agreement and make honest doubt feel awkward during key planning meetings.

Once a senior leader presents a big plan with neat slides and bright numbers, quiet pressure takes over the room. People who notice real risks soften their concerns so they do not look negative. Tough details get pushed aside as small problems to fix later, until the whole team builds momentum in the wrong direction.

A simple habit can break that blind spot before any money is spent. Behavioral researchers suggest a short exercise called a pre-mortem. Before starting work, the team imagines that the project has already failed one year from now. Everyone spends ten minutes writing down the most likely reasons it went wrong.

Because failure is treated as a fact rather than an attack on the leader, quiet teammates finally speak up. A twenty-minute check often saves months of costly rework.

---GLOSSES---
soften | v. | to make criticism or words gentler and less direct | 缓和、委婉表达 | ~ their concerns / ~ the blow
blind spot | n. | an area you fail to notice even when it is important | 盲区 | break a ~ / structural ~
behavioral | adj. | related to how people actually act and make choices | 行为（学）的 | ~ researchers / ~ economics
pre-mortem | n. | a team check imagining a project has already failed before launch | 事前验尸复盘 | run a brief ~
momentum | n. | force that keeps a plan or habit moving forward | 势头、惯性 | build ~ in the wrong direction
rework | n. | time wasted fixing work that was done wrong the first time | 返工 | costly ~ / avoid ~""",
    },
    {
        "id": "psy",
        "tag": "🧠 心理成长",
        "mode": "scaffold",
        "vocab": 6500,
        "badge": "外刊门槛 · 96.3% 原文直读",
        "title": "Why Waiting for Motivation Keeps Busy Adults Stuck",
        "orig": "",
        "sweet": """Most busy adults treat motivation as a prerequisite for action. They wait for a burst of energy before opening an English essay, starting a workout, or tackling a stalled side project. Yet psychology consistently reveals the opposite order. Motivation is rarely the spark that launches a habit. It is the byproduct that arrives only after a small step proves to your brain that the task is manageable.

When a goal feels heavy—like forcing yourself through a dense foreign book after a long day at work—your brain quietly reads it as a threat and nudges you toward easy distractions. Pure willpower seldom wins that daily tug-of-war for more than a week.

A better strategy is shrinking the entry bar until resistance almost fades away. Read one sharp page where 97 percent of the words already feel familiar, or write three rough lines before closing your laptop. Once that small start removes the dread, momentum builds naturally, and steady reading feels almost effortless.

---GLOSSES---
prerequisite | n. | something that must exist before another thing can happen | 先决条件 | treat A as a ~ for B
byproduct | n. | a useful side result created while doing something else | 副产品、衍生结果 | a ~ of action
manageable | adj. | small or clear enough to handle without feeling stressed | 可应对的、不吃力的 | feel ~ / ~ first step
nudges | v. | gently pushes someone toward a choice without forcing them | 轻推、暗中引导 | ~ you toward distractions
willpower | n. | the mental strength to force yourself through hard tasks | 意志力 | pure ~ seldom lasts
effortless | adj. | feeling smooth and easy, with little strain | 毫不费力的 | feel almost ~""",
    },
]
DEMO_SWEET_TEXT = DEMO_LIBRARY[0]["sweet"]


def encode_front_coded(freq_map: Dict[str, float]) -> str:
    """Encode sorted lowercase ASCII word -> zipf as compact front-coded ASCII."""
    parts = []
    prev = ""
    for w in sorted(freq_map.keys()):
        if not w.isascii() or not w.isalpha():
            continue
        z = freq_map[w]
        z_int = max(0, min(999, int(round(z * 100))))
        plen = 0
        m = min(len(prev), len(w), 25)
        while plen < m and prev[plen] == w[plen]:
            plen += 1
        parts.append(f"{chr(65 + plen)}{w[plen:]}{z_int:03d}")
        prev = w
    return "".join(parts)


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="paper" data-font="serif">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>可理解输入 · 仿生阅读离线工作台</title>
<style>
  :root {
    --bg: #F2EFEA;
    --surface: #F7F5F0;
    --surface-soft: #EFECE6;
    --surface-tint: #F1EEE8;
    --border: #DDD8CE;
    --ink: #2E3033;
    --ink-soft: #5C5E62;
    --muted: #8A8A86;
    --accent: #9A7463;
    --accent-dark: #785648;
    --accent-bg: #F0E6E0;
    --sage: #6E8578;
    --sage-dark: #4E6659;
    --sage-bg: #E6ECE8;
    --sage-btn-bg: #4E6659;
    --sage-btn-fg: #fff;
    --slate: #8E969C;
    --slate-dark: #4C5257;
    --slate-bg: #E8EAEB;
    --rose: #A36B6B;
    --rose-dark: #884949;
    --rose-bg: #F3E7E7;
    --reading-font: "Georgia", "Songti SC", "STSong", "PingFang SC", serif;
    --ui-font: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Helvetica Neue", sans-serif;
    --font-size: 18px;
    --line-height: 1.82;
  }
  [data-theme="sepia"] {
    --bg: #EFEAE0;
    --surface: #F6F2E9;
    --surface-soft: #E6E0D3;
    --surface-tint: #ECE6DA;
    --border: #D6CEBE;
    --ink: #33302B;
    --ink-soft: #67625A;
    --muted: #8E877B;
  }
  [data-theme="night"] {
    --bg: #1B1D21;
    --surface: #23262B;
    --surface-soft: #2B2F36;
    --surface-tint: #272B32;
    --border: #383D45;
    --ink: #E2E0DC;
    --ink-soft: #A5A4A0;
    --muted: #828380;
    --accent: #C29F8F;
    --accent-dark: #D4B5A7;
    --accent-bg: rgba(194, 159, 143, 0.16);
    --sage: #88A394;
    --sage-dark: #A1BBAE;
    --sage-bg: rgba(136, 163, 148, 0.15);
    --sage-btn-bg: #4E6659;
    --sage-btn-fg: #fff;
    --slate: #9CA6AE;
    --slate-dark: #C2CBD1;
    --slate-bg: rgba(156, 166, 174, 0.15);
    --rose: #C99595;
    --rose-dark: #E2B0B0;
    --rose-bg: rgba(201, 149, 149, 0.16);
  }
  [data-font="sans"] {
    --reading-font: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Hiragino Sans GB", sans-serif;
  }
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  html, body {
    margin: 0;
    padding: 0;
    background: var(--bg);
    color: var(--ink);
    font-family: var(--ui-font);
    overflow-x: hidden;
    -webkit-font-smoothing: antialiased;
  }
  .topbar {
    position: sticky;
    top: 0;
    z-index: 40;
    background: var(--bg);
    background: color-mix(in srgb, var(--bg) 93%, transparent);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border-bottom: 1px solid var(--border);
  }
  .topbar-inner {
    max-width: 820px;
    margin: 0 auto;
    padding: 10px 14px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .brand-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
  }
  .brand {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 13.5px;
    font-weight: 700;
    color: var(--ink);
    letter-spacing: 0.01em;
  }
  .seal {
    font-family: Georgia, serif;
    font-size: 10.5px;
    color: var(--accent);
    border: 1.5px solid var(--accent);
    border-radius: 5px;
    padding: 1px 6px;
    line-height: 1.25;
  }
  .status-pill {
    font-size: 11px;
    color: var(--sage-dark);
    background: var(--sage-bg);
    padding: 3px 9px;
    border-radius: 99px;
    white-space: nowrap;
  }
  .tabs {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 6px;
    background: var(--surface-soft);
    padding: 4px;
    border-radius: 10px;
    border: 1px solid var(--border);
  }
  .tab-btn {
    border: none;
    background: transparent;
    color: var(--ink-soft);
    font-size: 13px;
    font-weight: 600;
    padding: 8px 6px;
    border-radius: 7px;
    cursor: pointer;
    min-height: 38px;
    transition: background .15s, color .15s;
  }
  .tab-btn.active {
    background: var(--surface);
    color: var(--ink);
    box-shadow: 0 1px 3px rgba(46, 48, 51, 0.08);
  }
  .container {
    max-width: 820px;
    margin: 0 auto;
    padding: 16px 14px 72px;
  }
  .pane { display: none; }
  .pane.active { display: block; }
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 16px;
    margin-bottom: 14px;
  }
  .card-title {
    margin: 0 0 10px;
    font-size: 14px;
    font-weight: 700;
    color: var(--ink);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
  }
  .muted { color: var(--muted); font-size: 12px; font-weight: 400; }
  details.learner-card > summary {
    list-style: none;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 13.5px;
    font-weight: 700;
  }
  details.learner-card > summary::-webkit-details-marker { display: none; }
  details.learner-card[open] > summary { margin-bottom: 12px; }
  .summary-pill {
    font-size: 12px;
    font-weight: 600;
    color: var(--accent-dark);
    background: var(--accent-bg);
    padding: 3px 10px;
    border-radius: 99px;
  }
  .profile-row {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    margin-bottom: 12px;
  }
  select, input[type="text"], textarea, button {
    font-family: var(--ui-font);
    font-size: 13.5px;
    color: var(--ink);
  }
  select, input[type="text"] {
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 7px 10px;
    min-height: 38px;
  }
  textarea {
    width: 100%;
    min-height: 150px;
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px;
    line-height: 1.6;
    resize: vertical;
  }
  .btn {
    border: 1px solid var(--border);
    background: var(--surface-soft);
    color: var(--ink);
    border-radius: 9px;
    padding: 8px 13px;
    min-height: 40px;
    font-weight: 600;
    font-size: 13px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    text-decoration: none;
    transition: opacity .15s, border-color .15s;
  }
  .btn:hover { border-color: var(--accent); }
  .btn:active { opacity: 0.85; }
  .btn-primary {
    background: var(--accent);
    color: #fff;
    border-color: var(--accent);
  }
  .btn-sage {
    background: var(--sage-btn-bg);
    color: var(--sage-btn-fg);
    border-color: var(--sage-btn-bg);
  }
  .btn-danger {
    color: var(--rose-dark);
    border-color: var(--rose);
    background: var(--rose-bg);
  }
  .btn-sm { min-height: 34px; padding: 5px 10px; font-size: 12px; border-radius: 7px; }
  .btn-row {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 10px;
  }
  .preset-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 10px;
  }
  .preset-btn {
    border: 1px solid var(--border);
    background: var(--bg);
    color: var(--ink-soft);
    border-radius: 99px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    min-height: 34px;
  }
  .preset-btn.active {
    background: var(--slate-bg);
    color: var(--slate-dark);
    border-color: var(--slate);
  }
  .slider-row {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 12.5px;
    color: var(--ink-soft);
  }
  .slider-row input[type="range"] { flex: 1; accent-color: var(--accent); min-height: 28px; }
  .vocab-badge {
    font-family: Georgia, serif;
    font-weight: 700;
    color: var(--accent-dark);
    font-size: 14px;
    white-space: nowrap;
  }
  .placement-box {
    margin-top: 12px;
    padding: 12px;
    background: var(--surface-tint);
    border: 1px solid var(--border);
    border-radius: 10px;
    display: none;
  }
  .placement-box.open { display: block; }
  .quiz-words {
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
    margin: 10px 0;
  }
  .quiz-pill {
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--ink);
    border-radius: 99px;
    padding: 6px 12px;
    font-size: 13px;
    cursor: pointer;
    min-height: 36px;
  }
  .quiz-pill.on {
    background: var(--sage-bg);
    border-color: var(--sage);
    color: var(--sage-dark);
    font-weight: 600;
  }
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    margin-bottom: 12px;
  }
  .kpi {
    background: var(--surface-soft);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px;
  }
  .kpi-k { font-size: 10.5px; color: var(--muted); margin-bottom: 3px; }
  .kpi-v { font-family: Georgia, "PingFang SC", serif; font-size: 20px; font-weight: 700; line-height: 1.15; }
  .kpi-v.sage { color: var(--sage-dark); }
  .kpi-v.clay { color: var(--accent-dark); }
  .kpi-sub { font-size: 10.5px; color: var(--ink-soft); margin-top: 3px; }
  .gauge-labels {
    display: flex;
    justify-content: space-between;
    font-size: 10.5px;
    color: var(--muted);
    margin-bottom: 4px;
  }
  .gauge-bar {
    position: relative;
    height: 9px;
    background: var(--surface-soft);
    border-radius: 99px;
    margin-bottom: 10px;
  }
  .gauge-zone {
    position: absolute;
    left: 75%;
    width: 17%;
    top: 0;
    bottom: 0;
    border-radius: 3px;
    background: rgba(110, 133, 120, 0.42);
    background: color-mix(in srgb, var(--sage) 42%, transparent);
  }
  .gauge-marker {
    position: absolute;
    top: -3px;
    bottom: -3px;
    width: 5px;
    border-radius: 3px;
    background: var(--accent);
    transform: translateX(-2.5px);
  }
  .verdict-note {
    font-size: 13px;
    line-height: 1.55;
    padding: 9px 12px;
    border-radius: 9px;
    background: var(--surface-tint);
    border-left: 3px solid var(--accent);
    color: var(--ink-soft);
    margin-bottom: 10px;
  }
  .verdict-note.sweet { border-left-color: var(--sage); }
  .syntax-warn {
    font-size: 12px;
    color: var(--accent-dark);
    background: var(--accent-bg);
    border-radius: 8px;
    padding: 7px 10px;
    margin-bottom: 10px;
  }
  .pill-group-label { font-size: 11.5px; font-weight: 600; color: var(--muted); margin: 8px 0 5px; }
  .pill-wrap { display: flex; flex-wrap: wrap; gap: 6px; }
  .word-pill {
    font-size: 12px;
    padding: 3px 9px;
    border-radius: 99px;
    border: 1px solid transparent;
    cursor: pointer;
  }
  .word-pill.i1 { background: var(--sage-bg); color: var(--sage-dark); }
  .word-pill.i2 { background: var(--accent-bg); color: var(--accent-dark); }
  .word-pill.rec { background: var(--slate-bg); color: var(--slate-dark); }
  .reader-toolbar {
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
    align-items: center;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 14px;
  }
  .reader-toolbar select { min-height: 34px; padding: 4px 8px; font-size: 12px; }
  .reader-article {
    font-family: var(--reading-font);
    font-size: var(--font-size);
    line-height: var(--line-height);
    color: var(--ink);
  }
  .reader-article p { margin: 0 0 1.2em; }
  .reader-article h2 { font-size: 1.3em; margin: 1.4em 0 0.6em; }
  .reader-article code { font-family: ui-monospace, Menlo, monospace; font-size: 0.86em; background: var(--surface-soft); padding: 1px 5px; border-radius: 4px; }
  .reader-article a { color: var(--accent); text-decoration: underline; }
  .speaking-para { background: var(--sage-bg); border-radius: 8px; padding: 4px 8px; margin-left: -8px; margin-right: -8px; }
  .bf { font-weight: 700; color: var(--ink); }
  .br { font-weight: 400; color: var(--ink-soft); color: color-mix(in srgb, var(--ink) 78%, var(--bg)); }
  body.bionic-off .bf { font-weight: 400; color: inherit; }
  body.bionic-off .br { color: inherit; }
  .bw { cursor: pointer; border-radius: 3px; }
  .bw.hl-i1 { border-bottom: 1.5px dotted var(--sage); }
  .bw.hl-i2 { border-bottom: 1.5px dotted var(--accent); }
  .bw.hl-rec { border-bottom: 1.5px solid var(--slate); }
  .bw.has-gloss { border-bottom-style: solid; }
  .bw.is-stumbled { background: var(--rose-bg); border-bottom: 1.5px solid var(--rose); }
  .bw.is-known { border-bottom-color: transparent; }
  .reader-legend {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 11.5px;
    color: var(--muted);
    margin-bottom: 12px;
  }
  .dot { display: inline-block; width: 7px; height: 7px; border-radius: 50%; margin-right: 4px; vertical-align: middle; }
  .gloss-table-wrap {
    margin-top: 14px;
    padding-top: 12px;
    border-top: 1px dashed var(--border);
  }
  .gloss-item {
    padding: 8px 10px;
    border-radius: 9px;
    background: var(--surface-tint);
    margin-bottom: 7px;
    font-size: 13px;
    line-height: 1.5;
  }
  #word-bar {
    position: fixed;
    left: 50%;
    bottom: 14px;
    transform: translateX(-50%);
    z-index: 90;
    width: min(94vw, 560px);
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    box-shadow: 0 12px 32px rgba(46, 48, 51, 0.16);
    padding: 13px 15px;
    display: none;
    flex-direction: column;
    gap: 8px;
  }
  #word-bar.open { display: flex; }
  .wb-top {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 10px;
  }
  .wb-word { font-size: 17px; font-weight: 700; }
  .wb-meta { font-size: 11.5px; color: var(--muted); margin-top: 2px; }
  .wb-tier {
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 99px;
    white-space: nowrap;
  }
  .wb-tier.i1 { background: var(--sage-bg); color: var(--sage-dark); }
  .wb-tier.i2 { background: var(--accent-bg); color: var(--accent-dark); }
  .wb-tier.rec { background: var(--slate-bg); color: var(--slate-dark); }
  .wb-tier.known { background: var(--surface-soft); color: var(--ink-soft); }
  .wb-def {
    font-size: 13px;
    color: var(--ink);
    background: var(--surface-tint);
    border-radius: 8px;
    padding: 8px 10px;
    line-height: 1.5;
  }
  .wb-zh {
    margin-top: 5px;
    font-size: 12.5px;
    color: var(--accent-dark);
    font-weight: 600;
  }
  .wb-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
  }
  .toast {
    position: fixed;
    top: 14px;
    left: 50%;
    transform: translateX(-50%);
    background: var(--ink);
    color: var(--surface);
    padding: 8px 16px;
    border-radius: 99px;
    font-size: 12.5px;
    z-index: 120;
    opacity: 0;
    pointer-events: none;
    transition: opacity .2s;
  }
  .toast.show { opacity: 0.94; }
  #card-preview-wrap {
    margin-top: 12px;
    text-align: center;
    display: none;
  }
  #card-preview-wrap img {
    width: 100%;
    max-width: 360px;
    border-radius: 12px;
    border: 1px solid var(--border);
  }
  .hist-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    font-size: 12.5px;
    padding: 8px 0;
    border-bottom: 1px dashed var(--border);
  }
  .hist-item:last-child { border-bottom: none; }
  .import-box {
    margin-top: 10px;
    display: none;
  }
  .import-box.open { display: block; }
  details.guide-card > summary {
    list-style: none;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 13px;
    font-weight: 700;
    color: var(--accent-dark);
  }
  details.guide-card > summary::-webkit-details-marker { display: none; }
  .guide-lead { font-size: 13px; color: var(--ink-soft); line-height: 1.55; margin: 10px 0; }
  .guide-steps {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
  }
  .guide-step {
    background: var(--surface-tint);
    border: 1px solid var(--border);
    border-radius: 9px;
    padding: 8px 10px;
    font-size: 12px;
    line-height: 1.45;
    color: var(--ink-soft);
  }
  .guide-step strong { color: var(--ink); display: block; margin-bottom: 2px; }
  .orig-drawer { margin-top: 14px; padding-top: 12px; border-top: 1px dashed var(--border); font-size: 13px; color: var(--ink-soft); }
  .orig-drawer summary { cursor: pointer; font-weight: 600; color: var(--muted); }
  .orig-drawer-body { margin-top: 8px; font-family: var(--reading-font); line-height: 1.68; white-space: pre-wrap; }
  .demo-strip {
    background: var(--surface-tint);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 9px 10px;
    margin-bottom: 10px;
  }
  .demo-strip-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
    font-size: 11.5px;
    font-weight: 600;
    color: var(--muted);
    margin-bottom: 7px;
  }
  .demo-pills { display: flex; flex-wrap: wrap; gap: 6px; }
  .demo-pill { min-height: 30px; padding: 4px 10px; font-size: 12px; }
  .skill-link {
    font-size: 11.5px;
    font-weight: 600;
    color: var(--accent-dark);
    text-decoration: none;
    white-space: nowrap;
  }
  .skill-link:hover { text-decoration: underline; }
  .guide-foot {
    margin-top: 9px;
    padding-top: 8px;
    border-top: 1px dashed var(--border);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    flex-wrap: wrap;
    font-size: 12px;
    color: var(--muted);
  }
  @media (max-width: 520px) {
    .guide-steps { grid-template-columns: 1fr; }
    .kpi-grid { grid-template-columns: repeat(3, 1fr); gap: 6px; }
    .kpi { padding: 8px; }
    .kpi-v { font-size: 16px; }
    .container { padding: 12px 10px 84px; }
    .card { padding: 13px; }
    .tab-btn { font-size: 12px; }
  }
</style>
</head>
<body>
<div id="toast" class="toast"></div>

<header class="topbar">
  <div class="topbar-inner">
    <div class="brand-row">
      <div class="brand">
        <span class="seal">i+1</span>
        <span>可理解输入 · 仿生阅读</span>
      </div>
      <span id="db-status" class="status-pill">正在加载离线词库...</span>
    </div>
    <nav class="tabs" role="tablist">
      <button class="tab-btn active" data-tab="input">1. 体检与输入</button>
      <button class="tab-btn" data-tab="read">2. 仿生阅读</button>
      <button class="tab-btn" data-tab="profile">3. 档案与出卡</button>
    </nav>
  </div>
</header>

<main class="container">
  <!-- TAB 1: INPUT & DIAGNOSIS -->
  <section id="pane-input" class="pane active">
    <details id="guide-details" class="card guide-card" open>
      <summary>
        <span>写给久未碰英语的职场人 / 大学生 · 3 步无痛重启</span>
        <span class="muted">收起 / 展开 ▾</span>
      </summary>
      <p class="guide-lead">不用硬啃生词表，也不用一上来就点全篇机翻。把想读的英文博客、外刊、技术文档调到「<strong>95%–98.4% 刚好能顺滑读懂</strong>」再开读。</p>
      <div class="guide-steps">
        <div class="guide-step"><strong>① 先体验或定个档</strong>点下方 3 个成人样例直接开读，或按体感选个大概词汇量。</div>
        <div class="guide-step"><strong>② 粘入英文体检</strong>太难就点「复制精准指令」，丢给豆包 / DeepSeek / Kimi 降维改写。</div>
        <div class="guide-step"><strong>③ 粘回直接开读</strong>自动生成点词英英弹窗 + 离线语音朗读，顺滑读完第 1 篇。</div>
      </div>
      <div class="guide-foot">
        <span>想直接丢网址、一键生成 HTML/PDF/Obsidian/Anki？</span>
        <a class="skill-link" href="examples/demo-reader.html" target="_blank" rel="noopener">体验 Skill 版完整交互成品 →</a>
      </div>
    </details>

    <div class="card">
      <details id="learner-details" class="learner-card" open>
        <summary>
          <span>阅读档案与词汇体感</span>
          <span id="learner-summary-pill" class="summary-pill">我的阅读档案 · B1 ~3,200 词 ▾</span>
        </summary>
        <div class="profile-row">
          <select id="sel-profile" aria-label="切换阅读档案" style="flex:1;min-width:140px"></select>
          <button id="btn-new-profile" class="btn btn-sm">+ 新建</button>
          <button id="btn-ren-profile" class="btn btn-sm">重命名</button>
          <button id="btn-del-profile" class="btn btn-sm btn-danger">删除</button>
          <button id="btn-toggle-quiz" class="btn btn-sm">30秒测一下</button>
        </div>
        <div class="preset-grid" id="preset-grid"></div>
        <div class="slider-row">
          <span>词汇量微调</span>
          <input id="rng-vocab" type="range" min="500" max="25000" step="100" value="3200">
          <span id="lbl-vocab" class="vocab-badge">~3,200 词</span>
        </div>
        <div id="placement-box" class="placement-box">
          <div style="font-size:12.5px;color:var(--ink-soft)">工作久了词汇退化很正常，如实点选<strong>能秒懂大概意思</strong>的词（共 12 个，含 2 个干扰词防虚报）：</div>
          <div id="quiz-words" class="quiz-words"></div>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
            <span id="quiz-summary" class="muted">已选 0 / 12 个</span>
            <button id="btn-apply-quiz" class="btn btn-sage btn-sm">应用估算词汇量</button>
          </div>
        </div>
      </details>
    </div>

    <div class="card">
      <div class="card-title">
        <span>粘贴英文原文（或 AI 改写稿，支持 <code>---GLOSSES---</code>）</span>
      </div>
      <div class="demo-strip">
        <div class="demo-strip-head">
          <span>3 秒体验样例（3 大成人方向）</span>
          <a class="skill-link" href="examples/demo-reader.html" target="_blank" rel="noopener">看 Skill 版成品 →</a>
        </div>
        <div class="demo-pills">
          <button id="btn-demo-ai" class="btn btn-sage btn-sm demo-pill" data-demo="ai">🤖 AI 科技（95.8% 降维）</button>
          <button id="btn-demo-biz" class="btn btn-sage btn-sm demo-pill" data-demo="biz">💼 商业职场（97.0% 降维）</button>
          <button id="btn-demo-psy" class="btn btn-sm demo-pill" data-demo="psy">🧠 心理成长（96.3% 外刊直读）</button>
          <button id="btn-demo-hard" class="btn btn-sm demo-pill" data-demo="hard">🔬 测硬核原文（63% 过难演示）</button>
        </div>
      </div>
      <input id="inp-title" type="text" placeholder="可选：文章标题（用于档案卡）" style="width:100%;margin-bottom:8px">
      <textarea id="inp-text" placeholder="粘贴任意英文博客、外刊、文档，或直接粘回 AI 输出（含 ---GLOSSES--- 词表或编号词块表，会自动解析成点词释义弹窗）..."></textarea>
      <div class="btn-row">
        <button id="btn-analyze" class="btn btn-primary" style="flex:1">体检并仿生阅读</button>
        <button id="btn-paste-clip" class="btn">📋 粘贴剪贴板</button>
        <button id="btn-clear-text" class="btn">清空</button>
      </div>
    </div>

    <div id="diag-card" class="card" style="display:none">
      <div class="card-title">
        <span>i+1 难度体检报告</span>
        <span id="diag-badge" class="status-pill">—</span>
      </div>
      <div class="kpi-grid">
        <div class="kpi">
          <div class="kpi-k">已知词覆盖率</div>
          <div id="d-cov" class="kpi-v sage">—</div>
          <div id="d-wc" class="kpi-sub">—</div>
        </div>
        <div class="kpi">
          <div class="kpi-k">句法体感</div>
          <div id="d-fk" class="kpi-v">—</div>
          <div id="d-fre" class="kpi-sub">—</div>
        </div>
        <div class="kpi">
          <div class="kpi-k">超纲生词</div>
          <div id="d-unk" class="kpi-v clay">—</div>
          <div id="d-rec" class="kpi-sub">—</div>
        </div>
      </div>
      <div class="gauge-labels">
        <span>80%</span><span>90%</span><span style="color:var(--sage-dark);font-weight:600">95%–98.4% 甜点区</span><span>100%</span>
      </div>
      <div class="gauge-bar">
        <div class="gauge-zone"></div>
        <div id="d-marker" class="gauge-marker" style="left:80%"></div>
      </div>
      <div id="d-note" class="verdict-note"></div>
      <div id="d-syntax-warn" class="syntax-warn" style="display:none"></div>
      <div id="d-gloss-status" class="muted" style="margin-bottom:6px;display:none"></div>
      <div class="btn-row">
        <button id="btn-copy-ai" class="btn btn-primary" style="flex:1">复制精准指令（给豆包 / DeepSeek / Kimi）</button>
        <button id="btn-go-read" class="btn btn-sage">进入仿生阅读</button>
      </div>
      <div id="d-words-wrap" style="margin-top:10px"></div>
    </div>
  </section>

  <!-- TAB 2: BIONIC READER -->
  <section id="pane-read" class="pane">
    <div class="card">
      <div class="reader-toolbar">
        <button id="btn-bionic" class="btn btn-primary btn-sm">仿生 开</button>
        <button id="btn-tts-all" class="btn btn-sm">🔊 朗读全文</button>
        <select id="sel-fixation" aria-label="加粗强度">
          <option value="0.3">强度 30%</option>
          <option value="0.4" selected>强度 40%</option>
          <option value="0.5">强度 50%</option>
          <option value="0.6">强度 60%</option>
        </select>
        <select id="sel-saccade" aria-label="眼跳间隔">
          <option value="1">每词</option>
          <option value="2">隔 1 词</option>
          <option value="3">隔 2 词</option>
        </select>
        <select id="sel-theme" aria-label="主题">
          <option value="paper">雾纸</option>
          <option value="sepia">羊皮</option>
          <option value="night">夜间</option>
        </select>
        <button id="btn-font" class="btn btn-sm">衬线</button>
        <button id="btn-hl-toggle" class="btn btn-sm">高亮 开</button>
        <select id="sel-size" aria-label="字号">
          <option value="16">16px</option>
          <option value="18" selected>18px</option>
          <option value="20">20px</option>
          <option value="22">22px</option>
          <option value="24">24px</option>
        </select>
      </div>
      <div class="reader-legend">
        <span><i class="dot" style="background:var(--sage)"></i>i+1 可猜新词</span>
        <span><i class="dot" style="background:var(--accent)"></i>i+2+ 超纲难词</span>
        <span><i class="dot" style="background:var(--slate)"></i>历史卡壳复现</span>
        <span>轻点任意单词：发音 · 查释义 · 标熟/卡壳</span>
      </div>
      <article id="reader-body" class="reader-article">
        <p class="muted">先在「1. 体检与输入」粘贴英文并点击「体检并仿生阅读」。</p>
      </article>
      <div id="reader-glosses" class="gloss-table-wrap" style="display:none"></div>
      <details id="orig-drawer" class="orig-drawer" style="display:none">
        <summary>对照上一篇原文（建议读完再展开核对原意）</summary>
        <div id="orig-drawer-body" class="orig-drawer-body"></div>
      </details>
    </div>

    <div class="card">
      <div class="card-title"><span>读后随记（可选，会印在档案卡上）</span></div>
      <textarea id="inp-takeaway" placeholder="可选：用 1 句话记下这篇文章让你有启发或想吐槽的点（中英文皆可）" style="min-height:76px"></textarea>
      <div class="btn-row">
        <button id="btn-finish-read" class="btn btn-sage" style="flex:1">完成本次阅读并计入档案</button>
        <button id="btn-adjust-down" class="btn btn-sm">偏难 -500 词</button>
        <button id="btn-adjust-up" class="btn btn-sm">偏简单 +500 词</button>
      </div>
    </div>
  </section>

  <!-- TAB 3: PROFILE & CARD -->
  <section id="pane-profile" class="pane">
    <div class="card">
      <div class="card-title"><span id="p-name-title">阅读档案</span><span id="p-level-pill" class="status-pill">—</span></div>
      <div class="kpi-grid">
        <div class="kpi">
          <div class="kpi-k">累计阅读</div>
          <div id="p-reads" class="kpi-v">0 篇</div>
          <div id="p-words" class="kpi-sub">0 词</div>
        </div>
        <div class="kpi">
          <div class="kpi-k">平均覆盖率</div>
          <div id="p-avgcov" class="kpi-v sage">—</div>
          <div class="kpi-sub">目标 95%–98.4%</div>
        </div>
        <div class="kpi">
          <div class="kpi-k">词汇追踪</div>
          <div id="p-vocab" class="kpi-v clay">—</div>
          <div id="p-counts" class="kpi-sub">熟 0 · 卡 0</div>
        </div>
      </div>
      <div class="btn-row">
        <button id="btn-dl-card" class="btn btn-primary" style="flex:1">生成莫兰迪档案卡 PNG</button>
        <button id="btn-copy-card-txt" class="btn">复制文本档案卡</button>
        <button id="btn-export-anki" class="btn">导出 Anki CSV</button>
      </div>
      <div class="btn-row">
        <button id="btn-export-json" class="btn btn-sm">导出档案 JSON</button>
        <button id="btn-toggle-import" class="btn btn-sm">导入 JSON / 文本档案卡</button>
      </div>
      <div id="import-box" class="import-box">
        <textarea id="inp-import" placeholder="粘贴 CLI 导出的 profile JSON、网页版导出 JSON，或【我的阅读档案卡】文本..." style="min-height:92px"></textarea>
        <div class="btn-row">
          <button id="btn-do-import" class="btn btn-sage btn-sm">合并导入到当前档案</button>
          <button id="btn-import-file" class="btn btn-sm">选择 JSON 文件</button>
          <input id="file-import" type="file" accept=".json,.txt" style="display:none">
        </div>
      </div>
      <div id="card-preview-wrap">
        <div class="muted" style="margin:8px 0">手机 / 微信内如未自动下载，请<strong>长按下方图片保存到相册</strong>：</div>
        <img id="card-preview-img" alt="莫兰迪阅读档案卡预览">
      </div>
    </div>

    <div class="card">
      <div class="card-title"><span>高频待复现卡壳词</span><span class="muted">点击可标熟；下次改写指令会自动带上</span></div>
      <div id="p-stumbled" class="pill-wrap"><span class="muted">暂无</span></div>
    </div>

    <div class="card">
      <div class="card-title"><span>最近阅读记录</span><span class="muted">可删除误记条目</span></div>
      <div id="p-history"><span class="muted">还没有完成记录</span></div>
    </div>
  </section>
</main>

<div id="word-bar" role="dialog" aria-live="polite">
  <div class="wb-top">
    <div>
      <div id="wb-word" class="wb-word"></div>
      <div id="wb-meta" class="wb-meta"></div>
    </div>
    <span id="wb-tier" class="wb-tier known">已知</span>
  </div>
  <div id="wb-def" class="wb-def" style="display:none"></div>
  <div class="wb-actions">
    <button id="wb-speak" class="btn btn-sm">🔊 发音</button>
    <button id="wb-show-zh" class="btn btn-sm" style="display:none">显示中文</button>
    <a id="wb-cambridge" class="btn btn-sm" target="_blank" rel="noopener">剑桥英英</a>
    <a id="wb-bing" class="btn btn-sm" target="_blank" rel="noopener">必应词典</a>
    <button id="wb-known" class="btn btn-sage btn-sm">已熟</button>
    <button id="wb-stumble" class="btn btn-primary btn-sm">卡壳</button>
    <button id="wb-close" class="btn btn-sm">关</button>
  </div>
</div>

<script>
const WORDLIST_FC = "__WORDLIST_FC__";
const VOCAB_ANCHORS = __VOCAB_ANCHORS__;
const QUIZ_ITEMS = __QUIZ_ITEMS__;
const QUIZ_TIER_VOCAB = __QUIZ_TIER_VOCAB__;
const COMMON_CONTRACTIONS = new Set(__CONTRACTIONS__);
const CLOSED_CLASS = new Set(__CLOSED_CLASS__);
const NO_STEM = new Set(__NO_STEM__);
const IRREGULAR = __IRREGULAR__;
const LEVEL_MAX_FK = __LEVEL_MAX_FK__;
const LEVEL_MAX_ASL = __LEVEL_MAX_ASL__;

const PRESETS = [
  { label: "重启入门 · ~2,000词", vocab: 2000 },
  { label: "日常重启 · ~3,200词", vocab: 3200 },
  { label: "流畅起步 · ~4,500词", vocab: 4500 },
  { label: "外刊门槛 · ~6,500词", vocab: 6500 },
  { label: "原版进阶 · ~10,000词", vocab: 10000 },
  { label: "深度原版 · ~16,000词", vocab: 16000 }
];
const DEMO_LIBRARY = __DEMO_LIBRARY__;
const DEMO_SWEET_TEXT = DEMO_LIBRARY[0].sweet;

const STORE_KEY = "ci_offline_webapp_v1";
const freqMap = new Map();
let lastDiag = null;
let lastWordTier = new Map();
let lastGlossMap = new Map();
let activeWord = "";
let prevHardRaw = "";
let prevHardCov = null;

const defaultProfile = (id, name, vocab = 3200) => ({
  id, name, vocab_size: vocab, known_words: [], stumbled_words: {}, reading_history: [],
  lifetime_stats: { total_readings: 0, total_words_read: 0, coverage_sum: 0, coverage_count: 0 }
});
const store = (() => {
  try {
    const s = JSON.parse(localStorage.getItem(STORE_KEY) || "null");
    if (s && s.profiles && Object.keys(s.profiles).length) return s;
  } catch {}
  return {
    active_id: "self",
    prefs: { bionic: true, fixation: 0.4, saccade: 1, theme: "paper", font: "serif", size: 18, highlight: true },
    profiles: { self: defaultProfile("self", "我的阅读档案", 3200) }
  };
})();
const saveStore = () => { try { localStorage.setItem(STORE_KEY, JSON.stringify(store)); } catch {} };
const curProf = () => store.profiles[store.active_id] || Object.values(store.profiles)[0];

function ensureLifetime(p) {
  if (p.lifetime_stats && typeof p.lifetime_stats.total_readings === "number") return p.lifetime_stats;
  const hist = p.reading_history || [];
  const covs = hist.map(h => h.coverage).filter(x => x != null);
  p.lifetime_stats = {
    total_readings: hist.length,
    total_words_read: hist.reduce((s, h) => s + (Number(h.word_count) || 0), 0),
    coverage_sum: covs.reduce((a, b) => a + Number(b), 0),
    coverage_count: covs.length
  };
  return p.lifetime_stats;
}

function toast(msg) {
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.remove("show"), 2100);
}
function clampVocab(v) { return Math.max(500, Math.min(25000, Math.round(Number(v) || 3500))); }
function vocabToZipf(v) {
  v = clampVocab(v);
  for (let i = 0; i < VOCAB_ANCHORS.length - 1; i++) {
    const [v0, z0] = VOCAB_ANCHORS[i], [v1, z1] = VOCAB_ANCHORS[i + 1];
    if (v >= v0 && v <= v1) return Math.round((z0 + ((v - v0) / (v1 - v0)) * (z1 - z0)) * 100) / 100;
  }
  return VOCAB_ANCHORS[VOCAB_ANCHORS.length - 1][1];
}
function vocabToCefr(v) {
  v = clampVocab(v);
  if (v < 1300) return "A1";
  if (v < 2600) return "A2";
  if (v < 4200) return "B1";
  if (v < 8000) return "B2";
  if (v < 13000) return "C1";
  return "C2";
}

function scoreQuiz(checkedSet) {
  const real = QUIZ_ITEMS.filter(([, z]) => z !== null);
  const pseudo = QUIZ_ITEMS.filter(([, z]) => z === null).map(([w]) => w);
  const hits = real.map(([w]) => checkedSet.has(w) ? 1 : 0);
  const realHits = hits.reduce((a, b) => a + b, 0);
  const falseAlarms = pseudo.filter(w => checkedSet.has(w)).length;
  let bestK = 0, bestScore = -1;
  for (let k = 0; k <= real.length; k++) {
    let agree = 0;
    for (let i = 0; i < real.length; i++) if ((hits[i] === 1 && i < k) || (hits[i] === 0 && i >= k)) agree++;
    if (agree > bestScore) { bestScore = agree; bestK = k; }
  }
  const adjK = Math.max(0, bestK - falseAlarms * 2);
  const vocab = QUIZ_TIER_VOCAB[adjK];
  return { vocab, level: vocabToCefr(vocab), realHits, falseAlarms };
}

function ukToUs(w) {
  const out = [];
  const rules = [
    ["isation","ization"],["ised","ized"],["ising","izing"],["ises","izes"],["ise","ize"],
    ["yse","yze"],["ysed","yzed"],["ysing","yzing"],
    ["our","or"],["ours","ors"],["oured","ored"],["ouring","oring"],
    ["ogue","og"],["ogues","ogs"]
  ];
  for (const [s, d] of rules) if (w.endsWith(s) && w.length > s.length + 2) out.push(w.slice(0, -s.length) + d);
  if (w.endsWith("re") && w.length > 4) out.push(w.slice(0, -2) + "er");
  if (w.endsWith("res") && w.length > 5) out.push(w.slice(0, -3) + "ers");
  return out;
}
function expandUkUs(cands, orig, filterClosed = true) {
  const out = [], seen = new Set();
  for (const c of cands) {
    if (!c) continue;
    for (const v of [c, ...ukToUs(c)]) {
      if (!v || seen.has(v)) continue;
      if (filterClosed && v !== orig && CLOSED_CLASS.has(v)) continue;
      seen.add(v); out.push(v);
    }
  }
  return out;
}
function candLemmas(w) {
  if (IRREGULAR[w]) return expandUkUs([w, IRREGULAR[w]], w, false);
  if (NO_STEM.has(w)) return expandUkUs([w], w);
  const c = [w];
  if (w.endsWith("ies") && w.length > 4) c.push(w.slice(0, -3) + "y");
  if (w.endsWith("ied") && w.length > 4) c.push(w.slice(0, -3) + "y");
  if (w.endsWith("ves") && w.length > 4) c.push(w.slice(0, -3) + "f", w.slice(0, -3) + "fe");
  if (w.endsWith("es") && w.length > 4) { const b = w.slice(0, -2); if (b.length >= 3) c.push(b, w.slice(0, -1)); }
  if (w.endsWith("s") && !w.endsWith("ss") && w.length > 3) c.push(w.slice(0, -1));
  if (w.endsWith("ed") && w.length > 4) {
    const b = w.slice(0, -2);
    if (b.length >= 3) { c.push(b, w.slice(0, -1)); if (b[b.length - 1] === b[b.length - 2]) c.push(b.slice(0, -1)); }
  }
  if (w.endsWith("ing") && w.length > 5) {
    const b = w.slice(0, -3);
    if (b.length >= 3) { c.push(b, b + "e"); if (b[b.length - 1] === b[b.length - 2]) c.push(b.slice(0, -1)); }
  }
  if (w.endsWith("ier") && w.length > 4) c.push(w.slice(0, -3) + "y");
  if (w.endsWith("iest") && w.length > 5) c.push(w.slice(0, -4) + "y");
  if (w.endsWith("er") && w.length > 4) { const b = w.slice(0, -2); if (b.length >= 3) c.push(b, w.slice(0, -1)); }
  if (w.endsWith("est") && w.length > 5) {
    const b = w.slice(0, -3);
    if (b.length >= 3) { c.push(b, b + "e"); if (b[b.length - 1] === b[b.length - 2]) c.push(b.slice(0, -1)); }
  }
  if (w.endsWith("ily") && w.length > 4) c.push(w.slice(0, -3) + "y");
  if (w.endsWith("ly") && w.length > 4) { const b = w.slice(0, -2); if (b.length >= 3) c.push(b, b + "e"); }
  return expandUkUs(c, w);
}
function lookupZipf(word) {
  let w = word.toLowerCase().replace(/’/g, "'");
  if (COMMON_CONTRACTIONS.has(w)) return 6.0;
  const m = w.match(/^([a-z]+)(?:'(?:s|re|ve|ll|d|m)|n't)$/);
  if (m) w = m[1];
  if (w.includes("-")) {
    if (freqMap.has(w)) return freqMap.get(w);
    const parts = w.split("-").filter(p => /^[a-z]+$/.test(p));
    return parts.length ? Math.min(...parts.map(lookupZipf)) : 0;
  }
  let best = 0;
  for (const c of candLemmas(w)) {
    const z = freqMap.get(c) || 0;
    if (z > best) best = z;
  }
  return best;
}
function countSyllables(word) {
  const w = word.toLowerCase().replace(/[^a-z]/g, "");
  if (!w || w.length <= 3) return 1;
  let c = (w.match(/[aeiouy]+/g) || []).length;
  if (w.endsWith("e") && !(w.endsWith("le") && w.length > 2 && !/[aeiouy]/.test(w[w.length - 3]))) c--;
  else if (w.endsWith("ed") && w.length > 3 && !/[td]/.test(w[w.length - 3])) c--;
  else if (w.endsWith("es") && w.length > 3 && !/(?:ss|sh|ch|x|z|c|g|s|a|e|i|o|u|y)es$/.test(w)) c--;
  return Math.max(1, c);
}

function unwrapOuterFence(text) {
  const s = String(text || "").trim();
  const mf = s.match(/^```[A-Za-z0-9_-]*\r?\n([\s\S]*?)\r?\n```$/);
  return mf ? mf[1] : text;
}

function stripAiChitChat(body) {
  const lines = String(body || "").split(/\r?\n/);
  while (lines.length > 1) {
    const first = lines[0].trim();
    if (!first) { lines.shift(); continue; }
    if (/[\u4e00-\u9fff]/.test(first) && !/[A-Za-z]{4,}/.test(first) && first.length <= 60) {
      lines.shift();
      continue;
    }
    break;
  }
  while (lines.length > 1) {
    const last = lines[lines.length - 1].trim();
    if (!last) { lines.pop(); continue; }
    if (/[\u4e00-\u9fff]/.test(last) && !/[A-Za-z]{4,}/.test(last) && last.length <= 60) {
      lines.pop();
      continue;
    }
    break;
  }
  const cand = lines.join("\n").trim();
  return (cand.match(/[A-Za-z]+/g) || []).length >= 15 ? cand : String(body || "").trim();
}

function stripMarkup(text) {
  return unwrapOuterFence(text)
    .replace(/```[\s\S]*?```/g, " ")
    .replace(/`[^`]*`/g, " ")
    .replace(/!\[[^\]]*\]\([^)]+\)/g, " ")
    .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
    .replace(/https?:\/\/\S+/g, " ")
    .replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, " ")
    .replace(/<\/?(?:b|strong|i|em|u|span|sup|sub|mark|a)\b[^>]*>/gi, "")
    .replace(/<[^>]+>/g, " ")
    .replace(/\*\*|__/g, "")
    .replace(/(?<!\w)\*(?!\s)|(?<!\s)\*(?!\w)/g, "")
    .replace(/(?<!\w)_(?!\s)|(?<!\s)_(?!\w)/g, "")
    .replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹]+/g, "")
    .replace(/^#+\s*/gm, "");
}

const ABBREV_RE = /\b(?:Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|vs|etc|e\.g|i\.e|a\.m|p\.m|U\.S\.A|U\.S|U\.K|D\.C|Ph\.D|No|Fig|Vol)\./gi;
const DOTTED_ABBREV_RE = /(?<![A-Za-z])(?:[A-Za-z]\.){2,}(?![A-Za-z])/g;

function splitSentences(text) {
  const prot = text
    .replace(/(\d)\.(\d)/g, "$1<DOT>$2")
    .replace(ABBREV_RE, m => m.replace(/\./g, "<DOT>"));
  return prot.split(/(?<=[.!?])\s+|\n{2,}/)
    .map(s => s.replace(/<DOT>/g, ".").trim())
    .filter(s => /[A-Za-z]/.test(s));
}

function collectSentenceTokens(sent) {
  const abbrevSpans = [];
  DOTTED_ABBREV_RE.lastIndex = 0;
  let am;
  while ((am = DOTTED_ABBREV_RE.exec(sent)) !== null) {
    abbrevSpans.push([am.index, am.index + am[0].length, am[0]]);
  }
  const tokens = abbrevSpans.map(([s, e, t]) => ({ s, e, tok: t, isAbbr: true }));
  const wre = /[A-Za-z]+(?:['’-][A-Za-z]+)*/g;
  let wm;
  while ((wm = wre.exec(sent)) !== null) {
    const ms = wm.index, me = ms + wm[0].length;
    if (abbrevSpans.some(([as, ae]) => ms < ae && me > as)) continue;
    tokens.push({ s: ms, e: me, tok: wm[0], isAbbr: false });
  }
  tokens.sort((a, b) => a.s - b.s);
  return tokens;
}

// Parse optional ---GLOSSES--- section or web-prompt.md numbered gloss list
function parseInputWithGlosses(raw) {
  const glosses = new Map();
  let body = unwrapOuterFence(raw || "");

  const markerIdx = body.search(/^\s*-{3,}\s*GLOSSES\s*-{3,}\s*$/im);
  if (markerIdx !== -1) {
    const before = body.slice(0, markerIdx).trim();
    const after = body.slice(markerIdx).split(/\r?\n/).slice(1);
    for (const line of after) {
      const l = line.trim();
      if (!l) continue;
      if (/^【我的阅读档案卡】|^```|^读后(?:微巩固|随记)/.test(l)) break;
      const cols = l.split("|").map(x => x.trim());
      if (cols.length >= 3 && cols[0]) {
        const term = cols[0].replace(/^\*\*|\*\*$/g, "").trim();
        glosses.set(term.toLowerCase(), {
          term,
          pos: cols[1] || "",
          en_gloss: cols[2] || "",
          zh_gloss: cols[3] || "",
          note: cols[4] || ""
        });
      }
    }
    body = stripAiChitChat(before);
  } else {
    // Tolerantly parse web-prompt.md numbered gloss block if user pasted full Doubao output
    const lines = body.split(/\r?\n/);
    const kept = [];
    let inCard = false;
    for (const line of lines) {
      const l = line.trim();
      if (/^```/.test(l)) { inCard = !inCard; continue; }
      if (inCard || /^【我的阅读档案卡】/.test(l)) continue;
      const gm = l.match(/^[⁰¹²³⁴⁵⁶⁷⁸⁹]+\s+\*\*([^*]+)\*\*\s*(?:\/[^/]+\/\s*)?(?:\*([^*]+)\*\s*)?(.+)$/);
      if (gm) {
        const term = gm[1].trim();
        const pos = (gm[2] || "").trim();
        let rest = gm[3].trim();
        let zh = "", note = "";
        const zm = rest.match(/〔中文[：:]\s*([^〕]+)〕/);
        if (zm) { zh = zm[1].trim(); rest = rest.replace(zm[0], "").trim(); }
        const nm = rest.match(/[（(]([^）)]+)[）)]/);
        if (nm) { note = nm[1].trim(); rest = rest.replace(nm[0], "").trim(); }
        rest = rest.replace(/[—\-]\s*$/, "").trim();
        glosses.set(term.toLowerCase(), { term, pos, en_gloss: rest, zh_gloss: zh, note });
        continue;
      }
      if (/^###?\s*(?:第[一二三四]步|读后(?:微巩固|随记))/.test(l)) continue;
      kept.push(line);
    }
    if (glosses.size > 0) body = stripAiChitChat(kept.join("\n").trim());
    else body = stripAiChitChat(body);
  }
  return { body, glosses };
}

function getGlossForWord(norm) {
  if (lastGlossMap.has(norm)) return lastGlossMap.get(norm);
  for (const c of candLemmas(norm)) if (lastGlossMap.has(c)) return lastGlossMap.get(c);
  return null;
}

function escRegex(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
function buildPhraseRe(phrases) {
  if (!phrases.length) return null;
  const pats = [...phrases].sort((a, b) => b.length - a.length).map(p => escRegex(p).replace(/\\ /g, "\\s+"));
  return new RegExp(`(?<![A-Za-z])(?:${pats.join("|")})(?![A-Za-z])`, "gi");
}

function analyzeText(rawInput) {
  const { body: raw, glosses } = parseInputWithGlosses(rawInput);
  lastGlossMap = glosses;

  const prof = curProf();
  const vocab = clampVocab(prof.vocab_size);
  const level = vocabToCefr(vocab);
  const cutoff = vocabToZipf(vocab);
  const i1Floor = cutoff - 0.50;

  const knownAll = new Set((prof.known_words || []).map(x => String(x).trim().toLowerCase()).filter(Boolean));
  const knownSingle = new Set([...knownAll].filter(w => !/\s/.test(w)));
  const knownPhrases = [...knownAll].filter(w => /\s/.test(w));
  const knownPhraseRe = buildPhraseRe(knownPhrases);

  const stMap = prof.stumbled_words || {};
  const stAllKeys = Object.keys(stMap).map(k => k.trim().toLowerCase()).filter(Boolean);
  const stSingle = new Set(stAllKeys.filter(k => !/\s/.test(k)));
  const stPhrases = stAllKeys.filter(k => /\s/.test(k));
  const stPhraseRe = buildPhraseRe(stPhrases);

  const clean = stripMarkup(raw);
  const sents = splitSentences(clean);
  const sentTokensList = sents.map(collectSentenceTokens);

  // Pass 1: cross-sentence proper noun recall
  const knownProper = new Set();
  for (const tokens of sentTokensList) {
    tokens.forEach((t, idx) => {
      if (t.isAbbr || idx === 0) return;
      if (t.tok[0] === t.tok[0].toUpperCase() && t.tok !== t.tok.toUpperCase()) {
        const norm = t.tok.toLowerCase().replace(/’/g, "'");
        if (lookupZipf(norm) < cutoff) knownProper.add(norm);
      }
    });
  }

  let wc = 0, syl = 0, ev = 0, kn = 0;
  const i1 = new Map(), i2 = new Map(), rec = new Map();
  const tierMap = new Map();
  const sentByWord = new Map();

  sents.forEach((sent, si) => {
    if (stPhraseRe) {
      stPhraseRe.lastIndex = 0;
      let pm;
      while ((pm = stPhraseRe.exec(sent)) !== null) {
        const pnorm = pm[0].toLowerCase().replace(/\s+/g, " ");
        rec.set(pnorm, (rec.get(pnorm) || 0) + 1);
      }
    }
    const knownSpans = [];
    if (knownPhraseRe) {
      knownPhraseRe.lastIndex = 0;
      let pm;
      while ((pm = knownPhraseRe.exec(sent)) !== null) knownSpans.push([pm.index, pm.index + pm[0].length]);
    }
    const tokens = sentTokensList[si];
    tokens.forEach((t, idx) => {
      if (t.isAbbr) { wc++; syl++; return; }
      const tok = t.tok;
      const norm = tok.toLowerCase().replace(/’/g, "'");
      if (!sentByWord.has(norm)) sentByWord.set(norm, sent.slice(0, 220));
      wc++; syl += countSyllables(norm);

      if (stSingle.has(norm)) { rec.set(norm, (rec.get(norm) || 0) + 1); tierMap.set(norm, "rec"); }
      if (knownSpans.some(([ks, ke]) => ks <= t.s && t.e <= ke)) {
        ev++; kn++; tierMap.set(norm, "known"); return;
      }
      if (knownSingle.has(norm) || candLemmas(norm).some(c => knownSingle.has(c))) {
        ev++; kn++; tierMap.set(norm, "known"); return;
      }
      const z = lookupZipf(norm);
      const isMidCap = idx > 0 && tok[0] === tok[0].toUpperCase() && tok !== tok.toUpperCase() && z < cutoff;
      const isKnownProper = tok[0] === tok[0].toUpperCase() && tok !== tok.toUpperCase() && knownProper.has(norm);
      const isAcronym = tok === tok.toUpperCase() && /^[A-Z]{2,6}$/.test(tok) && z < cutoff && !stSingle.has(norm);
      if (isMidCap || isKnownProper || isAcronym) return;

      ev++;
      if (z >= cutoff) kn++;
      else if (z >= i1Floor) { i1.set(norm, (i1.get(norm) || 0) + 1); if (!tierMap.has(norm)) tierMap.set(norm, "i1"); }
      else { i2.set(norm, (i2.get(norm) || 0) + 1); if (!tierMap.has(norm)) tierMap.set(norm, "i2"); }
    });
  });

  const sc = Math.max(1, sents.length);
  const asl = wc ? wc / sc : 0, asw = wc ? syl / wc : 0;
  const fre = wc ? 206.835 - 1.015 * asl - 84.6 * asw : 0;
  const fk = wc ? 0.39 * asl + 11.8 * asw - 15.59 : 0;
  const cov = ev ? (kn / ev) * 100 : 100;
  const maxFk = LEVEL_MAX_FK[level] || 12.5;
  const maxAsl = LEVEL_MAX_ASL[level] || 25.0;
  const syntaxOk = !(wc >= 40 && (fk > maxFk || asl > maxAsl));
  const syntaxLabel = !syntaxOk ? "偏长难" : (fk <= maxFk * 0.72 ? "轻松" : "适中");
  const syntaxWarning = syntaxOk ? "" : `句法偏复杂（FK ${fk.toFixed(1)} / 建议 ≤ ${maxFk}，平均句长 ${asl.toFixed(1)} 词 / 建议 ≤ ${maxAsl}），建议拆长从句`;

  let verdict = "sweet_spot", note = "落在 95%–98.4% 理想 i+1 甜点区！可以直接开读。";
  if (cov >= 98.5) { verdict = "too_easy"; note = "覆盖率高于 98.5%（泛读区），可直接开读或点「+500 词」上调。"; }
  else if (cov >= 90.0 && cov < 95.0) { verdict = "stretch"; note = "处于 90%–94.9% 挑战区，可直接硬啃或复制指令轻度降维。"; }
  else if (cov < 90.0) { verdict = "too_hard"; note = "低于 90%（过难），建议点下方「复制精准指令」丢给豆包/DeepSeek/Kimi 改写到 i+1，再粘回来验证。"; }

  const sortMap = mp => [...mp.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).map(([w, c]) => ({ word: w, count: c }));
  lastWordTier = tierMap;
  return {
    title: document.getElementById("inp-title").value.trim() || "English Reading",
    raw, vocab, level, cutoff, word_count: wc, sentence_count: sents.length,
    fre: Math.round(fre * 10) / 10, fk: Math.round(fk * 10) / 10,
    asl: Math.round(asl * 10) / 10, maxFk, syntaxOk, syntaxLabel, syntaxWarning,
    coverage: Math.round(cov * 100) / 100, verdict, note,
    i1: sortMap(i1), i2: sortMap(i2), recycled: sortMap(rec),
    glossCount: glosses.size, sentByWord
  };
}

function fixLen(n, fix) {
  if (fix <= 0 || n <= 0) return 0;
  if (n === 1) return fix >= 0.4 ? 1 : 0;
  if (n === 2) return 1;
  if (n === 3) return fix >= 0.55 ? 2 : 1;
  return Math.max(2, Math.min(n - 1, Math.ceil(n * fix)));
}
function escHtml(s) {
  return String(s || "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
}
function safeHref(url) {
  const u = String(url || "").trim();
  return /^(?:https?:\/\/|mailto:|#|\/)/i.test(u) ? u : "#";
}

function renderChunkWords(txt, p, stMap, knSet, wiObj) {
  const re = /[A-Za-z]+(?:['’-][A-Za-z]+)*/g;
  let out = "", pos = 0, m;
  while ((m = re.exec(txt)) !== null) {
    out += escHtml(txt.slice(pos, m.index));
    const tok = m[0];
    const left = m.index > 0 ? txt[m.index - 1] : "";
    const right = re.lastIndex < txt.length ? txt[re.lastIndex] : "";
    if (/\d/.test(left) || /\d/.test(right)) { out += escHtml(tok); pos = re.lastIndex; continue; }
    const norm = tok.toLowerCase().replace(/’/g, "'");
    const apply = p.bionic && (wiObj.i % p.saccade === 0);
    wiObj.i++;
    const cls = ["bw"];
    if (knSet.has(norm)) cls.push("is-known");
    else if (stMap[norm]) cls.push("is-stumbled");
    else if (p.highlight) {
      const t = lastWordTier.get(norm);
      if (t === "rec") cls.push("hl-rec");
      else if (t === "i2") cls.push("hl-i2");
      else if (t === "i1") cls.push("hl-i1");
    }
    if (getGlossForWord(norm)) cls.push("has-gloss");
    let inner = "";
    if (!apply) inner = escHtml(tok);
    else {
      inner = tok.split(/(-)/).map(part => {
        if (part === "-" || !part) return part;
        const cm = part.match(/^([A-Za-z]+)([’'][A-Za-z]+)$/);
        if (cm) { const k = fixLen(cm[1].length, p.fixation); return `<b class="bf">${escHtml(cm[1].slice(0,k))}</b><span class="br">${escHtml(cm[1].slice(k)+cm[2])}</span>`; }
        const k = fixLen(part.length, p.fixation);
        return `<b class="bf">${escHtml(part.slice(0,k))}</b><span class="br">${escHtml(part.slice(k))}</span>`;
      }).join("");
    }
    out += `<span class="${cls.join(" ")}" data-w="${escHtml(norm)}">${inner}</span>`;
    pos = re.lastIndex;
  }
  out += escHtml(txt.slice(pos));
  return out;
}

const PROT_RE = /(`[^`]+`)|(!\[[^\]]*\]\([^)]+\))|(\[([^\]]+)\]\(([^)]+)\))|(https?:\/\/[^\s<>)\]]+)|([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})/g;

function renderReader(raw) {
  const box = document.getElementById("reader-body");
  const p = store.prefs;
  document.body.classList.toggle("bionic-off", !p.bionic);
  const blocks = raw.split(/\n{2,}/).map(s => s.trim()).filter(Boolean);
  if (!blocks.length) {
    box.innerHTML = '<p class="muted">先在「1. 体检与输入」粘贴英文并点击「体检并仿生阅读」。</p>';
    document.getElementById("reader-glosses").style.display = "none";
    return;
  }
  const stMap = curProf().stumbled_words || {};
  const knSet = new Set((curProf().known_words || []).map(x => x.toLowerCase()));
  box.innerHTML = blocks.map(blk => {
    const isH = blk.startsWith("## ");
    const txt = isH ? blk.slice(3) : blk;
    const wiObj = { i: 0 };
    let out = "", pos = 0, m;
    PROT_RE.lastIndex = 0;
    while ((m = PROT_RE.exec(txt)) !== null) {
      if (m.index > pos) out += renderChunkWords(txt.slice(pos, m.index), p, stMap, knSet, wiObj);
      if (m[1]) out += `<code>${escHtml(m[1].slice(1, -1))}</code>`;
      else if (m[2]) out += escHtml(m[2]);
      else if (m[3]) out += `<a href="${escHtml(safeHref(m[5]))}" target="_blank" rel="noopener">${renderChunkWords(m[4], p, stMap, knSet, wiObj)}</a>`;
      else out += escHtml(m[0]);
      pos = PROT_RE.lastIndex;
    }
    if (pos < txt.length) out += renderChunkWords(txt.slice(pos), p, stMap, knSet, wiObj);
    return isH ? `<h2>${out}</h2>` : `<p>${out}</p>`;
  }).join("");

  const gBox = document.getElementById("reader-glosses");
  if (lastGlossMap.size > 0) {
    gBox.style.display = "block";
    gBox.innerHTML = `<div class="pill-group-label">已解析 AI 词块注释（${lastGlossMap.size} 条 · 点击正文实线词也可弹窗查看）</div>` +
      [...lastGlossMap.values()].map(g =>
        `<div class="gloss-item"><strong>${escHtml(g.term)}</strong> ${g.pos ? `<em class="muted">${escHtml(g.pos)}</em>` : ""} — ${escHtml(g.en_gloss)}${g.note ? ` <span class="muted">（${escHtml(g.note)}）</span>` : ""}${g.zh_gloss ? ` <span style="color:var(--accent-dark)">〔${escHtml(g.zh_gloss)}〕</span>` : ""}</div>`
      ).join("");
  } else {
    gBox.style.display = "none";
    gBox.innerHTML = "";
  }
}

function renderDiag(d) {
  document.getElementById("diag-card").style.display = "block";
  const badge = document.getElementById("diag-badge");
  const labelMap = { sweet_spot: "甜点区", too_easy: "泛读区", stretch: "挑战区", too_hard: "过难 · 建议改写" };
  badge.textContent = labelMap[d.verdict] || d.verdict;
  badge.style.background = d.verdict === "sweet_spot" ? "var(--sage-bg)" : "var(--accent-bg)";
  badge.style.color = d.verdict === "sweet_spot" ? "var(--sage-dark)" : "var(--accent-dark)";
  document.getElementById("d-cov").textContent = d.coverage.toFixed(1) + "%";
  document.getElementById("d-cov").className = "kpi-v " + (d.verdict === "sweet_spot" ? "sage" : "clay");
  document.getElementById("d-wc").textContent = `${d.word_count} 词 · ${d.sentence_count} 句`;
  document.getElementById("d-fk").textContent = d.syntaxLabel || (d.syntaxOk ? "适中" : "偏长难");
  document.getElementById("d-fk").className = "kpi-v " + (d.syntaxOk ? "sage" : "clay");
  document.getElementById("d-fre").textContent = `FK ${d.fk} · 均句 ${d.asl} 词`;
  document.getElementById("d-unk").textContent = (d.i1.length + d.i2.length) + " 个";
  document.getElementById("d-rec").textContent = `复现 ${d.recycled.length} · 难词 ${d.i2.length}`;
  document.getElementById("d-marker").style.left = Math.max(0, Math.min(100, (d.coverage - 80) / 20 * 100)) + "%";
  const noteEl = document.getElementById("d-note");
  noteEl.textContent = d.note;
  noteEl.className = "verdict-note" + (d.verdict === "sweet_spot" ? " sweet" : "");

  const sw = document.getElementById("d-syntax-warn");
  if (d.syntaxWarning) { sw.style.display = "block"; sw.textContent = "⚠ " + d.syntaxWarning; }
  else sw.style.display = "none";

  const gs = document.getElementById("d-gloss-status");
  if (d.glossCount > 0) { gs.style.display = "block"; gs.textContent = `✓ 已自动解析 ${d.glossCount} 条 AI 词块注释（阅读页点实线单词即弹出英英释义）`; }
  else gs.style.display = "none";

  const wrap = document.getElementById("d-words-wrap");
  const mk = (lbl, list, cls) => list.length
    ? `<div class="pill-group-label">${lbl}（点击标熟）</div><div class="pill-wrap">${list.slice(0, 18).map(x => `<span class="word-pill ${cls}" data-mark="${escHtml(x.word)}">${escHtml(x.word)}${x.count > 1 ? " ×"+x.count : ""}</span>`).join("")}</div>` : "";
  wrap.innerHTML = mk("历史卡壳复现", d.recycled, "rec") + mk("i+2+ 超纲难词（建议替换）", d.i2, "i2") + mk("i+1 目标新词", d.i1, "i1");
}

function renderProfileUI() {
  const sel = document.getElementById("sel-profile");
  sel.innerHTML = Object.values(store.profiles).map(p => `<option value="${escHtml(p.id)}" ${p.id === store.active_id ? "selected" : ""}>${escHtml(p.name)}（${vocabToCefr(p.vocab_size)} · ~${p.vocab_size}词）</option>`).join("");
  const p = curProf();
  const ls = ensureLifetime(p);
  document.getElementById("rng-vocab").value = p.vocab_size;
  document.getElementById("lbl-vocab").textContent = `~${p.vocab_size.toLocaleString()} 词`;
  document.getElementById("learner-summary-pill").textContent = `${p.name} · ${vocabToCefr(p.vocab_size)} ~${p.vocab_size.toLocaleString()} 词 ▾`;
  document.querySelectorAll(".preset-btn").forEach(b => b.classList.toggle("active", Number(b.dataset.vocab) === p.vocab_size));

  const avgCov = ls.coverage_count > 0 ? (ls.coverage_sum / ls.coverage_count).toFixed(1) + "%" : "—";
  const stEntries = Object.entries(p.stumbled_words || {}).sort((a, b) => b[1].count - a[1].count);

  document.getElementById("p-name-title").textContent = p.name;
  document.getElementById("p-level-pill").textContent = `${vocabToCefr(p.vocab_size)} · ~${p.vocab_size.toLocaleString()} 词`;
  document.getElementById("p-reads").textContent = `${ls.total_readings} 篇`;
  document.getElementById("p-words").textContent = `${Number(ls.total_words_read).toLocaleString()} 词`;
  document.getElementById("p-avgcov").textContent = avgCov;
  document.getElementById("p-vocab").textContent = `~${p.vocab_size.toLocaleString()}`;
  document.getElementById("p-counts").textContent = `熟 ${(p.known_words || []).length} · 卡 ${stEntries.length}`;

  document.getElementById("p-stumbled").innerHTML = stEntries.length
    ? stEntries.slice(0, 20).map(([w, m]) => `<span class="word-pill i2" data-mark="${escHtml(w)}">${escHtml(w)} ×${m.count}</span>`).join("")
    : '<span class="muted">暂无</span>';
  const hist = p.reading_history || [];
  document.getElementById("p-history").innerHTML = hist.length
    ? [...hist].reverse().slice(0, 15).map((h, revIdx) => {
        const realIdx = hist.length - 1 - revIdx;
        return `<div class="hist-item"><span>${escHtml(h.title)}</span><span class="muted">${h.word_count}词 · ${h.coverage}% · ${h.date} <button class="btn btn-sm" data-del-hist="${realIdx}" style="min-height:24px;padding:1px 6px;margin-left:4px">删</button></span></div>`;
      }).join("")
    : '<span class="muted">还没有完成记录</span>';
}

function buildAIPrompt() {
  if (!lastDiag) return "";
  const p = curProf();
  const hard = lastDiag.i2.slice(0, 20).map(x => x.word).join(", ") || "（无）";
  const i1List = lastDiag.i1.slice(0, 12).map(x => x.word).join(", ") || "（较少）";
  const rec = Object.keys(p.stumbled_words || {}).slice(0, 6).join(", ");
  const verdictTask = {
    too_hard: `实测原文覆盖率 ${lastDiag.coverage.toFixed(1)}%（偏难），请保留思想深度与细节，降维改写到 95%–98.4% 甜点区，并优先替换超纲词：${hard}`,
    stretch: `实测原文覆盖率 ${lastDiag.coverage.toFixed(1)}%（挑战区），请轻度改写至 96% 左右并简化最生僻的词：${hard}`,
    sweet_spot: `实测原文覆盖率 ${lastDiag.coverage.toFixed(1)}%（已落在甜点区！），请**原样保留正文**（不要改写），直接为其中的重点新词生成词块注释：${i1List}`,
    too_easy: `实测原文覆盖率 ${lastDiag.coverage.toFixed(1)}%（偏简单），请保留主题并适度升级 3–5 个更地道的 ${lastDiag.level} 高频表达，同时输出词块注释。`
  }[lastDiag.verdict] || `实测覆盖率 ${lastDiag.coverage.toFixed(1)}%。`;

  return [
    `请按以下要求处理这段英文（目标覆盖率 95%–98.4%，且 FK ≤ ${lastDiag.maxFk}）：`,
    `- 我的水平：${lastDiag.level}（估算阅读词汇量约 ${lastDiag.vocab} 词）`,
    `- 任务：${verdictTask}`,
    rec ? `- 若语境自然，请复现我的历史卡壳词：${rec}` : "",
    `- 格式要求（重要）：先输出**纯英文正文**（不要加 **仿生加粗**，不要加编号上标），空一行后严格按如下格式附 6–12 条核心词块注释，方便我粘回工具自动弹窗查词：`,
    `---GLOSSES---`,
    `term | pos | short English definition (<= level ${lastDiag.level}) | 2–6字中文 | collocation note`,
    "",
    lastDiag.raw
  ].filter(Boolean).join("\n");
}

function wrapCardLines(ctx, text, maxW, maxLines) {
  const s = String(text || "").trim();
  if (!s) return [];
  const tokens = s.match(/[A-Za-z0-9'’-]+|[\u4e00-\u9fff]|[^\sA-Za-z0-9\u4e00-\u9fff]+|\s+/g) || [s];
  const lines = [];
  let cur = "";
  const push = (ln) => { lines.push(ln.trimEnd()); return lines.length >= maxLines; };
  for (const tok of tokens) {
    if (/^\s+$/.test(tok) && !cur) continue;
    const test = cur + tok;
    if (ctx.measureText(test).width > maxW && cur) {
      if (push(cur)) break;
      cur = tok.trimStart();
      while (cur && ctx.measureText(cur).width > maxW) {
        let cut = cur.length - 1;
        while (cut > 1 && ctx.measureText(cur.slice(0, cut)).width > maxW) cut--;
        if (push(cur.slice(0, cut))) { cur = ""; break; }
        cur = cur.slice(cut);
      }
      if (lines.length >= maxLines) break;
    } else cur = test;
  }
  if (cur.trim() && lines.length < maxLines) lines.push(cur.trimEnd());
  else if (cur.trim() && lines.length === maxLines) {
    let last = lines[maxLines - 1];
    while (last.length > 1 && ctx.measureText(last + "…").width > maxW) last = last.slice(0, -1);
    lines[maxLines - 1] = last.trimEnd() + "…";
  }
  return lines;
}

function generateCardPNG() {
  const p = curProf();
  const ls = ensureLifetime(p);
  const hist = p.reading_history || [];
  const latest = hist[hist.length - 1] || {};
  const cov = (lastDiag && lastDiag.coverage != null) ? lastDiag.coverage : (latest.coverage != null ? latest.coverage : 96.5);
  const title = (lastDiag && lastDiag.title) || latest.title || "Comprehensible Input Reading";
  const takeaway = document.getElementById("inp-takeaway").value.trim() || "在 95%–98.4% 可理解甜点区完成本次仿生阅读，让大脑自然吸收表达。";
  const stEntries = Object.entries(p.stumbled_words || {}).sort((a, b) => b[1].count - a[1].count).slice(0, 6).map(([w, m]) => m.count > 1 ? `${w} ×${m.count}` : w);
  const known = (p.known_words || []).slice(-6);
  const chunks = lastDiag ? lastDiag.i1.slice(0, 4).map(x => x.word) : [];

  const W = 1080, H = 1440;
  const c = document.createElement("canvas"); c.width = W; c.height = H;
  const ctx = c.getContext("2d");
  const rr = (x, y, w, h, r) => { ctx.beginPath(); ctx.moveTo(x+r,y); ctx.arcTo(x+w,y,x+w,y+h,r); ctx.arcTo(x+w,y+h,x,y+h,r); ctx.arcTo(x,y+h,x,y,r); ctx.arcTo(x,y,x+w,y,r); ctx.closePath(); };
  const pills = (lbl, items, y0, bg, fg, dot) => {
    if (!items.length || y0 + 52 > H - 155) return y0;
    ctx.font = '600 22px -apple-system, "PingFang SC", sans-serif';
    ctx.fillStyle = "#8A8A86"; ctx.fillText(lbl, 96, y0 + 28);
    let x = 260, y = y0;
    ctx.font = '500 24px -apple-system, "PingFang SC", sans-serif';
    for (const raw of items) {
      const tw = ctx.measureText(raw).width, pw = tw + 42;
      if (x + pw > W - 96 && x > 260) {
        x = 260; y += 54;
        if (y + 42 > H - 155) break;
      }
      rr(x, y, pw, 42, 21); ctx.fillStyle = bg; ctx.fill();
      ctx.fillStyle = dot; ctx.beginPath(); ctx.arc(x + 17, y + 21, 4.5, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = fg; ctx.fillText(raw, x + 30, y + 29); x += pw + 12;
    }
    return y + 72;
  };

  ctx.fillStyle = "#E7E4DF"; ctx.fillRect(0, 0, W, H);
  rr(36, 36, W - 72, H - 72, 32); ctx.fillStyle = "#F7F5F0"; ctx.fill();
  ctx.strokeStyle = "#DDD8CE"; ctx.lineWidth = 2; ctx.stroke();
  ctx.save(); rr(36, 36, W - 72, H - 72, 32); ctx.clip();
  const g = ctx.createLinearGradient(36, 36, W - 36, 36);
  g.addColorStop(0, "#A98B7C"); g.addColorStop(0.55, "#98A39B"); g.addColorStop(1, "#8D99A2");
  ctx.fillStyle = g; ctx.fillRect(36, 36, W - 72, 7); ctx.restore();

  ctx.fillStyle = "#9A7463"; ctx.font = '700 20px -apple-system, "PingFang SC", sans-serif';
  ctx.fillText("COMPREHENSIBLE INPUT  ·  阅读档案卡", 96, 118);
  const ds = new Date().toISOString().slice(0, 10).replace(/-/g, ".");
  ctx.fillStyle = "#8A8A86"; ctx.font = '500 20px -apple-system, "PingFang SC", sans-serif';
  ctx.fillText(ds, W - 186 - ctx.measureText(ds).width, 118);
  rr(W - 166, 90, 70, 38, 8); ctx.strokeStyle = "#9A7463"; ctx.lineWidth = 2.5; ctx.stroke();
  ctx.fillStyle = "#9A7463"; ctx.font = '700 20px Georgia, serif'; ctx.fillText("i+1", W - 148, 116);
  ctx.fillStyle = "#DDD8CE"; ctx.fillRect(96, 148, W - 192, 2);

  ctx.fillStyle = "#2E3033"; ctx.font = '700 44px -apple-system, "PingFang SC", sans-serif'; ctx.fillText(p.name, 96, 224);
  const tag = `${vocabToCefr(p.vocab_size)} · ~${p.vocab_size.toLocaleString()} 词`;
  ctx.font = '600 22px -apple-system, "PingFang SC", sans-serif';
  rr(96, 246, ctx.measureText(tag).width + 34, 42, 21); ctx.fillStyle = "#E8EAEB"; ctx.fill();
  ctx.fillStyle = "#4C5257"; ctx.fillText(tag, 113, 275);

  const kw = (W - 192 - 28) / 3;
  [
    ["累计阅读", `${ls.total_readings} 篇`, `${Number(ls.total_words_read).toLocaleString()} 词`],
    ["本次覆盖率", `${cov.toFixed(1)}%`, (cov >= 95 && cov < 98.5) ? "i+1 甜点区" : "持续阅读"],
    ["词汇标定", `~${p.vocab_size.toLocaleString()}`, `熟 ${(p.known_words||[]).length} · 卡 ${Object.keys(p.stumbled_words||{}).length}`]
  ].forEach(([k, v, sub], i) => {
    const kx = 96 + i * (kw + 14);
    rr(kx, 326, kw, 148, 20); ctx.fillStyle = "#EFECE6"; ctx.fill();
    ctx.strokeStyle = "#DDD8CE"; ctx.lineWidth = 1.5; ctx.stroke();
    ctx.fillStyle = "#8A8A86"; ctx.font = '600 20px -apple-system, "PingFang SC", sans-serif'; ctx.fillText(k, kx + 24, 368);
    ctx.fillStyle = i === 1 ? "#4E6659" : "#2E3033"; ctx.font = '700 38px Georgia, "PingFang SC", serif'; ctx.fillText(v, kx + 24, 418);
    ctx.fillStyle = "#5C5E62"; ctx.font = '500 19px -apple-system, "PingFang SC", sans-serif'; ctx.fillText(sub, kx + 24, 452);
  });

  ctx.fillStyle = "#8A8A86"; ctx.font = '500 18px -apple-system, "PingFang SC", sans-serif'; ctx.fillText("80%", 96, 514);
  ctx.fillStyle = "#4E6659"; ctx.font = '600 18px -apple-system, "PingFang SC", sans-serif'; ctx.fillText("95%–98.4% 甜点区", 96 + (W - 192) * 0.72, 514);
  rr(96, 526, W - 192, 16, 8); ctx.fillStyle = "#E5E2DB"; ctx.fill();
  rr(96 + (W - 192) * 0.75, 526, (W - 192) * 0.17, 16, 4); ctx.fillStyle = "rgba(110, 133, 120, 0.42)"; ctx.fill();
  const mx = 96 + Math.max(0, Math.min(1, (cov - 80) / 20)) * (W - 192);
  rr(mx - 5, 519, 10, 30, 5); ctx.fillStyle = "#9A7463"; ctx.fill();

  rr(96, 586, W - 192, 268, 22); ctx.fillStyle = "#F1EEE8"; ctx.fill();
  ctx.fillStyle = "#9A7463"; rr(96, 586, 7, 268, 3.5); ctx.fill();
  ctx.fillStyle = "#9A7463"; ctx.font = '700 20px -apple-system, "PingFang SC", sans-serif'; ctx.fillText("本次收获  ·  TAKEAWAY", 132, 632);
  ctx.fillStyle = "#2E3033"; ctx.font = 'italic 700 30px Georgia, "Songti SC", serif';
  wrapCardLines(ctx, title, W - 268, 2).forEach((l, i) => ctx.fillText(l, 132, 678 + i * 38));
  ctx.fillStyle = "#5C5E62"; ctx.font = '400 24px -apple-system, "PingFang SC", sans-serif';
  wrapCardLines(ctx, takeaway, W - 268, 3).forEach((l, i) => ctx.fillText(l, 132, 764 + i * 34));

  let vy = 900;
  vy = pills("今日拿下", known, vy, "#E6ECE8", "#4E6659", "#6E8578");
  vy = pills("核心词块", chunks, vy, "#E8EAEB", "#4C5257", "#8E969C");
  vy = pills("待复现词", stEntries, vy, "#F0E6E0", "#785648", "#9A7463");

  ctx.fillStyle = "#DDD8CE"; ctx.fillRect(96, H - 140, W - 192, 2);
  ctx.fillStyle = "#8A8A86"; ctx.font = '500 20px -apple-system, "PingFang SC", sans-serif';
  ctx.fillText("Comprehensible Input + Bionic Reading", 96, H - 96);
  const fr = "95%–98% i+1 Sweet Spot";
  ctx.fillText(fr, W - 96 - ctx.measureText(fr).width, H - 96);

  const dataUrl = c.toDataURL("image/png");
  document.getElementById("card-preview-img").src = dataUrl;
  document.getElementById("card-preview-wrap").style.display = "block";
  const a = document.createElement("a");
  a.download = `reading-card-${p.id}-${ds.replace(/\./g, "")}.png`;
  a.href = dataUrl;
  a.click();
  toast("已生成莫兰迪档案卡 PNG（微信可长按保存）");
}

function switchTab(name) {
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".pane").forEach(p => p.classList.toggle("active", p.id === `pane-${name}`));
}

function markWord(word, kind) {
  const w = word.toLowerCase();
  const p = curProf();
  const kn = new Set(p.known_words || []);
  const st = p.stumbled_words || {};
  const today = new Date().toISOString().slice(0, 10);
  if (kind === "known") { kn.add(w); delete st[w]; toast(`已标熟：${w}`); }
  else {
    kn.delete(w);
    const e = st[w] || { count: 0, first_seen: today, last_seen: today, contexts: [] };
    e.count = (Number(e.count) || 0) + 1;
    e.last_seen = today;
    e.contexts = Array.isArray(e.contexts) ? e.contexts : [];
    const sent = lastDiag && lastDiag.sentByWord ? lastDiag.sentByWord.get(w) : "";
    if (sent && !e.contexts.includes(sent)) { e.contexts.push(sent); e.contexts = e.contexts.slice(-3); }
    const g = getGlossForWord(w);
    if (g) {
      if (g.en_gloss) e.en_gloss = g.en_gloss;
      if (g.zh_gloss) e.zh_gloss = g.zh_gloss;
      if (g.note) e.note = g.note;
    }
    st[w] = e;
    toast(`已标卡壳：${w}（×${e.count}）`);
  }
  p.known_words = [...kn].sort();
  p.stumbled_words = st;
  saveStore();
  if (document.getElementById("inp-text").value.trim()) {
    lastDiag = analyzeText(document.getElementById("inp-text").value);
    renderDiag(lastDiag);
    renderReader(lastDiag.raw);
  }
  renderProfileUI();
}

function csvSafe(val) {
  const s = String(val == null ? "" : val);
  return (s && /^[=+\-@\t\r]/.test(s)) ? "'" + s : s;
}
function makeCloze(word, ctx) {
  if (!word || !ctx) return ctx || "";
  const re = new RegExp(`(?<![A-Za-z])(${escRegex(word)})(?![A-Za-z])`, "i");
  return ctx.replace(re, "{{c1::$1}}");
}

function importIntoCurrentProfile(rawText) {
  const txt = String(rawText || "").trim();
  if (!txt) return toast("请先粘贴 JSON 或档案卡文本");
  const p = curProf();
  if (txt.startsWith("{")) {
    let data = JSON.parse(txt);
    if (data.profiles && typeof data.profiles === "object" && !data.id) {
      data = data.profiles[data.active_id] || Object.values(data.profiles)[0];
    }
    if (!data || typeof data !== "object") throw new Error("无效 JSON");
    if (data.vocab_size) p.vocab_size = clampVocab(data.vocab_size);
    if (data.name && !p.reading_history.length) p.name = String(data.name);
    if (Array.isArray(data.known_words)) {
      p.known_words = [...new Set([...(p.known_words || []), ...data.known_words.map(x => String(x).toLowerCase())])].sort();
    }
    if (data.stumbled_words && typeof data.stumbled_words === "object") {
      p.stumbled_words = p.stumbled_words || {};
      for (const [w, m] of Object.entries(data.stumbled_words)) {
        const wl = w.toLowerCase();
        const cnt = typeof m === "object" ? (Number(m.count) || 1) : (Number(m) || 1);
        if (!p.stumbled_words[wl]) {
          p.stumbled_words[wl] = typeof m === "object" ? Object.assign({ count: cnt, contexts: [] }, m) : { count: cnt, last_seen: "", contexts: [] };
        } else {
          p.stumbled_words[wl].count = Math.max(Number(p.stumbled_words[wl].count) || 1, cnt);
        }
      }
    }
    if (Array.isArray(data.reading_history) && data.reading_history.length && !p.reading_history.length) {
      p.reading_history = data.reading_history.slice(-100);
      delete p.lifetime_stats;
    }
    if (data.lifetime_stats && typeof data.lifetime_stats.total_readings === "number") {
      const ls = ensureLifetime(p);
      ls.total_readings = Math.max(ls.total_readings, data.lifetime_stats.total_readings);
      ls.total_words_read = Math.max(ls.total_words_read, data.lifetime_stats.total_words_read || 0);
    }
  } else {
    const mv = txt.match(/词汇量[：:]\s*(?:约\s*)?([\d,]+)/);
    if (mv) p.vocab_size = clampVocab(parseInt(mv[1].replace(/,/g, ""), 10));
    const mst = txt.match(/历史卡壳词[^：:]*[：:]\s*(.+)/);
    if (mst && !/^(无|暂无|（暂无）)$/.test(mst[1].trim())) {
      p.stumbled_words = p.stumbled_words || {};
      mst[1].split(/[,，]/).forEach(part => {
        const m = part.trim().match(/^([A-Za-z][A-Za-z'’ -]*?)(?:\s*[×x(（]\s*(\d+)\s*[)）]?)?$/);
        if (m) {
          const w = m[1].trim().toLowerCase(), cnt = m[2] ? parseInt(m[2], 10) : 1;
          p.stumbled_words[w] = { count: Math.max(cnt, (p.stumbled_words[w]?.count || 0)), last_seen: new Date().toISOString().slice(0, 10), contexts: p.stumbled_words[w]?.contexts || [] };
        }
      });
    }
    const mkn = txt.match(/已标熟[：:]\s*(.+)/);
    if (mkn && !/^(无|暂无|（暂无）)$/.test(mkn[1].trim())) {
      const merged = new Set([...(p.known_words || []), ...mkn[1].split(/[,，]/).map(x => x.trim().toLowerCase()).filter(Boolean)]);
      p.known_words = [...merged].sort();
    }
  }
  saveStore(); renderProfileUI();
  if (document.getElementById("inp-text").value.trim()) {
    lastDiag = analyzeText(document.getElementById("inp-text").value);
    renderDiag(lastDiag); renderReader(lastDiag.raw);
  }
  toast("已合并导入档案");
}

function updateOrigDrawer() {
  const dr = document.getElementById("orig-drawer");
  const db = document.getElementById("orig-drawer-body");
  if (!dr || !db) return;
  if (prevHardRaw && lastDiag && lastDiag.raw !== prevHardRaw) {
    db.textContent = prevHardRaw;
    dr.style.display = "block";
  } else {
    dr.style.display = "none";
  }
}

function resolveDemoKey(hashStr, searchStr) {
  let q = "";
  const s = String(searchStr || "");
  if (s) {
    if (typeof URLSearchParams === "function") {
      try { q = (new URLSearchParams(s).get("demo") || "").trim().toLowerCase(); } catch {}
    } else {
      const m = s.match(/[?&]demo=([^&]+)/i);
      if (m) q = decodeURIComponent(m[1]).trim().toLowerCase();
    }
  }
  const h = String(hashStr || "").replace(/^#/, "").trim().toLowerCase();
  const mapToken = t => {
    if (!t) return "";
    if (t === "1" || t === "true" || t === "demo" || t === "demo-ai" || t === "ai") return "ai";
    if (t === "demo-biz" || t === "biz") return "biz";
    if (t === "demo-psy" || t === "psy") return "psy";
    if (t === "demo-hard" || t === "hard") return "hard";
    return "";
  };
  return mapToken(q) || mapToken(h);
}

function applyDemoFromUrl() {
  const h = (typeof location !== "undefined" && location.hash) ? location.hash : "";
  const s = (typeof location !== "undefined" && location.search) ? location.search : "";
  const key = resolveDemoKey(h, s);
  if (key) loadDemo(key);
}

function loadDemo(key) {
  const k = String(key || "ai").toLowerCase();
  if (k === "hard") {
    const d = DEMO_LIBRARY[0];
    curProf().vocab_size = d.vocab; saveStore(); renderProfileUI();
    document.getElementById("inp-title").value = d.title;
    document.getElementById("inp-text").value = d.orig;
    lastDiag = analyzeText(d.orig);
    prevHardRaw = lastDiag.raw; prevHardCov = lastDiag.coverage;
    renderDiag(lastDiag); renderReader(lastDiag.raw);
    updateOrigDrawer();
    switchTab("input");
    const dc = document.getElementById("diag-card");
    if (dc && typeof dc.scrollIntoView === "function") {
      const doScroll = () => dc.scrollIntoView({ behavior: "smooth", block: "nearest" });
      if (typeof requestAnimationFrame === "function") requestAnimationFrame(doScroll);
      else doScroll();
    }
    toast(`过难原文覆盖率仅 ${lastDiag.coverage.toFixed(1)}%，点下方复制指令丢给 AI 改写`);
    return;
  }
  const d = DEMO_LIBRARY.find(x => x.id === k) || DEMO_LIBRARY[0];
  curProf().vocab_size = d.vocab; saveStore(); renderProfileUI();
  if (d.orig) {
    const od = analyzeText(d.orig);
    prevHardRaw = od.raw;
    prevHardCov = od.coverage;
  } else {
    prevHardRaw = "";
    prevHardCov = null;
  }
  document.getElementById("inp-title").value = d.title;
  document.getElementById("inp-text").value = d.sweet;
  lastDiag = analyzeText(d.sweet);
  renderDiag(lastDiag); renderReader(lastDiag.raw);
  updateOrigDrawer();
  switchTab("read");
  if (typeof window !== "undefined" && typeof window.scrollTo === "function") {
    window.scrollTo(0, 0);
  }
  if (d.mode === "scaffold") {
    toast(`已按外刊门槛（~${d.vocab.toLocaleString()} 词）载入 Mode B 原文脚手架示例，保留原文不改写！`);
  } else {
    toast(`已载入「${d.tag}」${lastDiag.coverage.toFixed(1)}% 甜点区样例，点实线词查英英，文末可对照原文`);
  }
}

function loadWordlist() {
  const pill = document.getElementById("db-status");
  try {
    let prev = "";
    const re = /([A-Z])([a-z]*)(\d{3})/g;
    let m;
    while ((m = re.exec(WORDLIST_FC)) !== null) {
      const plen = m[1].charCodeAt(0) - 65;
      const w = prev.slice(0, plen) + m[2];
      freqMap.set(w, parseInt(m[3], 10) / 100);
      prev = w;
    }
    pill.textContent = `离线词库已就绪 · ${freqMap.size.toLocaleString()} 词`;
  } catch (e) {
    pill.textContent = "词库加载异常";
    pill.style.background = "var(--rose-bg)";
    pill.style.color = "var(--rose)";
    console.error(e);
  }
  applyDemoFromUrl();
}

function initUI() {
  // Collapse guide & learner card on returning visits / narrow screens
  if (localStorage.getItem(STORE_KEY)) {
    const gd = document.getElementById("guide-details");
    if (gd) gd.removeAttribute("open");
    if (window.innerWidth <= 520) document.getElementById("learner-details").removeAttribute("open");
  }

  // Presets & 12-word Quiz
  document.getElementById("preset-grid").innerHTML = PRESETS.map(x => `<button class="preset-btn" data-vocab="${x.vocab}">${x.label}</button>`).join("");
  document.getElementById("preset-grid").onclick = e => {
    const b = e.target.closest(".preset-btn"); if (!b) return;
    curProf().vocab_size = Number(b.dataset.vocab); saveStore(); renderProfileUI();
    if (document.getElementById("inp-text").value.trim()) { lastDiag = analyzeText(document.getElementById("inp-text").value); renderDiag(lastDiag); renderReader(lastDiag.raw); }
  };
  document.getElementById("quiz-words").innerHTML = QUIZ_ITEMS.map(([w]) => `<button class="quiz-pill" data-qw="${w}">${w}</button>`).join("");
  document.getElementById("quiz-words").onclick = e => {
    const b = e.target.closest(".quiz-pill"); if (!b) return;
    b.classList.toggle("on");
    const checked = new Set([...document.querySelectorAll(".quiz-pill.on")].map(el => el.dataset.qw));
    const sc = scoreQuiz(checked);
    const fa = sc.falseAlarms > 0 ? `（含 ${sc.falseAlarms} 个干扰词已回调）` : "";
    document.getElementById("quiz-summary").textContent = `已选 ${checked.size} / ${QUIZ_ITEMS.length} 个 → 估算 ~${sc.vocab.toLocaleString()} 词 (${sc.level})${fa}`;
  };
  document.getElementById("btn-toggle-quiz").onclick = () => document.getElementById("placement-box").classList.toggle("open");
  document.getElementById("btn-apply-quiz").onclick = () => {
    const checked = new Set([...document.querySelectorAll(".quiz-pill.on")].map(el => el.dataset.qw));
    const sc = scoreQuiz(checked);
    curProf().vocab_size = sc.vocab; saveStore(); renderProfileUI();
    document.getElementById("placement-box").classList.remove("open");
    if (document.getElementById("inp-text").value.trim()) {
      lastDiag = analyzeText(document.getElementById("inp-text").value);
      renderDiag(lastDiag); renderReader(lastDiag.raw);
    }
    toast(`已设为 ~${sc.vocab.toLocaleString()} 词 (${sc.level})`);
  };
  document.getElementById("rng-vocab").oninput = e => {
    curProf().vocab_size = Number(e.target.value); saveStore();
    document.getElementById("lbl-vocab").textContent = `~${curProf().vocab_size.toLocaleString()} 词`;
  };
  document.getElementById("rng-vocab").onchange = () => { renderProfileUI(); if (lastDiag) { lastDiag = analyzeText(document.getElementById("inp-text").value); renderDiag(lastDiag); renderReader(lastDiag.raw); } };

  // Profiles CRUD
  document.getElementById("sel-profile").onchange = e => { store.active_id = e.target.value; saveStore(); renderProfileUI(); if (lastDiag) { lastDiag = analyzeText(document.getElementById("inp-text").value); renderDiag(lastDiag); renderReader(lastDiag.raw); } };
  document.getElementById("btn-new-profile").onclick = () => {
    const name = prompt("新建档案名称（如：工作技术 / 睡前外刊 / 朋友名）：");
    if (!name || !name.trim()) return;
    const id = "p_" + Date.now().toString(36);
    store.profiles[id] = defaultProfile(id, name.trim(), curProf().vocab_size);
    store.active_id = id; saveStore(); renderProfileUI(); toast(`已新建档案：${name.trim()}`);
  };
  document.getElementById("btn-ren-profile").onclick = () => {
    const p = curProf();
    const name = prompt("新的档案名称：", p.name);
    if (!name || !name.trim()) return;
    p.name = name.trim(); saveStore(); renderProfileUI(); toast(`已重命名为：${p.name}`);
  };
  document.getElementById("btn-del-profile").onclick = () => {
    const keys = Object.keys(store.profiles);
    if (keys.length <= 1) return toast("至少保留一个档案");
    const p = curProf();
    if (!confirm(`确定删除档案「${p.name}」吗？`)) return;
    delete store.profiles[p.id];
    store.active_id = Object.keys(store.profiles)[0];
    saveStore(); renderProfileUI(); toast(`已删除：${p.name}`);
  };

  // Tabs
  document.querySelectorAll(".tab-btn").forEach(b => b.onclick = () => switchTab(b.dataset.tab));

  // Input / Analyze + 3-domain adult demo library + clipboard paste + delta celebration
  document.querySelectorAll("[data-demo]").forEach(btn => {
    btn.onclick = () => loadDemo(btn.dataset.demo);
  });
  document.getElementById("btn-paste-clip").onclick = async () => {
    try {
      const clip = await navigator.clipboard.readText();
      if (!clip || !clip.trim()) return toast("剪贴板是空的");
      document.getElementById("inp-text").value = clip;
      toast("已粘贴剪贴板内容");
    } catch {
      toast("浏览器未授权读取剪贴板，请长按输入框粘贴");
    }
  };
  document.getElementById("btn-clear-text").onclick = () => {
    document.getElementById("inp-text").value = "";
    document.getElementById("inp-title").value = "";
    document.getElementById("diag-card").style.display = "none";
    lastDiag = null; lastGlossMap = new Map();
    updateOrigDrawer();
  };
  document.getElementById("btn-analyze").onclick = () => {
    const txt = document.getElementById("inp-text").value.trim();
    if (!txt) return toast("请先粘贴英文文本");
    lastDiag = analyzeText(txt);
    renderDiag(lastDiag); renderReader(lastDiag.raw);
    if (prevHardCov !== null && prevHardRaw && lastDiag.raw !== prevHardRaw && lastDiag.coverage >= 95.0 && lastDiag.coverage < 98.5) {
      toast(`🎉 覆盖率从 ${prevHardCov.toFixed(1)}% 校准至 ${lastDiag.coverage.toFixed(1)}% 甜点区！`);
    } else if (lastDiag.coverage < 95.0) {
      prevHardRaw = lastDiag.raw;
      prevHardCov = lastDiag.coverage;
      toast(`覆盖率 ${lastDiag.coverage.toFixed(1)}% · ${lastDiag.word_count} 词`);
    } else {
      toast(`覆盖率 ${lastDiag.coverage.toFixed(1)}% · ${lastDiag.word_count} 词`);
    }
    updateOrigDrawer();
    document.getElementById("diag-card").scrollIntoView({ behavior: "smooth", block: "nearest" });
  };
  document.getElementById("btn-go-read").onclick = () => switchTab("read");
  document.getElementById("btn-copy-ai").onclick = async () => {
    if (!lastDiag) return;
    const pr = buildAIPrompt();
    try { await navigator.clipboard.writeText(pr); toast("已复制！直接粘贴到豆包 / DeepSeek / Kimi"); }
    catch { prompt("复制以下指令到豆包 / DeepSeek / Kimi：", pr); }
  };

  // Pill quick mark
  document.getElementById("d-words-wrap").onclick = e => { const p = e.target.closest("[data-mark]"); if (p) markWord(p.dataset.mark, "known"); };
  document.getElementById("p-stumbled").onclick = e => { const p = e.target.closest("[data-mark]"); if (p) markWord(p.dataset.mark, "known"); };

  // History delete
  document.getElementById("p-history").onclick = e => {
    const btn = e.target.closest("[data-del-hist]"); if (!btn) return;
    const idx = Number(btn.dataset.delHist);
    const pf = curProf();
    const removed = pf.reading_history.splice(idx, 1)[0];
    if (removed) {
      const ls = ensureLifetime(pf);
      ls.total_readings = Math.max(0, ls.total_readings - 1);
      ls.total_words_read = Math.max(0, ls.total_words_read - (Number(removed.word_count) || 0));
      if (removed.coverage != null) {
        ls.coverage_sum = Math.max(0, ls.coverage_sum - Number(removed.coverage));
        ls.coverage_count = Math.max(0, ls.coverage_count - 1);
      }
      saveStore(); renderProfileUI(); toast("已删除记录");
    }
  };

  // Reader prefs
  const p = store.prefs;
  const syncPrefs = () => {
    document.documentElement.dataset.theme = p.theme;
    document.documentElement.dataset.font = p.font;
    document.documentElement.style.setProperty("--font-size", p.size + "px");
    document.getElementById("sel-fixation").value = String(p.fixation);
    document.getElementById("sel-saccade").value = String(p.saccade);
    document.getElementById("sel-theme").value = p.theme;
    document.getElementById("sel-size").value = String(p.size);
    document.getElementById("btn-bionic").textContent = p.bionic ? "仿生 开" : "仿生 关";
    document.getElementById("btn-font").textContent = p.font === "serif" ? "衬线" : "无衬线";
    document.getElementById("btn-hl-toggle").textContent = p.highlight ? "高亮 开" : "高亮 关";
  };
  const updReader = () => { saveStore(); syncPrefs(); if (lastDiag) renderReader(lastDiag.raw); };
  document.getElementById("btn-bionic").onclick = () => { p.bionic = !p.bionic; updReader(); };
  document.getElementById("sel-fixation").onchange = e => { p.fixation = Number(e.target.value); updReader(); };
  document.getElementById("sel-saccade").onchange = e => { p.saccade = Number(e.target.value); updReader(); };
  document.getElementById("sel-theme").onchange = e => { p.theme = e.target.value; updReader(); };
  document.getElementById("btn-font").onclick = () => { p.font = p.font === "serif" ? "sans" : "serif"; updReader(); };
  document.getElementById("btn-hl-toggle").onclick = () => { p.highlight = !p.highlight; updReader(); };
  document.getElementById("sel-size").onchange = e => { p.size = Number(e.target.value); updReader(); };

  // Offline Web Speech API TTS
  const hasTTS = ("speechSynthesis" in window) && (typeof SpeechSynthesisUtterance !== "undefined");
  const ttsAllBtn = document.getElementById("btn-tts-all");
  const wbSpeakBtn = document.getElementById("wb-speak");
  if (!hasTTS) { ttsAllBtn.style.display = "none"; wbSpeakBtn.style.display = "none"; }
  let speakingAll = false;
  function stopSpeech() {
    speakingAll = false;
    document.querySelectorAll(".speaking-para").forEach(el => el.classList.remove("speaking-para"));
    if (hasTTS) try { window.speechSynthesis.cancel(); } catch {}
    ttsAllBtn.textContent = "🔊 朗读全文";
  }
  function speakText(text) {
    if (!hasTTS || !text) return;
    stopSpeech();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = "en-US"; u.rate = 0.92;
    try { window.speechSynthesis.speak(u); } catch {}
  }
  wbSpeakBtn.onclick = () => speakText(activeWord);
  ttsAllBtn.onclick = () => {
    if (!hasTTS) return;
    if (speakingAll) { stopSpeech(); return; }
    const paras = [...document.querySelectorAll("#reader-body p, #reader-body h2")].filter(el => el.textContent.trim());
    if (!paras.length) return toast("先体检一篇文章再朗读");
    speakingAll = true; ttsAllBtn.textContent = "⏹ 停止朗读";
    let pi = 0;
    const next = () => {
      if (!speakingAll || pi >= paras.length) { stopSpeech(); return; }
      document.querySelectorAll(".speaking-para").forEach(el => el.classList.remove("speaking-para"));
      const el = paras[pi++]; el.classList.add("speaking-para");
      const u = new SpeechSynthesisUtterance(el.textContent.replace(/\s+/g, " ").trim());
      u.lang = "en-US"; u.rate = 0.95; u.onend = next; u.onerror = () => stopSpeech();
      try { window.speechSynthesis.speak(u); } catch { stopSpeech(); }
    };
    next();
  };

  // Tap word in reader (English-first gloss + TTS + external dict fallback)
  let currentZhHidden = true;
  document.getElementById("reader-body").onclick = e => {
    const bw = e.target.closest(".bw"); if (!bw) return;
    activeWord = bw.dataset.w;
    const z = lookupZipf(activeWord);
    const tier = lastWordTier.get(activeWord) || "known";
    const tierMeta = {
      i1: ["i+1 刚好可学", "i1"],
      i2: ["超纲难词", "i2"],
      rec: ["曾卡壳", "rec"],
      known: ["已熟悉", "known"]
    }[tier] || ["已熟悉", "known"];
    document.getElementById("wb-word").textContent = activeWord;
    document.getElementById("wb-meta").textContent = z ? `词频档位 ${z.toFixed(2)} · 当前线 ${vocabToZipf(curProf().vocab_size).toFixed(2)}` : "词表外低频 / 专有名词";
    const tEl = document.getElementById("wb-tier");
    tEl.textContent = tierMeta[0]; tEl.className = "wb-tier " + tierMeta[1];

    const g = getGlossForWord(activeWord);
    const defEl = document.getElementById("wb-def");
    const zhBtn = document.getElementById("wb-show-zh");
    if (g && (g.en_gloss || g.zh_gloss)) {
      currentZhHidden = true;
      defEl.style.display = "block";
      defEl.innerHTML = `${g.pos ? `<em class="muted">${escHtml(g.pos)}</em> ` : ""}${escHtml(g.en_gloss || "")}${g.note ? `<div class="muted" style="margin-top:3px">${escHtml(g.note)}</div>` : ""}<div id="wb-zh-box" class="wb-zh" style="display:none">${escHtml(g.zh_gloss || "")}</div>`;
      zhBtn.style.display = g.zh_gloss ? "inline-flex" : "none";
      zhBtn.textContent = "显示中文";
    } else {
      defEl.style.display = "none";
      zhBtn.style.display = "none";
    }
    const q = encodeURIComponent(activeWord);
    document.getElementById("wb-cambridge").href = `https://dictionary.cambridge.org/dictionary/english/${q}`;
    document.getElementById("wb-bing").href = `https://cn.bing.com/dict/search?q=${q}`;
    document.getElementById("word-bar").classList.add("open");
  };
  document.getElementById("wb-show-zh").onclick = () => {
    const zb = document.getElementById("wb-zh-box");
    if (!zb) return;
    currentZhHidden = !currentZhHidden;
    zb.style.display = currentZhHidden ? "none" : "block";
    document.getElementById("wb-show-zh").textContent = currentZhHidden ? "显示中文" : "隐藏中文";
  };
  document.getElementById("wb-known").onclick = () => { if (activeWord) markWord(activeWord, "known"); document.getElementById("word-bar").classList.remove("open"); };
  document.getElementById("wb-stumble").onclick = () => { if (activeWord) markWord(activeWord, "stumbled"); document.getElementById("word-bar").classList.remove("open"); };
  document.getElementById("wb-close").onclick = () => document.getElementById("word-bar").classList.remove("open");

  // Finish reading (with duplicate guard) + adjust vocab
  document.getElementById("btn-finish-read").onclick = () => {
    if (!lastDiag) return toast("先体检一篇文章");
    const pf = curProf();
    const today = new Date().toISOString().slice(0, 10);
    const last = pf.reading_history[pf.reading_history.length - 1];
    const isDup = last && last.date === today && last.title === lastDiag.title && Number(last.word_count) === lastDiag.word_count;
    if (!isDup) {
      pf.reading_history.push({ date: today, title: lastDiag.title, word_count: lastDiag.word_count, coverage: lastDiag.coverage });
      pf.reading_history = pf.reading_history.slice(-100);
      const ls = ensureLifetime(pf);
      ls.total_readings += 1;
      ls.total_words_read += lastDiag.word_count;
      ls.coverage_sum += lastDiag.coverage;
      ls.coverage_count += 1;
      saveStore();
    } else {
      toast("这篇文章今天已计入，直接更新档案卡");
    }
    renderProfileUI(); switchTab("profile"); generateCardPNG();
  };
  document.getElementById("btn-adjust-down").onclick = () => { curProf().vocab_size = clampVocab(curProf().vocab_size - 500); saveStore(); renderProfileUI(); if (lastDiag) { lastDiag = analyzeText(document.getElementById("inp-text").value); renderDiag(lastDiag); renderReader(lastDiag.raw); } toast(`已下调至 ~${curProf().vocab_size} 词`); };
  document.getElementById("btn-adjust-up").onclick = () => { curProf().vocab_size = clampVocab(curProf().vocab_size + 500); saveStore(); renderProfileUI(); if (lastDiag) { lastDiag = analyzeText(document.getElementById("inp-text").value); renderDiag(lastDiag); renderReader(lastDiag.raw); } toast(`已上调至 ~${curProf().vocab_size} 词`); };

  // Profile actions
  document.getElementById("btn-dl-card").onclick = generateCardPNG;
  document.getElementById("btn-copy-card-txt").onclick = async () => {
    const pf = curProf(), ls = ensureLifetime(pf);
    const st = Object.entries(pf.stumbled_words || {}).map(([w, m]) => `${w}(${m.count})`).join(", ") || "无";
    const txt = `【我的阅读档案卡】\n等级：${vocabToCefr(pf.vocab_size)}\n估算词汇量：约 ${pf.vocab_size} 词\n累计阅读：${ls.total_readings} 篇 / ${ls.total_words_read} 词\n历史卡壳词（高频优先复现）：${st}\n已标熟：${(pf.known_words || []).slice(-10).join(", ") || "无"}`;
    try { await navigator.clipboard.writeText(txt); toast("已复制文本档案卡"); } catch { prompt("复制档案卡：", txt); }
  };
  document.getElementById("btn-export-anki").onclick = () => {
    const pf = curProf();
    const rows = [["Word", "ClozeContext", "EnglishGloss", "ChineseGloss", "StumbleCount", "LastSeen"]];
    for (const [w, m] of Object.entries(pf.stumbled_words || {})) {
      const ctxs = m.contexts || [];
      const cloze = ctxs.length ? [makeCloze(w, ctxs[0]), ...ctxs.slice(1)].join(" | ") : "";
      rows.push([csvSafe(w), csvSafe(cloze), csvSafe(m.en_gloss || ""), csvSafe(m.zh_gloss || ""), m.count, csvSafe(m.last_seen || "")]);
    }
    const csv = rows.map(r => r.map(x => `"${String(x).replace(/"/g, '""')}"`).join(",")).join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `anki-${pf.id}.csv`; a.click();
    toast(`已导出 ${rows.length - 1} 个卡壳词（含挖空与释义）`);
  };
  document.getElementById("btn-export-json").onclick = () => {
    const pf = curProf(); ensureLifetime(pf);
    const blob = new Blob([JSON.stringify(pf, null, 2)], { type: "application/json;charset=utf-8;" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `ci-profile-${pf.id}.json`; a.click();
    toast("已导出档案 JSON（可导入 CLI 或其他设备）");
  };
  document.getElementById("btn-toggle-import").onclick = () => document.getElementById("import-box").classList.toggle("open");
  document.getElementById("btn-do-import").onclick = () => {
    try { importIntoCurrentProfile(document.getElementById("inp-import").value); document.getElementById("import-box").classList.remove("open"); }
    catch (e) { toast("导入失败：" + e.message); }
  };
  document.getElementById("btn-import-file").onclick = () => document.getElementById("file-import").click();
  document.getElementById("file-import").onchange = e => {
    const f = e.target.files?.[0]; if (!f) return;
    const r = new FileReader();
    r.onload = () => { try { importIntoCurrentProfile(String(r.result || "")); } catch (err) { toast("导入失败：" + err.message); } };
    r.readAsText(f);
  };

  if (typeof window !== "undefined" && typeof window.addEventListener === "function") {
    window.addEventListener("hashchange", applyDemoFromUrl);
  }
  syncPrefs();
  renderProfileUI();
  loadWordlist();
}
initUI();
</script>
</body>
</html>
"""


def build_webapp(out_path: Path) -> Path:
    freq = analyze.load_freq_map()
    encoded = encode_front_coded(freq)
    quiz_js = [[w, z] for w, z in profile_mgr.QUIZ_ITEMS]
    html = (
        HTML_TEMPLATE
        .replace("__WORDLIST_FC__", encoded)
        .replace("__VOCAB_ANCHORS__", json.dumps(profile_mgr.VOCAB_ZIPF_ANCHORS))
        .replace("__QUIZ_ITEMS__", json.dumps(quiz_js))
        .replace("__QUIZ_TIER_VOCAB__", json.dumps(profile_mgr.QUIZ_TIER_VOCAB))
        .replace("__CONTRACTIONS__", json.dumps(sorted(analyze.COMMON_CONTRACTIONS)))
        .replace("__CLOSED_CLASS__", json.dumps(sorted(analyze.CLOSED_CLASS_WORDS)))
        .replace("__NO_STEM__", json.dumps(sorted(analyze.NO_STEM_WORDS)))
        .replace("__IRREGULAR__", json.dumps(analyze.IRREGULAR_LEMMAS))
        .replace("__LEVEL_MAX_FK__", json.dumps(analyze.LEVEL_MAX_FK))
        .replace("__LEVEL_MAX_ASL__", json.dumps(analyze.LEVEL_MAX_ASL))
        .replace("__DEMO_LIBRARY__", json.dumps(DEMO_LIBRARY, ensure_ascii=False))
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build standalone offline Morandi comprehensible-input web app")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Output HTML file path")
    args = parser.parse_args()
    out = build_webapp(Path(args.out).expanduser())
    print(json.dumps({"ok": True, "out": str(out), "size_bytes": out.stat().st_size}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
