# CBB prediction experiment (side project; separate from the fantasy-football plan)

Built 2026-11-29/30 from KenPom API ratings (possessions x efficiency, home-court adj) + ESPN/DraftKings lines.

## Key finding (walk-forward, 1,126 games Nov 3-28, each predicted with prior-day ratings only)
| Model | margin MAE | total MAE | win log loss |
|---|---|---|---|
| KenPom model, fitted slope/HCA | 9.99 | 13.43 | 0.502 |
| DK closing line, recalibrated | **9.80** | **13.02** | **0.494** |
| Model+DK OLS blend | 9.83 | 13.09 | 0.494 |

Fitted blend: margin = -0.11*model + 1.09*DK; total = 0.04*model + 0.92*DK. **The KenPom model adds ~zero information on top of the DK close.**
So v3 is market-anchored: DK line where one exists, model only when there is no line.

## Versions (all frozen with sha256 in the scoring output)
- v1 (11/29, sha b18fd5bb), v2 (11/29, sha e41bb4df): model-first. Scored vs actual in `../CBB_2026-11-29_predictions_vs_actual.md`.
- v3 (11/30, sha 5539e0af): market-anchored; frozen before first tip (17:00Z). Score with `python3 -I score3.py predictions/predictions_v3_2026-11-30_FROZEN.json` after games end.

## Known limits
- Leakage rule: KenPom `ratings` (current) includes games already played; use `archive&d=<game date>` (pre-game for that date) or `ratings` only when DataThrough = day before the slate.
- Scripts expect a scratch `data/` dir (kp.json, hist.json, arch_d.json, hist_odds.json) created by pull_odds.py / cache_arch.py; not committed.
- Small samples (45 and 10 games): ATS/OU splits are not statistically distinguishable from 50%.
- Unfixed from the v2 review: win-prob mid-range overconfidence (power-link fix tested and rejected), 5/50 and 5/15 games are non-D1 and unmodeled.
