"""Reconcile the historical U13 Homegrown archive against its own standings."""
from collections import Counter, defaultdict
from datetime import datetime
from html import unescape
from hashlib import sha256
from pathlib import Path
import csv
import re
import sys
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
BASE = 'https://leaguetables.soccer/mls-next-homegrown-division/2025-26/u13'
SVSA = 'Silicon Valley Soccer Academy'
TEAM_URL = BASE+'/northwest/silicon-valley-soccer-academy'


def write(name, rows):
    with (ROOT/name).open('w', encoding='utf-8', newline='') as out:
        w = csv.DictWriter(out, fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def get(name,url,refresh,log):
    path=ROOT/'raw'/name
    path.parent.mkdir(exist_ok=True)
    if refresh or not path.exists():
        with urlopen(Request(url,headers={'User-Agent':'U13 historical results review'}),timeout=40) as response:
            path.write_bytes(response.read())
    raw=path.read_bytes()
    log.append(dict(page=name,source_url=url,sha256=sha256(raw).hexdigest()))
    page=raw.decode('utf-8')
    if 'data-archive-season="2025-26"' not in page or 'MLS NEXT Homegrown' not in page:
        raise ValueError(url)
    return page


def cards(page):
    for block in re.findall('<article class="match-card">(.*?)</article>',page,re.S):
        if '<span class="pill">U13</span>' not in block or '| League</p>' not in block:
            raise ValueError('Unexpected age or competition')
        day,clock,home,away=map(unescape,re.findall('<span>(.*?)</span>',block))
        day=datetime.strptime(day,'%b %d, %Y').date().isoformat()
        score=re.search('class="score-block">(.*?)</div>',block)[1]
        venue=unescape(re.search('class="venue">(.*?) *[|] League</p>',block)[1]).strip()
        if not '2025-07-01' <= day <= '2026-07-01' or home==away:
            raise ValueError((day,home,away))
        if score=='Pending':
            x=y=''
        else:
            x,y=map(int,score.split(' - '))
        yield dict(date=day,time_as_listed=clock,home=home,away=away,home_goals=x,
                   away_goals=y,venue_type='home',competition='league',venue=venue)


def check(page,rows,conf,url):
    totals=defaultdict(Counter)
    for r in rows:
        if r['home_goals']=='':
            continue
        for side,other in [('home','away'),('away','home')]:
            a,b=r[side+'_goals'],r[other+'_goals']
            totals[r[side]].update(dict(gp=1,w=int(a>b),d=int(a==b),l=int(a<b),gf=a,ga=b))
    body=re.search('<tbody id="standingsTableBody">(.*?)</tbody>',page,re.S)[1]
    names=set()
    for line in re.findall('<tr>(.*?)</tr>',body,re.S):
        fields=[unescape(re.sub('<[^>]*>','',v)).strip() for v in re.findall('<td[^>]*>(.*?)</td>',line,re.S)]
        team=fields[2]
        if team in names:
            raise ValueError(team)
        names.add(team)
        actual=totals[team]
        expected=dict(zip(('gp','w','d','l','gf','ga'),map(int,fields[5:11]),strict=True))
        if actual!=expected:
            raise ValueError((team,actual,expected))
        yield dict(conference=conf,team=team,**expected,source_url=url)
    if set(totals)!=names:
        raise ValueError('Unknown teams')


def main(refresh=False):
    log,allrows,totals=[],[],[]
    index=get('u13',BASE,refresh,log)
    slugs=sorted(set(re.findall('href="'+re.escape(BASE.split('.soccer')[1])+'/([^"/]+)"',index)))
    if len(slugs)!=8: raise ValueError(slugs)
    for slug in slugs:
        url=BASE+'/'+slug
        page=get(slug,url,refresh,log)
        conf=re.search('<h1>2025-26 U13 (.*?): Final',page)[1]
        rows=list(cards(page))
        if len(rows)!=int(re.search(r'([0-9]+) matches completed',page)[1]):
            raise ValueError(slug)
        totals.extend(check(page,rows,conf,url))
        for i,r in enumerate(rows,1):
            allrows.append(dict(archive_id=f'2526-{slug}-{i:03d}',**r,home_conf=conf,away_conf=conf,source_url=url))
        print(conf,len(rows),sum(r['home_goals']!='' for r in rows))
    if len(allrows)!=1629 or len(set((r['date'],r['home'],r['away']) for r in allrows))!=len(allrows):
        raise ValueError('Unexpected fixture count or duplicate')
    page=get('svsa',TEAM_URL,refresh,log)
    sv=list(cards(page))
    def identity(r):
        return tuple(r[k] for k in ('date','home','away','home_goals','away_goals'))
    if Counter(map(identity,sv))!=Counter(identity(r) for r in allrows if SVSA in (r['home'],r['away'])):
        raise ValueError('SVSA cross-check failed')
    scored=sorted((r for r in allrows if r['home_goals']!=''),key=lambda r:(r['date'],r['archive_id']))
    daily=Counter((r['date'],team) for r in scored for team in (r['home'],r['away']))
    print(len(totals),len({r['team'] for r in totals}),len(scored),len(sv))
    print('Multiple scores for one team on one date:',[(k,v) for k,v in daily.items() if v>1])
    usable,excluded=[],[]
    for r in sorted(allrows,key=lambda r:(r['date'],r['archive_id'])):
        if r['home_goals']=='':
            excluded.append(dict(**r,reason='Pending score'))
        elif any(daily[r['date'],r[side]]>1 for side in ('home','away')):
            excluded.append(dict(**r,reason='Multiple results for the same team on this date'))
        else:
            usable.append(r)
    write('league.csv',usable)
    write('excluded.csv',excluded)
    write('standings_check.csv',totals)
    write('sources.csv',log)
    print('Included',len(usable),'Excluded',len(excluded))


if __name__=='__main__':
    main('--refresh' in sys.argv)
