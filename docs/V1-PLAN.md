# Version 1.0 execution plan

**Goal.** Follow the 2014 Homegrown cohort with defensible, reproducible national rankings. Hold the existing leaderboard, snapshots, weekly job and preview steady until review. The baseline is commit b684619 with results through December 13, 2026.

**Release.** Phases 1–5 are implemented for the 2026–27 U13 season. The [family dashboard](https://patrickmee.github.io/mls-next-14-ranking/family/) uses the [reviewed ledger](../v1/README.md) and eight-game policy. The [shrinkage study](../phase3b/README.md) retained the existing formula. Its prospective check awaits new games. See [weekly operations](WEEKLY.md) for refresh, audit, recovery and season rollover.

## Approved ranking eligibility policy

A team earns a numbered national position after **eight qualifying games in the current season**. Apply the same rule to every team. Each verified, counted match between U13 Homegrown teams counts once, whether in league play or a tournament. No minimum number of tournaments is required. Excluded matches and older-age games do not count. Reset the count each season.

| Qualifying games | Status | Leaderboard |
| --- | --- | --- |
| 0 | Tracked | No number |
| 1–7 | Provisional | Searchable profile, no number |
| 8 or more | Ranked | Numbered automatically on the next refresh |

Include every qualifying result in both teams’ ratings from the first match. Fit the full field once, then number eligible teams consecutively in score order. Keep confidence grades separate from eligibility. Eight is an initial policy choice. Revisit it after comparing historical rank stability at different game counts.

**Phase 3 check.** Applying this rule to the [December 13 candidate](../v1/candidate_ranks.csv) leaves 132 ranked teams and three provisional teams. San Jose Earthquakes have four games, Austin FC six and Sacramento Republic FC seven. SVSA would display as #11 among eligible teams while retaining its calculated #12 position in the full 135-team analysis. The public site has not changed.

## Phase 1 — Identity and provenance

Keep club, cohort and seasonal IDs. Associate each competition entry with its division, season, competition age, applicable dates, official organisation and squad, and evidence. Treat the cohort year as a project label. Record a natural age and a playing-up relationship only with evidence. Separate simultaneous squads. Reconcile the active field and every counted match against official records. Deduplicate event IDs and stop on conflicts. Preserve the source ledger and past snapshots.

## Phase 2 — Fest coverage

Audit the union of U13 Showcase feeds. Include scored Homegrown games between registered teams, including those inside one conference. Count San Jose’s verified U13 Homegrown Fest matches under the same eligibility policy. Store Academy and crossover games for context, and retain pending fixtures. Keep the separate B squad under review. No older-age results enter the U13 calculation. Check every inclusion against a score and every omission against an explicit reason.

## Phase 3 — Comparison and approval gate

Reproduce the published 25/50/25 composite, confidence grades and independent Elo replay. Hold the original games fixed, then test same-conference Fest games, San Jose, and RSL B separately. Compare national movement, SVSA, LA Galaxy, provisional ranks, changes within the original field, evidence grades and sensitivity. Check a clean offline rebuild. Review whether to publish the candidate, and whether to continue holding RSL B. No replacement of historical ranks.

## Phase 3B — Small-sample and Bayesian shrinkage validation

**Question.** Does pulling estimates based on few games toward the field average improve the credibility of early rankings and limit the influence of provisional teams on their opponents?

1. Freeze the current 25/50/25 formula as the control. Keep match eligibility, venue adjustments and goal caps identical. Before running the comparison, record the prior strengths, metrics and decision thresholds. Include zero additional shrinkage. Test a prior on points per game first and evaluate changes to the existing Massey and Bradley–Terry penalties separately to avoid double counting.
2. Replay the [2025–26 U13 league archive](../calibration/archive/) at each team's 4th, 6th, 8th, 10th and 12th qualifying game. Use only results available through each cutoff. Compare models on identical teams and dates. Report sample sizes and keep changes in the eligible field separate from changes in team order.
3. Compare early ranks with a common end-of-season reference on the same field. Report median absolute movement, large shifts, top-10 retention at common dates and [stability after five more games](../calibration/README.md). Final ranks share early results and are an imperfect benchmark. The archive lacks Fest games and cannot establish national strength across disconnected conferences.
4. Repeat the [current-season review](../v1/comparison.csv) with and without provisional teams’ results. Measure the effect on established opponents and the full field separately from removing unranked rows. Highlight San Jose, LA Galaxy and SVSA. Evaluate whether eight games remains a reasonable cutoff, including how many teams each alternative would leave unranked.
5. Save the runnable experiment, comparison tables and recommendation. Check the selected settings against later results that were unavailable during tuning. Keep the existing model and eight-game policy unless improvements hold up across checkpoints and fresh data without materially worsening top-10 retention or large shifts. Seek approval before changing either. Phase 4 can proceed on the current model if evidence is inconclusive.

**Phase 3B result.** The selected two-game points prior missed both predeclared improvement thresholds. Keep the original composite and eight-game display rule. Preserve the December reference for five-game follow-up. No parameter or eligibility change is proposed.

## Phase 4 — Preview UI, complete on the review branch

Default to ranked teams. Keep provisional teams searchable and offer a “Show provisional teams” toggle with a P in place of a number. Show progress toward eight qualifying games and how many remain on each provisional profile. After review, show played and counted totals, the reason for each exclusion, provisional and playing-up badges, plain-language confidence and histories. Test both phone and desktop layouts at the preview URL. Preserve the original site.

**Phase 4 result.** The separate preview uses the December 13 review ledger. It displays 132 ranked teams and three provisional teams. It reconstructs weekly eligible rankings without changing published history. The original dashboard and first preview remain available. Automated browser checks cover 320, 390, 768, 1024 and 1360 pixel widths.

## Phase 5 — Operations, released for U13

Integrate the approved policy into the weekly refresh. Test the 0, 1, 7 and 8 game boundaries, consecutive numbering, season resets and corrections. Save eligibility and game counts with each new snapshot. Validate source revisions, duplicates, provisional entries and incomplete schedules. Keep append-only snapshots and an audit log. Reconcile each new season's competition entries. Test, back up, document and release the approved version on GitHub Pages.

**Release checks.** The first saved snapshot covers 894 verified games, 132 numbered teams and three provisional teams. The original dashboard remains available. GitHub Actions updates the family dashboard on Thursdays and verifies the published HTML. New seasons and corrections require reconciliation.

## Scope

No Academy ratings, crossover adjustments, U14 results collection, age adjustments, model weight changes or public configuration controls. Success requires traceable results, explicit exclusions, verified or flagged identities, reproducible history and a clear route to the next season.
