# National ranking and follow-up checks

The featured model is **25/50/25**, starting with the December 14, 2026 refresh. We selected it after the [same-game experiment](../same_games/README.md). It is a provisional choice. We changed the weights after inspecting those 880 matches, so the same games cannot independently confirm it.

## What counts

Use verified league matches from LeagueTables and cross-conference neutral Fest games from MLS NEXT Tracker. See the [ledger](../results.csv), [sources](../sources.json) and [exclusions](../results.excluded.csv). Score tied regulation games as draws. No shootout bonus. Every game counts once. All teams are rated together.

1. **25% adjusted PPG.** Use 3/1/0 points for wins, draws and losses. Add 0.45 times the difference between average opponent PPG and 1. Exclude all of each opponent's meetings with the team before calculating opponent PPG. Use 1 if the opponent has no other games. Each meeting counts once in the average.
2. **50% capped Massey.** Model home minus away goal margins capped at ±5 before subtracting 0.35 for a designated home side. Fit team rating differences by least squares with a unit penalty on squared ratings.
3. **25% Bradley–Terry.** Fit wins, half-credit draws and losses with logistic team rating differences. Add 30 × ln(10)/400 for the home side and penalize by half the sum of squared team ratings. Both fitted components give zero home advantage at Fest.

Center each component and divide by its population standard deviation, then combine the scores. Higher is better. Resolve exact ties alphabetically. The original blend uses the same inputs and changes only the first two weights to 45% and 30%. The [Elo table](../elo.html) remains independent.

[Rankings](../rankings.html) and [composite.html](../composite.html) show the same featured model. The middle 80% range comes from 1,000 runs with randomly varied match weights, seed 134. It describes sensitivity to observed games. Selection effects, unplayed opponents and model uncertainty can widen the actual uncertainty. Each match's omission rank removes that game for both sides and refits the entire field.

## How the new model will be checked

Both blends remain fixed. Running `python rank.py --refresh` rebuilds [validation.csv](../validation.csv) and saves the report alongside that refresh's snapshot. Only games played after December 13 by local kickoff date enter the follow-up sample. Late reports of older games affect live rankings and are counted separately. The original 880-game reference is protected by a checksum.

- **Single-game influence.** Omit each new game in turn, keeping every other result in the current ledger. Report the average absolute movement of its two participants, and count decisive games in which the winning team ranks lower with the win included. These metrics are cumulative and may change when the field is refit. Small movement on its own does not prove better rankings.
- **Consistency across periods.** Independently rank the original 880 games and the post-cutoff games. Fit each table on its own games, then rerank the common teams with at least six new results within that group. Calculate Spearman rank correlation for each blend once two teams qualify. The six-game threshold is a reporting choice informed by the [sample-size study](../sample_size/README.md). Interpret only alongside the number of teams, the reach of the schedule and the other diagnostics. Tiny or disconnected samples cannot support a national conclusion.
- **Decision.** Revisit the weights as coverage grows. Look for consistently higher agreement across periods without greater single-game leverage or a material increase in wins that lower rank. Consider changes in schedule strength, team composition and underlying form. No automatic promotion or weight tuning occurs.

The first refresh added [Tracker](https://mlsnexttracker.com/api/fest?age=U13) match 6180166, a December 13 draw between Valeo Futbol Club and ALBION SC Colorado. It counts as a late report. No games from the follow-up period have entered this snapshot. Blank statistics mean no applicable comparison yet.

## Ranking Confidence

After ranking the field, [confidence.py](../confidence.py) assigns each team the lowest of four grades. This makes the limiting evidence visible. It also means a team cannot overcome a lack of outside results by playing more local games. The [CSV](../composite.csv) includes each grade, the inputs and any limiting factors.

| Check | Higher | Moderate | Low | Very low |
| --- | --- | --- | --- | --- |
| Games | 13+ | 9–12 | 6–8 | 1–5 |
| Distinct opponents | 10+ | 7–9 | 4–6 | 1–3 |
| Outside conferences faced | 2+ | 1, or 0 with indirect evidence | 0 without indirect evidence | — |
| Rank sensitivity | Width ≤20 and shift ≤5 | Width ≤40 and shift ≤10 | Width >40 or shift >10 | — |

Use the highest grade satisfied within each row. Repeated meetings count once for opponent diversity. Indirect evidence requires at least three distinct league opponents with verified cross-conference Fest results. Width is the difference between the 90th and 10th percentile ranks from the reweighting runs. Shift is the largest absolute move from the published rank when dropping any one of the team's matches and refitting the field.

These thresholds are provisional judgments. The [short-schedule study](../sample_size/README.md) informed the game counts. The grades describe the available evidence and have no calibrated probability attached. Tight clusters in the middle can move more places than teams near either end. A narrow range can still miss systematic errors such as incomplete results or a poorly connected schedule. Read the grade alongside the range and the match log.

### What we have tested

The short-schedule study tested one ingredient using the earlier blend. It did not evaluate the combined grades. We chose the cutoffs after reviewing the season's results through December 13. The [model comparison](../validation.csv) tracks the two blends separately from the confidence grades.

For an exploratory check, we used the [881-game ledger](https://github.com/PatrickMee/mls-next-14-ranking/blob/ced2678/results.csv). We rebuilt the 25/50/25 rankings and all four checks using games through each cutoff by local kickoff date. We then compared each team's rank with its December 13 rank across the same 134 teams. Each row includes only teams that played the specified number of additional games. Cells show median absolute movement in places and the number of teams.

| Cutoff | Additional games | Higher | Moderate | Low |
| --- | ---: | ---: | ---: | ---: |
| Dec 11 | 2 | 1 (5 teams) | 6 (35 teams) | 2 (19 teams) |
| Dec 12 | 1 | 1 (5 teams) | 3 (41 teams) | 5 (14 teams) |

The two groups overlap and no team in either group had a Very low grade. Moderate teams moved more than Low teams in the two-game comparison. Five Higher teams per row and a single event give little evidence about how the grades work over a season. A stronger test would freeze the grades and compare later movement for teams with similar starting ranks and the same number of new games. Even a stable rank can be wrong.

## Rank history

[National rank history](../ranking_history.csv) uses one fixed model, 25/50/25-v1. Each successful refresh appends all teams under the UTC retrieval timestamp in [sources.json](../sources.json). Rebuilding the same retrieval leaves the history unchanged. Keep this file under version control and carry it forward when switching workspaces. The chart shows the last refresh per UTC day, with better ranks higher up and a scale fitted to the selected team. Its change compares the last two plotted dates. A team can move without playing because every result can change the rest of the field.

- **Snapshot** records the rank, composite score, games, confidence, sensitivity range, largest single-game shift and evidence counts. The first saved point is the December 14 UTC refresh of results through December 13, 2026. The retrieval timestamp identifies the input data and can precede publication.
- **Replay** reconstructs the preceding Sundays once, using only matches played by each Sunday in the first snapshot's verified ledger. The first comparable Sunday was September 27, when all 134 teams had played. Some teams had only one result. Late reports already present in the initial ledger count in these estimates. Confidence fields stay blank. The older 45/30/25 tables are excluded.
- **Provenance** includes the last local match date (`through`), matches used, model and SHA-256 of the source ledger at retrieval. Replays reference the initial ledger and use a date cutoff. Keep `results.csv` append-only. Start a separate series if the ranking model changes.

### Confidence follow-up

[Confidence tracking](../confidence_tracking.csv) freezes the first snapshot's rank and confidence for each team. It records the national rank and absolute places moved after 3, 5 and 10 additional games. Blank values mean that milestone has yet to be reached. Compare grades within the same starting rank band where possible. The five bands have 27 teams each except the last with 26. Small groups may be inconclusive.

The study verifies the original 881 games by checksum. It adds only games played after December 13 by local date, fitting the full field through each milestone kickoff, including simultaneous games. This captures milestones even if a team plays multiple games between refreshes. Late reports of earlier games affect live rankings only. Newly reported games played after the cutoff can revise milestone estimates. The recorded snapshots remain unchanged. The test measures stability and cannot establish the true strength of a team.
