"""Phase 3. Refit on fixed eligibility scenarios. No writes to the published tables."""
from collections import defaultdict
from math import isclose

from common import read, write
from composite import Season, ranks, sensitivity
from confidence import grade
from elo import replay
from review_registry import BASE, REVIEW, build, require

SAME = 'same conference'
SJ = 'San Jose provisional'
B = 'RSL B review'
SCENARIOS = {'control':(), 'same':(SAME,), 'candidate':(SAME,SJ), 'expanded':(SAME,SJ,B),
             'sj_only':(SJ,), 'b_only':(SAME,B)}


def eligible(games,links,scenario):
    allowed = {'league','existing',*SCENARIOS[scenario]}
    return [g for g in games if links[g.match_id]['decision'] in allowed]


def fit(games, identities, full=True):
    season = Season(games)
    scores = season.scores()
    order = ranks(scores)
    elo = replay(games)
    elo_rank = {name:i for i,name in enumerate(elo,1)}
    components = [ranks(c) for c in season.components().T]
    if full:
        bands,drops = sensitivity(season)
    league = {n for n,t in elo.items() if t.league_games}
    opponents,local,outside = (defaultdict(set) for _ in range(3))
    for g in games:
        for n,o,conf in [(g.home,g.away,g.away_conf),(g.away,g.home,g.home_conf)]:
            opponents[n].add(o)
            if g.competition=='league':
                local[n].add(o)
            elif g.home_conf!=g.away_conf and o in league:
                outside[n].add(conf)
    rows = []
    for i,n in enumerate(season.names):
        t = elo[n]
        ids = identities[n]
        row = dict(team=n,team_id=ids['team_id'],status=ids['status'],rank=int(order[i]),
                   score=round(float(scores[i]),5),games=t.played,fest=t.played-t.league_games,
                   elo=elo_rank[n],elo_points=round(t.rating,2),
                   points_rank=int(components[0][i]),massey=int(components[1][i]),bt=int(components[2][i]))
        if full:
            low,high = map(int,bands[:,i])
            shift = max(abs(r-row['rank']) for r in drops[i])
            # Only verified cross-region play can supply indirect coverage.
            indirect = sum(bool(outside[o]) for o in local[n])
            row.update(p10=low,p90=high,best_omit=min(drops[i]),worst_omit=max(drops[i]),
                       distinct_opponents=len(opponents[n]),outside_conferences=len(outside[n]),
                       indirect_opponents=indirect,range_width=high-low,max_omit_shift=shift)
            row.update(grade(t.played,len(opponents[n]),len(outside[n]),indirect,high-low,shift))
        rows.append(row)
    rows.sort(key=lambda r:r['rank'])
    regular = 0
    for r in rows:
        if r['team'] in league:
            regular += 1
            r['rank_among_original'] = regular
        else:
            r['rank_among_original'] = ''
    return rows


def verify(rows):
    published = {r['team']:r for r in read(BASE/'composite.csv')}
    ratings = {r['team']:r for r in read(BASE/'national.csv')}
    require(len(published)==len(rows),'Field size changed')
    for row in rows:
        old = published[row['team']]
        for k in old.keys() & row.keys():
            require(str(row[k])==old[k],f"Baseline mismatch {row['team']} {k} {row[k]} {old[k]}")
        require(isclose(float(ratings[row['team']]['elo']),row['elo_points']),'Elo points changed')


def compare(tables):
    by_name = {s:{r['team']:r for r in rows} for s,rows in tables.items()}
    changes = []
    for name in dict.fromkeys(r['team'] for rows in tables.values() for r in rows):
        old = by_name['control'].get(name,{})
        new = by_name['candidate'].get(name,{})
        row = dict(team=name,team_id=by_name['expanded'][name]['team_id'])
        for s,table in by_name.items():
            row[s] = table.get(name,{}).get('rank','')
        row['places_gained'] = old['rank']-new['rank'] if old else ''
        row['within_134_gained'] = old['rank']-new['rank_among_original'] if old else ''
        row['sj_effect'] = row['same']-row['candidate'] if old else ''
        row['b_effect'] = row['candidate']-row['expanded'] if new else ''
        for k in ['games','fest','confidence','confidence_limits','p10','p90','elo','elo_points']:
            row['before_'+k] = old.get(k,'')
            row['after_'+k] = new.get(k,'')
        changes.append(row)
    write(REVIEW/'comparison.csv',changes)
    summary = []
    for label,rows in tables.items():
        common = [r for r in rows if r['team'] in by_name['control']]
        moves = [by_name['control'][r['team']]['rank']-r['rank'] for r in common]
        shifts = [by_name['control'][r['team']]['rank']-r['rank_among_original'] for r in common]
        summary.append(dict(scenario=label,teams=len(rows),league=sum(r['games']-r['fest'] for r in rows)//2,
             fest=sum(r['fest'] for r in rows)//2,up=sum(x>0 for x in moves),down=sum(x<0 for x in moves),
             unchanged=moves.count(0),max_move=max(map(abs,moves)),
             within_134_changed=sum(x!=0 for x in shifts),
             mean_absolute_move=round(sum(map(abs,moves))/len(moves),3),
             grades_changed=sum(by_name['control'][r['team']]['confidence']!=r['confidence']
                                for r in common) if 'confidence' in rows[0] else ''))
    write(REVIEW/'scenarios.csv',summary)


def main():
    entries,games,links = build()
    ids = {r['team']:r for r in entries if r['division']=='HD' and r['competition_age']=='U13'}
    tables = {}
    for label in SCENARIOS:
        field = eligible(games,links,label)
        print(label,len(field), flush=True)
        rows = fit(field,ids,full=label not in ('sj_only','b_only'))
        if label=='control':
            verify(rows)
        tables[label]=rows
        write(REVIEW/(label+'_ranks.csv'),rows)
    compare(tables)


if __name__=='__main__':
    main()
