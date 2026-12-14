"""Season routing and explicit club identity for the 2026–27 U13 cohort."""
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from pathlib import Path

from common import ROOT, read, write

FIRST = '2026-27'


@dataclass(frozen=True)
class Campaign:
    base: Path
    season: str
    age: str
    birth_year: int
    fest: dict | None = None
    eligibility_start: str | None = None
    eligibility_end: str | None = None

    def identity(self, club_id):
        """Derive both IDs from reviewed keys, independent of team names or age labels."""
        cohort_id = f'{club_id}-{self.birth_year}'
        return dict(club_id=club_id, birth_year=self.birth_year, cohort_id=cohort_id,
                    team_id=f'{cohort_id}-{self.season}')

    @property
    def year(self):
        return int(self.season[:4])

    @property
    def directory(self):
        return self.base/'seasons'/self.season

    @property
    def folder(self):
        # Keep URLs, historical studies and scripts for the original season intact.
        return self.base if self.season == FIRST else self.directory

    @property
    def league(self):
        return 'https://leaguetables.soccer/mls-next-homegrown-division/'+self.age.lower()+'/'

    def contains(self, day):
        return date(self.year,7,1) <= date.fromisoformat(day) < date(self.year+1,7,1)


def campaigns(base=ROOT):
    config=json.loads((base/'cohort.json').read_text())
    birth_year = config.get('birth_year')
    if (type(birth_year) is not int or not 1000 <= birth_year <= 9999
            or config.get('id') != f'homegrown-{birth_year}'):
        raise ValueError('Invalid cohort birth year or series ID')
    specs=[Campaign(base, birth_year=birth_year, **r) for r in config['seasons']]
    for i,s in enumerate(specs):
        if s.season!=f'{2026+i}-{(27+i)%100:02}' or s.age!=f'U{13+i}':
            raise ValueError('Season and age must follow the original U13 cohort')
        if s.eligibility_start is not None or s.eligibility_end is not None:
            if (not s.eligibility_start or not s.eligibility_end
                    or date.fromisoformat(s.eligibility_start) > date.fromisoformat(s.eligibility_end)):
                raise ValueError('Provide both eligibility dates in order')
    if not specs:
        raise ValueError('Missing cohort configuration')
    return specs


def select(label=None, refresh=False, base=ROOT, today=None):
    specs=campaigns(base)
    for s in reversed(specs):
        if label:
            if s.season==label:
                return s
        elif refresh:
            if s.contains(str(today or date.today())):
                return s
        elif (s.folder/'rankings.html').is_file():
            return s
    raise ValueError('No matching cohort season. Review cohort.json before continuing.')


def check_identity(spec, row, club_id):
    expected = spec.identity(club_id)
    for field, value in expected.items():
        if field in row and row[field] != str(value):
            raise ValueError(f"Conflicting {field} for {row['team']} in {spec.season}")


def roster(spec):
    """Names are feed labels. Stable IDs identify one club entry within each year."""
    clubs={}
    previous={}
    published=spec.base/'cohort_seasons.csv'
    saved=read(published) if published.exists() else []
    for s in campaigns(spec.base):
        if s.year>spec.year:
            break
        file=s.directory/'clubs.csv'
        if not file.exists():
            if s==spec:
                raise ValueError(f'Missing roster for {s.season}. Run python rank.py --season {s.season} --prepare')
            continue
        entries=read(file)
        for r in entries:
            if r['continuity']=='review' or not r['club_id']:
                raise ValueError(f"Resolve identity for {r['team']} before import")
        clubs={r['team']:r for r in entries}
        recorded={r['team']:r['club_id'] for r in saved if r['season']==s.season}
        if recorded and recorded!={r['team']:r['club_id'] for r in entries}:
            raise ValueError('Published club assignments would change. Review the roster.')
        # Older exports carried only club_id. Once present, each ID is immutable.
        for row in saved:
            if row['season'] == s.season:
                check_identity(s, row, row['club_id'])
        ids={r['club_id'] for r in entries}
        if not entries or len(clubs)!=len(entries) or len(ids)!=len(entries):
            raise ValueError('Team names and IDs must be unique within the season')
        for r in entries:
            key=r['club_id']
            if not re.fullmatch('[a-z0-9][a-z0-9-]*',key) or not r['team'] or not r['conference']:
                raise ValueError('Missing or invalid club identity')
            action=r['continuity']
            if action!='merger' and r['predecessors']:
                raise ValueError('Only mergers can list predecessors')
            if action=='new':
                if key in previous:
                    raise ValueError('New clubs need unused IDs')
            elif action=='returning':
                if previous.get(key)!=r['team']:
                    raise ValueError('A changed name needs a documented rename')
            elif action in ('rename','merger'):
                if not r['evidence'].startswith('https://'):
                    raise ValueError('Document the identity decision with an evidence URL')
                if action=='rename' and key not in previous:
                    raise ValueError('Rename must reuse an existing ID')
                if action=='merger':
                    parents=set(r['predecessors'].split('|'))
                    if key in previous or len(parents)<2 or not parents.issubset(previous):
                        raise ValueError('A merger needs a new ID and known predecessor IDs')
            else:
                raise ValueError(f"Resolve identity for {r['team']} before import")
        previous.update({r['club_id']:r['team'] for r in entries})
    return clubs


def propose(spec, names):
    """Offer exact name matches only. An operator reviews the season mapping once."""
    previous=defaultdict(set)
    for s in campaigns(spec.base):
        if s.year<spec.year and (s.directory/'clubs.csv').exists():
            for name,r in roster(s).items():
                previous[name].add(r['club_id'])
    destination=spec.directory/'clubs.proposed.csv'
    if destination.exists() or (spec.directory/'clubs.csv').exists():
        raise ValueError('A roster or proposal already exists. No file overwritten.')
    rows=[]
    for team,conf in sorted(names.items()):
        ids=previous[team]
        key=next(iter(ids)) if len(ids)==1 else ''
        rows.append(dict(club_id=key,team=team,conference=conf,
                         continuity='returning' if key else 'review',predecessors='',evidence=''))
    write(destination,rows)
    print('Review club identities before renaming this file to clubs.csv:',destination)


def check_games(spec, games, clubs):
    for g in games:
        if not spec.contains(g.kickoff[:10]):
            raise ValueError('Match is outside the selected season')
        for team,conf in [(g.home,g.home_conf),(g.away,g.away_conf)]:
            if team not in clubs or clubs[team]['conference']!=conf:
                raise ValueError(f'Unmapped club or changed conference: {team}')
        if g.competition=='league':
            valid=(g.venue_type=='home' and g.source_url==spec.league+g.home_conf.lower()
                   and g.home_conf==g.away_conf)
        else:
            valid=(spec.fest and g.venue_type=='neutral' and g.home_conf!=g.away_conf and
                   g.source_url=='https://mlsnexttracker.com/api/fest?age='+spec.age)
        if not valid:
            raise ValueError('Source, age or competition mismatch: '+g.match_id)


def read_season(spec):
    from elo import load
    folder=spec.folder
    meta=json.loads((folder/'sources.json').read_text())
    games=load(folder/'results.csv')
    legacy=spec.season==FIRST and 'season' not in meta and 'age' not in meta
    if not legacy and (meta.get('season'),meta.get('age'))!=(spec.season,spec.age):
        raise ValueError('Wrong season metadata')
    if meta['games']!=len(games) or sha256((folder/'results.csv').read_bytes()).hexdigest()!=meta['results_sha256']:
        raise ValueError('Results do not match saved source metadata')
    clubs=roster(spec)
    check_games(spec,games,clubs)
    return games,clubs


def assemble(base=ROOT):
    """Join only registered seasons, preserving the original field size and rank."""
    summary, history, timeline = [], [], []
    for s in campaigns(base):
        folder=s.folder
        link=(folder/'rankings.html').relative_to(base).as_posix()
        stage=dict(season=s.season, age=s.age, url=link, teams=0)
        timeline.append(stage)
        if not (folder/'ranking_history.csv').exists():
            continue
        clubs=roster(s)
        current=read(folder/'composite.csv')
        if {r['team'] for r in current}!=clubs.keys() or len(current)!=len(clubs):
            raise ValueError('Ranking does not match approved season roster')
        stage['teams']=len(current)
        latest={}
        for r in read(folder/'ranking_history.csv'):
            club=clubs[r['team']]
            if not s.contains(r['through']):
                raise ValueError('History includes matches from another season')
            history.append(dict(season=s.season,age=s.age,**s.identity(club['club_id']),
                                field=len(clubs),**r))
            latest[r['team']]=r
        for r in current:
            team=r['team']
            club=clubs[team]
            check_identity(s, r, club['club_id'])
            snap=latest[team]
            if any(snap[k]!=r[k] for k in ('rank','score','games','confidence')):
                raise ValueError('Inconsistent latest ranking and snapshot')
            summary.append(dict(**s.identity(club['club_id']),season=s.season,age=s.age,team=team,
                division='Homegrown', conference=club['conference'],
                eligibility_start=s.eligibility_start, eligibility_end=s.eligibility_end,
                rank=int(r['rank']),field=len(clubs),games=int(r['games']),elo_rank=int(r['elo']),
                confidence=r['confidence'],through=snap['through'],continuity=club['continuity'],
                predecessors=club['predecessors']))
    return summary,history,timeline


def publish(base=ROOT):
    summary,history,timeline=assemble(base)
    available=[s for s in timeline if s['teams']]
    if not available:
        raise ValueError('Build a season with verified rankings before publishing')
    latest=available[-1]
    # Avoid accidentally dropping history or silently reassigning a previously tracked club.
    output=base/'cohort_history.csv'
    if output.exists():
        def key(r):
            return tuple(r[k] for k in ('season','team','date','kind','retrieved'))
        lookup={key(r):r for r in history}
        for old in read(output):
            new=lookup.get(key(old))
            if not new or any(str(new[k])!=v for k,v in old.items()):
                raise ValueError('Existing cohort history would change. Review season data and IDs.')
    write(output,history)
    write(base/'cohort_seasons.csv',summary)
    points=defaultdict(dict)
    for r in history:
        points[r['cohort_id']][r['team_id'],r['date']]=dict(
            season=r['season'],day=r['date'],kind=r['kind'],rank=int(r['rank']),games=int(r['games']))
    data=dict(birth_year=summary[0]['birth_year'],seasons=timeline,rows=summary,points={k:list(v.values()) for k,v in points.items()})
    html=(ROOT/'cohort.html.in').read_text(encoding='utf-8')
    (base/'cohort.html').write_text(html.replace('__BIRTH_YEAR__',str(data['birth_year'])).replace('__DATA__',json.dumps(data, separators=(',',':'))
        .replace('<',r'\u003c')),encoding='utf-8')
    home=(ROOT/'index.html.in').read_text(encoding='utf-8')
    (base/'index.html').write_text(home.replace('__LINK__',latest['url'])
        .replace('__AGE__',latest['age']),encoding='utf-8')
    print('Cohort:',len(points),'club IDs,',len(available),'season(s) with results')


if __name__=='__main__':
    publish()
