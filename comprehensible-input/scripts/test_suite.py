#!/usr/bin/env python3
"""Self-contained verification suite for comprehensible-input skill."""

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

import analyze  # noqa: E402
import build_webapp  # noqa: E402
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
            def run(*args, expect_rc=0):
                cmd = [sys.executable, str(SCRIPTS_DIR / "profile_mgr.py"), "--config-dir", tmp, *args]
                res = subprocess.run(cmd, capture_output=True, text=True)
                self.assertEqual(res.returncode, expect_rc, res.stderr)
                return res.stdout

            miss = json.loads(run("get", "--json"))
            self.assertFalse(miss["exists"])

            run("init", "--profile", "self", "--name", "我", "--role", "self", "--level", "雅思6.5", "--activate")
            run("init", "--profile", "stu-a", "--name", "学生A", "--role", "student", "--level", "中考")
            listed = json.loads(run("list", "--json"))
            self.assertEqual(listed["active_profile"], "self")
            self.assertEqual(len(listed["profiles"]), 2)

            run("set-prefs", "--profile", "self", "--short", "chat", "--long", "html,pdf", "--fixation", "0.5", "--saccade", "2")
            prof = json.loads(run("get", "--profile", "self", "--json"))["profile"]
            self.assertEqual(prof["level"], "B2")
            self.assertEqual(prof["output_prefs"]["short"], ["chat"])
            self.assertEqual(prof["output_prefs"]["long"], ["html", "pdf"])
            self.assertEqual(prof["bionic"]["fixation"], 0.5)
            self.assertEqual(prof["bionic"]["saccade"], 2)

            run("switch", "--profile", "stu-a")
            self.assertEqual(json.loads(run("list", "--json"))["active_profile"], "stu-a")

            # Rename & delete profile CRUD
            run("rename", "--profile", "stu-a", "--name", "学生甲")
            self.assertEqual(json.loads(run("get", "--profile", "stu-a", "--json"))["profile"]["name"], "学生甲")
            del_res = json.loads(run("delete", "--profile", "stu-a"))
            self.assertEqual(del_res["active_profile"], "self")
            # Cannot delete last remaining profile
            run("delete", "--profile", "self", expect_rc=1)

            # Mark with --gloss-json enrichment & graduated_from_stumbled
            gloss_file = Path(tmp) / "sess.json"
            gloss_file.write_text(json.dumps({
                "glosses": [
                    {"term": "ubiquitous", "en_gloss": "found everywhere", "zh_gloss": "无处不在", "ipa": "/juːˈbɪkwɪtəs/"}
                ]
            }), encoding="utf-8")
            run("mark", "--profile", "self", "--stumbled", "ubiquitous,nuanced", "--context", "Tech is ubiquitous today.", "--gloss-json", str(gloss_file))
            run("mark", "--profile", "self", "--stumbled", "ubiquitous", "--context", "Phones feel ubiquitous.")
            mk_res = json.loads(run("mark", "--profile", "self", "--known", "nuanced"))
            self.assertEqual(mk_res["graduated_from_stumbled"], ["nuanced"])
            cands = json.loads(run("candidates", "--profile", "self", "--min-count", "2"))
            self.assertEqual([c["word"] for c in cands["candidates"]], ["ubiquitous"])
            self.assertEqual(cands["candidates"][0]["en_gloss"], "found everywhere")

            # Formula injection safe + Cloze Anki CSV export
            run("mark", "--profile", "self", "--stumbled", "=cmd,ubiquitous")
            csv_path = Path(tmp) / "anki.csv"
            exp = json.loads(run("export-anki", "--profile", "self", "--min-count", "1", "--out", str(csv_path)))
            self.assertEqual(exp["rows"], 2)
            lines = csv_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0], "Word,ClozeContext,EnglishGloss,ChineseGloss,IPA,StumbleCount,LastSeen")
            self.assertIn("{{c1::ubiquitous}}", lines[1])
            self.assertIn("found everywhere", lines[1])
            self.assertIn("'=cmd", lines[2])
            run("unmark", "--profile", "self", "--words", "=cmd")

            # Log reading + duplicate guard + unlog
            run("log-reading", "--profile", "self", "--title", "Demo", "--word-count", "300", "--coverage", "96.5", "--mode", "scaffold")
            dup = json.loads(run("log-reading", "--profile", "self", "--title", "Demo", "--word-count", "300", "--coverage", "96.5", "--mode", "scaffold"))
            self.assertTrue(dup.get("duplicate_skipped"))
            st = json.loads(run("stats", "--profile", "self", "--json"))
            self.assertEqual(st["total_readings"], 1)
            self.assertEqual(st["total_words_read"], 300)
            run("unlog", "--profile", "self")
            self.assertEqual(json.loads(run("stats", "--profile", "self", "--json"))["total_readings"], 0)

            # Adjust vocab updates stale exam_alias when level changes
            adj = json.loads(run("set-prefs", "--profile", "self", "--adjust-vocab", "-3000"))
            self.assertEqual(adj["level"], "B1")
            self.assertTrue(adj["exam_alias"].startswith("约 "))

            # Export / Import JSON & Card text
            ej = Path(tmp) / "exported.json"
            run("export-json", "--profile", "self", "--out", str(ej))
            run("import-json", "--file", str(ej), "--profile", "cloned")
            self.assertEqual(json.loads(run("get", "--profile", "cloned", "--json"))["profile"]["vocab_size"], adj["vocab_size"])

            card_txt = Path(tmp) / "card.txt"
            card_txt.write_text("【我的阅读档案卡】\n等级：B2（雅思 6.5）\n估算词汇量：约 6500 词\n累计阅读：4 篇 / 1,500 词\n历史卡壳词（高频优先复现）：momentum(2), subtle(1)\n已标熟：vital, seamless\n", encoding="utf-8")
            run("import-card", "--file", str(card_txt), "--profile", "from-card")
            fc = json.loads(run("get", "--profile", "from-card", "--json"))["profile"]
            self.assertEqual(fc["vocab_size"], 6500)
            self.assertEqual(fc["stumbled_words"]["momentum"]["count"], 2)
            self.assertIn("vital", fc["known_words"])

            # Config accepts custom adapter names (no hardcoded personal adapter)
            cfg = json.loads(run("config", "--flashcard-adapter", "custom-adapter", "--json"))
            self.assertEqual(cfg["flashcard_adapter"], "custom-adapter")

    def test_lifetime_stats_survive_100_entry_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg_dir = Path(tmp)
            prof = {
                "id": "heavy", "name": "Heavy", "role": "self", "level": "B2",
                "vocab_size": 6000, "known_words": [], "stumbled_words": {}, "reading_history": [],
            }
            profile_mgr.save_profile(cfg_dir, prof)
            with contextlib.redirect_stdout(io.StringIO()):
                for i in range(105):
                    args = profile_mgr.build_parser().parse_args([
                        "--config-dir", tmp, "log-reading", "--profile", "heavy",
                        "--title", f"Art {i}", "--word-count", "200", "--coverage", "96.0", "--mode", "scaffold",
                    ])
                    profile_mgr.cmd_log_reading(args)
            loaded = profile_mgr.load_profile(cfg_dir, "heavy")
            self.assertEqual(len(loaded["reading_history"]), 100)
            st = profile_mgr.compute_stats(loaded)
            self.assertEqual(st["total_readings"], 105)
            self.assertEqual(st["total_words_read"], 105 * 200)
            self.assertEqual(st["avg_coverage"], 96.0)

    def test_placement_quiz_pseudoword_penalty(self):
        honest = profile_mgr.score_placement_quiz(["improve", "ordinary", "reliable", "subtle", "reluctant"])
        overclaim = profile_mgr.score_placement_quiz(["improve", "ordinary", "reliable", "subtle", "reluctant", "plonicate", "bremulous"])
        self.assertEqual(honest["false_alarms"], 0)
        self.assertEqual(overclaim["false_alarms"], 2)
        self.assertLess(overclaim["vocab_size"], honest["vocab_size"])

    def test_adult_aliases_and_reader_role(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = subprocess.run(
                [
                    sys.executable, str(SCRIPTS_DIR / "profile_mgr.py"),
                    "--config-dir", tmp, "init",
                    "--profile", "work", "--name", "工作技术", "--role", "reader", "--level", "日常重启", "--activate",
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            prof = json.loads(res.stdout)["profile"]
            self.assertEqual(prof["role"], "reader")
            self.assertEqual(prof["vocab_size"], 3200)
            self.assertEqual(prof["level"], "B1")
            self.assertEqual(profile_mgr.default_vocab_for_alias("重启入门"), 2000)
            self.assertEqual(profile_mgr.default_vocab_for_alias("外刊门槛"), 6500)


class TestAnalyze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.freq = analyze.load_freq_map()

    def test_wordlist_depth_and_c2_i1_non_empty(self):
        self.assertLessEqual(min(self.freq.values()), 2.20)
        self.assertGreaterEqual(len(self.freq), 60000)
        hard_c2 = "Aesthetic criticism oscillates precariously between hagiographic reverence and reductive historicism."
        r_c2 = analyze.analyze_text(hard_c2, level="C2", freq_map=self.freq)
        r_25k = analyze.analyze_text(hard_c2, vocab_size=25000, freq_map=self.freq)
        self.assertTrue(len(r_c2["i_plus_1_words"]) > 0 or len(r_c2["i_plus_2_plus_words"]) > 0)
        self.assertNotEqual(r_c2["zipf_cutoff"], r_25k["zipf_cutoff"])

    def test_cefr_core_and_lemmatizer_guards(self):
        for w in ("breakfast", "milk", "bread", "pencil", "homework", "classroom"):
            self.assertGreaterEqual(analyze.lookup_zipf(w, self.freq), 4.85, f"Core word too low: {w}")
        self.assertLess(analyze.lookup_zipf("theses", self.freq), 4.2)  # thesis, NOT these (6.04)
        self.assertLess(analyze.lookup_zipf("herring", self.freq), 3.6)  # NOT her (6.30)
        self.assertLess(analyze.lookup_zipf("flatter", self.freq), 3.6)  # NOT flat (4.72)
        self.assertLess(analyze.lookup_zipf("shed", self.freq), 4.5)     # NOT she (6.26)
        self.assertLess(analyze.lookup_zipf("sting", self.freq), 4.2)    # NOT st (5.20)

    def test_bionic_paste_invariance(self):
        plain = "Many discussions about teaching English overlook the careful balance."
        md = "**Ma**ny **discu**ssions **ab**out **teac**hing **Eng**lish **over**look¹ **t**he **car**eful **bal**ance."
        ht = "<b>Ma</b>ny <b>discu</b>ssions <b>ab</b>out <b>teac</b>hing <b>Eng</b>lish <u><b>over</b>look</u><sup>1</sup> <b>t</b>he <b>car</b>eful <b>bal</b>ance."
        rp = analyze.analyze_text(plain, level="B1", freq_map=self.freq)
        rm = analyze.analyze_text(md, level="B1", freq_map=self.freq)
        rh = analyze.analyze_text(ht, level="B1", freq_map=self.freq)
        self.assertEqual(rp["word_count"], rm["word_count"])
        self.assertEqual(rp["known_coverage_pct"], rm["known_coverage_pct"])
        self.assertEqual(rp["word_count"], rh["word_count"])
        self.assertEqual(rp["known_coverage_pct"], rh["known_coverage_pct"])

    def test_abbreviations_acronyms_cross_sentence_proper_nouns_and_phrases(self):
        txt = "The CEO of OpenAI spoke at MIT about U.S. policy, e.g. AI growth, citing Krashen in Shanghai. Krashen repeated working memory matters."
        res = analyze.analyze_text(
            txt,
            level="B1",
            known_words={"working memory"},
            stumbled_words={"working memory": {"count": 2}},
            freq_map=self.freq,
        )
        i2_words = {x["word"] for x in res["i_plus_2_plus_words"]}
        i1_words = {x["word"] for x in res["i_plus_1_words"]}
        self.assertNotIn("u", i2_words)
        self.assertNotIn("s", i2_words)
        self.assertNotIn("krashen", i2_words)
        self.assertNotIn("mit", i1_words)
        self.assertIn("Krashen", res["proper_nouns_excluded"])
        self.assertIn("working memory", {x["word"] for x in res["recycled_stumbled_words"]})

    def test_syntax_gate_warning(self):
        long_sent = " ".join(["The teacher said that students who read very long sentences with many simple words still find it hard to understand what the writer really wants to say in the middle of a very big idea about life and work"] * 3) + "."
        res = analyze.analyze_text(long_sent, level="B1", freq_map=self.freq)
        self.assertFalse(res["syntax_ok"])
        self.assertEqual(res["syntax_label"], "偏长难")
        self.assertTrue(bool(res["syntax_warning"]))

    def test_outer_code_fence_unwrap_and_demo_sweet_spot(self):
        fenced = "```text\nEvery morning I read a short English story before work.\n```"
        rf = analyze.analyze_text(fenced, vocab_size=3200, freq_map=self.freq)
        self.assertEqual(rf["word_count"], 10)
        self.assertEqual(rf["level"], "B1")
        self.assertEqual(rf["fk_target_max"], 10.0)
        self.assertGreater(rf["known_coverage_pct"], 90.0)

        self.assertEqual([d["id"] for d in build_webapp.DEMO_LIBRARY], ["ai", "biz", "psy"])
        for demo in build_webapp.DEMO_LIBRARY:
            body = demo["sweet"].split("---GLOSSES---", 1)[0].strip()
            rd = analyze.analyze_text(body, vocab_size=demo["vocab"], freq_map=self.freq)
            self.assertTrue(
                95.0 <= rd["known_coverage_pct"] < 98.5,
                f"DEMO[{demo['id']}] sweet cov={rd['known_coverage_pct']}",
            )
            self.assertTrue(rd["syntax_ok"], f"DEMO[{demo['id']}] syntax failed: {rd['syntax_warning']}")
            if demo["orig"]:
                ro = analyze.analyze_text(demo["orig"], vocab_size=demo["vocab"], freq_map=self.freq)
                self.assertLess(ro["known_coverage_pct"], 90.0, f"DEMO[{demo['id']}] orig cov={ro['known_coverage_pct']}")
                self.assertEqual(ro["verdict"], "too_hard")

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
        self.assertGreaterEqual(b1["known_coverage_pct"], 93.0)
        self.assertGreaterEqual(c1["known_coverage_pct"], 98.5)
        self.assertEqual(c1["verdict"], "too_easy")

    def test_lemmatizer_and_uk_fallback(self):
        self.assertGreaterEqual(analyze.lookup_zipf("realised", self.freq), self.freq["realize"])
        self.assertGreaterEqual(analyze.lookup_zipf("children", self.freq), self.freq["child"])
        self.assertGreaterEqual(analyze.lookup_zipf("running", self.freq), self.freq["run"])
        self.assertGreaterEqual(analyze.lookup_zipf("better", self.freq), self.freq["good"])
        self.assertGreaterEqual(analyze.lookup_zipf("analyzed", self.freq), self.freq["analyze"])

    def test_continuous_vocab_size_and_cet_split(self):
        expected = {800: 4.85, 1800: 4.35, 3500: 3.95, 4500: 3.76, 6000: 3.55, 6500: 3.50, 10000: 3.15, 16000: 2.75}
        for v, z in expected.items():
            self.assertEqual(profile_mgr.vocab_size_to_zipf(v), z)
        r4 = analyze.analyze_text(SAMPLE_HARD, level="四级", freq_map=self.freq)
        r6 = analyze.analyze_text(SAMPLE_HARD, level="六级", freq_map=self.freq)
        self.assertLess(r4["known_coverage_pct"], r6["known_coverage_pct"])


class TestRenderAllFormats(unittest.TestCase):
    def test_xss_escaping_markdown_safety_and_gloss_matching(self):
        sess = render._normalize_session({
            "title": 'Test </script><script>alert(1)</script>',
            "paragraphs": [
                'Check [click me](javascript:alert(1)) and <b>raw</b> and **already bold** and ![alt](https://example.com/a.png).',
                'She overlooked details in non-cognitive tests, while cognitive load mattered.',
            ],
            "original_paragraphs": ["Original dense paragraph before adaptation."],
            "glosses": [
                {"term": "overlook", "en_gloss": "miss", "zh_gloss": "忽略"},
                {"term": "cognitive", "en_gloss": "mental", "zh_gloss": "认知的"},
            ],
            "reflection": ["Which point stood out most to you?"],
        })
        html_out = render.render_html(sess, 0.4, 1, True)
        self.assertNotIn("</script><script>alert(1)", html_out)
        self.assertNotIn('href="javascript:', html_out)
        self.assertIn("ci_reader_prefs_v1", html_out)
        self.assertIn("speechSynthesis", html_out)
        self.assertIn("card-preview-img", html_out)
        self.assertIn("wrapLines", html_out)
        self.assertIn("对照原文", html_out)
        self.assertIn("Original dense paragraph before adaptation.", html_out)
        self.assertIn("读后随记", html_out)
        self.assertNotIn("读后微巩固", html_out)
        self.assertIn("focus-mode", html_out)

        print_out = render.render_print_html(sess, 0.4, 1, True)
        self.assertIn("英文沉浸阅读单", print_out)
        self.assertNotIn("仿生阅读讲义", print_out)

        obs_out = render.render_obsidian(sess, 0.4, 1, True)
        self.assertNotIn('href="javascript:', obs_out)
        self.assertNotIn("<b>raw</b>", obs_out)
        self.assertIn("&lt;", obs_out)
        self.assertIn("&gt;", obs_out)

        chat_out = render.render_chat(sess, 0.4, 1, True)
        self.assertNotIn("****", chat_out)
        self.assertIn("![alt](https://example.com/a.png)", chat_out)
        # Inflected 'overlooked' matched; hyphenated 'non-cognitive' NOT falsely tagged
        self.assertIn("¹", chat_out)
        self.assertIn("non-", chat_out.replace("**", ""))

        # Verify standalone HTML JS syntax via node if available
        if shutil.which("node"):
            m = re.search(r"<script>([\s\S]*?)</script>", html_out)
            self.assertIsNotNone(m)
            res = subprocess.run(["node", "-e", "new Function(process.argv[1]);", m.group(1)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)

    def test_render_four_formats_and_pdfkit(self):
        session = {
            "title": "Why Comprehensible Input Works",
            "subtitle": "Adapted demo for B2 verification",
            "source": "https://example.com/ci",
            "date": "2026-12-21",
            "learner": {"profile_id": "self", "name": "我（自学）", "level": "B2"},
            "mode": "scaffold",
            "diagnosis": {
                "word_count": 62, "fk_grade": 8.4, "fre": 61.2, "known_coverage_pct": 96.4,
                "verdict": "sweet_spot", "note": "落在 95%–98.4% 理想 i+1 甜点区",
            },
            "paragraphs": [
                "## Core Idea",
                "Real language growth relies on compelling stories that stay just slightly above your comfort zone.",
                "When reading feels well-calibrated, you don't stop every second line; unfamiliar chunks settle in through context, even when a word seems ubiquitous in modern essays.",
            ],
            "glosses": [
                {"term": "compelling", "forms": ["compelling"], "tier": "i+1", "pos": "adj.", "ipa": "/kəmˈpel.ɪŋ/", "en_gloss": "so interesting that it holds your attention", "zh_gloss": "引人入胜的", "note": "常搭配 compelling story", "recycled": True},
                {"term": "ubiquitous", "forms": ["ubiquitous"], "tier": "i+1", "pos": "adj.", "ipa": "/juːˈbɪk.wɪ.təs/", "en_gloss": "seeming to appear everywhere at once", "zh_gloss": "无处不在的", "note": "正式写作高频词", "recycled": False},
            ],
            "reflection": ["Explain in one sentence why 95%–98.4% coverage helps reading flow."],
        }
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp)
            inp = tpath / "session.json"
            inp.write_text(json.dumps(session, ensure_ascii=False), encoding="utf-8")
            out_dir, obs_dir, iso_cfg = tpath / "out", tpath / "obs", tpath / "cfg"
            res = subprocess.run(
                [
                    sys.executable, str(SCRIPTS_DIR / "render.py"),
                    "--input", str(inp), "--config-dir", str(iso_cfg),
                    "--formats", "html,pdf,obsidian,chat,card",
                    "--out-dir", str(out_dir), "--obsidian-dir", str(obs_dir),
                    "--slug", "demo", "--verify-pdf",
                ],
                capture_output=True, text=True, timeout=60,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            outputs = json.loads(res.stdout)["outputs"]
            self.assertTrue(Path(outputs["html"]).exists())
            self.assertTrue(Path(outputs["obsidian"]).exists())
            self.assertTrue(Path(outputs["chat"]).exists())
            self.assertEqual(Path(outputs["card"]).read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
            chk = outputs["pdf_check"]
            self.assertGreaterEqual(chk["pages"], 1)
            self.assertTrue(chk["has_chinese"] and chk["has_english"])


class TestWebappAndPortability(unittest.TestCase):
    def test_no_personal_or_host_leaks_in_skill_repo(self):
        skill_root = SCRIPTS_DIR.parent
        forbidden = [
            "马" + "自立",
            "/Users/" + "chenchen",
            "skillshare/" + "skills",
            "amark_" + "open",
            "agent-" + "reach",
            "vault-" + "flashcard",
            "socratic-" + "tutor",
        ]
        targets = []
        for pattern in ("SKILL.md", "README.md", "web-prompt.md", "doubao-setup.md", "references/*.md", "scripts/*.py"):
            targets.extend(sorted(skill_root.glob(pattern)))
        for p in targets:
            if p.resolve() == Path(__file__).resolve():
                continue
            txt = p.read_text(encoding="utf-8")
            for tok in forbidden:
                self.assertNotIn(tok, txt, f"Personal/host leak {tok!r} found in {p}")

    def test_build_webapp_front_coded_and_node_harness(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "index.html"
            build_webapp.build_webapp(out)
            self.assertLess(out.stat().st_size, 620000)
            txt = out.read_text(encoding="utf-8")
            self.assertNotIn("DecompressionStream", txt)
            self.assertIn("WORDLIST_FC", txt)
            self.assertIn("---GLOSSES---", txt)
            self.assertIn("speechSynthesis", txt)
            self.assertIn("bremulous", txt)

            if shutil.which("node"):
                m = re.search(r"<script>([\s\S]*?)</script>", txt)
                self.assertIsNotNone(m)
                script_src = m.group(1)
                # Syntax check
                syn = subprocess.run(["node", "-e", "new Function(process.argv[1]);", script_src], capture_output=True, text=True)
                self.assertEqual(syn.returncode, 0, syn.stderr)

                # Functional JS harness without browser DOM
                harness = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[1], 'utf8');
const els = new Map();
const mkEl = (id) => ({
  id, value: '', textContent: '', innerHTML: '', href: '', className: '',
  style: { setProperty() {} }, dataset: {},
  classList: { toggle() {}, add() {}, remove() {} },
  setAttribute() {}, removeAttribute() {}, scrollIntoView() {},
  addEventListener() {}, click() {}, focus() {},
  getContext() { return null; }
});
const doc = {
  getElementById: (id) => { if (!els.has(id)) els.set(id, mkEl(id)); return els.get(id); },
  querySelectorAll: () => [],
  querySelector: () => null,
  body: mkEl('body'),
  documentElement: { dataset: {}, style: { setProperty() {} } },
  createElement: () => mkEl('dyn')
};
const storeMap = {};
global.window = { innerWidth: 1024 };
global.document = doc;
global.location = { hash: '' };
global.localStorage = { getItem: k => storeMap[k] || null, setItem: (k, v) => { storeMap[k] = v; } };
global.console = console;
const fn = new Function(src + "\nreturn { freqMap, curProf, parseInputWithGlosses, renderReader, analyzeText, buildAIPrompt, scoreQuiz, makeCloze, csvSafe, DEMO_LIBRARY, DEMO_SWEET_TEXT, resolveDemoKey, loadDemo };");
const api = fn();
if (api.freqMap.size < 60000) throw new Error('freqMap too small: ' + api.freqMap.size);
if (api.freqMap.get('breakfast') < 4.85) throw new Error('cefr core missing breakfast');
const parsed = api.parseInputWithGlosses("```text\n好的，以下是改写后的正文：\nHello world this is a simple and calm English sentence written specifically for busy adult learners to read comfortably.\n如需调整请告诉我\n\n---GLOSSES---\nhello | interj. | a greeting | 你好 | informal\n```");
if (parsed.glosses.size !== 1 || !parsed.body.startsWith("Hello world")) throw new Error('fence/chitchat gloss parse failed: ' + parsed.body);
if (!Array.isArray(api.DEMO_LIBRARY) || api.DEMO_LIBRARY.length !== 3) throw new Error('DEMO_LIBRARY length != 3');
for (const d of api.DEMO_LIBRARY) {
  api.curProf().vocab_size = d.vocab;
  const ds = api.analyzeText(d.sweet);
  if (ds.coverage < 95.0 || ds.coverage >= 98.5 || !ds.syntaxOk) {
    throw new Error('DEMO[' + d.id + '] sweet out of range in JS: cov=' + ds.coverage + ' syntaxOk=' + ds.syntaxOk);
  }
  if (d.orig) {
    const dor = api.analyzeText(d.orig);
    if (dor.coverage >= 90.0 || dor.verdict !== 'too_hard') {
      throw new Error('DEMO[' + d.id + '] orig not too_hard in JS: cov=' + dor.coverage);
    }
  }
}
api.curProf().vocab_size = 3200;
const keyChecks = [
  ["#demo-ai", "", "ai"],
  ["#demo-biz", "", "biz"],
  ["#demo-psy", "", "psy"],
  ["#demo-hard", "", "hard"],
  ["#demo", "", "ai"],
  ["", "?demo=psy", "psy"],
  ["", "?demo=1", "ai"],
  ["", "", ""],
];
for (const [h, s, exp] of keyChecks) {
  const got = api.resolveDemoKey(h, s);
  if (got !== exp) throw new Error('resolveDemoKey(' + h + ',' + s + ')=' + got + ' expected ' + exp);
}
api.loadDemo("biz");
if (doc.getElementById("inp-title").value !== "Why Smart Teams Still Make Bad Decisions") {
  throw new Error('loadDemo(biz) title mismatch: ' + doc.getElementById("inp-title").value);
}
const bizDiag = api.analyzeText(doc.getElementById("inp-text").value);
if (bizDiag.coverage < 95.0 || bizDiag.coverage >= 98.5) {
  throw new Error('loadDemo(biz) coverage out of sweet spot: ' + bizDiag.coverage);
}
const diag = api.analyzeText("Every day I walk to school and read simple books with my friend.");
if (diag.verdict !== 'too_easy' && diag.verdict !== 'sweet_spot') throw new Error('unexpected verdict ' + diag.verdict);
const pr = (() => { global.lastDiag = diag; return ''; })();
const q1 = api.scoreQuiz(new Set(['improve','ordinary','reliable','subtle']));
const q2 = api.scoreQuiz(new Set(['improve','ordinary','reliable','subtle','plonicate']));
if (!(q2.vocab < q1.vocab)) throw new Error('pseudoword penalty failed');
if (api.makeCloze('hello', 'Say hello now.') !== 'Say {{c1::hello}} now.') throw new Error('cloze failed');
if (api.csvSafe('=1+1') !== "'=1+1") throw new Error('csvSafe failed');
console.log('NODE_HARNESS_OK:' + api.freqMap.size);
"""
                script_file = Path(tmp) / "app.js"
                script_file.write_text(script_src, encoding="utf-8")
                hr = subprocess.run(["node", "-e", harness, str(script_file)], capture_output=True, text=True)
                self.assertEqual(hr.returncode, 0, hr.stdout + hr.stderr)
                self.assertIn("NODE_HARNESS_OK:", hr.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
