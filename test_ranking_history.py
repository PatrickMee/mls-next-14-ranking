import csv
import json
from itertools import islice
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from common import ROOT, read, sources
from composite import Season
from elo import load
from ranking_history import batch, milestones, save


class HistoryTests(unittest.TestCase):
    def test_snapshots_are_immutable_and_repeatable(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/'ranking_history.csv'
            meta = dict(retrieved='2026-12-14T00:00:00+00:00', results_sha256='example')
            rows = [dict(team='Team', rank=1, confidence='Low')]
            first = batch(rows, meta, '2026-12-13', 10)
            save(path, first, [])
            original = path.read_bytes()
            self.assertEqual(save(path, first, []), first)
            with self.assertRaises(ValueError):
                save(path, [dict(first[0], confidence='Higher')], [])
            self.assertEqual(path.read_bytes(),original)
            # Two refreshes with identical match cutoffs still have their own timestamps.
            meta['retrieved'] = '2026-12-14T05:00:00+00:00'
            second = batch(rows, meta, '2026-12-13', 11)
            save(path, second, [])
            with self.assertRaises(ValueError):
                save(path, first, [])
            self.assertTrue(path.read_bytes().startswith(original))
            self.assertEqual(read(path),first+second)

    def test_replay_has_no_future_results(self):
        history = read(ROOT/'ranking_history.csv')
        replay = [r for r in history if r['kind']=='replay']
        day = replay[0]['date']
        first = [r for r in replay if r['date']==day]
        initial = next(r for r in history if r['kind']=='snapshot')
        with (ROOT/'results.csv').open(encoding='utf-8') as f:
            ids = {r['match_id'] for r in islice(csv.DictReader(f),int(initial['matches']))}
        games = [g for g in load() if g.match_id in ids and g.kickoff[:10]<=day]
        field = Season(games)
        self.assertEqual(len(first),134)
        self.assertEqual({r['team']:int(r['rank']) for r in first},dict(zip(field.names,field.order())))
        self.assertTrue(all(not r['confidence'] for r in replay))

    def test_chart_and_export_agree(self):
        html = (ROOT/'rankings.html').read_text()
        data = json.loads(html.split('const d=',1)[1].split(', byId=',1)[0])
        history = read(ROOT/'ranking_history.csv')
        saved = [r for r in history if r['kind']=='snapshot' and r['retrieved']==sources()['retrieved']]
        self.assertEqual(len(saved),len(data['rows']))
        for r, live in zip(saved,data['rows'],strict=True):
            points = data['history'][r['team']]
            dates = [p['date'] for p in points]
            self.assertEqual(dates,sorted(set(dates)))
            for key in ('rank','games','confidence'):
                self.assertEqual(str(live[key]),r[key])
                self.assertEqual(points[-1][key],live[key])

    def test_milestones_at_exact_games(self):
        games = load()
        early = [g for g in games if g.kickoff[:10]<='2026-09-27']
        late = [g for g in games if '2026-09-27'<g.kickoff[:10]<='2026-12-13']
        field = Season(early)
        start = [dict(team=t,rank=r,retrieved='past',confidence='Low')
                 for t,r in zip(field.names,field.order())]
        results = milestones(early, late, start, Season)
        counts = Counter(t for g in late for t in (g.home,g.away))
        for n in (3,5,10):
            self.assertEqual(sum(r[f'rank_{n}']!='' for r in results),
                             sum(k>=n for k in counts.values()))
            r = next(r for r in results if r['new_games']>=n)
            kickoff = [g.time for g in late if r['team'] in (g.home,g.away)][n-1]
            check = Season(early+[g for g in late if g.time<=kickoff])
            expected = check.order()[check.names.index(r['team'])]
            self.assertEqual(r[f'rank_{n}'],expected)
            self.assertEqual(r[f'abs_move_{n}'],abs(expected-r['rank']))
