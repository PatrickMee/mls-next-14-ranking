"""Guard the season boundary, score ledger, append-only snapshots and release transaction."""
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import shutil

import cohort
from common import read
from elo import load
from review_registry import REVIEW, SEASON, unique
from weekly import (DEST, FILES, LOG, digest, eligibility, extend, install,
                    previous_state, refresh, render_layout, status)
from weekly_feeds import valid_score


class WeeklyTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.games = load(REVIEW/'candidate.csv')
        cls.links = unique(read(REVIEW/'match_links.csv'),'match_id')
        cls.linked = {g.match_id:{k:v for k,v in cls.links[g.match_id].items() if k!='match_id'}
                      for g in cls.games}

    def test_threshold_reset_and_duplicate_dates(self):
        self.assertEqual([status(i) for i in [0,1,7,8]],['tracked','provisional','provisional','ranked'])
        year2 = cohort.select('2027-28')
        names = {n for g in self.games for n in [g.home,g.away]}
        self.assertTrue(all(c==0 for c in eligibility(names,[],year2).values()))
        with self.assertRaisesRegex(ValueError,'outside'):
            eligibility(names,self.games[:1],year2)
        with self.assertRaisesRegex(ValueError,'Duplicate kickoff'):
            eligibility(names,self.games[:1]*2,SEASON)
        with self.assertRaisesRegex(ValueError,'Unregistered'):
            eligibility({},self.games[:1],SEASON)

    def test_correction_missing_reassignment_duplicates(self):
        g = self.games[0]
        corrected = replace(g,home_goals=g.home_goals+1)
        key = g.match_id
        for games,links,reason in [
                ([corrected],{key:self.linked[key]},'revision'),
                ([],{},'Missing game'),
                ([g],{key:dict(self.linked[key],home_team_id='other')},'Identity'),
                ([g,g],{},'Duplicate')]:
            with self.assertRaisesRegex(ValueError,reason):
                extend([g],games,links,self.links)
        for score in [None,-1,True]:
            with self.assertRaisesRegex(ValueError,'score'):
                valid_score(dict(id=1,completed=True,home_score=score,away_score=0))

    def test_late_report_appends(self):
        old = self.games[1:]
        updated,added=extend(old,self.games,self.linked,self.links)
        self.assertEqual(updated[:-1],old)
        self.assertEqual(added,self.games[:1])

    def test_first_and_latest_snapshot(self):
        logs,path,_=previous_state(DEST)
        self.assertTrue(path.read_bytes().startswith((REVIEW/'candidate.csv').read_bytes()))
        self.assertEqual(len(load(path)),logs[-1]['games'])
        history=read(DEST/'history.csv')
        snapshots = [e for e in logs if e.get('kind')!='layout']
        self.assertEqual(len(history),sum(e['teams'] for e in snapshots))
        for before,after in zip(logs,logs[1:]):
            if after.get('kind')=='layout':
                self.assertGreater(after['saved'],before['saved'])
                self.assertFalse(any(r['saved']==after['saved'] for r in history))
                expected = dict(before,kind='layout',saved=after['saved'],added=[],late=[],academy_revisions=[],
                                files={**before['files'],'index.html':after['files']['index.html']})
                self.assertEqual(after,expected)
        for log in snapshots:
            rows=[r for r in history if r['saved']==log['saved']]
            self.assertEqual(len(unique(rows,'team_id')),log['teams'])
            self.assertEqual(sum(int(r['counted']) for r in rows),2*log['games'])
            self.assertEqual([int(r['rank']) for r in rows if r['rank']],list(range(1,log['ranked']+1)))
            for r in rows:
                self.assertEqual(bool(r['rank']),int(r['counted'])>=8)
                self.assertGreaterEqual(int(r['played']),int(r['counted']))
        initial={r['team']:r for r in history if r['saved']==logs[0]['saved']}
        self.assertEqual(initial['Silicon Valley Soccer Academy']['rank'],'11')
        self.assertEqual(initial['LA Galaxy']['counted'],'18')
        self.assertEqual(initial['San Jose Earthquakes']['rank'],'')

    def test_layout_only_is_idempotent(self):
        with TemporaryDirectory() as temp:
            folder=Path(temp)/'family'
            shutil.copytree(DEST,folder)
            before=previous_state(folder)[0]
            updated=(folder/'index.html').read_text()+'\n'
            with patch('weekly.ui.standalone',return_value=updated):
                render_layout(folder)
                render_layout(folder)
            after=previous_state(folder)[0]
            self.assertEqual(after[:-1],before)
            self.assertEqual(after[-1]['kind'],'layout')
            self.assertEqual((folder/'index.html').read_text(),updated)
            for f in FILES:
                if f!='index.html':
                    self.assertEqual(digest(folder/f),digest(DEST/f))

    def test_another_refresh_preserves_prior_bytes(self):
        with TemporaryDirectory() as temp:
            folder=Path(temp)/'family'
            shutil.copytree(DEST,folder)
            audits,path,_=previous_state(folder)
            now=datetime.fromisoformat(audits[-1]['saved'])
            receipt=load(path),{r['match_id']:{k:v for k,v in r.items() if k!='match_id'}
                for r in read(folder/'match_links.csv')},read(folder/'fest.csv'),audits[-1]['sources']
            with self.assertRaisesRegex(ValueError,'Stale'):
                refresh(receipt,now,folder)
            item=refresh(receipt,now+timedelta(seconds=1),folder)
            self.assertEqual(item['added'],[])
            for f in ['results.csv','history.csv',LOG]:
                self.assertTrue((folder/f).read_bytes().startswith((DEST/f).read_bytes()))
            self.assertEqual(len(previous_state(folder)[0]),len(audits)+1)
            (folder/'results.csv').write_text('edited')
            with self.assertRaisesRegex(ValueError,'changed'):
                previous_state(folder)

    def test_failed_install_restores_original(self):
        with TemporaryDirectory() as temp:
            folder=Path(temp)/'family'
            stage=Path(temp)/'stage'
            shutil.copytree(DEST,folder)
            stage.mkdir()
            (stage/'results.csv').write_text('test')
            with self.assertRaises(FileNotFoundError):
                install(stage,folder)
            for f in (*FILES,LOG):
                self.assertEqual(digest(folder/f),digest(DEST/f))
