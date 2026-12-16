# MLS NEXT Homegrown national rankings · 2014 cohort

**[Open the family dashboard](https://patrickmee.github.io/mls-next-14-ranking/family/)** · [SVSA](https://patrickmee.github.io/mls-next-14-ranking/family/#team/svsa-2014-2026-27) · [Standings CSV](family/standings.csv) · [Refresh guide](docs/WEEKLY.md)

The family rankings count verified Homegrown results from the first game and assign a number after eight games each season. Yellow rows marked **P** show how close each provisional team is to eight games. Use **Hide provisional teams** to see just the numbered teams. Tap a confidence label for a team-specific explanation. [Compare the previous dashboard](https://patrickmee.github.io/mls-next-14-ranking/family/previous/). Open a team to check counted and excluded games, confidence, saved updates and weekly rank trends. GitHub Actions refreshes this version every Thursday at 4 p.m. Pacific. [Run a refresh or inspect its status](https://github.com/PatrickMee/mls-next-14-ranking/actions/workflows/weekly.yml).

## Original dashboard and comparison studies

[Follow SVSA across seasons](https://patrickmee.github.io/mls-next-14-ranking/cohort.html#cohort=svsa-2014) or [choose a club](https://patrickmee.github.io/mls-next-14-ranking/cohort.html). The [SVSA U13 team](https://patrickmee.github.io/mls-next-14-ranking/rankings.html#team_id=svsa-2014-2026-27) has a seasonal ID (`svsa-2014-2026-27`), a cohort ID (`svsa-2014`) and a permanent club ID (`svsa`). The year labels the group being followed. No individual player data is collected. Ratings start fresh every year. The [season guide](docs/COHORT.md) covers roster review, renames, mergers and how to add future results. Download [season standings](cohort_seasons.csv) or the [full rank history](cohort_history.csv).

## 2026–27 U13 season

Open the [interactive rankings](https://patrickmee.github.io/mls-next-14-ranking/rankings.html), read the [GitHub table](RANKINGS.md) or download [rankings.html](rankings.html) to view the **25/50/25 national ranking** offline. The [team table](composite.csv) includes the earlier 45/30/25 rank under original and an independent Elo rank. Choose a team to review match sources, each game's effect, Fest coverage and sensitivity. The featured ranking is provisional while we check it on new results.

**Rank history.** Choose a team and tap a point or use the arrows to see its date, national rank and games played. Hollow points reconstruct earlier Sundays. Filled points show saved refreshes and their confidence grades. The [history CSV](ranking_history.csv) retains every refresh, including multiple updates on one date. See the [history and follow-up method](docs/LEAD.md#rank-history) and [confidence tracking](confidence_tracking.csv).

**Ranking Confidence.** Select a team to see how many games, distinct opponents and outside conferences support its rank, and how far its rank moves when results are reweighted or removed. The weakest of the four checks sets the label. These are [provisional evidence grades](docs/LEAD.md#ranking-confidence). They have no effect on scores. Use **Copy team link** on the hosted dashboard to share the selected team.

**Stability calibration.** The [five-game study](calibration/README.md) checks how often teams finish within ten places of their starting rank. Open the [team lookup](https://patrickmee.github.io/mls-next-14-ranking/calibration/) or run `python calibrate.py` to reproduce the study. The [follow-up](calibration/followup.csv) updates during each ranking refresh. This experiment leaves scores and evidence grades unchanged.

**Publishing.** GitHub Pages serves the root of `main`. The static entry point opens the latest published season. Use the club history link for a bookmark across seasons. The [GitHub table](RANKINGS.md) is always readable without Pages. To publish a refresh, carry forward the weekly copy of `ranking_history.csv` with the updated ledger, metadata, reports and dashboards. Review the changes, run the tests, then commit and push the updated files. The automated family refresh only changes files under `family/`.

**Method.** Standardize each component across all 134 teams before combining 25% schedule-adjusted points, 50% capped Massey and 25% Bradley–Terry. Every verified result has equal weight. The internal schedule adjustment remains 0.45. Keep the five-goal cap, home edges of 0.35 goals and 30 Elo equivalent, and zero venue adjustment at Fest. See [the method and validation plan](docs/LEAD.md).

**Elo comparison.** Open [elo.html](elo.html) for chronological updates. For compatibility, national.csv and history.csv remain the Elo team and game exports.

Python 3.10+ with NumPy. From the extracted directory run:

    python -m pip install -r requirements.txt
    python rank.py
    python rank.py --refresh
    python elo.py --as-of 2026-12-06

After installation, `--prepare` and `--refresh` need internet. Refresh reads the selected LeagueTables Homegrown pages and the MLS NEXT Tracker Homegrown Showcase feed when configured. It checks standings and appends unseen results. The included ledger records dates, scores, IDs and source URLs. Retain snapshots when updating. Corrections and missing IDs require manual review. Replaying an earlier date uses the latest known scores for games played through that date. Snapshots preserve previously published versions.

**Elo benchmark** uses the original Elo rules. Start at 1500, replay chronologically, add 60 to home expectancy only, none at neutral Fest. For home minus away rating D including any bonus, E = 1/(1+10^(-D/400)). Add K × G × (actual − E) to home and subtract from away. Actual is 1, 0.5 or 0, ignoring shootouts. K is 30 league, 40 cross-conference Fest. G is 1 for margins 0–1, 1.5 for 2, then (11+margin)/8. Rank by unrounded rating. Positive move counts positions gained vs seven days before the latest match date, including other teams' movement.

**Elo schedule** is the average final Elo of opponents, recalculated separately for each team after removing all games involving that team. Each meeting has equal weight. Higher is tougher. This helps avoid depressing an opponent's rating by beating them and then being assigned a weaker schedule. Schedule Elo is descriptive only. Schedule ranks use the displayed tenth and alphabetical ties.

**Cross-checks** use the same verified ledger. Massey minimizes squared goal-margin errors with zero mean per connected component. The Bayesian rank orders estimated attack plus defensive strength from a regularized Poisson fit with venue and event terms, independent normal team effects of SD 0.5 and a Laplace approximation. League PPG uses GD/game then alphabetical order. League-only Elo excludes every Fest game. Neither secondary rank adds points to Elo. The omission range recomputes all teams after dropping one selected team's game at a time. It measures single-game leverage, not statistical confidence.

**Coverage** includes 736 league and 145 cross-conference Fest games in the Dec 14, 00:53 UTC snapshot. See results.excluded.csv for six future-dated league scores and all omitted showcase fixtures. The feed was incomplete and tournament participation uneven. Elo is sensitive to games played, order and event weight. Limited cross-region play can make exact national positions unreliable. Treat nearby ranks as provisional.

## Project notes and license

See [project context](docs/PROJECT.md) for design decisions, earlier experiments and the most important limitations. The [home advantage study](study/REPORT.md) compares the published method with two other Elo variants.

The original code and documentation are available under the [MIT License](LICENSE). Match data retains its source attribution. The MIT license does not grant rights to third-party data or marks. This is an independent project.

## Season-wide composite

Open [composite.html](composite.html) locally for the sortable comparison, with [national ranks](composite.csv), [sensitivity checks](composite_checks.csv) and [original blend study](docs/COMPOSITE.md). Running `python rank.py` rebuilds both tables. Use `python composite.py` to regenerate just the composite, or `python -m unittest` to check the calculations.

## Fest coverage

See the [Fest audit](docs/FEST.md) and [all 134 teams](fest_audit.csv). Filter the composite dashboard by direct results and see the effect of removing a team's Fest games or its league opponents' Fest games. The 0.675 schedule adjustment runs alongside the baseline of 0.45. These diagnostics do not award points for participation. Run `python fest_audit.py` to refresh just the audit.

## External rankings

The [December 13 benchmark](benchmark/README.md) compares the national composite and Elo with MLS NEXT Tracker, National Youth Soccer Rankings, MyLeagueRankings and Ollie Sports. Open [the offline comparison](benchmark/index.html) locally or run `python benchmark.py` to reproduce it from the saved observations. The benchmark is pinned to the 880-game ledger. External rankings do not affect team scores.

## Short schedules

The [sample-size study](sample_size/README.md) checks how much national ranks move when a team has just 5–12 results. Use the [interactive comparison](sample_size/index.html) locally. Run `python sample_size.py` for the December 13 snapshot or `python sample_size.py --current` for a separate report on the latest ledger. Experimental adjustments leave published rankings unchanged.

## Same-game comparison

The [controlled experiment](same_games/README.md) uses the same 880 games to compare the composite, approximations of MyLeagueRankings’ national and division methods, and an experimental 25/50/25 blend. Open [the dashboard](same_games/index.html) locally or rerun `python same_games.py`. That experiment led to featuring 25/50/25. The historical study still uses 45/30/25 as its reference.
