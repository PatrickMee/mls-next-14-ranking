"""Separate field expansion, score effects and simulation noise in the review."""
from common import read, write
from composite import Season, ranks
import numpy as np
from confidence import grade
from review_models import eligible
from review_registry import REVIEW, build, SJ_ID, require


def paired(control, candidate):
    # Keep each original game's random weight paired across fields, while
    # drawing independent weights for added matches. Independent replication
    # of the official 1,000-run check. Never replaces the published grades.
    samples = []
    for games in (control,candidate):
        season = Season(games)
        rng = np.random.default_rng(2014)
        indices = {m.match_id:i for i,m in enumerate(sorted(candidate,key=lambda m:m.match_id))}
        cols = [indices[m.match_id] for m in season.games]
        trials = []
        for _ in range(1000):
            weights = rng.exponential(size=len(candidate))[cols]
            trials.append(ranks(season.scores(weights/weights.mean())))
        bands = np.quantile(trials,[.1,.9],axis=0,method='nearest')
        samples.append(dict(zip(season.names,bands.T)))
    old,new = [{row['team']:row for row in read(REVIEW/(s+'_ranks.csv'))}
               for s in ('control','candidate')]
    rows = []
    for name,r in old.items():
        out = dict(team=name)
        for label,table,res in zip(('before','after'),(old,new),samples):
            entry = table[name]
            low,high = map(int,res[name])
            args = [int(entry[k]) for k in ('games','distinct_opponents','outside_conferences','indirect_opponents')]
            checked = grade(*args,high-low,int(entry['max_omit_shift']))['confidence']
            out[label] = entry['confidence']
            out[label+'_paired'] = checked
            out[label+'_paired_low'] = low
            out[label+'_paired_high'] = high
        out['changed'] = out['before']!=out['after']
        out['both_grades_reproduced'] = all(out[x]==out[x+'_paired'] for x in ('before','after'))
        rows.append(out)
    write(REVIEW/'grade_check.csv',rows)


def influence(candidate,links):
    field = Season(candidate)
    rows = []
    for g in field.games:
        if SJ_ID not in (links[g.match_id]['home_squad_id'],links[g.match_id]['away_squad_id']):
            continue
        trial = Season([m for m in candidate if m!=g])
        require(trial.names==field.names,'Omission removed participant')
        for name,before,after in zip(field.names,field.order(),trial.order()):
            rows.append(dict(omitted_id=g.match_id,fixture=g.home+' vs '+g.away,team=name,
                             candidate=before,without_game=after,places_gained_by_including=after-before))
    write(REVIEW/'sj_omissions.csv',rows)


if __name__=='__main__':
    _,games,links = build()
    candidate = eligible(games,links,'candidate')
    influence(candidate,links)
    paired(eligible(games,links,'control'),candidate)
