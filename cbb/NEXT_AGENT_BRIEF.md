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

---
# PRE-REGISTRATION (written 2026-11-30, committed BEFORE any hypothesis test was run)
Only data-availability counts and line sign-convention checks (no outcomes) were examined before this section was written. Anything below the "RESULTS" header, if present, was produced after this commit.

## A. Data availability (verified 2026-11-30)
| Sample | Seasons/dates | Book | Pre-game lines? | Role |
|---|---|---|---|---|
| **A (primary, DK)** | 2025-26 season (DK lines on ESPN `summary.pickcenter` from ~Nov 20 2025) + Nov 1-29 2026 | DraftKings | open+close spread, total, ML | **S2 = confirmation sample (hypotheses were NOT derived from it). S3 (Nov 2026) = discovery sample (hypotheses came from it): reported, never counted toward significance.** |
| **B (replication, ESPN BET)** | 2024-25 season + early Nov 2025 gap | ESPN BET (core API provider 58; provider 59 = LIVE odds, never used) | open/close | replication in a different book; NOT mixed into A's training |
| KenPom | `archive&d=<slate date>` = ratings through d-1 (verified: teams that played on d change between the d and d+1 snapshots, not between d-1 and d). `*Final` fields dropped at ingest. | | | |
| KenPom extras | `four-factors`, `misc-stats`, `height`, `pointdist` accept only `y=` (end-of-season values) -> **leak for any historical game; NOT used.** H5 uses ESPN box-score rolling stats instead (strictly prior games). | | | |
Excluded entirely: any game dated >= 2026-11-30 (frozen v3 slate). Nov 29 games are in S3 (discovery) as they generated the hypotheses.
Unit = one completed game with both teams in the KenPom archive of that slate date and a pre-game spread + total. Postseason included. Slate date = ESPN scoreboard date (ET).

## B. Common machinery (fixed; implemented in `engine.py`, committed with this section; feature code in `engine.feat()` IS the spec)
- Walk-forward **within each book sample as one chronological chain** (A: S2 then S3, so S3 trains on S2 + earlier S3; B: S1 then early-Nov-2025 gap). For date d fit on games dated < d; predict date d. Warm-up: first 400 lined games are training-only. Same-day games never train.
- Notation: L = close expected home margin (= -home spread; sign verified against open-favorite flags: 6,043/6,043 agree for DK open; ESPN BET 100%), T = close total, m = home margin, t = total, y = 1{m>0}. "neutral" = ESPN neutralSite flag unless H3 says otherwise.
- **Line-hygiene filter (no outcome info; applied before any test):** drop a game if |L|>=3 and the de-vigged ML-implied P(home) is on the opposite side of 0.5 from L, or if |L|<3 and ML-implied P is >0.97 or <0.03 (symptoms of a live/post-decision price). Dropped counts are reported. Residual limitation: ESPN `close` has no timestamp, so a pre-tip close cannot be proven; contamination would mostly make B0 look better than it is (bias against finding edge) but could manufacture apparent value in H4/H11/ML-ROI.
- **Baseline B0 (user's "DK-only")**: logit P(home) = k*L (k by MLE, no intercept); margin = c0 + c1*L (OLS); total = d0 + d1*T (OLS). Probabilities clipped [0.005,0.995] for ALL models.
- **Alt model for h** adds a fixed feature block X_h to B0: prob = logistic(k*L + b'X_h), margin = OLS on [1, L, X_h], total = OLS on [1, T, X_h] (H8). Columns of X_h standardized with the training fold only; ridge lambda=1 on the SUMMED loss (i.e. essentially unpenalized; it only stabilizes the fit). Exceptions: H2b = isotonic of P(favorite wins) on |L| (symmetric in sign(L); PAV step function; no interpolation); H12 = B0 plus a free intercept (a restriction test of B0's no-intercept constraint).
- Per-game paired loss difference D_i = loss_B0 - loss_alt (positive = alt better). Primary loss: log loss (H8: absolute total error; H8 is fit by OLS but scored by MAE, squared error also reported). Secondary: Brier (robust to upset tails), margin MAE.
- **Inference (amended):** one-sided test of H0: E[D] <= 0 (alt does not beat B0 out of sample; Diebold-Mariano style; for nested models this is conservative, which is the intended direction), ISO-week-clustered SE (handles day-to-day and shared-parameter dependence better than day clusters), normal approx.
- **Primary statistic per hypothesis = Stouffer combination of z from Sample A-S2 (DK, confirmation) and Sample B (ESPN BET, all OOS): z = (zA + zB)/sqrt(2).** One-sided p. **Holm over the family of 12 (FWER 0.05)**; BH q=0.10 reported alongside. S3 is reported separately (discovery sample) and never counted.
- **Power (honest):** minimum detectable true log-loss gain at Holm alpha (one-sided p<0.0042, z=2.64) with 80% power = 3.48 x SE(mean D). The realized SE of each hypothesis is reported in the results so every non-rejection is stated as "no effect larger than X (95% upper bound)". Hypotheses touching only a small subset of games (H1: ~10% of games; H8 early flag) have little power to detect realistic effects; the study may well only be able to return "no edge detected at the sizes that would matter". This is stated up front.
- **ROI (secondary; bets triggered on alt-vs-B0 disagreement, not alt-vs-line, so B0's own recalibration cannot fire bets).** ML: bet side s if alt prob_s - B0 prob_s >= 0.02 AND alt prob_s >= 1.05 x vig-free market prob_s AND decimal odds <= 4.0 (caps longshot bias), at quoted closing ML. ATS (margin-changing hypotheses): bet the direction of (alt margin - B0 margin) when its size >= 1.0 pt, vs the close line, at quoted spread price (-110 if missing); pushes refunded. O/U (H8): direction of (alt total - B0 total) when >= 2.0, at -110. **True null ROI is -vig (~ -4.5% at -110), not 0; "ROI CI > 0" is therefore a deliberately strict bar.** CIs: ISO-week cluster bootstrap (5,000 reps), 95% and Bonferroni-adjusted (1-0.05/12), A-S2 and B reported separately and pooled.

## C. Hypotheses (family m = 12; each counted whether it passes or fails)
| id | Hypothesis | Feature block X_h (pre-game only; see engine.feat) | Primary test |
|---|---|---|---|
| H1 | near-pick'em favorite bias | sign(L)*1{abs(L)<2}*1{ESPN not neutral}; prob+margin | dLogLoss |
| H2a | mid-range over/under-confidence (odd-cubic Platt) | L^3/1000; prob only | dLogLoss |
| H2b | same, nonparametric: symmetric isotonic on abs(L) | none; prob only | dLogLoss |
| H3 | neutral/semi-home label mismatch | espn_neutral, kp Location=='Neutral', kp=='Semi-Home', kp orientation reversed (ESPN home != KenPom home), espn_neutral XOR kp_neutral; prob+margin | dLogLoss |
| H4 | line movement carries info beyond the close | L - L_open; prob+margin | dLogLoss |
| H5 | style mismatch from rolling ESPN box-score four factors (strictly prior games this season, shrunk to league mean with prior n=8 games; poss ~ FGA-OR+TO+0.475 FTA; ORB% = OR/(OR+opp DR)) | for F in {eFG, TO%, ORB%, FT/FGA}: (home_off_F + away_def_F) - (away_off_F + home_def_F); prob+margin | dLogLoss |
| H6 | early-season rating uncertainty (market overconfident with few games played) | L/(1+min(gp_home,gp_away)), gp = games played that season incl. non-D1 opponents; prob+margin | dLogLoss |
| H7 | context: conference game, weekend slate (Sat/Sun ET date), tip >=21:00 ET (ESPN start UTC->America/New_York), rest-day diff (home-away, clipped +-3; first game of season = 7 days), neutral & Nov/Dec; prob+margin | 5 features | dLogLoss |
| H8 | totals: early-season total bias / KenPom pace-total adds | 1{slate within 35 days of Nov 1}, (KenPom raw total t0 - T); total model | d abs(total error) |
| H10 | KenPom adds to DK close | m0 (KenPom raw margin) and hm (Home 1 / Semi-Home 0.5 / Neutral 0 / orientation-reversed 0 / missing: 0 if ESPN neutral else 1) entered separately; prob+margin | dLogLoss |
| H11 | DK ML price carries info beyond spread ("better use of DK"; defines B1) | logit(proportionally de-vigged ML P(home)); prob only; B0 re-evaluated on the same ML-available subset | dLogLoss |
| H12 | global home-label bias | free intercept (restriction test of B0); prob only | dLogLoss |
Not testable: **H9 injuries/news** (no leak-free historical feed; H4 is the only proxy) -> reported as untested. KenPom four-factors/height/pointdist: end-of-season only -> replaced by ESPN box-score stats in H5.

## D. Decision rules (fixed in advance)
1. **Confirmed signal** = pooled (Stouffer) Holm-adjusted p < 0.05 AND same sign in both A-S2 and B AND margin non-inferior (for margin-changing h: lower 95% bound of margin-MAE gain > -0.10 pt in A-S2 and B).
2. **Beats B1?** For any confirmed hypothesis, refit with its features added to B1 (spread + de-vigged ML) on the ML-available subset; it must still improve (same test) or it is labelled "recovers DK's own ML info", not new signal.
3. **Tradeable** = confirmed AND pooled ROI lower Bonferroni-CI bound > 0.
4. S3, subgroup splits (|L| bucket, month, neutral, conference), and the Nov 29 flip analysis are exploratory/descriptive and cannot promote a hypothesis.
5. **"No edge" is the default conclusion** unless rule 1 is met.

## E. Sanity checks (pre-registered, with tolerances)
(i) B0 on Nov 3-28 2026 reproduces brief: log loss 0.494 +-0.010, margin MAE 9.80 +-0.15. (ii) Placebo: shuffle H5 and H7 feature rows within date (>=100 reps each per sample, as many as compute allows), rejection rate at one-sided p<0.05 should be <= ~7%. (iii) Leakage: alt features use only data dated before the slate date (rolling box-score stats updated after a game's features are built; checked by recomputation on a random sample of games). (iv) Line sign check vs favorite flags (done: see B). (v) KenPom `ArchiveDate` == requested d for a random sample of snapshots. (vi) Hygiene-filter drop counts reported.
## F. Nov 29 miss analysis (descriptive)
For the 9 misses, show DK-baseline pick vs each hypothesis' walk-forward pick (trained on games < 2026-11-29) and count flips to the actual winner. Not used for selection.

## G. Amendment log
Adversary review (pre-test) forced: hygiene filter for suspect lines; ROI triggers moved to alt-vs-B0 with odds cap and explicit -vig null; one-sided OOS test with week clustering; symmetric isotonic + uniform clip; pooled A+B primary statistic for power; explicit power statement; B1 follow-up rule; larger placebo; numeric sanity tolerances. NOT adopted: cutting the family to 4-5 hypotheses (user asked for every hypothesis tested; instead power is reported per hypothesis); team-pair two-way clustering (week clustering used; Brier reported as tail-robust check); LAD fit for H8 (MAE and squared error both reported).

---
# RESULTS (produced after pre-registration commit cc0914a)
Full write-up, tables and disclosures: **`HYPOTHESIS_HUNT_RESULTS.md`**. Summary: **no edge confirmed** (weaker than it sounds: registered test only detects ~5%-ROI-sized effects; ESPN lines are quantized to .5; see results doc). 12/12 pre-registered hypotheses fail to improve OOS log loss over the DK-only baseline (pooled one-sided p 0.32-0.99, Holm p = 1.00); 0 of 44 ROI cells have an unadjusted 95% lower bound > 0. Backfill: DK lines exist on ESPN only from ~Nov 20 2025 (4,347 OOS games used as confirmation); 2024-25 replication used ESPN BET lines (6,269 games). The brief's "baseline 0.494 / 9.80" is NOT reproduced (same games: 0.454 / 9.46 with ESPN's last-snapshot close); use the in-pipeline B0 as the bar. Only watch-item: DK near-pick'em favorite win rate (0.49 and 0.42 in DK samples vs 0.55 in ESPN BET), under-powered and unreplicated; forward-test only.
Next agent: do not re-run this hunt on the same data. New signal needs new information (true pre-tip injury/lineup feed, timestamped line history, player-level data), or a forward test on DK 2026-27 games after Nov 30.
Open leads only (exploratory, not significant after multiplicity): DK near-pick'em favorites underperform (H1), DK ML price adds to spread (H11), cubic calibration (H2a). Test them on true timestamped DK lines / forward data, not by re-slicing this dataset.
