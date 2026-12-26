# U13 ranking research · where to resume

Keep the eight-game public cutoff. All qualifying games contribute to the ratings from day one. The [eligibility study](README.md) asks when a number settles. The larger question is whether national order fairly reflects the season's accomplishments. Stable ranks alone cannot answer that question.

## December 13, 2026 baseline

The selective rule would have admitted 62 teams at six or seven games. Check each early position after five additional games, then separately compare the position at eight after five additional games. Count movement of ten places or less as stable on each starting field. See the [frozen protocol](PROTOCOL.md).

- 38 completed both comparisons. 30 were stable with early entry and 28 with ordinary entry.
- [24 remain open](open_at_launch.csv). For 14 we already know the early outcome, with six stable. Ten have neither outcome. Keep these groups separate. Thirteen teams need one more counted game for a full comparison.
- Sacramento Republic qualified experimentally at six. Compare 6 to 11 and 8 to 13 if the team lands exactly on those counts. Use the protocol for multiple games per day.
- In the December snapshot 32 of 38 completed teams had counted Fest games, compared with 6 of 24 open teams. This descriptive difference may reflect scheduling. Exposure by December can occur after the measured outcome.

## Next steps

1. Check the [weekly results](followup/README.md) and [24 tracked teams](followup/tracked.csv) after each successful Thursday refresh. The GitHub workflow reads the audited release from main and saves results on research/eligibility-6bc. An unchanged ledger produces no duplicate snapshot. The history folder keeps one CSV per ledger date and digest.
2. Review newly completed pairs as they arrive. Report both fixed-field movement and displayed movement. Check results again at season end and in a fresh cohort before changing the cutoff.
3. Design a separate national ranking check. Freeze the composite and PPG standings before cross-region events. Examine how each ordering holds up against independent cross-region results and how much the order depends on a single event. Record opponent variety and Fest exposure at entry and during follow-up separately. Match game counts where possible and disclose sparse comparisons. Changes after informative games can improve the ranking.

```sh
OPENBLAS_NUM_THREADS=1 python eligibility_weekly.py family
```

Use the latest approved family directory from main. The output goes to phase6/followup/. Review late or revised baseline matches separately. No public policy change is automated.

### Late score reconciliation

The December 18 UTC release added Fest matches 6180610 and 6180211 played December 13. The research replay preserves the original 894-game launch sample. The weekly job verifies each archived CSV prefix against its release hash and checks the added and late match IDs. It includes late additions on the first audited release date (UTC) so earlier observations stay frozen. Other games retain their match dates. A follow-up date for a delayed score can therefore be later than the last match date in the report title. Same-day conflicts with the prior cutoff, changed rows and unverified additions require review. Public match dates and rankings are unaffected.
