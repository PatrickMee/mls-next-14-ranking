"""Offline U13 composite vs PPG checks. Run from the root. See national_check/PROTOCOL.md."""
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
from statistics import mean

from calibrate import ledger
from common import ROOT, read, write
from composite import Season, np
from shrinkage import OLD, current, day

OUT = ROOT/'national_check'
START = '2026-12-11'
MINIMUM = 8


def checked(path, digest):
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(f'Unexpected revision of {path.name}')
    return read(path)


def points(a,b):
    return 3 if a>b else int(a==b)


def totals(games):
    n, pts, gd = Counter(), Counter(), Counter()
    opponents = defaultdict(set)
    for g in games:
        for t,o,a,b in ((g.home,g.away,g.home_goals,g.away_goals),
                        (g.away,g.home,g.away_goals,g.home_goals)):
            n[t]+=1
            pts[t]+=points(a,b)
            gd[t]+=a-b
            opponents[t].add(o)
    return n,pts,gd,opponents


def places(scores, field):
    names=sorted(sorted(field),key=scores.get,reverse=True)
    return {t:i for i,t in enumerate(names,1)}


class Table:
    def __init__(self,games):
        self.n,self.pts,self.gd,self.rivals=totals(games)
        s=Season(games)
        self.composite=dict(zip(s.names,map(float,s.scores())))
        self.opponent_ppg=dict(zip(s.names,map(float,s.ppg(s.ones)[1])))
        self.ppg={t:(Fraction(self.pts[t],n),Fraction(self.gd[t],n)) for t,n in self.n.items()}
        self.eligible={t for t,n in self.n.items() if n>=MINIMUM}
        self.regions={t:c for g in games if g.competition=='league'
                      for t,c in [(g.home,g.home_conf),(g.away,g.away_conf)]}
        self.c_rank=places(self.composite,self.eligible)
        self.p_rank=places(self.ppg,self.eligible)


def sign(a,b):
    return int(a>b)-int(a<b)


def credit(order,outcome):
    return (1+order*outcome)/2 if outcome else None


def comparison(table,base,a,b,outcome,stage,match_ids):
    """Positive outcome favors A. The base table fixes which teams can be compared."""
    co=sign(table.composite[a],table.composite[b])
    po=sign(table.ppg[a],table.ppg[b])
    return dict(stage=stage,a=a,b=b,region_a=base.regions[a],region_b=base.regions[b],
                games_a=base.n[a],games_b=base.n[b],outcome=outcome,composite_order=co,
                ppg_order=po,composite=credit(co,outcome),ppg=credit(po,outcome),ids=match_ids)


def rate(x,n):
    return round(100*x/n,4) if n else None


def summary(test,rows):
    informative=[r for r in rows if r['outcome']]
    n=len(informative)
    c=sum(r['composite'] for r in informative)
    p=sum(r['ppg'] for r in informative)
    return dict(test=test,teams=len({r[k] for r in rows for k in ('a','b')}),
        total=len(rows),equal=len(rows)-n,compared=n,composite_credit=c,ppg_credit=p,
        composite_pct=rate(c,n),ppg_pct=rate(p,n),difference_pp=rate(c-p,n),
        composite_only=sum(r['composite']==1 and r['ppg']==0 for r in informative),
        ppg_only=sum(r['composite']==0 and r['ppg']==1 for r in informative),
        same_right=sum(r['composite']==r['ppg']==1 for r in informative),
        same_wrong=sum(r['composite']==r['ppg']==0 for r in informative),
        order_ties=sum(0.5 in (r['composite'],r['ppg']) for r in informative))


def group_results(fest,stages,base):
    groups=defaultdict(list)
    for g in fest:
        k=stages[g.match_id]
        if k.isdigit():
            groups[k].append(g)
    audit,standings,pairs=[],[],[]
    used=set()
    for k in sorted(groups,key=int):
        games=groups[k]
        n,pts,gd,_=totals(games)
        ids=' '.join(sorted(g.match_id for g in games))
        meetings={frozenset((g.home,g.away)):g for g in games}
        complete=len(n)==4 and len(meetings)==len(games)==6 and set(n.values())=={3}
        entry=dict(stage=k,teams=len(n),fixtures=len(games),complete=complete,
                   eligible=len(set(n)&base.eligible),leader='',composite_top='',ppg_top='',
                   composite_credit=None,ppg_credit=None,ids=ids)
        audit.append(entry)
        if not complete:
            continue
        if used.intersection(n):
            raise ValueError('Team belongs to multiple complete groups')
        used.update(n)
        for t in sorted(n):
            standings.append(dict(stage=k,team=t,points=pts[t],gd=gd[t],prior=base.n[t],
                                  composite_rank=base.c_rank.get(t),ppg_rank=base.p_rank.get(t),ids=ids))
        leaders=[t for t in n if pts[t]==max(pts.values())]
        if len(leaders)==1:
            entry['leader']=leaders[0]
            if entry['eligible']==4:
                for name,keys in [('composite',base.composite),('ppg',base.ppg)]:
                    top=max(keys[t] for t in n)
                    best=[t for t in sorted(n) if keys[t]==top]
                    entry[name+'_top']=' | '.join(best)
                    entry[name+'_credit']=int(leaders[0] in best)/len(best)
        for a,b in combinations(sorted(n),2):
            if a not in base.regions or b not in base.regions or base.regions[a]==base.regions[b]:
                continue
            direct=meetings[frozenset((a,b))]
            x,y=direct.home_goals,direct.away_goals
            if direct.home==b:
                x,y=y,x
            common_a,common_b=pts[a]-points(x,y),pts[b]-points(y,x)
            r=comparison(base,base,a,b,sign(pts[a],pts[b]),k,ids)
            r.update(points_a=pts[a],points_b=pts[b],gd_a=gd[a],gd_b=gd[b],
                     gd_order=sign((pts[a],gd[a]),(pts[b],gd[b])),
                     common_a=common_a,common_b=common_b,common_order=sign(common_a,common_b),
                     head_to_head=direct.match_id)
            pairs.append(r)
    return audit,standings,pairs


def alternative(rows,key):
    return [dict(r,outcome=r[key],composite=credit(r['composite_order'],r[key]),
                 ppg=credit(r['ppg_order'],r[key])) for r in rows]


def fixtures(games,stages,base,table,*,domestic=False):
    results=[]
    for g in games:
        a,b=g.home,g.away
        if a not in base.regions or b not in base.regions:
            continue
        if (base.regions[a]==base.regions[b]) != domestic:
            continue
        r=comparison(table,base,a,b,sign(g.home_goals,g.away_goals),
                     stages.get(g.match_id,'league'),g.match_id)
        r.update(date=day(g),goals_a=g.home_goals,goals_b=g.away_goals,source_url=g.source_url)
        results.append(r)
    return results


def eligible(rows):
    return [r for r in rows if min(r['games_a'],r['games_b'])>=MINIMUM]


def checks(label,rows):
    yield summary(label+'_same_count',[r for r in rows if r['games_a']==r['games_b']])
    for region in sorted({r[k] for r in rows for k in ('region_a','region_b')}):
        kept=[r for r in rows if region not in (r['region_a'],r['region_b'])]
        yield summary(label+'_without_'+region,kept)


def group_uncertainty(rows):
    groups=[]
    for k in sorted({r['stage'] for r in rows},key=int):
        groups.append(summary(k,[r for r in rows if r['stage']==k]))
    usable=[g for g in groups if g['compared']]
    counts=np.array([g['compared'] for g in usable])
    gap=np.array([g['composite_credit']-g['ppg_credit'] for g in usable])
    idx=np.random.default_rng(2014).integers(len(usable),size=(20000,len(usable)))
    diff=100*gap[idx].sum(axis=1)/counts[idx].sum(axis=1)
    low,high=np.quantile(diff,[.025,.975])
    return groups,dict(groups=len(usable),equal_weight_pp=round(float((100*gap/counts).mean()),4),
                       low_pp=round(float(low),4),high_pp=round(float(high),4))


def disagreement_audit(rows,base):
    """Exploratory description of the comparisons that distinguish the methods."""
    for r in rows:
        if not r['outcome'] or r['composite_order']*r['ppg_order']!=-1:
            continue
        a,b=r['a'],r['b']
        if r['composite_order']<0:
            a,b=b,a
        yield dict(stage=r['stage'],composite_higher=a,ppg_higher=b,
                   more_group_points=a if r['composite']==1 else b,
                   composite_rank_a=base.c_rank[a],composite_rank_b=base.c_rank[b],
                   ppg_rank_a=base.p_rank[a],ppg_rank_b=base.p_rank[b],
                   opponents_a=round(base.opponent_ppg[a],5),opponents_b=round(base.opponent_ppg[b],5),
                   gd_per_game_a=round(float(base.ppg[a][1]),5),gd_per_game_b=round(float(base.ppg[b][1]),5),
                   points_a=r['points_a'] if a==r['a'] else r['points_b'],
                   points_b=r['points_b'] if a==r['a'] else r['points_a'],ids=r['ids'])


def team_results(base,full,games,tracker):
    before=places(base.composite,base.n)
    pp=places(base.ppg,base.n)
    after=places(full.composite,base.eligible)
    fest=[g for g in games if g.competition=='Fest']
    fn,fp,_,fo=totals(fest)
    for t in sorted(base.n):
        # Keep indirect effects by retaining every other team's event games.
        omit=after.get(t)
        if fn[t] and t in base.eligible:
            other=Table([g for g in games if g.competition!='Fest' or t not in (g.home,g.away)])
            omit=places(other.composite,base.eligible)[t]
        yield dict(team=t,region=base.regions[t],league=base.n[t],opponents=len(base.rivals[t]),
            points=base.pts[t],gd=base.gd[t],ppg_full=pp[t],tracker=tracker[t],composite_full=before[t],
            ppg=base.p_rank.get(t),composite=base.c_rank.get(t),fest=fn[t],fest_opponents=len(fo[t]),
            fest_points=fp[t],after_same_field=after.get(t),without_own_fest=omit,
            after_display=full.c_rank.get(t))


def main():
    games=current()
    league=[g for g in games if day(g)<START]
    fest=[g for g in games if day(g)>=START]
    if not (len(league)==736 and all(g.competition=='league' for g in league)
            and all(g.competition=='Fest' and g.venue_type=='neutral' for g in fest)):
        raise ValueError('Unexpected fixture set')
    meta=checked(ROOT/'v1'/'fest.csv','b699e283777223463eaead4d762b5f65ec5cf732c8edcae7adfb3e10f5db0872')
    stages={r['match_id']:r['stage'] for r in meta if r['home_division']==r['away_division']=='HD'}
    observed=checked(ROOT/'benchmark'/'observations.csv','4949732b7b8cabbf83502d11a62cb93aab1ef59b76d78aa48674cfae7c5ee771')
    tracker={r['team']:int(r['rank']) for r in observed if r['source']=='Tracker'}
    base,full=Table(league),Table(games)
    audit,standings,pairs=group_results(fest,stages,base)
    main_pairs=eligible(pairs)
    groups,interval=group_uncertainty(main_pairs)
    all_games=fixtures(fest,stages,base,base)
    direct=eligible(all_games)
    summaries=[]
    def add(name,rows):
        summaries.append(summary(name,rows))
    add('group_points',main_pairs)
    add('group_points_all_counts',pairs)
    add('group_gd',alternative(main_pairs,'gd_order'))
    add('two_shared_opponents',alternative(main_pairs,'common_order'))
    add('fest',direct)
    add('fest_all_counts',all_games)
    add('group_fixtures',[r for r in direct if r['stage'].isdigit()])
    add('opening_day',[r for r in direct if r['date']==START])
    robustness=list(checks('group',main_pairs))+list(checks('fest',direct))
    for k in groups:
        robustness.append(summary('drop_group_'+k['test'],[r for r in main_pairs if r['stage']!=k['test']]))
    # At each cutoff, use the identical list of later opponents for both methods.
    later=[r for r in direct if r['date']>START]
    add('later_frozen',later)
    first=Table([g for g in games if day(g)<=START])
    updated=eligible(fixtures([g for g in fest if day(g)>START],stages,base,first))
    add('later_after_first_day',updated)
    rolling=[]
    for d in sorted({r['date'] for r in later}):
        prior=Table([g for g in games if day(g)<d])
        rolling.extend(eligible(fixtures([g for g in fest if day(g)==d],stages,base,prior)))
    add('later_rolling',rolling)
    if not [r['ids'] for r in later]==[r['ids'] for r in updated]==[r['ids'] for r in rolling]:
        raise ValueError('Later fixtures differ')
    archive=ledger(OLD)
    fall=Table([g for g in archive if day(g)<'2026-01-01'])
    spring=sorted([g for g in archive if day(g)>='2026-01-01'],key=lambda g:(day(g),g.match_id))
    local=eligible(fixtures(spring,{},fall,fall,domestic=True))
    earliest={}
    for r in local:
        earliest.setdefault(frozenset((r['a'],r['b'])),r)
    add('archive',local)
    add('archive_first',list(earliest.values()))
    add('archive_home_won',[r for r in local if r['outcome']==1])
    add('archive_away_won',[r for r in local if r['outcome']==-1])
    def export(name,rows):
        write(OUT/(name+'.csv'),rows)
    export('summary',summaries)
    export('robustness',robustness)
    export('groups',audit)
    export('group_standings',standings)
    export('group_pairs',pairs)
    export('disagreements',disagreement_audit(main_pairs,base))
    # Additional sensitivity. Keep the fitted order unchanged and remove pairs involving t.
    export('omit_team',[summary(t,[r for r in main_pairs if t not in (r['a'],r['b'])])
                        for t in sorted({r[k] for r in main_pairs for k in ('a','b')})])
    export('reference',[dict(team=t,through=max(map(day,games)),games=full.n[t],
                             composite=full.c_rank[t],ppg_all=full.p_rank[t],
                             ppg_league=base.p_rank.get(t))
                        for t in sorted(full.eligible,key=full.c_rank.get)])
    export('by_group',groups)
    export('interval',[interval])
    export('teams',team_results(base,full,games,tracker))
    export('fest_matches',all_games)
    export('later_matches',[dict(fit=name,**r) for name,rows in
           [('frozen',later),('day_one',updated),('rolling',rolling)] for r in rows])
    export('archive_matches',local)
    missing=[]
    for g in fest:
        a,b=g.home,g.away
        reason=('no prior league record' if {a,b}-base.regions.keys() else
                'same region' if base.regions[a]==base.regions[b] else
                'fewer than eight' if min(base.n[a],base.n[b])<MINIMUM else '')
        if reason:
            missing.append(dict(match_id=g.match_id,home=a,away=b,reason=reason,source_url=g.source_url))
    export('excluded_fest_matches',missing)
    print(summaries[0],interval)


if __name__=='__main__':
    main()
