from unittest import TestCase
from tempfile import TemporaryDirectory
from pathlib import Path
import json

from common import read
from eligibility_weekly import compare, report, OUT, run


class WeeklyStudyTests(TestCase):
    def setUp(self):
        self.launch = read(OUT/'open_at_launch.csv')
        self.pilot = [dict(team=r['Team'], date=r['Early entry date'], count=r['Early entry at game'],
                     early_move=r['Absolute movement in places'],eight_move='',
                     launch_status='partial' if r['Absolute movement in places'] else 'pending',
                     status='partial' if r['Absolute movement in places'] else 'pending') for r in self.launch]

    def test_closed_pair_and_new_entrant(self):
        self.pilot[0].update(status='complete',eight_move='10')
        rows = compare(self.launch,self.pilot+[dict(launch_status='new')])
        self.assertEqual(len(rows),24)
        text = report(rows,'test','test')
        self.assertIn('| Total | 1 | 13 | 10 | 0/1 | 1/1 |',text)

    def test_missing_and_changed_results_rejected(self):
        with self.assertRaises(ValueError):
            compare(self.launch,self.pilot[:-1])
        self.pilot[0]['early_move']='999'
        with self.assertRaises(ValueError):
            compare(self.launch,self.pilot)

    def test_unverified_release(self):
        with TemporaryDirectory() as folder:
            p=Path(folder)
            (p/'results.csv').write_text('kickoff\n2026-12-13\n')
            (p/'updates.jsonl').write_text(json.dumps(dict(season='2026-27',files={'results.csv':'wrong'})))
            with self.assertRaisesRegex(ValueError,'audit'):
                run(p)

    def test_only_verified_late_additions_use_receipt_date(self):
        from hashlib import sha256
        from unittest.mock import patch
        from eligibility_weekly import late_reports
        with TemporaryDirectory() as temp:
            path = Path(temp)/'results.csv'
            base = b'match_id,kickoff\na,2026-12-13\n'
            path.write_bytes(base + b'b,2026-12-13\n')
            digest = sha256(base).hexdigest()
            first = dict(games=1,through='2026-12-13',files={'results.csv':digest})
            second = dict(first,games=2,added=['b'],late=['b'],saved='2026-12-18T03:28:00+00:00',
                          files={'results.csv':sha256(path.read_bytes()).hexdigest()})
            with patch('eligibility_weekly.DIGEST',digest):
                self.assertEqual(late_reports(path,read(path),[first,second]),{'b':'2026-12-18'})
                for change in [dict(late=[]),dict(added=['a']),dict(saved='2026-12-13T23:00:00+00:00')]:
                    with self.assertRaises(ValueError):
                        late_reports(path,read(path),[first,dict(second,**change)])
                path.write_bytes(path.read_bytes().replace(b'a,',b'c,'))
                with self.assertRaisesRegex(ValueError,'prefix'):
                    late_reports(path,read(path),[first,second])
