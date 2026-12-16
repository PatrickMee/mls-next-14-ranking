"""Build the standalone local reader from the frozen tables, using the standard library."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    with path.open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))


def build():
    data = {name:read(HERE/(name+'.csv')) for name in
            ('teams','group_standings','disagreements','summary','by_group','interval')}
    wanted = {i for r in data['group_standings'] for i in r['ids'].split()}
    data['games'] = {r['match_id']:r for r in read(HERE.parent/'v1'/'candidate.csv')
                     if r['match_id'] in wanted}
    assert len(data['games'])==len(wanted)
    template=(HERE/'index.html.in').read_text(encoding='utf-8')
    payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    (HERE/'index.html').write_text(template.replace('<!--DATA-->',payload),encoding='utf-8')


if __name__=='__main__':
    build()
