"""Send benchmark requests to a local OpenAI-compatible server (llama-server).

One stateless request per (case, question, condition, seed). Every response is
appended to a JSONL file as it arrives, so an interrupted run can be resumed.
"""
import argparse
import base64
import csv
import datetime
import http.client
import json
import random
import re
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Inside the benchmark repo this folder sits at the repo root; standalone, the repo is cloned beside it.
BENCH = HERE.parent if (HERE.parent / "inputs").is_dir() else HERE.parent / "benchmark"
CASES = [f"P{i:02d}" for i in range(1, 13)]
QUESTIONS = ["Q1", "Q2", "Q3", "Q4"]
# image / netlist: the two protocol formats.  ablation: small-junction image.
# noinput: question only (guessing baseline).  transcribe: image -> netlist probe.
CONDITIONS = ["image", "netlist", "ablation", "noinput", "transcribe"]

TRANSCRIBE_PROMPT = (
    "Write the complete SPICE netlist for the circuit in this schematic. Use the "
    "node names shown in the drawing and 0 for ground. Give one line per component "
    "with its label, its two nodes and its value. Output only the netlist."
)

# Vendor-recommended "VL" generation settings from the Qwen3-VL-8B-Instruct model card.
SAMPLING = dict(temperature=0.7, top_p=0.8, top_k=20, repeat_penalty=1.0,
                presence_penalty=1.5)
MAX_TOKENS = 4096

PILOT_FIELDS = ["case", "question", "format", "model_slot", "model_version",
                "date_time_zone", "interface_settings", "raw_response", "score",
                "evidence_or_retry_note"]


def load_case(case):
    text = (BENCH / "inputs" / case / "questions.md").read_text(encoding="utf-8")
    instruction = next(p.strip() for p in text.split("\n\n")
                       if p.strip().startswith("Use only the supplied circuit"))
    questions = {f"Q{n}": q.strip()
                 for n, q in re.findall(r"\*\*Q(\d)\.\*\*\s*(.+)", text)}
    assert set(questions) == set(QUESTIONS), case
    return instruction, questions


def data_uri(path):
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


PROMPTS = {}  # (case, question) -> team-supplied netlist prompt, when --prompt-file is used
NETLIST_MARK = "\n\nSPICE netlist:\n"


def load_prompt_file(path):
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            assert NETLIST_MARK in row["prompt"], row["id"]
            PROMPTS[(row["case"], row["question"])] = row["prompt"]


def build_messages(case, question, condition):
    if PROMPTS and condition != "transcribe":
        full = PROMPTS[(case, question)]
        if condition == "netlist":      # the team's prompt, byte for byte
            return [{"role": "user", "content": full}], full
        text = full.split(NETLIST_MARK)[0]  # same wording, netlist block removed
        if condition == "noinput":
            return [{"role": "user", "content": text}], text
        folder = "ablations" if condition == "ablation" else "inputs"
        name = "small-junctions.png" if condition == "ablation" else "schematic.png"
        img = BENCH / folder / case / name
        return [{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": data_uri(img)}},
            {"type": "text", "text": text}]}], text
    instruction, questions = load_case(case)
    if condition == "transcribe":
        text = TRANSCRIBE_PROMPT
    else:
        text = f"{instruction}\n\n{questions[question]}"
    if condition in ("image", "transcribe"):
        img = BENCH / "inputs" / case / "schematic.png"
    elif condition == "ablation":
        img = BENCH / "ablations" / case / "small-junctions.png"
    else:
        img = None
    if img is not None:
        content = [{"type": "image_url", "image_url": {"url": data_uri(img)}},
                   {"type": "text", "text": text}]
    elif condition == "netlist":
        netlist = (BENCH / "inputs" / case / "circuit.cir").read_text(encoding="utf-8")
        content = f"{netlist.rstrip()}\n\n{text}"
    else:
        content = text
    return [{"role": "user", "content": content}], text


def plan(cases, conditions, seeds, questions=None):
    rows = []
    for case in cases:
        for cond in conditions:
            qs = ["T"] if cond == "transcribe" else (questions or QUESTIONS)
            for q in qs:
                for seed in seeds:
                    rows.append((case, q, cond, seed))
    random.Random(6694).shuffle(rows)
    return rows


def call(base_url, messages, seed, timeout):
    body = dict(messages=messages, seed=seed, max_tokens=MAX_TOKENS,
                cache_prompt=False, stream=False, **SAMPLING)
    req = urllib.request.Request(base_url.rstrip("/") + "/v1/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def run(args):
    out = Path(args.out)
    done = set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("error") is None:
                done.add((r["case"], r["question"], r["condition"], r["seed"]))
    rows = [r for r in plan(args.cases, args.conditions, args.seeds, args.questions) if r not in done]
    if args.truncated_from:  # rerun only requests that hit the token cap in an earlier file
        cut = set()
        for line in Path(args.truncated_from).read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("error") is None and r.get("finish_reason") == "length":
                cut.add((r["case"], r["question"], r["condition"], r["seed"]))
        rows = [r for r in rows if r in cut]
    print(f"{len(done)} already done, {len(rows)} to run", flush=True)
    lock = threading.Lock()
    counter = [0]

    def one(row):
        case, q, cond, seed = row
        messages, prompt_text = build_messages(case, q, cond)
        rec = dict(case=case, question=q, condition=cond, seed=seed,
                   model=args.model_tag, prompt_text=prompt_text,
                   sampling=SAMPLING, max_tokens=MAX_TOKENS,
                   started=datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                   error=None)
        try:
            for attempt in range(60):  # ride out short link drops instead of logging a failure
                try:
                    resp = call(args.base_url, messages, seed, args.timeout)
                    break
                except (urllib.error.URLError, ConnectionError, http.client.RemoteDisconnected):
                    if attempt == 59:
                        raise
                    time.sleep(10)
            choice = resp["choices"][0]
            rec.update(response=choice["message"].get("content") or "",
                       reasoning=choice["message"].get("reasoning_content") or "",
                       finish_reason=choice.get("finish_reason"),
                       usage=resp.get("usage"), timings=resp.get("timings"),
                       server_model=resp.get("model"))
        except Exception as exc:  # logged as a technical failure; rerun retries it
            rec["error"] = repr(exc)
        with lock:
            counter[0] += 1
            fp.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fp.flush()
            u = rec.get("usage") or {}
            print(f"[{counter[0]}/{len(rows)}] {case} {q} {cond} s{seed} "
                  f"prompt={u.get('prompt_tokens')} out={u.get('completion_tokens')} "
                  f"{rec.get('finish_reason') or rec['error']}", flush=True)

    with out.open("a", encoding="utf-8") as fp:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(one, rows))


def export(args):
    """Write one pilot.py-compatible CSV per seed (image and netlist rows only)."""
    recs = [json.loads(l) for l in Path(args.out).read_text(encoding="utf-8").splitlines()]
    recs = [r for r in recs if r["error"] is None and r["condition"] in ("image", "netlist")]
    scores = {}
    if args.scores and Path(args.scores).exists():
        for row in csv.DictReader(Path(args.scores).open(encoding="utf-8")):
            scores[(row["case"], row["question"], row["condition"], int(row["seed"]))] = row
    for seed in sorted({r["seed"] for r in recs}):
        path = Path(args.csv_dir) / f"{args.model_tag}-seed{seed}.csv"
        with path.open("w", newline="", encoding="utf-8") as fp:
            w = csv.writer(fp, lineterminator="\n")
            w.writerow(PILOT_FIELDS)
            for r in recs:
                if r["seed"] != seed:
                    continue
                s = scores.get((r["case"], r["question"], r["condition"], seed), {})
                settings = json.dumps(dict(r["sampling"], seed=seed,
                                           max_tokens=r["max_tokens"], runtime="llama-server"))
                w.writerow([r["case"], r["question"], r["condition"], args.model_tag,
                            r.get("server_model") or "", r["started"], settings,
                            r["response"] or "[no final answer: token cap reached]",
                            s.get("score", ""), s.get("note", "")])
        print("wrote", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["run", "export"])
    ap.add_argument("--base-url", default="http://127.0.0.1:8080")
    ap.add_argument("--model-tag", default="qwen3vl8b-q8")
    ap.add_argument("--out", default=str(HERE / "results" / "qwen3vl8b.jsonl"))
    ap.add_argument("--cases", nargs="+", default=CASES)
    ap.add_argument("--conditions", nargs="+", default=CONDITIONS, choices=CONDITIONS)
    ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3, 4, 5])
    ap.add_argument("--timeout", type=float, default=1800)
    ap.add_argument("--scores", default=str(HERE / "results" / "qwen3vl8b-scores.csv"))
    ap.add_argument("--csv-dir", default=str(HERE / "results"))
    ap.add_argument("--workers", type=int, default=1, help="parallel requests (match server slots)")
    ap.add_argument("--questions", nargs="+", choices=QUESTIONS, help="subset of questions")
    ap.add_argument("--sampling", help="JSON object replacing the default sampling settings")
    ap.add_argument("--max-tokens", type=int, help="override the output-token cap")
    ap.add_argument("--truncated-from", help="only rerun requests cut off at the cap in this JSONL")
    ap.add_argument("--prompt-file", help="JSONL of team prompts (id, case, question, format, prompt)")
    a = ap.parse_args()
    if a.prompt_file:
        load_prompt_file(a.prompt_file)
    if a.max_tokens:
        MAX_TOKENS = a.max_tokens
    if a.sampling:
        SAMPLING.clear()
        SAMPLING.update(json.loads(a.sampling))
    run(a) if a.command == "run" else export(a)
