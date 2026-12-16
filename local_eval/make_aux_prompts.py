"""Build exam-style Q1-Q4 prompts for the *training-set* circuits (never P01-P12).

Used for two things when fine-tuning the Thinking variant:
  replay  - prompts on training circuits; the base model's own opening reasoning is
            recorded and mixed into training so the adapter keeps thinking on
            prompts that are not Q0.
  probe   - prompts on validation circuits with solved keys, to check before the
            long benchmark run that reasoning on non-Q0 prompts still works.
"""
import argparse
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent / "benchmark" if not (HERE.parent / "inputs").is_dir() else HERE.parent
sys.path.insert(0, str(BENCH / "tools"))
from designs import EDGES  # noqa: E402
import physics  # noqa: E402

NETLIST_MARK = "\n\nSPICE netlist:\n"


def templates(prompt_file):
    """Lead text and question wording taken verbatim from the team's P01 prompts."""
    rows = {}
    for line in Path(prompt_file).read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if r["case"] == "P01":
                rows[r["question"]] = r["prompt"].split(NETLIST_MARK)[0]
    lead = rows["Q1"].rsplit("\n\nQ1.", 1)[0]
    return lead, {q: rows[q].rsplit("\n\n", 1)[1] for q in rows}


def netlist_of(row):
    m = row["meta"]
    fmt = lambda v: str(int(v)) if float(v).is_integer() else str(v)
    lines = [row["id"], f"V1 IN 0 PULSE(0 {fmt(m['high_v'])} 0 1n 1n 5 10)"]
    for i, (edge, val) in enumerate(m["resistors"], 1):
        a, b = EDGES[edge]
        lines.append(f"R{i} {a} {b} {fmt(val)}k")
    a, b = EDGES[m["capacitor"][0]]
    lines.append(f"C1 {a} {b} {fmt(m['capacitor'][1])}u")
    lines.append(".end")
    return "\n".join(lines)


def build(row, question, fmt, lead, qtext, rng):
    net = netlist_of(row)
    circ = physics.read_netlist(net)
    double = f"R{rng.randint(1, 4)}"
    text = qtext[question]
    if question == "Q4":
        text = text.replace("only R4 is doubled", f"only {double} is doubled")
        assert double in text
    prompt = f"{lead}\n\n{text}"
    if fmt == "netlist":
        prompt += NETLIST_MARK + net
    on_out = sorted(ref for ref, (p, q, _) in list(circ.resistors.items()) + [("C1", circ.capacitor)]
                    if "OUT" in (p, q))
    sol = physics.solve(circ)
    gap = sol["settled_v"] - sol["initial_v"]
    key = {"Q1": on_out, "Q3_V": sol["settled_v"], "Q4_ms": physics.solve(circ, double)["tau_ms"], "double": double,
           "Q2": {"direction": "upward" if gap > 0 else "downward"} if abs(gap) > 1e-6 else None,
           "connections": {ref: [a, b] for ref, (a, b, _) in list(circ.resistors.items()) + [("C1", circ.capacitor)]},
           "values": dict({ref: f"{v:g} kΩ" for ref, (_, _, v) in circ.resistors.items()}, C1=f"{circ.capacitor[2]:g} µF"),
           "high_v": circ.high}
    return dict(id=f"{row['id']}_{question}_{fmt}", case=row["id"], question=question, format=fmt,
                image=row["image"], prompt=prompt, key=key)


def connections_opening(key):
    """The start of a worked solution: every part with its value and two nodes, then the next heading."""
    lines = ["### Circuit connections", "", f"- V1 (0 → {key['high_v']:g} V step): IN – 0"]
    for ref in ("R1", "R2", "R3", "R4", "C1"):
        a, b = key["connections"][ref]
        lines.append(f"- {ref} ({key['values'][ref]}): {a} – {b}")
    return "\n".join(lines) + "\n\n### Assumptions\n\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-root", required=True)
    ap.add_argument("--prompt-file", required=True, help="team prompt file, for the wording")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--n-replay", type=int, default=120)
    ap.add_argument("--n-probe", type=int, default=40)
    ap.add_argument("--n-cf", type=int, default=0, help="number of connection-first training examples")
    ap.add_argument("--all-questions", action="store_true", help="probe covers Q1-Q4 instead of Q3/Q4 only")
    args = ap.parse_args()
    rng = random.Random(6694)
    lead, qtext = templates(args.prompt_file)
    load = lambda f: [json.loads(l) for l in (Path(args.data_root) / f).read_text(encoding="utf-8").splitlines() if l.strip()]
    train, val = load("train_q0.jsonl"), load("val_q0.jsonl")
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    qs, fmts = ["Q1", "Q2", "Q3", "Q4"], ["image", "netlist"]
    replay = [build(train[i], qs[i % 4], fmts[(i // 4) % 2], lead, qtext, rng) for i in range(args.n_replay)]
    if args.all_questions:   # every validation circuit twice: once per format, questions cycling
        probe = []
        for i in range(args.n_probe):
            q = qs[i % 4]
            item = build(val[i % len(val)], q, fmts[(i // len(val)) % 2], lead, qtext, rng)
            if q == "Q2" and item["key"]["Q2"] is None:      # no settling at all: ask Q3 instead
                item = build(val[i % len(val)], "Q3", fmts[(i // len(val)) % 2], lead, qtext, rng)
            probe.append(item)
    else:
        probe = [build(val[i], ["Q3", "Q4"][i % 2], fmts[(i // 2) % 2], lead, qtext, rng) for i in range(args.n_probe)]
    # "Connection-first" examples: exam-style prompts on training circuits whose target is the correct
    # connection list that opens the solution (no end token, so the model carries on by itself).
    cf = []
    for j in range(args.n_cf):
        i = args.n_replay + j
        item = build(train[i % len(train)], qs[j % 4], "image" if j % 3 else "netlist", lead, qtext, rng)
        item["target"] = connections_opening(item["key"])
        cf.append(item)
    (out / "connection_first.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in cf), encoding="utf-8")
    print("connection_first.jsonl", len(cf))
    for name, rows in [("replay_prompts.jsonl", replay), ("probe_prompts.jsonl", probe)]:
        (out / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        print(name, len(rows))


if __name__ == "__main__":
    main()
