import unittest
from unittest.mock import patch

from benchmark import frozen_games
from common import ROOT, read
from composite import Season, OriginalSeason, ORIGINAL, np
from tracking import compare, repeatability


class LiveTests(unittest.TestCase):
    def test_study_reproduced_for_both_models(self):
        games = frozen_games(ROOT/'results.csv')
        s = Season(games)
        current, old = s.order(), OriginalSeason(games).order()
        for row in read(ROOT/'same_games/teams.csv'):
            i = s.names.index(row['team'])
            self.assertEqual(current[i], int(row['half_margin']))
            self.assertEqual(old[i], int(row['composite']))
        np.testing.assert_array_equal(s.order(blend=ORIGINAL),old)

    def test_late_results_excluded_from_followup(self):
        s = Season(frozen_games(ROOT/'results.csv'))
        rows = compare(s,[],ORIGINAL,late=1)
        for row in rows:
            self.assertEqual(row['new_games'], 0)
            self.assertEqual(row['late_reports'], 1)
            self.assertIsNone(row['mean_abs_move'])
            self.assertIsNone(row['winner_lower'])

    def test_followup_against_direct_refit(self):
        # Rehearse the new-results check with a past cutoff and one real Fest game.
        games = frozen_games(ROOT/'results.csv')
        old = [g for g in games if g.competition=='league' and g.kickoff[:10] < '2026-12-11']
        match = next(g for g in games if g.competition=='Fest' and g.home_goals<g.away_goals)
        s = Season(old+[match])
        without = Season(old)
        participants = [s.names.index(n) for n in (match.home,match.away)]
        drops = [[] for _ in s.names]
        for k,g in enumerate(s.games):
            for i in (s.h[k],s.a[k]):
                drops[i].append(int(without.order()[i]) if g==match else None)
        with patch('tracking.CUTOFF','2026-12-10'):
            rows = compare(s,drops,ORIGINAL)
        for row,blend in zip(rows,(None,ORIGINAL)):
            diff = (without.order(blend=blend)-s.order(blend=blend))[participants]
            self.assertEqual(row['new_games'],1)
            self.assertEqual(row['teams'],2)
            self.assertEqual(row['winner_lower'],int(diff[1]<0))
            self.assertEqual(row['mean_abs_move'],abs(diff).mean())

    def test_periods(self):
        games = frozen_games(ROOT/'results.csv')
        self.assertEqual(repeatability(Season,games,[],ORIGINAL), [(0,None),(0,None)])
        self.assertEqual(repeatability(Season,games,games,ORIGINAL), [(134,1.),(134,1.)])
        rows = repeatability(Season,games[:465],games[465:],ORIGINAL)
        self.assertEqual(rows[0][0],rows[1][0])
        self.assertTrue(2 < rows[0][0] < 134)
        self.assertTrue(all(-1 <= r <= 1 for n,r in rows))
