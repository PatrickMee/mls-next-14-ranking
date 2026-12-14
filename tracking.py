"""Compare both fixed blends only on results played after the original study."""
from statistics import mean, correlation
from collections import Counter

from common import ROOT, write

CUTOFF = '2026-12-13'


def evaluate(s, drops, original):
    # drops[i] follows the team's fixtures in the Season's canonical match-ID order.
    # Indexing the original 880 by date would mistakenly include late Fest reports.
    from benchmark import frozen_games
    baseline = frozen_games(ROOT/'results.csv')
    frozen = {g.match_id for g in baseline}
    late = sum(g.kickoff[:10] <= CUTOFF and g.match_id not in frozen for g in s.games)
    rows = compare(s, drops, original, late)
    fresh = [g for g in s.games if g.kickoff[:10] > CUTOFF]
    periods = repeatability(type(s), baseline, fresh, original)
    for row, (n, rho) in zip(rows,periods):
        row.update(repeat_teams=n, rank_correlation=rho)
    write(ROOT/'validation.csv',rows)
    return rows


def repeatability(season, baseline, fresh, original):
    """Compare two disjoint periods, ranking only their common eligible teams."""
    counts = Counter(t for g in fresh for t in (g.home,g.away))
    roster = {t for g in baseline for t in (g.home,g.away)}
    eligible = sorted(t for t,n in counts.items() if t in roster and n>=6)
    n = len(eligible)
    if n < 2:
        return [(n,None)]*2
    before, after = season(baseline), season(fresh)

    def restricted(field, blend):
        order = dict(zip(field.names,field.order(blend=blend)))
        by_rank = sorted(eligible,key=order.get)
        positions = {team:i for i,team in enumerate(by_rank)}
        return [positions[t] for t in eligible]

    return [(n,round(correlation(restricted(before,b),restricted(after,b)),4))
            for b in (None,original)]


def compare(s, drops, original, late=0):
    old = s.order(blend=original)
    current = s.order()
    indices = [0]*s.n
    shifts = {'25/50/25':[], '45/30/25':[]}
    wins = {key:[] for key in shifts}
    teams = set()
    for k,g in enumerate(s.games):
        i,j = s.h[k],s.a[k]
        if g.kickoff[:10] > CUTOFF:
            teams.update((i,j))
            w = s.ones.copy()
            w[k] = 0
            without = s.order(w, blend=original)
            for key, delta in [
                ('25/50/25',[drops[t][indices[t]]-current[t] for t in (i,j)]),
                ('45/30/25',[without[t]-old[t] for t in (i,j)])]:
                shifts[key].extend(abs(int(x)) for x in delta)
                if s.margin[k]:
                    wins[key].append(int(delta[0 if s.margin[k]>0 else 1]))
        indices[i] += 1
        indices[j] += 1
    rows = [dict(model=key, after=CUTOFF, late_reports=late, new_games=len(values)//2,
                 teams=len(teams), decisive=len(wins[key]),
                 winner_lower=sum(x<0 for x in wins[key]) if wins[key] else None,
                 mean_abs_move=round(mean(values),3) if values else None)
            for key,values in shifts.items()]
    return rows
