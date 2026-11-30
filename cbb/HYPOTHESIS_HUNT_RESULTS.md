# CBB hypothesis hunt - results (2026-11-30)
Pre-registration: `NEXT_AGENT_BRIEF.md` (commit cc0914a, before any test). Code: `backfill.py`, `build_dataset.py`, `engine.py`, `combine.py`, `explore.py`, `power_sim.py`, `check_leak.py`. Dataset: `data/dataset.json.gz`.

## Answer
**No edge confirmed.** None of the 12 pre-registered hypotheses improves out-of-sample log loss over the DK-only baseline (pooled one-sided p 0.32 to 0.99; Holm p = 1.00 for all 12), and 0 of 44 ROI cells clear even an unadjusted 95% bound. Nothing is tradeable, and nothing from the Nov 29 misses generalizes.
**How strong is that "no"? Weaker than it sounds.** (1) The registered test is conservative by construction (shuffled-noise features score z of about -2), so its pooled minimum detectable log-loss gain is 0.0004-0.003 depending on the hypothesis (table). The audit agent converts the A-S2-only figure to a uniform edge of >= ~2.6 pts of win probability on every game (about 5% ROI); I did not independently verify that conversion, but it is the right order of magnitude, so realistic 0.5-1 pt edges were not detectable. (2) The H1 near-pick'em question is under-powered and unresolved in the DK sample specifically. (3) ESPN's historical line fields are quantized (see Data quality). The right headline is "no edge large enough to bet found; small effects (<~1 pt) neither confirmed nor excluded".
**Three nominal leads from an exploratory, penalty-free second test (adversary-proposed, post hoc), none surviving multiplicity:** H1 near-pick'em favorites underperform in DK (raw p 0.014; Holm over 11 = 0.16), H11 ML price adds to spread in DK (raw p 0.018; Holm 0.18), H2a high-favorite calibration (raw p 0.06 here; 0.002 under the audit agent's slightly different centering; economically about 0.0006 log loss per game and ML ROI on it was -12%, n=163).

## Data actually used (and what the backfill showed)
| Sample | Games (OOS scored) | Book | Role |
|---|---|---|---|
| A-S2: 2025-26 season, DK lines (DK appears on ESPN from ~Nov 20 2025) | 4,347 | DraftKings | confirmation |
| A-S3: Nov 1-29 2026 (discovery; produced the hypotheses) | 1,292 | DraftKings | reported, never counted |
| B: 2024-25 season + Nov 2025 gap | 6,269 | ESPN BET (core API provider 58) | replication; ESPN has no DK lines for 2024-25 |
Games with both teams in the KenPom archive for that date. KenPom `archive&d=` verified pre-game (ratings through d-1; `ArchiveDate` == d for 10/10 random dates). `*Final` fields dropped. In-game "ESPN Bet - Live Odds" provider never used. Nothing dated >= 2026-11-30 touched.

## Primary table (log-loss gain vs B0 = logit P = k*L; positive = better; ISO-week-clustered 95% CI)
| id | hypothesis | A-S2 (DK) dLL [95% CI] | B (ESPN BET) dLL [95% CI] | pooled dLL [95% CI] | pooled z | one-sided p | Holm p | best-case gain (upper CI) | min. detectable gain (80%, Holm) | S3 discovery z |
|---|---|---|---|---|---|---|---|---|---|---|
| H1 | near-pick'em favorite bias | +0.0010 [+0.0001,+0.0018] | -0.0002 [-0.0004,+0.0001] | -0.0001 [-0.0003,+0.0001] | +0.47 | 0.318 | 1.00 | 0.0001 | 0.0004 | +1.2 |
| H2a | mid-range calibration (cubic) | -0.0001 [-0.0010,+0.0008] | -0.0001 [-0.0005,+0.0002] | -0.0001 [-0.0004,+0.0002] | -0.71 | 0.763 | 1.00 | 0.0002 | 0.0005 | +2.3 |
| H2b | mid-range calibration (isotonic) | +0.0005 [-0.0016,+0.0026] | -0.0015 [-0.0035,+0.0005] | -0.0005 [-0.0020,+0.0009] | -0.69 | 0.756 | 1.00 | 0.0009 | 0.0026 | +5.2 |
| H3 | neutral/semi-home labels | -0.0009 [-0.0020,+0.0003] | -0.0011 [-0.0027,+0.0004] | -0.0010 [-0.0019,-0.0000] | -2.04 | 0.979 | 1.00 | -0.0000 | 0.0017 | -2.2 |
| H4 | line movement (open->close) | -0.0002 [-0.0007,+0.0003] | -0.0003 [-0.0011,+0.0005] | -0.0002 [-0.0006,+0.0002] | -1.10 | 0.863 | 1.00 | 0.0002 | 0.0007 | +0.7 |
| H5 | style mismatch (box-score four factors) | -0.0009 [-0.0029,+0.0010] | -0.0009 [-0.0024,+0.0006] | -0.0009 [-0.0021,+0.0003] | -1.51 | 0.934 | 1.00 | 0.0003 | 0.0021 | +3.3 |
| H6 | early-season rating uncertainty | -0.0003 [-0.0013,+0.0007] | -0.0002 [-0.0006,+0.0003] | -0.0002 [-0.0006,+0.0002] | -0.99 | 0.839 | 1.00 | 0.0002 | 0.0007 | -1.4 |
| H7 | context (conf/weekend/tip/rest/MTE) | -0.0020 [-0.0046,+0.0006] | -0.0022 [-0.0047,+0.0004] | -0.0021 [-0.0039,-0.0003] | -2.26 | 0.988 | 1.00 | -0.0003 | 0.0032 | -0.3 |
| H8 | totals: early bias + KenPom pace [total MAE] | -0.016 [-0.042,+0.010] | -0.010 [-0.021,+0.002] | -0.011 [-0.021,-0.000] | -2.01 | 0.978 | 1.00 | -0.000 | 0.019 | -0.2 |
| H10 | KenPom adds to DK | -0.0005 [-0.0015,+0.0005] | -0.0004 [-0.0010,+0.0003] | -0.0004 [-0.0010,+0.0001] | -1.52 | 0.936 | 1.00 | 0.0001 | 0.0010 | +1.1 |
| H11 | ML price adds to spread | -0.0003 [-0.0010,+0.0005] | -0.0003 [-0.0007,+0.0001] | -0.0003 [-0.0006,+0.0001] | -1.54 | 0.939 | 1.00 | 0.0001 | 0.0006 | +2.4 |
| H12 | home-label intercept | -0.0003 [-0.0010,+0.0003] | -0.0003 [-0.0007,+0.0002] | -0.0003 [-0.0007,+0.0001] | -1.60 | 0.945 | 1.00 | 0.0001 | 0.0007 | +1.0 |

smallest Holm p: 1  smallest raw pooled p: 0.31752888310018623
sample B0 log loss: A-S2 0.5470349568815439 A-S3 0.44424493138857013 B 0.5029451144078849
B0 margin MAE: A-S2 8.809030926935156 A-S3 9.470549914135976 B 8.817615371948774
n A-S2 4347 n A-S3 1292 n B 6269

Margin MAE gain (alt vs B0), margin-changing hyps: A-S2 / B (mean, [lo bound])
H1 +0.003 [-0.005] / +0.000 [-0.002]
H3 -0.006 [-0.021] / -0.010 [-0.023]
H4 -0.001 [-0.005] / -0.002 [-0.005]
H5 -0.002 [-0.015] / +0.005 [-0.010]
H6 +0.016 [+0.000] / -0.000 [-0.007]
H7 -0.015 [-0.042] / -0.027 [-0.052]
H10 -0.012 [-0.029] / +0.001 [-0.007]

Margin non-inferiority (MAE gain, alt vs B0, lower 95% bound in brackets): H6 is the only hypothesis with a margin gain whose lower bound reaches 0 in A-S2 (+0.016, [+0.000]) and it is zero in B; every other margin-changing hypothesis is flat or worse. Decision rule 1 is not met by any hypothesis.

## ROI (secondary; bets fire on alt-vs-B0 disagreement; true null is -vig, not 0)
44 (hypothesis x bet-type x sample) cells with >=30 bets. **Zero** have even an *unadjusted* 95% lower bound above 0; best Bonferroni lower bound -5.4% (A-S3 H6 ATS, n=124). Highest point estimates are all discovery-sample noise: A-S3 H1 ML +16.2% (n=94, Bonferroni CI [-15.7%, +46.8%]). Two cells are significantly negative (H7 ATS: B -9.7%, A-S3 -20.1%), i.e. context features lose money.

## Sanity checks (pre-registered section E)
| Check | Result |
|---|---|
| (i) B0 on Nov 3-28 2026 reproduces brief (LL 0.494 +-0.010, MAE 9.80 +-0.15) | **FAILED, unreconciled** (the brief's n=878 is a non-neutral subset; the audit agent got LL 0.409 / MAE 9.63 on that subset, which I did not independently re-run): LL 0.454, MAE 9.46 (n=1,126, same games). Cause only partly identified: the brief's lines were staler. ESPN `close` = last snapshot (verified: for scheduled games close == current line, open == true open). Scoring the same games with the *open* line gives LL 0.465 / MAE 9.73, nearer the brief but still not 0.494. So **the real DK-only bar is higher than the brief stated**: 0.454 / 9.46 on those games. |
| (ii) Placebo: shuffled feature rows within date, 100 reps x {H5,H7} x {A,B} | False-positive rate (one-sided z>1.645) = 0/400. Harness does **not** inflate Type I error. It is conservative: null features score mean z of about -2 (estimation cost of extra parameters), so a non-rejection does not exclude small real effects. |
| (iii) Leakage: recompute H5 rolling stats from raw files for 25 random games | max abs diff 0.0 (after fixing a same-day leak found by this very check; see Disclosures). |
| (iv) Line sign vs favorite flags | DK open: 6,043/6,043; ESPN BET: 100%. DK close-vs-open flips (360 games, mean abs line 2.5) are real line moves through zero. |
| (v) KenPom ArchiveDate == requested d | 10/10 random dates |
| (vi) Hygiene filter (ML contradicts spread / extreme ML at small spread) | dropped 0 of 6,043 (A) and 0 of 6,702 (B): no sign of live/post-decision prices |
| Independent re-implementation (separate agent, spec only, no access to engine.py) | H12 and H1 on S2 and S3 reproduce my engine (e.g. H12 S2 dLL -0.00033 z -0.96; H1 S2 +0.00096 z +2.16 vs engine +0.00097 z +2.20; B0 LL 0.5470 / 0.4442). |

## Power: what "no edge" can and cannot mean
- Each non-rejection is bounded by the pooled upper CI in the table: for 10 of 12 hypotheses no real log-loss gain larger than ~0.0001-0.0003 is compatible with the data (H2b 0.0009, H5 0.0003 [pooled 95% upper]). Minimum detectable gain at Holm level (80% power) is 0.0004-0.003 depending on the hypothesis.
- **H1 specifically is under-powered**: it touches ~10% of games. Simulating a *true* 8-pt favorite bias in DK near-pick'em games, the harness detects it only 22% of the time at the Holm threshold (42% at nominal 5%) using A-S2 alone; a 4-pt bias is essentially undetectable (0-10%). So "H1 not confirmed" is **not** "H1 is false".

## The one thing worth watching (exploratory, cannot be promoted)
H1, near-pick'em (|DK line| < 2, non-neutral) favorite win rate: DK 2025-26 **0.491** (n=633, se 0.020), DK Nov 2026 **0.423** (n=104), but ESPN BET 2024-25 **0.551** (n=684, se 0.019). B0 expects ~0.55. In DK-only data the H1 gain is z = +2.2 (raw one-sided p 0.014; Holm over the 12 -> 0.17; not significant). It does not appear in the other book/season, so it is either DK-specific, season-specific, or noise (and book and season are confounded here). ROI of betting it: ML +0.8% (n=402, CI [-12%, +12%]). **Forward test (not run):** pre-register DK |L|<2 non-neutral favorites for the rest of 2026-27, flag if the favorite win rate stays below 50%.

## Early-season (Nov) check (exploratory)
The Nov 2026 discovery sample showed apparent gains for H2b isotonic (z +5.2), H5 style mismatch (z +3.3), H11 ML price (z +2.4), H2a (z +2.3). None replicates in the independent early-season windows of 2024-25/Nov 2025 (H2b -2.2, H5 -1.5, H11 -0.2, H2a -0.3). S3 has only 5 week-clusters, so its SEs are unreliable. Treat the Nov 2026 "signals" as noise from a short sample.

## Nov 29 misses (descriptive)
B0 (DK line only, walk-forward) picks the actual winner in 2 of the 9 v2 misses. Alternatives flip at most: H1 +1 (UTSA@SIUE), H2b +2 (Radford@UMass Lowell, UTSA@SIUE) - all |line| < 2 pick'ems, all at 52% - none elsewhere. Large misses (North Dakota@Green Bay 17% for the winner, South Florida@Saint Louis, Grambling@Southern Miss at 27%) are not flipped by any hypothesis. Those are the ordinary upsets a 73-85% favorite should lose 15-27% of the time.
Calibration per bucket for the DK line (favorite win rate vs B0's own prediction), |line| 0-3: A-S2 0.52 vs 0.57, A-S3 0.46 vs 0.57, B 0.56 vs 0.58; other buckets are within about 4 pts, except A-S3 |line| 3-6 (0.586 vs 0.652, n=239). The mid-range "overconfidence" from the brief was a model-vs-DK artifact (the KenPom model), and against DK itself only the near-pick'em bucket shows any gap.

## Data quality findings that limit interpretation
- **ESPN line fields are quantized:** 0 of 12,745 spreads and 0 of 12,745 totals are whole numbers (real CBB lines often are 3, 7, 145...). In DK there is no |line| of 0.5 or 1 at all and the 1.5 bucket is bloated (910 games vs 578 at 2.5). ML prices agree with the quantized spread (ML-implied favorite prob at |line| 1.5: DK 0.526, ESPN BET 0.531), so it is not a gross artifact, but expect about +-0.25 pts of rounding noise and unreliable near-pick'em buckets. Any H1-style finding on ESPN's DK field should be re-tested on true DK lines before being trusted.
- **"close" is ESPN's last snapshot** (no timestamp). Verified for scheduled games (close == current line); hygiene filter found no live/post-decision prices; residual corr(m - L, L - L_open) is 0.001 (A) and -0.014 (B) per the audit agent.
- **DK confirmation sample misses early season:** A-S2 first scored date is 2025-12-06, so only 104 scored rows fall in Nov-Dec 6. H6 and H8 (and the early-season part of H1/H2) are effectively untested on DK; S3 is the only early-season DK sample and it is discovery-only. Early-season evidence comes from ESPN BET (B) only.
- **Book/season confounded**: pooling DK with ESPN BET dilutes any DK-specific effect (H1: DK favorite win rate 48.2% n=737 vs ESPN BET 55.1% n=684 in non-neutral |L|<2). A bettor on DK should read the A-only column for H1 (z +2.2, Holm 0.17 DK-only): unresolved, not refuted. Naive near-pick'em underdog ML ROI in DK is +4.7% (n=733, se 3.7%) vs null -4.5%: consistent with zero edge and consistent with a small one.

## Exploratory penalty-free score tests (post hoc; second family; reported for transparency)
| id | pooled p (chi2, A-S2 + B) | Holm over 11 | Bonferroni over 22 | A-S2 z | B z | S3 z |
|---|---|---|---|---|---|---|
| H1 | 0.014 | 0.16 | 0.32 | -2.9 | -0.1 | -1.4 |
| H11 | 0.018 | 0.18 | 0.39 | +2.7 | +0.9 | +1.0 |
| H2a | 0.064 | 0.58 | 1.00 | +1.7 | +1.6 | +1.7 |
| H8 | 0.12 | 0.95 | 1.00 | | | |
| H4,H5,H3,H7,H6,H10,H12 | 0.15-0.64 | 1.00 | 1.00 | | | |
(H1 score z is negative = favorites win less than B0 predicts. H2b skipped: nonparametric. Score z of H2a is consistently positive in all three samples; its p is sensitive to centering and pooling choices, 0.002-0.06.)

## Not testable
H9 injuries/news: no leak-free historical feed. KenPom four-factors/height/pointdist: end-of-season only, so replaced by ESPN box-score rolling stats in H5. Early-season "H8 early flag" is weakly identified in A (DK starts Nov 20; warm-up uses the first ~400 games).

## Disclosures (changes after the pre-registration commit)
Items 1-3 are bug fixes. Item 3 was found before any hypothesis was run on the final dataset. Item 2 was triggered by seeing H2b's absurd first-run number; the other 11 hypotheses' results were unchanged by it (verified: only H2b changed between runs).
1. First run crashed on a code bug (a comment swallowed the Holm line). Fixed.
2. H2b first run scored -0.30 log loss (absurd) because my PAV implementation split tied |L| values into pure 0/1 blocks. Fixed by pooling ties before PAV (the registered intent). Re-run results are the ones reported.
3. Same-day leak in rolling box-score stats found by the leakage check (league means updated after each game, so a later game on the same slate date saw earlier same-day games). Fixed by batching updates per slate date, before any hypothesis was run on the final dataset.
4. Pre-registered placebo criterion was written as "reject at p<0.05"; the harness test is one-sided, so the relevant tail is z>1.645, and null features land at z of about -2.
5. Week clustering with only 19 (A-S2) and 26 (B) clusters; normal approximation is somewhat optimistic about CI width. No result is near a threshold, so conclusions do not depend on it.
6. 2024-25 has no DraftKings lines on ESPN, so replication used ESPN BET: it tests generality across books, but book and season are confounded.
7. Audit agent (adversary) found no engine bug or leakage (m ~ L + KenPom margin: coefficient 0.03 +-0.05 in A, -0.01 +-0.05 in B), but correctly flagged: the registered test is nearly blind, DK confirmation misses early season, pooling dilutes DK-only H1, ESPN lines are quantized, and sanity check (i) failed. All are now stated above. The cluster normal approximation with 19 weeks is slightly anticonservative (t18 would be wider); no conclusion depends on it.
