"""Least-squares goal ratings and expanding-window ranking tests."""
from collections import Counter
from itertools import groupby

from elo import expected, update
from bayes import fit


def massey(games):
    """Minimize sum((r_home - r_away) - goal_difference)^2.

    Conjugate gradients on the schedule graph Laplacian. Starting at zero
    selects zero mean per connected component, even before conferences meet.
    """
    net = Counter()
    edges = []
    for g in games:
        margin = g.home_goals - g.away_goals
        net[g.home] += margin
        net[g.away] -= margin
        edges.append((g.home, g.away))
    ratings = dict.fromkeys(net, 0.0)
    residual = dict(net)
    direction = residual.copy()
    norm = sum(x*x for x in residual.values())
    for _ in range(2 * len(net) + 1):
        if norm < 1e-16:
            return ratings
        product = dict.fromkeys(net, 0.0)
        for a, b in edges:
            diff = direction[a] - direction[b]
            product[a] += diff
            product[b] -= diff
        step = norm / sum(direction[t] * product[t] for t in net)
        for t in net:
            ratings[t] += step * direction[t]
            residual[t] -= step * product[t]
        new_norm = sum(x*x for x in residual.values())
        direction = {t: residual[t] + new_norm / norm * direction[t] for t in net}
        norm = new_norm
    raise ArithmeticError("Massey solver did not converge")


