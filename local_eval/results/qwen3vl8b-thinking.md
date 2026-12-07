# Qwen3-VL-8B-Thinking on the circuit benchmark

Run 2026-12-07. Scores are automatic proposals; see "Scoring status and limits".

## Setup

- Model: `Qwen/Qwen3-VL-8B-Thinking-GGUF` at revision `bca58382`, `Q8_0` weights and `F16` vision projector, SHA-256 verified.
- Runtime: llama.cpp `b13034`, llama-server, RTX 5090, all layers on GPU, 4 parallel slots, 24,576-token context per slot.
- Two rented vast.ai instances were used: the first became unreachable after 614 requests; the remaining 406 ran on a second instance with the same build, files and settings. On the second instance the server reports its build as "unknown" because the source was copied without git metadata.
- Sampling: temperature 1.0, top-p 0.95, top-k 20, repetition penalty 1.0, presence penalty 0.0 (model card "VL" settings for the Thinking variant; these differ from the Instruct run). Seeds 1-5.
- Output cap: 20,000 tokens including thinking. 43 of 1,020 answers hit it. Median output 9,310 tokens.
- Prompts and conditions: identical to the Instruct run.
- Each record stores the hidden thinking in `reasoning` and the final answer in `response`.

## Results

### Accuracy by question and condition (all seeds)

| Question | netlist | image | ablation | noinput |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 44/60 (73%) | 51/60 (85%) | 48/60 (80%) | 0/60 (0%) |
| Q2 | 28/60 (47%) | 34/60 (57%) | 34/60 (57%) | 26/60 (43%) |
| Q3 | 57/60 (95%) | 35/60 (58%) | 35/60 (58%) | 0/60 (0%) |
| Q4 | 43/60 (72%) | 29/60 (48%) | 23/60 (38%) | 3/60 (5%) |
| Q2–Q4 | 128/180 (71%) | 98/180 (54%) | 92/180 (51%) | 29/180 (16%) |

### Matched pairs, image vs netlist (per-item majority over seeds)

| Question | both right | image only | netlist only | both wrong |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 9 | 1 | 1 | 1 |
| Q2 | 3 | 5 | 1 | 3 |
| Q3 | 8 | 0 | 4 | 0 |
| Q4 | 4 | 1 | 6 | 1 |

### Junction-dot ablation, baseline vs small dots (per-item majority over seeds)

| Question | both right | right → wrong | wrong → right | both wrong |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 10 | 0 | 1 | 1 |
| Q2 | 5 | 3 | 3 | 1 |
| Q3 | 8 | 0 | 0 | 4 |
| Q4 | 4 | 1 | 1 | 6 |

### Image → netlist transcription

Fully correct: 24/60 (40%)

| Case | correct / seeds | components wrong (count over seeds) |
| --- | ---: | --- |
| P01 | 5/5 |  |
| P02 | 2/5 | C1×3 |
| P03 | 0/5 | R1×1, R2×5, R3×5 |
| P04 | 4/5 | R3×1, R4×1 |
| P05 | 4/5 | C1×1, R1×1, R2×1 |
| P06 | 5/5 |  |
| P07 | 0/5 | C1×3, R1×4, R3×1 |
| P08 | 0/5 | C1×5 |
| P09 | 0/5 | C1×5 |
| P10 | 1/5 | R2×1, R3×3, R4×4 |
| P11 | 0/5 | C1×1, R2×5, R3×1, R4×1 |
| P12 | 3/5 | C1×1, R1×1, R2×2, R3×1, R4×1 |

### Scoring status

auto: 734, fallback: 20, human: 213, invalid: 43, review: 10


## Reading the results

- Q2-Q4 combined: 71% netlist, 54% image, 16% with no input. Instruct scored 44% and 27%.
- Q3 (settled voltage): 95% netlist, 58% image. All four circuits that separate are right from the netlist only.
- Q4 (time constant after a change): 72% netlist, 48% image. Instruct was near zero on both.
- Q2 (settling direction) stays near the guessing rate (43% with no input); these scores also check the direction only.
- Netlist Q1 is 73%, below Instruct's 95%. In the wrong answers the model does not list components: it decides the question is unclear and reports the settled voltage instead.
- Transcription (image to netlist, five passive parts): 24/60 fully correct, against 15/60 for Instruct. C1 is still misplaced on every seed for P08 and P09.

## Scoring status and limits

- Q1, Q3, Q4 are scored on the stated final answer (boxed value, or the final-answer section). "fallback" rows were scored from the last explicit Q1 statement; "review" rows could not be resolved and count as zero; "invalid" rows hit the token cap and count as zero.
- Q2 needs two human graders for the explanation; unconfirmed here.
- Twelve related circuits, one model: descriptive only.

## Files

- `qwen3vl8b-thinking-q8-5090.jsonl`: all responses with reasoning (also contains the 406 logged connection failures from the outage; the scorer ignores them).
- `qwen3vl8b-thinking-scores.csv`: per-response scores.
- `qwen3vl8b-thinking-q8-seed1..5.csv`: `tools/pilot.py` layout.
