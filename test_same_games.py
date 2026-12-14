import unittest

from same_games import (ROOT, Season, fit_margin, flight_cap, flight_places,
                        frozen_games, halves, np, orders, ranks)


class SameGamesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Season(frozen_games(ROOT/'results.csv'))

    def test_control_and_ablation(self):
        s = self.s
        out,_ = orders(s,s.ones)
        np.testing.assert_array_equal(out['composite'],s.order())
        np.testing.assert_array_equal(out['our_massey'],ranks(s.components()[:,1]))
        np.testing.assert_array_equal(out['half_margin'],s.order(blend=np.array([.25,.5,.25])))
        for vec in out.values():
            self.assertEqual(sorted(vec),list(range(1,s.n+1)))

    def test_independent_margin_fit(self):
        s = self.s
        d = np.eye(s.n)[s.h]-np.eye(s.n)[s.a]
        design = np.vstack((d,np.eye(s.n)))
        goals = np.r_[np.clip(s.margin,-6,6)-.25*s.site, np.zeros(s.n)]
        independent = np.linalg.lstsq(design,goals,rcond=None)[0]
        actual = fit_margin(s,s.ones,s.laplacian(s.ones),6,.25,1.)
        np.testing.assert_allclose(actual,independent,atol=1e-9)

    def test_splits(self):
        s = self.s
        for paired in (False,True):
            for left,right in halves(s,4,paired):
                np.testing.assert_array_equal(left+right,s.ones)
                self.assertEqual(left@right,0)
                for w in (left,right):
                    self.assertGreaterEqual(min(s.total(w,w)),2)
                    if not paired:
                        self.assertEqual((w.sum(),w@s.site), (440,368))
                if paired:
                    seen = {}
                    for k,(i,j) in enumerate(zip(s.h,s.a)):
                        key = tuple(sorted((i,j)))
                        self.assertEqual(seen.setdefault(key,left[k]),left[k])

    def test_physical_half(self):
        s = self.s
        w,_ = next(halves(s,1))
        sub = Season([g for g,keep in zip(s.games,w) if keep])
        a,at = orders(s,w)
        b,bt = orders(sub,sub.ones)
        for key in a:
            np.testing.assert_array_equal(a[key],b[key])
        np.testing.assert_array_equal(at,bt)

    def test_caps_and_tie_anchors(self):
        self.assertEqual([flight_cap(x) for x in [5.99,6,8.99,9]], [3,5,5,6])
        s = self.s
        scores = -np.arange(s.n,dtype=float)
        scores[:3] = [1,.96,.92]
        _,shared = flight_places(s,s.ones,scores)
        self.assertEqual(shared[:3].tolist(),[1,1,3])
        # Equal records and goal difference qualify for the wider tie rule.
        _,shared = flight_places(s,s.ones*0,scores)
        self.assertEqual(shared[:3].tolist(),[1,1,1])
