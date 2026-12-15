"""Reconcile the two score mirrors with official competition and event IDs."""
import json
from hashlib import sha256

from elo import Game
from freeze_review import FEST, SOURCES
from refresh import collect, fetch
from review_registry import (AZ, BASE, SEASON, TRACKER, check_side,
                             deduplicate, evidence, match_info, reason, registry,
                             require, same_result, stamp, unique)
from common import read
from family_preview import PASSED


def check_entries(league, fest, regular, guests):
    """Never infer a new season's division or a playing-up link from names."""
    current = {}
    for stage in league['competition_season_stages']:
        if stage['name'] != 'League':
            continue
        for b in stage['competition_brackets']:
            for r in b.get('standings', []):
                if b['age_group_id']==42 or r['squad_id'] in regular:
                    sid = r['squad_id']
                    require(sid not in current, f'Duplicate registration {sid}')
                    current[sid] = (r['organisation_id'],r['squad_name'],r['name'],b['name'])
    expected = {i:(r['organisation_id'],r['squad_label'],r['team'],r['conference'])
                for i,r in regular.items()}
    require(current==expected, 'League registration changed. Reconcile the season entries.')
    participants = unique([r for stage in fest['competition_season_stages']
        if stage['name']=='Group Play' for cat in stage['competition_stage_categories']
        if cat['name']=='U13' for b in cat['competition_brackets'] for r in b['standings']], 'squad_id')
    require(guests.keys()==participants.keys(), 'Fest registration changed')
    for sid,r in unique(evidence()['participants'],'squad_id').items():
        m = participants[sid]
        require((r['organisation_id'],r['squad_name'],r['name'].strip()) ==
                (m['organisation_id'],m['squad_name'],m['name'].strip()), f'Check Fest entry {sid}')


def valid_score(m):
    scores = [m.get(k+'_score') for k in ('home','away')]
    require(all(type(v) is int and v>=0 for v in scores) if m['completed']
            else scores==[None,None], f'Incomplete or invalid score {m["id"]}')


def league_results(league, regular, mirrored, held, now):
    events = [m for m in league['events'] if m['competition_id']==1605 and
              'U13' in (m.get('home_squad_name'),m.get('away_squad_name')) and m['completed']]
    games = unique([g.__dict__ for g in mirrored if g.competition=='league'],'match_id')
    by_key = unique(events,'game_key')
    require({'homegrown__'+k for k in by_key}==games.keys()|held.keys(), 'Incomplete league feed')
    require(len(events)==len(games)+len(held),'Conflicting held fixture')
    links = {}
    for key,m in by_key.items():
        valid_score(m)
        mid = 'homegrown__'+key
        a,b = [check_side(m,k,regular,'league','U13') for k in ('home','away')]
        g = held[mid] if mid in held else Game(**games[mid])
        same_result(g,m,a,b)
        require((g.home_conf,g.away_conf)==(a['conference'],b['conference']),mid)
        if mid not in held:
            require(g.time<=now, f'Future game {mid}')
            links[mid] = dict(**match_info(m,a,b),decision='league',official_url=SOURCES['league.json'])
    return [Game(**r) for r in games.values()],links


def showcase(fest, tracker, regular, guests, now):
    views = unique([b for b in tracker['brackets'] if b['nick'] in ('hdshowcase','adshowcase')],'nick')
    require(len(views)==2, 'Missing Showcase bracket')
    listings = []
    for nick,b in views.items():
        matches = [m for g in b['groups'] for m in g['matches']]
        require(len(matches)==len(unique(matches,'id'))==b['matchCount'],f'Incomplete {nick}')
        for m in matches:
            listings.append(dict(bracket=nick,**{k:m[k] for k in
                'id group startTime home away homeDiv awayDiv homeScore awayScore'.split()}))
    mirror,labels = deduplicate(listings)
    events = unique([m for m in fest['events'] if m['competition_id']==1984
                     and str(m.get('home_squad_name')).startswith('U13')],'id')
    require(events.keys()==mirror.keys(), 'Incomplete Fest feed')
    games,links,archive = [],{},[]
    for key,m in sorted(events.items()):
        t = mirror[key]
        mid = f'fest__{key}'
        valid_score(m)
        a,b = [check_side(m,k,guests,'Fest','U13') for k in ('home','away')]
        require(stamp(m['start_time'])==stamp(t['startTime']),f'Kickoff conflict {mid}')
        for side,r in [('home',a),('away',b)]:
            require((t[side].strip(),t[side+'Div'].upper(),t[side+'Score'])==
                    (r['team'],r['division'],m.get(side+'_score')), f'Mirror conflict {mid}')
        decision = reason(a,b,m['completed'])
        local = stamp(m['start_time']).astimezone(AZ)
        require(not m['completed'] or local<=now, f'Future Fest score {mid}')
        info = dict(**match_info(m,a,b),decision=decision,official_url=SOURCES[FEST])
        archive.append(dict(match_id=mid,kickoff=local.isoformat(),home=a['team'],away=b['team'],
            home_goals=m.get('home_score'),away_goals=m.get('away_score'),source_url=TRACKER,**info))
        if decision in PASSED:
            # Use the reviewed club region of the playing-up entry for Elo K only.
            regions = [r['conference'] or regular[6015]['conference'] for r in (a,b)]
            games.append(Game(mid,local.isoformat(),a['team'],b['team'],m['home_score'],m['away_score'],
                              'neutral','Fest',*regions,TRACKER))
            links[mid] = info
    return games,links,archive


def retrieve(now, reader=fetch):
    require(SEASON.contains(now.date().isoformat()), 'New season requires reviewed competition entries')
    cache = {}
    def get(url):
        if url not in cache:
            cache[url] = reader(url)
        return cache[url]
    mirrored,skipped = collect(get, SEASON)
    held = {}
    for row in skipped:
        if row[7]=='league':
            require(row[0] not in held,'Duplicate disputed game')
            held[row[0]] = Game(*row[:-1])
    expected = {r['match_id'] for r in read(BASE/'results.excluded.csv') if r['competition']=='league'}
    require(held.keys()==expected,'Review changed future or disputed dates')
    league,fest = [json.loads(get(SOURCES[k]))['competition_season'] for k in ('league.json',FEST)]
    tracker = json.loads(get(TRACKER))
    require((league['competition_id'],fest['competition_id'])==(1605,1661),'Unexpected competition')
    regular,guests = registry(evidence())
    check_entries(league,fest,regular,guests)
    games,links = league_results(league,regular,mirrored,held,now)
    extra,fest_links,archive = showcase(fest,tracker,regular,guests,now)
    links.update(fest_links)
    sources = {url:sha256(raw.encode()).hexdigest() for url,raw in cache.items()}
    return games+extra,links,archive,sources
