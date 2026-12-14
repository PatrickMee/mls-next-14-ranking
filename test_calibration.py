import unittest
from collections import Counter
from statistics import mean

from calibrate import OUT, ledger, Season, read, band, correction, update_prob
from calibration_followup import compare


class CalibrationTests(unittest.TestCase):
    def test_cutoffs_and_exact_five(self):
        cases=read(OUT/'outcomes.csv')
        for year,cutoff in [('2025-26','2025-12-31'),('2026-27','2026-11-15')]:
            games=ledger(year)
            before=Season([g for g in games if g.date<=cutoff])
            start=dict(zip(before.names,before.order()))
            rows=[r for r in cases if r['cutoff']==cutoff and r['horizon']=='5']
            for end in {r['end'] for r in rows}:
                after=Season([g for g in games if g.date<=end])
                rank=dict(zip(after.names,after.order()))
                counts=Counter(t for g in games if cutoff<g.date<=end for t in (g.home,g.away))
                for r in rows:
                    if r['end']==end:
                        t=r['team']
                        self.assertEqual(counts[t],5)
                        self.assertEqual(abs(rank[t]-start[t]),int(r['movement']))
                        self.assertEqual(int(r['stable']),int(r['movement'])<=10)

    def test_schedules_and_missing_fest(self):
        old=[r for r in read(OUT/'features.csv') if r['season']=='2025-26']
        self.assertEqual(len(old),6*132)
        self.assertEqual(len({r['fold'] for r in old}),8)
        self.assertEqual({r['confidence'] for r in old},{'Very low','Low'})

    def test_earlier_only_correction(self):
        cases=[r for r in read(OUT/'checks.csv') if r['test']=='current' and r['horizon']=='5']
        early=[r for r in cases if r['end']<='2026-11-15' and r['cutoff']=='2026-10-18']
        late=[r for r in cases if r['cutoff']=='2026-11-15']
        for r in early+late:
            r['position']=float(r['position'])
        shift=correction(early,'position')
        self.assertEqual((len(early),len(late)),(47,51))
        self.assertAlmostEqual(mean(update_prob(r['position'],shift) for r in early),
                               mean(int(r['stable']) for r in early))
        for r in late:
            self.assertGreater(r['end'],'2026-11-15')
            self.assertAlmostEqual(float(r['adjusted']),update_prob(r['position'],shift),places=5)
        self.assertEqual(sum(int(r['stable']) for r in late),31)

    def test_frozen_followup(self):
        ref=read(OUT/'reference.csv')
        self.assertEqual(len(ref),134)
        for r in ref:
            self.assertEqual(band(float(r['adjusted'])),r['adjusted_band'])
        outcomes=[dict(team=r['team'],rank=r['rank'],confidence=r['evidence'],abs_move_5='')
                  for r in ref]
        outcomes[0]['abs_move_5']=10
        outcomes[1]['abs_move_5']=11
        group=next(r for r in compare(ref,outcomes) if r['band']=='All')
        self.assertEqual(group['reached_five'],2)
        self.assertEqual(group['actual'],.5)
        outcomes[0]['rank']=2
        with self.assertRaises(ValueError):
            compare(ref,outcomes)
