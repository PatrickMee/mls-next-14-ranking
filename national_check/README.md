# Did our national ranking hold up better than PPG at Fest?

[Open the interactive report](index.html) · [See all 15 disagreements](disagreements.csv) · [Read the plan recorded before scoring](PROTOCOL.md)

**The composite had a modest lead at this Fest. General superiority remains unproven.** Among 93 pairs of teams that finished with different group points, the composite put the higher finisher ahead 74 times (79.6%). Points per game (PPG) did so 69 times (74.2%). The margin was five pairs. Most of the time, the methods agreed.

| Who matched the group order? | Pairs |
|---|---:|
| Both methods | 64 |
| Composite alone | 10 |
| PPG alone | 5 |
| Neither | 14 |

The 93 pairs share games and teams. One strong performance can affect three comparisons. Only eight of the 19 complete groups had a disagreement on a pair with unequal points. Five disagreements came from Group 15 alone. Across groups the composite did better in five, PPG did better in two, and they tied in twelve.

## What the tournament can tell us

Rebuild both tables on the same [736 league games](../v1/candidate.csv) played before December 11, 2026. The last league result was December 5. The [production composite](../composite.py) combines schedule-adjusted points (25%), capped Massey goal margins (50%) and Bradley–Terry outcomes (25%). The comparator uses league points per game, then goal difference per game. It reproduced all 134 positions in the [saved MLS NEXT Tracker snapshot](../benchmark/observations.csv). The replay uses local game dates, without historical publication timestamps.

Fit every team with league games, then apply the same eight-game requirement. This left 131 eligible. Compare only teams in different registered league regions that faced the same field at Fest. Before Fest, no league games connected these regions, so the model had no direct evidence of their relative levels. The composite can adjust for schedule differences within each region. It cannot infer the absolute strength of disconnected regions from their internal results alone.

We used the [reviewed stage labels](../v1/fest.csv) and [match ledger](../v1/candidate.csv) with source URLs per game. Use regulation results and 3/1/0 points. The [19 complete groups](groups.csv) had one verified neutral Homegrown game per pair. Groups 19, 21 and 22 lacked six qualifying games and were excluded from the group analysis. Keep every counted game for group points, including those against a provisional club. Exclude finals and consolation games from group points. We do not claim to replicate tournament tiebreaks.

The 19 groups give 114 possible comparisons. We removed one same-region pairing and six involving a team without eight prior league matches. Of the remaining 107 pairs involving 74 distinct teams, 14 finished level on points. All 93 remaining pairs had strict pre-event orders in both tables. [Group points](group_standings.csv) and [pair-level calculations](group_pairs.csv) preserve the fixture IDs.

**Why the result is inconclusive.** The lead was 5.4 percentage points. Resampling the 19 intact groups 20,000 times gave a [descriptive 95% range](interval.csv) of −1.2 to +12.8 points. The range contains zero. This exercise measures sensitivity to the mix of groups in one event. It cannot capture all uncertainty from selection, shared league schedules or other events. Tournament attendance and seeding may be selective. The ranking formula was chosen after earlier work on these same seasons. The two fitted tables exclude Fest, but this is still retrospective.

## Do other ways of checking agree?

| Check | Composite | PPG | Difference |
|---|---:|---:|---:|
| Primary group order | 74/93 | 69/93 | +5.4 pp |
| Group order, allowing fewer than eight prior games | 77/96 | 72/96 | +5.2 pp |
| Group points then goal difference | 81/105 | 76/105 | +4.8 pp |
| Unique group points leader ranked highest in advance | 10/13 | 8/13 | +15.4 pp |
| Points against just the two shared opponents | 63/84 | 65/84 | −2.4 pp |
| All decisive cross-region Fest games | 79/106 | 74/106 | +4.7 pp |
| Prior season, later league games within regions | 604/732 | 585/732 | +2.6 pp |

The rows overlap. Do not add them together. For the leader check all four teams needed eight league games and only one team could have the most points. For the shared-opponent check remove the game between each pair and compare their points against the other two teams. This comparison favors PPG slightly. It gives each side only two games and leaves 23 tied pairs. It also shows how much the conclusion depends on including the direct encounter.

For the head-to-head sample, 158 verified Fest games minus nine same-region matches, four involving a team without a league record, and four involving a team with fewer than eight league matches left 141. We set 35 draws aside. The composite alone matched nine winners, PPG alone four. [Fixture audit](fest_matches.csv) includes all 145 games with distinct known regions, including four below the threshold. [Exclusions](excluded_fest_matches.csv) lists all 17 outside the main game sample. None of these exclusions changes the production table.

In the [2025–26 league archive](../calibration/archive/league.csv), freeze after 745 matches through December 31. Among 863 later fixtures, 827 had two eligible teams and 95 of those were draws. The composite led for both home winners (332 vs 319 of 406) and away winners (272 vs 266 of 326). Keeping only the first later meeting per pair before excluding draws gave 520 vs 504 of 634. These [results](archive_matches.csv) provide supporting evidence about ordering inside regions. This archive lacks Fest and cannot settle national accuracy.

### Is one group doing all the work?

Giving groups equal weight yields a 4.9-point lead. The primary lead ranged from +3.4 to +6.9 points when dropping each group in turn. Excluding comparisons involving one region at a time gave +2.5 to +8.5 points. With the same number of prior games the methods tied at 10/12 on group order and 10/14 on decisive fixtures, small subsets. [Sensitivity table](robustness.csv) · [By group](by_group.csv).

Two additional checks were exploratory. Excluding the pairs involving any one team left the lead between +3.3 and +8.9 points. This [check](omit_team.csv) leaves team results in the group standings. Among the 15 disagreements the composite favored the team with higher opponent PPG in 13 cases. That team finished higher in nine of those 13. Opponent PPG excludes all meetings with the club being evaluated and weights every appearance equally. This suggests schedule strength is relevant. It cannot separate schedule effects from margins, venue or other model differences.

### Does adding Fest results help?

The opening day accounts for the entire net advantage in the direct game check. The frozen composite matched 44 of 55 opening-day winners versus 37 for PPG. On the remaining 51 decisive games the direction flipped. The [same 51 outcomes](later_matches.csv) permit a controlled check of how the standings responded to new information.

| Information available before the later games | Composite | PPG |
|---|---:|---:|
| League alone | 35/51 | 37/51 |
| League plus opening day | 38/51 | 36/51 |
| League plus every completed prior day | 38/51 | 37/51 |

Both updated methods receive exactly the same results and the evaluation field stays fixed. Updated PPG is an experiment. Tracker's league-only baseline stays frozen. These small changes cannot establish a reliable benefit of adding early Fest results. Later fixtures include finals and consolation matches, which can depend on earlier results.

## Examples for families

- **Group 6.** PPG ranked Sacramento United above The Football Academy. Our composite reversed them. The Football Academy earned nine points to Sacramento United's four.
- **Group 15.** The composite put Ballistic United above Los Angeles Bulls Soccer Club. PPG favored the Bulls. The Bulls earned seven points to Ballistic's three.
- **Group 7.** SVSA's pre-Fest position among all 134 league teams was #15 in the composite and #23 in PPG. Among the 131 eligible teams these became #14 and #21. Both methods put SC Wave above SVSA. SVSA finished on nine group points to SC Wave's four. Neither method got that pair right. The fourth game, the final against Springfield SYC, is outside the group check.

On the same 131-team field, SVSA finished #11 after Fest. Including the rest of Fest while omitting just SVSA's four games put it at #21. Those four games account for a ten-place lift in that refit. The net pre-to-post move is three places as other results also change the order. Across the 131 teams the median absolute pre-to-post move was five places and 24 teams moved over ten. These are sensitivity checks. They cannot verify the post-Fest order using games that helped create it. [Team audit](teams.csv) · [All fixtures](../v1/candidate.csv).

## Recommendation and next test

Keep the composite, its weights and the eight-game policy. The group comparison gives a reason to keep testing the schedule adjustment. Claims that it is much better than PPG are premature. The [frozen December reference](reference.csv) contains the public composite, PPG with the same results and the earlier league-only comparison, each ranked in its applicable eligible field. A blank league rank indicates ineligibility at the earlier freeze.

At the next independent cross-region event, save both rankings before kickoff, keep the eight-game rule and compare the same eligible pairs. Repeat the group-order and shared-opponent checks wherever the format permits. Measure the benefit of including the prior Fest separately by holding the method fixed and removing that earlier event from the pre-event fit. Record roster changes and missing coverage. No ongoing job or public release was changed for this study.

## Reproduction

The [plan](PROTOCOL.md) was committed as `fd20a31` before the new comparisons. From the repository root with Python 3.10+ and NumPy installed, run the following commands.

```sh
OPENBLAS_NUM_THREADS=1 python national_order.py
python national_check/build_report.py
OPENBLAS_NUM_THREADS=1 python -m unittest -q test_national_order
```

The [summary](summary.csv) counts equal outcomes separately. Its team count includes those in tied comparisons. In row-level files, an order or outcome of 1 favors A, −1 favors B and 0 indicates a tie. Agreement earns 1, reversal 0, and an exact ranking tie 0.5. Equal outcomes are omitted. In [disagreements](disagreements.csv), A is always the team higher in the composite. Match IDs link to the source URL rows of the relevant frozen ledger. The offline reader contains these fixed results and hand-written interpretation for this snapshot.
