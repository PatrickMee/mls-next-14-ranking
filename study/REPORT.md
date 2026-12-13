# Home advantage and national team rankings • Dec 13, 2026

**Recommendation: keep the original Elo rules as the benchmark and use +30 as the candidate home adjustment on the 400-point scale.** The existing published table stays at +60. The comparison dashboard opens at +30. Reassess after more return fixtures. A home designation is the available proxy for venue, travel and familiarity. The data cannot separate those effects.

## What the games say

Only the 736 designated-home league games estimate venue effects. All 139 cross-conference Fest results are neutral and still count for rankings. The original ledger and source URLs are in ../results.csv. Eight otherwise eligible Fest fixtures had no scores and six league scores had disputed future dates at this snapshot.

- Home sides won 371, drew 84 and lost 281. Their raw win rate was 50.4%. Counting a draw as half gives 56.1% of the available Elo score.
- Adjusting for both teams’ strength reduces this to 53.6% (approximate 95% interval 50.9–56.3%). The average home goal advantage drops from 0.66 to 0.35 goals. This suggests the home schedule favored stronger sides in aggregate.
- Among the 96 pairs that played at both venues, home score averaged 52.7% (roughly 47.9–57.6%). Each pairing gets equal weight, as does each venue within the pair. This partially controls for team quality but includes a selected subset of the schedule.
- Northwest alone had 28 home wins, 10 draws and 17 losses. Its adjusted home score was 59.7% with a wide interval of 50.6–68.8%. Ten pairings played both ways. This is insufficient justification for a special regional bonus.

## From evidence to Elo points

For equally rated teams, +60 on a 400 scale assigns the home team 58.55% expected score. +30 assigns 54.31%. These are not win probabilities. The season-wide adjusted score is a linear estimate over mixed matchups, so directly inverting it would be an approximation.

For a ranking-specific check, replay the exact algorithm and ask what home bonus eliminates systematic point transfers to the home side after controlling for the schedule. At zero bonus, home teams gained 2.00 points per game on the adjusted measure. At +30, they gained 0.05. At +60, they lost 1.87. The zero crossing was +30.75. Ignoring team imbalance gives +48.42. Repeating the adjusted calculation after removing each region in turn gives +23.94 to +39.61. This range is a sensitivity check, not a confidence interval.

**Method.** Regress home actual score minus 0.5, goal difference, or the Elo change for the designated home side on a constant and a team-incidence matrix (+1 for home, −1 for away). Use the intercept as the adjusted home effect. This assumes additive, stable team strengths. The equivalent residualized weights balance each team's home and away exposure and can be negative. Standard errors for the outcome and goal analyses allow repeated games within an opponent pair to be correlated. Dependence across pairs sharing a team and changing rosters could make uncertainty larger. The Elo zero crossing is a fairness diagnostic, not proof of a causal venue effect.

## Three algorithms on the same 875 games

All start at 1500, use K 30 for league and 40 for Fest, and count shootouts as regulation draws. Original uses scale 400, +60 and the original margin multiplier. Adapted FIFA SUM uses 600, zero and no margin multiplier. This is a youth adaptation of the SUM calculation, with no national-team competition rules or penalty adjustments. Youth uses 500, +20, and multipliers 1 for margins 0–1, 1.25 for 2 and 1.5 for 3 or more.

| Team | Original | SUM adaptation | Youth | Original with +30 |
|---|---:|---:|---:|---:|
| Silicon Valley Soccer Academy | 11 | 9 | 11 | 12 |
| De Anza Force | 24 | 25 | 22 | 24 |
| Sacramento Republic FC | 25 | 37 | 30 | 25 |
| Sacramento United | 38 | 26 | 32 | 37 |
| FC Bay Area Surf | 50 | 65 | 55 | 49 |

SVSA played four league matches at home and five away. Its four Fest wins received no direct site bonus. Changing the home setting also changes every opponent's prior strength. Austin FC's 5 home / 1 away mix shows a bigger effect, ranking 29th at zero, 34th at +30 and 40th at +60.

The original and SUM tables differ by 5.31 places on average. Intercontinental Football Academy of New England moved from 20th to 43rd. Original and Youth differ by 2.52 places, with FC DELCO moving from 66th to 53rd. Each comparison changes multiple parameters, so it cannot identify one cause. Separately, limiting the original margin input to three goals moves teams 1.73 places on average and up to 11. The two alternative rules already stop rewarding larger margins.

| Stress test, average absolute rank movement | Original | Adapted SUM | Youth |
|---|---:|---:|---:|
| Omit one result, for each participant | 4.09 | 4.72 | 4.47 |
| Shuffle within league and Fest phases | 3.19 | 1.91 | 2.56 |

Each of 875 omissions was replayed separately. The 250 order permutations use identical shuffles across models. These test path dependence, not plausible calendars. Original is least sensitive on average to dropping an individual result. SUM is least sensitive to order. Youth caps blowouts and lies between them on both average measures.

For a schedule check, remove every game involving the team being evaluated, rerate the remaining league games with original Elo, and average ratings of its league opponents counting repeat meetings. Compare league-only rankings to league PPG with GD/game tiebreaker. For the 34 toughest schedules, mean changes were +2.24 places under original, −0.29 under SUM and +0.91 under Youth. For the 34 easiest they were −2.94, −1.26 and −2.03. The schedule measure itself uses original Elo, so this is descriptive, not an independent proof of fairness.

## Reproduce

From the parent rankings folder, install requirements.txt and run python rank.py then python home_study.py. Open study/comparison.html offline. The saved dashboard and CSVs describe the supplied snapshot. The narrative is static. The analysis does not modify the weekly ranking formula.

- evidence.csv contains home records, fixed-effect estimates and reverse-fixture checks.
- home.csv compares each bonus to zero within the same rule. balanced_delta is the adjusted mean home rating change.
- teams.csv includes all 134 national positions. Suffixes _0 through _100 select a venue bonus. The unsuffixed columns use each model's own default. The _league columns omit Fest.
- schedules.csv, comparisons.csv, stress.csv and sensitivity.csv provide the additional checks.
