# Local VLM evaluation

The hosted frontier models scored 100% on P01–P12, so this folder evaluates smaller open-weight vision-language models that run on one GPU. So far: Qwen3-VL-8B in its Instruct and Thinking variants, each with the baseline prompts and with a solving procedure prepended.

All scores are automatic proposals. Q2 checks only the stated direction and still needs two human graders, as `docs/protocol.md` requires.

## Results so far

Q2–Q4 combined, 12 circuits × 5 seeds (180 answers per cell):

| Run | Netlist | Image | Small-dot image | No input |
| --- | ---: | ---: | ---: | ---: |
| Qwen3-VL-8B-Instruct, baseline | 79/180 (44%) | 48/180 (27%) | 45/180 (25%) | 29/180 (16%) |
| Qwen3-VL-8B-Instruct + procedure | 95/180 (53%) | 66/180 (37%) | 65/180 (36%) | 28/180 (16%) |
| Qwen3-VL-8B-Thinking, baseline | 128/180 (71%) | 98/180 (54%) | 92/180 (51%) | 29/180 (16%) |
| Qwen3-VL-8B-Thinking + procedure | 142/180 (79%) | 116/180 (64%) | 104/180 (58%) | 33/180 (18%) |

All runs use 8-bit weights. "+ procedure" prepends a five-step solving procedure to every prompt; it gives the method away, so it is an improvement experiment and not a baseline.

Full tables, matched pairs, ablation flips, transcription results, settings and caveats:

- [`results/qwen3vl8b.md`](results/qwen3vl8b.md): Instruct baseline
- [`results/qwen3vl8b-thinking.md`](results/qwen3vl8b-thinking.md): Thinking baseline
- [`results/qwen3vl8b-procedure.md`](results/qwen3vl8b-procedure.md): Instruct + procedure
- [`results/qwen3vl8b-thinking-procedure.md`](results/qwen3vl8b-thinking-procedure.md): Thinking + procedure

## Connectivity reconstruction (Q0)

A separate probe that asks only for the wiring: the model sees one schematic and returns JSON with each resistor's and capacitor's value and two endpoint nodes. Qwen3-VL-8B, 8-bit, 5 seeds per image:

| | Instruct | Thinking |
| --- | ---: | ---: |
| Whole circuit correct, standard schematics | 32/60 | 22/60 |
| Whole circuit correct, small-junction versions | 29/60 | 13/60 |
| Single connections correct, standard | 261/300 | 242/300 |
| Single connections correct, small junctions | 259/300 | 220/300 |
| Component values correct, standard | 299/300 | 295/300 |

Reports with per-circuit errors: [`results/connectivity-qwen3vl8b-instruct.md`](results/connectivity-qwen3vl8b-instruct.md), [`results/connectivity-qwen3vl8b-thinking.md`](results/connectivity-qwen3vl8b-thinking.md). Runner and scorer: `connectivity.py`.

## Connectivity hint

For circuits that Q0 showed to be misread, the image prompts for Q3 and Q4 were rerun with one sentence stating the correct connection. Correct answers over five circuits × 5 seeds:

| | Q3 image | Q3 image + hint | Q3 netlist | Q4 image | Q4 image + hint | Q4 netlist |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Instruct | 4/25 | 10/25 | 17/25 | 1/25 | 3/25 | 3/25 |
| Thinking | 9/25 | 14/25 | 24/25 | 9/25 | 12/25 | 18/25 |

The hint helps but does not bring the image answers up to the netlist level. Report: [`results/connectivity-hint.md`](results/connectivity-hint.md). Prompts: `prompts/prompts_connectivity_hint.jsonl`.

## LoRA fine-tuning on Q0

A LoRA adapter trained on 600 generated schematics in the Q0 format (exam circuits held out), evaluated on the same 8-bit base model. Qwen3-VL-8B-Instruct, 5 seeds:

| | No adapter | Adapter, scale 1.0 | Adapter, scale 0.5 |
| --- | ---: | ---: | ---: |
| Q0 whole circuit correct, standard schematics | 32/60 | 60/60 | 60/60 |
| Q0 whole circuit correct, small-junction versions | 29/60 | 60/60 | 60/60 |
| Q3 from image (settled voltage) | 13/60 | 29/60 | 43/60 |
| Q2–Q4 from image | 48/180 (27%) | 59/180 (33%) | 82/180 (46%) |
| Q2–Q4 from netlist | 79/180 (44%) | 67/180 (37%) | 86/180 (48%) |

At scale 0.5, chosen on a separate probe of validation circuits, the image-versus-netlist gap nearly closes and the side effects seen at full strength disappear. The exam drawings share their wire geometry with training drawings (only labels and values differ), so this shows the misreadings are fixed on this benchmark, not general wire tracing. Details, caveats and the Thinking variant: [`results_lora/README.md`](results_lora/README.md). Training script: `train_lora.py`.

## Conditions

| Condition | Input | Requests per model |
| --- | --- | ---: |
| `netlist` | Team prompt verbatim, netlist pasted | 240 |
| `image` | Same text without the netlist block, `schematic.png` attached | 240 |
| `ablation` | Same, with `ablations/Pxx/small-junctions.png` | 240 |
| `noinput` | Question only, no circuit (guessing baseline) | 240 |
| `transcribe` | Image → "write the SPICE netlist" (perception probe) | 60 |

## Files

- `run_local.py`: sends requests to any OpenAI-compatible server (llama.cpp `llama-server` was used) and appends every response to a JSONL file; reruns retry only failed requests.
- `score.py`: scores against `team/keys.json` with the protocol tolerances; `python score.py selftest` checks it against the key.
- `prompts/netlist_prompts_48_1.jsonl`: the 48 baseline prompts.
- `prompts/netlist_prompts_48_procedure.jsonl`: the same prompts with a solving procedure prepended (improvement experiment).
- `results/*.jsonl`: raw responses with settings, token counts and timings. Thinking records keep the hidden reasoning in `reasoning`.
- `results/*-scores.csv`: one score per response with a flag (`fallback`, `review`, `human`, `invalid`, `manual`).
- `results/*-overrides.csv`: manual corrections applied on top of the automatic score.
- `results/*-seedN.csv`: `tools/pilot.py` layout, one file per seed.
- `results/qwen3vl8b-q4-*`: a 4-bit netlist-only pilot on a laptop RTX 4060, one seed.

## Reproduce

Start a server, for example:

```sh
llama-server -m Qwen3VL-8B-Instruct-Q8_0.gguf --mmproj mmproj-Qwen3VL-8B-Instruct-F16.gguf \
  -ngl 99 -c 65536 -np 4 --image-min-tokens 1024 --image-max-tokens 4096 --port 8080
```

Then, from this folder:

```sh
python run_local.py run --prompt-file prompts/netlist_prompts_48_1.jsonl --workers 4 \
  --max-tokens 12000 --out results/my-run.jsonl
python score.py score --jsonl results/my-run.jsonl --scores results/my-run-scores.csv
```

Both scripts use only the Python standard library.
