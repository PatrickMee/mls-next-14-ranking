# Family dashboard operations

[National rankings](https://patrickmee.github.io/mls-next-14-ranking/family/) · [Standings](../family/standings.csv) · [Saved history](../family/history.csv) · [Audit log](../family/updates.jsonl)

The 2026–27 U13 release tracks the 2014 cohort. The first snapshot contains 736 league and 158 Fest games. The 25/50/25 formula fits every team with a qualifying result. Only teams with at least eight counted games get a number. The first release has 132 ranked and three provisional teams. Weekly replay and saved snapshots appear separately on History.

## Refresh

Use Linux, Python 3.12 and the root requirements. Keep the entire family directory from the latest successful run. Run from the repository root.

    python weekly.py
    OPENBLAS_NUM_THREADS=1 python weekly.py --refresh
    OPENBLAS_NUM_THREADS=1 python -m unittest -q

The first command checks the saved hashes offline. The second retrieves current LeagueTables and MLS NEXT Tracker results, matches them to official MLS Assist events and verifies the division, season, organizations, squads, dates, totals and scores. The program stages the dashboard and CSVs before installation. It locks the output directory against other writers and rolls back file replacement errors. Back up the directory before refreshing. If interrupted, check hashes and restore the entire last good directory from backup if needed.

- [Results](../family/results.csv) retain receipt order. New rows append, including late reports. [Links](../family/match_links.csv) map each result to its source event. The [Showcase audit](../family/fest.csv) includes excluded and pending fixtures.
- Each successful refresh saves all teams with eligibility, rank, field size, counts and evidence grade, even if no games changed. The UTC save time and latest match date are distinct. Audit rows include hashes, new IDs, late reports and changes to Academy-only scores.
- A missing or revised counted match, division change, duplicate, incomplete schedule or conflicting score blocks the update. Check the official event against the mirror and the prior snapshot. Preserve the old ledger and log. Reconcile verified corrections as a reviewed new baseline before resuming. Never fill missing scores. Six disputed future-dated league entries remain held until reconciled.
- The supplementary league-only column reranks the currently eligible teams represented in league play. The Fest comparison holds the eligible field constant. Sensitivity ranges describe variation under different game weights. They do not establish true national strength.

## Dashboard design updates

Edit the shared HTML, CSS or JavaScript in `preview/v1/`. To rebuild the family dashboard offline from its last verified data, run the following from the repository root.

    python weekly.py --render

This checks the saved hashes and reuses the embedded snapshot. If the page changes, commit `family/index.html` and the appended `kind: layout` event in `family/updates.jsonl` with the source changes. Layout events have no corresponding rows in the standings history. The [previous dashboard](https://patrickmee.github.io/mls-next-14-ranking/family/previous/) is a frozen copy with results through December 13, 2026.

## Delivery and recovery

[Refresh Homegrown rankings](https://github.com/PatrickMee/mls-next-14-ranking/actions/workflows/weekly.yml) runs on Thursdays at 4 p.m. Los Angeles time, with automatic daylight saving changes. GitHub may delay scheduled jobs. For an extra update, choose **Run workflow**, select **main** and confirm. Changes to the workflow file on main also trigger a run. A concurrency group prevents overlapping refreshes.

Each run checks the previous release, refreshes the feeds, runs the Python suite and verifies append-only prefixes. A failed validation stops before the commit. The workflow commits only the seven family outputs, requests a branch-based Pages build and compares the served HTML with the committed file. It uses the built-in GitHub token with contents and Pages write permissions. The original site and preview stay separate.

Check the Actions summary for result counts and SVSA's eligible rank. If publication fails after the commit, compare the Pages deployment and main branch before retrying. A publication failure can leave the site behind the ledger. Restore the previous good family directory through a reviewed revert if needed, preserving the old commits. The self-contained family/index.html opens offline.

Enable Actions failure notifications in GitHub's notification settings if desired. GitHub can disable schedules in public repositories after 60 days without repository activity. Check the workflow before each season and re-enable it if necessary. The current adapter stops at the season boundary. The original weekly chat report is retired.

For browser testing, install Playwright separately and run the following with Chromium available.

    CHROMIUM=/usr/bin/chromium python check_family_ui.py family/index.html

The browser check exercises the December launch data. Update the expected teams and counts when checking a later release. The earlier rank.py workflow remains available for separate historical diagnostics. Its field and ledger differ from the family dashboard.

## Season boundary

The live adapter covers the reviewed 2026–27 competition IDs only. It stops outside the season or if registrations change. Follow the [cohort guide](COHORT.md) to confirm the next roster. Reconcile competition ages, effective dates, squad IDs, division and playing-up evidence again, including any return to the natural age. Set up new season feeds, a fresh ledger and a separate history before enabling that season. Preserve club and cohort IDs. Reset every game count to zero. Never infer a playing-up relationship from last season. The current full-season omission check requires at least two games per team, so a new season needs a separate early-season check before launch.

## Eligibility follow-up

[Track U13 eligibility](https://github.com/PatrickMee/mls-next-14-ranking/actions/workflows/eligibility.yml) runs after a successful Homegrown refresh on main, on workflow updates and by manual dispatch from main. It reads the latest audited results and runs the 2026–27 study on the dedicated research branch. It cannot delay the dashboard refresh. A mismatch in the original ledger, season or model stops the study for review.

The [latest results and dated history](https://github.com/PatrickMee/mls-next-14-ranking/tree/research/eligibility-6bc/phase6/followup) track the 24 comparisons still open on December 13. A repeated ledger produces no additional commit. The [study plan](https://github.com/PatrickMee/mls-next-14-ranking/blob/research/eligibility-6bc/phase6/NEXT.md) explains the five-game follow-up. Retire or replace this workflow when the reviewed season changes.
