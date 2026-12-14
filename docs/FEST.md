# How much do Fest games change national team ranks?

> Historical study. The [live ranking](LEAD.md) now features 25/50/25. References to the original composite in this study use 45/30/25.

**Keep the ranking formula unchanged and show the evidence alongside it.** The first two teams have compelling league records. Both lack a direct cross-conference comparison in this dataset. Neither a penalty for missing games nor a bonus for appearing at Fest is justified by this audit.

## Evidence through December 13, 2026

The [verified results](../results.csv) include 736 league and 144 cross-conference Fest games. The [source log](../sources.json) records the 22:20 UTC Tracker feed and 22:27 retrieval. Five newly scored eligible matches extended the earlier 875-game snapshot. The [exclusion log](../results.excluded.csv) includes three still-unscored cross-conference pairings of roster teams. Only scored U13 Homegrown Showcase matches between roster teams in different conferences qualify. Zero means no eligible score here. It does not establish absence from the event.

Of 134 teams, 82 have at least one direct Fest result. All 52 others played at least two distinct league opponents who had Fest results. Those indirect comparisons can help evaluate opponent quality. They cannot tell us how a team itself would have fared.

| Composite rank | Team | League W–D–L | League opponents with Fest results | Those opponents' Fest W–D–L | Rank if we remove those Fest games |
|---:|---|---:|---:|---:|---:|
| 1 | New York City FC | 13–0–0 | 4 of 11 | 6–4–4 | 1 |
| 2 | Atlanta United | 13–0–0 | 5 of 11 | 8–6–6 | 2 |
| 3 | Red Bull New York | 12–0–1 | 6 of 13 | 7–4–9 | 5 |
| 4 | Orlando City SC | 7–1–0 | 2 of 6 | 6–0–2 | 5 |

NYCFC and Atlanta also rank first and second when removing every Fest game. The order of third and fourth flips when the schedule coefficient rises from 0.45 to 0.675. Orlando has only eight league matches against six distinct opponents. Its eight indirect Fest games all come through just two teams. Treat the exact order cautiously. A stable ranking under game removal cannot rule out shared bias in a schedule.

## Hide each team's own Fest results

Each row of [fest_audit.csv](../fest_audit.csv) is a separate full refit. Compare the original rank with the rank when only that team's Fest matches are omitted for both sides. A positive places_gained means including those games helped. League only removes Fest for everyone.

| Team | League only | Without own Fest games | Full composite | Places gained from own games |
|---|---:|---:|---:|---:|
| Total Futbol Academy | 3 | 5 | 5 | 0 |
| The Football Academy | 10 | 11 | 6 | +5 |
| Silicon Valley Soccer Academy | 15 | 20 | 11 | +9 |
| SC Wave | 11 | 14 | 20 | −6 |
| One FC | 51 | 42 | 52 | −10 |

SVSA's four wins are recorded under Tracker IDs 6158501, 6157469, 6158567 and 6180348. Other teams' Fest games alone move SVSA from 15th to 20th. Including its own games then lifts it to 11th. This is a comparison of subsets and does not describe chronological movement.

- Of the 82 teams with direct evidence, 36 rose, 37 fell and nine stayed put. Median absolute movement was five places. Twenty moved ten or more. Average signed movement was a loss of 1.37 places.
- Among the ten highest league-only teams, the same ten remain in the full top ten. Five had direct results. Of those five, two gained places from their own matches, three were unchanged and none fell. That is a small comparison group for the leaders.
- Removing each team's Fest games changed its rank by 6.29 places on average in absolute terms. Removing an equal number of its randomly sampled league games changed its rank by 6.52 places on average. The latter uses 50 draws per team without replacement within a draw, seed 20261213 plus zero-based alphabetical index, then equal team weights. The control holds the number of omitted games fixed. Venue, opponent selection and tournament format still differ.
- Participation is selective, teams share matches, and the full composite is itself an estimate. These comparisons measure sensitivity. They cannot identify a causal participation penalty or prove the true national order. Revisit the leaders when more verified cross-conference results become available.

## Reproduce

Run `python rank.py` to regenerate the dashboard, rankings and audit, or `python fest_audit.py` for the audit CSV alone. Filter the offline [dashboard](../composite.html) by direct Fest coverage and select a team. Rivals are distinct league opponents. Each indirect Fest match counts once. The opponents' omission test keeps the team's own games. Longer chains through other teams remain. The 0.675 schedule column is a sensitivity test within the 45% points component. The baseline coefficient remains 0.45.

Sources include [Tracker U13 Fest](https://mlsnexttracker.com/api/fest?age=U13) and the LeagueTables [Northeast](https://leaguetables.soccer/mls-next-homegrown-division/u13/northeast), [Southeast](https://leaguetables.soccer/mls-next-homegrown-division/u13/southeast) and [Florida](https://leaguetables.soccer/mls-next-homegrown-division/u13/florida) pages for the four leaders. Each included game has its own source URL and match ID in the ledger.
