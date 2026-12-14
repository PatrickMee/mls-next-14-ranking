"""Offline external benchmark of the December 13 U13 ledger."""
import csv
import io
import json
from collections import defaultdict
from hashlib import sha256

from common import ROOT, read, write
from composite import OriginalSeason as Season, np
from elo import Game, replay

OUT = ROOT / 'benchmark'
LEDGER = '939498867dc927ad7742886b1253d7fcf927b81a4d32537182fd06ff76eec27b'


def models(games):
    full = Season(games)
    league = [g for g in games if g.competition == 'league']
    early = Season([g for g in league if g.kickoff[:10] <= '2026-10-25'])
    if early.names != full.names:
        raise ValueError('Early window must contain every team')
    league_order = full.order(full.site.astype(float))
    elo = {n:i for i,n in enumerate(replay(games),1)}
    alternatives = dict(composite=full.order(), league_only=league_order,
                        october=early.order(), schedule_0675=full.order(schedule=.675),
                        no_home=full.order(bonus=0), home_60=full.order(bonus=60),
                        cap_3=full.order(cap=3), double_fest=full.order(np.where(full.site,1.,2.)))
    return dict(elo=elo, **{key:dict(zip(full.names, map(int, values)))
                            for key, values in alternatives.items()})


def positions(values):
    """Midranks within exactly the matched subset. Smaller is better."""
    a = np.array(values)
    return 1 + (a[:,None] > a).sum(axis=1) + ((a[:,None] == a).sum(axis=1)-1)/2


def compare(observations, orders):
    groups = defaultdict(dict)
    for row in observations:
        name = row['team']
        group = groups[row['source']]
        if name in group or name not in orders['composite'] or int(row['rank']) < 1:
            raise ValueError(f'Invalid or duplicate team: {name}')
        group[name] = int(row['rank'])
    summary, detail = [], []
    common = set.intersection(*(set(g) for g in groups.values()))
    for source, group in groups.items():
        for panel, names in [('matched', sorted(group)), ('common', sorted(common))]:
            if len(names) < 2:
                raise ValueError('Need at least two teams per comparison')
            ext = positions([group[n] for n in names])
            results = {}
            for model, order in orders.items():
                local = positions([order[n] for n in names])
                results[model] = local
                summary.append(dict(source=source, panel=panel, teams=len(names), model=model,
                    spearman=round(float(np.corrcoef(ext, local)[0,1]), 4),
                    mean_abs_gap=round(float(abs(ext-local).mean()), 2),
                    top_20_overlap=int(((ext<=20)&(local<=20)).sum())))
            for i, n in enumerate(names):
                detail.append(dict(source=source, panel=panel, team=n, pool=len(names),
                        published=group[n], external=ext[i], full_composite=orders['composite'][n],
                        places_higher=ext[i]-results['composite'][i],
                        **{k:v[i] for k,v in results.items()}))
    return summary, sorted(detail, key=lambda r:(r['panel'], r['source'], -abs(r['places_higher']),r['team']))


def frozen_games(path):
    # Later weekly runs append results. Preserve the historical comparison.
    prefix = b''.join(path.read_bytes().replace(b'\r\n', b'\n').splitlines(keepends=True)[:881])
    if sha256(prefix).hexdigest() != LEDGER:
        raise ValueError('Expected the December 13 ledger as the first 880 matches')
    # Select the prefix before load() reorders any late additions by kickoff.
    games = []
    for row in csv.DictReader(io.StringIO(prefix.decode())):
        for key in ('home_goals','away_goals'):
            row[key] = int(row[key])
        games.append(Game(**row))
    return sorted(games, key=lambda g:(g.time, g.match_id))


def build():
    observations = read(OUT/'observations.csv')
    orders = models(frozen_games(ROOT/'results.csv'))
    summary, detail = compare(observations, orders)
    write(OUT/'summary.csv', summary)
    write(OUT/'comparisons.csv', detail)
    sources = {(r['source'], r['team']): r for r in observations}
    for row in detail:
        src = sources[row['source'], row['team']]
        row['url'] = src['profile'] or src['url']
        row['gp'] = int(src['games'])
    template = (OUT/'index.html.in').read_text(encoding='utf-8')
    data = json.dumps(dict(summary=summary, rows=detail), separators=(',',':'))
    (OUT/'index.html').write_text(template.replace('__DATA__', data.replace('<', r'\u003c')),
                                  encoding='utf-8')


if __name__ == '__main__':
    build()
