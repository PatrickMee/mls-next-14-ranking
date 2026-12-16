"""Publishable national dashboard. Refresh in a staging directory, preserving prior snapshots."""
import argparse
import json
import os
import fcntl
import shutil
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import family_preview as ui
from common import ROOT, read, write
from composite import Season, ORIGINAL
from elo import load
from review_models import fit
from review_registry import REVIEW, SEASON, require, unique
from weekly_feeds import retrieve

DEST = ROOT/'family'
FILES = ('results.csv','match_links.csv','fest.csv','standings.csv','history.csv','index.html')
LOG = 'updates.jsonl'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def status(games):
    return 'ranked' if games>=ui.MINIMUM else 'provisional' if games else 'tracked'


def eligibility(entries, games, spec):
    """Count only this season's reviewed fixtures. Start every roster at zero."""
    counts = {name:0 for name in entries}
    slots = set()
    for game in games:
        require(spec.contains(game.kickoff[:10]), 'Game outside selected season')
        for name in (game.home,game.away):
            require(name in counts, f'Unregistered team {name}')
            require((name,game.time) not in slots, f'Duplicate kickoff {game.match_id}')
            slots.add((name,game.time))
            counts[name]+=1
    return counts


def extend(previous, incoming, links, prior_links):
    """Keep receipt order. Never silently delete, revise or reassign an event."""
    fresh = {g.match_id:g for g in incoming}
    require(len(fresh)==len(incoming),'Duplicate match ID')
    require(fresh.keys()==links.keys(),'Missing match link')
    unique(links.values(),'event_id')
    old = {g.match_id:g for g in previous}
    require(len(old)==len(previous),'Duplicate saved match ID')
    for mid,g in old.items():
        require(mid in fresh, f'Missing game {mid}')
        require(fresh[mid]==g, f'Score or fixture revision {mid}')
        link = {k:str(v) for k,v in links[mid].items()}
        require(dict(match_id=mid,**link)==prior_links[mid],f'Identity change {mid}')
    added = sorted((fresh[m] for m in fresh.keys()-old.keys()),key=lambda g:(g.time,g.match_id))
    return previous+added,added


def check_archive(previous, current):
    now = unique(current,'match_id')
    changes = []
    for r in previous:
        mid = r['match_id']
        require(mid in now, f'Missing Fest event {mid}')
        latest = now[mid]
        for key in ('home_team_id','away_team_id','kickoff','event_id','game_key'):
            require(str(latest[key])==r[key],f'Fest reassignment {mid}')
        if r['decision']=='no score':
            continue
        if (r['home_goals'],r['away_goals'])!=(str(latest['home_goals']),str(latest['away_goals'])):
            require(r['decision']=='Academy only',f'Fest score revision {mid}')
            changes.append(mid)
    return changes


def previous_state(folder):
    if not (folder/LOG).exists():
        require(not any((folder/f).exists() for f in FILES),'Missing audit log')
        return [], REVIEW/'candidate.csv', REVIEW
    audits = [json.loads(line) for line in (folder/LOG).read_text().splitlines()]
    require(audits and audits[-1]['season']==SEASON.season,'Missing audit or wrong season')
    for f in FILES:
        require(digest(folder/f)==audits[-1]['files'][f],f'Saved file changed: {f}')
    return audits,folder/'results.csv',folder


def ranking_rows(data, games, raw):
    teams = data['teams']
    eligible = {t['team'] for t in teams.values() if status(t['games'])=='ranked'}
    def alternative(field,blend=None):
        s = Season(field)
        order = dict(zip(s.names,s.order(blend=blend)))
        return ui.positions(sorted(order,key=order.get),eligible)
    original = alternative(games,ORIGINAL)
    league = alternative([g for g in games if g.competition=='league'])
    lookup = {r['team_id']:r for r in raw}
    rows = []
    for key,t in teams.items():
        record = lookup[key]
        n = t['team']
        require(bool(t['rank'])==(n in eligible), 'Eligibility mismatch')
        rows.append(dict(season=data['season'],age=data['age'],through=data['through'],
            team_id=key,cohort_id=t['cohort_id'],club_id=t['club_id'],team=n,
            status=status(t['games']),rank=t['rank'],field=len(eligible),played=t['played'],
            counted=t['games'],fest=t['fest'],needed=max(0,ui.MINIMUM-t['games']),
            playing_up=t.get('playingUp',''),confidence=t['confidence'],score=record['score'],
            low=t.get('band',[''])[0],high=t.get('band',[''])[-1],
            elo_rank=t['elo'],elo_points=record['elo_points'],schedule=t.get('difficulty'),
            original_45_30_25=original.get(n),league_only=league.get(n),
            without_own_fest=t.get('withoutFest',t['rank'])))
    rows.sort(key=lambda r:(r['rank'] or len(teams)+1,r['team']))
    require([r['rank'] for r in rows if r['rank']]==list(range(1,len(eligible)+1)), 'Rank gap')
    return rows


def save_snapshot(stage, folder, data, rows, stamp):
    write(stage/'standings.csv',rows)
    old = folder/'history.csv'
    history = read(old) if old.exists() else []
    history.extend(dict(saved=stamp,**r) for r in rows)
    write(stage/'history.csv',history)
    if old.exists():
        require((stage/'history.csv').read_bytes().startswith(old.read_bytes()),'History prefix changed')
    for r in history:
        t = data['teams'][r['team_id']]
        t.setdefault('saved',[]).append(dict(time=r['saved'][:16].replace('T',' '),
            rank=int(r['rank']) if r['rank'] else None,games=int(r['counted']),played=int(r['played'])))
    (stage/'index.html').write_text(ui.standalone(ui.bundle(data),release=True),encoding='utf-8')


def install(stage, folder, files=(*FILES,LOG)):
    """Install only after validation. Roll back an interrupted file replacement."""
    backup = stage/'backup'
    backup.mkdir()
    done = []
    try:
        for f in files:
            if (folder/f).exists():
                shutil.copy2(folder/f,backup/f)
            (stage/f).replace(folder/f)
            done.append(f)
    except BaseException:
        for f in reversed(done):
            if (backup/f).exists():
                (backup/f).replace(folder/f)
            else:
                (folder/f).unlink()
        raise


@contextmanager
def directory_lock(folder):
    """Serialize writers, including the first snapshot, on the Linux refresh host."""
    folder.mkdir(parents=True,exist_ok=True)
    fd = os.open(folder,os.O_RDONLY)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def refresh(receipt, now, folder=DEST):
    with directory_lock(folder):
        return stage_refresh(receipt,now,folder)


def render_layout(folder=DEST):
    """Publish UI changes using the audited HTML's data, without adding a standings snapshot."""
    with directory_lock(folder):
        audits,_,_=previous_state(folder)
        require(audits,'A saved snapshot is required')
        last=audits[-1]
        html=(folder/'index.html').read_text(encoding='utf-8')
        prefix='<script>const DATA = '
        require(html.count(prefix)==1,'Missing or ambiguous embedded data')
        raw=html.split(prefix,1)[1].split('</script>',1)[0].strip()
        require(raw.endswith(';'),'Unexpected snapshot format')
        data=json.loads(raw[:-1])
        require(data['through']==last['through'] and data['minimum']==last['minimum'],
                'Snapshot date or eligibility changed')
        updated=ui.standalone(ui.bundle(data),release=True)
        require(updated.count(prefix)==1 and updated.split(prefix,1)[1].split('</script>',1)[0].strip()==raw,
                'Layout changed the embedded snapshot')
        if updated==html:
            return
        with TemporaryDirectory(dir=folder.parent) as tmp:
            stage=Path(tmp)
            (stage/'index.html').write_text(updated,encoding='utf-8')
            stamp=datetime.now(timezone.utc).isoformat()
            require(stamp>last['saved'],'Stale layout update')
            event=dict(last,kind='layout',saved=stamp,
                       added=[],late=[],academy_revisions=[],
                       files={**last['files'],'index.html':digest(stage/'index.html')})
            (stage/LOG).write_bytes((folder/LOG).read_bytes()+(json.dumps(event,sort_keys=True)+'\n').encode())
            install(stage,folder,('index.html',LOG))


def stage_refresh(receipt, now, folder):
    incoming,links,archive,sources = receipt
    stamp = now.astimezone(timezone.utc).isoformat()
    audits,path,base = previous_state(folder)
    if audits:
        require(stamp>audits[-1]['saved'],'Stale refresh')
    prior = unique(read(base/'match_links.csv'),'match_id')
    require(path.read_bytes().startswith((REVIEW/'candidate.csv').read_bytes()),'Missing approved baseline')
    previous = {g.match_id:g for g in load(path)}
    ordered = [previous[r['match_id']] for r in read(path)]
    ledger,added = extend(ordered,incoming,links,prior)
    revisions = check_archive(read(base/'fest.csv'),archive)
    entries = unique([r for r in read(REVIEW/'entries.csv')
                      if r['competition']=='league' and r['division']=='HD'],'team')
    counts = eligibility(entries,ledger,SEASON)
    require(min(counts.values())>=2, 'Incomplete current schedule for omission checks')
    require(all(g.time<=now for g in ledger),'Future score')
    with TemporaryDirectory(dir=folder.parent) as tmp:
        stage = Path(tmp)
        write(stage/'results.csv',map(asdict,ledger))
        require((stage/'results.csv').read_bytes().startswith(path.read_bytes()),'Ledger prefix changed')
        write(stage/'fest.csv',archive)
        write(stage/'match_links.csv',[dict(match_id=g.match_id,**links[g.match_id]) for g in ledger])
        shutil.copyfile(stage/'results.csv',stage/'candidate.csv')
        raw = fit(ledger,entries)
        write(stage/'candidate_ranks.csv',raw)
        data = ui.build(stage)
        rows = ranking_rows(data,ledger,raw)
        save_snapshot(stage,folder,data,rows,stamp)
        cutoff = max(g.kickoff[:10] for g in previous.values())
        event = dict(saved=stamp,season=SEASON.season,through=data['through'],model='25/50/25-v1',
            minimum=ui.MINIMUM,ranked=rows[0]['field'],teams=len(rows),games=len(ledger),
            added=[g.match_id for g in added],late=[g.match_id for g in added if g.kickoff[:10]<=cutoff],
            academy_revisions=revisions,sources=sources,files={f:digest(stage/f) for f in FILES})
        prefix = (folder/LOG).read_bytes() if audits else b''
        (stage/LOG).write_bytes(prefix+(json.dumps(event,sort_keys=True)+'\n').encode())
        install(stage,folder)
        return event


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--render',action='store_true',help='Apply current layout to existing audited data')
    mode.add_argument('--refresh',action='store_true',help='Check live sources and append a snapshot')
    args = parser.parse_args()
    if args.render:
        render_layout()
    if args.refresh:
        now = datetime.now(timezone.utc)
        receipt = retrieve(now)
        refresh(receipt,datetime.now(timezone.utc))
    audits,_,_ = previous_state(DEST)
    if not audits:
        parser.error('Run with --refresh to initialize the dashboard')
    print({key:audits[-1][key] for key in ('saved','through','games','ranked','teams','added','late','academy_revisions')})
