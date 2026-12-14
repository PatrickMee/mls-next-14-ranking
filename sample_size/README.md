# Do short schedules inflate national rankings?

> Historical study. The [live ranking](../docs/LEAD.md) now features 25/50/25. References to the original composite in this study use 45/30/25.

**Keep the composite unchanged. Show games played and how sensitive the ranking is to the chosen games.** The main problem with six games is how widely the rank can move. Strong starts sometimes flatter teams, but an across-the-board penalty would push down some genuine leaders too.

This study uses the first 880 entries of the [verified U13 ledger](../results.csv) from December 13, 2026. All 134 teams are in each refit. Only one team, Austin FC, has exactly six results in the full ledger. We therefore tested the same teams with shorter records, using observed scores only. [Open the dashboard locally](index.html) to switch adjustments and look up teams.

## Shortening one record at a time

For each of the 43 teams with 15–18 results, randomly order its games 80 times. Keep the first 5, 6, 8, 10 or 12 from each shuffle. Remove other games involving that team from both sides of the ledger, leave every unrelated match in place and recompute all three components and the national rankings. The reference is the original full composite. A positive gain means the short record ranked higher.

| Games kept | Average places gained | Average absolute gap | Median absolute gap | 90th percentile absolute gap |
|---:|---:|---:|---:|---:|
| 5 | −1.7 | 15.8 | 13 | 33 |
| 6 | −1.4 | 14.0 | 11 | 31 |
| 8 | −1.2 | 11.3 | 9 | 26 |
| 10 | −0.6 | 9.0 | 7 | 21 |
| 12 | −0.4 | 6.7 | 5 | 15 |

Of 3,440 six-game samples, 527 from 29 teams contained at least five wins. **Those samples ranked 9.2 places higher on average**, with a median of five. Choosing the hottest runs selects for favorable results. The other samples include stretches that make the same teams look weaker.

The full record includes those six games. As a second check we removed the six and ranked the same team using only its other 9–12 matches. The average absolute difference rose to 22.5 places. Five- or six-win samples ranked 20.3 places higher than the remaining games on average. This is a deliberately demanding comparison. Selecting wins for one side leaves fewer wins in the other, and the two refits still share unrelated games.

## Actual first six

The broader [chronological check](first_six.csv) includes 103 teams with at least 12 results. Sixteen won at least five of their first six games. Their mean drop when restoring all games was 5.75 places, but the **median drop was zero**. Four improved, five held position and seven dropped. Michigan Jaguars alone went from 26th to 74th. The mean masks these different paths.

| Team | First six | Remaining games | Full record |
|---|---:|---:|---:|
| New York City FC | 1 | 2 | 1 |
| Atlanta United | 2 | 2 | 2 |
| Silicon Valley Soccer Academy | 11 | 15 | 11 |
| De Anza Force | 12 | 71 | 29 |
| One FC | 37 | 63 | 52 |

Each split shortens one club's schedule in isolation while retaining other clubs' unrelated results, including later results. The columns are sensitivity tests. They do not show published standings as of an earlier date. See [SVSA and De Anza league results](https://leaguetables.soccer/mls-next-homegrown-division/u13/northwest), [One FC league results](https://leaguetables.soccer/mls-next-homegrown-division/u13/florida) and [Fest results](https://mlsnexttracker.com/api/fest?age=U13). The ledger contains match IDs and source links for every club.

## Would a correction help?

For a team with n retained games, multiply either its standardized adjusted-points component or its whole composite by n / (n + k). This moves high and low scores toward the field mean. Apply the formula to everyone using their own game count after omissions. No synthetic games enter the ledger. Keep the [baseline weights](../docs/COMPOSITE.md), venue allowance, cap and fitted penalties fixed.

| Six-game model | Mean absolute gap | Extra top 20 entries | Missed top 20 entries | Both in top 20 |
|---|---:|---:|---:|---:|
| Current | 13.95 | 173 | 154 | 406 |
| Points only, k = 2 | 13.52 | 127 | 182 | 378 |
| Whole score, k = 1 | 13.71 | 127 | 188 | 372 |
| Whole score, k = 2 | 13.66 | 104 | 206 | 354 |
| Whole score, k = 4 | 13.84 | 62 | 236 | 324 |

Counts refer to repeated team samples. An extra entry places a team inside the top 20 when it falls outside with all results. A miss is the reverse. Seven of the 43 teams made the full top 20, giving 560 reference cases. Points-only adjustment reduced total disagreements from 327 to 309 but missed 28 more of those 560 cases. Its average gap improved for 29 of the 43 teams. With the actual first six in that same group the mean absolute gap worsened from 13.16 to 13.49. In the broader 103-team check it improved slightly from 12.29 to 12.13.

Under the points-only alternative, Austin FC moves from #22 to #26, Sacramento Republic from #15 to #18, Orlando City from #4 to #5, and One FC from #52 to #51. SVSA remains #11 under all four alternatives. See [all team results](teams.csv).

## Limits and reproduction

- The full composite is an imperfect reference. Agreement with it favors the existing formula. No comparison measures a team's true strength. The sample contains only teams already able to play a longer schedule, and many entered Fest. It cannot establish the right adjustment for Austin FC or any other club still on a short schedule.
- Samples overlap within teams and between opponents. The 3,440 comparisons per length are repeated checks on 43 teams. The middle 80% ranges use observed six-game subsets and are distinct from the dashboard's reweighting of the full ledger.
- Run `python sample_size.py` from the project root to reproduce the frozen snapshot, or `python sample_size.py --current` to write a new copy under `reports/sample_size/`. Run `python -m unittest` for the checks. The random seed is 20261214 plus each team's zero-based alphabetical index. Chronological splits sort by kickoff and match ID.
- [Summary](summary.csv) contains the 43-team study and [first-six summary](first_six_summary.csv) the wider check. The reference field is either full or rest. The hot fields apply to five or six wins in six. Positive signed gaps indicate a higher short-record rank. Blank team splits indicate fewer than 12 games and blank random ranges fewer than 15.
