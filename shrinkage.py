"""Offline Phase 3B experiment. See phase3b/PROTOCOL.md for the frozen rules."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from statistics import mean, median
from pathlib import Path

from common import ROOT, read, write
from composite import Season, WEIGHTS, np, ranks
from calibrate import ledger
from elo import load

OUT = ROOT/'phase3b'
CANDIDATE = ROOT/'v1'/'candidate.csv'
DIGEST = '1b3e2f92c13456d26fadb4c1009d874ae14834f4c585f9e626bbdc246f03b0ab'
REFERENCE_DIGEST = '112961c11a1e6f5a16f0f29f44586d4961aac68b379dd79bd00db8fbcdc10955'
OLD, NEW = '2025-26', '2026-27'
STEPS = (4, 6, 8, 10, 12)
CONTROL = 'control'


def current():
    if sha256(CANDIDATE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError('Candidate changed. Use the frozen review ledger.')
    return load(CANDIDATE)


def day(g):
    return g.date if hasattr(g, 'date') else g.kickoff[:10]


def shrink_points(s, prior, opponents=False):
    """Posterior PPG under a pooled Dirichlet prior on wins, draws and losses."""
    meetings = s.directed(s.ones)
    meetings = meetings + meetings.T
    points = s.directed(s.home_pts) + s.directed(s.away_pts).T
    totals, games = points.sum(axis=1), meetings.sum(axis=1)
    center = totals.sum()/games.sum()
    own = (totals + prior*center)/(games + prior)
    if not opponents:
        return own + .45*(s.ppg(s.ones)[1]-1)
    # Cell i,j: remove every i-j game from opponent j AND from its field prior.
    remaining = games.sum() - 2*meetings
    pooled = np.divide(totals.sum()-points-points.T, remaining,
                       out=np.ones_like(remaining), where=remaining>0)
    other = games[None,:]-meetings
    opp = np.divide(totals[None,:]-points.T+prior*pooled, other+prior,
                    out=np.ones_like(other), where=other+prior>0)
    return own + .45*((opp*meetings).sum(axis=1)/games-1)


def combine(parts):
    sd = parts.std(axis=0)
    return (parts-parts.mean(axis=0))/np.where(sd>0,sd,1) @ WEIGHTS


def fits(games):
    """Exactly one component changes in each treatment."""
    s = Season(games)
    base = s.components()
    def order(parts):
        return dict(zip(s.names,map(int,ranks(combine(parts)))))
    result = {CONTROL:order(base)}
    for prior in (2,5,10):
        for label,both in [('points',False),('both',True)]:
            parts = base.copy()
            parts[:,0] = shrink_points(s,prior,both)
            result[f'{label}_{prior}'] = order(parts)
    for penalty in (.5,2,4):
        altered = s.components(penalty=penalty)
        for i,label in [(1,'massey'),(2,'bt')]:
            parts = base.copy()
            parts[:,i] = altered[:,i]
            result[f'{label}_{penalty}'] = order(parts)
    return result


def restrict(order, field):
    return {name:i for i,name in enumerate(sorted(field,key=order.get),1)}


@dataclass
class Snapshot:
    date: str
    counts: Counter
    orders: dict


def replay(games):
    daily = defaultdict(list)
    for g in games:
        daily[day(g)].append(g)
    past, snapshots = [], []
    counts = Counter()
    for date, group in sorted(daily.items()):
        past.extend(group)
        counts.update(t for g in group for t in (g.home,g.away))
        snapshots.append(Snapshot(date,counts.copy(),fits(past)))
    return snapshots


def at_count(snaps, name, n):
    return next((s for s in snaps if s.counts[name]==n),None)


def measure(snaps, conferences):
    end = snaps[-1]
    for name in sorted(end.counts):
        for n in STEPS:
            start = at_count(snaps,name,n)
            if not start:
                continue
            later = at_count(snaps,name,n+5)
            field = start.counts.keys()
            region = [t for t in field if conferences[t]==conferences[name]]
            reference = restrict(end.orders[CONTROL],field)[name]
            local = restrict(end.orders[CONTROL],region)[name]
            common = restrict(later.orders[CONTROL],field)[name] if later else None
            for model,order in start.orders.items():
                rank = order[name]
                after = restrict(later.orders[model],field)[name] if later else None
                yield dict(team=name,conference=conferences[name],games=n,model=model,
                           date=start.date,field=len(field),rank=rank,endpoint=reference,
                           distance=abs(rank-reference),within_distance=abs(restrict(order,region)[name]-local),
                           follow_date=later.date if later else '',follow_control=common,follow_model=after,
                           five_error=abs(rank-common) if later else None,
                           five_own_error=abs(rank-after) if later else None)


def pct(values):
    values = list(values)
    return round(100*mean(values),4) if values else None


def summarize(obs, snaps):
    end = snaps[-1]
    for n in STEPS:
        snap = next(s for s in snaps if 2*sum(g>=n for g in s.counts.values())>=len(end.counts))
        ref = restrict(end.orders[CONTROL],snap.counts)
        for model,order in snap.orders.items():
            sample = [r for r in obs if r['model']==model and r['games']==n]
            follow = [r for r in sample if r['follow_date']]
            yield dict(model=model,games=n,teams=len(sample),missing=len(end.counts)-len(sample),
                       median=median(r['distance'] for r in sample),
                       mae=mean(r['distance'] for r in sample),
                       over20_pct=pct(r['distance']>20 for r in sample),
                       within_mae=mean(r['within_distance'] for r in sample),
                       top_date=snap.date,top_field=len(order),
                       retained=sum(order[t]<=10 and ref[t]<=10 for t in order),
                       followups=len(follow),stable_pct=pct(r['five_error']<=10 for r in follow),
                       own_stable_pct=pct(r['five_own_error']<=10 for r in follow))


def averages(metrics):
    out = []
    for model in sorted({r['model'] for r in metrics}):
        rows = [r for r in metrics if r['model']==model]
        valid = [r for r in rows if r['followups']>=30]
        out.append(dict(model=model,**{k:mean(r[k] for r in rows) for k in
            ('median','mae','over20_pct','retained','within_mae')},
            valid_steps=len(valid), stable_pct=mean(r['stable_pct'] for r in valid) if valid else None))
    return sorted(out,key=lambda r:(r['median'],r['mae'],r['model']))


def cutoffs(year,obs,snaps):
    controls = [r for r in obs if r['model']==CONTROL and r['follow_date']]
    matched = set.intersection(*[{r['team'] for r in controls if r['games']==n} for n in STEPS])
    dates = [year[:4]+'-11-15',year[:4]+'-12-13',snaps[-1].date]
    field = len(snaps[-1].counts)
    for n in STEPS:
        sample = [r for r in controls if r['games']==n]
        pair = [r for r in sample if r['team'] in matched]
        by_date = [next(s for s in reversed(snaps) if s.date<=d) for d in dates]
        totals = [sum(v>=n for v in s.counts.values()) for s in by_date]
        yield dict(season=year,threshold=n,field=field,nov15=totals[0],dec13=totals[1],
                   end=totals[2],unranked_dec=field-totals[1],dec_pct=round(100*totals[1]/field,4),
                   followups=len(sample),stable_pct=pct(r['five_error']<=10 for r in sample),
                   matched=len(pair),matched_pct=pct(r['five_error']<=10 for r in pair))


def study(year,games):
    snaps = replay(games)
    regions = {team:conf for g in games for team,conf in [(g.home,g.home_conf),(g.away,g.away_conf)]}
    obs = list(measure(snaps,regions))
    metrics = list(summarize(obs,snaps))
    summary = averages(metrics)
    for label,rows in [('observations',obs),('metrics',metrics),('summary',summary),
                       ('eligibility',cutoffs(year,obs,snaps))]:
        write(OUT/f'{year}_{label}.csv',rows)
    return summary,metrics


def develop():
    summary,metrics = study(OLD,ledger(OLD))
    best = next(r for r in summary if r['model']!=CONTROL)
    base = next(r for r in summary if r['model']==CONTROL)
    values = {(r['model'],r['games']):r['median'] for r in metrics}
    wins = sum(values[best['model'],n]<values[CONTROL,n] for n in STEPS)
    delta = base['median']-best['median']
    top = base['retained']-best['retained']
    big = best['over20_pct']-base['over20_pct']
    decision = dict(model=best['model'],median_gain=round(delta,4),wins=wins,top_loss=round(top,4),
                    large_shift_change_pp=round(big,4),
                    passes=delta>=1 and wins>=3 and top<=.5 and big<=2)
    print(decision)
    write(OUT/'selection.csv',[decision])



def influence(games, challenger):
    """Freeze eligibility before dropping matches. Keep the same opponent set for all models."""
    counts = Counter(t for g in games for t in (g.home,g.away))
    eligible = {t for t in counts if counts[t]>=8}
    guests = sorted(set(counts)-eligible)
    orders = fits(games)
    frozen = {r['team']:int(r['rank']) for r in read(ROOT/'v1'/'candidate_ranks.csv')}
    if frozen!=orders[CONTROL]:
        raise ValueError('Published candidate did not reproduce')
    ref = []
    for model in orders:
        positions = restrict(orders[model],eligible)
        for name in sorted(counts):
            ref.append(dict(model=model,team=name,games=counts[name],full=orders[model][name],
                            eligible=positions.get(name,''),through=max(map(day,games))))
    write(OUT/'all_models.csv',ref)
    write(OUT/'reference.csv',[r for r in ref if r['model'] in (CONTROL,challenger)])
    details,summary = [],[]
    for label,exclude in [('All provisional',set(guests))]+[(t,{t}) for t in guests]:
        removed = [g for g in games if {g.home,g.away} & exclude]
        others = [g for g in games if not {g.home,g.away} & exclude]
        direct = eligible & {t for g in removed for t in (g.home,g.away)}
        without = fits(others)
        for model,order in orders.items():
            full = restrict(order,eligible)
            reduced = restrict(without[model],eligible)
            gains = {t:reduced[t]-full[t] for t in eligible}
            for segment,group in [('all',eligible),('direct',direct),('indirect',eligible-direct)]:
                shifts = [abs(gains[t]) for t in group]
                summary.append(dict(excluded=label,model=model,segment=segment,teams=len(group),
                    removed_games=len(removed),mean=mean(shifts),median=median(shifts),
                    maximum=max(shifts),changed=sum(v>0 for v in shifts)))
            if model in (CONTROL,challenger):
                for t in sorted(eligible):
                    details.append(dict(excluded=label,model=model,team=t,direct=t in direct,
                        full=order[t],display=full[t],display_gain=order[t]-full[t],
                        without_results=reduced[t],gain_from_games=gains[t]))
    write(OUT/'influence.csv',summary)
    write(OUT/'team_effects.csv',details)


def validate():
    decision = read(OUT/'selection.csv')[0]
    best = decision['model']
    if best!='both_2':
        raise ValueError('Unexpected selection. Check the locked historical run.')
    games = current()
    summary,_ = study(NEW,games)
    by_model = {r['model']:r for r in summary}
    values = by_model[best]
    ok = values['valid_steps']>=2
    gain = values['stable_pct']-by_model[CONTROL]['stable_pct'] if ok else None
    write(OUT/'validation.csv',[dict(model=best,eligible_steps=values['valid_steps'],
        five_game_gain_pp=round(gain,4) if ok else '',passes_later=ok and gain>=2,
        passes_historical=decision['passes'],prospective='pending')])
    influence(games,best)
    comparisons = []
    for season in (OLD,NEW):
        obs = read(OUT/f'{season}_observations.csv')
        eligible = read(OUT/f'{season}_eligibility.csv')
        stable = {n:{r['team']:int(r['five_error'])<=10 for r in obs
                    if r['model']==CONTROL and int(r['games'])==n and r['follow_date']} for n in STEPS}
        coverage = {int(r['threshold']):float(r['dec_pct']) for r in eligible}
        for n in STEPS:
            pair = stable[8].keys() & stable[n].keys()
            delta = pct(stable[n][t] for t in pair)-pct(stable[8][t] for t in pair)
            all_delta = float(eligible[STEPS.index(n)]['matched_pct'])-float(eligible[2]['matched_pct'])
            comparisons.append(dict(season=season,threshold=n,common_all=int(eligible[2]['matched']),
                matched_change_pp=round(all_delta,4),pair_with_eight=len(pair),
                pair_change_pp=round(delta,4),coverage_change_pp=round(coverage[n]-coverage[8],4)))
    write(OUT/'cutoff_check.csv',comparisons)


def followup(path):
    """Score the frozen December ranks after five more games from an approved extended ledger."""
    games = current().copy()
    updated = load(path)
    ids = {g.match_id:g for g in updated}
    if any(ids.get(g.match_id)!=g for g in games):
        raise ValueError('Missing or revised baseline fixture')
    reference = OUT/'reference.csv'
    if sha256(reference.read_bytes()).hexdigest() != REFERENCE_DIGEST:
        raise ValueError('December reference changed. Restore the frozen rankings.')
    refs = read(reference)
    cutoff = max(map(day,games))
    dates = defaultdict(list)
    past = {g.match_id for g in games}
    for g in updated:
        if g.match_id in past:
            continue
        if day(g)<=cutoff:
            raise ValueError('Review late reports separately before prospective analysis')
        dates[day(g)].append(g)
    field = {r['team'] for r in refs}
    played,final = Counter(),{}
    for date,batch in sorted(dates.items()):
        games.extend(batch)
        names = [n for g in batch for n in (g.home,g.away)]
        played.update(names)
        due = {n for n in names if n in field and played[n]==5}
        if due:
            s = Season(games)
            order = restrict(dict(zip(s.names,s.order())),field)
            final.update({n:(date,int(order[n])) for n in due})
    for r in refs:
        name = r['team']
        when,rank = final.get(name,('',''))
        r.update(new_games=played[name],follow_date=when,control_after_five=rank,
                 absolute_change=abs(rank-int(r['full'])) if when else '')
    write(OUT/'followup.csv',refs)
    summary = []
    skipped = sum(played[t]>5 and t not in final for t in field)
    for model in sorted({r['model'] for r in refs}):
        errors = [r['absolute_change'] for r in refs if r['model']==model and r['follow_date']]
        summary.append(dict(model=model,through=max(map(day,updated)),field=len(field),
                            evaluated=len(errors),skipped=skipped,pending=len(field)-len(errors)-skipped,
                            median=median(errors) if errors else None,
                            stable_pct=pct(e<=10 for e in errors)))
    write(OUT/'followup_summary.csv',summary)
    return summary


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('step',choices=['develop','validate','followup','all'])
    parser.add_argument('--approved-ledger',type=Path)
    args = parser.parse_args()
    if args.step in ('develop','all'):
        develop()
    if args.step in ('validate','all'):
        validate()
    if args.step=='followup':
        if not args.approved_ledger:
            parser.error('followup requires --approved-ledger PATH')
        for row in followup(args.approved_ledger):
            print(row)
