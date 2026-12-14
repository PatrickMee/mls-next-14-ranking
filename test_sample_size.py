import unittest

from sample_size import (METHODS, ROOT, Season, alternatives, frozen_games, mask,
                         np, observations, summarize)


class SampleSizeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Season(frozen_games(ROOT/'results.csv'))

    def test_baseline_and_orders(self):
        s = self.s
        orders = alternatives(s, s.ones)
        np.testing.assert_array_equal(orders['current'], s.order())
        self.assertEqual(set(orders), set(METHODS))
        for order in orders.values():
            self.assertEqual(sorted(order), list(range(1,s.n+1)))

    def test_split(self):
        s = self.s
        name = 'Silicon Valley Soccer Academy'
        i = s.names.index(name)
        games = np.flatnonzero((s.h==i) | (s.a==i))
        first = mask(s, games, games[:6])
        rest = mask(s, games, games[6:])
        self.assertTrue(np.all(first[games] + rest[games] == 1))
        self.assertEqual(s.total(first,first)[i], 6)
        self.assertEqual(s.total(rest,rest)[i], len(games)-6)
        for weights in (first, rest):
            subset = Season([g for g,w in zip(s.games, weights) if w])
            np.testing.assert_allclose(subset.scores(), s.scores(weights), atol=1e-10)

    def test_dates_and_seed(self):
        s = self.s
        series = observations(s, 1)
        start = next(series)
        random = [next(series) for _ in range(5)]
        self.assertEqual([r['games'] for r in random], [5,6,8,10,12])
        another = observations(s, 1)
        self.assertEqual(start, next(another))
        self.assertEqual(random, [next(another) for _ in random])
        n = start['team']
        played = sorted((g for g in s.games if n in (g.home,g.away)),
                        key=lambda g:(g.time,g.match_id))
        others = [g for g in s.games if n not in (g.home,g.away)]
        for field, matches in [('current',played[:6]), ('rest',played[6:])]:
            self.assertEqual(Season(others+matches).order()[s.names.index(n)], start[field])

    def test_summary_direction_and_cutoff(self):
        cases = [dict(team=str(a),trial=1,games=6,full=b,rest=b,wins=5,
                      **dict.fromkeys(METHODS,a)) for a,b in [(20,21),(23,18),(10,20)]]
        r = next(summarize(cases))
        self.assertEqual((r['excess_entries'],r['missed_entries'],r['both_top20']), (1,1,1))
        self.assertEqual(r['hot_mean_drop'], 2)
        self.assertAlmostEqual(r['mean_abs_gap'], 5.333)
