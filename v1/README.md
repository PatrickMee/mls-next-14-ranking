# 2014 Homegrown • Version 1.0 review

**Release note.** This research build records the December 2026 U13 comparison. The [family dashboard](../family/index.html) adopted the candidate with the eight-game display rule. The tables below retain full-field research positions. See the [execution plan](../docs/V1-PLAN.md), [national comparison](comparison.csv) and [source manifest](input/sources.json).

## Decision

Count the nine verified same-conference games and the four San Jose games. Flag San Jose as provisional, report its very low confidence, and keep the U14 results out. Show the 135-team ranking and the position within the original field during review. Keep Real Salt Lake B separate and on hold pending a division eligibility decision. Keep Academy and crossover results in the audit only. These changes improve verified coverage. They do not establish that the ranking is more accurate.

| Team | Published | Add nine | Add San Jose too | Also add RSL B | Candidate Elo rank | Candidate confidence |
|---|---:|---:|---:|---:|---:|---|
| Silicon Valley Soccer Academy | 12 | 12 | 12 | 12 | 9 | Higher |
| LA Galaxy | 13 | 13 | 17 | 17 | 15 | Moderate |
| San Jose Earthquakes | — | — | 3 | 3 | 12 | Very low |
| Real Salt Lake | 10 | 10 | 13 | 13 | 11 | Moderate |
| Sporting City | 45 | 44 | 58 | 58 | 62 | Low |
| City SC - San Diego | 35 | 27 | 28 | 28 | 26 | Moderate |
| SoCal Reds FC | 41 | 46 | 48 | 47 | 47 | Low |
| Modesto Ajax United | 114 | 108 | 109 | 110 | 107 | Moderate |

The candidate has 894 games, including 158 Fest results. Nine original teams rise, 99 fall and 26 stay put. Of the 99 falling teams, 71 move down exactly one spot while retaining their order among the original teams. Remove San Jose from the display after fitting and 61 of the original 134 positions change. In this comparison SVSA is 11th and LA Galaxy 16th. This calculation retains all of San Jose’s impact on the fitted scores.

### Interpreting the changes

- **SVSA** finishes 12th in all six eligibility scenarios. Its Elo rating stays 1670.54 while its Elo rank improves from 11th to 9th. Its middle 80% reweighting range goes from 9–25 to 9–26. The four individual San Jose omissions put SVSA at 12–13. Exact places are uncertain.
- **Galaxy** now has four Fest results. The [1–3 loss](fest.csv) to San Jose is event 6163949. Omit just that game from the candidate and Galaxy ranks 14th. The remaining difference from 13th reflects other changes, including the larger field.
- **San Jose** won four games with 21 goals for and one against. Those results produce a first-place adjusted points component, third-place margin component and 11th-place win/draw/loss component. Its rank ranges from 3 to 8 when omitting one game, with 2–11 in the middle 80% of game-weight trials. Neither check accounts for the uncertainty of an entire unobserved league season.
- **Biggest moves.** Sporting City slides 13 places after a 0–7 loss to San Jose enters the ledger. Removing that game alone returns it to 45th. City SC - San Diego rises seven and SoCal Reds drop seven after the 4–2 meeting is included. Modesto climbs five after beating San Francisco Glens 1–0. See [game IDs and scores](fest.csv) and [omission tests](sj_omissions.csv).
- **Real Salt Lake B.** Squad 47327 is tagged U13B, separate from the first team's 6513. The Fest mirror labels it Homegrown but no regular-season U13 registration matched its IDs. Two games against Homegrown clubs are held. Its other two are crossovers. Adding the two held games yields 109th of 136 with very low confidence. Original teams move at most three further places. Albion SC Los Angeles goes from 76 to 73 and Michigan Wolves from 121 to 120. No scores are attributed to the first team.

### Confidence and methods

The original algorithm reproduced all 134 ranks, rounded composite scores, sensitivity bands, omission limits, grades, Elo ranks and rounded Elo ratings. The primary model still standardizes 25% schedule-adjusted points, 50% capped Massey and 25% Bradley–Terry. All counted games have equal weight. The five-goal cap, 0.45 schedule adjustment and existing home corrections are unchanged. Standardization includes every fitted team in that scenario. Elo independently processes matches chronologically with 1500 starts, +60 for home expectancy, K=30 within conference and 40 across conferences, and the original margin multiplier. Fest is neutral and shootouts are ignored. The Elo-only region proxies for San Jose and RSL B are the club's U14 Northwest and first-team Frontier regions, respectively. Neither is asserted to be a U13 league assignment for the guest.

Confidence retains the existing four minimum thresholds. Same-region games count toward games and distinct opponents. They do not add outside conferences. A guest facing registered clubs receives credit for their known regions. Registered teams receive no unverified regional coverage from guests. Indirect coverage counts league rivals with verified outside links. The grade rules and 1,000-trial reweighting are unchanged. For the original 134 teams, seven grades rise and eight fall. A second 1,000-trial check pairs each common game's weights across the two fields with seed 2014. Only eight of those 15 transitions reproduce both endpoint grades. Changes close to thresholds are sensitive to random weights. Neither the grades nor these checks are precise probabilities.

## Identity and coverage audit

- [Competition entries](entries.csv) include 134 U13 league teams, 208 Showcase entries and one San Jose U14 assignment. Each entry links a seasonal ID to a competition, age, division, official organization and squad. The effective dates bound this season or event for analysis. They are not verified roster transfer dates. The cohort year and natural age are administrative labels on ordinary U13 entries. They do not establish every player's age.
- [San Jose’s statement](https://www.sjearthquakes.com/news/quakes-academy-to-send-all-five-teams-to-mls-next-fest) documents the playing-up arrangement. The registry links U13 Fest 6014 to U14 league 6015 under organization 780 for this season. This is a club-level inference, with no player verification. Entry records expire. Do not carry forward the higher competition age automatically. Other playing-up clubs cannot be inferred from a squad number alone.
- The existing club IDs are retained. External clubs use organization-based identifiers. Academy and B seasonal teams have suffixes to avoid collisions. Academy data is limited to Showcase context and division checks. Of the 208 Showcase squads, 204 match league registrations or fixtures via organization and squad IDs. Four have explicit exceptions, including the two guests, Dynamos SC and S1 Alliance. [Golden State](entries.csv) has two separate entries, 6165 and 9529. Match 6158332 pairs Burlingame 8544 with 6165.
- [Showcase audit](fest.csv) deduplicates 464 bracket listings to 416 official events. Both views list 48 identical fixtures. The Homegrown view has 203 fixtures, including 145 existing results, nine same-conference games, four San Jose games, two B-squad games, 28 crossovers, 13 Academy-only games and two pending scores. The other 213 fixtures comprise 196 scored Academy games and 17 unscored fixtures. The separate Academy Cup is outside scope. A formerly pending crossover, event 6158576, now has a score and remains excluded. Feed tags for the two RSL B crossovers remain provisional.
- The [candidate ledger](candidate.csv) preserves the original 881 rows byte for byte and appends 13 games. The [match crosswalk](match_links.csv) maps all 896 studied fixtures, including two held games, to official identifiers. Its league join uses the official game key and its Fest join uses event ID. Original and official scores, kickoff times and team identities agree. Prior exclusions including six disputed future-dated league scores remain in [the frozen baseline](input/base/results.excluded.csv).
- The [official Fest page](https://www.mlssoccer.com/mlsnext/tournaments/fest/schedule-and-standings) provides MLS Assist event and standings data. [Homegrown](https://www.mlssoccer.com/mlsnext/schedule/homegrown-division/index) and [Academy](https://www.mlssoccer.com/mlsnext/schedule/academy_division/index) supply league evidence. MLS NEXT Tracker and LeagueTables are mirrors that can share underlying data. No Taka scores were used. The source manifest records raw file hashes and provider timestamps. Match dates through December 13 are held fixed for this experiment.

## Reproduce offline

At the repository root, install requirements.txt, run `python run_review.py`, then `python -m unittest -q`. The review runs independently of the publication pipeline. Tested with Python 3.12.14 and NumPy 2.3.5. The runner rebuilds tables in v1, checks their SHA-256 hashes and verifies that protected public outputs stay unchanged. In case of numerical differences across environments, compare outputs before updating any reference hashes.

The [input tables](input/) contain only team registrations and match fields from the public feeds. Academy registrations are limited to Showcase participants. The original exports are frozen under input/base. To separately re-extract in a scratch checkout, use `python freeze_review.py FOLDER ARTICLE` with the four archived filenames in [the manifest](input/sources.json) and the San Jose announcement HTML. A later live feed may change. The normal offline replay needs neither the original downloads nor network access.

[Scenarios](scenarios.csv) and [team comparisons](comparison.csv) use positive changes for gains. Control is the published field. Same adds nine intra-conference games. Candidate adds San Jose to same. Expanded adds RSL B to candidate. SJ only adds four games to control. B only adds two to same. The latter two are point checks without confidence runs. Each `*_ranks.csv` contains its own field. [Grade check](grade_check.csv) reports the independent paired simulation. All source rights remain with the respective providers.
