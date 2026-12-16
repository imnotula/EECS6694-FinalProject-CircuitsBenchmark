# Qwen3-VL-8B-Instruct on the circuit benchmark

Run 2026-12-07. All scores below are automatic proposals; see "Scoring status" before quoting them.

## Setup

- Model: `Qwen/Qwen3-VL-8B-Instruct-GGUF` at revision `f982a075`, `Q8_0` weights and `F16` vision projector, SHA-256 verified.
- Runtime: llama.cpp `b13034`, llama-server, RTX 5090 (rented vast.ai instance), all layers on GPU, 4 parallel slots, 16,384-token context per slot.
- Sampling: temperature 0.7, top-p 0.8, top-k 20, repetition penalty 1.0, presence penalty 1.5 (model card "VL" settings). Seeds 1-5. No thinking mode.
- Prompts: the team's `netlist_prompts_48_1.jsonl` verbatim for netlist. Image, small-dot image and no-input use the same text with the "SPICE netlist:" block removed; images are attached at full size (about 2,350 prompt tokens).
- Requests: 1,020, one stateless request each, no technical failures.
- Output cap: 4,096 tokens in the first pass. 276 answers hit it; those were rerun at 12,000 tokens, after which 14 still did not finish. Main results use the 12,000 cap.

## Results at the 12,000-token cap

### Accuracy by question and condition (all seeds)

| Question | netlist | image | ablation | noinput |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 57/60 (95%) | 49/60 (82%) | 43/60 (72%) | 0/60 (0%) |
| Q2 | 32/60 (53%) | 33/60 (55%) | 23/60 (38%) | 27/60 (45%) |
| Q3 | 38/60 (63%) | 13/60 (22%) | 17/60 (28%) | 0/60 (0%) |
| Q4 | 9/60 (15%) | 2/60 (3%) | 5/60 (8%) | 2/60 (3%) |
| Q2–Q4 | 79/180 (44%) | 48/180 (27%) | 45/180 (25%) | 29/180 (16%) |

### Matched pairs, image vs netlist (per-item majority over seeds)

| Question | both right | image only | netlist only | both wrong |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 10 | 0 | 2 | 0 |
| Q2 | 5 | 2 | 3 | 2 |
| Q3 | 2 | 0 | 7 | 3 |
| Q4 | 0 | 0 | 0 | 12 |

### Junction-dot ablation, baseline vs small dots (per-item majority over seeds)

| Question | both right | right → wrong | wrong → right | both wrong |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 8 | 2 | 1 | 1 |
| Q2 | 1 | 6 | 3 | 2 |
| Q3 | 2 | 0 | 2 | 8 |
| Q4 | 0 | 0 | 0 | 12 |

### Image → netlist transcription

Fully correct: 15/60 (25%)

| Case | correct / seeds | components wrong (count over seeds) |
| --- | ---: | --- |
| P01 | 5/5 |  |
| P02 | 0/5 | C1×5, R1×5 |
| P03 | 0/5 | R2×5, R3×5 |
| P04 | 2/5 | R4×3 |
| P05 | 1/5 | R2×4, R4×4 |
| P06 | 2/5 | R2×1, R3×3 |
| P07 | 0/5 | C1×5, R1×5 |
| P08 | 0/5 | C1×5, R3×5, R4×3 |
| P09 | 0/5 | C1×5 |
| P10 | 0/5 | C1×3, R3×2, R4×5 |
| P11 | 0/5 | R2×5 |
| P12 | 5/5 |  |

### Scoring status

auto: 683, fallback: 72, human: 231, invalid: 14, manual: 2, review: 18


## Same run at the original 4,096-token cap

### Accuracy by question and condition (all seeds)

| Question | netlist | image | ablation | noinput |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 39/60 (65%) | 49/60 (82%) | 43/60 (72%) | 0/60 (0%) |
| Q2 | 9/60 (15%) | 14/60 (23%) | 11/60 (18%) | 26/60 (43%) |
| Q3 | 30/60 (50%) | 7/60 (12%) | 8/60 (13%) | 0/60 (0%) |
| Q4 | 3/60 (5%) | 1/60 (2%) | 0/60 (0%) | 2/60 (3%) |
| Q2–Q4 | 42/180 (23%) | 22/180 (12%) | 19/180 (11%) | 28/180 (16%) |


## Reading the results

- Format gap on Q3 (settled voltage): 63% from the netlist, 22% from the image. By circuit, 6 are right from the netlist only and none from the image only.
- Q1 (parts on OUT): 95% netlist, 82% image, 72% small-dot image.
- Q2 (settling direction) is at the guessing rate in every condition, including no input (45%). It does not support a format comparison for this model.
- Q4 is near the floor everywhere (15% netlist, 3% image).
- Q2-Q4 combined: 44% netlist, 27% image, against 16% with no input.
- Transcription (image to netlist, five passive parts): 15/60 fully correct. C1 is misplaced on every seed for P02, P07, P08, P09.
- Transcription errors do not simply explain the image Q3 failures: P01 and P12 are transcribed correctly on all seeds, yet image Q3 is 0/5 and 1/5 there.
- The output cap changed the picture substantially (netlist Q2-Q4 went from 23% to 44%), so the cap must be reported with any score.

## Scoring status and limits

- Q1, Q3, Q4 are scored on the stated final answer. "fallback" rows had no labels in the final answer and were scored from the last explicit Q1 statement; "review" rows could not be resolved automatically and count as zero.
- Q2 scores check only the stated direction plus a mention of C1. The protocol requires two human graders to judge the explanation; these are unconfirmed.
- "invalid" rows hit the token cap and count as zero.
- Twelve related circuits, one model, one quantisation: descriptive only.

## Files

- `qwen3vl8b-q8-5090.jsonl`: all 1,020 responses at the 4,096 cap.
- `qwen3vl8b-q8-5090-cap12k.jsonl`: the 276 reruns at 12,000.
- `qwen3vl8b-q8-5090-merged12k.jsonl` and `-scores.csv`: merged set and per-response scores.
- `qwen3vl8b-q8-seed1..5.csv`: `tools/pilot.py` layout; `pilot.py summary` agrees with `score.py`.
- Laptop pilot (4-bit, RTX 4060, netlist only, one seed, 4,096 cap): `qwen3vl8b-q4-worked.jsonl`, `qwen3vl8b-q4-scores.csv`.
