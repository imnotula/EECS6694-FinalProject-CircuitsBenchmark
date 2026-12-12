# DeepSeek results

All runs were done in the DeepSeek web chat (chat.deepseek.com), one fresh chat per request, with DeepThink on and web search off. Each prompt was the fixed instruction from the proposal doc + the case's common instruction + one question, followed by either the netlist or the attached schematic.

| File | What | Rows |
| --- | --- | --- |
| `p-series_netlist_deepseek-pro.csv` | P01–P12, Q1–Q4, netlist only (V4 Pro has no image input) | 48 |
| `p-series_image_pilot_P01-P04.csv` | P01–P04, Q1–Q4, schematic attached | 16 |
| `v2_pilot_N01-N03-N05-N07.csv` | V2 pilot, Q1–Q4, image and netlist | 32 |

Notes

- Scores in the two P-series files are a first pass against `team/keys.json`. Q2 only checks the direction, so the C1 explanation still needs a second reader.
- The V2 file has no scores yet. It should be graded with `v2/team/scoring.md` after the SPICE check.
- When an image is attached, the web UI does not show which model answers. It is most likely the Flash vision model, not V4 Pro, so the image rows should not be paired with the V4 Pro netlist rows as the same model.
- P11_Q1 (netlist) failed once with "Send failed. Try again later" and was rerun in a new chat. Both chat links are in the note column.
- In the image pilot and V2 files, the `thinking` column holds the visible reasoning text from the web UI. The netlist file only kept the final answers; the reasoning can still be opened from the chat links.
