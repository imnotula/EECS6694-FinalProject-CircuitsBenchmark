# Connectivity hint: do the image answers recover when the misread connection is stated?

Run 2026-12-13. For circuits where the connectivity probe (Q0) showed a consistent misreading, the image prompts for Q3 and Q4 were rerun with one sentence prepended that states the correct connection. Everything else is the baseline prompt and settings.

## Setup

- Models: Qwen3-VL-8B-Instruct and -Thinking, `Q8_0` weights, `F16` vision projector, llama.cpp `b13034`, RTX 5090. Each with its baseline sampling and token cap (12,000 and 20,000).
- Prompt: hint sentence, blank line, baseline prompt, schematic attached. File: `prompts/prompts_connectivity_hint.jsonl`.
- Q3 and Q4 only, image version, seeds 1-5. 50 requests per model. Instruct: all finished. Thinking: 5 of 50 hit the token cap and count as wrong.

| Circuit | Hint | Models |
| --- | --- | --- |
| P03 | Note: R3 is connected between IN and OUT. | Thinking |
| P07 | Note: C1 is connected between X and 0, and R1 is connected between IN and OUT. | both |
| P08 | Note: C1 is connected between X and 0. | both |
| P09 | Note: C1 is connected between X and 0, and R1 is connected between OUT and 0. | both |
| P11 | Note: R2 is connected between IN and OUT, and C1 is connected between X and OUT. | both |
| P12 | Note: R2 is connected between IN and OUT. | Instruct |

Every hint agrees with `inputs/Pxx/circuit.cir`.

## Results

Correct answers out of 5 seeds. "Netlist" is the same model's baseline score with the full netlist, shown as the level it reaches when the wiring is fully given.

### Instruct

| Circuit | Q3 image | Q3 image + hint | Q3 netlist | Q4 image | Q4 image + hint | Q4 netlist |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| P07 | 0 | 2 | 3 | 0 | 0 | 1 |
| P08 | 0 | 3 | 1 | 0 | 1 | 1 |
| P09 | 3 | 2 | 5 | 0 | 0 | 0 |
| P11 | 0 | 1 | 5 | 0 | 1 | 0 |
| P12 | 1 | 2 | 3 | 1 | 1 | 1 |
| Total | 4/25 | 10/25 | 17/25 | 1/25 | 3/25 | 3/25 |

### Thinking

| Circuit | Q3 image | Q3 image + hint | Q3 netlist | Q4 image | Q4 image + hint | Q4 netlist |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| P03 | 1 | 1 | 4 | 0 | 2 | 1 |
| P07 | 1 | 3 | 5 | 1 | 1 | 4 |
| P08 | 4 | 4 | 5 | 5 | 3 | 5 |
| P09 | 3 | 4 | 5 | 1 | 4 | 5 |
| P11 | 0 | 2 | 5 | 2 | 2 | 3 |
| Total | 9/25 | 14/25 | 24/25 | 9/25 | 12/25 | 18/25 |

## Reading the results

- The hint helps both models on Q3 (Instruct 4 to 10 of 25, Thinking 9 to 14 of 25) but closes less than half of the distance to the netlist score.
- Q4 moves little. For Instruct it was already at the netlist level, which is near zero on these circuits; for Thinking it rises from 9 to 12 of 25 against 18 from the netlist.
- The hint names only the connections that Q0 showed to be misread on most seeds. Wrong answers that remain show two other causes:
  - Another connection is misread. Thinking on P11 (seed 2) uses the hinted R2 and C1 correctly but places R3 between IN and X; it is between X and 0.
  - The wiring is right and the analysis is wrong. Instruct on P07 (seed 1) places C1 correctly, then treats OUT as unloaded and sets it equal to X, ignoring R1 between IN and OUT.
- With 5 seeds per cell, single-circuit differences of one or two answers are within noise (for example P08 Q4 for Thinking, 5 to 3). The totals are the more reliable figures.

## From error diagnosis to the next experiment

The independent Q0 probe and the hint intervention address two different questions: whether the model reconstructs the wiring correctly, and whether supplying selected correct connections improves its answers.

| Standard-image Q0 metric | Instruct | Thinking |
| --- | ---: | ---: |
| Complete connectivity correct | 32/60 (53.3%) | 22/60 (36.7%) |
| Individual component connections correct | 261/300 (87.0%) | 242/300 (80.7%) |
| Component values correct | 299/300 (99.7%) | 295/300 (98.3%) |

Q0 uses 12 circuits × 5 seeds per model. Complete connectivity requires all five passive-component connections to be correct, with no extras; value accuracy is reported separately. Sources: [Instruct Q0](connectivity-qwen3vl8b-instruct.md) and [Thinking Q0](connectivity-qwen3vl8b-thinking.md).

**Brief interpretation.** Near-perfect value reading alongside lower connectivity accuracy localizes a substantial weakness to endpoint assignment. In the selected hint cases above, Q3 accuracy rises from 16% to 40% for Instruct and from 36% to 56% for Thinking. Q4 rises from 4% to 12% and from 36% to 48%, respectively. These gains support the relevance of connection information to downstream answers, while the remaining errors show that correcting selected endpoints is insufficient. Instruct's Q4 score is also only 12% with the full netlist on this subset, indicating an additional circuit-analysis limitation. The netlist result is a reference condition, not a strict performance ceiling.

**Why this leads to fine-tuning.** The hint supplies correct connections externally. The next experiment asks whether supervised image-to-connectivity training can help the model recover those connections itself. Evaluate the resulting model first on independent Q0 requests, then on the original image-based Q3/Q4 requests without hints or Q0 answers. Compare with the same base model under matched prompts and inference settings; retain netlist evaluation to check for changes in circuit-solving ability. Improved Q0 alone would establish task-specific reconstruction gains; improvements in unassisted Q3/Q4 would provide evidence of downstream transfer. Fine-tuning gains are not yet established.

**Scope.** Hint circuits were selected from Q0 failures, and the two models use slightly different five-circuit subsets. Repeated seeds are not independent circuits, so these are descriptive results rather than evidence of statistical significance or a general repair rate. Thinking had 5/50 capped hint responses, counted as incorrect. This intervention uses baseline prompts and must not be conflated with the separate five-step procedure experiment. A separate Q0 response does not reveal the exact graph used in a Q3/Q4 response.

## Files

- `hint-qwen3vl8b-instruct.jsonl`, `hint-qwen3vl8b-thinking.jsonl`: all responses (Thinking with reasoning).
- `hint-qwen3vl8b-instruct-scores.csv`, `hint-qwen3vl8b-thinking-scores.csv`: per-response scores.
