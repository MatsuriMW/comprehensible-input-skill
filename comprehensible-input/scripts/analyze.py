#!/usr/bin/env python3
"""Deterministic i+1 readability and lexical coverage analyzer (stdlib only)."""

import argparse
import gzip
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import profile_mgr  # noqa: E402

WORDLIST_PATH = SCRIPT_DIR.parent / "assets" / "en_zipf.tsv.gz"

# Calibrated to 35k wordfreq Zipf surface forms + lemmatization
CEFR_ZIPF_CUTOFF: Dict[str, float] = {
    "A1": 4.85,
    "A2": 4.35,
    "B1": 3.95,
    "B2": 3.55,
    "C1": 3.15,
    "C2": 2.75,
}
I_PLUS_1_BAND = 0.50

COMMON_CONTRACTIONS: Set[str] = {
    "don't", "doesn't", "didn't", "won't", "wouldn't", "can't", "couldn't",
    "shouldn't", "isn't", "aren't", "wasn't", "weren't", "hasn't", "haven't",
    "hadn't", "shan't", "ain't", "mustn't", "needn't",
    "i'm", "i've", "i'll", "i'd", "you're", "you've", "you'll", "you'd",
    "he's", "he'll", "he'd", "she's", "she'll", "she'd", "it's", "it'll",
    "we're", "we've", "we'll", "we'd", "they're", "they've", "they'll", "they'd",
    "that's", "there's", "here's", "what's", "who's", "where's", "when's",
    "let's", "y'all",
}

IRREGULAR_LEMMAS: Dict[str, str] = {
    "went": "go", "gone": "go", "did": "do", "done": "do",
    "was": "be", "were": "be", "been": "be", "had": "have",
    "thought": "think", "bought": "buy", "taught": "teach", "caught": "catch",
    "brought": "bring", "fought": "fight", "sought": "seek",
    "kept": "keep", "slept": "sleep", "felt": "feel", "meant": "mean", "dealt": "deal",
    "built": "build", "sent": "send", "spent": "spend", "lent": "lend", "bent": "bend",
    "held": "hold", "told": "tell", "sold": "sell", "found": "find", "bound": "bind",
    "wound": "wind", "stood": "stand", "understood": "understand", "heard": "hear",
    "made": "make", "paid": "pay", "said": "say", "laid": "lay",
    "ran": "run", "came": "come", "became": "become", "began": "begin", "begun": "begin",
    "drank": "drink", "drunk": "drink", "sang": "sing", "sung": "sing",
    "swam": "swim", "swum": "swim", "rang": "ring", "rung": "ring",
    "sank": "sink", "sunk": "sink", "shrank": "shrink", "shrunk": "shrink",
    "wrote": "write", "written": "write", "rode": "ride", "ridden": "ride",
    "drove": "drive", "driven": "drive", "rose": "rise", "risen": "rise",
    "spoke": "speak", "spoken": "speak", "broke": "break", "broken": "break",
    "chose": "choose", "chosen": "choose", "froze": "freeze", "frozen": "freeze",
    "stole": "steal", "stolen": "steal", "woke": "wake", "woken": "wake",
    "wore": "wear", "worn": "wear", "tore": "tear", "torn": "tear",
    "swore": "swear", "sworn": "swear", "bore": "bear", "borne": "bear",
    "ate": "eat", "eaten": "eat", "fell": "fall", "fallen": "fall",
    "gave": "give", "given": "give", "forgave": "forgive", "forgiven": "forgive",
    "took": "take", "taken": "take", "shook": "shake", "shaken": "shake",
    "saw": "see", "seen": "see", "knew": "know", "known": "know",
    "grew": "grow", "grown": "grow", "threw": "throw", "thrown": "throw",
    "blew": "blow", "blown": "blow", "flew": "fly", "flown": "fly",
    "drew": "draw", "drawn": "draw", "withdrew": "withdraw", "withdrawn": "withdraw",
    "better": "good", "best": "good", "worse": "bad", "worst": "bad",
    "children": "child", "men": "man", "women": "woman", "people": "person",
    "feet": "foot", "teeth": "tooth", "mice": "mouse", "geese": "goose",
    "lives": "life", "knives": "knife", "wives": "wife", "leaves": "leaf",
    "wolves": "wolf", "shelves": "shelf", "halves": "half", "thieves": "thief",
    "analyses": "analysis", "crises": "crisis", "phenomena": "phenomenon",
    "criteria": "criterion", "data": "datum",
}

ABBREV_PAT = re.compile(
    r"\b(?:Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|vs|etc|e\.g|i\.e|U\.S|U\.K|No|Fig|Vol)\.",
    re.IGNORECASE,
)
WORD_PAT = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*")
VOWEL_GROUP_PAT = re.compile(r"[aeiouy]+", re.IGNORECASE)


def load_freq_map(path: Path = WORDLIST_PATH) -> Dict[str, float]:
    freq: Dict[str, float] = {}
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            word, val = line.split("\t", 1)
            freq[word] = float(val)
    return freq


def strip_markup(text: str) -> str:
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)
    return text


def split_sentences(text: str) -> List[str]:
    protected = text
    # Protect decimals and common abbreviations from splitting sentences
    protected = re.sub(r"(\d)\.(\d)", r"\1<DOT>\2", protected)

    def _mask_abbrev(m: re.Match) -> str:
        return m.group(0).replace(".", "<DOT>")

    protected = ABBREV_PAT.sub(_mask_abbrev, protected)
    raw_parts = re.split(r"(?<=[.!?])\s+|\n{2,}", protected.strip())
    sentences = []
    for part in raw_parts:
        s = part.replace("<DOT>", ".").strip()
        if WORD_PAT.search(s):
            sentences.append(s)
    return sentences


def _uk_to_us(word: str) -> List[str]:
    cands = []
    rules = [
        ("isation", "ization"),
        ("ised", "ized"),
        ("ising", "izing"),
        ("ises", "izes"),
        ("ise", "ize"),
        ("yse", "yze"),
        ("ysed", "yzed"),
        ("ysing", "yzing"),
        ("our", "or"),
        ("ours", "ors"),
        ("oured", "ored"),
        ("ouring", "oring"),
        ("ogue", "og"),
        ("ogues", "ogs"),
    ]
    for src, dst in rules:
        if word.endswith(src) and len(word) > len(src) + 2:
            cands.append(word[: -len(src)] + dst)
    if word.endswith("re") and len(word) > 4:
        cands.append(word[:-2] + "er")
    if word.endswith("res") and len(word) > 5:
        cands.append(word[:-3] + "ers")
    return cands


def _candidate_lemmas(word: str) -> List[str]:
    cands: List[str] = [word]
    if word in IRREGULAR_LEMMAS:
        cands.append(IRREGULAR_LEMMAS[word])

    if word.endswith("ies") and len(word) > 4:
        cands.append(word[:-3] + "y")
    if word.endswith("ied") and len(word) > 4:
        cands.append(word[:-3] + "y")
    if word.endswith("ves") and len(word) > 4:
        cands.append(word[:-3] + "f")
        cands.append(word[:-3] + "fe")
    if word.endswith("es") and len(word) > 3:
        cands.append(word[:-2])
        cands.append(word[:-1])
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        cands.append(word[:-1])
    if word.endswith("ed") and len(word) > 3:
        base = word[:-2]
        cands.extend([base, word[:-1]])  # walked->walk, loved->love
        if len(base) >= 3 and base[-1] == base[-2]:
            cands.append(base[:-1])  # stopped->stop
    if word.endswith("ing") and len(word) > 4:
        base = word[:-3]
        cands.extend([base, base + "e"])  # running/making
        if len(base) >= 3 and base[-1] == base[-2]:
            cands.append(base[:-1])
    if word.endswith("ier") and len(word) > 4:
        cands.append(word[:-3] + "y")
    if word.endswith("iest") and len(word) > 5:
        cands.append(word[:-4] + "y")
    if word.endswith("er") and len(word) > 4:
        base = word[:-2]
        cands.extend([base, word[:-1]])
        if len(base) >= 3 and base[-1] == base[-2]:
            cands.append(base[:-1])
    if word.endswith("est") and len(word) > 5:
        base = word[:-3]
        cands.extend([base, base + "e"])
        if len(base) >= 3 and base[-1] == base[-2]:
            cands.append(base[:-1])
    if word.endswith("ily") and len(word) > 4:
        cands.append(word[:-3] + "y")
    if word.endswith("ly") and len(word) > 4:
        cands.append(word[:-2])
        cands.append(word[:-2] + "e")

    expanded: List[str] = []
    seen = set()
    for c in cands:
        for variant in [c] + _uk_to_us(c):
            if variant and variant not in seen:
                seen.add(variant)
                expanded.append(variant)
    return expanded


def lookup_zipf(word: str, freq_map: Dict[str, float]) -> float:
    w = word.lower().replace("’", "'")
    if w in COMMON_CONTRACTIONS:
        return 6.0

    # Contraction / possessive stem
    m = re.fullmatch(r"([a-z]+)(?:'(?:s|re|ve|ll|d|m)|n't)", w)
    if m:
        w = m.group(1)

    # Hyphenated compound: check full form first, else minimum of alphabetic parts
    if "-" in w:
        if w in freq_map:
            return freq_map[w]
        parts = [p for p in w.split("-") if p.isalpha()]
        if not parts:
            return 0.0
        return min(lookup_zipf(p, freq_map) for p in parts)

    best = 0.0
    for cand in _candidate_lemmas(w):
        val = freq_map.get(cand, 0.0)
        if val > best:
            best = val
    return best


def count_syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 1
    if len(w) <= 3:
        return 1
    groups = VOWEL_GROUP_PAT.findall(w)
    count = len(groups)
    # Silent trailing -e (keep -le after consonant)
    if w.endswith("e") and not (w.endswith("le") and len(w) > 2 and w[-3] not in "aeiouy"):
        count -= 1
    # Silent -ed unless preceded by t or d
    elif w.endswith("ed") and len(w) > 3 and w[-3] not in "td":
        count -= 1
    # Silent -es unless preceded by sibilants or vowel (e.g. watches, places, studies)
    elif w.endswith("es") and len(w) > 3 and not re.search(r"(?:ss|sh|ch|x|z|c|g|s|a|e|i|o|u|y)es$", w):
        count -= 1
    return max(1, count)


def analyze_text(
    raw_text: str,
    level: str = "B2",
    known_words: Optional[Set[str]] = None,
    stumbled_words: Optional[Dict[str, dict]] = None,
    short_word_threshold: int = 400,
    freq_map: Optional[Dict[str, float]] = None,
    vocab_size: Optional[int] = None,
) -> Dict:
    if vocab_size is not None:
        eff_vocab = profile_mgr.clamp_vocab_size(vocab_size)
        cutoff = profile_mgr.vocab_size_to_zipf(eff_vocab)
        cutoff_source = "vocab_size"
        if level:
            norm_level, exam_alias = profile_mgr.normalize_level(level)
        else:
            norm_level = profile_mgr.vocab_size_to_cefr(eff_vocab)
            exam_alias = f"约 {eff_vocab} 词"
    else:
        norm_level, exam_alias = profile_mgr.normalize_level(level)
        eff_vocab = profile_mgr.default_vocab_for_alias(level)
        cutoff = profile_mgr.vocab_size_to_zipf(eff_vocab)
        cutoff_source = "level_alias"
    i1_floor = cutoff - I_PLUS_1_BAND
    if freq_map is None:
        freq_map = load_freq_map()
    known_set = {w.lower() for w in (known_words or set())}
    stumbled_map = {k.lower(): v for k, v in (stumbled_words or {}).items()}

    clean = strip_markup(raw_text)
    sentences = split_sentences(clean)
    sentence_count = max(1, len(sentences)) if clean.strip() else 0

    word_count = 0
    total_syllables = 0
    evaluated_tokens = 0
    known_tokens = 0

    i1_counts: Counter = Counter()
    i1_zipf: Dict[str, float] = {}
    i2_counts: Counter = Counter()
    i2_zipf: Dict[str, float] = {}
    proper_nouns: Set[str] = set()
    recycled_hits: Dict[str, int] = {}

    for sent in sentences:
        matches = list(WORD_PAT.finditer(sent))
        for idx, match in enumerate(matches):
            tok = match.group(0)
            norm = tok.lower().replace("’", "'")
            word_count += 1
            total_syllables += count_syllables(norm)

            # Check recycled stumbled words regardless of Zipf score
            if norm in stumbled_map:
                recycled_hits[norm] = recycled_hits.get(norm, 0) + 1
            else:
                stem = re.sub(r"'s$", "", norm)
                if stem in stumbled_map:
                    recycled_hits[stem] = recycled_hits.get(stem, 0) + 1

            # Explicit learner known list overrides frequency
            if norm in known_set or any(c in known_set for c in _candidate_lemmas(norm)):
                evaluated_tokens += 1
                known_tokens += 1
                continue

            z = lookup_zipf(norm, freq_map)

            # Mid-sentence proper noun heuristic (not all-caps, Zipf below cutoff)
            is_mid_cap = (
                idx > 0
                and tok[0].isupper()
                and not tok.isupper()
                and z < cutoff
            )
            if is_mid_cap:
                proper_nouns.add(tok)
                continue

            evaluated_tokens += 1
            if z >= cutoff:
                known_tokens += 1
            elif z >= i1_floor:
                i1_counts[norm] += 1
                i1_zipf[norm] = z
            else:
                i2_counts[norm] += 1
                i2_zipf[norm] = z

    if word_count == 0 or sentence_count == 0:
        asl = 0.0
        asw = 0.0
        fre = 0.0
        fk = 0.0
        coverage = 100.0
    else:
        asl = word_count / sentence_count
        asw = total_syllables / word_count
        fre = 206.835 - (1.015 * asl) - (84.6 * asw)
        fk = 0.39 * asl + 11.8 * asw - 15.59
        coverage = (known_tokens / evaluated_tokens * 100.0) if evaluated_tokens else 100.0

    if coverage >= 98.5:
        verdict = "too_easy"
        recommended_mode = "extensive_or_level_up"
        note = "覆盖率高于 98.5%，几乎没有生词，适合泛读加速或上调半档等级"
    elif coverage >= 95.0:
        verdict = "sweet_spot"
        recommended_mode = "scaffold"
        note = "落在 95%–98.4% 理想 i+1 甜点区，建议保留原文 + 轻量词块脚手架"
    elif coverage >= 90.0:
        verdict = "stretch"
        recommended_mode = "scaffold_or_light_adapt"
        note = "处于 90%–94.9% 挑战区，可选原文加注脚手架或轻度降维改写"
    else:
        verdict = "too_hard"
        recommended_mode = "adapt"
        note = "低于 90%，生词负担偏重，建议保留核心信息降维改写到 i+1"

    def _pack(counter: Counter, zmap: Dict[str, float]) -> List[Dict]:
        items = [{"word": w, "count": c, "zipf": round(zmap[w], 2)} for w, c in counter.items()]
        items.sort(key=lambda x: (-x["count"], -x["zipf"], x["word"]))
        return items

    return {
        "level": norm_level,
        "exam_alias": exam_alias,
        "vocab_size": eff_vocab,
        "cutoff_source": cutoff_source,
        "zipf_cutoff": cutoff,
        "word_count": word_count,
        "sentence_count": sentence_count,
        "evaluated_tokens": evaluated_tokens,
        "known_tokens": known_tokens,
        "avg_sentence_length": round(asl, 2),
        "avg_syllables_per_word": round(asw, 2),
        "flesch_reading_ease": round(fre, 1),
        "flesch_kincaid_grade": round(fk, 1),
        "known_coverage_pct": round(coverage, 2),
        "length_class": "short" if word_count <= short_word_threshold else "long",
        "short_word_threshold": short_word_threshold,
        "verdict": verdict,
        "recommended_mode": recommended_mode,
        "note": note,
        "i_plus_1_words": _pack(i1_counts, i1_zipf),
        "i_plus_2_plus_words": _pack(i2_counts, i2_zipf),
        "proper_nouns_excluded": sorted(proper_nouns),
        "recycled_stumbled_words": sorted(
            [{"word": w, "count_in_text": c, "past_stumbles": int(stumbled_map[w].get("count", 1))}
             for w, c in recycled_hits.items()],
            key=lambda x: (-x["past_stumbles"], -x["count_in_text"], x["word"]),
        ),
    }


def _format_human(res: Dict) -> str:
    lines = [
        f"Level: {res['level']} ({res['exam_alias']}) | Est. vocab: ~{res['vocab_size']} ({res['cutoff_source']}) | Zipf cutoff: {res['zipf_cutoff']}",
        f"Length: {res['word_count']} words ({res['length_class']}, threshold {res['short_word_threshold']}) | {res['sentence_count']} sentences | ASL {res['avg_sentence_length']} | ASW {res['avg_syllables_per_word']}",
        f"Readability: FRE {res['flesch_reading_ease']} | FK Grade {res['flesch_kincaid_grade']}",
        f"Lexical Coverage: {res['known_coverage_pct']}% ({res['known_tokens']}/{res['evaluated_tokens']}) -> {res['verdict']} ({res['recommended_mode']})",
        f"Diagnosis: {res['note']}",
    ]
    if res["i_plus_1_words"]:
        top1 = ", ".join(f"{x['word']}({x['count']})" for x in res["i_plus_1_words"][:15])
        lines.append(f"i+1 targets ({len(res['i_plus_1_words'])}): {top1}")
    if res["i_plus_2_plus_words"]:
        top2 = ", ".join(f"{x['word']}({x['count']})" for x in res["i_plus_2_plus_words"][:15])
        lines.append(f"i+2+ hard words ({len(res['i_plus_2_plus_words'])}): {top2}")
    if res["recycled_stumbled_words"]:
        rec = ", ".join(f"{x['word']}(past:{x['past_stumbles']})" for x in res["recycled_stumbled_words"])
        lines.append(f"Recycled stumbled words: {rec}")
    if res["proper_nouns_excluded"]:
        lines.append(f"Proper nouns excluded: {', '.join(res['proper_nouns_excluded'][:15])}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze English text readability and i+1 coverage")
    parser.add_argument("--file", default="-", help="Path to text file, or '-' for stdin")
    parser.add_argument("--level", help="Target level (A1-C2 or Chinese/exam alias); overrides profile level")
    parser.add_argument("--vocab-size", type=int, help="Estimated reading vocab size (500-25000); overrides level cutoff")
    parser.add_argument("--profile", help="Profile id to load level and known/stumbled words from")
    parser.add_argument("--config-dir", help="Override profile config dir")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args()

    if args.file == "-":
        raw = sys.stdin.read()
    else:
        raw = Path(args.file).expanduser().read_text(encoding="utf-8")

    cfg_dir = profile_mgr.get_config_dir(args.config_dir)
    prof = profile_mgr.load_profile(cfg_dir, args.profile) if (args.profile or cfg_dir.exists()) else None

    if args.vocab_size is not None:
        vocab_size = args.vocab_size
        level = args.level or profile_mgr.vocab_size_to_cefr(args.vocab_size)
    elif args.level:
        level = args.level
        vocab_size = None
    elif prof:
        level = prof["level"]
        vocab_size = prof.get("vocab_size")
    else:
        level = "B2"
        vocab_size = None
    known = set(prof.get("known_words", [])) if prof else set()
    stumbled = prof.get("stumbled_words", {}) if prof else {}
    threshold = int(prof.get("short_word_threshold", 400)) if prof else 400

    try:
        res = analyze_text(
            raw,
            level=level,
            known_words=known,
            stumbled_words=stumbled,
            short_word_threshold=threshold,
            vocab_size=vocab_size,
        )
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    if prof:
        res["profile_id"] = prof["id"]
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(_format_human(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
