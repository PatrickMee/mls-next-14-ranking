"""Bundle published outputs for the standalone parent dashboard."""
import json
from collections import defaultdict

import cohort
from common import ROOT, read


def build(base=ROOT):
    current = cohort.select(base=base)
    folder = current.folder
    rows = read(base/'cohort_seasons.csv')
    seasons = defaultdict(list)
    for r in rows:
        seasons[r['cohort_id']].append(r)
    schedule = {r['team_id']: r for r in read(folder/'national.csv')}
    audit = {r['team']: r for r in read(folder/'fest_audit.csv')}
    teams = {}
    for r in read(folder/'composite.csv'):
        key = r['team_id']
        saved = seasons[r['cohort_id']]
        assert saved[-1]['team_id'] == key and saved[-1]['rank'] == r['rank']
        teams[key] = dict(r, rank=int(r['rank']), seasons=saved,
                          difficulty=int(schedule[key]['sos_rank']),
                          withoutFest=int(audit[r['team']]['without_own_fest']),
                          matches=[], trend={})
    for g in read(folder/'history.csv'):
        if not g['source'].startswith(('https://leaguetables.soccer/', 'https://mlsnexttracker.com/')):
            raise ValueError('Unexpected score source')
        teams[g['team_id']]['matches'].append(dict(
            date=g['date'], opponent=g['opponent_team_id'], site=g['site'],
            gf=int(g['gf']), ga=int(g['ga']), event=g['competition'], source=g['source']))
    for r in read(base/'cohort_history.csv'):
        if r['team_id'] in teams:
            teams[r['team_id']]['trend'][r['date']] = dict(
                date=r['date'], rank=int(r['rank']), kind=r['kind'], games=int(r['games']))
    for t in teams.values():
        t['trend'] = list(t['trend'].values())
        if len(t['matches']) != int(t['games']) or t['trend'][-1]['rank'] != t['rank']:
            raise ValueError('Inconsistent preview inputs')
    data = dict(age=current.age, season=current.season, year=current.birth_year,
                through=max(r['through'] for r in rows if r['season']==current.season), teams=teams)
    path = base/'preview'/'data.js'
    path.parent.mkdir(exist_ok=True)
    path.write_text('const DATA = '+json.dumps(data,separators=(',',':'))+';\n',encoding='utf-8')


if __name__ == '__main__':
    build()
