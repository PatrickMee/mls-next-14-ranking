# Family dashboard · Phase 4

Open [index.html](index.html) with its sibling files or serve this directory as a static site. This is a review of the [December 13 candidate](../../v1/README.md) for the 2014 U13 Homegrown cohort. The original site, previous preview, public histories, weekly job and ranking formula stay unchanged.

- The default list numbers 132 teams after eight qualifying games. Yellow rows marked P show provisional teams alphabetically above the numbered list, with progress toward eight games. Use **Hide provisional teams** to collapse them. Tap a confidence label to see what limits the grade. Select a team to see its record and set a browser-local favorite.
- San Jose has a documented playing-up arrangement. It has no verified U13 league conference in this review, so find it under All conferences. Its four U13 Fest results count. Its U14 league results are outside this table.
- Played covers verified U13 league and Showcase scores in the reviewed records. Counted covers games on the approved-for-review Homegrown ledger. The 26 scored crossovers and two held B-squad fixtures involving tracked teams have explanations and source links. Two pending Fest fixtures and six disputed league dates appear separately on affected profiles. Academy-only games never attach to a Homegrown squad.
- Ranks, chart points and movement use the same eight-game rule at every date. Each reconstructed week fits all teams with results to that date and then numbers eligible teams. The field size can grow. Current source corrections can affect reconstructions. Published snapshots are separate.
- The [confidence rules](../../docs/LEAD.md) still apply to the full fit. For display, component ranks, schedule difficulty, Elo, Fest comparisons and reweighted ranges use the same eligible field. Fest comparisons remove that team's counted Fest games and refit while holding the eligible list constant. No numerical position is exposed for provisional teams.

## Rebuild from the repository root

Use the root requirements. The data builder reads the frozen review outputs and checks the order against the candidate. It does not refresh scores.

    OPENBLAS_NUM_THREADS=1 python family_preview.py
    OPENBLAS_NUM_THREADS=1 python -m unittest -q
    python -m http.server 3000 --directory preview/v1

For a self-contained copy, run the builder with `--standalone /tmp/Homegrown.html`. The dashboard works offline. External source links need a connection.

The optional browser check needs Python Playwright and Chromium. In a second terminal, with the server running, run the following command. Set CHROMIUM to the local executable path if using a system browser.

    python check_family_ui.py http://127.0.0.1:3000/

The checks cover search, the provisional switch, team profiles, favorites, history, comparisons, filtering, confidence, missing scores and exclusions at five widths. The [plan](../../docs/V1-PLAN.md) leaves recurring refresh and publication to Phase 5.

To test the exported copy, pass its file path in place of the server URL. The browser test supplies that HTML as the only response and rejects any other network requests.
