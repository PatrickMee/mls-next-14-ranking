"""Reproduce held-out checks and verify what is removed in each variant."""
from dataclasses import replace
from unittest import TestCase

from ablation_study import (OUT, START, CELLS, current, day, scores, compare, cases,
                            credit_columns, shapley, frozen, display, order, np)
from common import ROOT, read
from composite import Season
from elo import Game


def rows(name):
    return read(OUT/(name+'.csv'))


class AblationTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.games=current()
        cls.league=[g for g in cls.games if day(g)<START]
        cls.pre=scores(cls.league)

    def test_original_checks(self):
        summary={(r['test'],r['method']):r for r in rows('summary')}
        for r in frozen('summary'):
            for name,label in [('full','composite_credit'),('tracker','ppg_credit')]:
                x=summary[r['test'],name]
                self.assertEqual((x['credit'],x['n']),(r[label],r['compared']))
        published={r['team']:r['eligible'] for r in read(ROOT/'phase3b'/'reference.csv')
                   if r['model']=='control'}
        self.assertEqual({r['team']:r['full'] for r in rows('ranks')},published)

    def test_deleted_terms_against_production_components(self):
        s=Season(self.league)
        for key,weights in [('drop_bt',[1.,2.,0.]),('drop_points',[0.,2.,1.]),
                            ('drop_massey',[1.,0.,1.]),('half_points',[1.,1.,0.]),
                            ('half_bt',[0.,1.,1.])]:
            actual=[self.pre[key][t] for t in s.names]
            np.testing.assert_allclose(actual,s.scores(blend=np.array(weights)/sum(weights)),atol=1e-12)

    def test_margin_blindness_and_cap(self):
        i=next(i for i,g in enumerate(self.league) if g.home_goals-g.away_goals==1)
        def change(n):
            updated=list(self.league)
            updated[i]=replace(updated[i],home_goals=updated[i].home_goals+n)
            return scores(updated)
        five=change(4)
        ten=change(9)
        for key in ['no_size','all_off','no_size_scaled','drop_massey','neutral_sign']:
            self.assertEqual(self.pre[key],five[key])
        self.assertEqual(five['full'],ten['full'])
        self.assertNotEqual(self.pre['full'],five['full'])

    def test_no_schedule_ignores_opponent_rewiring(self):
        # Swap two identical home wins against opponents with different other records.
        def make(i,a,b):
            return Game(str(i),'2026-10-03T12:00:00-07:00',a,b,2,1,'home','league','NW','NW','test')
        games=[make(i,*p) for i,p in enumerate(['AC','BD','CE','EC','ED','ED','AB','AE'])]
        other=[make(0,'A','D'),make(1,'B','C')]+games[2:]
        x,y=scores(games),scores(other)
        for bits,key in CELLS.items():
            if not bits[0]:
                np.testing.assert_allclose(list(x[key].values()),list(y[key].values()),atol=1e-12)
        self.assertNotEqual(x['full'],y['full'])

    def test_frozen_pair_replay_and_accounting(self):
        pairs=dict(cases())['group_points']
        data=compare('group_points',pairs,{'before':self.pre})
        self.assertEqual(len(data),93)
        self.assertEqual(len({r['stage'] for r in data}),19)
        columns=credit_columns(data,list(self.pre))
        effects=shapley(columns)
        np.testing.assert_allclose(sum(effects.values()),columns['full']-columns['tracker'],atol=1e-12)
        for r in rows('summary'):
            if r['test']=='group_points':
                self.assertEqual(columns[r['method']].sum(),float(r['credit']))
        self.assertEqual(order(.1+.2,.3),0)
        self.assertEqual(order((1,2),(1,1)),1)

    def test_group_resampling_reproduces_original(self):
        check=next(r for r in rows('contrasts') if r['test']=='group_points'
                   and r['contrast']=='full_minus_tracker')
        original=read(ROOT/'national_check'/'interval.csv')[0]
        for k in ('low_pp','high_pp'):
            self.assertEqual(check[k],original[k])

    def test_no_future_updates(self):
        sample=dict(cases())['later_rolling']
        models={name:scores([g for g in self.games if day(g)<d])
                for name,d in [('day1','2026-12-12'),('day2','2026-12-13')]}
        calc=compare('later_rolling',sample,models)
        for r,x in zip(sample,calc,strict=True):
            self.assertEqual(x['fit'],'day1' if r['date']=='2026-12-12' else 'day2')
        for r in rows('summary'):
            if r['test']=='later_rolling':
                self.assertEqual(sum(v[r['method']] for v in calc),float(r['credit']))

    def test_winners_fixed_field_and_sample_refits(self):
        audit=rows('winner_gain')
        self.assertEqual({r['id'] for r in audit},
                         {g.match_id for g in self.games if g.home_goals!=g.away_goals})
        self.assertEqual(len(audit),773)
        for r in rows('impact'):
            self.assertEqual(int(r['lower']),sum(int(x[r['method']])<0 for x in audit))
        for r in [audit[0],audit[-1],next(x for x in audit if int(x['full'])<0)]:
            without=[g for g in self.games if g.match_id!=r['id']]
            def rank(subset):
                s=Season(subset)
                return s.order()[s.names.index(r['winner'])]
            self.assertEqual(rank(without)-rank(self.games),int(r['full']))
        self.assertEqual(display({'B':1.,'A':1.},['B','A']),{'A':1,'B':2})
