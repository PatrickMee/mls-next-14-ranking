"""Compare rating rules on one ledger. No future fixtures or match forecasts."""
import math
import json
import random
from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean
import numpy as np

from common import ROOT, SVSA, write, read
from elo import load, multiplier, replay

OUT = ROOT / "study"
RULES = {"original": (400,60,"full"), "sum": (600,0,"flat"), "youth": (500,20,"capped")}
BONUSES = (0, 20, 30, 40, 50, 60, 80, 100)


def outcome(g):
    return .5 + .5*((g.home_goals>g.away_goals)-(g.home_goals<g.away_goals))


def weight(margin, style):
    if style == "flat":
        return 1
    if style == "capped":
        return 1 if margin<2 else 1.25 if margin==2 else 1.5
    return multiplier(margin)


def play(games, rule, cap=None):
    scale, home, style = rule
    r = defaultdict(lambda:1500.)
    posted = []
    for g in games:
        h,a = g.home,g.away
        diff = r[h]-r[a] + (home if g.venue_type=='home' else 0)
        p = 1/(1+10**(-diff/scale))
        n = abs(g.home_goals-g.away_goals)
        factor = weight(min(n,cap) if cap else n,style)
        change = (30 if g.home_conf==g.away_conf else 40)*factor*(outcome(g)-p)
        r[h]+=change
        r[a]-=change
        if g.competition=='league':
            posted.append(change)
    return r, posted


def ranks(r):
    return {n:i for i,n in enumerate(sorted(r,key=lambda n:(-r[n],n)),1)}


def movement(a,b):
    moves = {n:abs(a[n]-b[n]) for n in a}
    peak = max(moves,key=moves.get)
    return dict(mean_move=round(mean(moves.values()),2),max_move=moves[peak],
                most_affected=peak if moves[peak] else "",teams_moving_5plus=sum(x>=5 for x in moves.values()),
                retained_top20=sum(a[n]<=20 and b[n]<=20 for n in a))


def venue_evidence(gs,label):
    """Team fixed effects via residualized home indicator, with pair-clustered SE."""
    ids = {t:i for i,t in enumerate(sorted({n for g in gs for n in (g.home,g.away)}))}
    X = np.zeros((len(gs),len(ids)))
    y = np.array([outcome(g) for g in gs])
    gd = np.array([g.home_goals-g.away_goals for g in gs])
    ixs = defaultdict(list)
    for i,g in enumerate(gs):
        X[i,ids[g.home]],X[i,ids[g.away]]=1,-1
        ixs[tuple(sorted((g.home,g.away)))].append(i)
    # Project out team strengths from an intercept and both response columns.
    Y = np.column_stack((np.ones(len(gs)),y-.5,gd))
    resid = Y - X @ np.linalg.lstsq(X,Y,rcond=None)[0]
    z = resid[:,0]
    beta = z @ resid[:,1:] / (z@z)
    e = resid[:,1:]-np.outer(z,beta)
    sums = np.array([z[ii] @ e[ii] for ii in ixs.values()])
    correction = len(ixs)/(len(ixs)-1)*(len(gs)-1)/(len(gs)-np.linalg.matrix_rank(X)-1)
    se = np.sqrt(correction * (sums**2).sum(axis=0))/(z@z)
    # Equal weight to the two venues for every pair, even with a third fixture.
    paired = []
    for (a,b),ii in ixs.items():
        if {gs[i].home for i in ii}=={a,b}:
            paired.append(mean(mean(y[i] for i in ii if gs[i].home==n) for n in (a,b)))
    dec = Counter(y)
    return dict(sample=label, games=len(gs), wins=dec[1],draws=dec[.5],losses=dec[0],
                raw=y.mean(),adjusted=.5+beta[0],low=.5+beta[0]-1.96*se[0],
                high=.5+beta[0]+1.96*se[0],raw_goal_diff=gd.mean(),
                adjusted_goal_diff=beta[1],pair_count=len(paired),paired_score=mean(paired),
                paired_se=np.std(paired,ddof=1)/math.sqrt(len(paired)))


def weights(gs):
    # Residualize the home indicator on team effects. X.T @ z is zero:
    # the weighted home and away exposure of each club is identical.
    ids = {t:i for i,t in enumerate(sorted({n for g in gs for n in (g.home,g.away)}))}
    x = np.zeros((len(gs),len(ids)))
    for i,g in enumerate(gs):
        x[i,ids[g.home]],x[i,ids[g.away]]=1,-1
    z=1-x@np.linalg.lstsq(x,np.ones(len(gs)),rcond=None)[0]
    assert np.max(abs(x.T@z)) < 1e-7
    return z/z.sum()


def break_even(games,rule,z=None):
    """Bonus where average league points transferred to home teams is zero."""
    lo,hi=-200,200
    for _ in range(32):
        mid=(lo+hi)/2
        _,d=play(games,(rule[0],mid,rule[2]))
        if (mean(d) if z is None else z@d)>0:
            lo=mid
        else:
            hi=mid
    return round(mid,2)


def stress(games):
    rng = random.Random(134)
    league=[g for g in games if g.competition=='league']
    fest=[g for g in games if g.competition=='Fest']
    orders = [rng.sample(league,len(league))+rng.sample(fest,len(fest)) for _ in range(250)]
    z=weights(league)
    for label,rule in RULES.items():
        base = ranks(play(games,rule)[0])
        omit=defaultdict(list)
        for i,g in enumerate(games):
            sub=ranks(play(games[:i]+games[i+1:],rule)[0])
            for team in (g.home,g.away):
                omit[team].append(sub[team])
        moves=[abs(base[n]-i) for n in base for i in omit[n]]
        shuffled=[ranks(play(o,rule)[0]) for o in orders]
        order_moves=[abs(r[n]-base[n]) for r in shuffled for n in base]
        cap = ranks(play(games,rule,cap=3)[0])
        yield dict(model=label, unadjusted_balance=break_even(games,rule),
                   adjusted_balance=break_even(games,rule,z),
                   median_drop_shift=float(np.median(moves)),p90_drop_shift=float(np.percentile(moves,90)),
                   mean_drop_shift=round(mean(moves),2),max_drop_shift=max(moves),
                   svsa_drop_min=min(omit[SVSA]),svsa_drop_max=max(omit[SVSA]),
                   mean_order_shift=round(mean(order_moves),2),p90_order_shift=float(np.percentile(order_moves,90)),
                   svsa_order_min=min(r[SVSA] for r in shuffled),svsa_order_max=max(r[SVSA] for r in shuffled),
                   cap3_mean_shift=movement(base,cap)['mean_move'],cap3_max_shift=movement(base,cap)['max_move'],
                   svsa_cap3=cap[SVSA])


def run():
    gs=load()
    league=[g for g in gs if g.competition=='league']
    evidence=[venue_evidence(rows,key) for key,rows in [
        ("all",league),("Northwest",[g for g in league if g.home_conf=="Northwest"]),
        ("outside Northwest",[g for g in league if g.home_conf!="Northwest"])]]
    write(OUT/'evidence.csv',evidence)
    teams=replay(gs)
    schedule={r['team']:int(r['sos_rank']) for r in read(ROOT/'national.csv')}
    table={n:dict(team=n,region=t.conference,home=t.homes,away=t.league_games-t.homes,
                  neutral=t.played-t.league_games,schedule_rank=schedule[n]) for n,t in teams.items()}
    tests=[]
    z=weights(league)
    # Separate schedule comparison uses only league games for both strength and ranks.
    opp={}
    for n in teams:
        independent=replay(g for g in league if n not in (g.home,g.away))
        opponents=[g.away if g.home==n else g.home for g in league if n in (g.home,g.away)]
        opp[n]=mean(independent[o].rating for o in opponents)
    pp={r['team']:int(r['league_ppg_rank']) for r in read(ROOT/'national.csv')}
    assert set(pp)==set(teams)
    for n in teams:
        table[n]['league_ppg_rank']=pp[n]
        table[n]['league_sos']=round(opp[n],2)
        table[n]['league_sos_rank']=ranks(opp)[n]
    for label,rule in RULES.items():
        scores,delta=play(gs,rule)
        base=ranks(scores)
        only=ranks(play(league,rule)[0])
        if label=="original":
            assert max(abs(scores[n]-t.rating) for n,t in teams.items())<1e-8
        for n in teams:
            table[n].update({label:base[n], label+"_points":round(scores[n],2),label+"_league":only[n]})
        zero=ranks(play(gs,(rule[0],0,rule[2]))[0])
        for bonus in BONUSES:
            points,d=play(gs,(rule[0],bonus,rule[2]))
            pos=ranks(points)
            for n in teams:
                table[n][f"{label}_{bonus}"]=pos[n]
            tests.append(dict(model=label,bonus=bonus,equal_score=round(1/(1+10**(-bonus/rule[0])),5),
                mean_home_delta=round(mean(d),3),balanced_delta=round(z@d,3),svsa_rank=pos[SVSA],svsa_points=round(points[SVSA],2),
                **movement(zero,pos)))
    write(OUT/'home.csv',tests)
    splits=[]
    for omit in sorted({g.home_conf for g in league}):
        sub=[g for g in league if g.home_conf!=omit]
        splits.append(dict(omitted=omit,adjusted_balance=break_even(sub,RULES['original'],weights(sub))))
    write(OUT/'sensitivity.csv',splits)
    bands=[]
    for label,group in [('hardest', [t for t in table.values() if t['league_sos_rank']<=34]),
                        ('easiest', [t for t in table.values() if t['league_sos_rank']>100])]:
        for model in RULES:
            bands.append(dict(group=label,model=model,teams=len(group),
                mean_places_vs_ppg=round(mean(t['league_ppg_rank']-t[model+'_league'] for t in group),2)))
    write(OUT/'schedules.csv',bands)
    write(OUT/'teams.csv',table.values())
    write(OUT/'stress.csv',stress(gs))
    summary=[]
    for a,b in combinations(RULES,2):
        summary.append(dict(first=a,second=b,**movement(*[{n:t[k] for n,t in table.items()} for k in (a,b)])))
    write(OUT/'comparisons.csv',summary)


    template=ROOT/'comparison.html.in'
    if template.exists():
        data=dict(start=SVSA,rows=list(table.values()),tests=tests, count=len(gs), latest=max(g.kickoff[:10] for g in gs))
        html=template.read_text(encoding="utf-8").replace("__DATA__",json.dumps(data).replace("<",r"\u003c"))
        (OUT/'comparison.html').write_text(html,encoding='utf-8')


if __name__=='__main__':
    run()
