"""Check the preview against the published national table and ledger."""
import json
import unittest

import cohort
from common import ROOT, read


class PreviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = cohort.select().folder
        source = (ROOT/'preview'/'data.js').read_text()
        cls.teams = json.loads(source.removeprefix('const DATA = ').strip().removesuffix(';'))['teams']

    def test_ranks_and_history(self):
        table = read(self.folder/'composite.csv')
        self.assertEqual(len(self.teams),len(table))
        for row in table:
            t = self.teams[row['team_id']]
            self.assertEqual(t['rank'], int(row['rank']))
            self.assertEqual(t['trend'][-1]['rank'],t['rank'])
            self.assertEqual(len(t['matches']),int(row['games']))

    def test_scores_and_sources(self):
        expected = set()
        for row in read(self.folder/'results.csv'):
            for a,b in [('home','away'), ('away','home')]:
                expected.add((row[a],row[b],row['kickoff'][:10],int(row[a+'_goals']),
                              int(row[b+'_goals']),row['source_url']))
        actual = {(t['team'],self.teams[g['opponent']]['team'],g['date'],g['gf'],g['ga'],g['source'])
                  for t in self.teams.values() for g in t['matches']}
        self.assertEqual(actual,expected)
