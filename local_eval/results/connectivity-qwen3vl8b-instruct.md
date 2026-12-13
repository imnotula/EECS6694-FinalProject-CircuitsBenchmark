# Connectivity reconstruction (Q0): Qwen3-VL-8B-Instruct

Run 2026-12-13. Same question, images and scoring as `connectivity-qwen3vl8b-thinking.md`; only the model variant and its recommended sampling differ.

## Setup

- Model: `Qwen/Qwen3-VL-8B-Instruct-GGUF`, `Q8_0` weights, `F16` vision projector, SHA-256 verified; llama.cpp `b13034`; RTX 5090.
- Sampling: temperature 0.7, top-p 0.8, top-k 20, presence penalty 1.5. Seeds 1-5. Cap 12,000 tokens.
- 120 requests: 12 standard schematics and 12 small-junction versions. All finished; every answer was valid JSON of about 110 tokens with no visible working.

## Results

### schematic (60 responses)

- Valid JSON: 60/60
- Whole circuit correct (all five parts, no extras): 32/60
- Component connections correct: 261/300
- Component values correct: 299/300

| Case | whole circuit correct / seeds | connections correct | wrong connections (model's nodes × count) |
| --- | ---: | ---: | --- |
| P01 | 5/5 | 25/25 |  |
| P02 | 2/5 | 21/25 | C1:0-IN ×2, R2:0-OUT ×1, R3:OUT-X ×1 |
| P03 | 5/5 | 25/25 |  |
| P04 | 5/5 | 25/25 |  |
| P05 | 5/5 | 25/25 |  |
| P06 | 5/5 | 25/25 |  |
| P07 | 0/5 | 15/25 | C1:0-IN ×5, R1:OUT-X ×5 |
| P08 | 0/5 | 20/25 | C1:0-IN ×2, C1:IN-X ×3 |
| P09 | 0/5 | 15/25 | C1:0-IN ×5, R1:OUT-X ×5 |
| P10 | 5/5 | 25/25 |  |
| P11 | 0/5 | 20/25 | R2:OUT-X ×5 |
| P12 | 0/5 | 20/25 | R2:0-OUT ×4, R2:OUT-X ×1 |

By component: C1 43/60, R1 50/60, R2 49/60, R3 59/60, R4 60/60

### small-junctions (60 responses)

- Valid JSON: 60/60
- Whole circuit correct (all five parts, no extras): 29/60
- Component connections correct: 259/300
- Component values correct: 300/300

| Case | whole circuit correct / seeds | connections correct | wrong connections (model's nodes × count) |
| --- | ---: | ---: | --- |
| P01 | 5/5 | 25/25 |  |
| P02 | 4/5 | 24/25 | R2:0-OUT ×1 |
| P03 | 5/5 | 25/25 |  |
| P04 | 5/5 | 25/25 |  |
| P05 | 5/5 | 25/25 |  |
| P06 | 0/5 | 20/25 | R2:0-X ×5 |
| P07 | 0/5 | 15/25 | C1:0-IN ×2, C1:IN-X ×3, R1:OUT-X ×5 |
| P08 | 0/5 | 20/25 | C1:IN-X ×5 |
| P09 | 0/5 | 15/25 | C1:0-IN ×5, R1:OUT-X ×5 |
| P10 | 5/5 | 25/25 |  |
| P11 | 0/5 | 20/25 | R2:OUT-X ×5 |
| P12 | 0/5 | 20/25 | R2:OUT-X ×5 |

By component: C1 45/60, R1 50/60, R2 44/60, R3 60/60, R4 60/60



## Against the Thinking variant

| | Instruct | Thinking |
| --- | ---: | ---: |
| Whole circuit correct, standard | 32/60 | 22/60 |
| Whole circuit correct, small junctions | 29/60 | 13/60 |
| Single connections correct, standard | 261/300 | 242/300 |
| Single connections correct, small junctions | 259/300 | 220/300 |
| Values correct, standard | 299/300 | 295/300 |

## Reading the results

- Instruct reads wiring better than Thinking here, and is barely affected by smaller junction dots (32/60 to 29/60, against 22/60 to 13/60).
- Its answers are all-or-nothing by circuit: seven circuits are right on every seed and five (P07, P08, P09, P11, P12) on none, with the same wrong connection repeated across seeds.
- The capacitor-to-ground circuits fail as with Thinking: in P07, P08 and P09, C1 (X to ground) is reported as IN-0 or IN-X on every seed. P02 has the same layout and fails on three of five seeds.
- In P11 and P12, R2 is reported as OUT-X on most seeds.

## Files

- `connectivity-qwen3vl8b-instruct.jsonl`: all responses.
- `connectivity-qwen3vl8b-instruct-scores.csv`: one row per response.
