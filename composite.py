"""Season-wide, order-independent ratings and schedule-preserving sensitivity."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import json
from math import log
import numpy as np

from common import ROOT, write
from elo import load, replay
from confidence import assess
import ranking_history
import cohort
from fest_audit import build_audit

ORIGINAL = np.array([.45, .30, .25])
WEIGHTS = np.array([.25, .50, .25])


def ranks(values):
    # Teams start in alphabetical order for deterministic ties.
    return 1 + np.argsort(-values, kind="stable").argsort()


class Season:
    def __init__(self, games, blend=WEIGHTS):
        self.blend = blend
        self.games = sorted(games, key=lambda g: g.match_id)
        self.names = sorted({n for g in games for n in (g.home, g.away)})
        self.n = len(self.names)
        idx = {name: i for i, name in enumerate(self.names)}
        self.h = np.array([idx[g.home] for g in self.games])
        self.a = np.array([idx[g.away] for g in self.games])
        self.margin = np.array([g.home_goals-g.away_goals for g in self.games])
        self.site = np.array([g.venue_type == "home" for g in self.games])
        self.actual = (1 + np.sign(self.margin))/2
        self.ones = np.ones(len(games))
        self.home_pts = np.select([self.margin>0, self.margin==0], [3,1])
        self.away_pts = np.select([self.margin<0, self.margin==0], [3,1])

    def total(self, home, away):
        return (np.bincount(self.h, home, self.n) +
                np.bincount(self.a, away, self.n))

    def directed(self, values):
        return np.bincount(self.h*self.n+self.a, values,
                           minlength=self.n**2).reshape(self.n,self.n)

    def laplacian(self, w):
        meetings = self.directed(w)
        return np.diag(self.total(w,w))-meetings-meetings.T

    def ppg(self, w):
        games = self.directed(w)
        games = games + games.T
        versus = self.directed(w*self.home_pts)+self.directed(w*self.away_pts).T
        totals = versus.sum(axis=1)
        counts = games.sum(axis=1)
        if np.any(counts<=0):
            raise ValueError("Every team needs at least one result")
        # Row i, column j holds j's PPG excluding every meeting with i.
        other = counts[None,:]-games
        independent = np.divide(totals[None,:]-versus.T, other,
                                out=np.full_like(other,1.), where=other>1e-10)
        return totals/counts, (independent*games).sum(axis=1)/counts

    def bradley_terry(self,w,bonus,penalty):
        theta = np.zeros(self.n)
        offset = self.site * (bonus*log(10)/400)
        for _ in range(40):
            p = 1/(1+np.exp(-(theta[self.h]-theta[self.a]+offset)))
            residual = w*(self.actual-p)
            gradient = self.total(residual,-residual)-penalty*theta
            curvature = self.laplacian(w*p*(1-p))+penalty*np.eye(self.n)
            step = np.linalg.solve(curvature, gradient)
            theta += step
            if np.max(abs(step))<1e-9:
                return theta
        raise ArithmeticError("Bradley-Terry solver failed to converge")

    def components(self,w=None,bonus=30,cap=5,penalty=1.,schedule=.45):
        if w is None:
            w = self.ones
        raw,sos = self.ppg(w)
        target = w*(np.clip(self.margin,-cap,cap)-self.site*.35*bonus/30)
        mass = np.linalg.solve(self.laplacian(w)+penalty*np.eye(self.n),
                               self.total(target,-target))
        bt = self.bradley_terry(w,bonus,penalty)
        return np.column_stack((raw+schedule*(sos-1),mass,bt))

    def order(self, w=None, **options):
        return ranks(self.scores(w, **options))

    def scores(self,w=None,blend=None,**options):
        if blend is None:
            blend = self.blend
        components = self.components(w,**options)
        sd = components.std(axis=0)
        return (components-components.mean(axis=0))/np.where(sd>0,sd,1) @ blend


class OriginalSeason(Season):
    """Freeze the 45/30/25 model used in the historical experiments."""
    def __init__(self,games):
        super().__init__(games, blend=ORIGINAL)


def sensitivity(season):
    """Use the same game weights and omissions for live and historical ranks."""
    rng = np.random.default_rng(134)
    samples = []
    for _ in range(1000):
        w = rng.exponential(size=len(season.games))
        samples.append(ranks(season.scores(w/w.mean())))
    bands = np.quantile(samples,[.1,.9],axis=0,method='nearest')
    omissions = [[] for _ in season.names]
    for i in range(len(season.games)):
        w = season.ones.copy()
        w[i] = 0
        reduced = ranks(season.scores(w))
        for j in (season.h[i],season.a[i]):
            omissions[j].append(int(reduced[j]))
    return bands, omissions


def analyze(season, folder=ROOT):
    base = ranks(season.scores())
    bands, omissions = sensitivity(season)
    shifts = [abs(rank-base[i]) for i,values in enumerate(omissions) for rank in values]
    print("Mean absolute rank movement on removing a participant's game:",np.mean(shifts))
    variations = {"original":season.order(blend=ORIGINAL)}
    for bonus in (0,20,40,60):
        variations[f'home_{bonus}'] = ranks(season.scores(bonus=bonus))
    for cap in (3,4,6,100):
        variations[f'cap_{cap}' if cap<100 else 'uncapped'] = ranks(season.scores(cap=cap))
    for penalty in (.25, 2):
        variations[f'penalty_{penalty}'] = ranks(season.scores(penalty=penalty))
    variations["equal_weights"] = ranks(season.scores(blend=np.ones(3)/3))
    variations["double_fest"] = ranks(season.scores(np.where(season.site,1.,2.)))
    variations["league_only"] = ranks(season.scores(season.site.astype(float)))
    write(folder/'composite_checks.csv', [dict(team=name,rank=int(base[i]),
          **{key:int(v[i]) for key,v in variations.items()}) for i,name in enumerate(season.names)])
    for key,v in variations.items():
        print(key,round(np.mean(abs(base-v)),2),max(abs(base-v)))
    return bands,omissions,variations


def github_table(rows, latest, count):
    """A readable snapshot that works in the GitHub repository without JavaScript."""
    factors = dict(games='Games played', opponents='Opponent variety',
                   coverage='Cross-conference play', stability='Rank sensitivity')
    lines = [
        '# MLS NEXT U13 Homegrown boys · National rankings', '',
        f'**{len(rows)} teams · {count} verified games · Results through {latest}**', '',
        'The ranking combines 25% schedule-adjusted points, 50% capped Massey and '
        '25% Bradley–Terry. Ranking confidence describes the evidence behind each rank. '
        'The weakest check sets the grade and leaves the score unchanged.', '',
        'The range shows the middle 80% of ranks across 1,000 runs with varied game weights. '
        'It measures sensitivity to recorded games. Treat nearby places as provisional.', '',
        '[Method and thresholds](docs/LEAD.md#ranking-confidence) · [Match sources](results.csv) · '
        '[Rank history](ranking_history.csv) · [Interactive dashboard](https://patrickmee.github.io/mls-next-14-ranking/) · '
        '[Detailed CSV](composite.csv) · [Offline dashboard](rankings.html)', '',
        '| Rank | Team | Games | Ranking Confidence | 80% range | Limiting evidence |',
        '| ---: | --- | ---: | --- | ---: | --- |',
    ]
    for row in rows:
        limits = row['confidence_limits']
        why = ', '.join(factors[key] for key in limits.split(', ')) if limits else '—'
        team = row['team'].replace('|', r'\|')
        lines.append(f"| {row['rank']} | {team} | {row['games']} | {row['confidence']} | "
                     f"{row['p10']}–{row['p90']} | {why} |")
    return '\n'.join(lines + ['', 'Independent rankings. Unaffiliated with MLS NEXT.', ''])


def build_composite(games, spec=None):
    spec = spec or cohort.select(cohort.FIRST)
    folder = spec.folder
    clubs = cohort.roster(spec)
    cohort.check_games(spec, games, clubs)
    focus = next((n for n,c in clubs.items() if c['club_id']=='svsa'), None)
    season = Season(games)
    scores = season.scores()
    place = ranks(scores)
    raw, sos = season.ppg(season.ones)
    components = season.components()
    order = [ranks(c) for c in components.T]
    bands,drops,variations = analyze(season, folder)
    elo = replay(games)
    elo_order = {t:i for i,t in enumerate(elo,1)}
    records = []
    for i in scores.argsort()[::-1]:
        name = season.names[i]
        t = elo[name]
        records.append(dict(rank=int(place[i]),team=name,score=round(float(scores[i]),5),
            original=int(variations['original'][i]),elo=elo_order[name],shift=elo_order[name]-int(place[i]),games=t.played,
            fest=t.played-t.league_games,ppg=round(float(raw[i]),3),sos=round(float(sos[i]),3),
            adjusted=round(float(components[i,0]),3),points_rank=int(order[0][i]),
            massey=int(order[1][i]),bt=int(order[2][i]),p10=int(bands[0,i]),p90=int(bands[1,i]),
            best_omit=min(drops[i]),worst_omit=max(drops[i])))
    records.sort(key=lambda t:t['rank'])
    validation = []
    if folder == ROOT:
        from tracking import evaluate
        validation = evaluate(season, drops, ORIGINAL)
    data=dict(validation=validation,rows=records,start=focus,latest=max(g.kickoff[:10] for g in games),games=len(games))
    template=ROOT/'composite.html.in'
    evidence = {r['team']:r for r in build_audit(season, folder)}
    assess(records, games, evidence)
    for row in records:
        row.update(spec.identity(clubs[row['team']]['club_id']))
    write(folder/'composite.csv', records)
    if folder == ROOT:
        (ROOT/'RANKINGS.md').write_text(github_table(records, data['latest'], len(games)), encoding='utf-8')
    data['history'] = ranking_history.record(games, records, Season, folder)
    # Match the canonical order of the leave-one-out fits before sorting for display.
    logs = [[] for _ in season.names]
    for k,g in enumerate(season.games):
        for i,opp,gf,ga,site in [(season.h[k],g.away,g.home_goals,g.away_goals,'home'),
                                 (season.a[k],g.home,g.away_goals,g.home_goals,'away')]:
            logs[i].append(dict(date=g.kickoff[:10],time=g.time.timestamp(),opponent=opp,
                                site='neutral' if g.venue_type=='neutral' else site,
                                event=g.competition,score=f'{gf}–{ga}',source=g.source_url,
                                without=drops[i][len(logs[i])]))
    for row in records:
        row['evidence'] = evidence[row['team']]
        idx = season.names.index(row['team'])
        row['results'] = sorted(logs[idx],key=lambda g:g['time'],reverse=True)
        row['tests'] = {name:int(values[idx]) for name,values in variations.items()}
    if template.exists():
        html=template.read_text(encoding='utf-8').replace('__AGE__',spec.age).replace('__YEAR__',spec.season)
        html=html.replace('__ROOT__','' if spec.season==cohort.FIRST else '../../')
        html=html.replace('__DATA__',json.dumps(data).replace('<',r'\u003c'))
        for filename in ('rankings.html','composite.html'):
            (folder/filename).write_text(html,encoding='utf-8')
    return records


if __name__=='__main__':
    build_composite(load())
    cohort.publish()
