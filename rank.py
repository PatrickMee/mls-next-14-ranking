"""Rebuild national team rankings using verified completed games only."""
import argparse
import cohort
import json
import shutil
from collections import defaultdict
from datetime import timedelta
from statistics import mean

from bayes import fit
from common import ROOT, write
from composite import build_composite
from elo import replay, update
from models import massey
from refresh import discover, refresh


def positions(ordered):
    return {name:i for i,name in enumerate(ordered,1)}


def build(spec=None):
    spec = spec or cohort.select()
    folder = spec.folder
    games, clubs = cohort.read_season(spec)
    teams = replay(games)
    if any(n not in teams or teams[n].played<2 or not teams[n].league_games for n in clubs):
        print('Scores saved. Waiting for two results including a league game per team for omission checks.')
        return False
    focus = next((n for n,c in clubs.items() if c['club_id']=='svsa'), next(iter(teams)))
    identities = {name: spec.identity(c['club_id']) for name, c in clubs.items()}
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
                source=g.source_url,match_id=g.match_id,**identities[n],
                opponent_team_id=identities[o]['team_id']))

    table=[]
    for n,t in teams.items():
        # Remove all games involving n before rating its opponents.
        independent=replay(g for g in games if n not in (g.home,g.away))
        sos=mean(independent[r['opponent']].rating if r['opponent'] in independent else 1500 for r in logs[n])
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
        r.update(identities[r['team']])
    write(folder/'national.csv',table)
    write(folder/'history.csv',[row for n in teams for row in logs[n]])
    payload=dict(table=table,logs=logs,latest=str(latest),cutoff=str(cutoff),count=len(games),start=focus)
    template=(ROOT/'table.html.in').read_text(encoding='utf-8')
    template=template.replace('U13',spec.age).replace('One event links most regional schedules.', 'Cross-region results help compare teams from different schedules.')
    if clubs[focus]['club_id']!='svsa':
        template=template.replace('Show SVSA','Show leader')
    (folder/'elo.html').write_text(template.replace('__DATA__',
        json.dumps(payload,separators=(',',':')).replace('<',r'\u003c')),encoding='utf-8')
    featured = build_composite(games,spec)
    cohort.publish(spec.base)
    if spec.base == ROOT:
        import preview_data
        preview_data.build()
    selected = next(r for r in featured if r['team']==focus)
    print(spec.season,spec.age,focus,'· 25/50/25', selected['rank'], '· 45/30/25', selected['original'], '· Elo', selected['elo'])
    return True


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--season',help='Season label, e.g. 2027-28. Age follows cohort.json.')
    action=parser.add_mutually_exclusive_group()
    action.add_argument('--refresh',action='store_true',help='Update the current cohort season')
    action.add_argument('--prepare',action='store_true',help='Fetch a season roster for identity review')
    args=parser.parse_args()
    spec=cohort.select(args.season, args.refresh or args.prepare)
    if args.prepare:
        cohort.propose(spec, discover(spec))
        return
    if args.refresh:
        refresh(spec=spec)
    if not build(spec):
        return
    meta=json.loads((spec.folder/'sources.json').read_text())
    folder=spec.folder/'snapshots'/meta['retrieved'].replace(':','-')
    folder.mkdir(parents=True,exist_ok=True)
    for name in ['national.csv','composite.csv','composite_checks.csv','fest_audit.csv','validation.csv','confidence_tracking.csv','results.csv','results.excluded.csv','sources.json']:
        source=spec.folder/name
        if source.exists() and not (folder/name).exists():
            shutil.copyfile(source,folder/name)


if __name__=='__main__':
    main()
