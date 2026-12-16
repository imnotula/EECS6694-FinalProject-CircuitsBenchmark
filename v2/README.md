# V2 diagnostic set · N01–N08

The P series reached its ceiling: DeepSeek answered all 48 netlist prompts correctly. V2 keeps the same nodes (IN, X, OUT, 0) and the same image-vs-netlist comparison, but its questions are harder to answer by pattern matching alone. Each case asks for initial and final values, a transfer function, the full time response and the circuit's poles. The cases are built in controlled pairs, so a shortcut that works on one case fails on its partner.

This folder follows the P-series layout: one folder per case with a netlist, a question sheet and a schematic, plus ablation drawings and a team-only key.

| Case | What changes | Why it is diagnostic |
| --- | --- | --- |
| [N01](inputs/N01) | Anchor: floating C1 between X and OUT | OUT jumps at 0+, then falls; both node voltages jump together |
| [N02](inputs/N02) | N01 with C1 moved to X–ground | Same steady state and same pole as N01, but OUT starts at 0 and rises |
| [N03](inputs/N03) | N01 with C1 precharged to +3 V | Tests whether the model treats the capacitor as initially uncharged anyway; Q4 asks for the precharge that removes the transient |
| [N04](inputs/N04) | N01 driven by a 1 ms pulse | The input falls before the output settles; the capacitor's voltage must carry across the edge |
| [N05](inputs/N05) | Two grounded capacitors | Two coupled modes; OUT starts with zero slope |
| [N06](inputs/N06) | Floating C1 plus grounded C2 | The capacitance matrix has off-diagonal terms |
| [N07](inputs/N07) | Two matched dividers, measured as D = V_X − V_OUT | Two internal modes, but they cancel in D under a symmetric step |
| [N08](inputs/N08) | N07 with only R4 changed | Symmetry broken; both modes appear in D |

Eight cases × four questions × two formats gives 64 requests per model. These are eight circuit/condition instances, not eight independent topologies. N01–N06 use the same resistor wiring as P-series family A (IN feeds OUT through X). N07–N08 use a new wiring with no X–OUT resistor. Keep family A cases on the same side of any train/test split as P01, P05 and P09.

## Layout

```
v2/
  inputs/N0x/          circuit.cir · questions.md · schematic.png   (give to models)
  inputs/prompts_64.jsonl                                           (one complete prompt per request)
  ablations/N0x/       small-junctions.png · net-labels.png         (visual controls)
  team/                keys.json · catalog.md · answer-sheet.md · scoring.md
                       pilot-first-four.csv · results-template.csv · spice/ · design-notes-zh.md
  tools/               designs.py · physics.py · draw.py · build.py · check_keys.py
```

Keep `team/` outside every model session, as with the P series.

## Run it

1. Start with the pilot cases **N01, N03, N05, N07**. They cover the anchor, the nonzero initial state, the two-mode network and the cancellation case. The shuffled [pilot log](team/pilot-first-four.csv) schedules 64 requests: 4 cases × 4 questions × 2 formats × 2 model slots.
2. Use a fresh session for every request. For an image request, attach only that case's `schematic.png` and send the matching `image` row of [prompts_64.jsonl](inputs/prompts_64.jsonl). For a netlist request, send the matching `netlist` row, which already contains the netlist. When running by hand, copy the common instruction, the case conditions and exactly **one** question from the case's `questions.md`.
3. Record the model name exactly as the interface shows it, mark the version unknown if it isn't displayed, and note the reasoning toggle, that tools were off, the timestamp and any retries. Retry technical failures with the identical prompt and keep the failure record. Never retry a wrong answer.
4. Score with [team/scoring.md](team/scoring.md). V2 keeps final accuracy, evidence and format compliance separate, so do not merge its scores with the P-series 0/1 accuracy.

## Visual controls

- `small-junctions.png` draws the same circuit with junction dots shrunk from 5.5 to 3.25 drawing units. This is the same ablation as the P series.
- `net-labels.png` is the drawing from the original V2 package. Each part is drawn on its own, and its terminals are named with net labels, so there are no wires to trace. Comparing it with `schematic.png` separates errors in following wires from errors in circuit analysis.

## Verification status

Three independent computations of every answer agree to at least six significant digits:

1. the answer key shipped with the original V2 package, derived symbolically with sympy;
2. `tools/physics.py`, an exact solver that uses only numpy and fractions and generated `team/keys.json`;
3. `tools/check_keys.py`, which re-parses each netlist and recomputes the transfer function at complex test points, the G and C matrices, the poles, and the sample values at 1, 2 and 5 ms using scipy's matrix exponential. Run `python v2/tools/check_keys.py`; it needs scipy in addition to `requirements.txt`. When `build.py` draws each schematic, it also traces the drawn wires and checks that every part lands on the nodes listed in its netlist.

**No SPICE run has been done yet.** `team/spice/` contains one ngspice deck per case, plus the Q4 initial-state decks for N03, N07 and N08. Each deck uses `IC=` and `uic`. Run `ngspice -b team/spice/N01.cir` and compare its `.meas` output with `keys.json`: `y0` is the value just after the edge, and `y1`/`y2` are the values at 1 ms and 5 ms. For N04 the probes are at 0+, 1 ms−, 1 ms+, 2 ms and 5 ms.

## Changes from the V2 package

- The schematics are now wired drawings in the P-series style, generated by `tools/draw.py`. The original drawings are kept as `ablations/N0x/net-labels.png`.
- The netlists now use P-series formatting: a title line, kΩ and µF values, and no `IC=` or comment lines. Components, nodes, values and source timing are unchanged. Initial conditions are stated in the prompt text, so the image and netlist prompts carry the same information.
- Question wording is unchanged. The netlist prompts now put `SPICE netlist:` before the netlist, as in the P-series runs.

## Rebuild

From the repository root, with the packages in `requirements.txt` installed:

```sh
python v2/tools/build.py
```

This rewrites `inputs/`, `ablations/N0x/small-junctions.png`, and everything in `team/` except `scoring.md` and `design-notes-zh.md`. The `net-labels.png` drawings come from the original package and are not regenerated.
