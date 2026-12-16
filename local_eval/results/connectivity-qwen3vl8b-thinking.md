# Connectivity reconstruction: Qwen3-VL-8B-Thinking

Run 2026-12-13. The model sees one schematic and must return a JSON object giving, for every resistor and capacitor, its value and its two endpoint nodes. No voltages or time constants are asked for, so this isolates reading the drawing.

## Setup

- Model: `Qwen/Qwen3-VL-8B-Thinking-GGUF`, `Q8_0` weights, `F16` vision projector, SHA-256 verified; llama.cpp `b13034`; RTX 5090.
- Sampling: temperature 1.0, top-p 0.95, top-k 20, no presence penalty. Seeds 1-5. Cap 20,000 tokens including thinking.
- Inputs: the 12 `inputs/Pxx/schematic.png` files and the 12 `ablations/Pxx/small-junctions.png` files; 120 requests. Images sent at full size (about 2,320 prompt tokens).
- 118 answers finished, 2 hit the token cap; one answer per image set was not valid JSON. Those count as wrong.

## Prompt

```
Given the circuit schematic, reconstruct its complete
electrical connectivity.

For every resistor and capacitor, identify:

1. Component reference label
2. Component value
3. First endpoint node
4. Second endpoint node

Use IN, X, OUT and 0 where applicable.
Nodes connected by uninterrupted wires must share
the same node identifier.

Do not calculate voltages or time constants.
Do not simplify the circuit.

Return only a JSON object in the following format:

{
  "R1": {"nodes": ["IN", "X"], "value": "2k"},
  "R2": {"nodes": ["X", "0"], "value": "4k"}
}
```

## Scoring

Against `inputs/Pxx/circuit.cir`. A connection is correct when the unordered pair of nodes matches (GND counts as 0). A value is correct when it equals the reference after unit normalisation (2k = 2 kΩ = 2000; 1.5u = 1.5 µF). "Whole circuit correct" needs all five connections right and no extra components.

## Results

### schematic (60 responses)

- Valid JSON: 59/60
- Whole circuit correct (all five parts, no extras): 22/60
- Component connections correct: 242/300
- Component values correct: 295/300

| Case | whole circuit correct / seeds | connections correct | wrong connections (model's nodes × count) |
| --- | ---: | ---: | --- |
| P01 | 3/5 | 23/25 | C1:0-OUT ×1, R4:OUT-X ×1 |
| P02 | 2/5 | 22/25 | C1:0-IN ×2, C1:IN-X ×1 |
| P03 | 0/5 | 18/25 | R2:0-X ×1, R2:OUT-X ×1, R3:0-OUT ×1, R3:OUT-X ×4 |
| P04 | 3/5 | 22/25 | R3:IN-X ×1, R4:0-X ×1, R4:OUT-X ×1 |
| P05 | 5/5 | 25/25 |  |
| P06 | 2/5 | 21/25 | R2:0-X ×2, R3:0-OUT ×1, R3:OUT-X ×1 |
| P07 | 0/5 | 16/25 | C1:IN-X ×5, R1:OUT-X ×3, R2:IN-X ×1 |
| P08 | 0/5 | 20/25 | C1:IN-X ×5 |
| P09 | 0/5 | 17/25 | C1:0-IN ×1, C1:IN-X ×4, R1:OUT-X ×2, R4:OUT-X ×1 |
| P10 | 1/5 | 15/25 | C1:missing ×1, R1:missing ×1, R2:missing ×1, R3:OUT-X ×1, R3:X-X ×1, R3:missing ×1, R4:0-OUT ×1, R4:OUT-X ×2, R4:missing ×1 |
| P11 | 1/5 | 18/25 | C1:0-OUT ×3, R2:0-OUT ×1, R2:OUT-X ×3 |
| P12 | 5/5 | 25/25 |  |

By component: C1 37/60, R1 54/60, R2 50/60, R3 49/60, R4 52/60

### small-junctions (60 responses)

- Valid JSON: 59/60
- Whole circuit correct (all five parts, no extras): 13/60
- Component connections correct: 220/300
- Component values correct: 295/300

| Case | whole circuit correct / seeds | connections correct | wrong connections (model's nodes × count) |
| --- | ---: | ---: | --- |
| P01 | 2/5 | 18/25 | C1:missing ×1, R1:missing ×1, R2:missing ×1, R3:missing ×1, R4:OUT-X ×2, R4:missing ×1 |
| P02 | 0/5 | 13/25 | C1:0-IN ×2, C1:IN-X ×3, R1:OUT-X ×5, R2:0-X ×1, R3:0-X ×1 |
| P03 | 0/5 | 14/25 | R1:X-Y ×1, R2:0-X ×2, R2:OUT-X ×2, R2:X-Y ×1, R3:0-OUT ×1, R3:OUT-X ×3, R3:OUT-Y ×1 |
| P04 | 1/5 | 17/25 | C1:N-X ×1, R1:0-N ×1, R1:0-X ×1, R2:N-X ×1, R3:IN-X ×3, R4:N-OUT ×1 |
| P05 | 3/5 | 23/25 | R2:0-X ×1, R2:OUT-X ×1 |
| P06 | 4/5 | 24/25 | R2:0-X ×1 |
| P07 | 0/5 | 14/25 | C1:IN-X ×5, R1:OUT-X ×5, R3:R1-X ×1 |
| P08 | 0/5 | 20/25 | C1:IN-X ×5 |
| P09 | 0/5 | 17/25 | C1:0-IN ×1, C1:IN-X ×4, R1:OUT-X ×2, R4:IN-X ×1 |
| P10 | 0/5 | 19/25 | R3:OUT-X ×1, R4:0-OUT ×1, R4:OUT-X ×4 |
| P11 | 0/5 | 18/25 | C1:0-OUT ×1, R2:OUT-X ×5, R4:X-X ×1 |
| P12 | 3/5 | 23/25 | R2:0-OUT ×1, R2:OUT-X ×1 |

By component: C1 37/60, R1 44/60, R2 42/60, R3 48/60, R4 49/60



## Reading the results

- Values are read almost perfectly (295/300); connections are the problem.
- On the standard drawings the whole circuit is right in 22 of 60 attempts, and 242 of 300 single connections are right.
- C1 is the weakest part (37/60). In P07, P08 and P09 the capacitor sits between X and ground, and the model reports it between IN and X on nearly every seed.
- P05 and P12 are read correctly on every seed; P03, P07, P08 and P09 never.
- With smaller junction dots, whole-circuit accuracy falls from 22/60 to 13/60 and single connections from 242/300 to 220/300. R1 and R2 lose the most.

## Files

- `connectivity-qwen3vl8b-thinking.jsonl`: all responses with the model's reasoning.
- `connectivity-qwen3vl8b-thinking-scores.csv`: one row per response, with the wrong parts and the nodes the model gave.
- `../connectivity.py`: runner and scorer.
