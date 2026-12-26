# When should a U13 team get a national rank?

**Keep eight qualifying games for the public number.** No single cutoff from four to twelve beat the current tradeoff under the [rules recorded before the replay](PROTOCOL.md). One alternative earned a follow-up. Let teams qualify at six or seven if they have faced enough different opponents with established records and the rank holds up when any one result is removed. Keep this rule in testing while new results come in.

This study changes no scores, public ranks, confidence labels or weekly jobs. Every qualifying game contributes to the 25/50/25 composite from the first match. The only question is when to show a number. A family can still find a provisional team by searching.

## What a family would see on December 13, 2026

| Team | Games | Current rule | Seven for all | Selective entry | Reason under selective entry |
|---|---:|---:|---:|---:|---|
| Sacramento Republic FC | 7 | Provisional | #17 | #17 | Passed all checks at game six on Nov 7 |
| Austin FC | 6 | Provisional | Provisional | Provisional | Removing one result moved the team 11 places at game six |
| San Jose Earthquakes | 4 | Provisional | Provisional | Provisional | Below six games with four different opponents |
| Silicon Valley Soccer Academy | 13 | #11 | #11 | #11 | Already eligible |
| LA Galaxy | 18 | #16 | #16 | #16 | Already eligible |

Sacramento had five different opponents at game six. All five had played at least four other games. Removing one match at a time moved Sacramento at most six places. Its hypothetical #17 is the December position among 133 eligible teams. The all-team calculation puts it 18th among 135, because San Jose sits above it in that calculation. Qualifying Sacramento would move 116 currently ranked teams down one place without changing a single rating. The early-entry decision uses only what was known on that team's match day. [Entry evidence](evidence.csv) and [December evidence](current_evidence.csv) can differ as other teams play.

## How to read the test

At the close of each match date, fit the existing [composite](../composite.py) to all qualifying results to date. A rank is **stable** when it moves at most ten places after five more games. Measure the change among the same teams present at the start, including provisional teams. Refit the full later schedule before restricting the comparison to that initial group. This measures repeatability. It cannot establish a team's true national strength or give a probability that a particular rank is right.

The **displayed number** counts only eligible teams on each date. It can change substantially when new teams qualify. We reconstruct daily standings, so a weekly visitor may see different steps. Both comparisons measure absolute movement over a five-game window. Changing the entry date changes which games the window covers.

Sources are the [2025–26 league archive](../calibration/archive/league.csv) with 1,608 matches and 132 teams and the [2026–27 reviewed ledger](../v1/candidate.csv) with 894 matches and 135 teams through December 13, including 158 Fest games. Both have a source URL per result and a checksum enforced by the loader. No new results were collected. The archive lacks Fest, leaving comparisons across regions weakly supported. Fixtures are dated by local game day. Original reporting times are unavailable. Both ledgers had been examined in earlier work.

## 6B · Should everyone qualify earlier or later?

The two seasons disagree about seven. In the archive, 89 of 132 remained stable at seven compared with 97 at eight. This costs 6.1 percentage points, beyond the three-point tolerance. In the current season, seven gained two stable teams out of 54 matched cases. The descriptive 95% interval for that gain spans −11.1 to +16.7 points. In 32 pairs with both checks complete before Fest, seven gained two. There is too little evidence to draw a conclusion about Fest's effect.

| Games | 2025–26 stable / 132 | 2026–27 stable / observed | Paired change vs 8 in 2026–27 | Pairs | Eligible Dec 13, 2025 | Eligible Dec 13, 2026 |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 78 | 63/115 | −8.6 pp | 70 | 132 | 135 |
| 5 | 78 | 62/110 | +1.7 pp | 58 | 132 | 134 |
| 6 | 87 | 55/108 | −9.5 pp | 63 | 131 | 134 |
| 7 | 89 | 53/90 | +3.7 pp | 54 | 130 | 133 |
| **8** | **97** | **44/70** | **0.0 pp** | **70** | **129** | **132** |
| 9 | 103 | 32/53 | +4.9 pp | 41 | 116 | 126 |
| 10 | 103 | 27/38 | +11.5 pp | 26 | 104 | 122 |
| 11 | 103 | 21/30 | +10.5 pp | 19 | 78 | 115 |
| 12 | 111 | 10/16 | +12.5 pp | 16 | 58 | 106 |

These are exact milestones. Multiple games on one day can skip a milestone. Unfinished seasons yield fewer observations at later milestones. Use the paired change column to compare like teams. For example, at seven the matched comparison is 38/54 against 36/54. The 53/90 and 44/70 figures cover different teams.

- Five loses 14.4 points historically. Nine comes closest among later cutoffs, gaining 4.5 points in the archive against a target of five. It also costs 13 teams in December 2025. Twelve gains 10.6 points historically but leaves 74 of 132 teams waiting in December 2025.
- Under day-to-day eligibility, teams enter the first day they **reach or pass** a cutoff. Check again at the first day with at least five additional games. Seven versus eight then yields 51/82 versus 49/82 stable in 2026–27. The earlier season's result is unchanged. No alternative meets the requirements for both comparisons in both seasons. Eight remains a practical choice. A different value placed on waiting versus stability could change that decision.
- [Full comparisons](summary.csv) include skipped milestones, pending results, changes over 20, median movement, distance to final rank in the archive, coverage, paired intervals and the range after excluding each region from the summary in turn. The latter leaves the underlying rating fits intact. [Decision table](decisions.csv) records which tests passed.

## 6C · Can some teams earn a number sooner?

Check the team's sixth and seventh games at the end of each match day. Require at least five different opponents, including four with at least four games each against other teams. Remove each of the team's results in turn and refit. The full rank must move at most ten places in every refit. If a team disappears in a refit, the test is unavailable. Once qualified, keep the number. At eight everyone qualifies. No bonus for a famous opponent, a win, or high goal difference enters the eligibility rule.

| Among teams entering earlier | 2025–26 | 2026–27 through Dec 13 |
|---|---:|---:|
| Early admissions, with six / seven games | 52 / 18 | 38 / 24 |
| Completed comparisons | 70/70 | 38/62 |
| Median days gained, completed pairs | 14 | 13.5 |
| Stable at early entry vs waiting | 57 vs 58 | 30 vs 28 |
| Paired difference, percentage points | −1.4 | +5.3 |
| Descriptive 95% interval, percentage points | −10.0 to +8.6 | −10.5 to +21.1 |
| Moves over 20 places, early vs waiting | 4 vs 3 | 1 vs 2 |
| Displayed number stable, early vs waiting | 22 vs 27 | 10 vs 12 |
| Median displayed movement, early vs waiting | 18.5 vs 15.5 | 40 vs 24.5 |
| Advantage over random selection, percentage points | +1.4 | +10.0 |

**Why continue testing?** The selective rule cleared the predeclared thresholds using the paired estimates. It added four and five teams respectively by November 15, and zero and one by December 13. It gave qualifying teams about two extra weeks. In both seasons, the number a parent would see was less stable for these early entrants. For example, in the current season the median change in the full field was 3.5 places with early qualification and 5.5 with eight. The visible table was still filling up, so displayed movement was much larger.

**The unfinished cases matter.** Of 24 open early comparisons, 14 already have the early follow-up. Only 6 of those 14 were stable, compared with 30/38 in the completed pairs. Ten have neither follow-up. Faster-playing teams may be different. The historical gain ranges from −3.5 to 0 points when leaving one region out, crossing the −3 point tolerance. Team-level bootstrap intervals also span losses beyond the tolerance and treat teams with shared games as independent. These thresholds are screening criteria. They do not establish equivalence.

**Selection favors the ends of the table.** Of the 70 and 62 early admissions, 47 and 38 started in the top or bottom fifth. Teams near an edge have less room to move in one direction. The [benchmark](benchmark.csv) compares the observed gain over waiting with the expected gain from choosing equally many teams randomly within each [game count and rank fifth](cells.csv), weighting by the number admitted. Each early entrant counts once. The comparison pool can include the same team at different checkpoints. Some cells are small, and the benchmark cannot remove all selection effects.

**Does a tough schedule count?** Opponent strength already affects the ratings. At seven games, facing opponents averaging at least 1.5 points per game against other clubs was associated with only +1.5 and +0.6 points of stability after comparing similar starting positions. At six, both comparisons were negative. The one-game removal test at seven showed a stronger association of +10.2 and +9.3 points. At six it was inconsistent. No early team with an exact follow-up had a qualifying cross-region link at that checkpoint, so the data cannot settle whether such links help.

The schedule checks by themselves lost 9.3 and 5.2 points among early entrants. The removal test alone was similar to the full rule. Starting the full rule only at seven lost 4.7 points in the archive. Requiring the checks through game nine delayed 50 and 55 teams, with gains of 2.0 and 0 points among those with complete late comparisons. These are secondary checks. See [diagnostics](diagnostics.csv) and [changed entry dates](subsets.csv).

## Reproduce and follow up

Run the replay and checks from the project root using Python 3.10+ and the existing NumPy dependency.

```sh
OPENBLAS_NUM_THREADS=1 python eligibility_study.py
python -m unittest -q test_eligibility_study
```

The optional [workbook exporter](workbook.py) uses XlsxWriter. Run `python phase6/workbook.py U13-Eligibility.xlsx` to recreate the December report from these frozen results.

The [protocol](PROTOCOL.md) was committed as `3e950de` before the replay. [Observations](observations.csv) retains each exact and operational start, including every outstanding check. [Pilot](pilot.csv) tracks all early entrants. [Positions](positions.csv) lists every team's endpoint number under each policy. Empty positions mean provisional. The archive rows show the positions at season end. All 1,261 available even-count starting ranks and their follow-up results matched Phase 3B.

Use the follow-up command when the approved 2026–27 ledger includes later results.

```sh
OPENBLAS_NUM_THREADS=1 python eligibility_study.py --followup family/results.csv
```

The command writes only to `phase6/followup/`. This standalone command rejects revised, missing, duplicated or late baseline fixtures and checks that earlier entry ranks are reproduced. Use `pilot.csv` in that directory to compare newly completed cases with the launch results. Keep the 14 partially observed cases separate from the 10 fully pending cases. Those ten are too few to meet the 30-pair criterion alone. Confirm the rule on a fresh cohort before changing policy. An unchanged ledger produces zero new comparisons. For audited releases including late scores, use the [weekly procedure](NEXT.md).
