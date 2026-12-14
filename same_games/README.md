# Same 880 games, different ranking methods

> Historical study. The [live ranking](../docs/LEAD.md) now features 25/50/25. References to the original composite in this study use 45/30/25.

**The goal-margin model was more stable. The existing composite gave more consistent credit for wins.** A 25/50/25 blend improved stability while keeping the same 20 teams at the top. I would evaluate that blend on a later snapshot before replacing the published method.

This is a controlled comparison of ranking ideas. The MyLeagueRankings columns are approximations implemented here. The provider did not run its production system on this ledger. [Open the interactive table locally](index.html) or [view the 134 team rows](teams.csv).

## The inputs

All methods use the same 134 teams, 736 league games and 144 neutral cross-conference Fest results. Every result is in the [December 13 ledger](../results.csv) with a match ID and source URL. The [source log](../sources.json) covers the league mirrors and [Tracker Fest feed](https://mlsnexttracker.com/api/fest?age=U13). Treat regulation draws as draws. Each included game has equal weight. The separate [external benchmark](../benchmark/README.md) compared the rankings actually shown by each site on its own data. No outside ranks enter this experiment.

[MyLeagueRankings' methodology](https://myleaguerankings.com/rankings/how-it-works/) was checked December 14, 2026. The published methodology version is November 30, 2026. It distinguishes national and flight rankings.

- **Margin only** approximates the national method's within-league order. The provider describes a league level, a league adjustment based on games against other leagues and a team goal-margin rating. We treat Homegrown U13 as one league and count Fest between these teams as internal neutral games. Shared league offsets cannot change the order. There is no way to estimate outside league offsets from these games alone. The site does not give a complete national fitting equation or identify its precise league boundaries for these matches. Its national ranking across 5,709 teams cannot be reproduced from this subset.
- **Margin assumptions.** Minimize squared differences between team rating gaps and signed goal margins, plus the sum of squared team ratings. Cap margins at six goals before subtracting 0.25 goals from a designated home side. These are transparent choices informed by the flight rules, not confirmed national parameters. We also tested alternative caps, home terms, regularization and unadjusted least squares.
- **Flight blend** treats the entire pool as one division for this comparison. Standardize adjusted PPG, capped Massey and Bradley–Terry and blend 45/30/25. Use the published 0.45 schedule adjustment, a 0.25-goal home credit and 0.15 home log odds. Use a three-goal cap below six games per team on average, five from six to below nine and six thereafter. Use the project's opponent exclusion rule and unit ridge penalties because the exact shrinkage schedule is unspecified. Also test 0.25 and 2. The website normally standardizes each flight separately, so this is an adaptation.
- **Current composite** uses the [project's 45/30/25 formula](../docs/COMPOSITE.md), including the five-goal cap, 0.35 goals and +30 Elo equivalent in the two fitted components. **Our Massey** isolates just its margin component. **25/50/25** shifts 20 percentage points from adjusted PPG to that same capped margin component and leaves Bradley–Terry at 25%. This is an exploratory alternative added after the initial comparisons.

## Rank consistency

For each of 300 shuffles, put 368 league games and 72 Fest games in each half with no overlapping matches. Require at least two games per team on each side. Refit each model independently in each half and compare the two national orders. Rerun 300 times with every pair's meetings kept together to see whether repeated opponents explain the finding. Group by competition and number of meetings for that test. Half sizes then range from 437 to 443. All methods receive identical subsets per split.

| Method | Mean Spearman correlation | Mean absolute gap in places | Common top 20 per split | Correlation with rematches kept together |
|---|---:|---:|---:|---:|
| Current composite | .7114 | 22.60 | 10.28 | .7006 |
| Flight blend | .7115 | 22.59 | 10.29 | .7009 |
| Margin only | .7972 | 18.68 | 12.19 | .7969 |
| Our Massey | .7861 | 19.26 | 11.53 | .7862 |
| 25/50/25 | .7418 | 21.27 | 10.78 | .7350 |

Higher correlation and more shared top teams mean more consistent orders. Both margin only and 25/50/25 had higher correlation than the current blend in all 300 standard splits and all 300 grouped splits. Every tested pure margin specification improved average correlation, ranging from .754 to .805. Removing the quarter-goal home term changed .7972 to .7975. Our own Massey result shows that a larger role for margins matters more here than copying the provider's home or cap settings.

The flight adaptation and current composite share all top 20 teams and differ by 0.43 places on average. Margin only shares 17 of the 20 and differs by 6.70 places. The experimental 25/50/25 blend shares all 20 and differs by 2.21 places. For all statistics we compare strict order before near-tie grouping. The flight display column also applies the published rule of a 0.05 gap to the first score in the tie group, extended to 0.25 with identical W–D–L and goal difference.

## What happens when a team wins?

Remove each of the 880 games in turn, refit the field, then compare each participant's placement to the complete table. Of those matches, 762 had a winner. A negative winner gain means the winning team placed lower when its win counted. These are paired refits with every other result fixed. They are different from chronological changes on match day.

| Method | Mean absolute movement for a participant | Wins where winner placed lower | Mean places gained for one-goal wins | For wins by 5+ |
|---|---:|---:|---:|---:|
| Current composite | 3.38 | 5 | 4.27 | 2.68 |
| Flight blend | 3.33 | 1 | 4.15 | 2.78 |
| Margin only | 2.44 | 75 | 1.07 | 3.19 |
| Our Massey | 2.55 | 69 | 1.09 | 3.03 |
| 25/50/25 | 3.19 | 4 | 3.45 | 2.85 |

A narrow win can imply a smaller strength difference than the rest of the season suggests. A margin fit can therefore move a winner down. That behavior matters if the ranking should reward getting a result. It is compatible with estimating relative strength. One-goal and large wins involve different teams and opponents, so their averages cannot isolate the effect of scoring one more goal. Four versus five cases is too small a difference to justify preferring one blend by itself.

## Which teams move?

| Team | Composite | Flight order | Margin only | 25/50/25 |
|---|---:|---:|---:|---:|
| Silicon Valley Soccer Academy | 11 | 11 | 21 | 12 |
| Sacramento Republic FC | 15 | 15 | 17 | 16 |
| De Anza Force | 29 | 29 | 38 | 31 |
| Sacramento United | 36 | 35 | 57 | 37 |
| One FC | 52 | 51 | 29 | 42 |
| FC Bay Area Surf | 58 | 59 | 37 | 55 |

SVSA's [four Fest wins](https://mlsnexttracker.com/api/fest?age=U13) include three one-goal wins and one two-goal win. See ledger IDs 6158501, 6157469, 6158567 and 6180348. Restoring just those games lifts the team from #20 to #11 in the composite, #24 to #21 in margin only, and #21 to #12 under 25/50/25. One FC illustrates the opposite preference. Its existing adjusted points, Massey and Bradley–Terry positions are 64, 32 and 49. More weight on margins lifts its overall position. These examples do not determine the choice of weights.

## Limits and reproduction

Ranking consistency is one criterion for a good ranking. It cannot establish an unknown true order. The splits reuse one season and are not independent seasons. Each team has fewer games per split than in the complete table. The exploratory blend needs a fresh comparison before adoption. No model in the project was replaced.

Run `python same_games.py` then `python -m unittest` in the project root. The [script](../same_games.py) verifies the frozen ledger prefix, uses seeds 20261214 and 20261215, and writes the [full summary](summary.csv), [split results](splits.csv), [team ranks](teams.csv), [per-match omissions](omissions.csv) and dashboard. Blank sensitivity fields indicate a test was not run for that variant. The higher-ranked-winners column is a description of the full ranking on its own games. No future games or predictions are used.
