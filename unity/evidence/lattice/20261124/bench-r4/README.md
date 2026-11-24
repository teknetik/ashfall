# R4 native bench

The Linux player packaged from `9f41a532c` passed all 58 checks in the real-input bench route. The route opens the bench through Build by hand, pins and unpins the recipe with K, and plays the first two stages by mouse. At Open the servo, Esc and re-entry preserve stage `s2` and the next action `s2.swap:open`.

| Player resolution | Gap between instruction labels | Inset under the keyboard label |
|---|---:|---:|
| 1920 × 1080 | 13.0 logical px | 21.0 logical px |
| 1280 × 720 | 13.5 logical px | 21.0 logical px |

Both captures show the complete wrapped keyboard instructions inside the border. The layout extracts are taken from the corresponding QA snapshots. The [previous bench report](../navigation-r3/bench-report.json) records the R3 1080p layout failure.
