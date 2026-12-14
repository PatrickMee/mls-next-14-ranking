"""Keep refresh snapshots separate from a one-time replay of earlier Sundays."""
import json
import csv
import io
from collections import Counter, defaultdict
from itertools import groupby
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile

from common import ROOT, read, write
from calibration_followup import refresh_report

MODEL = '25/50/25-v1'
FIELDS = ('rank', 'score', 'games', 'confidence', 'p10', 'p90', 'max_omit_shift',
          'distinct_opponents', 'outside_conferences', 'indirect_opponents')


def batch(rows, meta, through, count, sunday=None):
    """Keep both the observation time and the last match date for late reports."""
    return [dict(date=sunday or meta['retrieved'][:10],
                 kind='replay' if sunday else 'snapshot', model=MODEL,
                 team=r['team'], **{k: str(r.get(k, '')) for k in FIELDS},
                 through=through, matches=str(count), retrieved=meta['retrieved'],
                 results_sha256=meta['results_sha256']) for r in rows]


def earlier_sundays(games, meta, season_type):
    # Start with a constant national field. Use the local date at each venue.
    days = sorted({g.kickoff[:10] for g in games})
    field = {team for g in games for team in (g.home, g.away)}
    day = date.fromisoformat(days[0])
    day += timedelta(days=6-day.weekday())
    while day.isoformat() < days[-1]:
        past = [g for g in games if g.kickoff[:10] <= day.isoformat()]
        counts = Counter(team for g in past for team in (g.home, g.away))
        if counts.keys() == field:
            season = season_type(past)
            scores = season.scores()
            rows = [dict(team=team, games=counts[team], rank=int(rank),
                         score=round(float(score), 5))
                    for team, rank, score in zip(season.names, season.order(), scores, strict=True)]
            rows.sort(key=lambda r: r['rank'])
            yield from batch(rows, meta, max(g.kickoff[:10] for g in past), len(past), day.isoformat())
        day += timedelta(days=7)


def save(path, current, backfill):
    """Store each retrieval once. Refuse to replace a conflicting or older snapshot."""
    old = read(path) if path.exists() else list(backfill)
    stamp = current[0]['retrieved']
    if old and old[-1]['model'] != MODEL:
        raise ValueError('Start a separate history for the new ranking model')
    if old and old[-1]['kind'] == 'snapshot':
        previous = old[-1]['retrieved']
        if stamp < previous:
            raise ValueError('History is ahead of this results ledger')
        if stamp == previous:
            last = [r for r in old if r['kind'] == 'snapshot' and r['retrieved'] == stamp]
            if last != current:
                raise ValueError('Conflicting ranks for the same refresh')
            return old
    # Publish a complete batch or keep the previous file intact on failure.
    history = old + current
    with NamedTemporaryFile(dir=path.parent, delete=False) as file:
        tmp = Path(file.name)
    try:
        write(tmp, history)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
    return history


def record(games, rows, season_type, folder=ROOT):
    meta = json.loads((folder/'sources.json').read_text())
    if (meta['games'] != len(games) or
            meta['results_sha256'] != sha256((folder/'results.csv').read_bytes()).hexdigest()):
        raise ValueError('Results do not match the refresh metadata')
    through = max(g.kickoff[:10] for g in games)
    current = batch(rows, meta, through, len(games))
    history = save(folder/'ranking_history.csv', current, earlier_sundays(games, meta, season_type))
    if folder == ROOT:
        track_confidence(games, history, season_type)
    # Multiple refreshes on one UTC date are preserved in the CSV. Plot the last.
    daily = defaultdict(dict)
    for r in history:
        daily[r['team']][r['date']] = dict(date=r['date'], rank=int(r['rank']),
            games=int(r['games']), confidence=r['confidence'], kind=r['kind'])
    return {team: list(days.values()) for team, days in daily.items()}


def milestones(baseline, later, snapshot, season_type):
    """One observation per team per horizon. Refit through each milestone kickoff."""
    targets = (3, 5, 10)
    rows = {}
    band_size = (len(snapshot)+4)//5
    for r in snapshot:
        start = int(r['rank'])
        first = 1 + band_size*((start-1)//band_size)
        rows[r['team']] = dict(team=r['team'], baseline=r['retrieved'], rank=start,
            rank_band=f'{first}-{min(first+band_size-1, len(snapshot))}', confidence=r['confidence'],
            new_games=0, **{f'{key}_{n}': '' for n in targets for key in ('rank', 'abs_move')})
    played = list(baseline)
    for _, batch_games in groupby(sorted(later, key=lambda g:g.time), key=lambda g:g.time):
        due = []
        for game in batch_games:
            played.append(game)
            for team in (game.home, game.away):
                row = rows[team]
                row['new_games'] += 1
                if row['new_games'] in targets:
                    due.append(row)
        if due:
            season = season_type(played)
            ranks = dict(zip(season.names, map(int, season.order()), strict=True))
            for row in due:
                n = row['new_games']
                rank = ranks[row['team']]
                row[f'rank_{n}'] = rank
                row[f'abs_move_{n}'] = abs(rank-row['rank'])
    return list(rows.values())


def track_confidence(games, history, season_type):
    """Replays cannot serve as evidence for a rule chosen after seeing their results."""
    snapshots = [r for r in history if r['kind'] == 'snapshot']
    origin = snapshots[0]
    initial = [r for r in snapshots if r['retrieved'] == origin['retrieved']]
    # Results are appended in receipt order. Reconstruct the exact first ledger,
    # including the header, and exclude late reports of earlier games.
    lines = (ROOT/'results.csv').read_bytes().splitlines(keepends=True)
    prefix = b''.join(lines[:int(origin['matches'])+1])
    if sha256(prefix).hexdigest() != origin['results_sha256']:
        raise ValueError('The initial confidence study ledger changed')
    ids = {r['match_id'] for r in csv.DictReader(io.StringIO(prefix.decode()))}
    baseline = [g for g in games if g.match_id in ids]
    later = [g for g in games if g.kickoff[:10] > origin['through']]
    rows = milestones(baseline, later, initial, season_type)
    write(ROOT/'confidence_tracking.csv', rows)
    refresh_report(rows)
