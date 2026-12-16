"""Build an offline family preview from the reviewed U13 candidate only."""
import argparse
import json
from base64 import b64encode
from pathlib import Path
from collections import Counter
from datetime import date, timedelta
from statistics import mean
from urllib.parse import urlparse

from common import ROOT, read
from composite import Season, np, ranks
from elo import load, replay
from review_registry import BASE, REVIEW, require, unique

MINIMUM = 8
OUT = ROOT/'preview'/'v1'
PASSED = {'existing', 'same conference', 'San Jose provisional'}
REASONS = {
    'crossover': 'The opponent entered the Academy division. Only Homegrown matchups count.',
    'RSL B review': 'The B squad is separate from the first team. Its Homegrown eligibility is under review.',
    'no score': 'No final score has been verified.',
    'future or disputed date': 'The source lists a future or disputed date. The result is on hold.',
}


def source(url):
    require(urlparse(url).scheme == 'https' and urlparse(url).netloc in
            {'leaguetables.soccer', 'mlsnexttracker.com', 'www.sjearthquakes.com'}, url)
    return url


def positions(order, allowed):
    return {name: i for i, name in enumerate((n for n in order if n in allowed), 1)}


def timeline(games, teams):
    """Fit everyone at each Sunday close, then number only that day's eligible teams."""
    day = min(g.time.date() for g in games)
    last = max(g.time.date() for g in games)
    day = min(last, day + timedelta(days=6-day.weekday()))
    while True:
        past = [g for g in games if g.time.date() <= day]
        counts = Counter(n for g in past for n in (g.home, g.away))
        allowed = {n for n in counts if counts[n] >= MINIMUM}
        season = Season(past)
        order = dict(zip(season.names, season.order()))
        display = positions(sorted(order, key=order.get), allowed)
        for name, team in teams.items():
            if counts[name]:
                team['trend'].append(dict(date=day.isoformat(), rank=display.get(name),
                                          games=counts[name], field=len(allowed)))
        if day == last:
            return order
        day = min(day+timedelta(days=7), last)


def context(games, teams):
    """Use the same eligible field for every supporting comparison."""
    eligible = {n for n,t in teams.items() if t['rank']}
    for key in ('elo','points_rank','massey','bt'):
        order = sorted(teams, key=lambda n:int(teams[n][key]))
        display = positions(order, eligible)
        for n,t in teams.items():
            t[key] = display.get(n)

    schedule = {}
    for name in eligible:
        other = replay(g for g in games if name not in (g.home, g.away))
        opponents = [g.away if g.home == name else g.home
                     for g in games if name in (g.home, g.away)]
        schedule[name] = round(mean(other[o].rating if o in other else 1500 for o in opponents), 1)
        if teams[name]['fest']:
            reduced = Season([g for g in games if g.competition != 'Fest' or name not in (g.home,g.away)])
            order = dict(zip(reduced.names, reduced.order()))
            if eligible <= order.keys():
                teams[name]['withoutFest'] = positions(sorted(order,key=order.get), eligible)[name]
    for n,rank in positions(sorted(schedule,key=lambda n:(-schedule[n],n)),eligible).items():
        teams[n]['difficulty'] = rank

    # Repeat the existing sensitivity draws. Never display full-field numbers.
    season = Season(games)
    names = [n for n in season.names if n in eligible]
    mask = [n in eligible for n in season.names]
    rng = np.random.default_rng(134)
    samples = []
    for _ in range(1000):
        w = rng.exponential(size=len(games))
        samples.append(ranks(season.scores(w/w.mean())[mask]))
    bands = np.quantile(samples,[.1,.9],axis=0,method='nearest')
    for name, band in zip(names,bands.T):
        teams[name]['band'] = list(map(int,band))


def fixtures(games, teams, folder=REVIEW):
    links = unique(read(folder/'match_links.csv'),'match_id')
    counted = {g.match_id for g in games}
    by_id = {t['team_id']:t for t in teams.values()}
    for g in games:
        link = links[g.match_id]
        for side, n, o, gf, ga in [('home',g.home,g.away,g.home_goals,g.away_goals),
                                   ('away',g.away,g.home,g.away_goals,g.home_goals)]:
            require(teams[n]['team_id']==link[side+'_team_id'], g.match_id)
            teams[n]['matches'].append(dict(id=g.match_id,date=g.kickoff[:10],event=g.competition,
                site='neutral' if g.venue_type=='neutral' else side, opponent=teams[o]['team_id'],
                gf=gf,ga=ga,source=source(g.source_url)))
    # The newer Fest audit supersedes prior Fest exclusions, including newly counted games.
    fest = read(folder/'fest.csv')
    require({r['match_id'] for r in fest if r['decision'] in PASSED} ==
            {g.match_id for g in games if g.competition=='Fest'}, 'Fest counts differ')
    held = [r for r in read(BASE/'results.excluded.csv') if r['competition']=='league']
    for r in fest+held:
        if r['match_id'] in counted:
            continue
        league = 'reason' in r
        reason = r['reason'] if league else r['decision']
        for side, rival in [('home','away'),('away','home')]:
            t = teams[r[side]] if league else by_id.get(r[side+'_team_id'])
            if not t:
                continue
            played = reason in ('crossover','RSL B review')
            item = dict(id=r['match_id'],date=r['kickoff'][:10],event='League' if league else 'Fest',
                        opponentName=r[rival],reason=REASONS[reason],played=played,
                        source=source(r['source_url']))
            if played:
                item.update(gf=int(r[side+'_goals']),ga=int(r[rival+'_goals']))
            t['omitted'].append(item)
    for t in teams.values():
        require(len(t['matches']) == t['games'], t['team'])
        require(sum(g['event']=='Fest' for g in t['matches']) == t['fest'], t['team'])
        t['played'] = t['games']+sum(g['played'] for g in t['omitted'])


def build(folder=REVIEW):
    games = load(folder/'candidate.csv')
    entries = unique([r for r in read(REVIEW/'entries.csv')
                      if r['division']=='HD' and r['competition']=='league'],'team_id')
    rows = unique(read(folder/'candidate_ranks.csv'),'team')
    (season, year, age), = {(e['season'], e['birth_year'], e['natural_age']) for e in entries.values()}
    teams = {}
    for name, row in rows.items():
        entry = entries[row['team_id']]
        t = {k:entry[k] for k in ('team_id','club_id','cohort_id','team','conference')}
        require(name == t['team'], name)
        if entry['status']=='playing up':
            t.update(playingUp=entry['competition_age'], evidence=source(entry['age_evidence']),conference='')
        t.update({k:row[k] for k in ('confidence','confidence_limits','elo','points_rank','massey','bt',
                    'distinct_opponents','outside_conferences','games_grade','opponents_grade',
                    'coverage_grade','stability_grade')})
        t.update(games=int(row['games']),fest=int(row['fest']),matches=[],omitted=[],trend=[])
        teams[name] = t
    fixtures(games,teams,folder)
    order = timeline(games,teams)
    for n,t in teams.items():
        require(order[n]==int(rows[n]['rank']), 'Candidate order differs for '+n)
        t['rank'] = t['trend'][-1]['rank']
    context(games,teams)
    return dict(through=max(g.kickoff[:10] for g in games),season=season,
                year=year,age=age,minimum=MINIMUM,
                teams={t['team_id']:t for t in teams.values()})


def bundle(data):
    return 'const DATA = '+json.dumps(data,separators=(',',':'))+';\n'


def standalone(data_js, release=False):
    """Embed all local resources for a downloadable offline snapshot."""
    def read_text(filename):
        return (OUT/filename).read_text(encoding='utf-8')

    ball = b64encode((OUT/'ball.svg').read_bytes()).decode('ascii')
    css = read_text('style.css').replace('url(ball.svg)', 'url(data:image/svg+xml;base64,'+ball+')')
    html = read_text('index.html').replace('<link rel="stylesheet" href="style.css">',
                                          '<style>'+css+'</style>')
    for filename, script in [('data.js',data_js),('app.js',read_text('app.js'))]:
        html = html.replace(f'<script src="{filename}"></script>',
                            '<script>'+script.replace('</',r'<\/')+'</script>')
    if release:
        html = html.replace('/preview/" target="_blank" rel="noopener">Previous preview',
                            '/family/previous/" target="_blank" rel="noopener">Previous dashboard · Dec 13, 2026')
        html = html.replace('Independent preview for','Independent rankings for')
        html = html.replace('This preview uses results','This dashboard uses results')
        html = html.replace('This preview keeps the published snapshots separate.',
                            'Earlier rankings use the original eligibility rules.')
    return html


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--standalone', type=Path, help='Also export a self-contained HTML file')
    args = parser.parse_args()
    data_js = bundle(build())
    (OUT/'data.js').write_text(data_js,encoding='utf-8')
    if args.standalone:
        args.standalone.write_text(standalone(data_js),encoding='utf-8')
