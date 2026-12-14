"""Run the auxiliary (non-exam) prompts from make_aux_prompts.py against a local server.

`run`   sends every prompt and saves reasoning + answer.
`score` grades probe answers (Q3/Q4) with the same numeric rules as the benchmark and
        reports how often the model still reasons and finishes.
"""
import argparse
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import run_local as rl
import score as sc


def run(args):
    root = Path(args.data_root)
    rows = [json.loads(l) for l in Path(args.prompts).read_text(encoding="utf-8").splitlines() if l.strip()]
    out = Path(args.out)
    done = set()
    if out.exists():
        done = {(json.loads(l)["id"], json.loads(l).get("seed", args.seeds[0]))
                for l in out.read_text(encoding="utf-8").splitlines() if '"error": null' in l}
    rows = [dict(r, seed=s) for r in rows for s in args.seeds if (r["id"], s) not in done]
    rl.SAMPLING.clear()
    rl.SAMPLING.update(json.loads(args.sampling))
    rl.MAX_TOKENS = args.max_tokens
    lock = threading.Lock()

    def one(r):
        if r["format"] == "image":
            content = [{"type": "image_url", "image_url": {"url": rl.data_uri(root / r["image"])}},
                       {"type": "text", "text": r["prompt"]}]
        else:
            content = r["prompt"]
        rec = dict(r, error=None, max_tokens=args.max_tokens)
        try:
            for attempt in range(30):
                try:
                    resp = rl.call(args.base_url, [{"role": "user", "content": content}], r["seed"], 3600)
                    break
                except (OSError, ConnectionError):
                    if attempt == 29:
                        raise
                    time.sleep(10)
            msg = resp["choices"][0]["message"]
            rec.update(response=msg.get("content") or "", reasoning=msg.get("reasoning_content") or "",
                       finish_reason=resp["choices"][0].get("finish_reason"), usage=resp.get("usage"))
        except Exception as exc:
            rec["error"] = repr(exc)
        with lock:
            fp.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fp.flush()

    with out.open("a", encoding="utf-8") as fp, ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(one, rows))
    print("done", args.out)


def degenerate(text):
    """True for the collapse pattern: almost no real words, or one short line repeated."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not lines:
        return True
    words = re.findall(r"[A-Za-z]{3,}", text)
    top = max(lines.count(l) for l in set(lines))
    return len(words) < 30 or top > 0.5 * len(lines)


def score(args):
    rows = [json.loads(l) for l in Path(args.out).read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = [r for r in rows if r["error"] is None]
    n = len(rows)
    ok = {(q, f): [0, 0] for q in ("Q1", "Q2", "Q3", "Q4") for f in ("image", "netlist")}
    for r in rows:
        q = r["question"]
        if q == "Q1":
            s = sc.score_q1(r["response"], {"Q1": r["key"]["Q1"]})[0]
        elif q == "Q2":
            s = sc.score_q2(r["response"], {"Q2": r["key"]["Q2"]})[0]
        elif q == "Q3":
            s = sc.score_numeric(r["response"], r["key"]["Q3_V"], 0.01, {"V": 1, "mV": 1e-3, "volts": 1, "volt": 1})[0]
        else:
            s = sc.score_numeric(r["response"], r["key"]["Q4_ms"], 0.005,
                                 {"ms": 1, "milliseconds": 1, "millisecond": 1, "s": 1e3, "seconds": 1e3,
                                  "µs": 1e-3, "us": 1e-3, "microseconds": 1e-3})[0]
        if r["finish_reason"] == "length":
            s = 0
        ok[(q, r["format"])][0] += s
        ok[(q, r["format"])][1] += 1
    ok = {k: v for k, v in ok.items() if v[1]}
    toks = sorted((r.get("usage") or {}).get("completion_tokens", 0) for r in rows)
    print(f"answers: {n}")
    print(f"has reasoning block: {sum(bool(r['reasoning'].strip()) for r in rows)}/{n}")
    print(f"finished (not cut at the cap): {sum(r['finish_reason'] == 'stop' for r in rows)}/{n}")
    print(f"degenerate output: {sum(degenerate(r['response']) for r in rows)}/{n}")
    print(f"median tokens: {toks[n // 2] if n else None}")
    for k, (a, b) in sorted(ok.items()):
        print(f"{k[0]} {k[1]}: {a}/{b}")
    for f in ("image", "netlist"):
        sub = [v for k, v in ok.items() if k[1] == f]
        print(f"{f} total: {sum(a for a, _ in sub)}/{sum(b for _, b in sub)}")
    print(f"total correct: {sum(a for a, _ in ok.values())}/{sum(b for _, b in ok.values())}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["run", "score"])
    ap.add_argument("--base-url", default="http://127.0.0.1:18282")
    ap.add_argument("--prompts")
    ap.add_argument("--data-root")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-tokens", type=int, default=20000)
    ap.add_argument("--seeds", nargs="+", type=int, default=[1])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--sampling", default='{"temperature":1.0,"top_p":0.95,"top_k":20,"repeat_penalty":1.0,"presence_penalty":0.0}')
    a = ap.parse_args()
    run(a) if a.command == "run" else score(a)
