# LoRA fine-tuning on connectivity reconstruction (Q0)

Adapters trained on the image → connectivity JSON task and then evaluated on Q0 and on the original Q1–Q4 questions. Most of this page covers Qwen3-VL-8B-Instruct; the Thinking variant is in its own section near the end.

All scores are automatic proposals. Q2 checks only the stated direction and still needs two human graders.

## Training

- Data: 600 training and 60 validation schematics in the Q0 prompt and answer format, drawn with the repo's `tools/draw.py`. None of the 12 exam circuits (same assignment of R1–R4 and C1 to positions) is in training.
- Adapter: LoRA rank 16, alpha 32, dropout 0.05, on the language model's attention and MLP projections (43.6M parameters). Vision encoder and projector frozen, so the same `mmproj` file is used.
- Schedule: 3 epochs, learning rate 1e-4 with cosine decay, effective batch size 8, loss on the answer only, images at full size (2,170 image tokens). 33 minutes on one RTX 5090.
- Validation loss: 0.134 before training, below 1e-5 after the first epoch. Training loss was near zero by step 20 of 225.
- Script: `../train_lora.py`. Settings and log: `instruct-training_log.json`, `instruct-adapter_config.json`.

**Limit on "unseen".** The benchmark has 4 resistor wirings × 3 capacitor positions = 12 wire geometries, and P01–P12 use one each. The drawing code places wires by position, not by resistor number, so every exam drawing's wire geometry also occurs in training; only the labels and values differ. These results show that fine-tuning removes the misreadings on this benchmark. They do not show that the model can trace wires in an unfamiliar drawing style.

## Evaluation setup

Same as the baselines: `Q8_0` base GGUF and `F16` mmproj in llama.cpp `b13034` llama-server, with the adapter converted to GGUF and loaded with `--lora`. Instruct sampling (temperature 0.7, top-p 0.8, top-k 20, presence penalty 1.5), seeds 1–5, 12,000-token cap.

## Q0: connectivity reconstruction

Whole circuit correct (all five connections, no extra parts):

| | Baseline | With LoRA |
| --- | ---: | ---: |
| P01–P12 standard schematics (5 seeds) | 32/60 | 60/60 |
| P01–P12 small-junction versions (5 seeds) | 29/60 | 60/60 |
| Validation set (60 circuits, 1 seed) | 22/60 | 60/60 |

Every exam circuit is correct on every seed. The small-junction drawings were not in training.

## Q1–Q4 with the adapter

720 requests: netlist, image and small-junction image, baseline prompts. Correct answers out of 60, baseline → with LoRA:

| Question | Image | Small-junction image | Netlist |
| --- | --- | --- | --- |
| Q1 · parts on OUT | 49 → 47 | 43 → 46 | 57 → 59 |
| Q2 · settling direction | 33 → 23 | 23 → 18 | 32 → 17 |
| Q3 · settled voltage | 13 → 29 | 17 → 35 | 38 → 40 |
| Q4 · time constant after a change | 2 → 7 | 5 → 6 | 9 → 10 |
| Q2–Q4 combined (of 180) | 48 → 59 | 45 → 59 | 79 → 67 |

- Q3 from images roughly doubles (13 → 29, 17 → 35). The image-versus-netlist gap on Q3 narrows from 22% vs 63% to 48% vs 67% but does not close.
- Q1 from images does not improve, although the same model reads every connection correctly under the Q0 prompt. The reading skill does not fully carry over to a differently worded prompt.
- Q2 falls in every format, including from the netlist (32 → 17). The netlist has no picture, so this is a side effect of the adapter on the language model. Q2 was near the guessing rate before.
- Q4 stays near the floor.
- Answers are about one and a half times as long as the baseline's on the same 720 items (median 4,220 tokens against 2,760), and 54 hit the token cap, against 14 in the baseline. Those count as wrong. The growth is largest on Q2 (median 6,600 against 3,900).

Matched pairs and ablation flips are in `q1q4-instruct-lora-summary.md`.

## Adapter strength: half strength on P01–P12

llama-server can apply an adapter at any scale (`--lora-scaled file:0.5`). The scale was chosen on a separate probe, not on the test circuits, and the chosen setting was then run once on P01–P12.

### Choosing the scale (probe on validation circuits)

120 prompts on the 60 validation circuits (T0601–T0660, none of them P01–P12): Q1–Q4 in the exam wording, half image and half netlist, one seed, keys from `tools/physics.py`. "Q0" is the wiring test on the same 60 circuits.

| Setting | Q0 whole circuit | Probe total | Image | Netlist | Median answer tokens | Cut off |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| No adapter | 22/60 | 55/120 | 25/60 | 30/60 | 3,820 | 5 |
| Scale 1.0 | 60/60 | 68/120 | 31/60 | 37/60 | 4,650 | 6 |
| Scale 0.5 | 60/60 | 68/120 | 32/60 | 36/60 | 3,700 | 3 |
| Scale 0.25 | 60/60 | 62/120 | 28/60 | 34/60 | 4,050 | 5 |

Scale 0.5 tied with 1.0 on score and had shorter answers and fewer cut-offs, so it was the one taken to the test circuits. A difference of six answers in 120 is within noise.

### Result on P01–P12 at scale 0.5

Q0: 60/60 whole circuits correct on the standard schematics and 60/60 on the small-junction versions.

Q1–Q4, correct answers out of 60 (180 for the combined row), 5 seeds:

| | No adapter | Scale 1.0 | Scale 0.5 |
| --- | ---: | ---: | ---: |
| Image · Q1 | 49 | 47 | 55 |
| Image · Q2 | 33 | 23 | 28 |
| Image · Q3 | 13 | 29 | 43 |
| Image · Q4 | 2 | 7 | 11 |
| Image · Q2–Q4 | 48 (27%) | 59 (33%) | 82 (46%) |
| Small-junction image · Q1 | 43 | 46 | 55 |
| Small-junction image · Q3 | 17 | 35 | 42 |
| Small-junction image · Q2–Q4 | 45 (25%) | 59 (33%) | 80 (44%) |
| Netlist · Q1 | 57 | 59 | 60 |
| Netlist · Q2 | 32 | 17 | 31 |
| Netlist · Q3 | 38 | 40 | 44 |
| Netlist · Q4 | 9 | 10 | 11 |
| Netlist · Q2–Q4 | 79 (44%) | 67 (37%) | 86 (48%) |

- The image-versus-netlist gap on Q2–Q4 goes from 27% vs 44% to 46% vs 48%.
- Q3 from images goes from 13 to 43 of 60 and matches the netlist (44). By circuit, 10 of 12 are right in both formats.
- Q1 from images improves (49 → 55), which it did not at scale 1.0.
- The side effects seen at scale 1.0 are absent: the netlist score is above the no-adapter baseline, netlist Q2 is back to 31, and 21 answers hit the token cap against 54.
- Q4 stays near 18% and Q2 near the guessing rate in every format. With the reading fixed, what remains is the analysis.

The advantage of 0.5 over 1.0 on P01–P12 was not predicted by the probe, where the two tied; it rests on one run. Q2 still needs human grading, and the limit on "unseen" above applies. One answer was corrected by hand (see `q1q4-instruct-half-overrides.csv`).

## Thinking variant

Same data and LoRA settings, on Qwen3-VL-8B-Thinking, with an empty reasoning block in the training target. Server and sampling as in the Thinking baseline (temperature 1.0, top-p 0.95, top-k 20, 20,000-token cap, seeds 1–5).

### First adapter: collapsed

The first adapter used the full schedule (225 steps). The training loss was near zero after about 20 steps. It read wiring perfectly (Q0 60/60 on both drawing sets) but no longer reasoned: on Q1–Q4 it closed the reasoning block at once and then repeated one symbol until the cap. The run was stopped after 311 answers, about 1% of them correct. They are kept in `q1q4-qwen3vl8b-thinking-lora-v1-collapsed.jsonl` as a record.

### Second adapter: shorter training with anchors

45 steps instead of 225, and every third step is an anchor example: an exam-style question about a training circuit, with the untouched model's own opening reasoning as the target. On 40 exam-style questions about validation circuits the model with this adapter reasoned on all 40 and got 26 right, against 25 for the untouched model.

Q0, whole circuit correct out of 60:

| Drawing | No adapter | Second adapter |
| --- | ---: | ---: |
| Standard | 22 | 60 |
| Small junction dots | 13 | 58 |

Q1–Q4 on P01–P12, correct out of 60 (no adapter → second adapter):

| Question | Image | Small dots | Netlist |
| --- | ---: | ---: | ---: |
| Q1 | 51 → 55 | 48 → 49 | 44 → 43 |
| Q2 | 34 → 43 | 34 → 39 | 28 → 41 |
| Q3 | 35 → 43 | 35 → 38 | 57 → 57 |
| Q4 | 29 → 30 | 23 → 23 | 43 → 41 |
| Q2–Q4 | 98 → 116 | 92 → 100 | 128 → 139 |

- Reasoning survives: all 720 answers have a reasoning block, and length and cut-offs match the baseline (median 9,820 tokens against 10,170; 43 answers at the cap in both runs).
- The gain that can be attributed to reading is image Q3, 35 → 43, with netlist Q3 unchanged at 57. Image Q4 does not move (29 → 30).
- Q2 rises in every format, netlists included (28 → 41). The adapter does not target netlist reading, so this is not a reading effect. Q2 is scored on the stated direction only and needs human grading; treat the Q2 change, and the Q2–Q4 totals that include it, as unconfirmed.
- Unlike Instruct at half strength, the image scores do not reach the netlist scores: Q3 43 against 57, Q4 30 against 41. Perfect Q0 reading did not carry over to the worked questions as fully.
- The adapter makes the model drop the unit from its boxed answer more often. Ten answers with the right number (five netlist, three image, two small dots; nine of them Q4) were scored zero for that, as the protocol requires; the baseline has none. Counting them would give image Q4 33 and netlist Q4 45.
- One run each, automatic scores, no manual overrides. The limit on "unseen" above applies here too.

### Second adapter at scale 0.5

The same adapter loaded with `--lora-scaled …:0.5`, one run. Correct out of 60 (no adapter / scale 0.5 / scale 1.0):

| Question | Image | Small dots | Netlist |
| --- | ---: | ---: | ---: |
| Q1 | 51 / 54 / 55 | 48 / 54 / 49 | 44 / 43 / 43 |
| Q2 | 34 / 44 / 43 | 34 / 34 / 39 | 28 / 34 / 41 |
| Q3 | 35 / 40 / 43 | 35 / 39 / 38 | 57 / 57 / 57 |
| Q4 | 29 / 33 / 30 | 23 / 35 / 23 | 43 / 42 / 41 |
| Q2–Q4 | 98 / 117 / 116 | 92 / 108 / 100 | 128 / 133 / 139 |

- Q0 at scale 0.5: 58/60 on standard drawings and 54/60 on small dots, against 60 and 58 at scale 1.0.
- On standard drawings the two scales are level (117 against 116 on Q2–Q4; 171 of 240 on Q1–Q4 at both). On small dots scale 0.5 is ahead, almost entirely on Q4 (35 against 23).
- The missing-unit side effect is absent at scale 0.5: no answer with the right number lost the mark for it, against ten at scale 1.0.
- 52 answers hit the token cap at scale 0.5, against 43 at scale 1.0 and 43 without the adapter.
- Unlike Instruct, Thinking shows no clear overall winner between the two scales. Differences of this size are within what one run can show.

## Files

- `connectivity-qwen3vl8b-instruct-lora.jsonl`, `-scores.csv`, `connectivity-instruct-lora-summary.md`: Q0 on P01–P12.
- `lora-val-instruct-base.*`, `lora-val-instruct-lora.*`: Q0 on the validation set, before and after.
- `q1q4-qwen3vl8b-instruct-lora.jsonl`, `-scores.csv`, `q1q4-instruct-lora-summary.md`: Q1–Q4.
- `qwen3vl8b-q8-lora-q0-seed1..5.csv`: Q1–Q4 in `tools/pilot.py` layout; `pilot.py summary` agrees with `score.py`.
- `*-half*`: the same files for scale 0.5 (`connectivity-qwen3vl8b-instruct-lora-half.*`, `q1q4-qwen3vl8b-instruct-lora-half.*`, `qwen3vl8b-q8-lora-q0-half-seed1..5.csv`).
- `strength_probe/`: the probe prompts with keys, and the answers for each scale (`probe-*.jsonl`, `val-*.jsonl`). Built with `../make_aux_prompts.py`, run and scored with `../aux_run.py`.
- `connectivity-qwen3vl8b-thinking-lora.*` (first adapter) and `connectivity-qwen3vl8b-thinking-lora-v2.*` (second adapter): Thinking Q0 on P01–P12; `lora-val-thinking-*`: Q0 on the validation set.
- `q1q4-qwen3vl8b-thinking-lora-v2.jsonl`, `-scores.csv`, `q1q4-thinking-lora-v2-summary.md`: Thinking Q1–Q4 with the second adapter. `q1q4-qwen3vl8b-thinking-lora-v1-collapsed.jsonl`: the stopped run with the first adapter.
- `connectivity-qwen3vl8b-thinking-lora-v2-half.*`, `q1q4-qwen3vl8b-thinking-lora-v2-half.*`, `q1q4-thinking-lora-v2-half-summary.md`: the second adapter at scale 0.5.
- `thinking-v1-*`, `thinking-v2-*`: adapter configuration and training log of the two Thinking adapters. `thinking_probe/`: the 40 exam-style questions on validation circuits with the answers of the untouched model and of the second adapter, and the anchor examples used in its training (`replay_base.jsonl`).
- Adapter weights are not in the repository.
