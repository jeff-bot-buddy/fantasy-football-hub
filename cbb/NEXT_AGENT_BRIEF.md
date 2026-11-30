# Next-agent brief: deep-dive CBB misses, look for real (stat-sig) signals

Status: handoff written 2026-11-30. Owner request: "see what in our data could have flipped the misses; if any signal is statistically significant and improves hit rate, explore it."
Read `README.md` in this folder first (model, versions, leakage rules).

## The learning (verified numbers, 2026-11-29 slate, model v2, n=45 modeled games)
- ML hit rate by model confidence: 50-55%: 5/8 | 55-65%: 6/8 | 65-80%: **5/9** (expected ~74%) | 80-90%: 11/11 | 90%+: 9/9.
- Picks under 53%: 0-3 (Radford@UMass Lowell, UTSA@SIUE, FGCU@LSU New Orleans); the one 53% pick (Loyola Chi@UMass) hit. 0-3 is ~12% likely by chance, i.e. not evidence on its own.
- **"Favorites lost a lot yesterday" is NOT supported:** DK favorites won 35/45 = 78%; Nov 3-28 baseline is 77.8% (n=878). So the misses were not a bad-luck day for favorites.
- The mid-range overconfidence IS visible in a bigger sample: walk-forward backtest (919 games) predicted 0.60 vs actual 0.49 for p in 0.5-0.7; adversary also found favorites with |DK line|<6 win ~52% vs ~61% predicted (n=450).
- EXPLORATORY, found by eyeballing (NOT pre-registered, may be noise): near pick'em games (|DK line| < 2, non-neutral) the DK favorite won only 43.5% (n=92, ~1.2 SE below 50%); 2-4 pts: 53.2% (n=111); 4-7 pts: 70.4% (n=108). Possible favorite/home-label bias in early-season pick'ems; or nothing.
- Bigger finding from v3 work: KenPom model adds ~0 beyond the DK close (OLS margin = -0.11*model + 1.09*DK; bootstrap CI on model weight -0.40..+0.19). So the bar for any new signal is "improves on DK", not "improves on our model".

## The 9 ML misses on 11/29 to study (pre-game state is in predictions/predictions_v2_2026-11-29_FROZEN.json)
Memphis@Dayton (N) 73% | Niagara@Maine (N) 63% | Radford@UMass Lowell (N) 50% | North Dakota@Green Bay 75% | Utah State@New Mexico 68% | Grambling@Southern Miss 75% | UTSA@SIUE 52% | South Florida@Saint Louis (N) 65% | FGCU@LSU New Orleans 52%.
Note 5 of 9 were neutral-site games (neutral = 9 of 50 on the slate): check whether neutral/semi-home handling is the leak (known issue: ESPN neutral flag vs KenPom Home/Semi-Home labels disagreed on Radford/UMass Lowell).

## Method guardrails (do not skip; this is where past work could fool us)
1. **Do not mine 9 misses for stories.** 9 games can justify any narrative. Use the misses only to generate hypotheses, then test each on the full historical sample (>=1,100 games now; backfill more, see below).
2. **Pre-register the hypothesis list** (write it in this file before testing). Count it. Control false discoveries (Bonferroni or Benjamini-Hochberg across the full list). Report every hypothesis tested, including the failures.
3. Walk-forward only (fit on dates < d, predict d). Use `archive&d=<game date>` KenPom snapshots (pre-game for that date; "current" ratings leak). Never tune on the 11/30 slate results (v3 is frozen at commit 8377d9a).
4. Success = out-of-sample log loss / Brier improvement over the DK-only baseline (0.494 logloss, margin MAE 9.80 on Nov 3-28), AND ATS/ML ROI vs DK with a confidence interval that excludes 0 after multiplicity correction. Otherwise the correct conclusion is "no edge", which is a valid result.
5. Beware sample size: n=1,126 gives SE ~1.3 pts on a win rate; detecting a 2-pt edge needs several thousand games. Backfill the 2025-26 season if reachable (KenPom `archive` with earlier dates / `ratings&y=2026`; ESPN scoreboard by date + summary `pickcenter` for DK lines). Unverified that those older odds/archives are available: test first.

## Candidate hypotheses (starting list; prune/extend, then pre-register)
- H1 near-pick'em favorite bias (the 43.5% above): does DK-favorite win rate for |line|<2 differ from 50% on a bigger sample?
- H2 mid-range probability calibration: fit isotonic/Platt on walk-forward residuals; does it beat plain logistic OOS? (A power-link fix was tested and rejected: gamma=1.0 best.)
- H3 neutral / semi-home handling: neutral-site results vs model residual by KenPom `Location` label (Home / Semi-Home / Neutral); does the label explain misses?
- H4 line movement: open vs close (and morning vs close) as a signal; ESPN gives opening lines in the scoreboard payload `open` fields (check). Sharp-money proxy.
- H5 KenPom extras via API (`four-factors`, `misc-stats`, `height`/experience, `pointdist`): style mismatches (turnover forcing vs careless, offensive rebounding vs poor D-reb), tempo mismatch variance (affects totals more than sides).
- H6 Luck / SOS / early-season rating uncertainty: games where one team has played few D1 opponents (ratings noisy) are where the market may be less sharp.
- H7 rest/travel/day-of-week/tip time; conference vs non-conference; MTE/neutral tournaments (4 of the 9 misses were in neutral events).
- H8 totals: model total ran +3.9 low on 11/29 and DK ran +4.7 low (slate ran hot, OT outliers 233/211). Does pace/OT variance explain a general under-prediction of totals early season, or was it noise?
- H9 injuries/news: Utah State@New Mexico moved 7 pts toward New Mexico on news the model could not see. Is there a cheap public injury/lineup feed to include? (Likely the only source of true edge over a closing line is information the line has not priced; closing lines usually have it.)

## Known data/code facts
- Files: `cbb.py` (model + name mapper), `dev3.py` (history rows incl. DK lines), `wf3.py` (walk-forward comparison), `v3_predict.py`, `score3.py`, `pull_odds.py`, `cache_arch.py`. They expect a scratch `data/` dir (kp.json, hist.json, arch_d.json, hist_odds.json) rebuilt by `pull_odds.py` / `cache_arch.py` plus the pulls in `v2.py` history (not all committed; rebuild from KenPom API + ESPN).
- KenPom API works through the session proxy (no key needed); ESPN scoreboard/summary public.
- Name mapping gotchas fixed: West Florida & New Haven ARE D1; LSU New Orleans, IU Indy, USC Upstate, Charleston, Cal Baptist, CSUN, SEMO, FIU etc. in `cbb.py` OVR. 5 of 50 games/day are typically non-D1 (no rating).
- ESPN `summary.pickcenter` historical lines: provider DraftKings, spread = home-perspective (negative = home favored); open/close timestamp NOT verifiable; adversary found no sign of post-game contamination (residual sd 11.9, no correlation with outcome beyond the line).
- v3 scoring runs automatically-ish: scheduled for 12:30 AM ET Dec 1 (Nov 30 slate, 10 modeled games). Compare to avoid re-deriving: do not re-tune on those results.
