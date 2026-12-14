import tempfile
import unittest
from collections import Counter
from pathlib import Path

from benchmark import OUT, ROOT, compare, frozen_games, models, positions
from common import read


class ExternalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observations = read(OUT/'observations.csv')
        cls.orders = models(frozen_games(ROOT/'results.csv'))
        cls.summary, cls.detail = compare(cls.observations, cls.orders)

    def test_roster_and_sources(self):
        self.assertEqual(Counter(r['source'] for r in self.observations),
                         dict(Tracker=134, USYS=134, MyLeagueRankings=134, Ollie=71))
        for r in self.observations:
            self.assertTrue(r['url'].startswith('https://'))
            if r['source'] in ('Ollie', 'Tracker'):
                self.assertEqual(r['same_ledger_record'], 'True')
        for order in self.orders.values():
            self.assertEqual(sorted(order.values()), list(range(1,135)))

    def test_comparable_ranks(self):
        for r in self.summary:
            if r['panel'] == 'common':
                self.assertEqual(r['teams'],71)
            self.assertLessEqual(abs(r['spearman']),1)
        for r in self.detail:
            self.assertEqual(r['places_higher'], r['external']-r['composite'])
            self.assertLessEqual(max(r['external'],r['composite']), r['pool'])
        one = next(r for r in self.detail if r['team']=='One FC' and r['source']=='Ollie')
        self.assertEqual((one['published'],one['external'],one['composite']), (37,13,28))

    def test_ties_and_reranking(self):
        self.assertEqual(positions([7, 101, 7, 25]).tolist(), [1.5, 4, 1.5, 3])
        obs = [dict(source='X',team='a',rank=2), dict(source='X',team='c',rank=55)]
        summary, rows = compare(obs, {'composite':dict(a=3,b=2,c=1)})
        self.assertEqual(summary[0]['spearman'], -1)
        self.assertEqual(summary[0]['mean_abs_gap'], 1)
        with self.assertRaises(ValueError):
            compare(obs+obs, {'composite':dict(a=3,b=2,c=1)})

    def test_historical_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'data.csv'
            path.write_bytes((ROOT/'results.csv').read_bytes()+b'later row\n')
            self.assertEqual(len(frozen_games(path)),880)
            path.write_bytes(b'changed ledger\n')
            with self.assertRaises(ValueError):
                frozen_games(path)
