# Calibration of five-game ranking stability

[Open the team lookup](https://patrickmee.github.io/mls-next-14-ranking/calibration/) · [Frozen December estimates](reference.csv) · [Prospective check](followup.csv)

**Decision.** Keep the national ranking and its evidence grades unchanged. Test a separate indicator of rank stability. A team counts as stable if its rank after five more games is within 10 places of the starting rank, inclusive. Crossing the boundary temporarily is allowed. Ten places is a reporting choice taken from the existing Moderate single-game threshold. A stable team can still be misranked.

## What the results support

On the older season, the combination of starting position and games played worked about as well as adding schedule diversity and two sensitivity measures. The unadjusted model overstated stability in the new season. In 216 eligible observations across 115 teams, it estimated 66.2% on average and 118 of 216 (54.6%) stayed within ten places. The same teams can appear more than once.

We explored a common adjustment to the odds using 47 teams whose next five games after October 18 were complete by November 15. We then applied it unchanged to the November 15 table. Of 134 teams, 51 had an observable five-game endpoint by December 13. All 51 reached that milestone during Fest.

| November 15 check | Average estimate | Actual | Brier score |
| --- | ---: | ---: | ---: |
| Historical model | 72.0% | 60.8% | 0.221 |
| With adjustment | 63.5% | 60.8% | 0.208 |

The Brier score is the mean squared difference between each estimated probability and the observed zero or one. Smaller is better. The adjustment improved this check. The groups are small and selectively attended Fest. We chose to explore an adjustment after inspecting the broader season results, so this is still retrospective. The adjustment uses only earlier outcomes. [Fit and test](adjustment.csv) · [Test groups](later_groups.csv)

| Adjusted band | Teams within 10 places | Average estimate |
| --- | ---: | ---: |
| Below 50% | 5 of 11 | 40.0% |
| 50% to under 70% | 13 of 24 | 60.4% |
| 70% to under 85% | 5 of 8 | 78.0% |
| 85% or above | 8 of 8 | 90.6% |

The upper band has little data. The bands are provisional summaries, with no claim of individual precision. In particular, rank near either end of the table is mechanically easier to retain. The adjusted estimates use only rank and games played. They do not give an individual team extra credit for its opponents or Fest record.

## Data and design

- [2025–26 Homegrown archive](https://leaguetables.soccer/mls-next-homegrown-division/2025-26/u13) retrieved December 14, 2026. All 1,617 scores reproduced the 132 team records in the mirror's tables. We set aside nine same-day Chargers Soccer Club losses and 12 pending fixtures. [1,608 included games](archive/league.csv) · [Exclusions](archive/excluded.csv) · [Standings](archive/standings_check.csv) · [Sources](archive/sources.csv).
- [2026–27 league and Fest results](../results.csv) through December 13. SHA-256 checks freeze the historical CSV and the first 881 entries of the current ledger. The archive has no verified Fest scores. It can measure movement in the pooled table under the 25/50/25 formula. It cannot establish the correct ordering between disconnected schedules. Neither the archive nor the current starting checkpoints contain Fest results, so the published four-check rule yields only Low or Very low at these starts. This cannot calibrate the Higher and Moderate labels directly.
- Construct each starting table from games played by local date. Use October 5, October 26, November 16, December 31, February 15 and March 15 in the older season. Use October 18, November 1 and November 15 in the new season. Recompute grades, 1,000 reweightings and game omissions from each starting table only. Refit on each later match date. Take the first day with exactly 3, 5 or 10 additional games for each team. If a count is skipped on a multi-game day or never reached, leave that observation out. Also compare with the final archived table. Late reports are treated according to game date in this reconstruction.
- For the archive, leave all observations of one conference out of the calibration fit at a time. Teams still share a pooled ranking, and the training and test schedules share dates. The eight groups are a way to separate teams, with no conference rankings produced. A second check uses only targets completed by December 31 from the other seven groups to evaluate that date's starting grades. The separate 2026–27 check uses the whole older season as training data.

## Five-game model comparison

| Inputs | Archive, held-out teams | Archive, winter check | Current season |
| --- | ---: | ---: | ---: |
| Average rate | .191 | .186 | .290 |
| Published grade | .184 | .165 | .285 |
| Grade without cross-conference requirement | .173 | .159 | .255 |
| Games played | .178 | .160 | .261 |
| Games and starting position | .159 | .154 | .234 |
| Games, position, diversity and sensitivity | .159 | .159 | .244 |

All entries are Brier scores before the current-season adjustment. The tests used 789, 132 and 216 eligible observations respectively. [All horizons](evaluation.csv) · [Unadjusted reliability](reliability.csv) · [Inputs](features.csv) · [Outcomes](outcomes.csv) · [Individual checks](checks.csv)

The two grade comparisons assign the observed training rate for each grade with two observations of shrinkage toward the overall rate. The continuous alternatives use logistic regression with training-standardized predictors and a unit ridge penalty excluding the intercept. The simple model uses log games and log(0.03 + distance to the nearest table edge divided by field size minus one), with the denominator equal to the number of teams less one. The expanded model adds distinct opponents per game, range width divided by field size less one, and log(1 + largest shift). We selected the simplest continuous alternative within 0.005 Brier of the best historical five-game score. The later adjustment adds −0.4422 to the fitted log odds. It changes the overall level while preserving team order.

## Follow-up and reproduction

We froze all 134 estimates using the first saved December 14 UTC snapshot. Each ranking refresh updates [followup.csv](followup.csv) from the existing [milestone study](../confidence_tracking.csv). It uses each team's fifth new kickoff, including games at the same instant, excluding late reports of pre-baseline games. The archived study uses end-of-day ranks because the previous season lacks precise time zones. Compare raw and adjusted scores on the same qualifying teams. Empty results mean no team has reached that point. Never infer that an 85% stability estimate gives an 85% chance that a rank is correct.

Run these commands at the project root after installing requirements.

    python calibrate.py
    python -m unittest -q
    python calibration_followup.py

Use `python calibrate.py --refit` to reuse the frozen checkpoint features and outcomes. The included archive parser is for reviewing sources in a separate copy. A changed source must be reviewed before replacing a pinned dataset.
