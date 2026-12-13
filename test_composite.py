import random
import unittest
from dataclasses import replace

from composite import Season, ranks, np
from elo import load


class CompositeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.games = load()
        cls.season = Season(cls.games)

    def test_permutations(self):
        rng = random.Random(134)
        base = self.season.scores()
        for _ in range(250):
            games = rng.sample(self.games, len(self.games))
            np.testing.assert_array_equal(Season(games).scores(), base)

    def test_sos(self):
        _, schedule = self.season.ppg(self.season.ones)
        for i,team in enumerate(self.season.names):
            opponents = [g.away if g.home == team else g.home for g in self.games
                         if team in (g.home,g.away)]
            values = []
            for opp in opponents:
                points = []
                for g in self.games:
                    if team in (g.home,g.away) or opp not in (g.home,g.away):
                        continue
                    margin = (g.home_goals-g.away_goals)*(1 if g.home==opp else -1)
                    points.append(3 if margin>0 else 1 if margin==0 else 0)
                values.append(np.mean(points) if points else 1)
            self.assertAlmostEqual(schedule[i],np.mean(values))

    def test_margins(self):
        big = [replace(g,home_goals=g.home_goals+10) if g.home_goals-g.away_goals>=5
               else g for g in self.games]
        np.testing.assert_allclose(Season(big).scores(),self.season.scores())

    def test_neutral(self):
        fest = Season([g for g in self.games if g.competition=='Fest'])
        np.testing.assert_allclose(fest.scores(bonus=0),fest.scores(bonus=60))

    def test_zero_weight(self):
        weights = self.season.ones.copy()
        weights[0]=0
        np.testing.assert_allclose(self.season.scores(weights),Season(self.season.games[1:]).scores())

    def test_independent_equations(self):
        s = self.season
        design = np.eye(s.n)[s.h]-np.eye(s.n)[s.a]
        _,mass,bt = s.components().T
        independent = np.linalg.lstsq(np.vstack((design,np.eye(s.n))),
            np.r_[np.clip(s.margin,-5,5)-.35*s.site,np.zeros(s.n)],rcond=None)[0]
        np.testing.assert_allclose(mass,independent,atol=1e-9)
        probs = 1/(1+np.exp(-design@bt-.075*np.log(10)*s.site))
        np.testing.assert_allclose(design.T@(s.actual-probs),bt,atol=1e-8)
