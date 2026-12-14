"""Rollover exercises use fictional clubs and temporary directories only."""
import json
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from datetime import date, datetime
from io import StringIO
from itertools import combinations
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest.mock import patch

import cohort
import rank
import refresh
from common import ROOT, read, write
from elo import Game, replay


def feed(spec, names):
    """Return a small round robin in the mirror's format. Reuse IDs each season."""
    games = []
    matches = []
    for i, (a, b) in enumerate(combinations(names, 2), 1):
        match = dict(id=f'homegrown__{i}', homeTeam=a, awayTeam=b,
                     homeScore=i % 4, awayScore=i % 3, division='Test',
                     competition='League', date=f'09/{i:02}/{spec.year%100}',
                     time='10:00 AM PDT')
        matches.append(match)
        games.append(Game(match['id'], f'{spec.year}-09-{i:02}T10:00:00-07:00', a, b,
                          match['homeScore'], match['awayScore'], 'home', 'league',
                          'Test', 'Test', spec.league+'test'))
    standings = [dict(team=n, wins=t.w, ties=t.d, losses=t.l, goalsFor=t.gf, goalsAgainst=t.ga)
                 for n,t in replay(games).items()]
    data = dict(dataStatus=dict(season=spec.season, completedMatchCount=len(matches)),
                ageGroup=spec.age, conference='Test', league=dict(key='homegrown'),
                standingsView=dict(standings=standings), matches=matches)
    places = dict(hd={n:dict(conference='Test') for n in names})
    fest = dict(age=spec.age, event=dict(year=spec.year), updatedAt='test',
                brackets=[dict(nick='hdshowcase', matchCount=0, groups=[])])
    return {spec.league.rstrip('/'):f'<a href="{spec.league}test">',
            spec.league+'test':'<script id="page-slice">'+json.dumps(data)+'</script>',
            refresh.PLACES:json.dumps(places), refresh.FEST+spec.age:json.dumps(fest)}


def import_feed(spec, pages):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(spec.year, 10, 1, tzinfo=tz)
    with patch('refresh.datetime', Clock):
        refresh.refresh(pages.__getitem__, spec)


class CohortTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        copyfile(ROOT/'cohort.json', self.base/'cohort.json')
        self.first, self.second = cohort.campaigns(self.base)[:2]
        self.original = [dict(club_id=k, team='Club '+k, conference='Test',
                              continuity='new', predecessors='', evidence='') for k in 'abcd']
        write(self.first.directory/'clubs.csv', self.original)
        self.before = feed(self.first, [r['team'] for r in self.original])
        self.after = feed(self.second, ['Renamed', 'Club b', 'Merged', 'New', 'Other'])
        self.file = self.second.directory/'clubs.csv'
        out = redirect_stdout(StringIO())
        out.__enter__()
        self.addCleanup(out.__exit__, None, None, None)

    def approve(self):
        cohort.propose(self.second, refresh.discover(self.second, self.after.__getitem__))
        rows = read(self.second.directory/'clubs.proposed.csv')
        for r in rows:
            if r['team']=='Renamed':
                r.update(continuity='rename', club_id='a', evidence='https://example.org/name')
            elif r['team']=='Merged':
                r.update(continuity='merger', club_id='cd', predecessors='c|d',
                         evidence='https://example.org/merger')
            elif r['team']!='Club b':
                r.update(continuity='new', club_id=r['team'].lower())
        write(self.file, rows)

    def test_generation_and_team_keys(self):
        self.assertEqual(self.first.identity('svsa'), dict(club_id='svsa', birth_year=2014,
                         cohort_id='svsa-2014', team_id='svsa-2014-2026-27'))
        generations = {s.identity('svsa')['cohort_id'] for s in cohort.campaigns(self.base)}
        self.assertEqual(generations, {'svsa-2014'})
        self.assertEqual(self.second.identity('svsa')['team_id'], 'svsa-2014-2027-28')
        self.assertNotEqual(replace(self.first, birth_year=2015).identity('svsa')['cohort_id'],
                            self.first.identity('svsa')['cohort_id'])

    def test_published_birth_year_locked(self):
        import_feed(self.first, self.before)
        rank.build(self.first)
        path = self.base/'cohort.json'
        config = json.loads(path.read_text())
        config.update(id='homegrown-2015', birth_year=2015)
        path.write_text(json.dumps(config))
        with self.assertRaisesRegex(ValueError, 'Conflicting birth_year'):
            cohort.publish(self.base)

    def test_identity_upgrade_keeps_previous_snapshots(self):
        import_feed(self.first, self.before)
        rank.build(self.first)
        path = self.base/'cohort_history.csv'
        expected = path.read_bytes()
        old = [{k:v for k,v in row.items() if k not in ('team_id','cohort_id','birth_year')}
               for row in read(path)]
        write(path, old)
        cohort.publish(self.base)
        self.assertEqual(expected, path.read_bytes())
        tampered = read(path)
        tampered[0]['team_id'] = 'different-2014-2026-27'
        write(path, tampered)
        with self.assertRaisesRegex(ValueError, 'history would change'):
            cohort.publish(self.base)

    def test_rollover(self):
        import_feed(self.first, self.before)
        self.assertTrue(rank.build(self.first))
        saved = {n:(self.base/n).read_bytes() for n in
                 ('results.csv','ranking_history.csv','rankings.html','national.csv')}
        self.approve()
        import_feed(self.second, self.after)
        self.assertTrue(rank.build(self.second))
        games, _ = cohort.read_season(self.second)
        fresh = replay(games)
        self.assertEqual(len(games), 10)
        for r in read(self.second.folder/'national.csv'):
            self.assertEqual(float(r['elo']), round(fresh[r['team']].rating, 2))
            self.assertEqual(int(r['played']), 4)
        for n, content in saved.items():
            self.assertEqual((self.base/n).read_bytes(), content)
        summary = read(self.base/'cohort_seasons.csv')
        self.assertEqual([(r['team'],r['age'],r['field']) for r in summary if r['club_id']=='a'],
                         [('Club a','U13','4'),('Renamed','U14','5')])
        self.assertEqual([r['team_id'] for r in summary if r['cohort_id']=='a-2014'],
                         ['a-2014-2026-27','a-2014-2027-28'])
        self.assertEqual(len({r['team_id'] for r in summary}),len(summary))
        self.assertEqual([r['age'] for r in summary if r['cohort_id']=='cd-2014'], ['U14'])
        for spec in (self.first, self.second):
            ids = {r['team']:r['team_id'] for r in summary if r['season']==spec.season}
            for filename in ('composite.csv','national.csv','history.csv'):
                for row in read(spec.folder/filename):
                    self.assertEqual(row['team_id'], ids[row['team']])
                    if filename=='history.csv':
                        self.assertEqual(row['opponent_team_id'], ids[row['opponent']])
        self.assertEqual([r['age'] for r in summary if r['club_id']=='c'], ['U13'])
        self.assertEqual(cohort.select(base=self.base), self.second)
        self.assertIn('seasons/2027-28/rankings.html', (self.base/'index.html').read_text())
        self.assertIn('../../cohort.html', (self.second.folder/'rankings.html').read_text())
        history = (self.base/'cohort_history.csv').read_bytes()
        cohort.publish(self.base)
        self.assertEqual((self.base/'cohort_history.csv').read_bytes(), history)
        self.original[0]['club_id']='different'
        write(self.first.directory/'clubs.csv', self.original)
        with self.assertRaises(ValueError):
            cohort.publish(self.base)
        self.assertEqual((self.base/'cohort_history.csv').read_bytes(), history)

    def test_wrong_season_or_age_stops_import(self):
        self.approve()
        good = self.after[self.second.league+'test']
        for wrong in (good.replace('2027-28','2026-27'),good.replace('U14','U13'),
                      good.replace('homegrown','academy')):
            self.after[self.second.league+'test']=wrong
            with self.assertRaisesRegex(ValueError,'Wrong league'):
                import_feed(self.second, self.after)
            self.assertFalse((self.second.folder/'results.csv').exists())

    def test_unreviewed_mapping_and_conflicts(self):
        cohort.propose(self.second, refresh.discover(self.second, self.after.__getitem__))
        rows = read(self.second.directory/'clubs.proposed.csv')
        self.assertEqual([r['club_id'] for r in rows if r['continuity']=='returning'], ['b'])
        write(self.file, rows)
        with self.assertRaisesRegex(ValueError, 'identity'):
            cohort.roster(self.second)
        for edits in [dict(continuity='rename',club_id='a'), dict(continuity='new',club_id='a'),
                      dict(continuity='returning',club_id='c'),
                      dict(continuity='merger',club_id='z',predecessors='c|x',
                           evidence='https://example.org/merger')]:
            write(self.file,[dict(self.original[0],team='Other',**edits)])
            with self.assertRaises(ValueError):
                cohort.roster(self.second)

    def test_dates_and_scope(self):
        pick = lambda day: cohort.select(refresh=True, base=self.base, today=date.fromisoformat(day))
        self.assertEqual(pick('2027-06-30'), self.first)
        self.assertEqual(pick('2027-07-01'), self.second)
        with self.assertRaises(ValueError):
            pick('2031-07-01')
        import_feed(self.first, self.before)
        games, clubs = cohort.read_season(self.first)
        for bad in [replace(games[0],kickoff='2027-08-01T12:00:00+00:00'),
                    replace(games[0],source_url=self.second.league+'test'),
                    replace(games[0],home='Unknown')]:
            with self.assertRaises(ValueError):
                cohort.check_games(self.first, [bad], clubs)
