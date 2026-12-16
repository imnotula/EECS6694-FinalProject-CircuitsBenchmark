### Accuracy by question and condition (all seeds)

| Question | netlist | image | ablation | noinput |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 44/60 (73%) | 51/60 (85%) | 48/60 (80%) | 0/60 (0%) |
| Q2 | 28/60 (47%) | 34/60 (57%) | 34/60 (57%) | 26/60 (43%) |
| Q3 | 57/60 (95%) | 35/60 (58%) | 35/60 (58%) | 0/60 (0%) |
| Q4 | 43/60 (72%) | 29/60 (48%) | 23/60 (38%) | 3/60 (5%) |
| Q2–Q4 | 128/180 (71%) | 98/180 (54%) | 92/180 (51%) | 29/180 (16%) |

### Matched pairs, image vs netlist (per-item majority over seeds)

| Question | both right | image only | netlist only | both wrong |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 9 | 1 | 1 | 1 |
| Q2 | 3 | 5 | 1 | 3 |
| Q3 | 8 | 0 | 4 | 0 |
| Q4 | 4 | 1 | 6 | 1 |

### Junction-dot ablation, baseline vs small dots (per-item majority over seeds)

| Question | both right | right → wrong | wrong → right | both wrong |
| --- | ---: | ---: | ---: | ---: |
| Q1 | 10 | 0 | 1 | 1 |
| Q2 | 5 | 3 | 3 | 1 |
| Q3 | 8 | 0 | 0 | 4 |
| Q4 | 4 | 1 | 1 | 6 |

### Image → netlist transcription

Fully correct: 24/60 (40%)

| Case | correct / seeds | components wrong (count over seeds) |
| --- | ---: | --- |
| P01 | 5/5 |  |
| P02 | 2/5 | C1×3 |
| P03 | 0/5 | R1×1, R2×5, R3×5 |
| P04 | 4/5 | R3×1, R4×1 |
| P05 | 4/5 | C1×1, R1×1, R2×1 |
| P06 | 5/5 |  |
| P07 | 0/5 | C1×3, R1×4, R3×1 |
| P08 | 0/5 | C1×5 |
| P09 | 0/5 | C1×5 |
| P10 | 1/5 | R2×1, R3×3, R4×4 |
| P11 | 0/5 | C1×1, R2×5, R3×1, R4×1 |
| P12 | 3/5 | C1×1, R1×1, R2×2, R3×1, R4×1 |

### Scoring status

auto: 734, fallback: 20, human: 213, invalid: 43, review: 10
