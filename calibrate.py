"""Backtest movement of the fixed published table. No changes to rankings or grades."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from math import log
from types import SimpleNamespace
import argparse
import json
import io
import csv

from common import ROOT, read, write
from composite import Season, np, sensitivity
from confidence import assess, LABELS

OUT = ROOT/'calibration'
ARCHIVE = OUT/'archive'/'league.csv'
OLD_SHA = '9df6d798b35d4ecb351a3faae9a632d385c9389513072bc18993e06e1dfbb4ad'
NEW_SHA = '0658a02bc9885951f5e955de3c0490384b3a4edba27738ca981c576c42b3c3cd'
DATES = {'2025-26': ['2025-10-05','2025-10-26','2025-11-16','2025-12-31','2026-02-15','2026-03-15'],
         '2026-27': ['2026-10-18','2026-11-01','2026-11-15']}
HORIZONS = ('3','5','10','final')


def ledger(season):
    if season == '2025-26':
        raw = ARCHIVE.read_bytes()
        expected = OLD_SHA
    else:
        # Never let a later weekly refresh change the external check.
        raw = b''.join((ROOT/'results.csv').read_bytes().splitlines(keepends=True)[:882])
        expected = NEW_SHA
    if sha256(raw).hexdigest() != expected:
        raise ValueError('Unexpected ledger revision')
    games = []
    for r in csv.DictReader(io.StringIO(raw.decode())):
        games.append(SimpleNamespace(**{**r,'date': r.get('date') or r['kickoff'][:10],
            'match_id': r.get('archive_id') or r['match_id'],
            'home_goals':int(r['home_goals']), 'away_goals':int(r['away_goals'])}))
    return games


def features(games, cutoff):
    past = [g for g in games if g.date <= cutoff]
    s = Season(past)
    counts = Counter(t for g in past for t in (g.home,g.away))
    if set(counts) != {t for g in games for t in (g.home,g.away)} or min(counts.values())<2:
        raise ValueError('Every team needs two prior matches for the omission check')
    exposure, rivals, conferences = set(), defaultdict(set), {}
    for g in past:
        conferences.update({g.home:g.home_conf, g.away:g.away_conf})
        if g.competition=='Fest':
            exposure.update((g.home,g.away))
        else:
            rivals[g.home].add(g.away)
            rivals[g.away].add(g.home)
    evidence={t:dict(opponents_with_fest=len(rivals[t]&exposure)) for t in s.names}
    bands,drops=sensitivity(s)
    rows=[dict(cutoff=cutoff,team=t,fold=conferences[t],field=s.n,rank=int(rank),
               games=counts[t],p10=int(bands[0,i]),p90=int(bands[1,i]),
               best_omit=min(drops[i]),worst_omit=max(drops[i]))
          for i,(t,rank) in enumerate(zip(s.names,s.order(),strict=True))]
    assess(rows,past,evidence)
    # No Fest in archive. Measure the remaining checks separately.
    for r in rows:
        r['partial']=LABELS[min(LABELS.index(r[k]) for k in
                           ('games_grade','opponents_grade','stability_grade'))]
    return rows


def checkpoint(task):
    season, cutoff = task
    rows = features(ledger(season),cutoff)
    return [dict(season=season,**row) for row in rows]


def outcomes(games, cutoffs, complete):
    """End-of-day national refits at the exact game count. Exclude milestones skipped within a day."""
    counts=Counter()
    past=[]
    days=sorted({g.date for g in games} | set(cutoffs))
    orders, played = {}, {}
    for day in days:
        todays=[g for g in games if g.date==day]
        counts.update(t for g in todays for t in (g.home,g.away))
        past.extend(todays)
        if day < min(cutoffs):
            continue
        s=Season(past)
        orders[day]=dict(zip(s.names,map(int,s.order()),strict=True))
        played[day]=counts.copy()
    for cutoff in cutoffs:
        for team,start in orders[cutoff].items():
            for h in HORIZONS:
                if h=='final':
                    if not complete:
                        continue
                    end=days[-1]
                else:
                    end=next((d for d in orders if d>cutoff and
                              played[d][team]-played[cutoff][team]==int(h)),None)
                    if not end:
                        continue
                finish=orders[end][team]
                yield dict(cutoff=cutoff,team=team,horizon=h,end=end,finish=finish,
                           movement=abs(finish-start),stable=int(abs(finish-start)<=10))


def build():
    with ProcessPoolExecutor(max_workers=2) as pool:
        tasks=[(year,d) for year,dates in DATES.items() for d in dates]
        rows=[]
        for batch in pool.map(checkpoint,tasks):
            print('Completed',batch[0]['cutoff'],flush=True)
            rows.extend(batch)
    write(OUT/'features.csv',rows)
    write(OUT/'outcomes.csv',[row for year,dates in DATES.items()
        for row in outcomes(ledger(year),dates,year=='2025-26')])



MODELS = ('overall','confidence','partial','games','position','expanded')
BINS = ('<50%', '50–69%', '70–84%', '85%+')


def band(p):
    return BINS[sum(p>=b for b in (.50,.70,.85))]


def predictors(r):
    n = int(r['field'])
    rank = int(r['rank'])
    games = int(r['games'])
    # Mid-table teams can move in either direction. Treat both tails alike.
    edge = min(rank-1,n-rank)/(n-1)
    return [log(games), log(edge+.03), int(r['distinct_opponents'])/games,
            int(r['range_width'])/(n-1), log(1+int(r['max_omit_shift']))]


def estimate(train, targets):
    """Fit the mapping from evidence to observed stability on training rows only."""
    y=np.array([int(r['stable']) for r in train])
    base=float(y.mean())
    estimates={'overall':np.full(len(targets),base)}
    for key in ('confidence','partial'):
        # Shrink sparsely represented categories by two observations at the overall rate.
        sub=defaultdict(list)
        for r,value in zip(train,y):
            sub[r[key]].append(value)
        rates={k:(sum(v)+2*base)/(len(v)+2) for k,v in sub.items()}
        estimates[key]=np.array([rates.get(r.get(key),base) for r in targets])
    x=np.array([predictors(r) for r in train])
    xt=np.array([predictors(r) for r in targets])
    mu=x.mean(axis=0)
    scale=np.where(x.std(axis=0)>1e-8,x.std(axis=0),1)
    x=(x-mu)/scale
    xt=(xt-mu)/scale
    def logistic(v):
        return 1/(1+np.exp(-np.clip(v,-35,35)))
    for k,key in [(1,'games'),(2,'position'),(5,'expanded')]:
        design=np.column_stack((np.ones(len(y)),x[:,:k]))
        beta=np.zeros(k+1)
        penalty=np.diag([0.]+[1.]*k)
        for _ in range(40):
            p=logistic(design@beta)
            curvature=design.T@((p*(1-p))[:,None]*design)+penalty
            step=np.linalg.solve(curvature,design.T@(y-p)-penalty@beta)
            beta+=step
            if max(abs(step))<1e-8:
                break
        else:
            raise ArithmeticError('Calibration did not converge')
        estimates[key]=logistic(beta[0]+xt[:,:k]@beta[1:])
    return estimates


def evaluate(train, targets, test):
    scores=estimate(train,targets)
    return [{'test':test,**r,**{k:round(float(scores[k][i]),6) for k in MODELS}}
            for i,r in enumerate(targets)]


def mse(rows,model):
    return np.mean([(float(r[model])-int(r['stable']))**2 for r in rows])


def summarize(rows, selected):
    by_test=defaultdict(list)
    for row in rows:
        by_test[row['test'],row['horizon']].append(row)
    summary,bins=[],[]
    for (test,horizon),group in by_test.items():
        head=dict(test=test,horizon=horizon)
        def details(sample):
            return dict(n=len(sample),teams=len({r['team'] for r in sample}),
                        stable=sum(int(r['stable']) for r in sample),
                        rate=round(np.mean([int(r['stable']) for r in sample]),4),
                        median_move=np.median([int(r['movement']) for r in sample]))
        summary.append(dict(**head,**details(group),
            **{m:round(mse(group,m),5) for m in MODELS}))
        if horizon=='5':
            for b in BINS:
                sample=[r for r in group if band(r[selected])==b]
                if sample:
                    bins.append(dict(**head,model=selected,band=b,**details(sample),
                        estimated=round(np.mean([r[selected] for r in sample]),4)))
    write(OUT/'evaluation.csv',summary)
    write(OUT/'reliability.csv',bins)


def update_prob(p, shift):
    """A common log-odds adjustment preserves the ordering of observations."""
    return p/(p+(1-p)*np.exp(-shift))


def correction(early,selected):
    """Find the intercept that matches the earlier group's observed event rate."""
    target=np.mean([int(r['stable']) for r in early])
    ps=np.array([r[selected] for r in early])
    if not 0<target<1:
        raise ValueError('Need both outcomes to estimate a shift')
    lo, hi=-30.,30.
    for _ in range(60):
        mid=(lo+hi)/2
        if update_prob(ps,mid).mean()<target:
            lo=mid
        else:
            hi=mid
    return float(mid)


def transfer(scored, selected):
    current=[r for r in scored if r['test']=='current' and r['horizon']=='5']
    earlier=[r for r in current if r['cutoff']=='2026-10-18' and r['end']<='2026-11-15']
    later=[r for r in current if r['cutoff']=='2026-11-15']
    shift=correction(earlier,selected)
    output=[]
    for stage,group in [('fit',earlier),('test',later)]:
        for r in group:
            r['adjusted']=update_prob(r[selected],shift)
        output.append(dict(stage=stage,n=len(group),log_odds_shift=round(shift,6),
            observed=round(np.mean([int(r['stable']) for r in group]),4),
            expected=round(np.mean([r[selected] for r in group]),4),
            adjusted=round(np.mean([r['adjusted'] for r in group]),4),
            brier=round(mse(group,selected),5),adjusted_brier=round(mse(group,'adjusted'),5)))
    write(OUT/'adjustment.csv',output)
    bins=[]
    for b in BINS:
        group=[r for r in later if band(r['adjusted'])==b]
        if group:
            bins.append(dict(band=b,teams=len(group),stable=sum(int(r['stable']) for r in group),
                 estimated=round(np.mean([r['adjusted'] for r in group]),4)))
    write(OUT/'later_groups.csv',bins)
    return shift


def fit():
    inputs={(r['cutoff'],r['team']):r for r in read(OUT/'features.csv')}
    data=[{**inputs[r['cutoff'],r['team']],**r} for r in read(OUT/'outcomes.csv')]
    scored=[]
    samples={}
    for h in HORIZONS:
        archive=[r for r in data if r['season']=='2025-26' and r['horizon']==h]
        samples[h]=archive
        for fold in sorted({r['fold'] for r in archive}):
            train=[r for r in archive if r['fold']!=fold]
            hold=[r for r in archive if r['fold']==fold]
            scored.extend(evaluate(train,hold,'archive'))
    # Prefer the smallest continuous model within .005 Brier of the best at five games.
    five=[r for r in scored if r['horizon']=='5']
    errors={m:mse(five,m) for m in ('games','position','expanded')}
    selected=next(m for m in errors if errors[m]<=min(errors.values())+.005)
    print('Historical selection',selected,{k:float(v) for k,v in errors.items()})
    for h in HORIZONS:
        check=[r for r in data if r['season']=='2026-27' and r['horizon']==h]
        if check:
            scored.extend(evaluate(samples[h],check,'current'))
    # Additional time-separated check, trained on milestones met before the year boundary.
    for fold in sorted({r['fold'] for r in samples['5']}):
        train=[r for r in samples['5'] if r['fold']!=fold and r['end']<='2025-12-31']
        test=[r for r in samples['5'] if r['fold']==fold and r['cutoff']=='2025-12-31']
        scored.extend(evaluate(train,test,'winter'))
    shift=transfer(scored,selected)
    summarize(scored,selected)
    write(OUT/'checks.csv',[dict(test=r['test'],team=r['team'],cutoff=r['cutoff'],
          horizon=r['horizon'],end=r['end'],stable=r['stable'],movement=r['movement'],
          adjusted=round(r['adjusted'],6) if 'adjusted' in r else '',
          **{m:r[m] for m in MODELS}) for r in scored])
    history=read(ROOT/'ranking_history.csv')
    stamp=next(r['retrieved'] for r in history if r['kind']=='snapshot')
    live=[r for r in history if r['retrieved']==stamp and r['kind']=='snapshot']
    if len(live)!=134 or live[0]['results_sha256']!=NEW_SHA:
        raise ValueError('Use the frozen first snapshot')

    for row in live:
        row['field']=len(live)
        row['range_width']=int(row['p90'])-int(row['p10'])
    est=estimate(samples['5'],live)[selected]
    write(OUT/'reference.csv',[dict(team=r['team'],rank=r['rank'],games=r['games'],
        evidence=r['confidence'],model=selected,historical_band=band(p),adjusted_band=band(update_prob(p,shift)),
        historical=round(p,6), adjusted=round(update_prob(p,shift),6)) for r,p in zip(live,est)])


def render():
    data=dict(teams=read(OUT/'reference.csv'),bands=read(OUT/'later_groups.csv'))
    template=(OUT/'index.html.in').read_text(encoding='utf-8')
    (OUT/'index.html').write_text(template.replace('__DATA__',json.dumps(data).replace('<',r'\u003c')),
                                  encoding='utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refit',action='store_true',help='Use previously computed checkpoints')
    if not parser.parse_args().refit:
        build()
    fit()
    render()
