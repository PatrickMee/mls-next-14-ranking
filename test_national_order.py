"""Independent counts, tie handling and data boundaries for the national comparison."""
from collections import Counter, defaultdict
from itertools import combinations
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from pathlib import Path

from common import read, ROOT
import national_order as study


def rows(name):
    return read(study.OUT/(name+'.csv'))


class NationalOrderTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.games=study.current()
        cls.league=[g for g in cls.games if g.competition=='league']
        cls.fest=[g for g in cls.games if g.competition=='Fest']
        cls.table=study.Table(cls.league)
        cls.stages={r['match_id']:r['stage'] for r in read(ROOT/'v1'/'fest.csv')
                    if r['home_division']==r['away_division']=='HD'}

    def test_reference_ranks_and_tracker(self):
        self.assertLess(max(map(study.day,self.league)),min(map(study.day,self.fest)))
        expected={r['team']:int(r['rank']) for r in read(ROOT/'benchmark'/'observations.csv')
                  if r['source']=='Tracker'}
        self.assertEqual(study.places(self.table.ppg,self.table.n),expected)
        self.assertEqual({r['team']:int(r['composite']) for r in rows('reference')},
                         {r['team']:int(r['eligible']) for r in read(ROOT/'phase3b'/'reference.csv')
                          if r['model']=='control' and r['eligible']})
        self.assertEqual(len(self.table.eligible),131)
        self.assertEqual(self.table.c_rank,{r['team']:int(r['composite']) for r in rows('teams')
                                           if r['composite']})

    def test_group_order_direct_recount(self):
        # Use raw results, region IDs and the stored outside ranking for the recount.
        games=defaultdict(list)
        registry={r['team']:r['conference'] for r in read(ROOT/'v1'/'entries.csv')
                  if r['division']=='HD' and r['competition']=='league'}
        for g in self.fest:
            stage=self.stages[g.match_id]
            if stage.isdigit():
                games[stage].append(g)
        pp={r['team']:int(r['rank']) for r in read(ROOT/'benchmark'/'observations.csv')
            if r['source']=='Tracker'}
        co=self.table.c_rank
        seen=set()
        by_pair={}
        for k,batch in games.items():
            teams={t for g in batch for t in (g.home,g.away)}
            if len(teams)!=4 or len(batch)!=6:
                continue
            self.assertTrue(seen.isdisjoint(teams))
            seen.update(teams)
            def earned(t,exclude=None):
                points=0
                for g in batch:
                    if t not in (g.home,g.away) or exclude in (g.home,g.away):
                        continue
                    diff=(g.home_goals-g.away_goals)*(1 if t==g.home else -1)
                    points += 1 if not diff else 3 if diff>0 else 0
                return points
            for a,b in combinations(sorted(teams.intersection(co)),2):
                if registry[a]==registry[b]:
                    continue
                by_pair[a,b]=(earned(a),earned(b),earned(a,b),earned(b,a))
        actual={(r['a'],r['b']):tuple(int(r[k]) for k in ('points_a','points_b','common_a','common_b'))
                for r in rows('group_pairs') if r['a'] in co and r['b'] in co}
        self.assertEqual(actual,by_pair)
        tally=Counter()
        for (a,b),(x,y,_,_) in by_pair.items():
            if x!=y:
                tally[(co[a]<co[b])==(x>y),(pp[a]<pp[b])==(x>y)]+=1
        self.assertEqual(tally,{(True,True):64,(False,False):14,(True,False):10,(False,True):5})

    def test_duplicate_meeting_cannot_complete_group(self):
        batch=[g for g in self.fest if self.stages[g.match_id]=='7']
        audit,standings,pairs=study.group_results(batch[:-1]+batch[:1],self.stages,self.table)
        self.assertFalse(audit[0]['complete'])
        self.assertEqual(standings+pairs,[])

    def test_all_matches_accounted_for(self):
        excluded={r['match_id'] for r in rows('excluded_fest_matches')}
        kept={r['ids'] for r in rows('fest_matches') if min(int(r['games_a']),int(r['games_b']))>=8}
        self.assertTrue(kept.isdisjoint(excluded))
        self.assertEqual(kept|excluded,{g.match_id for g in self.fest})
        self.assertEqual(len(kept),141)
        self.assertEqual(Counter(r['reason'] for r in rows('excluded_fest_matches')),
                         {'no prior league record':4,'same region':9,'fewer than eight':4})

    def test_rolling_orders_never_use_later_games(self):
        by_id={g.match_id:g for g in self.fest}
        for d in ('2026-12-12','2026-12-13'):
            past=[g for g in self.games if study.day(g)<d]
            table=study.Table(past)
            for r in rows('later_matches'):
                if r['date']==d and r['fit']=='rolling':
                    g=by_id[r['ids']]
                    self.assertNotIn(g,past)
                    for key in ('ppg','composite'):
                        x=getattr(table,key)
                        self.assertEqual(int(r[key+'_order']),study.sign(x[g.home],x[g.away]))

    def test_group_bootstrap_and_tie_scoring(self):
        self.assertEqual(study.credit(0,-1),.5)
        self.assertIsNone(study.credit(1,0))
        self.assertEqual(study.credit(-1,-1),1)
        self.assertEqual(study.credit(-1,1),0)
        pairs=study.eligible(study.group_results(self.fest,self.stages,self.table)[2])
        groups,interval=study.group_uncertainty(pairs)
        self.assertEqual(len(groups),19)
        self.assertLess(interval['low_pp'],0)
        self.assertGreater(interval['high_pp'],0)
        self.assertEqual(interval,study.group_uncertainty(list(reversed(pairs)))[1])

    def test_offline_rebuild(self):
        with TemporaryDirectory() as f:
            with patch.object(study,'OUT',Path(f)), patch('builtins.print'):
                study.main()
            files=sorted(Path(f).glob('*.csv'))
            self.assertEqual(len(files),len(list(study.OUT.glob('*.csv'))))
            for p in files:
                self.assertEqual(p.read_bytes(),(study.OUT/p.name).read_bytes(),p.name)
