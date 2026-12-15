# Family dashboard preview

Open [the preview](https://patrickmee.github.io/mls-next-14-ranking/preview/) or open index.html locally with its sibling files. The original site stays at the project root. The default team is SVSA until a visitor selects a favorite. This choice stays in local browser storage.

Running `python rank.py` at the project root rebuilds preview/data.js from the latest published season. Use `python preview_data.py` to rebuild only the preview data after updating the season exports. Include the data file in each Pages update.

Movement compares the most recent point with the preceding date on the same chart. The initial history includes reconstructed Sundays. Records count wins, losses and draws in that order, including eligible Fest games. Schedule difficulty comes from the separate Elo comparison. The Fest comparison refits the composite without the selected team's Fest games.
