# V2 scoring rules

Fix these rules before collecting model responses. Values come from [keys.json](keys.json) and [answer-sheet.md](answer-sheet.md). These rules replace the P-series 0/1 rubric for N01–N08 only. Keep V2 scores separate from P-series accuracy.

## Three separate scores per response

- **Final score (0–1).** The fraction of the question's requested final items that are correct.
- **Evidence score (0–1).** The fraction of listed evidence items that are present and correct. A concise, correct equation earns full credit. Length earns nothing. Wrong evidence and missing evidence both get zero for that item; record which happened.
- **Format compliance.** Whether units, significant figures and the requested quantities are present.

A **strict pass** needs every final item correct. An **evidence pass** needs every evidence item correct and present. A correct final answer with missing evidence still counts as correct for final accuracy. Each question has equal weight in the 32-question mean. Report scores per case and per question as well.

## Tolerances

- Numerical values: max(1e-5 in SI units, 0.001 × |reference|). For a reference of exactly zero, use 1e-5 V. Convert units before grading.
- Accept equivalent formulas, any consistent sign convention for node currents, and poles listed in any order.
- Check a transfer function or response algebraically, or by its coefficients or poles, its initial and final values, and its values at 0.1, 1 and 5 ms. Three points alone do not prove two expressions are equal.
- For N04, check the left and right limits at 1 ms.
- Rounding differences are not topology errors.

## Checklist by question

| Question | Final items | Evidence items |
| --- | --- | --- |
| Q1 | Both endpoints and the value of each capacitor | Both KCL equations, correct (the key writes the Laplace variables as VX, VO, U) |
| Q2 (N01–N03, N05, N06) | V_X(0+), V_OUT(0+), both held-high limits, and the direction after the jump | Each capacitor's continuity constraint; a valid 0+ or supernode equation; valid DC equations |
| Q2 (N04) | Node voltages at 0+, 1 ms− and 1 ms+ | Capacitor voltage carried through the falling edge; valid before- and after-edge state calculations |
| Q2 (N07, N08) | V_X and V_OUT at 0+ and ∞, plus D(0+) and D(∞) | Continuity constraints and valid DC equations |
| Q3 | Transfer function; complete response; value at 1 ms (N04: at 2 ms); all internal poles with multiplicity; which modes appear in the measured output | Correct characteristic equation, initial-condition forcing, and mode coefficients or cancellation. N04: replace mode identification with the piecewise boundary and the falling-edge expression |
| Q4 (N01, N02, N05, N06) | Rejects the R1+R2+R3+R4 shortcut; correct value at 5 ms | Correct resistance seen by the capacitor, or the characteristic determinant, substituted into the response |
| Q4 (N03) | Precharge of 1 V; OUT constant at 2 V | DC state X = 3 V and OUT = 2 V, so V_C = 1 V; zero capacitor current; KCL satisfied |
| Q4 (N04) | Settles upward; post-edge start value, final value 0, pole, value at 5 ms | Pre-edge capacitor state carried through the edge; post-edge homogeneous response derived |
| Q4 (N07, N08) | New D(t) and D(1 ms); zero-state H alone is insufficient | Nonzero C·v(0−) forcing and its correct contribution to D(t) |

### Cases where a correct answer can look wrong

- **N05 Q2.** dV_OUT/dt = 0 at 0+, but OUT rises for t > 0. An answer of "zero initial slope, then rises" is correct.
- **N07 Q3.** The circuit has two internal modes, both at −1000 s⁻¹, but neither appears in D for this symmetric zero-state step. H_D = 0 is correct for Q3. Q4 shows the modes reappearing.
- **N04 Q2–Q4.** The plateau has not settled when the input falls at 1 ms. A falling-edge answer that assumes OUT had reached 2 V is wrong.

## Error labels

Use any of the following, and more than one if needed: component/value reading, connectivity, initial-condition/continuity, KCL/model setup, pole/mode, algebra/arithmetic, omitted evidence, truncation, technical failure, unclear.

A failure on the image with success on the netlist suggests sensitivity to the input format. It does not prove a visual cause until you have checked the connections the model reported.

## Evidence means what was submitted

Score the derivation the response actually shows. Do not score claims about the model's internal reasoning. If the interface displays a thinking field, keep it as an observation. Do not treat it as a complete or faithful trace, and do not score UI thinking time.
