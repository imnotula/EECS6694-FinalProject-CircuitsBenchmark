"""Score local-model responses against team/keys.json using docs/protocol.md rules.

Automatic scores are proposals. Q1/Q3/Q4 zeros and anything flagged "review"
are meant to be read by a person; Q2 always needs two human graders.
Manual decisions go in an overrides CSV (case,question,condition,seed,score,note)
and take precedence over the automatic score.
"""
import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Inside the benchmark repo this folder sits at the repo root; standalone, the repo is cloned beside it.
BENCH = HERE.parent if (HERE.parent / "inputs").is_dir() else HERE.parent / "benchmark"
KEYS = json.loads((BENCH / "team" / "keys.json").read_text(encoding="utf-8"))

NUM = r"(-?\d+(?:\.\d+)?)(?:\s*(?:×|x|\*|\\times|\\cdot)\s*10\s*\^?\s*\{?\s*(-?\d+)\s*\}?)?"
UP = r"\b(upward|upwards|rises?|rising|increas\w+|up)\b"
DOWN = r"\b(downward|downwards|falls?|falling|decreas\w+|decay\w*|down|drops?)\b"


def clean(text):
    """Flatten Markdown and LaTeX so units sit next to their numbers."""
    t = text
    t = re.sub(r"\\(?:text|mathrm|mathbf|boxed|textbf)\s*\{([^{}]*)\}", r"\1", t)
    t = t.replace("\\mu", "µ").replace("μ", "µ").replace("\\Omega", "Ω")
    t = re.sub(r"\\[,;:! ]", " ", t)
    t = re.sub(r"[$*`]", "", t)
    t = t.replace("~", " ")  # LaTeX non-breaking space between a number and its unit
    t = t.replace("\\approx", "≈").replace("\\,", " ")
    return t


def numbers_with_unit(text, units):
    """Return [(value_in_base_unit, raw)] for numbers followed by one of units{name: factor}."""
    alt = "|".join(sorted(map(re.escape, units), key=len, reverse=True))
    out = []
    for m in re.finditer(NUM + r"\s*(" + alt + r")(?![A-Za-zµ])", text):
        val = float(m.group(1)) * (10 ** int(m.group(2)) if m.group(2) else 1)
        out.append((val * units[m.group(3)], m.group(0)))
    return out


FINAL = re.compile(r"final\s+answer|\banswer\s*:|\\boxed", re.I)


def final_section(resp):
    """Text from the last 'Final Answer' / 'Answer:' / boxed marker onward, else None.

    Worked solutions mention every component and many intermediate numbers, so the
    stated final answer is what gets scored.
    """
    hits = [m.start() for m in FINAL.finditer(resp)]
    if not hits:
        return None
    # the last marker may be a bare recap line; fall back one marker if it has no content
    for start in reversed(hits):
        if len(resp[start:].strip()) > 20:
            return resp[start:]
    return resp[hits[-1]:]


LABEL = re.compile(r"\b([RCV]\d)\b")
TRAILER = re.compile(r"\n\s*-{3,}|ambiguit|assumption|\bnotes?\b|\bunits?\b", re.I)
OUT_LINE = re.compile(r"[^\n]*(?:directly|terminal|connected)[^\n]*\bOUT\b[^\n]*", re.I)


def norm_labels(text):
    """Upper-case and turn LaTeX subscripts (R_3, C_{1}) into plain labels."""
    return re.sub(r"\b([RCV])\s*_\s*\{?\s*(\d)\s*\}?", r"\1\2", text.upper())


def boxed(resp):
    """Content of the last \\boxed{...}, with balanced braces, or None."""
    i = resp.rfind("\\boxed")
    if i < 0:
        return None, None
    j = resp.find("{", i)
    if j < 0:
        return None, None
    depth, k = 0, j
    while k < len(resp):
        depth += resp[k] == "{"
        depth -= resp[k] == "}"
        if depth == 0:
            return resp[j + 1:k], resp[k + 1:]
        k += 1
    return None, None


def answer_part(sec):
    """The stated answer inside a final section, without trailing notes that name other parts."""
    best = sec
    for m in TRAILER.finditer(sec):
        if LABEL.search(norm_labels(sec[:m.start()])):
            best = sec[:m.start()]
            break
    return best


def score_q1(resp, key):
    want = set(key["Q1"])
    sec = final_section(resp)
    if sec is not None:
        found = set(LABEL.findall(norm_labels(answer_part(sec))))
        if found:
            return int(found == want), "", sorted(found)
    # No labels in the final answer (the model often restates a voltage there):
    # fall back to its last explicit statement of what sits on OUT.
    lines = resp.splitlines()
    for line in reversed(lines):  # an explicit "Answer to Q1: ..." line wins
        if re.search(r"\bQ1\b", line) and ":" in line:
            found = set(LABEL.findall(norm_labels(line.split(":", 1)[1])))
            if found:
                return int(found == want), "fallback", sorted(found)
    for i in range(len(lines) - 1, -1, -1):
        if OUT_LINE.fullmatch(lines[i].strip()) or OUT_LINE.search(lines[i]):
            chunk = "\n".join(lines[i:i + 6])
            found = set(LABEL.findall(norm_labels(answer_part(chunk))))
            if found:
                return int(found == want), "fallback", sorted(found)
    if len(resp) < 300:  # a bare list with no worked solution around it
        found = set(LABEL.findall(norm_labels(resp)))
        return int(found == want), "", sorted(found)
    return 0, "review", []


def score_numeric(resp, ref, abs_tol, units):
    tol = max(abs_tol, 0.01 * abs(ref))
    inner, after = boxed(resp)
    if inner is not None:
        inner_c = clean(inner)
        vals = numbers_with_unit(inner_c, units)
        if vals:
            return int(abs(vals[-1][0] - ref) <= tol), "", "boxed " + vals[-1][1]
        m = re.search(NUM, inner_c)
        alt = "|".join(sorted(map(re.escape, units), key=len, reverse=True))
        u = re.search(r"(?<![A-Za-zµ])(" + alt + r")(?![A-Za-zµ])", clean(after)[:300])
        if m and u:  # e.g. \boxed{1.45} followed by "Units: milliseconds (ms)"
            val = float(m.group(1)) * (10 ** int(m.group(2)) if m.group(2) else 1) * units[u.group(1)]
            return int(abs(val - ref) <= tol), "", f"boxed {m.group(1)} + unit {u.group(1)}"
        if m:  # unit given with the same number just before the box ("is 2.00 ms. \\boxed{2.00}")
            before = clean(resp[:resp.rfind("\\boxed")])[-600:]
            same = [v for v, raw in numbers_with_unit(before, units)
                    if re.match(NUM, raw) and re.match(NUM, raw).group(1) == m.group(1)]
            if same:
                return int(abs(same[-1] - ref) <= tol), "", f"boxed {m.group(1)} + unit stated before"
            return 0, "review", f"boxed {m.group(1)} without unit"
    sec = final_section(resp)
    vals = numbers_with_unit(clean(sec), units) if sec is not None else []
    if not vals:
        vals = numbers_with_unit(clean(resp), units)
        if vals and abs(vals[-1][0] - ref) <= max(abs_tol, 0.01 * abs(ref)):
            return 1, "review", vals[-1][1]
    if not vals:
        return 0, "review", "no number with unit"
    tol = max(abs_tol, 0.01 * abs(ref))
    last_ok = abs(vals[-1][0] - ref) <= tol
    any_ok = any(abs(v - ref) <= tol for v, _ in vals)
    if last_ok:
        return 1, "", vals[-1][1]
    return 0, ("review" if any_ok else ""), vals[-1][1]


def score_q2(resp, key):
    sec = final_section(resp)
    t = clean(sec if sec is not None else resp).lower()
    ups, downs = len(re.findall(UP, t)), len(re.findall(DOWN, t))
    first = re.search(UP + "|" + DOWN, t)
    said = None
    if first:
        said = "upward" if re.fullmatch(UP, first.group(0)) else "downward"
    whole = resp.lower()
    mentions_c = "c1" in whole or "capacitor" in whole
    ok = said == key["Q2"]["direction"] and mentions_c
    return int(ok), "human", f"first={said} up={ups} down={downs}"


def parse_netlist(text):
    parts = {}
    for line in text.splitlines():
        m = re.match(r"\s*([RCV]\d+)\s+(\S+)\s+(\S+)\s+(\S+)", line.strip("`* "), re.I)
        if m:
            norm = lambda n: "0" if n.upper() in ("0", "GND", "GROUND") else n.upper()
            parts[m.group(1).upper()] = (frozenset((norm(m.group(2)), norm(m.group(3)))),
                                         m.group(4))
    return parts


def score_transcription(resp, case):
    ref = parse_netlist((BENCH / "inputs" / case / "circuit.cir").read_text(encoding="utf-8"))
    got = parse_netlist(resp)
    ref = {p: v for p, v in ref.items() if not p.startswith("V")}
    got = {p: v for p, v in got.items() if not p.startswith("V")}
    wrong = [p for p in ref if p not in got or got[p][0] != ref[p][0]]
    extra = [p for p in got if p not in ref]
    ok = not wrong and not extra
    return int(ok), "", "wrong=" + ",".join(wrong + ["+" + e for e in extra])


def auto_score(rec):
    resp, key = rec.get("response") or "", KEYS[rec["case"]]
    if rec.get("finish_reason") == "length" or not resp.strip():
        return 0, "invalid", rec.get("finish_reason") or "empty"
    q = rec["question"]
    if q == "T":
        return score_transcription(resp, rec["case"])
    if q == "Q1":
        s, f, e = score_q1(resp, key)
        return s, f, " ".join(e)
    if q == "Q2":
        return score_q2(resp, key)
    if q == "Q3":
        return score_numeric(resp, key["Q3_V"], 0.01, {"V": 1, "mV": 1e-3, "volts": 1, "volt": 1})
    return score_numeric(resp, key["Q4_ms"], 0.005,
                         {"ms": 1, "milliseconds": 1, "millisecond": 1, "s": 1e3,
                          "seconds": 1e3, "µs": 1e-3, "us": 1e-3, "microseconds": 1e-3})


def load(jsonl, overrides):
    recs = [json.loads(l) for l in Path(jsonl).read_text(encoding="utf-8").splitlines()]
    latest = {}
    for r in recs:  # a retried request replaces an earlier technical failure
        if r["error"] is None:
            latest.setdefault((r["case"], r["question"], r["condition"], r["seed"]), r)
    manual = {}
    if overrides and Path(overrides).exists():
        for row in csv.DictReader(Path(overrides).open(encoding="utf-8")):
            manual[(row["case"], row["question"], row["condition"], int(row["seed"]))] = row
    rows = []
    for k, r in sorted(latest.items()):
        s, flag, note = auto_score(r)
        if k in manual:
            s, flag, note = int(manual[k]["score"]), "manual", manual[k].get("note", "")
        rows.append(dict(case=k[0], question=k[1], condition=k[2], seed=k[3],
                         score=s, flag=flag, note=note))
    return rows


def pct(vals):
    return f"{sum(vals)}/{len(vals)} ({100 * sum(vals) / len(vals):.0f}%)" if vals else "–"


def summarize(rows):
    out = []
    by = defaultdict(list)
    for r in rows:
        by[(r["condition"], r["question"])].append(r["score"])
    conds = [c for c in ["netlist", "image", "ablation", "noinput"] if any(k[0] == c for k in by)]
    out.append("### Accuracy by question and condition (all seeds)\n")
    out.append("| Question | " + " | ".join(conds) + " |")
    out.append("| --- |" + " ---: |" * len(conds))
    for q in ["Q1", "Q2", "Q3", "Q4"]:
        out.append(f"| {q} | " + " | ".join(pct(by[(c, q)]) for c in conds) + " |")
    out.append("| Q2–Q4 | " + " | ".join(
        pct([s for q in ["Q2", "Q3", "Q4"] for s in by[(c, q)]]) for c in conds) + " |")

    item = defaultdict(list)
    for r in rows:
        item[(r["case"], r["question"], r["condition"])].append(r["score"])
    maj = {k: int(sum(v) * 2 > len(v)) for k, v in item.items()}

    def pairs(a, b, title, labels):
        out.append(f"\n### {title} (per-item majority over seeds)\n")
        out.append("| Question | " + " | ".join(labels) + " |")
        out.append("| --- |" + " ---: |" * 4)
        for q in ["Q1", "Q2", "Q3", "Q4"]:
            c = [0, 0, 0, 0]
            for case in KEYS:
                if (case, q, a) in maj and (case, q, b) in maj:
                    c[[(1, 1), (1, 0), (0, 1), (0, 0)].index((maj[(case, q, a)], maj[(case, q, b)]))] += 1
            out.append(f"| {q} | " + " | ".join(map(str, c)) + " |")

    if "image" in conds and "netlist" in conds:
        pairs("image", "netlist", "Matched pairs, image vs netlist",
              ["both right", "image only", "netlist only", "both wrong"])
    if "image" in conds and "ablation" in conds:
        pairs("image", "ablation", "Junction-dot ablation, baseline vs small dots",
              ["both right", "right → wrong", "wrong → right", "both wrong"])

    tr = [r for r in rows if r["question"] == "T"]
    if tr:
        out.append("\n### Image → netlist transcription\n")
        out.append(f"Fully correct: {pct([r['score'] for r in tr])}\n")
        out.append("| Case | correct / seeds | components wrong (count over seeds) |")
        out.append("| --- | ---: | --- |")
        for case in KEYS:
            cr = [r for r in tr if r["case"] == case]
            if not cr:
                continue
            miss = defaultdict(int)
            for r in cr:
                for p in filter(None, r["note"].replace("wrong=", "").split(",")):
                    miss[p] += 1
            out.append(f"| {case} | {sum(r['score'] for r in cr)}/{len(cr)} | "
                       + ", ".join(f"{p}×{n}" for p, n in sorted(miss.items())) + " |")

    flags = defaultdict(int)
    for r in rows:
        flags[r["flag"] or "auto"] += 1
    out.append("\n### Scoring status\n")
    out.append(", ".join(f"{k}: {v}" for k, v in sorted(flags.items())))
    return "\n".join(out)


def selftest():
    """The key's own answers must score 1 and perturbed answers 0."""
    n = 0
    for case, key in KEYS.items():
        base = dict(case=case, finish_reason="stop")
        good = {"Q1": ", ".join(key["Q1"]),
                "Q2": f"OUT settles {key['Q2']['direction']} because C1 holds its voltage.",
                "Q3": f"The settled voltage is **{key['Q3_V']:.3g} V**.",
                "Q4": f"$\\tau = {key['Q4_ms']:.3g}\\,\\text{{ms}}$"}
        other = "upward" if key["Q2"]["direction"] == "downward" else "downward"
        bad = {"Q1": ", ".join(key["Q1"][:-1]) or "V1",
               "Q2": f"OUT settles {other} because C1 charges.",
               "Q3": f"{key['Q3_V'] * 1.05:.4g} V", "Q4": f"{key['Q4_ms'] * 1.05:.4g} ms"}
        for q in good:
            assert auto_score(dict(base, question=q, response=good[q]))[0] == 1, (case, q, "good")
            assert auto_score(dict(base, question=q, response=bad[q]))[0] == 0, (case, q, "bad")
            n += 2
        net = (BENCH / "inputs" / case / "circuit.cir").read_text(encoding="utf-8")
        assert auto_score(dict(base, question="T", response=net))[0] == 1
        assert auto_score(dict(base, question="T", response=net.replace("R1 ", "R9 ")))[0] == 0
        # seconds must convert to milliseconds
        secs = f"{key['Q4_ms'] / 1000:.3g} s" if key["Q4_ms"] >= 1 else None
        if secs:
            assert auto_score(dict(base, question="Q4", response=secs))[0] == 1, (case, secs)
        n += 2
    print(f"selftest passed ({n} checks)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["score", "selftest"])
    ap.add_argument("--jsonl", default=str(HERE / "results" / "qwen3vl8b.jsonl"))
    ap.add_argument("--overrides", default=str(HERE / "results" / "qwen3vl8b-overrides.csv"))
    ap.add_argument("--scores", default=str(HERE / "results" / "qwen3vl8b-scores.csv"))
    a = ap.parse_args()
    if a.command == "selftest":
        selftest()
    else:
        rows = load(a.jsonl, a.overrides)
        with Path(a.scores).open("w", newline="", encoding="utf-8") as fp:
            w = csv.DictWriter(fp, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        print(summarize(rows))
