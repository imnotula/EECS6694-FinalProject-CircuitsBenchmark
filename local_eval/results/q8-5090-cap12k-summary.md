### Accuracy by question and condition (all seeds)

| Question | netlist | image | ablation | noinput |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 57/60 (95%) | 49/60 (82%) | 43/60 (72%) | 0/60 (0%) |
| Q2 | 32/60 (53%) | 33/60 (55%) | 23/60 (38%) | 27/60 (45%) |
| Q3 | 38/60 (63%) | 13/60 (22%) | 17/60 (28%) | 0/60 (0%) |
| Q4 | 9/60 (15%) | 2/60 (3%) | 5/60 (8%) | 2/60 (3%) |
| Q2–Q4 | 79/180 (44%) | 48/180 (27%) | 45/180 (25%) | 29/180 (16%) |

### Matched pairs, image vs netlist (per-item majority over seeds)

| Question | both right | image only | netlist only | both wrong |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 10 | 0 | 2 | 0 |
| Q2 | 5 | 2 | 3 | 2 |
| Q3 | 2 | 0 | 7 | 3 |
| Q4 | 0 | 0 | 0 | 12 |

### Junction-dot ablation, baseline vs small dots (per-item majority over seeds)

| Question | both right | right → wrong | wrong → right | both wrong |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 8 | 2 | 1 | 1 |
| Q2 | 1 | 6 | 3 | 2 |
| Q3 | 2 | 0 | 2 | 8 |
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

auto: 683, fallback: 72, human: 231, invalid: 14, manual: 2, review: 18
