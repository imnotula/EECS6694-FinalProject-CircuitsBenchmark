### Accuracy by question and condition (all seeds)

| Question | netlist | image | ablation | noinput |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 39/60 (65%) | 49/60 (82%) | 43/60 (72%) | 0/60 (0%) |
| Q2 | 9/60 (15%) | 14/60 (23%) | 11/60 (18%) | 26/60 (43%) |
| Q3 | 32/60 (53%) | 7/60 (12%) | 8/60 (13%) | 0/60 (0%) |
| Q4 | 3/60 (5%) | 1/60 (2%) | 0/60 (0%) | 2/60 (3%) |
| Q2–Q4 | 44/180 (24%) | 22/180 (12%) | 19/180 (11%) | 28/180 (16%) |

### Matched pairs, image vs netlist (per-item majority over seeds)

| Question | both right | image only | netlist only | both wrong |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 9 | 1 | 1 | 1 |
| Q2 | 0 | 1 | 1 | 10 |
| Q3 | 0 | 0 | 8 | 4 |
| Q4 | 0 | 0 | 0 | 12 |

### Junction-dot ablation, baseline vs small dots (per-item majority over seeds)

| Question | both right | right → wrong | wrong → right | both wrong |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 8 | 2 | 1 | 1 |
| Q2 | 0 | 1 | 1 | 10 |
| Q3 | 0 | 0 | 1 | 11 |
| Q4 | 0 | 0 | 0 | 12 |

### Image → netlist transcription

Fully correct: 15/60 (25%)

| Case | correct / seeds | components wrong (count over seeds) |
| --- | ---: | --- |
| P01 | 5/5 |  |
| P02 | 0/5 | C1×5, R1×5 |
| P03 | 0/5 | R2×5, R3×5 |
| P04 | 2/5 | R4×3 |
| P05 | 1/5 | R2×4, R4×4 |
| P06 | 2/5 | R2×1, R3×3 |
| P07 | 0/5 | C1×5, R1×5 |
| P08 | 0/5 | C1×5, R3×5, R4×3 |
| P09 | 0/5 | C1×5 |
| P10 | 0/5 | C1×3, R3×2, R4×5 |
| P11 | 0/5 | R2×5 |
| P12 | 5/5 |  |

### Scoring status

auto: 540, fallback: 61, human: 125, invalid: 275, manual: 2, review: 17
