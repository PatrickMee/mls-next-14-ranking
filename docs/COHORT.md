# Following the 2014 cohort from U13 in 2026–27

Open [SVSA’s club history](https://patrickmee.github.io/mls-next-14-ranking/cohort.html#cohort=svsa-2014) or select **View 2014 cohort across seasons** on any team's ranking page. The link follows a club’s 2014 cohort even if the team’s public name changes. The project follows club entries at successive ages. It cannot establish how many of the same players stayed with a club.

[cohort.json](../cohort.json) pairs U13 in 2026–27 with U14 in 2027–28, U15 in 2028–29, U16 in 2029–30 and U17 in 2030–31. These are planned divisions. Verify the competition structure each summer, especially before adding an older or combined age group. Earlier U13 calibration data belongs to a different cohort.

## Club, cohort and team identities

| Key | Example | Scope |
| --- | --- | --- |
| `club_id` | `svsa` | Organization, including a reviewed rename |
| `cohort_id` | `svsa-2014` | One club and birth-year designation across seasons |
| `team_id` | `svsa-2014-2026-27` | One entry in a season, currently U13 |

Use the cohort ID to follow a club across seasons and the team ID to join records within a season. A returning SVSA in 2027–28 would have the same cohort ID and a new team ID, `svsa-2014-2027-28`. A merger gets a new club ID and cohort ID. Team names, conference assignments and age labels can change without changing the keys. Use the columns directly because club IDs can contain hyphens.

The project uses 2014 as a common generation label for this field. It makes no claim about individual birth dates or the official eligibility window. The `birth_year` in `cohort.json` belongs to the series. Only add optional `eligibility_start` and `eligibility_end` dates to a season after verifying its rules. Both use YYYY-MM-DD. Unknown dates stay blank in the season export. Each run covers one generation with one team per club per season.

The reviewed roster supplies the club ID. The builder derives the other IDs and checks them against published history. The [season table](../cohort_seasons.csv), [combined history](../cohort_history.csv), composite and Elo exports carry all three keys. The Elo game log also gives the opponent’s `opponent_team_id`. The original source ledger and within-season snapshot file remain unchanged. To match the source ledger, use the season's `history.csv` and its `match_id`.

Share a [cohort](https://patrickmee.github.io/mls-next-14-ranking/cohort.html#cohort=svsa-2014) or [seasonal team](https://patrickmee.github.io/mls-next-14-ranking/rankings.html#team_id=svsa-2014-2026-27) directly. Previous links with `#club=` or `#team=` remain supported. The national table accepts club, cohort and team IDs in its search box.

## Reading the chart

Every season starts fresh. The national 25/50/25 composite uses that year's results only, and Elo starts every team at 1500. No points, starting rank, confidence grade or home advantage estimate are learned from the previous year's finish. The U13 calibration study remains specific to U13.

Use the arrows to read each date, rank, field size and games played. Hollow points reconstruct earlier Sundays from the first available ledger. Filled points show saved rankings on the retrieval date in UTC. Multiple updates on one date appear as one point on the chart, with all observations retained in [cohort_history.csv](../cohort_history.csv). Each row of [cohort_seasons.csv](../cohort_seasons.csv) gives a club's latest saved standing for one season. The “through” date is the latest match date in that national dataset.

Gaps separate seasons. A change in rank can reflect a change in opponents, the number of teams or cross-region coverage. A missing club has no entry for that season. Planned seasons have no published rankings. A merged club starts its own history.

## Starting a new season

The refresh command selects the age by date using a July 1 through June 30 window. The feed must independently identify the correct season, age, Homegrown division and conference. A U14 page still labeled 2026–27 cannot populate the 2027–28 season.

1. Once the new season appears on LeagueTables, run `python rank.py --season 2027-28 --prepare`. The command discovers teams from the age group's conference pages and writes `seasons/2027-28/clubs.proposed.csv`. It refuses to overwrite an existing roster or proposal.
2. Review the proposal against the source. Keep the feed's team and conference names exactly as listed. Only unambiguous exact names receive a suggested ID. Check those suggestions too. The table below describes the allowed decisions.
3. Save the reviewed file as `seasons/2027-28/clubs.csv`. Keep one row per team with a unique ID. IDs use lowercase letters, numbers and hyphens. Resolve every review flag before importing.
4. Run `python rank.py --season 2027-28 --refresh`. The ledger can collect results before rankings are available. Publication waits for each approved team to have at least two verified matches including a league match, so the omission checks and league PPG can run.
5. Run `python -m unittest` and review the changes. Publish the new season's folder, the root cohort files and `index.html` together. The root entry opens the latest published season. Existing season links stay valid.

| continuity | Club ID | Additional fields |
| --- | --- | --- |
| returning | Reuse the ID with its existing name | Check club identity even if the conference changed |
| rename | Reuse the previous ID | Provide an HTTPS evidence URL in `evidence` |
| new | Choose an unused ID | Use this for a distinct entry even if a historical club shared the name |
| merger | Choose an unused ID | Enter at least two previous IDs separated by `|` in `predecessors` and an HTTPS evidence URL |

The operator verifies the identity evidence. The code checks the mappings and URL format. It stops on changed membership, duplicate names, conflicting source scores or a reassignment of published history. Investigate errors before continuing. If a club sits out a season, leave it out of that year's roster.

Future seasons start with league games only. Enable Fest only after verifying the correct Homegrown bracket and event time zone. Add a `fest` object with the Tracker bracket nickname in `bracket` and the IANA time zone in `zone` to that season in `cohort.json`. Check the source schema before importing. The importer requires the event year to match the season's start year and checks the age. It accepts only scored neutral cross-conference games between eligible teams. National comparisons remain especially uncertain with few links between schedules.

## Rebuilding and saving

- `python rank.py --refresh` fetches the date-selected season. It stops for review if the roster is missing.
- `python rank.py` rebuilds the most recent published season offline. Use `python rank.py --season 2026-27` to rebuild the original season.
- `python cohort.py` rebuilds the combined chart and exports from saved season tables and histories. It rejects a change to existing history.
- Each season keeps its own results, source metadata, rankings, history, Elo comparison and snapshots. The first season keeps its original files at the project root for compatibility. Later seasons use `seasons/YYYY-YY/`. Every roster lives under `seasons/`, including the [first roster](../seasons/2026-27/clubs.csv).
- The weekly workspace and GitHub Pages are separate. Preserve the season ledgers, metadata and all ranking histories when transferring updates. Commit and push reviewed changes to publish. Local snapshots are ignored by Git and need a separate backup if you want them.
