"""Rebuild national team rankings using verified completed games only."""
import argparse
import json
import shutil
from collections import defaultdict
from datetime import timedelta
from statistics import mean

from bayes import fit
from common import ROOT, SVSA, write, sources
from composite import build_composite
from elo import load, replay, update
from models import massey
from refresh import refresh


def positions(ordered):
    return {name:i for i,name in enumerate(ordered,1)}


def build():
    games = load()
    teams = replay(games)
    ranks = positions(teams)
    latest = max(g.time.date() for g in games)
    cutoff = latest - timedelta(days=7)
    previous = positions(replay(g for g in games if g.time.date() <= cutoff))
    league = positions(replay(g for g in games if g.competition=='league'))
    least = massey(games)
    mass = positions(sorted(least,key=lambda n:(-least[n],n)))
    bayes = fit(games).strengths()
    ppg = positions(sorted(teams,key=lambda n:(-teams[n].ppg,
                    (teams[n].ga-teams[n].gf)/teams[n].league_games,n)))

    logs = defaultdict(list)
    live = {}
    # Each omitted match is replayed once for both participants.
    for i,g in enumerate(games):
        without = positions(replay(games[:i]+games[i+1:]))
        update(live,g)
        for n,o,a,b in ((g.home,g.away,g.home_goals,g.away_goals),
                        (g.away,g.home,g.away_goals,g.home_goals)):
            logs[n].append(dict(team=n, date=g.kickoff[:10], opponent=o,
                site='neutral' if g.venue_type=='neutral' else 'home' if n==g.home else 'away',
                gf=a, ga=b, competition=g.competition, change=round(live[n].last,2),
                rating=round(live[n].rating,2), rank_without_match=without[n],
                source=g.source_url,match_id=g.match_id))

    table=[]
    for n,t in teams.items():
        # Remove all games involving n before rating its opponents.
        independent=replay(g for g in games if n not in (g.home,g.away))
        sos=mean(independent[r['opponent']].rating for r in logs[n])
        drops=[r['rank_without_match'] for r in logs[n]]
        record=[sum((r['gf']>r['ga'])-(r['gf']<r['ga'])==d for r in logs[n]) for d in (1,0,-1)]
        table.append(dict(rank=ranks[n],team=n,elo=round(t.rating,2),
            move=previous[n]-ranks[n] if n in previous else None,
            played=t.played,record='–'.join(map(str,record)),last=round(t.last,2),
            sos=round(sos,1),fest_gp=t.played-t.league_games,fest_delta=round(t.fest,2),
            league_elo_rank=league[n],league_ppg_rank=ppg[n],massey=mass[n],
            bayes=bayes[n]['bayes'],best_omit=min(drops),worst_omit=max(drops)))
    schedule=positions(
        r['team'] for r in sorted(table,key=lambda r:(-r['sos'],r['team'])))
    for r in table:
        r['sos_rank']=schedule[r['team']]
    write(ROOT/'national.csv',table)
    write(ROOT/'history.csv',[row for n in teams for row in logs[n]])
    payload=dict(table=table,logs=logs,latest=str(latest),cutoff=str(cutoff),count=len(games),start=SVSA)
    template=(ROOT/'table.html.in').read_text(encoding='utf-8')
    (ROOT/'elo.html').write_text(template.replace('__DATA__',
        json.dumps(payload,separators=(',',':')).replace('<',r'\u003c')),encoding='utf-8')
    featured = build_composite(games)
    svsa = next(r for r in featured if r['team']==SVSA)
    print('SVSA · 25/50/25', svsa['rank'], '· 45/30/25', svsa['original'], '· Elo', svsa['elo'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh',action='store_true')
    args=parser.parse_args()
    if args.refresh:
        refresh()
    build()
    folder=ROOT/'snapshots'/sources()['retrieved'].replace(':','-')
    folder.mkdir(parents=True,exist_ok=True)
    for name in ['national.csv','composite.csv','composite_checks.csv','fest_audit.csv','validation.csv','confidence_tracking.csv','results.csv','results.excluded.csv','sources.json']:
        if not (folder/name).exists():
            shutil.copyfile(ROOT/name,folder/name)
