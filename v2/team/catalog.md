# V2 team catalog

Eight circuit/condition instances for development, not eight independent topologies. N01–N06 use P-series wiring A (IN feeds OUT through X); N07–N08 use a new wiring E with no X–OUT resistor. The measured output is OUT except in N07–N08, where it is D = V_X − V_OUT. Full-precision values are in [keys.json](keys.json); every question is spelled out in [answer-sheet.md](answer-sheet.md).

| ID | Wiring | Capacitors | Change from N01 | Measured | At 0+ (V) | Settled (V) | Poles (s⁻¹) | At 1 ms (V) | Q4 key |
| --- | --- | --- | --- | --- | ---: | ---: | --- | ---: | --- |
| N01 | A | C1 X–OUT 2 µF | Anchor; previous T01. Floating C1 between X and OUT. | V_OUT | 2.66667 | 2 | -333.333 | 2.47769 | shortcut invalid; 2.12592 V at 5 ms |
| N02 | A | C1 X–0 2 µF | N01 with C1 moved from X-OUT to X-ground. | V_OUT | 0 | 2 | -333.333 | 0.566937 | shortcut invalid; 1.62225 V at 5 ms |
| N03 | A | C1 X–OUT 2 µF | N01 with C1 precharged to +3 V. | V_OUT | 0.666667 | 2 | -333.333 | 1.04462 | precharge 1 V; OUT = 2 V |
| N04 | A | C1 X–OUT 2 µF | N01 driven by a 1 ms pulse; falls before settling. | V_OUT | 2.66667 | — (falls at 1 ms) | -333.333 | 2.47769 | upward from -0.188979 V; -0.0498144 V at 5 ms |
| N05 | A | C1 X–0 2 µF, C2 OUT–0 1 µF | Two grounded capacitors (RC ladder); previous T04. | V_OUT | 0 | 2.32258 | -284.212, -757.455 | 0.178801 | shortcut invalid; 1.45658 V at 5 ms |
| N06 | A | C1 X–OUT 1 µF, C2 OUT–0 2 µF | Floating C1 plus grounded C2; previous T05. | V_OUT | 0 | 2.66667 | -215.635, -1159.36 | 0.912864 | shortcut invalid; 2.03036 V at 5 ms |
| N07 | E | C1 X–0 1 µF, C2 OUT–0 1 µF | Symmetric twin dividers; differential output cancels. | D | 0 | 0 | -1000, -1000 | 0 | D(1 ms) = 0.367879 V; H alone insufficient |
| N08 | E | C1 X–0 1 µF, C2 OUT–0 1 µF | N07 with only R4 changed; symmetry broken. | D | 0 | -1 | -750, -1000 | -0.214172 | D(1 ms) = 0.153707 V; H alone insufficient |
