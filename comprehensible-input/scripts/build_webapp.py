#!/usr/bin/env python3
"""Build a self-contained offline Morandi HTML web app (zero CDN, zero API key).

Embeds assets/en_zipf.txt (35k English words) as base64 gzip decoded in-browser
via native DecompressionStream('gzip'). Works on iPhone Safari, Android, WeChat,
and desktop browsers completely offline, bridging cleanly to 豆包 / DeepSeek / Kimi.
"""

import argparse
import base64
import gzip
import json
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
WORDLIST_PATH = SKILL_ROOT / "assets" / "en_zipf.txt"
DEFAULT_OUT = SKILL_ROOT / "dist" / "comprehensible-input-reader.html"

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
    --slate: #8E969C;
    --slate-dark: #4C5257;
    --slate-bg: #E8EAEB;
    --rose: #A36B6B;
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
    --slate: #9CA6AE;
    --slate-dark: #C2CBD1;
    --slate-bg: rgba(156, 166, 174, 0.15);
    --rose: #C99595;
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
    padding: 16px 14px 64px;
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
  .profile-row {
    display: flex;
    align-items: center;
    gap: 8px;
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
    background: var(--sage);
    color: #fff;
    border-color: var(--sage);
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
    gap: 8px;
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
  .bf { font-weight: 700; color: var(--ink); }
  .br { font-weight: 400; color: color-mix(in srgb, var(--ink) 78%, var(--bg)); }
  body.bionic-off .bf { font-weight: 400; color: inherit; }
  body.bionic-off .br { color: inherit; }
  .bw { cursor: pointer; border-radius: 3px; }
  .bw.hl-i1 { border-bottom: 1.5px dotted var(--sage); }
  .bw.hl-i2 { border-bottom: 1.5px dotted var(--accent); }
  .bw.hl-rec { border-bottom: 1.5px solid var(--slate); }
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
  #word-bar {
    position: fixed;
    left: 50%;
    bottom: 16px;
    transform: translateX(-50%);
    z-index: 90;
    width: min(94vw, 520px);
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    box-shadow: 0 10px 28px rgba(46, 48, 51, 0.14);
    padding: 12px 14px;
    display: none;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
  }
  #word-bar.open { display: flex; }
  .wb-word { font-size: 16px; font-weight: 700; }
  .wb-meta { font-size: 11.5px; color: var(--muted); }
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
    gap: 8px;
    font-size: 12.5px;
    padding: 8px 0;
    border-bottom: 1px dashed var(--border);
  }
  .hist-item:last-child { border-bottom: none; }
  @media (max-width: 520px) {
    .kpi-grid { grid-template-columns: repeat(3, 1fr); gap: 6px; }
    .kpi { padding: 8px; }
    .kpi-v { font-size: 16px; }
    .container { padding: 12px 10px 72px; }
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
    <div class="card">
      <div class="card-title">
        <span>学习者与词汇标定</span>
        <button id="btn-toggle-quiz" class="btn btn-sm">30 秒 10 词速测</button>
      </div>
      <div class="profile-row">
        <select id="sel-profile" aria-label="切换学习者档案" style="flex:1;min-width:140px"></select>
        <button id="btn-new-profile" class="btn btn-sm">+ 新建档案</button>
      </div>
      <div class="preset-grid" id="preset-grid"></div>
      <div class="slider-row">
        <span>词汇量微调</span>
        <input id="rng-vocab" type="range" min="800" max="16000" step="100" value="3500">
        <span id="lbl-vocab" class="vocab-badge">~3,500 词</span>
      </div>
      <div id="placement-box" class="placement-box">
        <div style="font-size:12.5px;color:var(--ink-soft)">不查词典，点选阅读时<strong>能秒懂大概意思</strong>的词（共 10 个，30 秒定位）：</div>
        <div id="quiz-words" class="quiz-words"></div>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
          <span id="quiz-summary" class="muted">已选 0 / 10 个</span>
          <button id="btn-apply-quiz" class="btn btn-sage btn-sm">应用估算词汇量</button>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-title">
        <span>粘贴英文原文（或 AI 改写稿）</span>
        <button id="btn-load-demo" class="btn btn-sm">载入示例</button>
      </div>
      <input id="inp-title" type="text" placeholder="可选：文章标题（用于档案卡）" style="width:100%;margin-bottom:8px">
      <textarea id="inp-text" placeholder="在这里粘贴任意英文段落、外刊文章，或从豆包 / DeepSeek / Kimi 复制回来的改写稿..."></textarea>
      <div class="btn-row">
        <button id="btn-analyze" class="btn btn-primary" style="flex:1">体检并仿生阅读</button>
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
          <div class="kpi-k">FK 年级</div>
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
      <div class="btn-row">
        <button id="btn-copy-ai" class="btn btn-primary" style="flex:1">复制精准改写指令（给豆包 / DeepSeek / Kimi）</button>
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
        <span>轻点任意单词可标熟 / 标卡壳</span>
      </div>
      <article id="reader-body" class="reader-article">
        <p class="muted">先在「1. 体检与输入」粘贴英文并点击「体检并仿生阅读」。</p>
      </article>
    </div>

    <div class="card">
      <div class="card-title"><span>读后收尾（不剧透，读完再记）</span></div>
      <textarea id="inp-takeaway" placeholder="可选：用 1 句中文或英文记下这篇文章最打动你的收获（会印在档案卡 PNG 上）" style="min-height:76px"></textarea>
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
      <div id="card-preview-wrap">
        <div class="muted" style="margin:8px 0">手机 / 微信内如未自动下载，请<strong>长按下方图片保存到相册</strong>：</div>
        <img id="card-preview-img" alt="莫兰迪阅读档案卡预览">
      </div>
    </div>

    <div class="card">
      <div class="card-title"><span>高频待复现卡壳词</span><span class="muted">下次改写指令会自动带上</span></div>
      <div id="p-stumbled" class="pill-wrap"><span class="muted">暂无</span></div>
    </div>

    <div class="card">
      <div class="card-title"><span>最近阅读记录</span></div>
      <div id="p-history"><span class="muted">还没有完成记录</span></div>
    </div>
  </section>
</main>

<div id="word-bar" role="dialog" aria-live="polite">
  <div>
    <div id="wb-word" class="wb-word"></div>
    <div id="wb-meta" class="wb-meta"></div>
  </div>
  <div style="display:flex;gap:6px">
    <button id="wb-known" class="btn btn-sage btn-sm">已熟</button>
    <button id="wb-stumble" class="btn btn-primary btn-sm">卡壳</button>
    <button id="wb-close" class="btn btn-sm">关</button>
  </div>
</div>

<script>
const WORDLIST_GZ_B64 = "__WORDLIST_B64__";

const VOCAB_ANCHORS = [
  [500, 5.05], [800, 4.85], [1800, 4.35], [3500, 3.95], [4500, 3.76],
  [6000, 3.55], [6500, 3.50], [10000, 3.15], [16000, 2.75], [25000, 2.40]
];
const PRESETS = [
  { label: "中考 / A2", vocab: 1800 },
  { label: "高考 / B1", vocab: 3500 },
  { label: "四级", vocab: 4500 },
  { label: "六级 / 雅思6.5", vocab: 6500 },
  { label: "托福 / C1", vocab: 10000 },
  { label: "GRE / C2", vocab: 16000 }
];
const QUIZ_WORDS = [
  ["improve", 4.79], ["ordinary", 4.42], ["reliable", 4.29], ["subtle", 4.08], ["reluctant", 3.81],
  ["coherent", 3.63], ["pragmatic", 3.49], ["meticulous", 3.24], ["ephemeral", 2.99], ["pernicious", 2.87]
];
const QUIZ_TO_VOCAB = [800, 800, 1800, 1800, 3500, 4500, 6500, 6500, 10000, 16000, 16000];
const COMMON_CONTRACTIONS = new Set([
  "don't","doesn't","didn't","won't","wouldn't","can't","couldn't","shouldn't","isn't","aren't",
  "wasn't","weren't","hasn't","haven't","hadn't","shan't","ain't","mustn't","needn't",
  "i'm","i've","i'll","i'd","you're","you've","you'll","you'd","he's","he'll","he'd",
  "she's","she'll","she'd","it's","it'll","we're","we've","we'll","we'd","they're",
  "they've","they'll","they'd","that's","there's","here's","what's","who's","where's","when's","let's"
]);
const IRREGULAR = {
  went:"go",gone:"go",did:"do",done:"do",was:"be",were:"be",been:"be",had:"have",
  thought:"think",bought:"buy",taught:"teach",caught:"catch",brought:"bring",fought:"fight",
  sought:"seek",kept:"keep",slept:"sleep",felt:"feel",meant:"mean",dealt:"deal",built:"build",
  sent:"send",spent:"spend",lent:"lend",bent:"bend",held:"hold",told:"tell",sold:"sell",
  found:"find",bound:"bind",wound:"wind",stood:"stand",understood:"understand",heard:"hear",
  made:"make",paid:"pay",said:"say",laid:"lay",ran:"run",came:"come",became:"become",
  began:"begin",begun:"begin",drank:"drink",drunk:"drink",sang:"sing",sung:"sing",
  wrote:"write",written:"write",drove:"drive",driven:"drive",spoke:"speak",spoken:"speak",
  broke:"break",broken:"break",chose:"choose",chosen:"choose",ate:"eat",eaten:"eat",
  fell:"fall",fallen:"fall",gave:"give",given:"give",took:"take",taken:"take",
  saw:"see",seen:"see",knew:"know",known:"know",grew:"grow",grown:"grow",
  threw:"throw",thrown:"throw",drew:"draw",drawn:"draw",better:"good",best:"good",
  worse:"bad",worst:"bad",children:"child",men:"man",women:"woman",people:"person",
  feet:"foot",teeth:"tooth",mice:"mouse",lives:"life",leaves:"leaf",analyses:"analysis",
  crises:"crisis",phenomena:"phenomenon",criteria:"criterion",data:"datum"
};
const DEMO_TITLE = "Why Interest Alone Is Not Enough";
const DEMO_TEXT = `Contemporary pedagogical discourse routinely conflates mere emotional engagement with genuine linguistic acquisition, overlooking the rigorous calibration required to sustain cognitive momentum.

When learners confront recalcitrant passages saturated with arcane terminology and convoluted clauses, their finite working memory becomes inundated before synthesis can occur. Rather than inferring unfamiliar expressions organically from context, they oscillate between fragmented lines and dictionaries.

Research suggests a sweet spot where 95 to 98 percent of running words are familiar. Inside that corridor, unfamiliar chunks settle naturally without breaking reading flow.`;

const STORE_KEY = "ci_offline_webapp_v1";
const freqMap = new Map();
let lastDiag = null;
let lastWordTier = new Map();
let activeWord = "";

const defaultProfile = (id, name, vocab = 3500) => ({
  id, name, vocab_size: vocab, known_words: [], stumbled_words: {}, reading_history: []
});
const store = (() => {
  try {
    const s = JSON.parse(localStorage.getItem(STORE_KEY) || "null");
    if (s && s.profiles && Object.keys(s.profiles).length) return s;
  } catch {}
  return {
    active_id: "self",
    prefs: { bionic: true, fixation: 0.4, saccade: 1, theme: "paper", font: "serif", size: 18, highlight: true },
    profiles: { self: defaultProfile("self", "我（自学）", 3500) }
  };
})();
const saveStore = () => { try { localStorage.setItem(STORE_KEY, JSON.stringify(store)); } catch {} };
const curProf = () => store.profiles[store.active_id] || Object.values(store.profiles)[0];

function toast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.remove("show"), 2000);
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
  if (v < 1300) return "A1";
  if (v < 2600) return "A2";
  if (v < 4200) return "B1";
  if (v < 8000) return "B2";
  if (v < 13000) return "C1";
  return "C2";
}

function ukToUs(w) {
  const out = [];
  const rules = [["isation","ization"],["ised","ized"],["ising","izing"],["ises","izes"],["ise","ize"],["yse","yze"],["our","or"],["ours","ors"],["oured","ored"],["ouring","oring"],["ogue","og"]];
  for (const [s, d] of rules) if (w.endsWith(s) && w.length > s.length + 2) out.push(w.slice(0, -s.length) + d);
  if (w.endsWith("re") && w.length > 4) out.push(w.slice(0, -2) + "er");
  return out;
}
function candLemmas(w) {
  const c = [w];
  if (IRREGULAR[w]) c.push(IRREGULAR[w]);
  if (w.endsWith("ies") && w.length > 4) c.push(w.slice(0, -3) + "y");
  if (w.endsWith("ied") && w.length > 4) c.push(w.slice(0, -3) + "y");
  if (w.endsWith("ves") && w.length > 4) c.push(w.slice(0, -3) + "f", w.slice(0, -3) + "fe");
  if (w.endsWith("es") && w.length > 3) c.push(w.slice(0, -2), w.slice(0, -1));
  if (w.endsWith("s") && !w.endsWith("ss") && w.length > 3) c.push(w.slice(0, -1));
  if (w.endsWith("ed") && w.length > 3) {
    const b = w.slice(0, -2); c.push(b, w.slice(0, -1));
    if (b.length >= 3 && b[b.length - 1] === b[b.length - 2]) c.push(b.slice(0, -1));
  }
  if (w.endsWith("ing") && w.length > 4) {
    const b = w.slice(0, -3); c.push(b, b + "e");
    if (b.length >= 3 && b[b.length - 1] === b[b.length - 2]) c.push(b.slice(0, -1));
  }
  if (w.endsWith("ier") && w.length > 4) c.push(w.slice(0, -3) + "y");
  if (w.endsWith("er") && w.length > 4) { const b = w.slice(0, -2); c.push(b, w.slice(0, -1)); }
  if (w.endsWith("ly") && w.length > 4) c.push(w.slice(0, -2), w.slice(0, -2) + "e");
  const out = new Set();
  for (const x of c) { out.add(x); for (const u of ukToUs(x)) out.add(u); }
  return [...out];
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
  if (w.length <= 3) return 1;
  let c = (w.match(/[aeiouy]+/g) || []).length;
  if (w.endsWith("e") && !(w.endsWith("le") && w.length > 2 && !/[aeiouy]/.test(w[w.length - 3]))) c--;
  else if (w.endsWith("ed") && w.length > 3 && !/[td]/.test(w[w.length - 3])) c--;
  else if (w.endsWith("es") && w.length > 3 && !/(?:ss|sh|ch|x|z|c|g|s|a|e|i|o|u|y)es$/.test(w)) c--;
  return Math.max(1, c);
}

function analyzeText(raw) {
  const prof = curProf();
  const vocab = clampVocab(prof.vocab_size);
  const cutoff = vocabToZipf(vocab);
  const i1Floor = cutoff - 0.50;
  const knownSet = new Set((prof.known_words || []).map(x => x.toLowerCase()));
  const stMap = prof.stumbled_words || {};

  const clean = raw.replace(/```[\s\S]*?```/g, " ").replace(/`[^`]*`/g, " ")
    .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1").replace(/https?:\/\/\S+/g, " ");
  const sents = clean.replace(/(\d)\.(\d)/g, "$1<D>$2").split(/(?<=[.!?])\s+|\n{2,}/)
    .map(s => s.replace(/<D>/g, ".").trim()).filter(s => /[A-Za-z]/.test(s));

  let wc = 0, syl = 0, ev = 0, kn = 0;
  const i1 = new Map(), i2 = new Map(), rec = new Map();
  const tierMap = new Map();

  for (const sent of sents) {
    const matches = [...sent.matchAll(/[A-Za-z]+(?:['’-][A-Za-z]+)*/g)];
    matches.forEach((m, idx) => {
      const tok = m[0];
      const norm = tok.toLowerCase().replace(/’/g, "'");
      wc++; syl += countSyllables(norm);
      if (stMap[norm]) { rec.set(norm, (rec.get(norm) || 0) + 1); tierMap.set(norm, "rec"); }
      if (knownSet.has(norm) || candLemmas(norm).some(c => knownSet.has(c))) {
        ev++; kn++; tierMap.set(norm, "known"); return;
      }
      const z = lookupZipf(norm);
      const isMidCap = idx > 0 && tok[0] === tok[0].toUpperCase() && tok !== tok.toUpperCase() && z < cutoff;
      if (isMidCap) return;
      ev++;
      if (z >= cutoff) kn++;
      else if (z >= i1Floor) { i1.set(norm, (i1.get(norm) || 0) + 1); if (!tierMap.has(norm)) tierMap.set(norm, "i1"); }
      else { i2.set(norm, (i2.get(norm) || 0) + 1); if (!tierMap.has(norm)) tierMap.set(norm, "i2"); }
    });
  }
  const sc = Math.max(1, sents.length);
  const asl = wc ? wc / sc : 0, asw = wc ? syl / wc : 0;
  const fre = wc ? 206.835 - 1.015 * asl - 84.6 * asw : 0;
  const fk = wc ? 0.39 * asl + 11.8 * asw - 15.59 : 0;
  const cov = ev ? (kn / ev) * 100 : 100;
  let verdict = "sweet_spot", note = "落在 95%–98.4% 理想 i+1 甜点区！可以直接开读。";
  if (cov >= 98.5) { verdict = "too_easy"; note = "覆盖率高于 98.5%（偏简单），适合泛读加速或点击「+500 词」上调。"; }
  else if (cov >= 90.0 && cov < 95.0) { verdict = "stretch"; note = "处于 90%–94.9% 挑战区，可直接硬啃或复制指令给豆包/DeepSeek 轻度降维。"; }
  else if (cov < 90.0) { verdict = "too_hard"; note = "低于 90%（过难），建议点下方「复制精准改写指令」丢给豆包/DeepSeek/Kimi 改写到 i+1，再粘回来验证。"; }

  const sortMap = mp => [...mp.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).map(([w, c]) => ({ word: w, count: c }));
  lastWordTier = tierMap;
  return {
    title: document.getElementById("inp-title").value.trim() || "English Reading",
    raw, vocab, level: vocabToCefr(vocab), cutoff, word_count: wc, sentence_count: sents.length,
    fre: Math.round(fre * 10) / 10, fk: Math.round(fk * 10) / 10,
    coverage: Math.round(cov * 100) / 100, verdict, note,
    i1: sortMap(i1), i2: sortMap(i2), recycled: sortMap(rec)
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
  return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
}
function renderReader(raw) {
  const box = document.getElementById("reader-body");
  const p = store.prefs;
  document.body.classList.toggle("bionic-off", !p.bionic);
  const blocks = raw.split(/\n{2,}/).map(s => s.trim()).filter(Boolean);
  if (!blocks.length) {
    box.innerHTML = '<p class="muted">先在「1. 体检与输入」粘贴英文并点击「体检并仿生阅读」。</p>';
    return;
  }
  const stMap = curProf().stumbled_words || {};
  const knSet = new Set((curProf().known_words || []).map(x => x.toLowerCase()));
  box.innerHTML = blocks.map(blk => {
    const isH = blk.startsWith("## ");
    const txt = isH ? blk.slice(3) : blk;
    let wi = 0, out = "", pos = 0;
    const re = /[A-Za-z]+(?:['’-][A-Za-z]+)*/g;
    let m;
    while ((m = re.exec(txt)) !== null) {
      out += escHtml(txt.slice(pos, m.index));
      const tok = m[0], norm = tok.toLowerCase().replace(/’/g, "'");
      const apply = p.bionic && (wi % p.saccade === 0);
      wi++;
      const cls = ["bw"];
      if (knSet.has(norm)) cls.push("is-known");
      else if (stMap[norm]) cls.push("is-stumbled");
      else if (p.highlight) {
        const t = lastWordTier.get(norm);
        if (t === "rec") cls.push("hl-rec");
        else if (t === "i2") cls.push("hl-i2");
        else if (t === "i1") cls.push("hl-i1");
      }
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
    return isH ? `<h2>${out}</h2>` : `<p>${out}</p>`;
  }).join("");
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
  document.getElementById("d-fk").textContent = d.fk;
  document.getElementById("d-fre").textContent = `FRE ${d.fre}`;
  document.getElementById("d-unk").textContent = (d.i1.length + d.i2.length) + " 个";
  document.getElementById("d-rec").textContent = `复现 ${d.recycled.length} · 难词 ${d.i2.length}`;
  document.getElementById("d-marker").style.left = Math.max(0, Math.min(100, (d.coverage - 80) / 20 * 100)) + "%";
  const noteEl = document.getElementById("d-note");
  noteEl.textContent = d.note;
  noteEl.className = "verdict-note" + (d.verdict === "sweet_spot" ? " sweet" : "");

  const wrap = document.getElementById("d-words-wrap");
  const mk = (lbl, list, cls) => list.length
    ? `<div class="pill-group-label">${lbl}（点击标熟）</div><div class="pill-wrap">${list.slice(0, 18).map(x => `<span class="word-pill ${cls}" data-mark="${escHtml(x.word)}">${escHtml(x.word)}${x.count > 1 ? " ×"+x.count : ""}</span>`).join("")}</div>` : "";
  wrap.innerHTML = mk("历史卡壳复现", d.recycled, "rec") + mk("i+2+ 超纲难词（建议替换）", d.i2, "i2") + mk("i+1 目标新词", d.i1, "i1");
}

function renderProfileUI() {
  const sel = document.getElementById("sel-profile");
  sel.innerHTML = Object.values(store.profiles).map(p => `<option value="${escHtml(p.id)}" ${p.id === store.active_id ? "selected" : ""}>${escHtml(p.name)}（${vocabToCefr(p.vocab_size)} · ~${p.vocab_size}词）</option>`).join("");
  const p = curProf();
  document.getElementById("rng-vocab").value = p.vocab_size;
  document.getElementById("lbl-vocab").textContent = `~${p.vocab_size.toLocaleString()} 词`;
  document.querySelectorAll(".preset-btn").forEach(b => b.classList.toggle("active", Number(b.dataset.vocab) === p.vocab_size));

  const hist = p.reading_history || [];
  const totalWords = hist.reduce((s, h) => s + (h.word_count || 0), 0);
  const covs = hist.map(h => h.coverage).filter(x => x != null);
  const avgCov = covs.length ? (covs.reduce((a, b) => a + b, 0) / covs.length).toFixed(1) + "%" : "—";
  const stEntries = Object.entries(p.stumbled_words || {}).sort((a, b) => b[1].count - a[1].count);

  document.getElementById("p-name-title").textContent = p.name;
  document.getElementById("p-level-pill").textContent = `${vocabToCefr(p.vocab_size)} · ~${p.vocab_size.toLocaleString()} 词`;
  document.getElementById("p-reads").textContent = `${hist.length} 篇`;
  document.getElementById("p-words").textContent = `${totalWords.toLocaleString()} 词`;
  document.getElementById("p-avgcov").textContent = avgCov;
  document.getElementById("p-vocab").textContent = `~${p.vocab_size.toLocaleString()}`;
  document.getElementById("p-counts").textContent = `熟 ${(p.known_words || []).length} · 卡 ${stEntries.length}`;

  document.getElementById("p-stumbled").innerHTML = stEntries.length
    ? stEntries.slice(0, 20).map(([w, m]) => `<span class="word-pill i2" data-mark="${escHtml(w)}">${escHtml(w)} ×${m.count}</span>`).join("")
    : '<span class="muted">暂无</span>';
  document.getElementById("p-history").innerHTML = hist.length
    ? [...hist].reverse().slice(0, 10).map(h => `<div class="hist-item"><span>${escHtml(h.title)}</span><span class="muted">${h.word_count}词 · ${h.coverage}% · ${h.date}</span></div>`).join("")
    : '<span class="muted">还没有完成记录</span>';
}

function buildAIPrompt() {
  if (!lastDiag) return "";
  const p = curProf();
  const hard = lastDiag.i2.slice(0, 20).map(x => x.word).join(", ") || "（较少）";
  const rec = Object.keys(p.stumbled_words || {}).slice(0, 6).join(", ");
  return [
    `请帮我把下面这段英文改写到适合我的「可理解输入 i+1」甜点区（目标：已知词覆盖率 95%–98.4%）：`,
    `- 我的水平：${lastDiag.level}（估算阅读词汇量约 ${lastDiag.vocab} 词）`,
    `- 实测原文当前覆盖率：${lastDiag.coverage.toFixed(1)}%（偏难）`,
    `- 请优先替换/简化这些超纲词：${hard}`,
    rec ? `- 如果语境自然，请保留或复现我的历史卡壳词：${rec}` : "",
    `- 要求：绝不幼态化，保留全部核心观点和细节；拆解过长从句；每 100 词里超出我水平的生词严格 ≤ 4 个；只输出纯英文改写正文（分成 2–4 句/短段，方便我粘回工具做 0 秒校验）。`,
    "",
    lastDiag.raw
  ].filter(Boolean).join("\n");
}

function generateCardPNG() {
  const p = curProf();
  const hist = p.reading_history || [];
  const totalWords = hist.reduce((s, h) => s + (h.word_count || 0), 0);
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
  const wrap = (t, mw, ml) => {
    const ls = []; let cur = "";
    for (const ch of String(t || "")) {
      if (ctx.measureText(cur + ch).width > mw && cur) { ls.push(cur); cur = ch === " " ? "" : ch; if (ls.length >= ml) break; }
      else cur += ch;
    }
    if (cur && ls.length < ml) ls.push(cur);
    return ls;
  };
  const pills = (lbl, items, y0, bg, fg, dot) => {
    if (!items.length) return y0;
    ctx.font = '600 22px -apple-system, "PingFang SC", sans-serif';
    ctx.fillStyle = "#8A8A86"; ctx.fillText(lbl, 96, y0 + 28);
    let x = 260, y = y0;
    ctx.font = '500 24px -apple-system, "PingFang SC", sans-serif';
    for (const raw of items) {
      const tw = ctx.measureText(raw).width, pw = tw + 42;
      if (x + pw > W - 96 && x > 260) { x = 260; y += 54; }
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
    ["累计阅读", `${hist.length} 篇`, `${totalWords.toLocaleString()} 词`],
    ["本次覆盖率", `${cov.toFixed(1)}%`, (cov >= 95 && cov <= 98.4) ? "i+1 甜点区" : "持续阅读"],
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
  wrap(title, W - 268, 2).forEach((l, i) => ctx.fillText(l, 132, 678 + i * 38));
  ctx.fillStyle = "#5C5E62"; ctx.font = '400 24px -apple-system, "PingFang SC", sans-serif';
  wrap(takeaway, W - 268, 3).forEach((l, i) => ctx.fillText(l, 132, 764 + i * 34));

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
    const e = st[w] || { count: 0, last_seen: today };
    e.count += 1; e.last_seen = today; st[w] = e;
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

async function loadWordlist() {
  const pill = document.getElementById("db-status");
  try {
    const bin = atob(WORDLIST_GZ_B64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    if (!("DecompressionStream" in window)) throw new Error("no DecompressionStream");
    const ds = new DecompressionStream("gzip");
    const text = await new Response(new Blob([bytes]).stream().pipeThrough(ds)).text();
    for (const line of text.split("\n")) {
      const idx = line.indexOf("\t");
      if (idx > 0) freqMap.set(line.slice(0, idx), parseFloat(line.slice(idx + 1)));
    }
    pill.textContent = `离线词库已就绪 · ${freqMap.size.toLocaleString()} 词`;
  } catch (e) {
    pill.textContent = "词库解压失败（请用现代浏览器打开）";
    pill.style.background = "var(--rose-bg)";
    pill.style.color = "var(--rose)";
    console.error(e);
  }
  if (location.hash === "#demo") {
    document.getElementById("inp-title").value = DEMO_TITLE;
    document.getElementById("inp-text").value = DEMO_TEXT;
    lastDiag = analyzeText(DEMO_TEXT);
    renderDiag(lastDiag);
    renderReader(lastDiag.raw);
  }
}

function initUI() {
  // Presets & Quiz
  document.getElementById("preset-grid").innerHTML = PRESETS.map(x => `<button class="preset-btn" data-vocab="${x.vocab}">${x.label}</button>`).join("");
  document.getElementById("preset-grid").onclick = e => {
    const b = e.target.closest(".preset-btn"); if (!b) return;
    curProf().vocab_size = Number(b.dataset.vocab); saveStore(); renderProfileUI();
    if (document.getElementById("inp-text").value.trim()) { lastDiag = analyzeText(document.getElementById("inp-text").value); renderDiag(lastDiag); renderReader(lastDiag.raw); }
  };
  document.getElementById("quiz-words").innerHTML = QUIZ_WORDS.map(([w]) => `<button class="quiz-pill" data-qw="${w}">${w}</button>`).join("");
  document.getElementById("quiz-words").onclick = e => {
    const b = e.target.closest(".quiz-pill"); if (!b) return;
    b.classList.toggle("on");
    const n = document.querySelectorAll(".quiz-pill.on").length;
    document.getElementById("quiz-summary").textContent = `已选 ${n} / 10 个 → 估算 ~${QUIZ_TO_VOCAB[n].toLocaleString()} 词 (${vocabToCefr(QUIZ_TO_VOCAB[n])})`;
  };
  document.getElementById("btn-toggle-quiz").onclick = () => document.getElementById("placement-box").classList.toggle("open");
  document.getElementById("btn-apply-quiz").onclick = () => {
    const n = document.querySelectorAll(".quiz-pill.on").length;
    curProf().vocab_size = QUIZ_TO_VOCAB[n]; saveStore(); renderProfileUI();
    document.getElementById("placement-box").classList.remove("open");
    toast(`已设为 ~${curProf().vocab_size.toLocaleString()} 词 (${vocabToCefr(curProf().vocab_size)})`);
  };
  document.getElementById("rng-vocab").oninput = e => {
    curProf().vocab_size = Number(e.target.value); saveStore();
    document.getElementById("lbl-vocab").textContent = `~${curProf().vocab_size.toLocaleString()} 词`;
  };
  document.getElementById("rng-vocab").onchange = () => { renderProfileUI(); if (lastDiag) { lastDiag = analyzeText(document.getElementById("inp-text").value); renderDiag(lastDiag); renderReader(lastDiag.raw); } };

  // Profiles
  document.getElementById("sel-profile").onchange = e => { store.active_id = e.target.value; saveStore(); renderProfileUI(); if (lastDiag) { lastDiag = analyzeText(document.getElementById("inp-text").value); renderDiag(lastDiag); renderReader(lastDiag.raw); } };
  document.getElementById("btn-new-profile").onclick = () => {
    const name = prompt("新学习者名称（如：学生A / 初三妹妹）：");
    if (!name || !name.trim()) return;
    const id = "p_" + Date.now().toString(36);
    store.profiles[id] = defaultProfile(id, name.trim(), curProf().vocab_size);
    store.active_id = id; saveStore(); renderProfileUI(); toast(`已新建档案：${name.trim()}`);
  };

  // Tabs
  document.querySelectorAll(".tab-btn").forEach(b => b.onclick = () => switchTab(b.dataset.tab));

  // Input / Analyze
  document.getElementById("btn-load-demo").onclick = () => {
    document.getElementById("inp-title").value = DEMO_TITLE;
    document.getElementById("inp-text").value = DEMO_TEXT;
    lastDiag = analyzeText(DEMO_TEXT); renderDiag(lastDiag); renderReader(lastDiag.raw);
    toast("已载入示例并完成体检");
  };
  document.getElementById("btn-clear-text").onclick = () => { document.getElementById("inp-text").value = ""; document.getElementById("inp-title").value = ""; document.getElementById("diag-card").style.display = "none"; lastDiag = null; };
  document.getElementById("btn-analyze").onclick = () => {
    const txt = document.getElementById("inp-text").value.trim();
    if (!txt) return toast("请先粘贴英文文本");
    lastDiag = analyzeText(txt); renderDiag(lastDiag); renderReader(lastDiag.raw);
    toast(`覆盖率 ${lastDiag.coverage.toFixed(1)}% · ${lastDiag.word_count} 词`);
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

  // Tap word in reader
  document.getElementById("reader-body").onclick = e => {
    const bw = e.target.closest(".bw"); if (!bw) return;
    activeWord = bw.dataset.w;
    const z = lookupZipf(activeWord);
    document.getElementById("wb-word").textContent = activeWord;
    document.getElementById("wb-meta").textContent = z ? `Zipf ${z.toFixed(2)} · 当前标定线 ${vocabToZipf(curProf().vocab_size).toFixed(2)}` : "词表外低频/专有名词";
    document.getElementById("word-bar").classList.add("open");
  };
  document.getElementById("wb-known").onclick = () => { if (activeWord) markWord(activeWord, "known"); document.getElementById("word-bar").classList.remove("open"); };
  document.getElementById("wb-stumble").onclick = () => { if (activeWord) markWord(activeWord, "stumbled"); document.getElementById("word-bar").classList.remove("open"); };
  document.getElementById("wb-close").onclick = () => document.getElementById("word-bar").classList.remove("open");

  // Finish reading + adjust vocab
  document.getElementById("btn-finish-read").onclick = () => {
    if (!lastDiag) return toast("先体检一篇文章");
    const pf = curProf();
    pf.reading_history.push({ date: new Date().toISOString().slice(0, 10), title: lastDiag.title, word_count: lastDiag.word_count, coverage: lastDiag.coverage });
    saveStore(); renderProfileUI(); switchTab("profile"); generateCardPNG();
  };
  document.getElementById("btn-adjust-down").onclick = () => { curProf().vocab_size = clampVocab(curProf().vocab_size - 500); saveStore(); renderProfileUI(); if (lastDiag) { lastDiag = analyzeText(lastDiag.raw); renderDiag(lastDiag); renderReader(lastDiag.raw); } toast(`已下调至 ~${curProf().vocab_size} 词`); };
  document.getElementById("btn-adjust-up").onclick = () => { curProf().vocab_size = clampVocab(curProf().vocab_size + 500); saveStore(); renderProfileUI(); if (lastDiag) { lastDiag = analyzeText(lastDiag.raw); renderDiag(lastDiag); renderReader(lastDiag.raw); } toast(`已上调至 ~${curProf().vocab_size} 词`); };

  // Profile actions
  document.getElementById("btn-dl-card").onclick = generateCardPNG;
  document.getElementById("btn-copy-card-txt").onclick = async () => {
    const pf = curProf();
    const tw = (pf.reading_history || []).reduce((s, h) => s + (h.word_count || 0), 0);
    const st = Object.entries(pf.stumbled_words || {}).map(([w, m]) => `${w}(${m.count})`).join(", ") || "无";
    const txt = `【我的阅读档案卡】\n等级：${vocabToCefr(pf.vocab_size)}\n估算词汇量：约 ${pf.vocab_size} 词\n累计阅读：${pf.reading_history.length} 篇 / ${tw} 词\n历史卡壳词（高频优先复现）：${st}\n已标熟：${(pf.known_words || []).slice(-10).join(", ") || "无"}`;
    try { await navigator.clipboard.writeText(txt); toast("已复制文本档案卡"); } catch { prompt("复制档案卡：", txt); }
  };
  document.getElementById("btn-export-anki").onclick = () => {
    const pf = curProf();
    const rows = [["Word", "StumbleCount", "LastSeen"]];
    for (const [w, m] of Object.entries(pf.stumbled_words || {})) rows.push([w, m.count, m.last_seen || ""]);
    const csv = rows.map(r => r.map(x => `"${String(x).replace(/"/g, '""')}"`).join(",")).join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `anki-${pf.id}.csv`; a.click();
    toast(`已导出 ${rows.length - 1} 个卡壳词 CSV`);
  };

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
    gz_bytes = gzip.compress(WORDLIST_PATH.read_bytes(), compresslevel=9, mtime=0)
    b64 = base64.b64encode(gz_bytes).decode("ascii")
    html = HTML_TEMPLATE.replace("__WORDLIST_B64__", b64)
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
