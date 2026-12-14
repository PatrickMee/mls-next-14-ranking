# External ranking benchmark · December 13, 2026

> Historical study. The [live ranking](../docs/LEAD.md) now features 25/50/25. References to the original composite in this study use 45/30/25.

**Keep the composite as the leading candidate and retain Elo as a separate check.** The composite tracks all four outside rankings more closely. The sites share many of the same results, and some cover much less of the season. Agreement alone cannot tell us which model gives the fairest national order.

Open [the interactive comparison](index.html) locally. Select a team pool, model and outside source. The table links to the original data. No outside scores or ranks enter either model.

## What the numbers say

Each row compares only the same teams, reranked from 1 within that group. Spearman correlation measures agreement in order. A value of 1 means identical order. The gap is the mean absolute difference in positions for the composite.

| Outside source | Matched | Composite | Elo | Gap | Shared top 20 |
|---|---:|---:|---:|---:|---:|
| [MLS NEXT Tracker](https://mlsnexttracker.com/rankings/homegrown/u13) | 134 | .965 | .940 | 7.46 | 16 |
| [National Youth Soccer Rankings](https://usysrankings.com/leagues/mls-next?age=u13) | 134 | .904 | .859 | 11.96 | 14 |
| [MyLeagueRankings](https://myleaguerankings.com/leagues/mls-next-homegrown-2026-27/) | 134 | .901 | .864 | 13.30 | 14 |
| [Ollie Sports](https://rankings.olliesports.com/rankings?age=13&gender=m&state=&limit=2000) | 71 | .843 | .829 | 8.79 | 15 |

A gap of nine places in a pool of 71 is proportionally larger than nine among 134. On the same 71 teams across all four sources, the composite still has higher correlation than Elo in each comparison. Ollie has the smallest difference, .843 versus .829. A team-by-team check is more informative than a claim of statistical superiority.

### Two teams in detail

| Within the same 134 teams | Composite | Elo | Tracker | National Youth | MyLeagueRankings |
|---|---:|---:|---:|---:|---:|
| Silicon Valley Soccer Academy | 11 | 11 | 23 | 12 | 12 |
| One FC | 52 | 57 | 63 | 40 | 43 |

- **SVSA** rises from 15th on league play alone to 11th with Fest. The [Fest audit](../docs/FEST.md) separates the effect of its four wins from changes elsewhere. The composite's middle 80% of game reweightings spans 7–23. The external agreement around 11–12 does not justify treating 11th as exact.
- **One FC** ranked 40th in our October replay, 51st with all league games and 52nd with Fest. Raising the schedule adjustment to 0.675 puts it 47th. Its opponents averaged 1.930 points per other game. The points component ranks it 64th, capped Massey 32nd and Bradley–Terry 49th. Its reweighting range is wide at 32–70.

| Within the same 71 teams | Composite | Elo | Tracker | National Youth | MyLeagueRankings | Ollie |
|---|---:|---:|---:|---:|---:|---:|
| SVSA | 8 | 8 | 12 | 8 | 8 | 10 |
| One FC | 28 | 30 | 31 | 25 | 24 | 13 |

The broader published numbers can look very different. [MyLeagueRankings SVSA](https://myleaguerankings.com/teams/2610040228134270000/) was #101 and [One FC](https://myleaguerankings.com/teams/2610040228124940000/) #228 out of 5,709. The [National Youth board](https://usysrankings.com/national?age=u13) showed [SVSA](https://usysrankings.com/teams/a27b831e-6828-44b4-9774-eff84ff3e862) #22 and [One FC](https://usysrankings.com/teams/edb59732-909c-48fc-8f7c-61fc98f73962) #86 across leagues. [Ollie SVSA](https://rankings.olliesports.com/team/3392326) was #25 and [One FC](https://rankings.olliesports.com/team/3392324) #37. Both MyLeagueRankings and National Youth displayed five and six games respectively for these two teams, versus nine each for Ollie and Tracker and 13 each in the full composite.

## Investigating the largest differences

All team results below come from the [source-linked ledger](../results.csv). Full, league-only and October positions are separate national refits. An omission changes other teams as well.

- **Tracker — Vardar Soccer Club.** Tracker #48, league-only composite #59, full composite #76. Its opponents averaged 1.237 other-game PPG, and Vardar lost all three included Fest games. Removing only Vardar's Fest games puts it #65. Tracker ignores those games. [League results](https://leaguetables.soccer/mls-next-homegrown-division/u13/mid-america) · [Fest feed](https://mlsnexttracker.com/api/fest?age=U13)
- **MyLeagueRankings — Los Angeles Football Club.** [Its profile](https://myleaguerankings.com/teams/2610040228101550000/) listed seven games and placed it 11th among our teams. Our [Southwest ledger](https://leaguetables.soccer/mls-next-homegrown-division/u13/southwest) adds one win and five losses after October 25. The composite goes from #53 in October to #75. The earlier 42-place gap remains. All 23 teams labeled as ranked on games against linked teams placed higher in MyLeagueRankings than in our October replay, by 25.5 places on average. The other 111 profiles were estimated from league level. This association warrants caution. It cannot isolate a causal effect of linked status.
- **National Youth — Austin FC.** [Its profile](https://usysrankings.com/teams/c69f050e-9458-4a20-92a1-c35ba3ddb41f) corresponds to #79 within MLS NEXT with four games. We place it #17 in October and #22 with six games. Its five wins and one loss came against just five distinct opponents, with the second-lowest other-game PPG in our field. At 0.675 it slips to #25. The difference persists and illustrates how a short, favorable schedule can leave our ranking uncertain. [Frontier results](https://leaguetables.soccer/mls-next-homegrown-division/u13/frontier)
- **National Youth — Michigan Jaguars.** The [outside table](https://usysrankings.com/leagues/mls-next?age=u13) ranks the team #18 with seven games. It was #27 in our October replay. Its next nine games produced one win, two draws and six losses. It falls to #74 with all games. Here coverage plausibly explains much of the gap.
- **Ollie — Houston Rangers and AC River.** Among the same 71 teams, [Houston](https://rankings.olliesports.com/team/136313) is #22 versus our #58, and [AC River](https://rankings.olliesports.com/team/3392400) is #33 versus #64. I checked each listed league date and score against the ledger. They matched for all nine and ten games respectively. Removing all Fest results brings our positions to #50 and #61. Neither event inclusion nor a mismatch in those league records explains the remaining gaps. Ollie's published table does not supply enough detail to attribute them to a specific formula.

## Model decisions

The October 25 replay uses 465 verified games. This exploratory date gave the most matching W–L–D records on National Youth among league match dates inspected. It is a coverage diagnostic selected after inspecting the data. It cannot recreate another provider's exact input or validate a formula. **108 of 134** National Youth records match at that date. **120 of 134** MyLeagueRankings records also match, including goals. Correlation rises from .904 to .946 for National Youth and .901 to .916 for MyLeagueRankings.

Changing the composite home allowance from +30 to either 0 or +60 changes correlation by less than .002 with every source. Doubling Fest weight reduces agreement across all four, which is unsurprising given the different event coverage. Increasing the internal schedule coefficient to 0.675 changes correlations by less than .005. Keep the existing +30 composite home allowance, 0.45 coefficient and equal game weights for now. Retain the original Elo +60 home benchmark. The strongest reason for further review is teams with few games against relatively weak opponents. Compare them again once they face a wider range of opponents.

## Reproduce the snapshot

From the project root run `python benchmark.py` and `python -m unittest`. The script checks a SHA-256 digest of the first 880 ledger rows before sorting by kickoff. Later appends leave this snapshot unchanged. It rebuilds [summary.csv](summary.csv), [comparisons.csv](comparisons.csv) and the offline HTML using [observations.csv](observations.csv). No web request is needed. The observations are a dated, curated input. Live sites and links may change.

- **Tracker** uses the [national ranking feed](https://mlsnexttracker.com/api/rankings?ranking=homegrown&age=U13). All 134 team names, W–L–D and goals match the verified league ledger. Its stated ordering uses PPG, goal difference per game, goals per game and games played.
- **USYS** is the short label for the independent National Youth Soccer Rankings site at usysrankings.com. The league table was updated December 12. Matched normalized team names after removing the MLS NEXT suffix. Record checks use W–L–D only. The optional all_leagues field uses the national top 500 linked by team ID, with two missing ranks left blank.
- **MyLeagueRankings** uses individual national profiles from the eight Homegrown U13 flight lists. Each profile URL is recorded. Its [national method](https://myleaguerankings.com/rankings/how-it-works/) uses league strength and capped margins. Its separate flight blend inspired our composite. We never combine flight ranks to obtain national order.
- **Ollie** uses the December 13 national boys U13 top 2,000. Required a unique matching name containing the normalized club name plus exact league W–L–D and goals for and against. Excluded ambiguous labels including pre-MLS, U12, B15 Academy and North Star FC. The remaining 71 are a conservative sample. Excluded teams may be present elsewhere or have other games. Their ranks are never imputed.
- **Files.** In observations, rank is the displayed source order. same_ledger_record compares with league-only results and same_oct25_record uses local kickoff dates. Source GP is a displayed record count and may differ from games used by a proprietary calculation. In comparisons, matched uses every matched team per source and common uses the same 71 throughout. Published retains the raw rank, external is reranked within the pool, and places_higher equals external minus composite. Positions use average ranks for ties. No source had tied published positions among the matched records. All calculations use complete model refits before restricting to the comparison pool.
