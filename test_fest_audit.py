import unittest

from composite import Season, np
from elo import load
from fest_audit import audit


class FestAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Season(load())
        cls.rows = audit(cls.s, samples=2)

    def test_coverage_and_control(self):
        games = self.s.games
        self.assertEqual(len(self.rows), self.s.n)
        self.assertEqual(sum(r['fest'] for r in self.rows),
                         2 * sum(g.competition == 'Fest' for g in games))
        for r in self.rows:
            self.assertEqual(sum(r['opponents_fest_' + stat] for stat in ('wins','draws','losses')),
                             r['opponents_fest_games'])
            self.assertLessEqual(r['opponents_with_fest'], r['league_opponents'])
            self.assertEqual(r['places_gained'], r['without_own_fest'] - r['rank'])
            if not r['fest']:
                self.assertEqual(r['places_gained'], 0)
                self.assertIsNone(r['mean_abs_league_omission'])
            elif r['league_games'] > r['fest']:
                self.assertGreaterEqual(r['mean_abs_league_omission'], 0)

    def test_physical_omission(self):
        for row in [next(r for r in self.rows if r['fest']),
                    next(r for r in self.rows if not r['fest'])]:
            name = row['team']
            rivals = {other for g in self.s.games if g.competition == 'league'
                      for team, other in [(g.home, g.away), (g.away, g.home)] if team == name}
            self.assertEqual(len(rivals), row['league_opponents'])
            for targets, field in [({name}, 'without_own_fest'), (rivals, 'without_opponents_fest')]:
                subset = [g for g in self.s.games if g.competition == 'league'
                          or targets.isdisjoint((g.home, g.away))]
                reduced = Season(subset)
                self.assertEqual(reduced.order()[reduced.names.index(name)], row[field])

    def test_no_fest(self):
        s = Season([g for g in self.s.games if g.competition == 'league'])
        rows = audit(s)
        for r in rows:
            self.assertEqual(r['opponents_with_fest'], 0)
            self.assertEqual(r['rank'], r['league_only'])
            self.assertEqual(r['rank'], r['without_opponents_fest'])

    def test_alternate_adjustment(self):
        s = self.s
        raw, sos = s.ppg(s.ones)
        values = s.components(schedule=.675)
        np.testing.assert_allclose(values[:,0], raw + .675 * (sos - 1))
        np.testing.assert_array_equal(values[:,1:], s.components()[:,1:])
