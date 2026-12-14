# Season-wide composite • December 13, 2026

> Historical study. The [live ranking](LEAD.md) now features 25/50/25. References to the original composite in this study use 45/30/25.

This study uses the 19:30 UTC snapshot. See the [updated Fest audit](FEST.md) for the 22:27 UTC snapshot and current coverage.

This experimental ranking adapts the published [MyLeagueRankings flight blend](https://myleaguerankings.com/rankings/how-it-works/) to all 134 Homegrown U13 teams in one field. MyLeagueRankings uses a separate national system. This implementation makes its own choices about venue, regularization and match coverage.

## Rules

The [original 875-game ledger](https://github.com/PatrickMee/mls-next-14-ranking/blob/3fcfb384b421e89a4c7dbab32d4f42309f017efd/results.csv) contains 736 league and 139 neutral, cross-conference Fest matches. The [original exclusion log](https://github.com/PatrickMee/mls-next-14-ranking/blob/3fcfb384b421e89a4c7dbab32d4f42309f017efd/results.excluded.csv) includes six disputed future dates and eight otherwise eligible unscored Fest fixtures. Score shootout games as draws when level. All included games have equal weight. Canonical ordering by source ID ensures identical arithmetic under shuffled inputs.

1. **45% schedule-adjusted PPG.** Use 3/1/0 points across all included games. Add 0.45 × (schedule strength − 1). For each meeting take the opponent’s PPG across its other games, removing all meetings with the subject team. Average those numbers across the schedule, counting repeat opponents once per meeting. Use 1 as the fallback if no other matches exist. This keeps the points calculation venue-neutral.
2. **30% capped Massey.** Clip the signed home goal difference to ±5, then subtract 0.35 goals for designated home advantage, based on the [home study](../study/REPORT.md). Fit team differences using squared error plus the sum of squared ratings.
3. **25% Bradley–Terry.** Fit logistic team differences to wins, half-credit draws and losses. Add 30 × ln(10)/400 to home log odds. Minimize negative log likelihood plus half the sum of squared ratings. This keeps unbeaten teams finite. Both fitted components set the site term to zero at Fest.

Standardize each component across all teams using population SD, then weight the three standardized scores. Higher ranks come from larger totals. Exact ties use alphabetical order. Component ranks are explanatory. The weighted calculation uses scores. Published Elo uses the existing +60 baseline.

## Results and limits

SVSA ranks 11th in both tables. The composite moves from 15th on league games alone to 11th with Fest. One FC ranks 52nd versus 56th by Elo. Its opponents averaged 1.930 points in their other games, the highest in the field. That raises its PPG from 1.308 to 1.726. Its adjusted points, margin and Bradley–Terry ranks are 64th, 30th and 50th. The composite's capped, home-adjusted, regularized Massey ranks differ from the original unconstrained Massey comparison.

The two systems share 18 of their top 20. Mean absolute difference is 6.54 places. Las Vegas Sports Academy moves from Elo 23rd to composite 48th. Of the five highest composite teams, four have zero included Fest games. Sparse cross-region evidence makes precise national positions uncertain.

- **Schedule strength.** Grouping teams using the existing [league schedule study](../study/teams.csv), the 34 hardest league schedules gain 6.91 places on average versus league PPG when using the league-only composite. The easiest 34 lose 6.53. All components reward opponent quality, so the schedule adjustment can amplify the same signal. This demonstrates the size of the adjustment. Establishing its fairness requires more independent evidence.
- **Individual results.** Drop each game, refit and measure the absolute rank shift of its two participants. The mean across 1,750 observations is 3.40 versus 4.09 for original Elo. SVSA spans 9–12 and One FC 41–62. All 250 shuffled replays give identical composite scores.
- **Sensitivity.** Removing venue adjustments shifts teams by 0.79 places on average. A three-goal cap shifts 1.34, removing the cap shifts 1.04 and equal component weights shift 0.81. Doubling Fest weight shifts 2.85 places on average and as many as 17. Only that test changes individual fixture weights, including for schedule strength. The home tests scale both fitted home terms together. Penalty tests change both ridge coefficients together.
- **Rank uncertainty.** For each of 1,000 draws, assign independent exponential weights to games, normalize to mean one, and recompute the full table. Seed 134. The 10th and 90th percentiles show sensitivity to the mix of observed results. Every fixture remains represented. The ranges omit selection bias, unplayed matchups, shared team effects and uncertainty about model design.

Use the two methods side by side. Points and Bradley–Terry emphasize outcomes, while margins carry only 30% and stop increasing beyond five. Equal treatment of early and late games suits a season table. The independent Elo replay shows where timing and a different treatment of margins matter.
