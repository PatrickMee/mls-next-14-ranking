"""Offline checks of the Phase 4 candidate display, independent of the public site."""
import unittest
from collections import Counter

from common import read
from family_preview import MINIMUM, OUT, REVIEW, build, bundle, positions


class FamilyPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build()
        cls.teams = cls.data['teams']

    def test_rebuild(self):
        self.assertEqual(bundle(self.data), (OUT/'data.js').read_text(encoding='utf-8'))

    def test_display_matches_frozen_december_reference(self):
        by_id = {t['team']: t for t in self.teams.values()}
        reference = read(REVIEW.parent/'phase3b'/'reference.csv')
        for r in reference:
            if r['model']=='control':
                self.assertEqual(by_id[r['team']]['rank'], int(r['eligible']) if r['eligible'] else None)
        guests = {t['team']:t['games'] for t in self.teams.values() if not t['rank']}
        self.assertEqual(guests, {'San Jose Earthquakes':4,'Sacramento Republic FC':7,'Austin FC':6})
        self.assertEqual(by_id['San Jose Earthquakes']['playingUp'], 'U14')
        self.assertEqual(by_id['LA Galaxy']['fest'],4)
        self.assertEqual(by_id['Silicon Valley Soccer Academy']['rank'],11)
        for t in self.teams.values():
            if not t['rank']:
                for k in ('bt','points_rank','massey','elo','band','difficulty','withoutFest'):
                    self.assertIsNone(t.get(k))

    def test_history(self):
        fields = {}
        for t in self.teams.values():
            self.assertEqual(t['rank'],t['trend'][-1]['rank'])
            for p in t['trend']:
                self.assertEqual(p['games'],sum(m['date']<=p['date'] for m in t['matches']))
                self.assertEqual(p['games']>=MINIMUM,p['rank'] is not None)
                fields.setdefault(p['date'],[]).append(p)
        for rows in fields.values():
            ranks = sorted(r['rank'] for r in rows if r['rank'])
            self.assertEqual({r['field'] for r in rows},{len(ranks)})
            self.assertEqual(ranks,list(range(1,len(ranks)+1)))

    def test_counted_and_held(self):
        ledger = {r['match_id']:r for r in read(REVIEW/'candidate.csv')}
        ids = Counter()
        held = Counter()
        for t in self.teams.values():
            self.assertEqual(t['played'],t['games']+sum(g['played'] for g in t['omitted']))
            for g in t['matches']:
                ids[g['id']] += 1
                row = ledger[g['id']]
                side = 'home' if row['home']==t['team'] else 'away'
                other = 'away' if side=='home' else 'home'
                self.assertEqual(row[side],t['team'])
                self.assertEqual(self.teams[g['opponent']]['team'],row[other])
                self.assertEqual((g['gf'],g['ga']),(int(row[side+'_goals']),int(row[other+'_goals'])))
                self.assertEqual(g['source'],row['source_url'])
            for g in t['omitted']:
                self.assertNotIn(g['id'],ledger)
                self.assertTrue(g['reason'] and g['source'])
                self.assertEqual(g['played'],'gf' in g)
                held[g['played']]+=1
        self.assertEqual(ids,Counter({k:2 for k in ledger}))
        self.assertEqual(held,Counter({True:28,False:16}))

    def test_threshold(self):
        counts = dict(A=7,B=8,C=0,D=1,E=10)
        self.assertEqual(positions(counts,{k for k,v in counts.items() if v>=MINIMUM}),{'B':1,'E':2})
