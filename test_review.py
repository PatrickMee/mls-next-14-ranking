import unittest
from collections import Counter

from common import read
from elo import load
from review_registry import BASE, REVIEW, evidence, deduplicate, reconcile, check_side
from review_models import eligible, fit, SCENARIOS


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = evidence()
        cls.entries,cls.fest,cls.games,cls.links = reconcile(cls.data)
        cls.ids = {r['team']:r for r in cls.entries if r['division']=='HD'
                   and r['competition_age']=='U13'}

    def test_append_only(self):
        path = REVIEW/'candidate.csv'
        self.assertTrue(path.read_bytes().startswith((BASE/'results.csv').read_bytes()))
        self.assertEqual(load(path),sorted(eligible(self.games,self.links,'candidate'),
                                         key=lambda g:(g.time,g.match_id)))
        self.assertEqual(len(load(BASE/'results.csv')),881)
        self.assertEqual(len({r['event_id'] for r in self.links.values()}),896)

    def test_club_and_entry_distinction(self):
        by_id = {r['squad_id']:r for r in self.entries}
        for left,right in [(6165,9529),(6513,47327)]:
            self.assertEqual(by_id[left]['organisation_id'],by_id[right]['organisation_id'])
            self.assertNotEqual(by_id[left]['team_id'],by_id[right]['team_id'])
        self.assertEqual(by_id[6014]['team_id'],by_id[6015]['team_id'])
        self.assertEqual(by_id[6015]['competition_age'],'U14')
        self.assertEqual(by_id[6015]['natural_age'],'U13')
        self.assertEqual(by_id[6014]['competition_age'],'U13')
        self.assertEqual(by_id[6015]['status'],'playing up')
        self.assertTrue(by_id[6015]['age_evidence'].startswith('https://www.sjearthquakes.com/'))
        self.assertEqual(len({r['entry_id'] for r in self.entries}),len(self.entries))
        for link in self.links.values():
            self.assertNotIn(6015,(link['home_squad_id'],link['away_squad_id']))

    def test_legacy_ids_kept(self):
        original = {r['team']:r for r in read(BASE/'composite.csv')}
        for team,row in original.items():
            for key in ('club_id','cohort_id','team_id'):
                self.assertEqual(row[key],self.ids[team][key])
        self.assertEqual(len(original),134)

    def test_every_showcase_decision(self):
        self.assertEqual(len(self.fest),416)
        self.assertEqual(len({r['event_id'] for r in self.fest}),416)
        self.assertEqual(sum('|' in r['feeds'] for r in self.fest),48)
        self.assertEqual(sum(r['included'] for r in self.fest),158)
        self.assertEqual(len(read(REVIEW/'fest.csv')),len(self.fest))
        for r in self.fest:
            if r['included']:
                self.assertEqual((r['home_division'],r['away_division']),('HD','HD'))
                self.assertIsNotNone(r['away_goals'])
                self.assertIsNotNone(r['home_goals'])
            else:
                self.assertIn(r['decision'],['no score','crossover','Academy only','RSL B review'])

    def test_conflicting_duplicate_and_source_errors(self):
        m = self.data['mirror'][0]
        with self.assertRaisesRegex(ValueError,'Conflicting fixture'):
            deduplicate([m,dict(m,homeScore=999)])
        source = self.data['showcase'][0]
        lookup = {r['squad_id']:r for r in self.entries if r['competition']=='Fest'}
        with self.assertRaisesRegex(ValueError,'Wrong entry'):
            check_side(dict(source,home_organisation_id=-1),'home',lookup,'Fest','U13')
        with self.assertRaisesRegex(ValueError,'Outside entry'):
            check_side(dict(source,start_time='2027-12-12T12:00:00Z'),'home',lookup,'Fest','U13')
        with self.assertRaisesRegex(ValueError,'Wrong entry'):
            check_side(source,'home',lookup,'Fest','U14')

    def test_control_and_candidate_rankings(self):
        original = read(BASE/'composite.csv')
        for label in SCENARIOS:
            games = eligible(self.games,self.links,label)
            rows = fit(games,self.ids,full=False)
            saved = read(REVIEW/(label+'_ranks.csv'))
            self.assertEqual(len(rows),len(saved))
            for r,s in zip(rows,saved):
                for key,v in r.items():
                    self.assertEqual(str(v),s[key])
            if label=='control':
                for published,replayed in zip(original,saved):
                    for k in published.keys() & replayed.keys():
                        self.assertEqual(published[k],replayed[k])

    def test_coverage_grades(self):
        table = {r['team']:r for r in read(REVIEW/'candidate_ranks.csv')}
        self.assertEqual(table['San Jose Earthquakes']['confidence'],'Very low')
        self.assertEqual(table['LA Galaxy']['fest'],'4')
        self.assertNotIn('Real Salt Lake B',table)
        self.assertEqual(Counter(g.competition for g in load(REVIEW/'candidate.csv')),
                         {'league':736,'Fest':158})
        for name,r in table.items():
            if name=='San Jose Earthquakes':
                continue
            old = next(t for t in read(BASE/'composite.csv') if t['team']==name)
            self.assertEqual(r['outside_conferences'],old['outside_conferences'])
            self.assertEqual(r['indirect_opponents'],old['indirect_opponents'])
