"""How much does the national composite depend on recorded Fest games?"""
from collections import defaultdict
from statistics import mean

import numpy as np
from common import ROOT, write


def audit(s, samples=50):
    """Remove a team's Fest games, then its league opponents' Fest games separately."""
    fest = np.array([g.competition == 'Fest' for g in s.games])
    league_games, direct, rivals = (defaultdict(set) for _ in range(3))
    for k, (i, j) in enumerate(zip(s.h, s.a)):
        for team, other in ((i, j), (j, i)):
            if fest[k]:
                direct[team].add(k)
            else:
                rivals[team].add(other)
                league_games[team].add(k)

    base = s.order()
    alternate = s.order(schedule=.675)
    league_only = s.order((~fest).astype(float))
    rows = []

    for i, name in enumerate(s.names):
        def without(indices):
            if not indices:
                return int(base[i])
            weights = s.ones.copy()
            weights[list(indices)] = 0
            return int(s.order(weights)[i])

        opponents = rivals[i]
        linked = {j for j in opponents if direct[j]}
        indirect = set().union(*(direct[j] for j in linked)) - direct[i]
        hidden = without(direct[i])
        # In the eligible ledger, a Fest match crosses league boundaries.
        # Every indirect result must therefore have exactly one local side.
        if any((s.h[k] in opponents) == (s.a[k] in opponents) for k in indirect):
            raise ValueError("Expected one league opponent per indirect match")
        margins = [int(s.margin[k]) * (1 if s.h[k] in opponents else -1) for k in indirect]
        record = [sum((m > 0) - (m < 0) == d for m in margins) for d in (1, 0, -1)]
        # Compare the same number of omitted games, keeping every Fest result.
        count = len(direct[i])
        control = None
        if count and count < len(league_games[i]):
            rng = np.random.default_rng(20261213 + int(i))
            pool = sorted(league_games[i])
            changes = [abs(without(rng.choice(pool, count, replace=False).tolist()) - base[i])
                       for _ in range(samples)]
            control = round(mean(map(int, changes)), 3)

        rows.append(dict(team=name, rank=int(base[i]), fest=count, league_games=len(league_games[i]),
                         league_opponents=len(opponents), opponents_with_fest=len(linked),
                         opponents_fest_games=len(indirect), opponents_fest_wins=record[0],
                         opponents_fest_draws=record[1], opponents_fest_losses=record[2],
                         without_own_fest=hidden,
                         places_gained=int(hidden-base[i]), without_opponents_fest=without(indirect),
                         league_only=int(league_only[i]), schedule_0675=int(alternate[i]),
                         mean_abs_league_omission=control))
    return sorted(rows, key=lambda row: row['rank'])


def build_audit(season, folder=ROOT):
    rows = audit(season)
    write(folder/'fest_audit.csv', rows)
    return rows


if __name__ == '__main__':
    from composite import Season
    from elo import load
    build_audit(Season(load()))
