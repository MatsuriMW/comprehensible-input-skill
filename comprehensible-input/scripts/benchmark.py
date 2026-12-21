#!/usr/bin/env python3
"""Reproducible quantitative benchmark suite for comprehensible-input skill.

Suites:
  1. Analyzer calibration: monotonicity across A1-C2, Spearman rank correlation, adversarial token checks.
  2. Renderer fidelity: bionic exact-match %, text preservation %, exclusion safety %, latency & markup overhead.
  3. Head-to-head eval (optional): compares saved Agent vs Web Prompt runs in evals/runs/.
"""

import argparse
import json
import math
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
EVALS_DIR = SKILL_ROOT / "evals"
sys.path.insert(0, str(SCRIPT_DIR))

import analyze  # noqa: E402
import render  # noqa: E402

LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]
SWEET_LOW = 95.0
SWEET_HIGH = 98.5
SWEET_CENTER = 96.75


def _rank(values: List[float]) -> List[float]:
    n = len(values)
    indexed = sorted(enumerate(values), key=lambda x: x[1])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and indexed[j + 1][1] == indexed[i][1]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[indexed[k][0]] = avg_rank
        i = j + 1
    return ranks


def spearman_rho(xs: List[float], ys: List[float]) -> float:
    if len(xs) != len(ys) or len(xs) < 2:
        return 0.0
    rx = _rank(xs)
    ry = _rank(ys)
    mx = sum(rx) / len(rx)
    my = sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    dx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    dy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return round(num / (dx * dy), 4) if dx and dy else 0.0


def run_analyzer_benchmark() -> Dict[str, Any]:
    corpus = json.loads((EVALS_DIR / "corpus_levels.json").read_text(encoding="utf-8"))
    freq = analyze.load_freq_map()
    passages = corpus["passages"]

    monotonic_pass = 0
    tier_ranks: List[float] = []
    unk_b1: List[float] = []
    unk_b2: List[float] = []
    matrix: Dict[str, Dict[str, List[float]]] = {t: {lv: [] for lv in LEVELS} for t in LEVELS}
    per_passage = []

    for p in passages:
        tier = p["tier"]
        tier_ranks.append(float(LEVELS.index(tier) + 1))
        covs = []
        row = {"id": p["id"], "tier": tier, "coverage": {}}
        for lv in LEVELS:
            res = analyze.analyze_text(p["text"], level=lv, freq_map=freq)
            cov = res["known_coverage_pct"]
            covs.append(cov)
            matrix[tier][lv].append(cov)
            row["coverage"][lv] = cov
            if lv == "B1":
                unk_b1.append(100.0 - cov)
            elif lv == "B2":
                unk_b2.append(100.0 - cov)
        is_mono = all(covs[i] <= covs[i + 1] for i in range(len(covs) - 1))
        if covs[0] < 100.0:
            is_mono = is_mono and (covs[0] < covs[-1])
        if is_mono:
            monotonic_pass += 1
        row["monotonic"] = is_mono
        per_passage.append(row)

    mean_matrix = {
        t: {lv: round(sum(vals) / len(vals), 2) for lv, vals in lv_map.items()}
        for t, lv_map in matrix.items()
    }

    adv_total = 0
    adv_pass = 0
    adv_failures = []
    passage_by_id = {p["id"]: p for p in passages}
    for case in corpus["adversarial_tokens"]:
        adv_total += 1
        ok = False
        ctype = case.get("type", "")
        if "expect_min_lemma" in case:
            z = analyze.lookup_zipf(case["word"], freq)
            target = freq.get(case["expect_min_lemma"], 0.0)
            ok = target > 0 and z >= target
        elif "expect_min_zipf" in case:
            ok = analyze.lookup_zipf(case["word"], freq) >= case["expect_min_zipf"]
        elif "expect_max_zipf" in case:
            ok = analyze.lookup_zipf(case["word"], freq) <= case["expect_max_zipf"]
        elif ctype == "proper_noun":
            res = analyze.analyze_text(case["sentence"], level=case["level"], freq_map=freq)
            ok = case["expect_excluded"] in res["proper_nouns_excluded"]
        elif ctype == "i1_non_empty":
            txt = passage_by_id[case["passage_id"]]["text"]
            res = analyze.analyze_text(txt, level=case["level"], freq_map=freq)
            ok = len(res["i_plus_1_words"]) > 0
        elif ctype == "paste_invariance":
            r_plain = analyze.analyze_text(case["plain"], level=case["level"], freq_map=freq)
            r_mark = analyze.analyze_text(case["marked"], level=case["level"], freq_map=freq)
            ok = (
                r_plain["word_count"] == r_mark["word_count"]
                and r_plain["known_coverage_pct"] == r_mark["known_coverage_pct"]
            )
        elif ctype == "no_single_letter_i2":
            res = analyze.analyze_text(case["sentence"], level=case["level"], freq_map=freq)
            ok = all(len(x["word"]) > 1 for x in res["i_plus_2_plus_words"])
        if ok:
            adv_pass += 1
        else:
            adv_failures.append(case["id"])

    diagonal_coverage = {tier: mean_matrix[tier][tier] for tier in LEVELS}

    return {
        "corpus_passages": len(passages),
        "monotonicity_pass": monotonic_pass,
        "monotonicity_rate_pct": round(monotonic_pass / len(passages) * 100.0, 2),
        "spearman_rho_at_b1": spearman_rho(tier_ranks, unk_b1),
        "spearman_rho_at_b2": spearman_rho(tier_ranks, unk_b2),
        "diagonal_coverage_by_tier": diagonal_coverage,
        "adversarial_pass": adv_pass,
        "adversarial_total": adv_total,
        "adversarial_pass_rate_pct": round(adv_pass / adv_total * 100.0, 2),
        "adversarial_failures": adv_failures,
        "mean_coverage_by_tier": mean_matrix,
        "per_passage": per_passage,
    }


def _audit_bionic_markdown(md_text: str, fixation: float = 0.4) -> Dict[str, Any]:
    """Deterministically verify **pre**fix bionic formatting on English words."""
    # Ignore URLs, inline code, emails, and Chinese lines
    cleaned = re.sub(r"`[^`]*`", " ", md_text)
    cleaned = re.sub(r"https?://\S+", " ", cleaned)
    cleaned = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", " ", cleaned)
    # Remove Unicode superscripts for checking
    cleaned_nosup = cleaned.translate(str.maketrans("", "", "⁰¹²³⁴⁵⁶⁷⁸⁹"))

    total_words = 0
    exact_words = 0
    punct_in_bold = 0
    cjk_or_num_bold = 0

    # Check every bold span for forbidden CJK/number/punctuation-at-end
    for bm in re.finditer(r"\*\*([^*]+)\*\*", cleaned_nosup):
        span = bm.group(1)
        if re.search(r"[\u4e00-\u9fff0-9]", span):
            cjk_or_num_bold += 1
        if re.search(r"[.,;:!?\"'“”’()—-]$", span):
            punct_in_bold += 1

    # Tokenize word sequences keeping ** markers attached
    pat = re.compile(r"(?:\*\*[A-Za-z]+\*\*[A-Za-z'’-]*|[A-Za-z]+(?:['’-][A-Za-z]+)*)")
    for m in pat.finditer(cleaned_nosup):
        tok = m.group(0)
        if "-" in tok:
            # Split hyphenated pieces
            for piece in tok.split("-"):
                if not piece or not re.search(r"[A-Za-z]", piece):
                    continue
                total_words += 1
                bm = re.fullmatch(r"\*\*([A-Za-z]+)\*\*([A-Za-z'’]*)", piece)
                if bm:
                    bf, br = bm.group(1), bm.group(2)
                    stem = re.split(r"['’]", bf + br, 1)[0]
                    if len(bf) == render.fixation_len(len(stem), fixation):
                        exact_words += 1
                else:
                    stem = re.split(r"['’]", piece, 1)[0]
                    if render.fixation_len(len(stem), fixation) == 0:
                        exact_words += 1
            continue
        total_words += 1
        bm = re.fullmatch(r"\*\*([A-Za-z]+)\*\*([A-Za-z'’]*)", tok)
        if bm:
            bf, br = bm.group(1), bm.group(2)
            stem = re.split(r"['’]", bf + br, 1)[0]
            if len(bf) == render.fixation_len(len(stem), fixation):
                exact_words += 1
        else:
            stem = re.split(r"['’]", tok, 1)[0]
            if render.fixation_len(len(stem), fixation) == 0:
                exact_words += 1

    acc = (exact_words / total_words * 100.0) if total_words else 100.0
    return {
        "total_words": total_words,
        "exact_words": exact_words,
        "exact_match_pct": round(acc, 2),
        "punct_in_bold": punct_in_bold,
        "cjk_or_num_bold": cjk_or_num_bold,
    }


def _build_stress_session(word_target: int = 500) -> Dict[str, Any]:
    base_paras = [
        "Real language growth relies on compelling stories that stay well-calibrated just slightly above your current comfort zone.",
        "When reading feels natural, you don't stop every second line; unfamiliar chunks settle in through context, even when a word seems ubiquitous in modern essays.",
        "Notes: 保留中文说明、数字 2026、邮箱 learner@example.com、链接 https://example.com/guide 以及行内代码 `analyze_text()` 不应被加粗。",
    ]
    paras: List[str] = []
    wc = 0
    while wc < word_target:
        p = base_paras[len(paras) % len(base_paras)]
        paras.append(p)
        wc += len(re.findall(r"[A-Za-z]+", p))
    return {
        "title": f"Benchmark Stress {word_target}w",
        "date": "2026-12-21",
        "learner": {"profile_id": "bench", "name": "Bench", "level": "B2"},
        "mode": "scaffold",
        "diagnosis": {"word_count": wc, "known_coverage_pct": 96.5, "fk_grade": 8.8, "fre": 60.2},
        "paragraphs": paras,
        "glosses": [
            {
                "term": "well-calibrated",
                "forms": ["well-calibrated"],
                "pos": "adj.",
                "en_gloss": "adjusted to the right level",
                "zh_gloss": "校准得当的",
            },
            {
                "term": "ubiquitous",
                "forms": ["ubiquitous"],
                "pos": "adj.",
                "en_gloss": "seeming to be everywhere",
                "zh_gloss": "无处不在的",
            },
        ],
        "reflection": ["Write one sentence summarizing the passage."],
    }


def run_renderer_benchmark() -> Dict[str, Any]:
    sess_500 = _build_stress_session(500)
    plain_body = "\n\n".join(sess_500["paragraphs"])
    iters = 5

    def _bench(fn):
        t0 = time.perf_counter()
        out = ""
        for _ in range(iters):
            out = fn()
        ms = (time.perf_counter() - t0) * 1000.0 / iters
        return out, round(ms, 2)

    chat_out, chat_ms = _bench(lambda: render.render_chat(sess_500, 0.4, 1, True))
    obs_out, obs_ms = _bench(lambda: render.render_obsidian(sess_500, 0.4, 1, True))
    html_out, html_ms = _bench(lambda: render.render_html(sess_500, 0.4, 1, True))

    # Extract rendered body paragraphs from chat_out (between blank line after blockquote and ---)
    body_section = chat_out.split("\n\n", 1)[1].split("\n---", 1)[0]
    audit = _audit_bionic_markdown(body_section, fixation=0.4)

    # Check exact text preservation after stripping ** and superscripts
    stripped = re.sub(r"\*\*", "", body_section).translate(str.maketrans("", "", "⁰¹²³⁴⁵⁶⁷⁸⁹")).strip()
    preserved = stripped == plain_body.strip()

    # Exclusion checks across body
    excl_ok = (
        "`analyze_text()`" in chat_out
        and "https://example.com/guide" in chat_out
        and "learner@example.com" in chat_out
        and "2026" in chat_out
        and "保留中文说明" in chat_out
        and "==" not in obs_out
        and audit["cjk_or_num_bold"] == 0
        and audit["punct_in_bold"] == 0
    )

    # Markup overhead (characters & rough token count: split on word/symbol boundaries)
    bionic_chars = len(body_section.strip())
    plain_chars = len(plain_body.strip())
    char_overhead_pct = round((bionic_chars - plain_chars) / plain_chars * 100.0, 2)
    bionic_words_marked = body_section.count("**") // 2
    est_extra_tokens_per_500w = bionic_words_marked * 2  # ~2 tokens per **prefix** split in BPE tokenizers

    return {
        "stress_word_count": sess_500["diagnosis"]["word_count"],
        "fixation_exact_match_pct": audit["exact_match_pct"],
        "text_preservation_pct": 100.0 if preserved else 0.0,
        "exclusion_safety_pct": 100.0 if excl_ok else 0.0,
        "obsidian_zero_cloze_collision": "==" not in obs_out,
        "latency_ms": {"chat": chat_ms, "obsidian": obs_ms, "html": html_ms},
        "char_overhead_pct": char_overhead_pct,
        "est_extra_bpe_tokens_if_llm_hand_bolds_500w": est_extra_tokens_per_500w,
        "html_bytes": len(html_out.encode("utf-8")),
    }


def _score_rubric(raw: str, is_web: bool) -> Tuple[int, int]:
    checks = [
        bool(re.search(r"¹|1\.", raw)),  # numbered gloss
        bool(re.search(r"中文", raw)),  # Chinese fallback
        bool(re.search(r"搭配|colloc|\[中文|〔中文", raw)),  # structured gloss cue
        bool(re.search(r"微巩固|随记|复述|question|sentence", raw, re.IGNORECASE)),  # reflection prompt
    ]
    if is_web:
        checks.append("【我的阅读档案卡】" in raw)
    return sum(checks), len(checks)


def evaluate_head_to_head() -> Optional[Dict[str, Any]]:
    cases_path = EVALS_DIR / "cases.json"
    runs_dir = EVALS_DIR / "runs"
    if not cases_path.exists() or not runs_dir.exists():
        return None
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    freq = analyze.load_freq_map()
    rows = []

    for c in cases:
        cid = c["id"]
        lv = c["target_level"]
        seed = c["stumbled_seed"]
        orig_diag = analyze.analyze_text(c["text"], level=lv, freq_map=freq)
        entry: Dict[str, Any] = {
            "id": cid,
            "title": c["title"],
            "target_level": lv,
            "orig_coverage_pct": orig_diag["known_coverage_pct"],
            "orig_fk_grade": orig_diag["flesch_kincaid_grade"],
        }
        for mode in ("agent", "web"):
            fp = runs_dir / f"{cid}_{mode}.json"
            if not fp.exists():
                continue
            rec = json.loads(fp.read_text(encoding="utf-8"))
            diag = analyze.analyze_text(
                rec["adapted_plain_text"],
                level=lv,
                stumbled_words={seed: {"count": 1}},
                freq_map=freq,
            )
            true_cov = diag["known_coverage_pct"]
            self_est = rec.get("self_est_coverage")
            err = round(abs(float(self_est) - true_cov), 2) if self_est is not None else None
            bionic = _audit_bionic_markdown(rec["bionic_markdown"], fixation=0.4)
            rub_ok, rub_tot = _score_rubric(rec.get("raw_output", rec["bionic_markdown"]), is_web=(mode == "web"))
            entry[mode] = {
                "model": rec.get("model", "unknown"),
                "word_count": diag["word_count"],
                "fk_grade": diag["flesch_kincaid_grade"],
                "syntax_ok": diag["syntax_ok"],
                "self_est_coverage_pct": self_est,
                "true_coverage_pct": true_cov,
                "calibration_error_pp": err,
                "sweet_spot_hit": SWEET_LOW <= true_cov < SWEET_HIGH,
                "dist_to_center_pp": round(abs(true_cov - SWEET_CENTER), 2),
                "bionic_exact_pct": bionic["exact_match_pct"],
                "bionic_punct_in_bold": bionic["punct_in_bold"],
                "bionic_cjk_or_num_bold": bionic["cjk_or_num_bold"],
                "recycled_hit": any(x["word"] == seed for x in diag["recycled_stumbled_words"]),
                "rubric": f"{rub_ok}/{rub_tot}",
            }
        if "agent" in entry or "web" in entry:
            rows.append(entry)

    if not rows:
        return None

    def _agg(mode: str) -> Dict[str, Any]:
        ms = [r[mode] for r in rows if mode in r]
        if not ms:
            return {}
        errs = [m["calibration_error_pp"] for m in ms if m["calibration_error_pp"] is not None]
        return {
            "n": len(ms),
            "sweet_spot_hits": sum(1 for m in ms if m["sweet_spot_hit"]),
            "sweet_spot_rate_pct": round(sum(1 for m in ms if m["sweet_spot_hit"]) / len(ms) * 100.0, 1),
            "mean_abs_calibration_err_pp": round(sum(errs) / len(errs), 2) if errs else None,
            "mean_bionic_exact_pct": round(sum(m["bionic_exact_pct"] for m in ms) / len(ms), 2),
            "recycled_hits": sum(1 for m in ms if m["recycled_hit"]),
        }

    return {"cases": rows, "summary": {"agent": _agg("agent"), "web": _agg("web")}}


def format_markdown(res: Dict[str, Any]) -> str:
    s1 = res["suite1_analyzer"]
    s2 = res["suite2_renderer"]
    lines = [
        "# comprehensible-input Benchmark Results",
        "",
        "## Suite 1: Analyzer Calibration & Linguistic Normalization",
        f"- Monotonicity (`A1 <= ... <= C2`): **{s1['monotonicity_pass']}/{s1['corpus_passages']} ({s1['monotonicity_rate_pct']}%)**",
        f"- Spearman rho (tier vs unknown rate): **B1 = {s1['spearman_rho_at_b1']}**, **B2 = {s1['spearman_rho_at_b2']}**",
        f"- Adversarial normalization tests: **{s1['adversarial_pass']}/{s1['adversarial_total']} ({s1['adversarial_pass_rate_pct']}%)**",
        "",
        "| Passage Tier | A1 | A2 | B1 | B2 | C1 | C2 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for tier in LEVELS:
        vals = " | ".join(f"{s1['mean_coverage_by_tier'][tier][lv]:.1f}%" for lv in LEVELS)
        lines.append(f"| **{tier}** | {vals} |")

    lines.extend([
        "",
        "## Suite 2: Deterministic Bionic Renderer",
        f"- Stress text: `{s2['stress_word_count']}` words (mixed EN/CJK/URL/email/code/hyphen/contraction)",
        f"- Bionic fixation exact-match: **{s2['fixation_exact_match_pct']}%**",
        f"- Original text preservation: **{s2['text_preservation_pct']}%**",
        f"- Exclusion safety (CJK/URL/email/code/numbers): **{s2['exclusion_safety_pct']}%**",
        f"- Obsidian zero `==` collision: **{s2['obsidian_zero_cloze_collision']}**",
        f"- Render latency: chat `{s2['latency_ms']['chat']} ms` · obsidian `{s2['latency_ms']['obsidian']} ms` · html `{s2['latency_ms']['html']} ms`",
        f"- Markdown `**` char overhead: `+{s2['char_overhead_pct']}%` (~`+{s2['est_extra_bpe_tokens_if_llm_hand_bolds_500w']}` extra BPE tokens/500w saved vs LLM hand-bolding)",
    ])

    s3 = res.get("suite3_head_to_head")
    if s3:
        lines.extend([
            "",
            "## Suite 3: Head-to-Head (Agent Skill Closed-Loop vs Web Prompt Zero-Tool)",
            "> Note: Agent `self_est` is measured by the earlier v1 script before the 71k + CEFR-core wordlist upgrade; Web `self_est` is unassisted LLM estimation. Compare `model`, `fk_grade`, and `syntax_ok` alongside coverage.",
            "| Case | Orig Cov | Version (Model) | Self-Est | True Cov | Err (pp) | Sweet Spot | FK | Syntax | Bionic Acc | Recycled | Rubric |",
            "| --- | ---: | --- | ---: | ---: | ---: | :---: | ---: | :---: | ---: | :---: | :---: |",
        ])
        for r in s3["cases"]:
            for mode in ("agent", "web"):
                if mode not in r:
                    continue
                m = r[mode]
                se = f"{m['self_est_coverage_pct']:.1f}%" if m["self_est_coverage_pct"] is not None else "—"
                er = f"{m['calibration_error_pp']:.2f}" if m["calibration_error_pp"] is not None else "—"
                ss = "✅" if m["sweet_spot_hit"] else "❌"
                sy = "✅" if m.get("syntax_ok", True) else "⚠️"
                rc = "✅" if m["recycled_hit"] else "❌"
                label = f"{'Agent' if mode == 'agent' else 'Web'} ({m.get('model', 'unknown')})"
                lines.append(
                    f"| `{r['id']}` ({r['target_level']}) | {r['orig_coverage_pct']:.1f}% | {label} | {se} | {m['true_coverage_pct']:.2f}% | {er} | {ss} | {m['fk_grade']:.1f} | {sy} | {m['bionic_exact_pct']:.1f}% | {rc} | {m['rubric']} |"
                )
        sa = s3["summary"]["agent"]
        sw = s3["summary"]["web"]
        lines.extend([
            "",
            f"- **Agent Summary** (`n={sa.get('n', 0)}`): Sweet-spot hit **{sa.get('sweet_spot_rate_pct')}%** · Mean |error| **{sa.get('mean_abs_calibration_err_pp')} pp** · Mean Bionic acc **{sa.get('mean_bionic_exact_pct')}%** · Recycled **{sa.get('recycled_hits')}/{sa.get('n', 0)}**",
            f"- **Web Summary** (`n={sw.get('n', 0)}`): Sweet-spot hit **{sw.get('sweet_spot_rate_pct')}%** · Mean |error| **{sw.get('mean_abs_calibration_err_pp')} pp** · Mean Bionic acc **{sw.get('mean_bionic_exact_pct')}%** · Recycled **{sw.get('recycled_hits')}/{sw.get('n', 0)}**",
        ])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run comprehensible-input benchmark suite")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    parser.add_argument("--write-results", help="Save JSON benchmark results to path")
    args = parser.parse_args()

    results: Dict[str, Any] = {
        "suite1_analyzer": run_analyzer_benchmark(),
        "suite2_renderer": run_renderer_benchmark(),
        "suite3_head_to_head": evaluate_head_to_head(),
    }
    if args.write_results:
        out = Path(args.write_results).expanduser()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
