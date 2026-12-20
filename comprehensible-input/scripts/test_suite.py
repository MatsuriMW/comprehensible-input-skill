#!/usr/bin/env python3
"""Self-contained verification suite for comprehensible-input skill."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

import analyze  # noqa: E402
import profile_mgr  # noqa: E402
import render  # noqa: E402

SAMPLE_HARD = (
    "Modern pedagogical discourse often conflates passive exposure with genuine acquisition, "
    "ignoring the nuanced calibration required to sustain cognitive momentum. When learners "
    "encounter dense, recalcitrant prose saturated with arcane vocabulary, their working memory "
    "becomes overwhelmed, precipitating disengagement rather than effortless assimilation. "
    "Conversely, Stephen Krashen argued in Shanghai seminars that compelling narratives calibrated "
    "just beyond current competence foster implicit internalization without tedious rote drills."
)

SAMPLE_B1 = (
    "Every morning, I take a short walk in the park near my home before work. "
    "The air is fresh, and I enjoy listening to the birds while people walk their dogs along the path. "
    "Last week, I started reading a simple English story on my phone during the quiet ride on the train. "
    "At first, I felt a bit worried when I met a new word, and I wanted to stop and translate every line. "
    "Soon I noticed something helpful: when I kept reading, the rest of the sentence often explained the meaning clearly. "
    "Reading became calmer and much more enjoyable, and I began to look forward to those twenty minutes every day. "
    "My teacher said that steady habits matter more than long study sessions once a week. "
    "Now I try to pick topics I truly care about, such as travel, cooking, and technology, so learning feels natural."
)


class TestBionicAlgorithm(unittest.TestCase):
    def test_fixation_len_table(self):
        self.assertEqual(render.fixation_len(1, 0.3), 0)
        self.assertEqual(render.fixation_len(1, 0.4), 1)
        self.assertEqual(render.fixation_len(2, 0.4), 1)
        self.assertEqual(render.fixation_len(3, 0.4), 1)
        self.assertEqual(render.fixation_len(3, 0.6), 2)
        self.assertEqual(render.fixation_len(7, 0.4), 3)
        self.assertEqual(render.fixation_len(10, 0.5), 5)
        self.assertEqual(render.fixation_len(10, 0.0), 0)

    def test_hyphens_contractions_and_exclusions(self):
        wrap = lambda bf, br, raw: f"[{bf}]{br}" if bf else br
        esc = lambda s: s
        link = lambda l, u: f"({l}->{u})"
        code = lambda c: c

        line = '阅读 "well-known" don\'t Krashen\'s 2026 `code_word` https://example.com/path a@b.com!'
        out = render.render_paragraph(
            line, 0.4, 1, None, {}, set(), wrap, lambda x, i, f: x, esc, link, code, True
        )
        self.assertIn("阅读", out)
        self.assertIn("[we]ll-[kn]own", out)
        self.assertIn("[d]on't", out)
        self.assertIn("[Kra]shen's", out)
        self.assertIn("2026", out)
        self.assertIn("`code_word`", out)
        self.assertIn("https://example.com/path", out)
        self.assertIn("a@b.com", out)
        # Ensure punctuation stays outside bracketed bold prefix
        self.assertNotIn("!", out.split("[")[-1].split("]")[0])

    def test_saccade_skips_words(self):
        wrap = lambda bf, br, raw: f"<{bf}>{br}" if bf else br
        out = render.render_paragraph(
            "one two three four", 0.4, 2, None, {}, set(),
            wrap, lambda x, i, f: x, lambda s: s, lambda l, u: l, lambda c: c, True
        )
        self.assertEqual(out, "<o>ne two <th>ree four")


class TestProfileManager(unittest.TestCase):
    def test_multi_profile_prefs_and_word_tracking(self):
        with tempfile.TemporaryDirectory() as tmp:
            def run(*args):
                cmd = [sys.executable, str(SCRIPTS_DIR / "profile_mgr.py"), "--config-dir", tmp, *args]
                res = subprocess.run(cmd, capture_output=True, text=True)
                self.assertEqual(res.returncode, 0, res.stderr)
                return res.stdout

            # Missing profile returns exists=false gracefully
            miss = json.loads(run("get", "--json"))
            self.assertFalse(miss["exists"])

            # Init two profiles
            run("init", "--profile", "self", "--name", "我", "--role", "self", "--level", "雅思6.5", "--activate")
            run("init", "--profile", "stu-a", "--name", "学生A", "--role", "student", "--level", "中考")
            listed = json.loads(run("list", "--json"))
            self.assertEqual(listed["active_profile"], "self")
            self.assertEqual(len(listed["profiles"]), 2)

            # Separate short vs long output prefs
            run("set-prefs", "--profile", "self", "--short", "chat", "--long", "html,pdf", "--fixation", "0.5", "--saccade", "2")
            prof = json.loads(run("get", "--profile", "self", "--json"))["profile"]
            self.assertEqual(prof["level"], "B2")
            self.assertEqual(prof["output_prefs"]["short"], ["chat"])
            self.assertEqual(prof["output_prefs"]["long"], ["html", "pdf"])
            self.assertEqual(prof["bionic"]["fixation"], 0.5)
            self.assertEqual(prof["bionic"]["saccade"], 2)

            # Switch active profile
            run("switch", "--profile", "stu-a")
            self.assertEqual(json.loads(run("list", "--json"))["active_profile"], "stu-a")

            # Mark words & recycle candidates + graduated_from_stumbled
            run("mark", "--profile", "self", "--stumbled", "ubiquitous,nuanced", "--context", "ctx1")
            run("mark", "--profile", "self", "--stumbled", "ubiquitous", "--context", "ctx2")
            mk_res = json.loads(run("mark", "--profile", "self", "--known", "nuanced"))
            self.assertEqual(mk_res["graduated_from_stumbled"], ["nuanced"])
            cands = json.loads(run("candidates", "--profile", "self", "--min-count", "2"))
            self.assertEqual([c["word"] for c in cands["candidates"]], ["ubiquitous"])
            self.assertEqual(cands["candidates"][0]["count"], 2)

            # Log reading + stats command
            run("log-reading", "--profile", "self", "--title", "Demo", "--word-count", "300", "--coverage", "96.5", "--mode", "scaffold")
            prof2 = json.loads(run("get", "--profile", "self", "--json"))["profile"]
            self.assertEqual(len(prof2["reading_history"]), 1)
            st = json.loads(run("stats", "--profile", "self", "--json"))
            self.assertEqual(st["total_readings"], 1)
            self.assertEqual(st["total_words_read"], 300)
            self.assertEqual(st["avg_coverage"], 96.5)
            self.assertEqual(st["known_count"], 1)
            self.assertEqual(st["stumbled_active_count"], 1)
            self.assertEqual(st["top_stumbled"][0]["word"], "ubiquitous")

            # Config persistence
            cfg = json.loads(
                run(
                    "config",
                    "--out-dir", "~/Custom-CI",
                    "--obsidian-dir", "~/Notes/CI",
                    "--obsidian-wikilinks", "English,CI",
                    "--flashcard-adapter", "generic",
                    "--json",
                )
            )
            self.assertEqual(cfg["default_out_dir"], "~/Custom-CI")
            self.assertEqual(cfg["obsidian_dir"], "~/Notes/CI")
            self.assertEqual(cfg["obsidian_wikilinks"], ["English", "CI"])
            self.assertEqual(cfg["flashcard_adapter"], "generic")

            # Init by vocab_size alone + relative adjust-vocab
            run("init", "--profile", "by-vocab", "--name", "按词汇量", "--role", "self", "--vocab-size", "5000")
            pv = json.loads(run("get", "--profile", "by-vocab", "--json"))["profile"]
            self.assertEqual(pv["level"], "B2")
            self.assertEqual(pv["vocab_size"], 5000)
            adj = json.loads(run("set-prefs", "--profile", "by-vocab", "--adjust-vocab", "-500"))
            self.assertEqual(adj["vocab_size"], 4500)
            self.assertEqual(adj["level"], "B2")
            adj2 = json.loads(run("set-prefs", "--profile", "by-vocab", "--adjust-vocab", "-1000"))
            self.assertEqual(adj2["vocab_size"], 3500)
            self.assertEqual(adj2["level"], "B1")

            # Universal Anki CSV export
            csv_path = Path(tmp) / "anki.csv"
            exp = json.loads(run("export-anki", "--profile", "self", "--min-count", "2", "--out", str(csv_path)))
            self.assertEqual(exp["rows"], 1)
            lines = csv_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0], "Word,Context,StumbleCount,LastSeen")
            self.assertTrue(lines[1].startswith("ubiquitous,"))
            self.assertIn("ctx1 | ctx2", lines[1])


class TestAnalyze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.freq = analyze.load_freq_map()

    def test_level_ordering_on_hard_text(self):
        a2 = analyze.analyze_text(SAMPLE_HARD, level="A2", freq_map=self.freq)
        b2 = analyze.analyze_text(SAMPLE_HARD, level="B2", freq_map=self.freq)
        c1 = analyze.analyze_text(SAMPLE_HARD, level="C1", freq_map=self.freq)
        self.assertLess(a2["known_coverage_pct"], b2["known_coverage_pct"])
        self.assertLess(b2["known_coverage_pct"], c1["known_coverage_pct"])
        self.assertIn("Krashen", c1["proper_nouns_excluded"])
        self.assertIn("Shanghai", a2["proper_nouns_excluded"])

    def test_b1_passage_calibration(self):
        b1 = analyze.analyze_text(SAMPLE_B1, level="B1", freq_map=self.freq)
        c1 = analyze.analyze_text(SAMPLE_B1, level="C1", freq_map=self.freq)
        print(f"[CALIBRATION] B1 text @ B1={b1['known_coverage_pct']}% ({b1['verdict']}), @ C1={c1['known_coverage_pct']}% ({c1['verdict']}), FK={b1['flesch_kincaid_grade']}")
        self.assertGreaterEqual(b1["known_coverage_pct"], 93.0)
        self.assertGreaterEqual(c1["known_coverage_pct"], 98.5)
        self.assertEqual(c1["verdict"], "too_easy")

    def test_lemmatizer_and_uk_fallback(self):
        base = self.freq["realize"]
        self.assertGreaterEqual(analyze.lookup_zipf("realised", self.freq), base)
        self.assertGreaterEqual(analyze.lookup_zipf("children", self.freq), self.freq["child"])
        self.assertGreaterEqual(analyze.lookup_zipf("running", self.freq), self.freq["run"])
        self.assertGreaterEqual(analyze.lookup_zipf("better", self.freq), self.freq["good"])
        self.assertGreaterEqual(analyze.lookup_zipf("analyzed", self.freq), self.freq["analyze"])

    def test_profile_known_and_stumbled_integration(self):
        r0 = analyze.analyze_text(SAMPLE_HARD, level="B2", freq_map=self.freq)
        r1 = analyze.analyze_text(
            SAMPLE_HARD,
            level="B2",
            known_words={"pedagogical", "conflates", "recalcitrant", "arcane"},
            stumbled_words={"compelling": {"count": 2}},
            freq_map=self.freq,
        )
        self.assertGreater(r1["known_coverage_pct"], r0["known_coverage_pct"])
        self.assertEqual(r1["recycled_stumbled_words"][0]["word"], "compelling")

    def test_continuous_vocab_size_and_cet_split(self):
        # Exact anchor match & strict monotonicity
        expected = {800: 4.85, 1800: 4.35, 3500: 3.95, 4500: 3.76, 6000: 3.55, 6500: 3.50, 10000: 3.15, 16000: 2.75}
        for v, z in expected.items():
            self.assertEqual(profile_mgr.vocab_size_to_zipf(v), z)
        prev = 99.0
        for v in range(500, 25001, 500):
            cur = profile_mgr.vocab_size_to_zipf(v)
            self.assertLessEqual(cur, prev)
            prev = cur

        # CET-4 vs CET-6 distinct cutoffs
        r4 = analyze.analyze_text(SAMPLE_HARD, level="四级", freq_map=self.freq)
        r6 = analyze.analyze_text(SAMPLE_HARD, level="六级", freq_map=self.freq)
        self.assertEqual(r4["zipf_cutoff"], 3.76)
        self.assertEqual(r6["zipf_cutoff"], 3.50)
        self.assertLess(r4["known_coverage_pct"], r6["known_coverage_pct"])

        # Continuous vocab_size comparison
        lv_lo = analyze.analyze_text(SAMPLE_HARD, level="B1", vocab_size=3500, freq_map=self.freq)
        lv_hi = analyze.analyze_text(SAMPLE_HARD, level="B2", vocab_size=7500, freq_map=self.freq)
        self.assertEqual(lv_lo["cutoff_source"], "vocab_size")
        self.assertLess(lv_lo["known_coverage_pct"], lv_hi["known_coverage_pct"])


class TestRenderAllFormats(unittest.TestCase):
    def test_render_four_formats_and_pdfkit(self):
        session = {
            "title": "Why Comprehensible Input Works",
            "subtitle": "Adapted demo for B2 verification",
            "source": "https://example.com/ci",
            "date": "2026-12-21",
            "learner": {"profile_id": "self", "name": "我（自学）", "level": "B2"},
            "mode": "scaffold",
            "diagnosis": {
                "word_count": 62,
                "fk_grade": 8.4,
                "fre": 61.2,
                "known_coverage_pct": 96.4,
                "verdict": "sweet_spot",
                "note": "落在 95%–98.4% 理想 i+1 甜点区",
            },
            "paragraphs": [
                "## Core Idea",
                "Real language growth relies on compelling stories that stay just slightly above your comfort zone.",
                "When reading feels well-calibrated, you don't stop every second line; unfamiliar chunks settle in through context, even when a word seems ubiquitous in modern essays.",
            ],
            "glosses": [
                {
                    "term": "compelling",
                    "forms": ["compelling"],
                    "tier": "i+1",
                    "pos": "adj.",
                    "ipa": "/kəmˈpel.ɪŋ/",
                    "en_gloss": "so interesting that it holds your attention",
                    "zh_gloss": "引人入胜的",
                    "note": "常搭配 compelling story / argument",
                    "recycled": True,
                },
                {
                    "term": "ubiquitous",
                    "forms": ["ubiquitous"],
                    "tier": "i+1",
                    "pos": "adj.",
                    "ipa": "/juːˈbɪk.wɪ.təs/",
                    "en_gloss": "seeming to appear everywhere at once",
                    "zh_gloss": "无处不在的",
                    "note": "正式写作高频词",
                    "recycled": False,
                },
            ],
            "reflection": ["Explain in one sentence why 95%–98% coverage helps reading flow."],
        }

        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            inp = tpath / "session.json"
            inp.write_text(json.dumps(session, ensure_ascii=False), encoding="utf-8")
            out_dir = tpath / "out"
            obs_dir = tpath / "obs"
            iso_cfg = tpath / "cfg"
            cmd = [
                sys.executable, str(SCRIPTS_DIR / "render.py"),
                "--input", str(inp),
                "--config-dir", str(iso_cfg),
                "--formats", "html,pdf,obsidian,chat",
                "--out-dir", str(out_dir),
                "--obsidian-dir", str(obs_dir),
                "--slug", "demo",
                "--verify-pdf",
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            self.assertEqual(res.returncode, 0, res.stderr)
            payload = json.loads(res.stdout)
            outputs = payload["outputs"]

            # HTML checks
            html_txt = Path(outputs["html"]).read_text(encoding="utf-8")
            self.assertIn('class="bw"', html_txt)
            self.assertIn("safeApplyBionic", html_txt)
            self.assertIn("sel-fixation", html_txt)
            self.assertIn("sel-saccade", html_txt)
            self.assertIn("btn-copy-fb", html_txt)
            self.assertIn("btn-dl-card", html_txt)
            self.assertIn("downloadProfileCardPNG", html_txt)

            # Card PNG + fallback + --card-only checks
            card_res = subprocess.run(
                [
                    sys.executable, str(SCRIPTS_DIR / "render.py"),
                    "--input", str(inp),
                    "--config-dir", str(iso_cfg),
                    "--formats", "card",
                    "--out-dir", str(out_dir),
                    "--slug", "demo",
                ],
                capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(card_res.returncode, 0, card_res.stderr)
            card_out = Path(json.loads(card_res.stdout)["outputs"]["card"])
            self.assertTrue(card_out.exists() and card_out.stat().st_size > 10000)
            self.assertEqual(card_out.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            card_fb = subprocess.run(
                [
                    sys.executable, str(SCRIPTS_DIR / "render.py"),
                    "--input", str(inp),
                    "--config-dir", str(iso_cfg),
                    "--formats", "card",
                    "--out-dir", str(out_dir),
                    "--slug", "demo-fb-card",
                ],
                capture_output=True, text=True, timeout=30, env=dict(os.environ, CI_CHROME_BIN="none"),
            )
            self.assertEqual(card_fb.returncode, 0, card_fb.stderr)
            fb_card_info = json.loads(card_fb.stdout)["outputs"]["card_fallback"]
            self.assertTrue(fb_card_info["fallback"])
            self.assertTrue(Path(fb_card_info["path"]).exists())

            # --card-only directly from profile
            co_cfg = tpath / "co_cfg"
            subprocess.run([sys.executable, str(SCRIPTS_DIR / "profile_mgr.py"), "--config-dir", str(co_cfg), "init", "--profile", "p1", "--name", "Tester", "--vocab-size", "4500", "--activate"], check=True, capture_output=True)
            subprocess.run([sys.executable, str(SCRIPTS_DIR / "profile_mgr.py"), "--config-dir", str(co_cfg), "log-reading", "--profile", "p1", "--title", "Sample", "--word-count", "320", "--coverage", "97.1", "--mode", "adapt"], check=True, capture_output=True)
            co_res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "render.py"), "--card-only", "--profile", "p1", "--config-dir", str(co_cfg), "--out-dir", str(out_dir), "--slug", "co"],
                capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(co_res.returncode, 0, co_res.stderr)
            co_png = Path(json.loads(co_res.stdout)["outputs"]["card"])
            self.assertEqual(co_png.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            # Obsidian checks: zero ==cloze==, zero #tags, no default hardcoded wikilinks
            obs_txt = Path(outputs["obsidian"]).read_text(encoding="utf-8")
            self.assertNotIn("==", obs_txt)
            self.assertIn("type: comprehensible-input", obs_txt)
            self.assertIn("<b>", obs_txt)
            self.assertIn("<u>", obs_txt)
            self.assertNotIn("[[英语学习]]", obs_txt)
            for line in obs_txt.splitlines():
                stripped = line.lstrip()
                if stripped.startswith("#"):
                    self.assertTrue(
                        any(stripped.startswith("#" * n + " ") for n in range(1, 7)),
                        f"Unexpected hashtag line: {line}",
                    )

            # Obsidian with explicit --wikilinks
            obs_wl_dir = tpath / "obs_wl"
            res_wl = subprocess.run(
                [
                    sys.executable, str(SCRIPTS_DIR / "render.py"),
                    "--input", str(inp),
                    "--formats", "obsidian",
                    "--obsidian-dir", str(obs_wl_dir),
                    "--wikilinks", "English,Reading",
                    "--slug", "demo-wl",
                ],
                capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(res_wl.returncode, 0, res_wl.stderr)
            wl_txt = (obs_wl_dir / "demo-wl.md").read_text(encoding="utf-8")
            self.assertIn("[[English]] · [[Reading]]", wl_txt)

            # Graceful PDF fallback when no Chromium binary is found
            fb_dir = tpath / "fb"
            env = dict(os.environ, CI_CHROME_BIN="none")
            res_fb = subprocess.run(
                [
                    sys.executable, str(SCRIPTS_DIR / "render.py"),
                    "--input", str(inp),
                    "--formats", "pdf",
                    "--out-dir", str(fb_dir),
                    "--slug", "demo-fb",
                ],
                capture_output=True, text=True, timeout=30, env=env,
            )
            self.assertEqual(res_fb.returncode, 0, res_fb.stderr)
            fb_payload = json.loads(res_fb.stdout)
            self.assertTrue(fb_payload["outputs"]["pdf_fallback"]["fallback"])
            self.assertTrue(Path(fb_payload["outputs"]["pdf_fallback"]["path"]).exists())

            # Chat checks: no raw <b> tag
            chat_txt = Path(outputs["chat"]).read_text(encoding="utf-8")
            self.assertNotIn("<b>", chat_txt)
            self.assertIn("**", chat_txt)
            self.assertIn("¹", chat_txt)

            # PDF + PDFKit checks
            pdf_path = Path(outputs["pdf"])
            self.assertTrue(pdf_path.exists() and pdf_path.stat().st_size > 10000)
            chk = outputs["pdf_check"]
            self.assertGreaterEqual(chk["pages"], 1)
            self.assertTrue(chk["has_chinese"])
            self.assertTrue(chk["has_english"])


class TestPortabilityAudit(unittest.TestCase):
    def test_no_personal_or_host_leaks_in_skill_repo(self):
        skill_root = SCRIPTS_DIR.parent
        forbidden = [
            "马" + "自立",
            "/Users/" + "chenchen",
            "skillshare/" + "skills",
            "amark_" + "open",
            "agent-" + "reach",
        ]
        targets = []
        for pattern in ("SKILL.md", "README.md", "web-prompt.md", "doubao-setup.md", "references/*.md", "scripts/*.py"):
            targets.extend(sorted(skill_root.glob(pattern)))
        self.assertTrue(len(targets) >= 9)
        for p in targets:
            if p.resolve() == Path(__file__).resolve():
                continue
            txt = p.read_text(encoding="utf-8")
            for tok in forbidden:
                self.assertNotIn(tok, txt, f"Personal/host leak {tok!r} found in {p}")

    def test_build_webapp_standalone_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "index.html"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "build_webapp.py"), "--out", str(out)],
                capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue(out.exists() and out.stat().st_size > 180000)
            txt = out.read_text(encoding="utf-8")
            self.assertIn("DecompressionStream", txt)
            self.assertIn("VOCAB_ANCHORS", txt)
            self.assertIn("pernicious", txt)
            self.assertIn("豆包", txt)
            self.assertIn("card-preview-img", txt)


if __name__ == "__main__":
    unittest.main(verbosity=2)
