# National U13 Homegrown team rankings • 2026–27

Open rankings.html offline. Select a team and expand its results to review source links, rating changes and the effect of omitting each match. national.csv contains one row per team, history.csv one per team per match. This version focuses on completed games.

Python 3.10+ with NumPy. From the extracted directory run:

    python -m pip install -r requirements.txt
    python rank.py
    python rank.py --refresh
    python elo.py --as-of 2026-12-06

Only --refresh needs internet after installation. It reads the season-specific LeagueTables U13 Homegrown pages and MLS NEXT Tracker Homegrown Showcase feed, checks standings, and appends unseen results. The included ledger records dates, scores, IDs and source URLs. Retain snapshots when updating. Corrections and missing IDs require manual review. The weekly chat task updates a separate workspace copy. Replaying an earlier date uses the latest known scores for games played through that date. Snapshots preserve previously published versions.

**Primary ranking** uses the original Elo rules. Start at 1500, replay chronologically, add 60 to home expectancy only, none at neutral Fest. For home minus away rating D including any bonus, E = 1/(1+10^(-D/400)). Add K × G × (actual − E) to home and subtract from away. Actual is 1, 0.5 or 0, ignoring shootouts. K is 30 league, 40 cross-conference Fest. G is 1 for margins 0–1, 1.5 for 2, then (11+margin)/8. Rank by unrounded rating. Positive move counts positions gained vs seven days before the latest match date, including other teams' movement.

**Schedule** is the average final Elo of opponents, recalculated separately for each team after removing all games involving that team. Each meeting has equal weight. Higher is tougher. This helps avoid depressing an opponent's rating by beating them and then being assigned a weaker schedule. Schedule Elo is descriptive only. Schedule ranks use the displayed tenth and alphabetical ties.

**Cross-checks** use the same verified ledger. Massey minimizes squared goal-margin errors with zero mean per connected component. The Bayesian rank orders estimated attack plus defensive strength from a regularized Poisson fit with venue and event terms, independent normal team effects of SD 0.5 and a Laplace approximation. League PPG uses GD/game then alphabetical order. League-only Elo excludes every Fest game. Neither secondary rank adds points to Elo. The omission range recomputes all teams after dropping one selected team's game at a time. It measures single-game leverage, not statistical confidence.

**Coverage** includes 736 league and 144 cross-conference Fest games in the Dec 13, 22:27 UTC snapshot. See results.excluded.csv for six future-dated league scores and all omitted showcase fixtures. The feed was incomplete and tournament participation uneven. Elo is sensitive to games played, order and event weight. Limited cross-region play can make exact national positions unreliable. Treat nearby ranks as provisional.

## Project notes and license

See [project context](docs/PROJECT.md) for design decisions, earlier experiments and the most important limitations. The [home advantage study](study/REPORT.md) compares the published method with two other Elo variants.

The original code and documentation are available under the [MIT License](LICENSE). Match data retains its source attribution. The MIT license does not grant rights to third-party data or marks. This is an independent project.

## Season-wide composite

Open [composite.html](composite.html) locally for the sortable comparison, with [national ranks](composite.csv), [sensitivity checks](composite_checks.csv) and [methodology and findings](docs/COMPOSITE.md). Running `python rank.py` rebuilds both tables. Use `python composite.py` to regenerate just the composite, or `python -m unittest` to check the calculations.

## Fest coverage

See the [Fest audit](docs/FEST.md) and [all 134 teams](fest_audit.csv). Filter the composite dashboard by direct results and see the effect of removing a team's Fest games or its league opponents' Fest games. The 0.675 schedule adjustment runs alongside the baseline of 0.45. These diagnostics do not award points for participation. Run `python fest_audit.py` to refresh just the audit.

## External rankings

The [December 13 benchmark](benchmark/README.md) compares the national composite and Elo with MLS NEXT Tracker, National Youth Soccer Rankings, MyLeagueRankings and Ollie Sports. Open [the offline comparison](benchmark/index.html) locally or run `python benchmark.py` to reproduce it from the saved observations. The benchmark is pinned to the 880-game ledger. External rankings do not affect team scores.

## Short schedules

The [sample-size study](sample_size/README.md) checks how much national ranks move when a team has just 5–12 results. Use the [interactive comparison](sample_size/index.html) locally. Run `python sample_size.py` for the December 13 snapshot or `python sample_size.py --current` for a separate report on the latest ledger. Experimental adjustments leave published rankings unchanged.

## Same-game comparison

The [controlled experiment](same_games/README.md) uses the same 880 games to compare the composite, approximations of MyLeagueRankings’ national and division methods, and an experimental 25/50/25 blend. Open [the dashboard](same_games/index.html) locally or rerun `python same_games.py`. The live ranking formulas are unchanged.
