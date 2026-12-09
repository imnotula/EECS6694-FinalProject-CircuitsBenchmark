# Qwen3-VL-8B-Instruct with a solving procedure prepended

Run 2026-12-08. An improvement experiment, reported separately from the baseline. Scores are automatic proposals.

## What changed

Every prompt starts with a five-step procedure (list connections; t=0+ with the capacitor voltage held; settled value with the capacitor open and nodal analysis; time constant from the resistance seen by the capacitor with V1 shorted; check units and digits), followed by the unchanged baseline prompt. Prompt file: `netlist_prompts_48_procedure.jsonl`.

The procedure states the solution method, so this measures performance when the method is given.

## Setup

Same as the Instruct baseline (`qwen3vl8b.md`): `Q8_0` weights, `F16` vision projector, llama.cpp `b13034`, RTX 5090, temperature 0.7, top-p 0.8, top-k 20, presence penalty 1.5, seeds 1-5. Output cap 12,000 tokens (46 of 960 answers hit it). 960 requests: netlist, image, small-dot image, no input. The transcription probe was not rerun.

## Results

### Accuracy by question and condition (all seeds)

| Question | netlist | image | ablation | noinput |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 53/60 (88%) | 46/60 (77%) | 42/60 (70%) | 0/60 (0%) |
| Q2 | 32/60 (53%) | 31/60 (52%) | 24/60 (40%) | 28/60 (47%) |
| Q3 | 43/60 (72%) | 21/60 (35%) | 22/60 (37%) | 0/60 (0%) |
| Q4 | 20/60 (33%) | 14/60 (23%) | 19/60 (32%) | 0/60 (0%) |
| Q2–Q4 | 95/180 (53%) | 66/180 (37%) | 65/180 (36%) | 28/180 (16%) |

### Matched pairs, image vs netlist (per-item majority over seeds)

| Question | both right | image only | netlist only | both wrong |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 10 | 0 | 2 | 0 |
| Q2 | 4 | 2 | 2 | 4 |
| Q3 | 5 | 0 | 6 | 1 |
| Q4 | 0 | 1 | 2 | 9 |

### Junction-dot ablation, baseline vs small dots (per-item majority over seeds)

| Question | both right | right → wrong | wrong → right | both wrong |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 8 | 2 | 1 | 1 |
| Q2 | 2 | 4 | 2 | 4 |
| Q3 | 4 | 1 | 1 | 6 |
| Q4 | 1 | 0 | 2 | 9 |

### Scoring status

auto: 668, fallback: 25, human: 216, invalid: 46, review: 5


## Against the Instruct baseline

| Question | Netlist baseline | Netlist + procedure | Image baseline | Image + procedure |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 57/60 (95%) | 53/60 (88%) | 49/60 (82%) | 46/60 (77%) |
| Q2 | 32/60 (53%) | 32/60 (53%) | 33/60 (55%) | 31/60 (52%) |
| Q3 | 38/60 (63%) | 43/60 (72%) | 13/60 (22%) | 21/60 (35%) |
| Q4 | 9/60 (15%) | 20/60 (33%) | 2/60 (3%) | 14/60 (23%) |
| Q2-Q4 | 79/180 (44%) | 95/180 (53%) | 48/180 (27%) | 66/180 (37%) |

- Q2-Q4 rises by about 9 points on netlists and 10 on images.
- Most of the gain is on Q4 (time constant), where the procedure names the method.
- Q2 does not move and stays near the guessing rate (47% with no input).
- Q1 is slightly lower in both formats.
- The image-versus-netlist gap is about the same size as in the baseline.
- The Thinking variant without any procedure scores higher (71% netlist, 54% image).

## Scoring status and limits

Same rules and limits as the baseline report. Q2 needs two human graders. Differences of a few answers out of 60 are within seed-to-seed noise; no significance test was run.

## Files

- `qwen3vl8b-procedure-q8-5090.jsonl`: all responses (one logged connection failure, retried successfully).
- `qwen3vl8b-procedure-scores.csv`: per-response scores.
- `qwen3vl8b-q8-procedure-seed1..5.csv`: `tools/pilot.py` layout.
