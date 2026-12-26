"""Track only the original 24 open comparisons after a verified release."""
import json
import sys
from datetime import datetime, timezone
from shrinkage import DIGEST
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from common import read, write
from eligibility_study import NEW, OUT, followup


def compare(launch, pilot):
    original = {r['Team']:r for r in launch}
    rows = [r for r in pilot if r['launch_status'] != 'new']
    if len(original) != 24 or len(rows) != 24 or {r['team'] for r in rows} != set(original):
        raise ValueError('Expected exactly the original 24 teams')
    for r in rows:
        old = original[r['team']]
        move = old['Absolute movement in places']
        if (old['Early entry date'] != r['date'] or old['Early entry at game'] != r['count']
                or (move and move != r['early_move'])):
            raise ValueError('Original observation changed for '+r['team'])
    return rows


def report(rows, through, digest):
    lines = [f'## U13 eligibility follow-up through {through}', '',
             f"Completed {sum(r['status']=='complete' for r in rows)} of 24 comparisons.",
             'Only completed pairs count toward stability. Stable means within ten places after five more games.',
             '', '| At launch | Complete | One check only | Neither | Stable early | Stable at eight |',
             '|---|---:|---:|---:|---:|---:|']
    for label,key in [('Early check known','partial'),('Neither known','pending'),('Total',None)]:
        group = [r for r in rows if key is None or r['launch_status']==key]
        done = [r for r in group if r['status']=='complete']
        def stable(field):
            return f"{sum(int(r[field])<=10 for r in done)}/{len(done)}" if done else '—'
        lines.append(f"| {label} | {len(done)} | {sum(r['status']=='partial' for r in group)} | "
                     f"{sum(r['status']=='pending' for r in group)} | {stable('early_move')} | {stable('eight_move')} |")
    lines.extend(['', 'The eight-game public rule remains unchanged.', '', f'Ledger SHA-256 `{digest}`', ''])
    return '\n'.join(lines)


def late_reports(ledger, games, audits):
    """Verify each append against its archived hash before dating late results."""
    lines = ledger.read_bytes().splitlines(keepends=True)
    if len(lines) != len(games)+1 or audits[0]['files']['results.csv'] != DIGEST:
        raise ValueError('Missing frozen study baseline')
    reported = {}
    previous = 0
    through = ''
    for audit in audits:
        end = audit['games']
        if not previous <= end <= len(games) or sha256(b''.join(lines[:end+1])).hexdigest() != audit['files']['results.csv']:
            raise ValueError('Published ledger prefix changed')
        batch = games[previous:end]
        if previous:
            late = [g['match_id'] for g in batch if g['kickoff'][:10] <= through]
            if audit['added'] != [g['match_id'] for g in batch] or audit['late'] != late:
                raise ValueError('Release additions or late reports differ from audit')
            if late:
                received = datetime.fromisoformat(audit['saved']).astimezone(timezone.utc).date().isoformat()
                if received <= through:
                    raise ValueError('Late report would rewrite an earlier checkpoint')
                reported.update(dict.fromkeys(late,received))
        through = max([through]+[g['kickoff'][:10] for g in batch])
        if through != audit['through']:
            raise ValueError('Release cutoff differs from ledger')
        previous = end
    return reported


def run(folder):
    ledger = folder/'results.csv'
    audits = [json.loads(line) for line in (folder/'updates.jsonl').read_text().splitlines()]
    audit = audits[-1]
    digest = sha256(ledger.read_bytes()).hexdigest()
    games = read(ledger)
    through = max(g['kickoff'][:10] for g in games)
    if (audit['season']!=NEW or audit['files']['results.csv']!=digest or audit['through']!=through
            or audit['games']!=len(games) or audit['minimum']!=8 or audit['model']!='25/50/25-v1'):
        raise ValueError('Review season, model and release audit before continuing')
    reported = late_reports(ledger,games,audits)
    followup(ledger,reported)
    dest = OUT/'followup'
    rows = compare(read(OUT/'open_at_launch.csv'),read(dest/'pilot.csv'))
    summary = report(rows,through,digest)
    if reported:
        summary += '\nLate scores count from their first audited release date (UTC).\n\n'
        summary += ''.join(f'- {date} · `{mid}`\n' for mid,date in reported.items())
    with TemporaryDirectory() as temp:
        path = Path(temp)/'tracked.csv'
        write(path,rows)
        content = path.read_bytes()
    dated = dest/'history'/f'{through}-{digest[:12]}.csv'
    dated.parent.mkdir(exist_ok=True)
    if dated.exists() and dated.read_bytes()!=content:
        raise ValueError('Different results for an archived ledger')
    if not dated.exists():
        dated.write_bytes(content)
    (dest/'tracked.csv').write_bytes(content)
    (dest/'README.md').write_text(summary)
    print(summary)


if __name__=='__main__':
    run(Path(sys.argv[1]))
