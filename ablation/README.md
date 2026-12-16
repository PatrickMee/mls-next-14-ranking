# What makes our national ranking work?

[Interactive comparison](index.html) · [Original study](../national_check/README.md) · [Study plan](PROTOCOL.md) · [Follow-up controls](EXTRA.md)

**Keep the current 25/50/25 formula for now.** Accounting for who played whom gave the clearest improvement in group order. The evidence for measuring the size of a win varied by test. Dropping Bradley–Terry improved just two of 93 group comparisons while increasing how often a win pulled the winner down the table. The results support keeping schedule adjustments. They do not establish optimal weights.

## How we scored the rankings

We rebuilt each ranking on the same 736 league games played before MLS NEXT Fest in December 2026. All teams with games enter the fit. Both members of a tested pair needed eight prior games and had to come from different league regions. We used only the 19 complete four-team Homegrown groups. Of 107 eligible pairs, 14 finished level on points. For the remaining 93, a ranking earned one point if it put the higher group finisher first, half for a ranking tie and zero for a reversal. Regulation draws stayed draws. Finals and consolation games have no effect on group points.

The table shows how often each ordering agreed with the later results. Higher is better in the first four numeric columns. Lower is preferable in the last column.

| Formula | Group order / 93 | Shared opponents / 84 | Decisive Fest games / 106 | Older league games / 732 | Winner fell / 773 |
|---|---:|---:|---:|---:|---:|
| **Current 25/50/25** | **74** | **63** | **79** | **604** | **5** |
| PPG with goal difference tiebreak | 69 | 65 | 74 | 585 | 1 |
| Ignore all opponent strength | 67 | 60 | 73 | 596 | 0 |
| Treat every win as a one-goal win | 73 | 66 | 73 | 601 | 24 |
| Drop adjusted PPG | 75 | 64 | 80 | 601 | 24 |
| Drop Massey | 73 | 65 | 74 | 598 | 1 |
| Drop Bradley–Terry | 76 | 65 | 81 | 603 | 19 |
| Adjusted PPG alone | 73 | 65 | 75 | 597 | 11 |
| Massey alone | 75 | 66 | 79 | 610 | 80 |
| Bradley–Terry alone | 75 | 66 | 75 | 597 | 0 |
| Goal difference per game alone | 69 | 61 | 76 | 594 | 37 |
| Equal blend of ordinary PPG and goal difference per game | 72 | 65 | 77 | 596 | 10 |

Shared opponents compares each pair's points against its two common opponents with their direct meeting removed. Decisive Fest games include finals and consolations. These checks overlap. The older test freezes the table at the end of December 2025 and uses decisive matches through the end of that league season. It covers only games within regions. The last column measures a different property using the December 2026 ledger, explained below.

## 1. Opponent strength supplied the clearest advantage

Treating every opponent as equally strong lowered group agreement from 74 to 67. Of the 13 comparisons affected, the current model got ten right and the alternative got three right. The gain was 7.5 percentage points with a descriptive 95% range of +2.1 to +13.8 points. Excluding any one group left a positive difference of 5.7 to 8.0 points. Excluding pairs involving any one region left a gain of 3.8 to 11.9 points. The common-opponent, decisive Fest and historical league checks also moved in the same direction.

There are three ways opponent strength enters the formula. Turning off just the adjustment inside Massey cost five group comparisons on net. Turning it off just in the points component or just in Bradley–Terry cost one apiece. The points adjustment alone is therefore an incomplete test of schedule strength.

For instance, the current ranking put The Football Academy at #11 and Sacramento United at #18 before Fest. Treating opponents as equal put Sacramento United at #13 and The Football Academy at #14. The Football Academy finished on nine points in Group 6 and Sacramento United on four. In Group 10 the adjustment went the wrong way for FC Bay Area Surf and ALBION SC Colorado. See the [pre-event orders](before.csv) and [group records](../national_check/group_standings.csv).

Before Fest the eight league regions were disconnected. The model can account for harder and easier schedules inside each region. This result cannot tell us absolute regional strength. The more specific finding about opponent adjustment also differs from the overall comparison with Tracker-style PPG, whose estimated lead for the composite still spans zero (−1.2 to +12.8 points).

## 2. How much did the goal margin matter?

Keeping the same schedule fit while replacing goal differences with just win, draw or loss changed 11 group comparisons. Six favored using margins and five favored ignoring them. The one-pair net gain has a wide range of −6.5 to +8.6 percentage points. Margins added six correct head-to-head decisions but cost three shared-opponent comparisons.

The published Massey calculation takes up to five goals of margin and deducts 0.35 goals for home advantage. Keeping that deduction in the sign-only variant isolates a single input change but gives venue more influence relative to the reduced score scale. With the home adjustment expressed in equivalent win/loss units, the sign-only version tied the original on 74. With all venue adjustments off, both variants scored 75. The margin size has mixed evidence. Removing the entire Massey component also removes its schedule fit and changes the weights, so we tested those changes separately.

## 3. What does Bradley–Terry buy us?

Removing the logistic component leaves one third adjusted PPG and two thirds Massey. Of 93 group comparisons it changed just two, both in its favor. Group 11 involved ALBION SC Merced and Blau Weiss Gottschee. Group 16 involved Woodside Soccer Club Crush and LA Surf Soccer Club. Both comparisons involve Northwest teams. Excluding that region eliminates the entire gain. The gain's descriptive range runs from zero to 5.5 percentage points. The simpler blend tied the current one on 10 of 13 unique group leaders and fell one decision behind in the historical test.

We also tested a ranking principle important to families. For each of the 773 decisive matches in the full 894-game snapshot, omit the match, refit all 135 teams and compare the winner's position with its position when the win counts. In five cases the winner ranked lower with its win included. Without Bradley–Terry this happened 19 times. Four such cases were common to both methods. A margin-based fit can penalize small wins against weak opponents, and other teams can also move during a refit. These are controlled omissions, separate from actual changes between published weeks.

**Extra checks after seeing the first result.** Dropping Bradley–Terry also raises Massey's weight from half to two thirds. We therefore tried two alternatives that keep half on Massey.

| Adjusted PPG / Massey / Bradley–Terry | Group order | Shared | Fest games | Older league | Winner fell |
|---|---:|---:|---:|---:|---:|
| 25 / 50 / 25 | 74 | 63 | 79 | 604 | 5 |
| 50 / 50 / 0 | 74 | 64 | 79 | 602 | 9 |
| 0 / 50 / 50 | 75 | 63 | 80 | 601 | 10 |

Much of the 19-versus-five tradeoff depends on the reweighting. The exploratory 50/50 adjusted PPG and Massey option is a reasonable comparison to carry into a fresh event. Its tie on group order includes one improvement and one regression. None of these results proves that Bradley–Terry is indispensable or interchangeable.

## Accounting for the five-pair lead over PPG

The three inputs overlap. A direct deletion tells us what happens at today's weights, and those changes cannot simply be added. As a second view, the replay evaluated all eight combinations of opponent strength, margin size and including Bradley–Terry. The reference with all three switched off retains a regularized result model and venue adjustments alongside ordinary PPG. It earned 65, four below Tracker-style PPG.

| Step in the accounting | Change in correct group pairs |
|---|---:|
| Tracker-style PPG to all-off reference | −4 |
| Opponent adjustment, averaged across all six orders of adding the inputs | +7.5 |
| Margin size, averaged across orders | +2 |
| Bradley–Terry, averaged across orders | −0.5 |
| **Total** | **+5** |

This is a Shapley decomposition relative to the chosen reference. Fractional contributions reflect averaging. The allocation for decisive Fest fixtures was +5 for schedule, +5 for margins, −1 for Bradley–Terry and −4 for the reference step. The inputs are not independent causal effects. Schedule helped most clearly on group order. Both schedule and goal size contributed in the head-to-head check.

## How team ranks would change

On the December 13 table of 132 eligible teams, removing Bradley–Terry changed 100 positions, but the median absolute change was only one place and 19 of the top 20 remained. Removing all opponent adjustment changed 117 positions by a median of 5.5 places. SVSA ranked #11 with the published formula, #12 without schedule strength, #9 without margin size and #13 without Bradley–Terry. The 50/50 adjusted PPG and Massey alternative left SVSA #11. The [team table](ranks.csv) includes all 135 teams and leaves three provisional positions blank.

## Limits and next check

We fixed the [protocol](PROTOCOL.md) in commit 8959429 before calculating new variants. Two [extra controls](EXTRA.md) came later in 36d10d9. The original study had already examined these games. No Fest outcomes entered the pre-Fest fit, but prior work on this season helped select the formula. This is a retrospective diagnostic. The 19 whole groups were resampled 20,000 times with seed 2014. Intervals account for shared results within groups, but they cannot capture all uncertainty from attendance, other events or trying multiple methods. There is no adjustment for multiple comparisons. No weights were optimized.

Retain the current model. At a fresh event, save rankings in advance for the current composite, its two simpler versions without Bradley–Terry and the no-schedule control. Repeat the same paired checks and winner audit before considering any change. Record opponent coverage separately. Small changes in agreement alone cannot establish equivalence.

## Files and reproduction

- [Current ledger](../v1/candidate.csv), [Fest stage records](../v1/fest.csv) and [older league archive](../calibration/archive/league.csv) carry match IDs and source URLs. No new results were collected.
- [Summary](summary.csv) contains 18 checks for 25 variants. The Tracker-style comparator on later updated checks uses all fixtures available to the other methods at that cutoff. PPG at December 13 in the alternative team table also includes Fest, unlike Tracker's own league-only ranking.
- [Paired effects](contrasts.csv) records current minus variant in comparison credits and percentage points. Positive values favor the current model except for named allocations and the venue sensitivity contrast. [Comparison rows](comparisons.csv) provide credit per pair and fixture IDs. [Leader rows](leaders.csv) contain the 13 eligible groups with a unique leader.
- [Team impact](impact.csv) includes overlap and the winner audit. In [winner movements](winner_gain.csv), a negative value means the winner lost places when its win counted. The eight-game rule applies to display, and the omission check always uses all 135 teams.
- [Python study](../ablation_study.py) and [checks](../test_ablation_study.py) use existing dependencies. Run from the project root with Python 3.10+ and NumPy. The report is an offline reader for this frozen snapshot.

```sh
OPENBLAS_NUM_THREADS=1 python ablation_study.py
python ablation/build_report.py
OPENBLAS_NUM_THREADS=1 python -m unittest -q test_ablation_study
```
