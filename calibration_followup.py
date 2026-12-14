"""Compare the frozen December estimates with subsequent five-game movements."""
from collections import defaultdict
from statistics import mean
from common import ROOT, read, write


def compare(reference, milestones):
    observed={r['team']:r for r in milestones}
    if set(observed)!={r['team'] for r in reference}:
        raise ValueError('Calibration roster changed')
    groups=defaultdict(list)
    for r in reference:
        m=observed[r['team']]
        if int(m['rank'])!=int(r['rank']) or m['confidence']!=r['evidence']:
            raise ValueError('Changed calibration baseline')
        groups[r['adjusted_band']].append((r,m))
        groups['All'].append((r,m))
    result=[]
    for label,group in groups.items():
        due=[(r,int(m['abs_move_5'])<=10) for r,m in group if m['abs_move_5']!='']
        def avg(values):
            return round(mean(values),5) if due else ''
        result.append(dict(band=label,teams=len(group),reached_five=len(due),
            expected=avg(float(r['adjusted']) for r,y in due),actual=avg(y for r,y in due),
            raw_brier=avg((float(r['historical'])-y)**2 for r,y in due),
            adjusted_brier=avg((float(r['adjusted'])-y)**2 for r,y in due)))
    return result


def refresh_report(milestones):
    reference=read(ROOT/'calibration'/'reference.csv')
    write(ROOT/'calibration'/'followup.csv',compare(reference,milestones))


if __name__=='__main__':
    refresh_report(read(ROOT/'confidence_tracking.csv'))
