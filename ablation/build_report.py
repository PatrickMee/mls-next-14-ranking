"""Package the results as one offline HTML file. No browser dependencies."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(name):
    with (HERE/(name+'.csv')).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))


def build():
    data = {k:load(k) for k in ('ranks','before','impact','summary')}
    data['pairs'] = [r for r in load('comparisons') if r['test']=='group_points']
    data['ranges'] = [r for r in load('contrasts') if r['test']=='group_points']
    encoded = json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
    template = (HERE/'index.html.in').read_text(encoding='utf-8')
    (HERE/'index.html').write_text(template.replace('<!--RESULTS-->',encoded),encoding='utf-8')


if __name__=='__main__':
    build()
