import unittest
from copy import deepcopy

from common import ROOT, read
from confidence import assess, grade
from elo import load


class ConfidenceTests(unittest.TestCase):
    def test_thresholds(self):
        def band(**overrides):
            inputs = dict(games=13, opponents=10, conferences=2, indirect=0, width=20, movement=5)
            return grade(**(inputs | overrides))['confidence']
        self.assertEqual(band(), 'Higher')
        for k, values in [('games', [5,6,9,13]), ('opponents',[3,4,7,10])]:
            self.assertEqual([band(**{k:v}) for v in values],
                             ['Very low','Low','Moderate','Higher'])
        self.assertEqual(band(conferences=1), 'Moderate')
        self.assertEqual(band(conferences=0,indirect=3), 'Moderate')
        self.assertEqual(band(conferences=0,indirect=2), 'Low')
        self.assertEqual(band(width=21), 'Moderate')
        self.assertEqual(band(movement=6), 'Moderate')
        self.assertEqual(band(width=40,movement=10), 'Moderate')
        self.assertEqual(band(width=41), 'Low')
        self.assertEqual(band(movement=11), 'Low')

    def test_count_once_and_retain_order(self):
        games = load()
        records = [dict(rank=i+1,team=team,games=13,best_omit=i+1,worst_omit=i+1,
                        p10=i+1,p90=i+1) for i,team in
                   enumerate(sorted({t for g in games for t in (g.home,g.away)}))]
        original = deepcopy(records)
        evidence = {r['team']:dict(opponents_with_fest=0) for r in records}
        assess(records, games+games, evidence)
        for row, old in zip(records,original,strict=True):
            self.assertEqual({k:row[k] for k in old},old)
            n = row['team']
            matches = [g for g in games if n in (g.home,g.away)]
            opponents = {g.away if g.home==n else g.home for g in matches}
            regions = {g.away_conf if g.home==n else g.home_conf
                       for g in matches if g.competition=='Fest'}
            self.assertEqual(row['distinct_opponents'],len(opponents))
            self.assertEqual(row['outside_conferences'],len(regions))

    def test_export(self):
        table = read(ROOT/'composite.csv')
        self.assertEqual(len(table),134)
        for r in table:
            expected = grade(*[int(r[k]) for k in ('games','distinct_opponents',
                       'outside_conferences','indirect_opponents','range_width','max_omit_shift')])
            for key,value in expected.items():
                self.assertEqual(r[key],value)

    def test_github_snapshot(self):
        from composite import github_table
        games = load()
        expected = github_table(read(ROOT/'composite.csv'), max(g.kickoff[:10] for g in games), len(games))
        self.assertEqual((ROOT/'RANKINGS.md').read_text(encoding='utf-8'), expected)
