# Project context

> Historical study. The [live ranking](LEAD.md) now features 25/50/25. References to the original composite in this study use 45/30/25.

The goal is a reproducible national team ranking for MLS NEXT U13 Homegrown boys using completed games. League points per game is easy to check, but it gives the same credit for any win and omits neutral tournament matches. Elo updates account for the opponent, venue and margin. The project reports teams and their schedules.

The project started with Northwest league results, then expanded to 134 teams. The first December 13, 2026 ledger had 875 matches, including 139 cross-conference Fest games. The [Fest audit](FEST.md) added five more verified scores. LeagueTables supplies league results and MLS NEXT Tracker supplies Fest results and roster labels. Keep a source URL and fixture ID per row. Hold out unscored fixtures and conflicting dates rather than guessing. The two mirrors share an upstream feed, so agreement confirms consistency between mirrors.

## Method decisions

- The published table uses chronological Elo with scale 400, +60 home, no adjustment for neutral games, K 30 for league and K 40 for cross-conference Fest. All teams start at 1500. The goal-margin multiplier is the original project's World Football Elo rule.
- Massey and a regularized Bayesian Poisson model cross-check team ratings. The December snapshot put Silicon Valley Soccer Academy 11th by Elo, 20th by Bayesian strength and 21st by Massey. This disagreement is worth reporting.
- [The home study](../study/REPORT.md) isolated the venue bonus and compared original Elo, a FIFA SUM adaptation and capped Youth Elo. The adjusted home-transfer balance point was +30.75 on the original scale. +30 is a candidate, and the published December table uses +60. Capping the goal multiplier is a separate decision.
- An earlier retrospective experiment distinguished the accuracy of raw Elo ranks from the accuracy of venue-adjusted picks. The choice of decision rule changed the result materially. Ranking quality is the objective here.
- National positions depend on narrow cross-conference coverage. Early schedules and selected tournament participation can move ranks. Leave-one-result tests measure the leverage of individual fixtures. They do not provide calibrated uncertainty intervals.
- Refresh from both source mirrors and preserve dated versions when standings change. Git history can preserve each published ledger. The importer stops on changed or missing existing IDs for review.
