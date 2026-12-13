import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT/"reports"
SVSA = "Silicon Valley Soccer Academy"


def read(path):
    with path.open(encoding="utf-8",newline="") as file:
        return list(csv.DictReader(file))


def write(path, rows):
    rows = list(rows)
    if not rows:
        raise ValueError(f"No rows for {path}")
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open("w",encoding="utf-8",newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def sources():
    return json.loads((ROOT/"sources.json").read_text())
