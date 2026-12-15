"""Run all three phases against frozen inputs, without refreshing public rankings."""
import os
import subprocess
import sys
from hashlib import sha256

from common import ROOT

OUTPUT = ROOT/'v1'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def manifest():
    return ''.join(f'{digest(p)}  {p.relative_to(ROOT)}\n'
                   for p in sorted(OUTPUT.rglob('*'))
                   if p.is_file() and p.suffix in ('.csv','.json','.gz'))


if __name__=='__main__':
    protected = [ROOT/name for name in ('results.csv','results.excluded.csv','ranking_history.csv',
                 'cohort_history.csv','composite.csv','national.csv','rankings.html',
                 'index.html','preview/data.js','cohort.html')]
    before = [digest(p) for p in protected]
    for script in ('review_models.py','review_checks.py'):
        subprocess.run([sys.executable,script], cwd=ROOT, check=True,
                       env=dict(os.environ,OPENBLAS_NUM_THREADS='1'))
    if before!=[digest(p) for p in protected]:
        raise RuntimeError('A protected file changed during the review')
    path = OUTPUT/'SHA256SUMS'
    rebuilt = manifest()
    if path.exists() and path.read_text()!=rebuilt:
        raise RuntimeError('Review output differs from the saved manifest. Investigate before adoption.')
    path.write_text(rebuilt)
    print('All review outputs generated. Protected files unchanged.')
