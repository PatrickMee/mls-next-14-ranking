"""Check Phase 6 design, historic controls and replay boundaries without a full refit in CI."""
from collections import Counter
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

from common import ROOT, read
from elo import Game
import eligibility_study as study


def fixture(i, home='A', away='B', day=None):
    when = day or i
    return Game(str(i),f'2026-09-{when:02d}T12:00:00-04:00',home,away,
                2,1,'home','league','East','East','https://example.org')


class ReplayTests(TestCase):
    def test_skips_and_followups(self):
        # A jumps from five to seven on the sixth match day and 11 to 13 later.
        games = [fixture(i, day=d) for i,d in enumerate([1,2,3,4,5,6,6,7,8,9,10,11,11],1)]
        snaps = study.replay(games)
        self.assertEqual(study.replay(games[:7]),snaps[:6])
        starts = study.admissions(snaps)
        def row(policy, exact):
            return study.observed(snaps,starts,'A',policy,exact,[s.counts['A'] for s in snaps])
        self.assertEqual(row('fixed6',True)['start_status'],'skipped')
        self.assertEqual(row('fixed7',True)['follow_status'],'skipped')
        self.assertEqual(row('fixed6',False)['count'],7)
        self.assertEqual(row('fixed6',False)['added'],6)
        self.assertEqual(row('fixed9',False)['follow_status'],'pending')
        self.assertEqual(starts['early']['A'],starts['fixed8']['A'])

    def test_all_head_to_heads_excluded_and_no_proxy_bridge(self):
        games = [fixture(i) for i in range(1,7)] + [fixture(i,'B','C') for i in range(7,10)]
        def check():
            return study.indicators(games,study.order(games),{'A'})['A']
        a = check()
        self.assertEqual((a['distinct'],a['established'],a['other_ppg']),(1,0,3))
        games.append(replace(fixture(10,'C','B'),competition='Fest',home_conf='West'))
        self.assertFalse(check()['bridge'])
        self.assertEqual(check()['established'],1)
        self.assertEqual(check()['other_ppg'],2.25)
        games.append(replace(fixture(11,'D','B'),competition='Fest',home_conf='West'))
        self.assertFalse(check()['bridge'])
        games.append(replace(fixture(12,'D','E'),home_conf='West',away_conf='West'))
        self.assertTrue(check()['bridge'])

    def test_disappearing_opponent_blocks_omission(self):
        games = [fixture(i) for i in range(1,6)] + [fixture(6,'A','C')]
        a = study.indicators(games,study.order(games),{'A'})['A']
        self.assertIsNone(a['max_shift'])
        self.assertFalse(a['omission'])

    def test_entry_is_sticky(self):
        snaps = [study.Snapshot(str(i), Counter(A=i), {'A':1},
                 {'A':dict(screen=i==6,omission=i==6,schedule=i==6)}) for i in range(5,11)]
        starts = study.admissions(snaps)
        self.assertEqual(starts['early']['A'],1)
        self.assertEqual(starts['seven_only']['A'],3)
        self.assertFalse(study.passed('strict',9,dict(screen=False)))
        self.assertTrue(study.passed('strict',10,None))

    def test_new_entrant_changes_only_display_number(self):
        snaps = [study.Snapshot('2026-09-01',Counter(A=8,B=7),{'A':1,'B':2},{}),
                 study.Snapshot('2026-10-01',Counter(A=13,B=9,C=8),{'C':1,'A':2,'B':3},{})]
        test = study.observed(snaps,{'fixed8':dict(A=0,B=1,C=1)},'A','fixed8',True,[8,13])
        self.assertEqual((test['move'],test['display_move']),(0,1))

    def test_receipt_keeps_prior_snapshot_intact(self):
        original, late = fixture(2), fixture(1)
        dates = {late.match_id:'2026-09-04'}
        snaps = study.replay([late,original],dates)
        self.assertEqual(snaps[0],study.replay([original])[0])
        self.assertEqual((snaps[1].date,snaps[1].counts['A']),('2026-09-04',2))

    def test_revision_and_late_report_refused(self):
        original = fixture(2)
        with patch.object(study,'current',return_value=[original]):
            for games in ([],[fixture(1),original],[replace(original,home_goals=3)],
                          [original,replace(fixture(3),kickoff='2027-09-03T12:00:00-04:00')]):
                with patch.object(study,'load',return_value=games), self.assertRaises(ValueError):
                    study.extension(None)
            good = [original,fixture(3)]
            with patch.object(study,'load',return_value=good):
                self.assertEqual(good,study.extension(None))


class ResultsTests(TestCase):
    def test_every_available_even_checkpoint_matches_prior_study(self):
        records = read(study.OUT/'observations.csv')
        for year in (study.OLD,study.NEW):
            prior = read(ROOT/'phase3b'/f'{year}_observations.csv')
            expected = {(r['team'],r['games']):(r['date'],r['rank'],r['follow_date'],r['five_error'])
                        for r in prior if r['model']=='control'}
            actual = {(r['team'],r['policy'][5:]):(r['date'],r['rank'],r['follow_date'],r['move'])
                      for r in records if r['season']==year and r['mode']=='exact'
                      and int(r['policy'][5:])%2==0 and r['date']}
            self.assertEqual(actual,expected)

    def test_eligible_fields_and_frozen_reference(self):
        rows = [r for r in read(study.OUT/'positions.csv') if r['season']==study.NEW]
        prior = read(ROOT/'phase3b'/'reference.csv')
        self.assertEqual({r['team']:(r['full_rank'],r['fixed8']) for r in rows},
                         {r['team']:(r['full'],r['eligible']) for r in prior if r['model']=='control'})
        for key in study.METHODS:
            ranks = sorted(int(r[key]) for r in rows if r[key])
            self.assertEqual(ranks,list(range(1,len(ranks)+1)))

    def test_pairs_and_benchmark_use_only_completed_early_entrants(self):
        for year in (study.OLD,study.NEW):
            def records(file):
                return [r for r in read(study.OUT/(file+'.csv')) if r['season']==year]
            early = records('pilot')
            self.assertEqual(len(early),len({r['team'] for r in early}))
            pairs = [r for r in early if r['status']=='complete']
            summary = next(r for r in records('subsets') if r['policy']=='early')
            self.assertEqual(len(pairs),int(summary['pairs']))
            delta = sum((int(r['early_move'])<=10)-(int(r['eight_move'])<=10) for r in pairs)
            self.assertAlmostEqual(float(summary['gain_pp']),100*delta/len(pairs),places=3)
            cells = [r for r in records('cells') if r['supported']=='True']
            benchmark = records('benchmark')[0]
            n = sum(int(r['early']) for r in cells)
            self.assertEqual(n,int(benchmark['supported']))
            self.assertEqual(n,len(pairs))
            random = sum(float(r['random_pp'])*int(r['early']) for r in cells)/n
            self.assertAlmostEqual(random,float(benchmark['random_pp']),places=3)
            self.assertAlmostEqual(100*delta/n-random,float(benchmark['advantage_pp']),places=3)
