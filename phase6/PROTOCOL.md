# Phases 6B and 6C | Analysis plan before the new replays

## Scope and interpretation

Keep the production 25/50/25 composite, all qualifying results, identical game weights, venue corrections, calendar, tiebreaks and confidence grades fixed. Test only when to display a national rank. Every team has the same rule regardless of identity, results or region. Select no parameter using a particular club. Rankings measure season performance. No match forecasts.

Use the same hash-checked ledgers as Phase 3B. The 2025–26 league archive is the historical study. Replicate with 2026–27 through December 13, the last verified match date in the current release. No future results enter ratings or eligibility. Screens and rules below are fixed for both seasons. Both seasons have been inspected in prior work, including the even checkpoints and named teams. This is a retrospective extension. A switch would require further confirmation on new data.

## 6B | Nine fixed cutoffs

- Replay every local match date through its close, using all teams observed so far. For 4 through 12 inclusive, record each team's first day at exactly that many games. Keep exact starts and exact follow-ups at five additional games for continuity with Phase 3B. Count skipped and pending observations separately. Never impute a missing rank.
- A stable rank ends within ten places inclusive, in either direction. Refit on the whole later ledger prefix and compare on the field present at the start. This isolates movement from eligibility-related renumbering. Also show median absolute movement, jumps over 20, historical distance to final rank and coverage on November 15 and December 13.
- Compare each checkpoint to eight on the same teams with both follow-ups. Report wins and losses on the stability test, percentage point differences, results if each region in turn is left out of the summary and descriptive 95% paired team bootstrap intervals (10,000 draws, fixed seed). The latter assume independent teams. Shared schedules violate this assumption. No claim of significance or superiority based on selecting the best of nine rows.
- Separately simulate actual eligibility at the **first** end of day with at least the minimum. Follow up at the first day with at least five more games, using the actual starting count. Report both fixed-field stability and what a visitor would see as teams join the eligible field. Compare each pair of entry dates on matched teams and show how long a team waits. Also check seven versus eight among teams whose five-game checks both finished before Fest in the newer season. This is a sample-size diagnostic.

## 6C | Evidence at six or seven games

Test early admission on the day a team plays, once at six and again at seven if still unranked. Never revoke a rank in the same season. Everyone qualifies at eight. The primary early screen requires all of the following.

1. At least five different opponents.
2. At least four of those opponents have played at least four games against other teams. Exclude all games against the team being evaluated.
3. Removing any one of the team's games and refitting cannot move it more than ten places in the full standings. If a team disappears, treat the test as unavailable and refuse early entry. This ten-place check uses the existing moderate sensitivity boundary.

Five and four are pragmatic thresholds for a varied, connected schedule. Ten is an existing benchmark. No direct admission credit for beating a strong team, record, absolute rank or a Fest label. As diagnostics test the schedule checks alone, the omission check alone, the full rule starting only at seven, and a stricter variant that continues requiring all three checks through nine before automatic entry at ten. The variants do not replace the primary rule after seeing results.

- Compare first admission to waiting for eight, especially for the teams whose entry date changes. One observation per team per policy. Show how often they qualify sooner or later, days gained and December coverage. Report same-team matched results with the same endpoints as the operational 6B comparison. Later endpoints differ by design.
- At six and seven, contrast pass and fail groups on the exact five-game metric. Separate starting rank effects using quintiles of the starting field. Compare paired gains over waiting for eight in cells containing both groups, weighted by passing team count. A nonselective shortcut admitting as many random teams in each such cell is the benchmark. Small cells are descriptive. Being near the top or bottom mechanically reduces room to move.
- At each of six and seven, inspect each screen separately, strength (mean of opponents' other PPG at least 1.5), variety (other PPG span at least 1.0), and direct or indirect links across established league regions. Give each distinct opponent with another result one vote for PPG. Count a link when the team or an opponent has a verified match between different registered regions. A guest's proxy region never establishes a bridge. Flag unavailable comparisons. The historical archive has no Fest. Do not infer national accuracy from stability or use a schedule strength cutoff to admit a team.
- Export team examples only after applying the policy to everybody. Keep a launch reference for checking pending observations later. The public UI and weekly refresh stay unchanged.

## Decision gates

Carry forward Phase 3B's practical criteria. A lower minimum must lose at most 3 percentage points of matched stability versus eight. A higher minimum needs at least a 5-point improvement and at most a 10-point loss of December coverage. Require at least 30 pairs in each season. Seek agreement on exact and operational comparisons. For the primary early rule apply the lower-minimum margin and sample floor to **early entrants** in each season, require a positive gain over rank-stratified random admission in both seasons and no increase above 2 points in jumps over 20. Require at least 30 early entrants with supported quintile comparisons per season for the latter benchmark, using the first qualifying count for each. Do not treat an inconclusive comparison as evidence of equivalence. All thresholds are practical choices. Keep eight absent repeatable evidence and a fresh check.
