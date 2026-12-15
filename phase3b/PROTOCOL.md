# Phase 3B | Analysis rules frozen before comparison

Aim: rank a season's accomplishments consistently while limiting distortions from small samples. No game predictions. Do not edit any published scores, grades, rankings or eligibility rules.

## Models

Use the current composite as the control. Keep the weights (25/50/25), schedule factor (0.45), margin cap (5), venue adjustments, game weights, standardization, ordering and tie break fixed. Fit every team with a game before filtering display eligibility. The control has zero extra points prior and penalties of 1 on each fitted component.

1. Test prior strengths 2, 5 and 10 equivalent games on raw team points per game. Use an empirical Bayes win/draw/loss prior centered on the pooled field record at that date. Shrunk points = (points + strength × pooled PPG) / (games + strength). Leave the independent opponent calculation unchanged.
2. Separately test the same three strengths on both the team's points and its opponents’ points used for schedule adjustment. Remove head-to-head games from opponent records and from the prior for that matchup. Use the existing fallback of 1 when no field evidence remains.
3. Separately vary the existing Massey or Bradley–Terry penalty to 0.5, 2 or 4, changing one at a time. No combinations or subsequent tuning. Stronger penalties pull fitted strengths toward zero.

## Replay and metrics

- Development: frozen 2025–26 U13 league archive. Later-season check: frozen 2026–27 U13 review candidate through December 13. Fit and select on the older season first. The newer season was previously inspected in other analyses. It is a temporal replication, not a blind prospective test.
- Process matches through the end of each local calendar date. Historical publication times are unknown. Record the first end-of-day snapshot at exactly 4, 6, 8, 10 and 12 games per team. Report missing or skipped milestones. For five-game follow-up require exactly five additional games on a later date. No interpolation. Use the same field observed at the starting date for all compared ranks, filtering later orders back to that field after refitting. New entries cannot directly displace a team in these metrics.
- Primary: median absolute places from each early rank to the common final control ordering for 2025–26. Average the five medians equally. Also report mean, shifts greater than 20 places, and the share moving at most 10 places after five more games. Report both same-model and common-control five-game comparisons. For top-10 retention use the first common date at which at least half the season's teams reach each milestone. Compare each model's top 10 to the final control on the same field. For 2026–27 use the December endpoint only as interim context, and five-game movement as the check.
- The archive has no Fest bridges. Include a within-conference end-rank check and report the size of each contributing sample. Final controls overlap the early games and favor the current formula. Stability is one criterion, not proof of accuracy.
- Check eligibility separately at the same five cutoffs. Report coverage at a common early date (November 15 in each season), December 13 and each ledger's endpoint. Compare stability on matched teams reaching all five checkpoints with five further games. Retain eight absent repeated evidence of a better tradeoff.
- For the December review compare the full fit, hiding teams under eight games after fitting, refitting without any of their games, and removing each provisional team's games separately. Hold the original eligible cohort fixed for comparisons. Summarize all established teams and direct opponents. Inspect San Jose, LA Galaxy and SVSA.

## Decision rules

These are practical thresholds chosen for this study. Before viewing the newer comparison, choose the challenger with the lowest mean of the five historical median errors, breaking ties on mean absolute error then model ID. Report all trials. Advance only if it improves the primary average by at least one place, wins at least three of five checkpoints, loses at most 0.5 top-10 teams on average and increases the average large-shift rate by at most 2 percentage points. Require at least 2 percentage points better common-control five-game stability in the later season, averaged over milestones with 30+ follow-ups and at least two such milestones. Inspect effects on direct opponents and leave the decision open to review.

For the cutoff, prefer a lower threshold only if five-game stability is within 3 percentage points of eight. Prefer a higher one only for a gain of at least 5 points and a loss of at most 10 points in December coverage. Require comparable evidence in both seasons (30+ paired teams per season), and report censoring. Before adoption, confirm any proposed change with results played after the December snapshot that were unavailable during selection. If no such data are available, freeze a prospective reference and report the gap. Inconclusive results leave the model and eight-game policy unchanged. Publication requires separate approval.
