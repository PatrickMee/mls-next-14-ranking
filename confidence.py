"""Descriptive evidence grades for a national rank. Never changes team scores."""
from collections import defaultdict

LABELS = ('Very low', 'Low', 'Moderate', 'Higher')


def grade(games, opponents, conferences, indirect, width, movement):
    """Apply fixed thresholds, then take the lowest of the four grades."""
    volume = 3 if games >= 13 else 2 if games >= 9 else 1 if games >= 6 else 0
    variety = 3 if opponents >= 10 else 2 if opponents >= 7 else 1 if opponents >= 4 else 0
    reach = 3 if conferences >= 2 else 2 if conferences or indirect >= 3 else 1
    stability = (3 if width <= 20 and movement <= 5 else
                 2 if width <= 40 and movement <= 10 else 1)
    factors = dict(games=volume, opponents=variety, coverage=reach, stability=stability)
    level = min(factors.values())
    limits = [k for k,v in factors.items() if v == level and level < 3]
    return dict(confidence=LABELS[level], confidence_limits=', '.join(limits),
                **{k+'_grade':LABELS[v] for k,v in factors.items()})


def assess(records, games, evidence):
    """Count distinct opponents and outside conferences using verified results only."""
    opponents, outside = defaultdict(set), defaultdict(set)
    for g in games:
        opponents[g.home].add(g.away)
        opponents[g.away].add(g.home)
        if g.home_conf != g.away_conf:
            outside[g.home].add(g.away_conf)
            outside[g.away].add(g.home_conf)
    for row in records:
        name = row['team']
        count = len(opponents[name])
        reach = len(outside[name])
        indirect = evidence[name]['opponents_with_fest']
        span = row['p90'] - row['p10']
        largest = max(abs(row['rank']-row[field]) for field in ('best_omit','worst_omit'))
        row.update(grade(row['games'],count,reach,indirect,span,largest),
                   distinct_opponents=count, outside_conferences=reach,
                   indirect_opponents=indirect, range_width=span, max_omit_shift=largest)
