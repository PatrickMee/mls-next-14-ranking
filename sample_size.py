"""Re-rank the field after shortening one team's verified record at a time."""
import argparse
import json
from collections import defaultdict
from statistics import mean, median

from benchmark import frozen_games
from common import ROOT, read, write
from composite import OriginalSeason as Season, ORIGINAL as WEIGHTS, np, ranks
from elo import load

SEED = 20261214
SIZES = (5, 6, 8, 10, 12)
DRAWS = 80
METHODS = ('current', 'points_2', 'whole_1', 'whole_2', 'whole_4')


def alternatives(s, w):
    """Pull one component or the whole score toward the field mean."""
    x = s.components(w)
    sd = x.std(axis=0)
    z = (x-x.mean(axis=0)) / np.where(sd>0, sd, 1)
    score = z @ WEIGHTS
    gp = s.total(w,w)
    orders = {'current': ranks(score)}
    z[:,0] *= gp/(gp+2)
    orders['points_2'] = ranks(z @ WEIGHTS)
    for prior in (1, 2, 4):
        orders[f'whole_{prior}'] = ranks(score * gp/(gp+prior))
    return orders


def mask(s, fixtures, keep):
    """Zero omitted games for both sides. Leave unrelated matches alone."""
    w = s.ones.copy()
    w[fixtures] = 0
    w[keep] = 1
    return w


def observations(s, draws, minimum=15):
    baseline = s.order()
    gp = s.total(s.ones,s.ones)
    for i, name in enumerate(s.names):
        if gp[i] < minimum:
            continue
        rng = np.random.default_rng(SEED+i)
        fixtures = np.flatnonzero((s.h==i) | (s.a==i))
        dates = sorted(fixtures, key=lambda k:(s.games[k].time,s.games[k].match_id))
        for trial in range(draws+1):
            sequence = np.array(dates) if trial==0 else rng.permutation(fixtures)
            for k in ((6,) if trial==0 else SIZES):
                keep = sequence[:k]
                w = mask(s,fixtures,keep)
                orders = alternatives(s,w)
                margins = np.where(s.h[keep]==i,1,-1) * s.margin[keep]
                rest = None
                if k==6:
                    other = mask(s, fixtures, sequence[k:])
                    rest = int(s.order(other)[i])
                yield dict(team=name, trial=trial, games=k, wins=int(sum(margins>0)),
                           full=int(baseline[i]), rest=rest,
                           **{key:int(value[i]) for key,value in orders.items()})


def summarize(rows):
    """Positive signed gap means the short record placed higher."""
    groups = defaultdict(list)
    for r in rows:
        groups['random' if r['trial'] else 'first', r['games'], 'full'].append(r)
        if r['games']==6:
            groups['random' if r['trial'] else 'first', 6, 'rest'].append(r)
    for (sample,k,ref), batch in groups.items():
        for method in METHODS:
            gap = [r[ref]-r[method] for r in batch]
            high = [r for r in batch if r[method]<=20]
            top = [r for r in batch if r[ref]<=20]
            hits = sum(r[ref]<=20 for r in high)
            hot = [r for r in batch if r['wins']>=5] if k==6 else []
            by_team = defaultdict(list)
            for r, d in zip(batch, gap):
                by_team[r['team']].append(abs(d)-abs(r[ref]-r['current']))
            yield dict(sample=sample, games=k, reference=ref, method=method,
                       teams=len({r['team'] for r in batch}), cases=len(batch),
                       signed_gap=round(mean(gap),3),
                       mean_abs_gap=round(mean(map(abs,gap)),3),
                       median_abs_gap=median(map(abs,gap)),
                       p90_abs_gap=int(np.quantile(np.abs(gap),.9,method='nearest')),
                       teams_closer=sum(sum(v)<0 for v in by_team.values()),
                       teams_farther=sum(sum(v)>0 for v in by_team.values()),
                       short_top20=len(high), reference_top20=len(top), both_top20=hits,
                       excess_entries=len(high)-hits, missed_entries=len(top)-hits,
                       top20_mean_drop=round(mean(r[ref]-r[method] for r in high),3) if high else None,
                       hot_cases=len(hot) if k==6 else None,
                       hot_teams=len({r['team'] for r in hot}) if k==6 else None,
                       hot_median_drop=median(r[ref]-r[method] for r in hot) if hot else None,
                       hot_mean_drop=round(mean(r[ref]-r[method] for r in hot),3) if hot else None)


def team_rows(s, trials, wide):
    gp = s.total(s.ones,s.ones)
    orders = alternatives(s,s.ones)
    first_by_team = {r['team']:r for r in wide}
    per_team = defaultdict(list)
    for row in trials:
        if row['games']==6 and row['trial']:
            per_team[row['team']].append(row)
    for i in np.argsort(orders['current']):
        name = s.names[i]
        row = dict(team=name,games=int(gp[i]), **{k:int(v[i]) for k,v in orders.items()})
        first = first_by_team.get(name)
        other = per_team[name]
        row.update(first_six=None, remaining=None, six_p10=None, six_median=None, six_p90=None)
        if first:
            row.update(first_six=first['current'], remaining=first['rest'])
        if other:
            q = np.quantile([x['current'] for x in other],[.1,.9],method='nearest')
            row.update(six_p10=int(q[0]), six_median=median(x['current'] for x in other),
                       six_p90=int(q[1]))
        yield row


def dashboard(games, out):
    data = dict(games=len(games), date=max(g.kickoff[:10] for g in games),
                summary=read(out/'summary.csv'), teams=read(out/'teams.csv'))
    template = (ROOT/'sample_size'/'index.html.in').read_text(encoding='utf-8')
    payload = json.dumps(data, separators=(',',':')).replace('<', r'\u003c')
    (out/'index.html').write_text(template.replace('__DATA__', payload), encoding='utf-8')


def run(games, out, draws=DRAWS):
    s = Season(games)
    trials = list(observations(s,draws))
    if not trials:
        raise ValueError('No teams with at least 15 games')
    write(out/'summary.csv', summarize(trials))
    # Wider cohort for a separate chronological check, including SVSA.
    wide = list(observations(s, 0, minimum=12))
    write(out/'teams.csv', team_rows(s,trials,wide))
    write(out/'first_six.csv', wide)
    write(out/'first_six_summary.csv', summarize(wide))
    dashboard(games, out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--current', action='store_true', help='Use latest ledger in reports/sample_size')
    args = parser.parse_args()
    if args.current:
        run(load(), ROOT/'reports'/'sample_size')
    else:
        run(frozen_games(ROOT/'results.csv'), ROOT/'sample_size')
