"""Connectivity reconstruction: schematic image -> JSON of every resistor and capacitor.

`run` sends the fixed prompt with one schematic per request and appends each
response to a JSONL file (reruns retry only what is missing).
`score` compares the returned JSON with the reference netlist.
"""
import argparse
import csv
import datetime
import json
import re
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import run_local as rl

HERE = Path(__file__).resolve().parent
BENCH = rl.BENCH

PROMPT = """Given the circuit schematic, reconstruct its complete
electrical connectivity.

For every resistor and capacitor, identify:

1. Component reference label
2. Component value
3. First endpoint node
4. Second endpoint node

Use IN, X, OUT and 0 where applicable.
Nodes connected by uninterrupted wires must share
the same node identifier.

Do not calculate voltages or time constants.
Do not simplify the circuit.

Return only a JSON object in the following format:

{
  "R1": {"nodes": ["IN", "X"], "value": "2k"},
  "R2": {"nodes": ["X", "0"], "value": "4k"}
}"""

DATASET = {}  # id -> (image path, reference) when --dataset points at a Q0-format JSONL

IMAGES = {"schematic": lambda c: DATASET[c][0] if c in DATASET else BENCH / "inputs" / c / "schematic.png",
          "small-junctions": lambda c: BENCH / "ablations" / c / "small-junctions.png",
          "net-labels": lambda c: BENCH / "ablations" / c / "net-labels.png"}


def load_dataset(path):
    """Use a Q0-format JSONL (id, image, messages) as the set of circuits instead of P01-P12."""
    root = Path(path).parent
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            obj = json.loads(row["messages"][1]["content"][0]["text"])
            ref = {k: (frozenset(node(n) for n in v["nodes"]), value_of(v["value"])) for k, v in obj.items()}
            DATASET[row["id"]] = (root / row["image"], ref)
    return list(DATASET)


# ---------------------------------------------------------------- run

def run(args):
    out = Path(args.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("error") is None:
                done.add((r["case"], r["image"], r["seed"]))
    rows = [(c, im, s) for c in args.cases for im in args.images for s in args.seeds
            if (c, im, s) not in done]
    print(f"{len(done)} already done, {len(rows)} to run", flush=True)
    lock, n = threading.Lock(), [0]
    sampling = json.loads(args.sampling)
    rl.SAMPLING.clear()
    rl.SAMPLING.update(sampling)
    rl.MAX_TOKENS = args.max_tokens

    def one(row):
        case, image, seed = row
        messages = [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": rl.data_uri(IMAGES[image](case))}},
            {"type": "text", "text": PROMPT}]}]
        rec = dict(case=case, image=image, seed=seed, model=args.model_tag, prompt_text=PROMPT,
                   sampling=sampling, max_tokens=args.max_tokens, error=None,
                   started=datetime.datetime.now().astimezone().isoformat(timespec="seconds"))
        try:
            for attempt in range(30):
                try:
                    resp = rl.call(args.base_url, messages, seed, args.timeout)
                    break
                except (OSError, ConnectionError):
                    if attempt == 29:
                        raise
                    time.sleep(10)
            msg = resp["choices"][0]["message"]
            rec.update(response=msg.get("content") or "", reasoning=msg.get("reasoning_content") or "",
                       finish_reason=resp["choices"][0].get("finish_reason"),
                       usage=resp.get("usage"), timings=resp.get("timings"))
        except Exception as exc:
            rec["error"] = repr(exc)
        with lock:
            n[0] += 1
            fp.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fp.flush()
            u = rec.get("usage") or {}
            print(f"[{n[0]}/{len(rows)}] {case} {image} s{seed} out={u.get('completion_tokens')} "
                  f"{rec.get('finish_reason') or rec['error']}", flush=True)

    with out.open("a", encoding="utf-8") as fp, ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(one, rows))


# ---------------------------------------------------------------- score

SI = {"k": 1e3, "K": 1e3, "m": 1e-3, "u": 1e-6, "µ": 1e-6, "μ": 1e-6, "n": 1e-9, "p": 1e-12, "M": 1e6}


def value_of(text):
    """'2k', '2 kΩ', '1.5uF', '1 µF', 2000 -> float in ohms or farads; None if unreadable."""
    if isinstance(text, (int, float)):
        return float(text)
    m = re.match(r"\s*(-?\d+(?:\.\d+)?)\s*([kKmMuµμnp]?)", str(text))
    if not m:
        return None
    return float(m.group(1)) * SI.get(m.group(2), 1.0)


def node(name):
    n = str(name).strip().upper()
    return "0" if n in ("0", "GND", "GROUND", "NODE 0", "NODE0") else n


def reference(case):
    if case in DATASET:
        return DATASET[case][1]
    ref = {}
    for line in (BENCH / "inputs" / case / "circuit.cir").read_text(encoding="utf-8").splitlines():
        m = re.match(r"([RC]\d+)\s+(\S+)\s+(\S+)\s+(\S+)", line)
        if m:
            ref[m.group(1)] = (frozenset((node(m.group(2)), node(m.group(3)))), value_of(m.group(4)))
    return ref


def parse_json(resp):
    text = re.sub(r"```(?:json)?", "", resp)
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b <= a:
        return None
    try:
        obj = json.loads(text[a:b + 1])
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


def grade(rec):
    """Per-component result for one response."""
    ref = reference(rec["case"])
    obj = parse_json(rec.get("response") or "")
    if rec.get("finish_reason") == "length" or obj is None:
        return dict(valid=False, parts={p: dict(nodes_ok=False, value_ok=False, got=None) for p in ref}, extra=[])
    parts = {}
    got_all = {str(k).strip().upper(): v for k, v in obj.items()}
    for p, (nodes, val) in ref.items():
        g = got_all.get(p)
        if not isinstance(g, dict) or not isinstance(g.get("nodes"), list) or len(g["nodes"]) != 2:
            parts[p] = dict(nodes_ok=False, value_ok=False, got=None)
            continue
        gn = frozenset(node(x) for x in g["nodes"])
        gv = value_of(g.get("value"))
        parts[p] = dict(nodes_ok=(gn == nodes and len(gn) == 2),
                        value_ok=(gv is not None and abs(gv - val) <= 1e-9 + 1e-6 * abs(val)),
                        got="-".join(sorted(node(x) for x in g["nodes"])))
    extra = sorted(k for k in got_all if k not in ref)
    return dict(valid=True, parts=parts, extra=extra)


def score(args):
    recs = {}
    for line in Path(args.out).read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r.get("error") is None:
            recs.setdefault((r["case"], r["image"], r["seed"]), r)
    rows, out = [], []
    for (case, image, seed), r in sorted(recs.items()):
        g = grade(r)
        ref = reference(case)
        wrong = [p for p in ref if not g["parts"][p]["nodes_ok"]]
        rows.append(dict(case=case, image=image, seed=seed, valid_json=int(g["valid"]),
                         nodes_correct=len(ref) - len(wrong), parts=len(ref),
                         values_correct=sum(g["parts"][p]["value_ok"] for p in ref),
                         all_nodes_correct=int(not wrong and not g["extra"] and g["valid"]),
                         wrong=" ".join(f"{p}:{g['parts'][p]['got'] or 'missing'}" for p in wrong),
                         extra=" ".join(g["extra"]),
                         finish_reason=r.get("finish_reason"),
                         tokens=(r.get("usage") or {}).get("completion_tokens")))
    with Path(args.scores).open("w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(fp, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    for image in sorted({r["image"] for r in rows}):
        sub = [r for r in rows if r["image"] == image]
        n = len(sub)
        out.append(f"### {image} ({n} responses)\n")
        out.append(f"- Valid JSON: {sum(r['valid_json'] for r in sub)}/{n}")
        out.append(f"- Whole circuit correct (all five parts, no extras): {sum(r['all_nodes_correct'] for r in sub)}/{n}")
        tot = sum(r["parts"] for r in sub)
        out.append(f"- Component connections correct: {sum(r['nodes_correct'] for r in sub)}/{tot}")
        out.append(f"- Component values correct: {sum(r['values_correct'] for r in sub)}/{tot}\n")
        out.append("| Case | whole circuit correct / seeds | connections correct | wrong connections (model's nodes × count) |")
        out.append("| --- | ---: | ---: | --- |")
        for case in (sorted({r["case"] for r in sub}) if not DATASET else []):
            cs = [r for r in sub if r["case"] == case]
            if not cs:
                continue
            miss = Counter(w for r in cs for w in r["wrong"].split())
            ref = reference(case)
            detail = ", ".join(f"{k} ×{v}" for k, v in sorted(miss.items()))
            out.append(f"| {case} | {sum(r['all_nodes_correct'] for r in cs)}/{len(cs)} | "
                       f"{sum(r['nodes_correct'] for r in cs)}/{sum(r['parts'] for r in cs)} | {detail} |")
        by_part = defaultdict(lambda: [0, 0])
        for r in sub:
            ref = reference(r["case"])
            bad = {w.split(":")[0] for w in r["wrong"].split()}
            for p in ref:
                by_part[p][1] += 1
                by_part[p][0] += p not in bad
        out.append("\nBy component: " + ", ".join(f"{p} {a}/{b}" for p, (a, b) in sorted(by_part.items())) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["run", "score"])
    ap.add_argument("--base-url", default="http://127.0.0.1:8080")
    ap.add_argument("--model-tag", default="qwen3vl8b-thinking-q8")
    ap.add_argument("--out", default=str(HERE / "results" / "connectivity-qwen3vl8b-thinking.jsonl"))
    ap.add_argument("--scores", default=str(HERE / "results" / "connectivity-qwen3vl8b-thinking-scores.csv"))
    ap.add_argument("--cases", nargs="+", default=rl.CASES)
    ap.add_argument("--images", nargs="+", default=["schematic"], choices=list(IMAGES))
    ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3, 4, 5])
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--max-tokens", type=int, default=20000)
    ap.add_argument("--timeout", type=float, default=7200)
    ap.add_argument("--sampling", default='{"temperature":1.0,"top_p":0.95,"top_k":20,"repeat_penalty":1.0,"presence_penalty":0.0}')
    ap.add_argument("--bench", help="folder holding inputs/ and ablations/ (default: the P-series repo root)")
    ap.add_argument("--dataset", help="Q0-format JSONL to use instead of the 12 benchmark circuits")
    a = ap.parse_args()
    if a.bench:
        BENCH = Path(a.bench)
    if a.dataset:
        ids = load_dataset(a.dataset)
        if a.cases == rl.CASES:
            a.cases = ids
    run(a) if a.command == "run" else score(a)
