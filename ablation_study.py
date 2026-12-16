"""Offline U13 component study. See ablation/PROTOCOL.md. No change to the live model."""
from collections import Counter, defaultdict
from itertools import permutations
from math import log
from statistics import mean, median

from common import ROOT, write
from composite import Season, np
from national_order import Table, START, checked, places, sign
from shrinkage import OLD, current, day
from calibrate import ledger

OUT = ROOT/'ablation'
FROZEN = ROOT/'national_check'
DIGESTS = {
    'summary':'9918e2122acad0decef46827d6bf82c6cda91178fa34ea54e249e9c700150d4d',
    'group_pairs':'3e87d944b2d19e1ff9480560aea4215f50273bc8d299a9400377fc67be8e426a',
    'groups':'36e900e5973c62aa9217faf88501559f7a33ec69c133ff6ce0e1e6258ec84fcf',
    'fest_matches':'1deea5ca07d83d9b6f08292e8267ef16ee5ada4807f5e11307c5cf67873bef9c',
    'archive_matches':'b6a538baccf6a1355343b308912891fc8da328edbe6ea0ece259df8acf257c69',
}
# Same order throughout. 1 = enabled. B is the Bradley–Terry component.
CELLS = {(1,1,1):'full', (0,1,1):'no_schedule', (1,0,1):'no_size', (1,1,0):'drop_bt',
         (0,0,1):'bt_only_switch', (0,1,0):'size_only_switch',
         (1,0,0):'schedule_only_switch', (0,0,0):'all_off'}
EPS = 1e-12


def frozen(name):
    return checked(FROZEN/(name+'.csv'),DIGESTS[name])


def z(x):
    return (x-x.mean())/(x.std() or 1.0)


def logistic_vs_zero(s, bonus=30):
    """Unit ridge, same venue and outcomes. Each opponent remains fixed at 0."""
    offsets=s.site*bonus*log(10)/400
    theta=np.zeros(s.n)
    for _ in range(40):
        home=1/(1+np.exp(-theta[s.h]-offsets))
        away=1/(1+np.exp(-theta[s.a]+offsets))
        gradient=s.total(s.actual-home,1-s.actual-away)-theta
        step=gradient/(1+s.total(home*(1-home),away*(1-away)))
        theta+=step
        if np.max(abs(step))<1e-11:
            return theta
    raise ArithmeticError('Independent logistic fit did not converge')


def scores(games):
    """Named score maps. Display ties never decide the outcome of a test."""
    base=Table(games)
    s=Season(games)
    adjusted,mass,bt=map(z,s.components().T)
    raw=z(s.ppg(s.ones)[0])
    gd=z(np.array([base.gd[t]/base.n[t] for t in s.names]))
    def blend(p,m,b=None):
        return (p+2*m+b)/4 if b is not None else (p+2*m)/3

    vectors=dict(full=blend(adjusted,mass,bt),drop_points=(2*mass+bt)/3,
                 drop_massey=(adjusted+bt)/2,drop_bt=blend(adjusted,mass),
                 adjusted=adjusted,massey=mass,bt=bt,simple_blend=(raw+gd)/2)
    # Additional controls recorded in ablation/EXTRA.md after the first replay.
    vectors['half_points']=(adjusted+mass)/2
    vectors['half_bt']=(bt+mass)/2
    counts=s.total(s.ones,s.ones)
    matrix=s.laplacian(s.ones)+np.eye(s.n)
    def margins(schedule,size,home=.35):
        y=np.clip(s.margin,-5,5) if size else np.sign(s.margin)
        target=y-home*s.site
        rhs=s.total(target,-target)
        return z(np.linalg.solve(matrix,rhs) if schedule else rhs/(counts+1))
    independent=z(logistic_vs_zero(s))
    for (schedule,size,use_bt),key in CELLS.items():
        b=bt if schedule else independent
        vectors[key]=blend(adjusted if schedule else raw,
                           margins(schedule,size),b if use_bt else None)
    vectors['points_unadjusted']=blend(raw,mass,bt)
    vectors['massey_unadjusted']=blend(adjusted,margins(False,True),bt)
    vectors['bt_unadjusted']=blend(adjusted,mass,independent)
    # Change the units of the sign-only venue correction in a sensitivity run.
    sign_bonus=2/(1+10**(-30/400))-1
    vectors['no_size_scaled']=blend(adjusted,margins(True,False,sign_bonus),bt)
    neutral_bt=z(s.bradley_terry(s.ones,0,1))
    vectors['neutral_size']=blend(adjusted,margins(True,True,0),neutral_bt)
    vectors['neutral_sign']=blend(adjusted,margins(True,False,0),neutral_bt)
    result={k:dict(zip(s.names,map(float,x))) for k,x in vectors.items()}
    result['tracker']=base.ppg
    result['raw_points']={t:v[0] for t,v in base.ppg.items()}
    result['raw_gd']={t:v[1] for t,v in base.ppg.items()}
    if not np.allclose(vectors['full'],list(base.composite.values()),atol=EPS,rtol=0):
        raise ValueError('Published formula changed')
    return result


def order(x,y):
    if isinstance(x,float) and abs(x-y)<EPS:
        return 0
    return sign(x,y)


def display(scores,field):
    # Suppress floating noise in display ties before stable alphabetical sorting.
    return places({t:round(x,12) if isinstance(x,float) else x for t,x in scores.items()},field)


def cases():
    """Reuse the prior study's pair selection and outcomes, never its fitted scores."""
    def eligible(rows):
        return [r for r in rows if min(int(r['games_a']),int(r['games_b']))>=8]
    pairs=frozen('group_pairs')
    matches=frozen('fest_matches')
    group=eligible(pairs)
    fest=eligible(matches)
    archive=frozen('archive_matches')
    earliest={}
    for r in archive:
        earliest.setdefault(frozenset((r['a'],r['b'])),r)
    later=[r for r in fest if r['date']>START]
    samples=dict(group_points=group,group_points_all_counts=pairs,
        group_gd=group,two_shared_opponents=group,fest=fest,fest_all_counts=matches,
        group_fixtures=[r for r in fest if r['stage'].isdigit()],
        opening_day=[r for r in fest if r['date']==START],later_frozen=later,
        later_after_first_day=later,later_rolling=later,archive=archive,
        archive_first=list(earliest.values()),archive_home_won=[r for r in archive if r['outcome']=='1'],
        archive_away_won=[r for r in archive if r['outcome']=='-1'],
        group_same_count=[r for r in group if r['games_a']==r['games_b']],
        fest_same_count=[r for r in fest if r['games_a']==r['games_b']])
    for name,rows in samples.items():
        target={'group_gd':'gd_order','two_shared_opponents':'common_order'}.get(name,'outcome')
        yield name,[dict(r,answer=int(r[target])) for r in rows if int(r[target])]


def cutoff(test,r):
    if test.startswith('archive'):
        return 'archive'
    if test=='later_after_first_day':
        return 'day1'
    if test=='later_rolling':
        return {'2026-12-12':'day1','2026-12-13':'day2'}[r['date']]
    return 'before'


def compare(test,rows,models):
    """Columns give agreement credits for the identical list of held-out comparisons."""
    records=[]
    for r in rows:
        fit=cutoff(test,r)
        record=dict(test=test,fit=fit,stage=r['stage'],a=r['a'],b=r['b'],
                    a_higher=r['answer']==1,ids=r['ids'])
        for name,values in models[fit].items():
            choice=order(values[r['a']],values[r['b']])
            record[name]=(1+choice*r['answer'])/2
        records.append(record)
    return records


def credit_columns(records,methods):
    return {k:np.array([r[k] for r in records]) for k in methods}


def summarize(test,cols):
    for name,x in cols.items():
        diff=x-cols['full']
        yield dict(test=test,method=name,n=len(x),credit=x.sum(),pct=round(100*x.mean(),4),
                   vs_full=diff.sum(),vs_ppg=(x-cols['tracker']).sum(),
                   better=int((diff>0).sum()),worse=int((diff<0).sum()),ties=int((x==.5).sum()))


def leaders(models,games):
    ids={g.match_id:(g.home,g.away) for g in games}
    records=[]
    for r in frozen('groups'):
        if r['eligible']!='4' or not r['leader'] or r['complete']!='True':
            continue
        group={t for mid in r['ids'].split() for t in ids[mid]}
        entry=dict(stage=r['stage'],leader=r['leader'],ids=r['ids'])
        for name,values in models.items():
            top=max(values[t] for t in group)
            best=[t for t in group if order(values[t],top)==0]
            entry[name]=int(r['leader'] in best)/len(best)
        records.append(entry)
    return records


def shapley(cols):
    """Per-observation average over the six routes from all off to all on."""
    names=['schedule','margin_size','bradley_terry']
    effects={k:np.zeros(len(cols['full'])) for k in names}
    for path in permutations(range(3)):
        bits=[0,0,0]
        before=cols['all_off']
        for i in path:
            bits[i]=1
            after=cols[CELLS[tuple(bits)]]
            effects[names[i]]+=(after-before)/6
            before=after
    effects['baseline_step']=cols['all_off']-cols['tracker']
    if not np.allclose(sum(effects.values()),cols['full']-cols['tracker']):
        raise ValueError('Attribution failed to reconcile')
    return effects


def contrasts(cols):
    for name,x in cols.items():
        if name!='full':
            yield 'full_minus_'+name,cols['full']-x
    yield 'neutral_size_minus_sign',cols['neutral_size']-cols['neutral_sign']
    for key,val in shapley(cols).items():
        yield 'allocation_'+key,val


def robustness(test,rows,cols):
    """Positive values favor the full model, except for explicitly named allocations."""
    regions=sorted({r[k] for r in rows for k in ('region_a','region_b')})
    region_masks=[np.array([c not in (r['region_a'],r['region_b']) for r in rows]) for c in regions]
    primary=test=='group_points'
    if primary:
        groups=sorted({r['stage'] for r in rows},key=int)
        masks=np.array([[r['stage']==k for r in rows] for k in groups])
        n=masks.sum(axis=1)
        draws=np.random.default_rng(2014).integers(len(groups),size=(20000,len(groups)))
        denom=n[draws].sum(axis=1)
    for label,x in contrasts(cols):
        row=dict(test=test,contrast=label,net=round(x.sum(),6),pp=round(x.mean()*100,4),
                 low_pp=None,high_pp=None,min_drop_group=None,max_drop_group=None,
                 min_drop_region=None,max_drop_region=None)
        if primary:
            delta=masks@x
            boot=100*delta[draws].sum(axis=1)/denom
            low,high=np.quantile(boot,[.025,.975])
            omit=100*(x.sum()-delta)/(len(x)-n)
            row.update(low_pp=round(low,4),high_pp=round(high,4),
                       min_drop_group=round(omit.min(),4),max_drop_group=round(omit.max(),4))
        if test in ('group_points','fest'):
            omit=[100*x[mask].mean() for mask in region_masks if mask.any()]
            row.update(min_drop_region=round(min(omit),4),max_drop_region=round(max(omit),4))
        yield row



def rankings(models,field):
    return {m:display(score,field) for m,score in models.items()}


def winner_checks(games,models):
    """Refit once per decisive match. Positive movement means a win helped."""
    field=set(models['full'])
    ranks=rankings(models,field)
    checks=[]
    for i,g in enumerate(games):
        if g.home_goals==g.away_goals:
            continue
        winner=g.home if g.home_goals>g.away_goals else g.away
        reduced=scores(games[:i]+games[i+1:])
        if set(reduced['full'])!=field:
            raise ValueError('The omitted match changed the field')
        row=dict(id=g.match_id,winner=winner,margin=abs(g.home_goals-g.away_goals),
                 competition=g.competition,source_url=g.source_url)
        for method,score in reduced.items():
            # Only the winning team's position is needed for the omission test.
            before=display(score,field)[winner]
            row[method]=before-ranks[method][winner]
        checks.append(row)
    return checks


def team_tables(games,models,checks):
    counts=Counter(t for g in games for t in (g.home,g.away))
    field={t for t,n in counts.items() if n>=8}
    positions=rankings(models,field)
    reference=positions['full']
    rows,summary=[],[]
    for t in sorted(counts):
        rows.append(dict(team=t,games=counts[t],**{k:v.get(t) for k,v in positions.items()}))
    for name,ranks in positions.items():
        moves=[abs(ranks[t]-reference[t]) for t in field]
        wins=[r[name] for r in checks]
        summary.append(dict(method=name,eligible=len(field),changed=sum(m>0 for m in moves),
                median=median(moves),mean=round(mean(moves),3),max_move=max(moves),
                over_ten=sum(m>10 for m in moves),
                shared_top20=sum(ranks[t]<=20 and reference[t]<=20 for t in field),
                wins=len(wins),lower=sum(m<0 for m in wins),unchanged=wins.count(0),
                higher=sum(m>0 for m in wins),worst=min(wins)))
    return rows,summary


def main():
    games=current()
    archive=ledger(OLD)
    models={k:scores([g for g in games if day(g)<d]) for k,d in
            [('before',START),('day1','2026-12-12'),('day2','2026-12-13')]}
    models['archive']=scores([g for g in archive if day(g)<'2026-01-01'])
    methods=list(models['before'])
    original={r['test']:r for r in frozen('summary')}
    results=defaultdict(list)
    for test,rows in cases():
        records=compare(test,rows,models)
        cols=credit_columns(records,methods)
        if test in original:
            old=original[test]
            if (len(rows)!=int(old['compared']) or cols['full'].sum()!=float(old['composite_credit'])
                    or cols['tracker'].sum()!=float(old['ppg_credit'])):
                raise ValueError(f'Different benchmark at {test}')
        results['summary'].extend(summarize(test,cols))
        results['contrasts'].extend(robustness(test,rows,cols))
        if test in ('group_points','fest','two_shared_opponents','archive'):
            results['comparisons'].extend(records)
    result=leaders(models['before'],games)
    results['leaders']=result
    results['summary'].extend(summarize('leader',credit_columns(result,methods)))
    final=scores(games)
    before=models['before']
    field=Table([g for g in games if day(g)<START]).eligible
    prior=rankings(before,field)
    results['before']=[dict(team=t,**{m:r[t] for m,r in prior.items()}) for t in sorted(field)]
    results['winner_gain']=winner_checks(games,final)
    results['ranks'],results['impact']=team_tables(games,final,results['winner_gain'])
    for k,rows in results.items():
        write(OUT/(k+'.csv'),rows)


if __name__=='__main__':
    main()
