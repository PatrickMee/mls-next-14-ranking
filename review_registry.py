"""Join official competition entries to the frozen U13 project without rewriting it."""
import json
from collections import Counter
from dataclasses import asdict
from datetime import datetime
from hashlib import sha256
from zoneinfo import ZoneInfo

from common import ROOT, read, write
from cohort import select
from elo import Game, load
from freeze_review import OUT, FEST, SJ, SOURCES

BASE = OUT/'base'
REVIEW = OUT.parent
SEASON = select('2026-27')
TRACKER = SOURCES['fest.json']
SJ_ID = 6014
B_ID = 47327
AZ = ZoneInfo('America/Phoenix')


def require(condition, label):
    if not condition:
        raise ValueError(label)


def unique(rows, key):
    out = {}
    for row in rows:
        value = row[key]
        require(value not in out, f'Duplicate {key} {value}')
        out[value] = row
    return out


def evidence():
    tables = {}
    for key in ('squads','participants','league','showcase','mirror'):
        rows = read(OUT/(key+'.csv'))
        for r in rows:
            for k,v in r.items():
                if k=='completed':
                    require(v in ('True','False'),'Invalid completion status')
                    r[k] = v=='True'
                elif k=='id' or k.endswith(('_id','_score','Score')):
                    r[k] = int(v) if v else None
        tables[key] = rows
    raw = json.dumps(tables,sort_keys=True,separators=(',',':')).encode()
    meta = json.loads((OUT/'sources.json').read_text())
    require(sha256(raw).hexdigest()==meta['extract_sha256'], 'Source extract changed')
    for name,url in {**SOURCES,'club':SJ}.items():
        require(meta['sources'][name]['url']==url, 'Source link changed')
    return tables


def entry(row, event, club, name, division, conf, status, age='U13'):
    """Keep competition-specific IDs out of the stable cohort key."""
    sid = row['squad_id']
    ids = SEASON.identity(club)
    if division=='AD':
        ids['team_id'] += '-ad'
    if sid==B_ID:
        ids['team_id'] += '-b'
    return dict(**ids, team=name, season=SEASON.season, natural_age='U13',
                entry_id=f'{SEASON.season}-{event}-{sid}', organisation_id=row['organisation_id'],
                squad_id=sid, squad_label=row['squad_name'], division=division,
                competition=event, competition_age=age, conference=conf,
                group=row.get('group',''), status=status,
                effective_from='2026-12-11' if event=='Fest' else '2026-07-01',
                effective_to='2026-12-13' if event=='Fest' else '2027-06-30',
                source=SOURCES[FEST if event=='Fest' else 'league.json'],
                age_evidence=SJ if row['organisation_id']==780 else '',
                registration_source=SOURCES['academy.json' if division=='AD' else 'league.json']
                if status in ('league verified','playing up') else '')


def registry(data):
    roster = unique(read(BASE/'clubs.csv'),'team')
    unique(roster.values(),'club_id')
    league = unique(data['squads'],'squad_id')
    participants = unique(data['participants'],'squad_id')
    clubs, regular, fest = {}, {}, {}
    for sid,r in league.items():
        if r['division']!='HD' or r['squad_name']!='U13':
            continue
        c = roster[r['name']]
        require(c['conference']==r['conference'],'Conference mismatch')
        clubs[r['organisation_id']] = c['club_id']
        regular[sid] = entry(r,'league',c['club_id'],r['name'],'HD',r['conference'],'league verified')
    require(len(clubs)==len(regular)==len(roster)==134,'Incomplete Homegrown mapping')
    clubs[780] = 'san-jose-earthquakes'
    older = league[6015]
    require((older['organisation_id'],older['squad_name'],older['division'])==(780,'U14','HD'),
            'Review San Jose playing-up entry')
    regular[6015] = entry(older,'league',clubs[780],older['name'],'HD',older['conference'],
                          'playing up','U14')
    for sid,r in participants.items():
        org = r['organisation_id']
        club = clubs.get(org,f'mls-{org}')
        div = {'U13':'HD','U13 AD':'AD','U13B':'HD'}[r['squad_name']]
        name = r['name'].strip()
        conf = ''
        if sid in league:
            reg = league[sid]
            require((reg['organisation_id'],reg['squad_name'],reg['division'])==
                    (org,r['squad_name'],div),f'Conflicting registration {sid}')
            require(not reg['name'] or reg['name'].strip()==name,'Review club alias')
            conf = reg['conference']
            status = 'league verified'
        elif (org,sid)==(780,SJ_ID):
            status = 'provisional'
        elif (org,sid)==(1383,B_ID):
            status = 'separate B squad under review'
            name = 'Real Salt Lake B'
        else:
            require(div=='AD','Unknown Homegrown entry')
            status = 'Fest only, registration unverified'
        fest[sid] = entry(r,'Fest',club,name,div,conf,status)
    unique(fest.values(),'team_id')
    unique([r for r in fest.values() if r['division']=='HD'],'team')
    require(fest[SJ_ID]['team_id']==regular[6015]['team_id'],'Split cohort')
    return regular,fest


def deduplicate(rows):
    games, labels = {}, {}
    for row in rows:
        m = row.copy()
        bracket = m.pop('bracket')
        key = m['id']
        require(games.setdefault(key,m)==m, f'Conflicting fixture {key}')
        labels.setdefault(key,set()).add(bracket)
    return games,labels


def stamp(value):
    return datetime.fromisoformat(value.replace('Z','+00:00'))


def check_side(m,side,entries,competition,age):
    r = entries[m[side+'_squad_id']]
    require(r['organisation_id']==m[side+'_organisation_id'] and
            r['squad_label']==m[side+'_squad_name'] and r['competition']==competition and
            r['competition_age']==age, f'Wrong entry for {m["id"]}')
    day = stamp(m['start_time']).astimezone(AZ).date().isoformat()
    require(r['effective_from']<=day<=r['effective_to'], 'Outside entry dates')
    return r


def same_result(g,m,a,b):
    require((g.home,g.away,g.home_goals,g.away_goals,g.time)==
            (a['team'],b['team'],m['home_score'],m['away_score'],stamp(m['start_time'])),
            f'Fixture revision {g.match_id}')


def match_info(m,a,b):
    row = dict(event_id=m['id'],game_key=m['game_key'])
    for side,team in [('home',a),('away',b)]:
        for field in ['entry_id','squad_id','team_id','organisation_id','division']:
            row[side+'_'+field] = team[field]
    return row


def reason(a,b,scored):
    if not scored:
        return 'no score'
    if a['division']!=b['division']:
        return 'crossover'
    if a['division']=='AD':
        return 'Academy only'
    ids = {a['squad_id'],b['squad_id']}
    if B_ID in ids:
        return 'RSL B review'
    if SJ_ID in ids:
        return 'San Jose provisional'
    return 'same conference' if a['conference']==b['conference'] else 'existing'


def reconcile(data):
    league,fest = registry(data)
    digest = sha256((BASE/'results.csv').read_bytes()).hexdigest()
    require(digest==json.loads((BASE/'sources.json').read_text())['results_sha256'],'Base ledger changed')
    original = load(BASE/'results.csv')
    old = {g.match_id:g for g in original}
    excluded = {r['match_id']:r for r in read(BASE/'results.excluded.csv')}
    league_events = unique(data['league'],'game_key')
    archive, links, extra = [], {}, []
    for key,m in league_events.items():
        mid = 'homegrown__'+key
        a,b = [check_side(m,k,league,'league','U13') for k in ('home','away')]
        if mid in excluded:
            require(excluded[mid]['reason']=='future or disputed date' and
                    stamp(m['start_time']).year==2027,'Review held league score')
            continue
        same_result(old[mid],m,a,b)
        require(old[mid].venue_type=='home' and old[mid].home_conf==a['conference']
                and old[mid].away_conf==b['conference'],'League assignment mismatch')
        links[mid] = dict(**match_info(m,a,b),decision='league',official_url=SOURCES['league.json'])
    mirror,labels = deduplicate(data['mirror'])
    events = unique(data['showcase'],'id')
    require(events.keys()==mirror.keys(),'Mirror coverage differs from official Showcase')
    for key,m in events.items():
        t = mirror[key]
        mid = f'fest__{key}'
        a,b = [check_side(m,k,fest,'Fest','U13') for k in ('home','away')]
        require(stamp(m['start_time'])==stamp(t['startTime']), 'Kickoff conflict')
        for side,r in [('home',a),('away',b)]:
            require(t[side].strip()==r['team'] and t[side+'Div'].upper()==r['division']
                    and t[side+'Score']==m[side+'_score'],f'Mirror conflict {mid}')
        scored = None not in (m['home_score'],m['away_score'])
        require(scored==m['completed'],f'Check completion {mid}')
        decision = reason(a,b,scored)
        require((decision=='existing')==(mid in old),f'Unexpected baseline change {mid}')
        info = dict(**match_info(m,a,b),decision=decision,official_url=SOURCES[FEST])
        local = stamp(m['start_time']).astimezone(AZ).isoformat()
        archive.append(dict(match_id=mid,kickoff=local,home=a['team'],away=b['team'],
            home_goals=m['home_score'],away_goals=m['away_score'],
            home_pens=m['home_penalty_shootout_score'],away_pens=m['away_penalty_shootout_score'],
            stage=t['group'],feeds='|'.join(sorted(labels[key])),
            included=decision in ('existing','same conference','San Jose provisional'),
            previous_reason=excluded.get(mid,{}).get('reason',''),source_url=TRACKER,**info))
        if decision in ('crossover','Academy only','no score'):
            continue
        if mid in old:
            g = old[mid]
            same_result(g,m,a,b)
            require(g.home_conf==a['conference'] and g.away_conf==b['conference']
                    and g.venue_type=='neutral','Fest assignment mismatch')
        else:
            # A guest has no verified U13 league conference. Carry its club region
            # only for Elo K. The evidence grade uses verified league links only.
            def region(r):
                if r['squad_id']==SJ_ID:
                    return league[6015]['conference']
                if r['squad_id']==B_ID:
                    return league[6513]['conference']
                return r['conference']
            g = Game(mid,local,a['team'],b['team'],m['home_score'],m['away_score'],
                     'neutral','Fest',region(a),region(b),TRACKER)
            extra.append(g)
        links[mid] = info
    # Keep the original receipt order for byte-for-byte ledger continuity.
    games = [old[r['match_id']] for r in read(BASE/'results.csv')]
    games.extend(sorted(extra,key=lambda g:(g.time,g.match_id)))
    require(links.keys()=={g.match_id for g in games},'Unmapped result')
    unique(links.values(),'event_id')
    slots = {(g.time,n) for g in games for n in (g.home,g.away)}
    require(len(slots)==2*len(games),'Overlapping team fixtures')
    require(Counter(r['decision'] for r in archive if 'hdshowcase' in r['feeds'])==
            {'existing':145,'same conference':9,'San Jose provisional':4,'RSL B review':2,
             'no score':2,'crossover':28,'Academy only':13},'Review scope changed')
    return list(league.values())+list(fest.values()),archive,games,links


def build():
    entries,archive,games,links = reconcile(evidence())
    write(REVIEW/'entries.csv',entries)
    write(REVIEW/'fest.csv',archive)
    write(REVIEW/'match_links.csv',[dict(match_id=g.match_id,**links[g.match_id]) for g in games])
    write(REVIEW/'candidate.csv',[asdict(g) for g in games if links[g.match_id]['decision']!='RSL B review'])
    require((REVIEW/'candidate.csv').read_bytes().startswith((BASE/'results.csv').read_bytes()),
            'Candidate must preserve the published ledger prefix')
    return entries,games,links


if __name__=='__main__':
    build()
