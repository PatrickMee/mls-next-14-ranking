# Phase 3B | Small samples and national rankings

**Recommendation: retain the current 25/50/25 model and eight-game display rule.** Keep counting qualifying games from day one. Assign a public number only after eight. The current model already regularizes scoring margins and Bradley–Terry strength. Additional shrinkage offered too little improvement to justify a change. This study leaves the public website and historical rankings untouched.

## What was tested

I fixed the [rules](PROTOCOL.md) in commit 6bde0ea before computing the results. The current method faced 12 alternatives. Six add a pooled win/draw/loss prior to points per game, equivalent to 2, 5 or 10 matches. Half of those variants also shrink opponents’ points when measuring schedule strength. Six others change one fitted component's penalty at a time. Match eligibility and component weights are identical. A weaker penalty is included as a check on the existing regularization.

The [older league archive](../calibration/archive/league.csv) contains 1,608 games across 132 teams. The [current review](../v1/candidate.csv) contains 894 games across 135 teams through December 13, 2026. Both replays use end-of-day results only. No future scores feed the prior. For teams with multiple games in one day we skip milestones they passed without landing on them. Later standings are filtered to the teams already seen at each starting date, after fitting the complete later schedule. This keeps a new club entering the table from directly changing the measured movement.

The comparison uses a common final control ranking as a retrospective yardstick. It shares games with the early estimates and may favor the control. The older season lacks Fest links, so cross-region order is weakly supported. Average within-conference error also showed no gain. Confidence about true team strength cannot be inferred from stability alone.

## Challenger selected on 2025–26 only

The two-game prior on team and opponent points (both_2) ranked first on the average of five checkpoint medians. It was locked in commit d751830 before testing 2026–27. Each row below has 132 observations. The same clubs recur across milestones.

| Games | Median places from final, control | Two-game prior | Within 10 places five games later, control | Prior vs common control |
|---:|---:|---:|---:|---:|
| 4 | 12 | 11 | 59.1% | 57.6% |
| 6 | 9 | 8.5 | 65.9% | 64.4% |
| 8 | 8 | 8 | 73.5% | 73.5% |
| 10 | 5.5 | 5.5 | 78.0% | 79.5% |
| 12 | 6.5 | 6 | 84.1% | 84.1% |

- The average median improved by 0.4 places (8.2 to 7.8), below the one-place target. Three of five medians improved. Mean absolute error was identical at 11.10 places.
- Both retained 8.2 of 10 top teams on average at the five common dates. Shifts over 20 rose slightly from 15.9% to 16.2%. Mean within-conference errors were 1.59 and 1.60 places respectively.
- In 2026–27, five-game stability went from 59.90% to 60.72% against the common control. The 0.82 percentage point gain missed the two-point target. This averages four milestones equally with 115, 108, 70 and 38 observable follow-ups. The 12-game milestone had only 16 follow-ups and was excluded from that average. The current season is incomplete and had been inspected before this study.
- [Source check](source_check.csv) found no newly played U13 league or Showcase results available after the December 13 cutoff. Six future-dated league scores remain excluded. One retrospective score revision, event 6158867, concerns an Academy-only game outside the ranking. Sources are [MLS Assist League](https://mls-assist.theintelligenceplatform.com/data/standings/mls-next-league-26-27.json) and [Fest](https://mls-assist.theintelligenceplatform.com/data/standings/mls-next-fest-allstate-homegrown-division.json). The independent, prospective follow-up remains open.

## What eight games buys

| Minimum | Stable after five more, 2025–26 | Eligible Dec 13, 2025 | Eligible Dec 13, 2026 | Unranked Dec 13, 2026 |
|---:|---:|---:|---:|---:|
| 4 | 78/132 | 132 | 135 | 0 |
| 6 | 87/132 | 131 | 134 | 1 |
| 8 | 97/132 | 129 | 132 | 3 |
| 10 | 103/132 | 104 | 122 | 13 |
| 12 | 111/132 | 58 | 106 | 29 |

Six instead of eight adds two teams this December but loses 7.6 percentage points of historical stability. Ten instead of eight improved stability by 4.5 points historically at a cost of 25 eligible teams in December 2025. The targets were at least five points of gain and at most ten points of coverage loss. Twelve lost even more coverage.

The current schedule is uneven. Only seven teams had exact follow-ups at all five checkpoints. Among 63 teams observable at both six and eight, 34 were stable at six and 40 at eight. For the 26 teams comparable at eight and ten, 14 were stable at eight and 17 at ten. This is too little paired evidence to move the cutoff. Eight remains a practical choice without a claim of statistical optimality.

## What happens to provisional teams

| Team | Control full field | Prior full field | Control eligible | Prior eligible |
|---|---:|---:|---:|---:|
| San Jose Earthquakes | 3 | 4 | Provisional | Provisional |
| LA Galaxy | 17 | 17 | 16 | 16 |
| Silicon Valley Soccer Academy | 12 | 12 | 11 | 11 |

San Jose, Austin FC and Sacramento Republic FC are below eight games in this review. Hiding them changes the numbering while preserving all scores. The separate removal test drops their 17 games and refits, keeping the original 132 eligible teams fixed for comparison. In the control, 61 of those teams changed position. Mean absolute impact was 0.86 places across all 132 and 3.23 across the 13 direct opponents. For the challenger those figures were 0.85 and 3.38. A shift measures influence, not necessarily distortion.

San Jose's four games alone moved its direct opponents five places on average under either model. In the control, counting those games moved Sporting City down 13, LA Galaxy down three, Real Salt Lake down two and Connecticut United up two. The two-game prior moved San Jose down one calculated place and increased the largest direct shift from 13 to 14. Stronger priors can move San Jose further, but tuning for a preferred team position would compromise this evaluation.

## Reproduce

With the repository dependencies installed, run these commands from the project root.

    OPENBLAS_NUM_THREADS=1 python shrinkage.py all
    OPENBLAS_NUM_THREADS=1 python -m unittest -q

To repeat selection separately, use the develop and validate commands in that order. The two season-specific observations files contain every exact milestone, cutoff, common comparison rank and follow-up. The metrics files include field size, counts, top-10 retention and both follow-up definitions. Summary files use equal milestone weights. The eligibility and cutoff_check tables distinguish complete cases from pairwise comparisons. In team_effects, a positive gain_from_games means the team benefited from including the provisional results. A positive display_gain means hiding unranked rows improved its displayed number. Read [selection](selection.csv), [validation](validation.csv), [all model ranks](all_models.csv), [influence](influence.csv) and [team effects](team_effects.csv) alongside the [Phase 3 review](../v1/README.md).

The [reference](reference.csv) freezes the December control and challenger. For a later prospective check, use an approved extension of the candidate ledger containing only verified eligible games. Preserve all existing fixtures and resolve late reports or score revisions separately. Run:

    python shrinkage.py followup --approved-ledger PATH_TO_EXTENDED_CSV

This writes followup.csv at each team's exact fifth additional game against the later control on the frozen December field. The [follow-up summary](followup_summary.csv) reports measured, pending and skipped teams separately. Teams that pass five games on the same day without finishing on five are skipped. All observations remain pending at this cutoff. The runner does not schedule a job, publish a page, or change the ranking engine.
