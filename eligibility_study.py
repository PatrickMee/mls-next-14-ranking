"""Offline Phase 6B/6C replay. Run from the root. See phase6/PROTOCOL.md."""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from statistics import mean, median

from calibrate import ledger
from common import ROOT, read, write
from cohort import select
from composite import Season, np
from elo import load
from shrinkage import OLD, NEW, current, day

OUT = ROOT/'phase6'
CUTS = range(4, 13)
BASE = 'fixed8'
SCREENS = ('early', 'schedule', 'omission', 'seven_only', 'strict')
METHODS = [f'fixed{k}' for k in CUTS] + list(SCREENS)


def order(games):
    season = Season(games)
    return dict(zip(season.names, map(int, season.order())))


def place(ranks, name, field):
    return 1 + sum(ranks[x] < ranks[name] for x in field)


def pct(values):
    return round(100 * mean(values), 4) if values else None


def midpoint(values):
    return median(values) if values else None


def passed(policy, count, evidence):
    if policy.startswith('fixed'):
        return count >= int(policy[5:])
    if count >= (10 if policy == 'strict' else 8):
        return True
    if count < (7 if policy == 'seven_only' else 6):
        return False
    if policy in ('schedule', 'omission'):
        return evidence[policy]
    return evidence['screen']


@dataclass
class Snapshot:
    date: str
    counts: Counter
    ranks: dict
    evidence: dict


def indicators(past, ranks, targets):
    """Use only results known by the end of this date. Refit both sides once per omission."""
    opponents = defaultdict(Counter)
    points = defaultdict(Counter)
    regions = {}
    for g in past:
        if g.competition == 'league':
            regions.update({g.home:g.home_conf, g.away:g.away_conf})
        for t, o, a, b in [(g.home,g.away,g.home_goals,g.away_goals),
                            (g.away,g.home,g.away_goals,g.home_goals)]:
            opponents[t][o] += 1
            points[t][o] += 3 if a>b else int(a==b)
    linked = {t for t in regions if any(o in regions and regions[t]!=regions[o]
                                        for o in opponents[t])}
    influence = defaultdict(list)
    for i,g in enumerate(past):
        affected = targets.intersection((g.home,g.away))
        if not affected:
            continue
        reduced = order(past[:i]+past[i+1:])
        if len(reduced) != len(ranks):
            continue
        for t in affected:
            influence[t].append(abs(ranks[t]-reduced[t]))
    result = {}
    for t in sorted(targets):
        rivals = opponents[t]
        n = sum(rivals.values())
        other = {o:sum(opponents[o].values())-rivals[o] for o in rivals}
        rates = [(sum(points[o].values())-points[o][t])/m for o,m in other.items() if m]
        ppg = mean(rates) if rates else None
        span = max(rates)-min(rates) if len(rates)>=2 else None
        experienced = sum(m>=4 for m in other.values())
        shift = max(influence[t]) if len(influence[t])==n else None
        schedule = len(rivals)>=5 and experienced>=4
        omission = shift is not None and shift<=10
        result[t] = dict(distinct=len(rivals), established=experienced, max_shift=shift,
            other_ppg=round(ppg,5) if rates else None, ppg_opponents=len(rates),
            span=round(span,5) if span is not None else None,
            variety=len(rivals)>=5, experience=experienced>=4, schedule=schedule,
            omission=omission, screen=schedule and omission,
            strength=ppg>=1.5 if rates else None, spread=span>=1 if span is not None else None,
            bridge=t in linked or bool(linked.intersection(rivals)))
    return result


def replay(games, reported=None):
    reported = reported or {}
    daily = defaultdict(list)
    for g in games:
        daily[reported.get(g.match_id, day(g))].append(g)
    past, snapshots = [], []
    counts = Counter()
    for d,batch in sorted(daily.items()):
        past.extend(batch)
        played = [n for g in batch for n in (g.home,g.away)]
        counts.update(played)
        ranks = order(past)
        targets = {n for n in played if 6<=counts[n]<=9}
        info = indicators(past,ranks,targets) if targets else {}
        snapshots.append(Snapshot(d,counts.copy(),ranks,info))
    return snapshots


def admissions(snaps):
    """Once admitted, a team stays ranked. Evidence is checked on its match days."""
    starts = {key:{} for key in METHODS}
    for i,s in enumerate(snaps):
        for t,n in s.counts.items():
            if i and snaps[i-1].counts[t]==n:
                continue
            for key,teams in starts.items():
                if t not in teams and passed(key,n,s.evidence.get(t)):
                    teams[t]=i
    return starts


def checkpoint(counts,n,exact):
    i=bisect_left(counts,n)
    if i==len(counts):
        return None,'pending'
    if exact and counts[i]!=n:
        return None,'skipped'
    return i,'observed'


def observed(snaps, starts, team, policy, exact, counts):
    """Use a common full field to score stability. Also compute live-style display changes."""
    if exact:
        i,state = checkpoint(counts,int(policy[5:]),True)
    else:
        i=starts[policy].get(team)
        state='observed' if i is not None else 'pending'
    row=dict(team=team,policy=policy,start_status=state,date=None,count=None,field=None,
             rank=None,display=None,follow_status=None,follow_date=None,added=None,
             after=None,move=None,stable=None,large=None,display_after=None,display_move=None,
             final_gap=None)
    if i is None:
        return row
    s=snaps[i]
    j,status=checkpoint(counts,counts[i]+5,exact)
    def display(k):
        field=[t for t,idx in starts[policy].items() if idx<=k]
        return place(snaps[k].ranks,team,field)
    row.update(date=s.date,count=counts[i],field=len(s.ranks),rank=s.ranks[team],
               display=display(i),follow_status=status,
               final_gap=abs(s.ranks[team]-place(snaps[-1].ranks,team,s.ranks)))
    if j is not None:
        end=snaps[j]
        after=place(end.ranks,team,s.ranks)
        move=abs(after-s.ranks[team])
        row.update(follow_date=end.date,added=counts[j]-counts[i],after=after,move=move,
                   stable=move<=10,large=move>20,display_after=display(j),
                   display_move=abs(row['display']-display(j)))
    return row


def paired(pairs, regions):
    """Each pair is the same team at a candidate and eight. Positive gain favors candidate."""
    deltas=[int(a['stable'])-int(b['stable']) for a,b in pairs]
    low=high=None
    leave=[]
    if deltas:
        rng=np.random.default_rng(2014)
        boot=rng.choice(deltas,size=(10000,len(deltas))).mean(axis=1)
        low,high=[round(100*float(v),3) for v in np.quantile(boot,[.025,.975])]
        for region in sorted(set(regions.values())):
            kept=[d for d,(a,b) in zip(deltas,pairs) if regions.get(a['team'])!=region]
            if kept:
                leave.append(pct(kept))
    return dict(pairs=len(pairs),wins=deltas.count(1),losses=deltas.count(-1),
        candidate_stable=sum(a['stable'] for a,b in pairs),eight_stable=sum(b['stable'] for a,b in pairs),
        gain_pp=pct(deltas),low_pp=low,high_pp=high,leave_min_pp=min(leave,default=None),
        leave_max_pp=max(leave,default=None),
        large_change_pp=pct([int(a['large'])-int(b['large']) for a,b in pairs]),
        candidate_shown=sum(a['display_move']<=10 for a,b in pairs),
        eight_shown=sum(b['display_move']<=10 for a,b in pairs),
        display_gain_pp=pct([int(a['display_move']<=10)-int(b['display_move']<=10) for a,b in pairs]),
        median_days_saved=midpoint([(date.fromisoformat(b['date'])-
                                     date.fromisoformat(a['date'])).days for a,b in pairs]))


def summary(year,mode,policy,rows,base,snaps,starts,regions,subset='all'):
    field=len(rows)
    year0=year[:4]
    # Eligibility dates depend on reaching the minimum, even if an exact count was skipped.
    early=sum(i<starts[BASE].get(t,len(snaps)) for t,i in starts[policy].items())
    late=sum(i<starts[policy].get(t,len(snaps)) for t,i in starts[BASE].items())
    paired_rows=[(r,base[t]) for t,r in rows.items() if r['move'] is not None and base[t]['move'] is not None]
    if subset=='early':
        paired_rows=[(a,b) for a,b in paired_rows if a['date']<b['date']]
    elif subset=='late':
        paired_rows=[(a,b) for a,b in paired_rows if a['date']>b['date']]
    elif subset=='before_fest':
        paired_rows=[(a,b) for a,b in paired_rows if max(a['follow_date'],b['follow_date'])<'2026-12-11']
    comp=dict(season=year,mode=mode,policy=policy,subset=subset,**paired(paired_rows,regions))
    if subset!='all':
        return comp
    seen=[r for r in rows.values() if r['date']]
    valid=[r for r in seen if r['move'] is not None]
    def coverage(key,month):
        return sum(snaps[i].date<=year0+month for i in starts[key].values())
    dec=coverage(policy,'-12-13')
    comp.update(total=field,nov15=coverage(policy,'-11-15'),dec13=dec,
        coverage_change_pp=round(100*(dec-coverage(BASE,'-12-13'))/field,4),
        ever=len(starts[policy]),earlier=early,later=late,
        starts=len(seen),skipped_start=sum(r['start_status']=='skipped' for r in rows.values()),
        pending_start=sum(r['start_status']=='pending' for r in rows.values()),
        skipped_end=sum(r['follow_status']=='skipped' for r in seen),
        pending_end=sum(r['follow_status']=='pending' for r in seen),
        observed=len(valid),stable=sum(r['stable'] for r in valid),
        stable_pct=pct([r['stable'] for r in valid]),large_pct=pct([r['large'] for r in valid]),
        median_move=midpoint([r['move'] for r in valid]),
        shown_stable_pct=pct([r['display_move']<=10 for r in valid]),
        median_final_gap=midpoint([r['final_gap'] for r in seen]) if year==OLD else None)
    return comp


def contrast(year,rows):
    for n in (6,7):
        all_rows=[r for r in rows if r['count']==n]
        for key in ('variety','experience','schedule','omission','screen','strength','spread','bridge'):
            sample=[r for r in all_rows if r['stable'] is not None and r[key] is not None]
            yes=[r for r in sample if r[key]]
            no=[r for r in sample if not r[key]]
            # Weight quintile contrasts by number of passers with comparable non-passers.
            differences=[]
            for q in range(1,6):
                a=[r['stable'] for r in yes if r['quintile']==q]
                b=[r['stable'] for r in no if r['quintile']==q]
                if a and b:
                    differences.extend([mean(a)-mean(b)]*len(a))
            yield dict(season=year,count=n,indicator=key,passed=len(yes),failed=len(no),
                pass_pct=pct([r['stable'] for r in yes]),fail_pct=pct([r['stable'] for r in no]),
                matched_passers=len(differences),adjusted_diff_pp=pct(differences))


def random_benchmark(year,early,operational,base):
    """Contrast selective vs equally frequent random acceleration, within count and rank band."""
    cells=[]
    for k in (6,7):
        candidates=operational['fixed'+str(k)]
        for q in range(1,6):
            pairs=[(a,base[t]) for t,a in candidates.items() if a['count']==k
                   and quintile(a)==q and a['stable'] is not None and base[t]['stable'] is not None]
            selected=[(a,b) for a,b in pairs if early[a['team']]['count']==k]
            supported=0<len(selected)<len(pairs)
            cells.append(dict(season=year,count=k,quintile=q,pool=len(pairs),
                early=len(selected),supported=supported,
                selective_pp=paired_rate(selected),random_pp=paired_rate(pairs)))
    pool=[c for c in cells if c['supported']]
    def average(key):
        values=[c[key] for c in pool for _ in range(c['early'])]
        return round(mean(values),4) if values else None
    a,b=average('selective_pp'),average('random_pp')
    return cells,dict(season=year,supported=sum(c['early'] for c in pool),
                      selective_pp=a,random_pp=b,advantage_pp=round(a-b,4) if pool else None)


def paired_rate(rows):
    return pct([int(a['stable'])-int(b['stable']) for a,b in rows])


def quintile(r):
    return 1+(r['rank']-1)*5//r['field']


def study(year,games,reported=None):
    snaps=replay(games,reported)
    starts=admissions(snaps)
    teams=sorted(snaps[-1].counts)
    regions={t:c for g in games if g.competition=='league'
             for t,c in [(g.home,g.home_conf),(g.away,g.away_conf)]}
    counts={t:[s.counts[t] for s in snaps] for t in teams}
    cohorts={}
    outputs=defaultdict(list)
    for mode in ('exact','entry'):
        policies=METHODS if mode=='entry' else METHODS[:len(CUTS)]
        views={key:{t:observed(snaps,starts,t,key,mode=='exact',counts[t]) for t in teams}
               for key in policies}
        cohorts[mode]=views
        for key,rows in views.items():
            args=year,mode,key,rows,views[BASE],snaps,starts,regions
            outputs['summary'].append(summary(*args))
            if key in SCREENS:
                outputs['subsets'].append(summary(*args,'early'))
                if key=='strict':
                    outputs['subsets'].append(summary(*args,'late'))
            if year==NEW and key=='fixed7':
                outputs['subsets'].append(summary(*args,'before_fest'))
            for row in rows.values():
                if year==NEW:
                    row['final_gap']=None
                outputs['observations'].append(dict(season=year,mode=mode,**row))
    entry=cohorts['entry']
    for k in range(6,10):
        for t,r in cohorts['exact']['fixed'+str(k)].items():
            if r['date']:
                i=starts['fixed'+str(k)][t]
                outputs['evidence'].append(dict(season=year,team=t,count=k,date=r['date'],
                    rank=r['rank'],quintile=quintile(r),**snaps[i].evidence[t],stable=r['stable']))
    outputs['diagnostics'].extend(contrast(year,outputs['evidence']))
    cells,result=random_benchmark(year,entry['early'],entry,entry[BASE])
    outputs['cells'].extend(cells)
    outputs['benchmark'].append(result)
    end=snaps[-1]
    if year==NEW:
        # Describe the December snapshot separately. Never use it to determine prior entry.
        provisional=set(teams)-starts[BASE].keys()
        info=indicators(games,end.ranks,provisional)
        for t in sorted(provisional):
            outputs['current_evidence'].append(dict(season=year,team=t,date=end.date,
                games=end.counts[t],rank=end.ranks[t],**info[t],
                admitted=entry['early'][t]['date']))
    for t in teams:
        a,b=entry['early'][t],entry[BASE][t]
        if a['count'] is not None and a['count']<8:
            status='complete' if b['after'] else 'partial' if a['after'] else 'pending'
            outputs['pilot'].append(dict(season=year,team=t,count=a['count'],date=a['date'],
                rank=a['rank'],quintile=quintile(a),eight_date=b['date'],games=end.counts[t],
                status=status,early_move=a['move'],eight_move=b['move'],
                early_display_move=a['display_move'],eight_display_move=b['display_move']))
        r=dict(season=year,team=t,games=end.counts[t],full_rank=end.ranks[t])
        for k in METHODS:
            r[k]=place(end.ranks,t,starts[k]) if t in starts[k] else None
        outputs['positions'].append(r)
    return outputs


def decisions(data):
    summaries=data['summary']
    for k in CUTS:
        if k==8:
            continue
        rows=[r for r in summaries if r['policy']==f'fixed{k}']
        pairs=all(r['pairs']>=30 for r in rows)
        stability=all(r['gain_pp'] is not None and r['gain_pp']>=(-3 if k<8 else 5) for r in rows)
        coverage=all(r['coverage_change_pp']>=-10 for r in rows)
        yield dict(policy=f'fixed{k}',sample=pairs,stability=stability,coverage=coverage,
                   tail=None,random=None,passes=pairs and stability and coverage)
    early=[r for r in data['subsets'] if r['policy']=='early']
    pairs=all(r['pairs']>=30 for r in early) and all(r['supported']>=30 for r in data['benchmark'])
    random=all(r['advantage_pp'] is not None and r['advantage_pp']>0 for r in data['benchmark'])
    stability=all(r['gain_pp'] is not None and r['gain_pp']>=-3 for r in early)
    tail=all(r['large_change_pp'] is not None and r['large_change_pp']<=2 for r in early)
    yield dict(policy='early',sample=pairs,stability=stability,coverage=True,tail=tail,
               random=random,passes=pairs and stability and tail and random)


def extension(path, reported=None):
    reported = reported or {}
    old=current()
    newer=load(path)
    cutoff=max(map(day,old))
    if {g for g in newer if reported.get(g.match_id, day(g))<=cutoff}!=set(old):
        raise ValueError('Missing, late or revised baseline game. Reconcile the ledger separately.')
    season=select(NEW)
    if any(not season.contains(day(g)) for g in newer):
        raise ValueError('Use only the 2026-27 season.')
    return newer


def followup(path, reported=None):
    # Rebuild once to handle skipped counts, changing fields and later admissions identically.
    games=extension(path,reported)
    data=study(NEW,games,reported)
    def key(r):
        return r['mode'],r['policy'],r['team']
    updated={key(r):r for r in data['observations']}
    frozen=[r for r in read(OUT/'observations.csv') if r['season']==NEW]
    pending=[]
    for row in frozen:
        now=updated[key(row)]
        if row['date'] and any(str(now[k])!=row[k] for k in ('date','count','rank','field','display')):
            raise ValueError('Frozen entry changed. Check the formula and inputs.')
        if row['start_status']=='pending' or row['follow_status']=='pending':
            pending.append(now)
    status={r['team']:r['status'] for r in read(OUT/'pilot.csv') if r['season']==NEW}
    fresh=[dict(launch_status=status.get(r['team'],'new'),**r) for r in data['pilot']
           if status.get(r['team'])!='complete']
    target=OUT/'followup'
    write(target/'observations.csv',pending)
    write(target/'pilot.csv',fresh)
    print('Through',max(map(day,games)), 'newly completed early pairs:',
          sum(r['status']=='complete' for r in fresh), 'of',len(fresh))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--followup',type=Path,metavar='APPROVED_LEDGER',
        help='Score open checkpoints separately using a verified extension of the frozen season.')
    args=parser.parse_args()
    if args.followup:
        return followup(args.followup)
    data=defaultdict(list)
    for year,games in ((OLD,ledger(OLD)),(NEW,current())):
        print('Replaying',year,flush=True)
        for name,rows in study(year,games).items():
            data[name].extend(rows)
    data['decisions']=list(decisions(data))
    for name,rows in data.items():
        write(OUT/(name+'.csv'),rows)


if __name__=='__main__':
    main()
