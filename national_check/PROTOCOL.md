# National order and points per game · plan before comparing outcomes

## Question

Does the featured composite better order U13 Homegrown teams in different league regions than league points per game (PPG), judged by a separate body of results? The target is team ranking. No score forecasts, model tuning, display changes or conference rankings.

This is a retrospective test. Records and results have been seen, and an earlier version of this data helped choose the blend. Neither fitted pre-event table can use event results. This can reveal evidence in either direction, but cannot establish out-of-sample superiority of the chosen weights. Save a prospective comparison for a genuinely new event.

## Frozen inputs and methods

Use the same verified December release as Phase 6, loaded with the study checksum. Fit both tables from all 736 league games before December 11. Fit the existing 25% schedule-adjusted points, 50% capped Massey and 25% Bradley–Terry model without changes. Compare against 3/1/0 PPG, then goal difference per game, both exact fractions. Give a method half credit for a remaining tie. Use alphabetical ordering only for display. Check the baseline against the stored Tracker snapshot, reporting any mismatches. Use the league ledger for region membership. Exclude guest proxy affiliations. For the main comparisons require eight prior league games for both teams, and always fit everyone with results. Also show all teams with prior league games.

## Primary ranking test

Identify numbered groups from the reviewed Fest record. Use only complete four-team Homegrown groups with one verified game per pair, six neutral results, no other counted match in that numbered group. Include all four teams' results in the group standings. Compare teams in the same group that were in different registered league regions. Test each eligible pair's pre-event order against their group points. Omit equal points from the primary denominator. These are study tables, without assertions about official tiebreakers. Report agreement, paired difference in percentage points, matchups on which the methods disagree and who gained. Also check points then group goal difference, and identify the highest team in groups with one points leader and all four eligible. Compare this directly with the prior highest team. Show groups separately and weight groups equally as a sensitivity check.

## Secondary checks

- All neutral inter-region Fest fixtures with both teams eligible. Compare higher rank to decisive results, draws separately. Repeat on numbered group games and on day one. Report ties and disagreements. For a shared opponent check, compare the win/draw/loss order of two teams against the same opponent inside the complete groups. Average the points per match against their two common opponents, excluding their own meeting. This helps isolate ordering from the direct game. Exclude equal common-opponent points.
- Keep the pre-event comparison set fixed. For December 12–13 games only, compare orders frozen on December 10 with both methods refitted through December 11 including the first day's Fest results. Also compare each later day using all prior days. Give both methods identical inputs at each cutoff. This separates the information in Fest from the choice of method. Treat these as overlapping diagnostics. Finals and consolation opponents may depend on earlier results.
- Relate full-season ranks to the pre-Fest order using the same eligible field. Refit without each team's own Fest games to distinguish direct from indirect movement. Show an audit for SVSA only after the full analysis. Examine game counts and distinct opponents. For the main outcome and all decisive fixtures repeat on pairs with identical pre-event game counts, excluding one league region at a time and excluding one Fest group at a time where applicable.
- Use the 2025–26 archive as an explicitly domestic check only. Freeze before January 1, 2026. Test decisive league games from January onward for teams with at least eight prior matches. Report home wins separately, repeat with each pair counted once using its first later match. This archive has no inter-region games. Do not pool its numbers with Fest.

## Uncertainty and decision

Treat each four-team group as a unit. Resample eligible informative groups together with all their pairs 20,000 times (seed 2014) for a descriptive 95% paired interval on the primary difference. Check team overlap across groups. Teams, schedules and the event itself create dependence. Show raw gains and losses, total opportunities, distinct teams, draws, ties and exclusions. No independent-game significance claims. Check whether conclusions are concentrated in one group or region. A positive primary difference with an interval above zero and consistent secondary direction would support a within-event advantage. A negative difference uses the symmetric test. Otherwise conclude inconclusive. No claim of general superiority without replication at a fresh cross-region event, and no change to rankings based on this replay.
