# Qwen3-VL-8B-Thinking with a solving procedure prepended

Run 2026-12-08. An improvement experiment, reported separately from the baseline. Scores are automatic proposals.

## What changed

Every prompt starts with the five-step procedure in `netlist_prompts_48_procedure.jsonl`, followed by the unchanged baseline prompt. The procedure states the solution method, so this measures performance when the method is given.

## Setup

Same as the Thinking baseline (`qwen3vl8b-thinking.md`): `Q8_0` weights, `F16` vision projector, llama.cpp `b13034`, RTX 5090, temperature 1.0, top-p 0.95, top-k 20, no presence penalty, seeds 1-5, 20,000-token cap including thinking (27 of 960 answers hit it). 960 requests: netlist, image, small-dot image, no input. The transcription probe was not rerun.

The link to the rented server dropped repeatedly during the first pass; 431 requests failed to connect and were rerun with identical settings. The JSONL keeps those logged failures; the scorer ignores them.

## Results

### Accuracy by question and condition (all seeds)

| Question | netlist | image | ablation | noinput |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 47/60 (78%) | 57/60 (95%) | 44/60 (73%) | 0/60 (0%) |
| Q2 | 31/60 (52%) | 36/60 (60%) | 30/60 (50%) | 30/60 (50%) |
| Q3 | 60/60 (100%) | 40/60 (67%) | 32/60 (53%) | 0/60 (0%) |
| Q4 | 51/60 (85%) | 40/60 (67%) | 42/60 (70%) | 3/60 (5%) |
| Q2–Q4 | 142/180 (79%) | 116/180 (64%) | 104/180 (58%) | 33/180 (18%) |

### Matched pairs, image vs netlist (per-item majority over seeds)

| Question | both right | image only | netlist only | both wrong |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 11 | 1 | 0 | 0 |
| Q2 | 5 | 3 | 2 | 2 |
| Q3 | 8 | 0 | 4 | 0 |
| Q4 | 10 | 0 | 2 | 0 |

### Junction-dot ablation, baseline vs small dots (per-item majority over seeds)

| Question | both right | right → wrong | wrong → right | both wrong |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 10 | 2 | 0 | 0 |
| Q2 | 7 | 1 | 0 | 4 |
| Q3 | 8 | 0 | 0 | 4 |
| Q4 | 9 | 1 | 0 | 2 |

### Scoring status

auto: 676, fallback: 23, human: 226, invalid: 27, manual: 1, review: 7


## All four runs, Q2-Q4 combined

| Run | Netlist | Image | Small-dot image | No input |
| --- | ---: | ---: | ---: | ---: |
| Instruct, baseline | 79/180 (44%) | 48/180 (27%) | 45/180 (25%) | 29/180 (16%) |
| Instruct + procedure | 95/180 (53%) | 66/180 (37%) | 65/180 (36%) | 28/180 (16%) |
| Thinking, baseline | 128/180 (71%) | 98/180 (54%) | 92/180 (51%) | 29/180 (16%) |
| Thinking + procedure | 142/180 (79%) | 116/180 (64%) | 104/180 (58%) | 33/180 (18%) |

## Against the Thinking baseline

| Question | Netlist baseline | Netlist + procedure | Image baseline | Image + procedure |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 44/60 (73%) | 47/60 (78%) | 51/60 (85%) | 57/60 (95%) |
| Q2 | 28/60 (47%) | 31/60 (52%) | 34/60 (57%) | 36/60 (60%) |
| Q3 | 57/60 (95%) | 60/60 (100%) | 35/60 (58%) | 40/60 (67%) |
| Q4 | 43/60 (72%) | 51/60 (85%) | 29/60 (48%) | 40/60 (67%) |
| Q2-Q4 | 128/180 (71%) | 142/180 (79%) | 98/180 (54%) | 116/180 (64%) |

- Q2-Q4 rises by about 8 points on netlists and 10 on images, the same size of gain as for Instruct.
- Q4 gains most (72% to 85% netlist, 48% to 67% image). Netlist Q3 reaches 60/60.
- Q2 stays at the guessing rate (50% with no input).
- The image-versus-netlist gap remains: 33 points on Q3, 18 on Q4.
- With small junction dots, image Q3 drops from 67% to 53%; by circuit majority no Q3 item flips.

## Scoring status and limits

Same rules and limits as the baseline reports. Q2 needs two human graders. Differences of a few answers out of 60 are within seed-to-seed noise; no significance test was run.

## Files

- `qwen3vl8b-thinking-procedure-q8-5090.jsonl`: all responses with reasoning.
- `qwen3vl8b-thinking-procedure-scores.csv`: per-response scores.
- `qwen3vl8b-thinking-q8-procedure-seed1..5.csv`: `tools/pilot.py` layout.
