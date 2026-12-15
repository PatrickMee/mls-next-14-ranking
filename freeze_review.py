"""Extract team-level evidence for the December review from archived public responses."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from common import ROOT, write

OUT = ROOT/'v1'/'input'
MLS = 'https://mls-assist.theintelligenceplatform.com/data/standings/'
FEST = 'standings-mls-next-fest-allstate-homegrown-division.json'
SOURCES = {
    'league.json': MLS+'mls-next-league-26-27.json',
    'academy.json': MLS+'mls-next-2-academy-division-26-27.json',
    FEST: MLS+'mls-next-fest-allstate-homegrown-division.json',
    'fest.json': 'https://mlsnexttracker.com/api/fest?age=U13',
}
SJ = 'https://www.sjearthquakes.com/news/quakes-academy-to-send-all-five-teams-to-mls-next-fest'


def pick(row, keys):
    return {k: row.get(k) if k.endswith('_score') else row[k] for k in keys.split()}


def extract(folder, article):
    sources = {}
    def load(filename):
        raw = (folder/filename).read_bytes()
        data = json.loads(raw)
        sources[filename] = dict(url=SOURCES[filename], sha256=sha256(raw).hexdigest(),
                                 provider_sync=data.get('synced_at', data.get('updatedAt')))
        return data.get('competition_season', data)
    league, academy, fest, tracker = map(load, SOURCES)
    if (league['competition_id'],academy['competition_id'],tracker['event']['year'],
            tracker['age']) != (1605,2203,2026,'U13'):
        raise ValueError('Wrong input season')
    if 'playing up in MLS NEXT league competition' not in article.read_text():
        raise ValueError('Review the playing-up evidence')
    sources['club'] = dict(url=SJ, sha256=sha256(article.read_bytes()).hexdigest(),
                           date='2026-11-27')
    squads = []
    for data,division in [(league,'HD'),(academy,'AD')]:
        for stage in data['competition_season_stages']:
            for b in stage.get('competition_brackets',[]):
                for r in b['standings']:
                    if b['age_group_id']==42 or (r['organisation_id']==780 and
                            r['squad_name']=='U14' and stage['name']=='League'):
                        squads.append(dict(**pick(r,'organisation_id squad_id squad_name name'),
                                           division=division, conference=b['name']))
    registered = {(r['organisation_id'],r['squad_id']) for r in squads}
    for m in academy['events']:
        if m['competition_id'] != academy['competition_id']:
            continue
        for side in ('home','away'):
            if m.get(side+'_squad_name') != 'U13 AD':
                continue
            key = m[side+'_organisation_id'], m[side+'_squad_id']
            if key not in registered:
                squads.append(dict(organisation_id=key[0],squad_id=key[1],squad_name='U13 AD',
                                   division='AD',conference='',name=''))
                registered.add(key)
    participants = [dict(**pick(r,'organisation_id squad_id squad_name name'), group=b['name'])
        for s in fest['competition_season_stages'] if s['name']=='Group Play'
        for a in s['competition_stage_categories'] if a['name']=='U13'
        for b in a['competition_brackets'] for r in b['standings']]
    fields = ('id game_key start_time home_organisation_id home_squad_id away_organisation_id '
              'away_squad_id home_squad_name away_squad_name completed home_score away_score')
    league_games = [pick(m,fields) for m in league['events'] if m['competition_id']==1605
                    and m.get('home_squad_name')=='U13' and m['completed']]
    showcase = [pick(m,fields+' home_penalty_shootout_score away_penalty_shootout_score')
                for m in fest['events'] if m['competition_id']==1984
                and str(m.get('home_squad_name')).startswith('U13')]
    mirror = [dict(bracket=b['nick'],**pick(m,'id group startTime home away homeDiv awayDiv homeScore awayScore'))
              for b in tracker['brackets'] if b['nick'] in ('hdshowcase','adshowcase')
              for g in b['groups'] for m in g['matches']]
    # Omit Academy registrations outside the reviewed Showcase.
    participating = {r['squad_id'] for r in participants}
    squads = [r for r in squads if r['division']=='HD' or r['squad_id'] in participating]
    data = dict(squads=squads,participants=participants,league=league_games,
                showcase=showcase,mirror=mirror)
    raw = json.dumps(data,sort_keys=True,separators=(',',':')).encode()
    OUT.mkdir(exist_ok=True,parents=True)
    for label,rows in data.items():
        write(OUT/(label+'.csv'),rows)
    manifest = dict(sources=sources,extract_sha256=sha256(raw).hexdigest())
    (OUT/'sources.json').write_text(json.dumps(manifest,indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('article',type=Path)
    args = parser.parse_args()
    extract(args.folder,args.article)
