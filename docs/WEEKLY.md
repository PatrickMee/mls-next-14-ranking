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

## Delivery and recovery

The Thursday workspace task prepares a private report and ZIP. It does not automatically push future refreshes. For a release, review the complete family directory together and publish it on main. GitHub Pages serves /family/ independently of the original root and /preview/ pages. Compare the served HTML hash with the latest audit row. Keep the prior Git commit for rollback. The self-contained family/index.html also opens offline.

For browser testing, install Playwright separately and run the following with Chromium available.

    CHROMIUM=/usr/bin/chromium python check_family_ui.py family/index.html

The browser check exercises the December launch data. Update the expected teams and counts when checking a later release. The earlier rank.py workflow remains available for separate historical diagnostics. Its field and ledger differ from the family dashboard.

## Season boundary

The live adapter covers the reviewed 2026–27 competition IDs only. It stops outside the season or if registrations change. Follow the [cohort guide](COHORT.md) to confirm the next roster. Reconcile competition ages, effective dates, squad IDs, division and playing-up evidence again, including any return to the natural age. Set up new season feeds, a fresh ledger and a separate history before enabling that season. Preserve club and cohort IDs. Reset every game count to zero. Never infer a playing-up relationship from last season. The current full-season omission check requires at least two games per team, so a new season needs a separate early-season check before launch.
