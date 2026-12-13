# LoRA fine-tuning on connectivity reconstruction (Q0)

Adapters trained on the image → connectivity JSON task and then evaluated on Q0 and on the original Q1–Q4 questions. This page covers Qwen3-VL-8B-Instruct; the Thinking variant will be added when its runs finish.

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

## Files

- `connectivity-qwen3vl8b-instruct-lora.jsonl`, `-scores.csv`, `connectivity-instruct-lora-summary.md`: Q0 on P01–P12.
- `lora-val-instruct-base.*`, `lora-val-instruct-lora.*`: Q0 on the validation set, before and after.
- `q1q4-qwen3vl8b-instruct-lora.jsonl`, `-scores.csv`, `q1q4-instruct-lora-summary.md`: Q1–Q4.
- `qwen3vl8b-q8-lora-q0-seed1..5.csv`: Q1–Q4 in `tools/pilot.py` layout; `pilot.py summary` agrees with `score.py`.
- Adapter weights are not in the repository.
