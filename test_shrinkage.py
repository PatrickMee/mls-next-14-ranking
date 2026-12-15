"""Reproduction, milestone handling and guardrails for Phase 3B."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import shrinkage as study
from calibrate import ledger
from common import read
from composite import Season, np
from dataclasses import replace


class StudyTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.games = study.current()

    def test_control_matches_review(self):
        expected = {r['team']:int(r['rank']) for r in read(study.ROOT/'v1'/'candidate_ranks.csv')}
        orders = study.fits(self.games)
        self.assertEqual(len(orders),13)
        self.assertEqual(orders['control'],expected)
        self.assertEqual(orders,study.fits(self.games[::-1]))
        for ranks in orders.values():
            self.assertEqual(set(ranks.values()),set(range(1,136)))

    def test_zero_strength_and_fitted_penalties(self):
        s = Season(self.games)
        raw = s.components()[:,0]
        for both in (False,True):
            np.testing.assert_allclose(raw,study.shrink_points(s,0,both))
        base = s.components()
        alt = s.components(penalty=4)
        for index,kind in [(1,'massey_4'),(2,'bt_4')]:
            changed = base.copy()
            changed[:,index] = alt[:,index]
            expected = study.ranks(study.combine(changed))
            np.testing.assert_array_equal(list(study.fits(self.games)[kind].values()),expected)

    def test_prior_is_pooled_and_excludes_head_to_head(self):
        # One win over B, and B draws C. Excluding A vs B leaves a field mean of 1.
        ab = replace(self.games[0],home='A',away='B',home_goals=2,away_goals=0)
        bc = replace(self.games[1],home='B',away='C',home_goals=1,away_goals=1)
        s = Season([ab,bc])
        self.assertAlmostEqual(study.shrink_points(s,2,True)[0],(3+2*1.25)/3)
        # For C, B's loss vs A remains and its prior is the 1.5 PPG of that match.
        self.assertAlmostEqual(study.shrink_points(s,2,True)[2],(1+2*1.25)/3)
        s = Season([ab])
        np.testing.assert_allclose(study.shrink_points(s,2,True),[2,1])

    def test_end_of_day_and_no_future_input(self):
        g = self.games[:4]
        fixtures = [replace(x,home='A',away='B',kickoff=f'2026-10-0{d}T12:00:00+00:00')
                    for x,d in zip(g,[1,2,2,3])]
        snapshots = study.replay(fixtures)
        self.assertIsNone(study.at_count(snapshots,'A',2))
        self.assertEqual(study.at_count(snapshots,'A',3).date,'2026-10-02')
        self.assertEqual(study.replay(fixtures[:3]), snapshots[:2])
        self.assertEqual(study.restrict({'A':1,'B':2,'C':3},{'B','C'}),{'B':1,'C':2})

    def test_checkpoint_populations_and_coverage(self):
        self.assertEqual(len(ledger(study.OLD)),1608)
        historical=read(study.OUT/'2025-26_metrics.csv')
        self.assertEqual(len(historical),65)
        self.assertTrue(all(r['followups']=='132' for r in historical))
        for season in (study.OLD,study.NEW):
            obs=read(study.OUT/f'{season}_observations.csv')
            samples=Counter((o['team'],o['date'],o['follow_date'],o['field']) for o in obs)
            self.assertEqual(set(samples.values()),{13})
        cutoffs=read(study.OUT/'2026-27_eligibility.csv')
        self.assertEqual([int(r['dec13']) for r in cutoffs],[135,134,132,122,106])

    def test_provisional_filter_does_not_refit(self):
        frozen = read(study.OUT/'reference.csv')
        for model in ('control','both_2'):
            rows=[r for r in frozen if r['model']==model]
            self.assertEqual(sum(bool(r['eligible']) for r in rows),132)
            by_team={r['team']:r for r in rows}
            self.assertEqual(by_team['San Jose Earthquakes']['eligible'],'')
            self.assertEqual(by_team['Silicon Valley Soccer Academy']['eligible'],'11')
        self.assertEqual(by_team['San Jose Earthquakes']['full'],'4')
        self.assertEqual(by_team['LA Galaxy']['eligible'],'16')
        self.assertTrue(all(int(r['full'])-int(r['display'])==int(r['display_gain'])
                            for r in read(study.OUT/'team_effects.csv')))

    def test_followup_guards_and_five_games(self):
        with TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'reference.csv').write_bytes((study.OUT/'reference.csv').read_bytes())
            with patch.object(study,'OUT',root):
                with patch.object(study,'load',side_effect=[self.games,self.games[:-1]]):
                    with self.assertRaisesRegex(ValueError,'baseline'):
                        study.followup(None)
                fake = [replace(self.games[0],match_id=f'test{i}',kickoff=f'2027-01-0{i}T10:00:00+00:00')
                        for i in range(1,7)]
                with patch.object(study,'load',side_effect=[self.games,self.games+fake]):
                    summary = study.followup(None)
                self.assertEqual([r['evaluated'] for r in summary],[2,2])
                self.assertTrue(all(r['pending']==133 and r['skipped']==0 for r in summary))
                completed = [r for r in read(root/'followup.csv') if r['follow_date']]
                self.assertEqual(len(completed),4)
                self.assertTrue(all(r['follow_date']=='2027-01-05' for r in completed))

                fake[-1] = replace(fake[-1],kickoff=fake[-2].kickoff)
                with patch.object(study,'load',side_effect=[self.games,self.games+fake]):
                    summary = study.followup(None)
                self.assertTrue(all(r['evaluated']==0 and r['skipped']==2 for r in summary))
                (root/'reference.csv').write_text('changed')
                with patch.object(study,'load',side_effect=[self.games,self.games]):
                    with self.assertRaisesRegex(ValueError,'reference'):
                        study.followup(None)
