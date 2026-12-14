"""Same-ledger experiment. The external methods are transparent approximations."""
import json
from collections import defaultdict
from math import log

from benchmark import frozen_games
from common import ROOT, write, read
from composite import OriginalSeason as Season, ORIGINAL as WEIGHTS, np, ranks

OUT = ROOT / 'same_games'
SEED = 20261214
SPLITS = 300
# (goal cap, home edge in goals, ridge coefficient). No national parameters
# were disclosed for within-league goal-margin fitting. Vary them separately.
MARGINS = {
    'margin': (6, .25, 1),
    'our_massey': (5, .35, 1),
    'margin_cap3': (3, .25, 1),
    'margin_cap5': (5, .25, 1),
    'margin_uncapped': (np.inf, .25, 1),
    'margin_no_home': (6, 0, 1),
    'margin_light': (6, .25, .25),
    'margin_strong': (6, .25, 2),
    'margin_ols': (np.inf, 0, 0),
}


def fit_margin(s, w, lap, cap, home, ridge):
    target = w * (np.clip(s.margin, -cap, cap) - home*s.site)
    rhs = s.total(target, -target)
    if ridge == 0:
        return np.linalg.lstsq(lap, rhs, rcond=None)[0]
    return np.linalg.solve(lap + ridge*np.eye(s.n), rhs)


def flight_cap(gp):
    return 3 if gp < 6 else 5 if gp < 9 else 6


def flight_scores(s, w, lap, penalty=1.):
    raw, sos = s.ppg(w)
    cap = flight_cap(2*w.sum()/s.n)
    mass = fit_margin(s, w, lap, cap, .25, penalty)
    # Season takes Elo points, so convert MLR's published log odds.
    bt = s.bradley_terry(w, .15*400/log(10), penalty)
    x = np.column_stack([raw+.45*(sos-1), mass, bt])
    sd = x.std(axis=0)
    return (x-x.mean(axis=0))/np.where(sd>0,sd,1) @ WEIGHTS


def flight_places(s, w, scores):
    wins = s.total(w*(s.margin>0), w*(s.margin<0))
    losses = s.total(w*(s.margin<0), w*(s.margin>0))
    draws = s.total(w*(s.margin==0), w*(s.margin==0))
    gd = s.total(w*s.margin, -w*s.margin)
    stats = np.column_stack((wins,losses,draws,gd))
    order = np.lexsort((np.arange(s.n), -gd, -(3*wins+draws), -scores))
    shared = np.zeros(s.n, dtype=int)
    leader = order[0]
    for place, i in enumerate(order, 1):
        limit = .25 if np.array_equal(stats[i],stats[leader]) else .05
        if scores[leader]-scores[i] > limit + 1e-12:
            leader = i
        shared[i] = place if i==leader else shared[leader]
    return 1+order.argsort(), shared


def orders(s, w, sensitivity=True):
    lap = s.laplacian(w)
    x = s.components(w)
    sd = x.std(axis=0)
    z = (x-x.mean(axis=0))/np.where(sd>0,sd,1)
    out = {'composite': ranks(z @ WEIGHTS),
           'half_margin': ranks(z @ np.array([.25, .50, .25]))}
    for name, params in MARGINS.items():
        if sensitivity or name in ('margin','our_massey'):
            out[name] = ranks(fit_margin(s, w, lap, *params))
    out['flight'], shared = flight_places(s, w, flight_scores(s, w, lap))
    if sensitivity:
        for name, penalty in [('flight_light',.25),('flight_strong',2.)]:
            out[name] = ranks(flight_scores(s,w,lap,penalty))
    return out, shared


def halves(s, count, paired=False):
    """Identical disjoint halves for every model, preserving event counts."""
    rng = np.random.default_rng(SEED + int(paired))
    # Stratify by event and number of meetings. Split whole groups of
    # meetings in the second experiment, keeping both legs on the same side.
    sets = defaultdict(list)
    for k,(i,j) in enumerate(zip(s.h,s.a)):
        key = tuple(sorted((i,j))) if paired else (k,)
        sets[key].append(k)
    strata = defaultdict(list)
    for fixtures in sets.values():
        strata[(s.site[fixtures[0]],len(fixtures))].append(fixtures)
    groups = [np.array(v) for v in strata.values()]
    gp = s.total(s.ones,s.ones)
    if np.any(gp < 4):
        raise ValueError('Need at least four games per team')
    accepted = 0
    for _ in range(count*500):
        w = np.zeros_like(s.ones)
        for group in groups:
            size = len(group)//2
            if len(group)%2:
                size += rng.integers(2)
            w[rng.permutation(group)[:size]] = 1
        n = s.total(w,w)
        if np.all((n>=2) & (gp-n>=2)):
            yield w, 1-w
            accepted += 1
            if accepted==count:
                return
    raise RuntimeError('Could not form enough valid splits')


def agreement(a,b):
    return (float(np.corrcoef(a,b)[0,1]), float(abs(a-b).mean()),
            int(((a<=20)&(b<=20)).sum()))


def audit(s, count=SPLITS):
    full, shared = orders(s,s.ones)
    split_rows, comparisons = [], defaultdict(list)
    for paired in (False, True):
        for trial, (left,right) in enumerate(halves(s,count,paired),1):
            a,_ = orders(s,left,not paired)
            b,_ = orders(s,right,not paired)
            for key in a:
                rho,gap,common = agreement(a[key],b[key])
                comparisons[key,paired].append((rho,gap,common))
                split_rows.append(dict(split=trial,keep_rematches=paired,method=key,
                                       spearman=round(rho,6),mean_abs_gap=round(gap,4),
                                       common_top20=common))

    changes = defaultdict(list)
    win_effect = defaultdict(list)
    omissions = []
    for k,(i,j) in enumerate(zip(s.h,s.a)):
        w = s.ones.copy()
        w[k] = 0
        reduced,_ = orders(s,w,False)
        for key, order in reduced.items():
            shifts = order[[i,j]]-full[key][[i,j]]
            changes[key].extend(abs(shifts))
            winner_gain = None
            if s.margin[k] != 0:
                winner_gain = int(shifts[0 if s.margin[k]>0 else 1])
                win_effect[key].append(winner_gain)
            omissions.append(dict(winner_gain=winner_gain,match_id=s.games[k].match_id,method=key,
                                  margin=abs(int(s.margin[k])), home_drop=int(shifts[0]),
                                  away_drop=int(shifts[1])))

    summary = []
    for key, order in full.items():
        rho,gap,common = agreement(full['composite'],order)
        values = np.array(comparisons[key,False])
        diffs = values[:,0]-np.array(comparisons['composite',False])[:,0]
        paired = np.array(comparisons[key,True])
        won = s.margin != 0
        agrees = (order[s.a]-order[s.h])*s.margin > 0
        summary.append(dict(method=key, rho_vs_composite=round(rho,4),
            mean_gap_vs_composite=round(gap,2), common_top20=common,
            half_rho=round(values[:,0].mean(),4), half_mean_gap=round(values[:,1].mean(),2),
            half_common_top20=round(values[:,2].mean(),2),
            higher_half_rho_than_composite=int((diffs>1e-10).sum()),
            rematch_rho=round(paired[:,0].mean(),4) if paired.size else None,
            rematch_mean_gap=round(paired[:,1].mean(),2) if paired.size else None,
            mean_omit_movement=round(float(np.mean(changes[key])),3) if changes[key] else None,
            lower_with_win=sum(gain<0 for gain in win_effect[key]) if win_effect[key] else None,
            decisive_games=int(won.sum()), higher_ranked_winners=int(agrees.sum())))
    return full, shared, summary, split_rows, omissions


def dashboard():
    data = dict(teams=read(OUT/'teams.csv'), summary=read(OUT/'summary.csv'))
    html = (OUT/'index.html.in').read_text(encoding='utf-8')
    payload = json.dumps(data, separators=(',',':')).replace('<', r'\u003c')
    (OUT/'index.html').write_text(html.replace('__DATA__',payload), encoding='utf-8')


def build():
    s = Season(frozen_games(ROOT/'results.csv'))
    full, shared, summary, splits, omissions = audit(s)
    league, _ = orders(s,s.site.astype(float),False)
    rows = []
    for i in np.argsort(full['composite']):
        w = s.ones.copy()
        w[((s.h==i)|(s.a==i)) & ~s.site] = 0
        without, _ = orders(s,w,False)
        rows.append(dict(team=s.names[i], **{key:int(v[i]) for key,v in full.items()},
                         flight_shared=int(shared[i]), flight_tie_size=int(sum(shared==shared[i])),
                         league_composite=int(league['composite'][i]),
                         league_margin=int(league['margin'][i]),
                         **{'without_fest_'+k:int(v[i]) for k,v in without.items()},
                         gain_vs_margin=int(full['margin'][i]-full['composite'][i])))
    write(OUT/'teams.csv',rows)
    write(OUT/'summary.csv',summary)
    write(OUT/'splits.csv',splits)
    write(OUT/'omissions.csv',omissions)
    dashboard()


if __name__ == '__main__':
    build()
