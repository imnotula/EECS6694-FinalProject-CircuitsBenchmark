"""Fine-tune a LoRA adapter on the image -> connectivity JSON (Q0) training set.

Only the language model's attention and MLP projections get adapters; the vision
tower and projector stay frozen, so the existing mmproj GGUF remains valid.
Loss is computed on the assistant answer only.
"""
import argparse
import json
import math
import random
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

TARGET = r".*language_model.*\.(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)"


def load_rows(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def encode(processor, row, root, answer_prefix, device, with_answer=True):
    """Tokenise one example; labels are -100 everywhere except the answer."""
    image = Image.open(Path(root) / row["image"]).convert("RGB")
    user = [{"role": "user", "content": [{"type": "image"},
                                         {"type": "text", "text": row["messages"][0]["content"][1]["text"]}]}]
    prompt = processor.apply_chat_template(user, add_generation_prompt=True, tokenize=False)
    answer = row["messages"][1]["content"][0]["text"]
    target = answer_prefix + answer + "<|im_end|>\n"
    text = prompt + (target if with_answer else "")
    enc = processor(text=[text], images=[image], return_tensors="pt")
    n_prompt = processor(text=[prompt], images=[image], return_tensors="pt")["input_ids"].shape[1]
    labels = enc["input_ids"].clone()
    labels[:, :n_prompt] = -100
    enc = {k: v.to(device) for k, v in enc.items()}
    return enc, labels.to(device), n_prompt, answer


def encode_replay(processor, row, root, device):
    """A non-Q0 prompt followed by the start of the base model's own reasoning (no end token)."""
    content = [{"type": "text", "text": row["prompt"]}]
    images = None
    if row["format"] == "image":
        content.insert(0, {"type": "image"})
        images = [Image.open(Path(root) / row["image"]).convert("RGB")]
    prompt = processor.apply_chat_template([{"role": "user", "content": content}],
                                           add_generation_prompt=True, tokenize=False)
    if row.get("target"):                                # a written target, e.g. a connection list
        target = row["target"]
    else:                                                # the base model's own opening, last word may be cut
        target = (row.get("reasoning") or row.get("response") or "").rsplit(" ", 1)[0]
    enc = processor(text=[prompt + target], images=images, return_tensors="pt")
    n_prompt = processor(text=[prompt], images=images, return_tensors="pt")["input_ids"].shape[1]
    labels = enc["input_ids"].clone()
    labels[:, :n_prompt] = -100
    return {k: v.to(device) for k, v in enc.items()}, labels.to(device)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model-dir", required=True)
    ap.add_argument("--data-root", required=True, help="folder holding train_q0.jsonl, val_q0.jsonl, images/")
    ap.add_argument("--out", required=True)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--alpha", type=int, default=32)
    ap.add_argument("--dropout", type=float, default=0.05)
    ap.add_argument("--grad-accum", type=int, default=8)
    ap.add_argument("--max-image-tokens", type=int, default=4096)
    ap.add_argument("--min-image-tokens", type=int, default=1024)
    ap.add_argument("--empty-think", action="store_true",
                    help="Thinking variant: the target closes an empty <think> block before the JSON")
    ap.add_argument("--max-steps", type=int, help="stop after this many optimizer steps (gentler adapter)")
    ap.add_argument("--replay", help="JSONL of non-Q0 prompts with the base model's own opening reasoning; "
                                     "mixed in so the adapter keeps the model's normal behaviour on other prompts")
    ap.add_argument("--replay-every", type=int, default=3, help="one replay example per this many training examples")
    ap.add_argument("--limit", type=int, help="use only the first N training rows (smoke test)")
    ap.add_argument("--seed", type=int, default=6694)
    args = ap.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    dev = "cuda"

    processor = AutoProcessor.from_pretrained(args.model_dir)
    ip = processor.image_processor
    unit = (ip.patch_size * ip.merge_size) ** 2          # pixels behind one image token
    ip.size = {"shortest_edge": args.min_image_tokens * unit, "longest_edge": args.max_image_tokens * unit}
    if hasattr(ip, "min_pixels"):
        ip.min_pixels, ip.max_pixels = args.min_image_tokens * unit, args.max_image_tokens * unit

    model = AutoModelForImageTextToText.from_pretrained(args.model_dir, dtype=torch.bfloat16, device_map={"": 0})
    model.config.use_cache = False
    model.gradient_checkpointing_enable()
    model = get_peft_model(model, LoraConfig(r=args.rank, lora_alpha=args.alpha, lora_dropout=args.dropout,
                                             target_modules=TARGET, task_type="CAUSAL_LM"))
    model.enable_input_require_grads()
    trainable = [n for n, p in model.named_parameters() if p.requires_grad]
    assert trainable and not any("visual" in n or "vision" in n for n in trainable), "adapter leaked into vision tower"
    n_train = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"trainable params: {n_train/1e6:.1f}M in {len(trainable)} tensors", flush=True)

    train = load_rows(Path(args.data_root) / "train_q0.jsonl")
    val = load_rows(Path(args.data_root) / "val_q0.jsonl")
    if args.limit:
        train, val = train[:args.limit], val[:max(4, args.limit // 4)]

    # In the Thinking variant the generation prompt already opens "<think>\n".
    prefix = "\n</think>\n\n" if args.empty_think else ""
    enc, labels, n_prompt, _ = encode(processor, train[0], args.data_root, prefix, dev)
    n_img = int((enc["input_ids"] == model.config.image_token_id).sum())
    print(f"example: {enc['input_ids'].shape[1]} tokens, {n_img} image tokens, {int((labels != -100).sum())} answer tokens",
          flush=True)
    print("prompt tail:", repr(processor.tokenizer.decode(enc["input_ids"][0, n_prompt - 12:n_prompt])), flush=True)
    print("target head:", repr(processor.tokenizer.decode(enc["input_ids"][0, n_prompt:n_prompt + 14])), flush=True)

    replay = load_rows(args.replay) if args.replay else []
    replay = [r for r in replay if (r.get("target") or r.get("reasoning") or r.get("response") or "").strip()]
    if replay:
        e, lab = encode_replay(processor, replay[0], args.data_root, dev)
        print(f"replay examples: {len(replay)}; first has {e['input_ids'].shape[1]} tokens, "
              f"{int((lab != -100).sum())} reasoning tokens", flush=True)

    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.lr, weight_decay=0.0)
    total = math.ceil(len(train) * args.epochs / args.grad_accum)
    if args.max_steps:
        total = min(total, args.max_steps)
    warm = max(1, int(0.06 * total))
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: (s + 1) / warm if s < warm else 0.5 * (1 + math.cos(math.pi * (s - warm) / max(1, total - warm))))

    def val_loss():
        model.eval()
        tot = 0.0
        with torch.no_grad():
            for row in val:
                e, lab, _, _ = encode(processor, row, args.data_root, prefix, dev)
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    tot += model(**e, labels=lab).loss.item()
        model.train()
        return tot / len(val)

    def greedy_val():
        """Exact-match rate of the parsed JSON on the validation set, greedy decoding."""
        model.eval()
        model.config.use_cache = True
        ok, samples = 0, []
        for row in val:
            e, _, _, answer = encode(processor, row, args.data_root, prefix, dev, with_answer=False)
            with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
                gen = model.generate(**e, max_new_tokens=400, do_sample=False)
            text = processor.tokenizer.decode(gen[0, e["input_ids"].shape[1]:], skip_special_tokens=True)
            body = text.split("</think>")[-1].strip()
            try:
                same = json.loads(body) == json.loads(answer)
            except json.JSONDecodeError:
                same = False
            ok += same
            if len(samples) < 3:
                samples.append(dict(id=row["id"], generated=text, reference=answer))
        model.config.use_cache = False
        model.train()
        return ok, samples

    # Before any update the adapter is a no-op (LoRA B starts at zero), so this is the base model.
    base_loss = val_loss()
    base_ok, base_samples = greedy_val()
    print(f"== before training: val_loss {base_loss:.4f}, val exact match (greedy) {base_ok}/{len(val)}", flush=True)

    log = [dict(epoch=0, val_loss=base_loss, seconds=0)]
    step, t0 = 0, time.time()
    model.train()
    done = False
    n_seen = {"q0": 0, "replay": 0}
    for epoch in range(args.epochs):
        order = list(range(len(train)))
        random.shuffle(order)
        stream = []
        for j, idx in enumerate(order):
            stream.append(("q0", idx))
            if replay and (j + 1) % args.replay_every == 0:
                stream.append(("replay", random.randrange(len(replay))))
        running, seen = 0.0, 0
        for i, (kind, idx) in enumerate(stream, 1):
            if kind == "q0":
                e, lab, _, _ = encode(processor, train[idx], args.data_root, prefix, dev)
            else:
                e, lab = encode_replay(processor, replay[idx], args.data_root, dev)
            n_seen[kind] += 1
            with torch.autocast("cuda", dtype=torch.bfloat16):
                loss = model(**e, labels=lab).loss
            (loss / args.grad_accum).backward()
            running += loss.item()
            seen += 1
            if i % args.grad_accum == 0 or i == len(stream):
                torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 1.0)
                opt.step()
                sched.step()
                opt.zero_grad(set_to_none=True)
                step += 1
                if step % 5 == 0:
                    print(f"epoch {epoch+1} step {step}/{total} train_loss {running/seen:.4f} "
                          f"lr {sched.get_last_lr()[0]:.2e} {time.time()-t0:.0f}s "
                          f"mem {torch.cuda.max_memory_allocated()/2**30:.1f}GB", flush=True)
                    running, seen = 0.0, 0
                if args.max_steps and step >= args.max_steps:
                    done = True
                    break
        vl = val_loss()
        log.append(dict(epoch=epoch + 1, step=step, val_loss=vl, seconds=round(time.time() - t0), examples=dict(n_seen)))
        print(f"== epoch {epoch+1} (step {step}) val_loss {vl:.4f} examples {n_seen}", flush=True)
        if done:
            break

    model.save_pretrained(out)

    ok, samples = greedy_val()
    print(f"val exact match after training (greedy): {ok}/{len(val)}", flush=True)
    (out / "training_log.json").write_text(json.dumps(dict(
        args=vars(args), trainable_params=n_train, epochs=log, val_exact_match_before=[base_ok, len(val)], val_exact_match=[ok, len(val)], samples_before=base_samples,
        image_tokens=n_img, samples=samples), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
