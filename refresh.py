"""Append new, verified 2026–27 fixtures. Fail closed on conflicts."""
import hashlib
import csv
import json
import re
from dataclasses import astuple, fields
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from elo import DATA, Game, load, replay

LEAGUE = "https://leaguetables.soccer/mls-next-homegrown-division/u13/"
FEST = "https://mlsnexttracker.com/api/fest?age=U13"
PLACES = "https://mlsnexttracker.com/api/fest?places=1&age=U13"


def fetch(url):
    request = Request(url, headers={"User-Agent": "NorthwestElo/1.0 (public match results)"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def find(pattern, text):
    match = re.search(pattern, text)
    if not match:
        raise ValueError(f"Missing source field: {pattern}")
    return match[1]


def kickoff(day, clock, zone):
    offset = {"EDT": -4, "EST": -5, "CDT": -5, "CST": -6,
              "MDT": -6, "MST": -7, "PDT": -7, "PST": -8}[zone]
    stamp = datetime.strptime(f"{day} {clock}", "%m/%d/%y %I:%M %p")
    return stamp.replace(tzinfo=timezone(timedelta(hours=offset))).isoformat()


def league_results(page, conf, places):
    url = LEAGUE + conf.lower()
    data = json.loads(find(r'id="page-slice">(.+?)</script>', page))
    if (data["dataStatus"]["season"], data["ageGroup"], data["conference"],
            data["league"]["key"]) != ("2026-27", "U13", conf, "homegrown"):
        raise ValueError("Wrong league page or season")
    games = []
    for m in data["matches"]:
        if m["homeScore"] is None or m["awayScore"] is None:
            continue
        if m["competition"] != "League" or m["division"] != conf:
            raise ValueError(m["id"])
        clock, zone = m["time"].rsplit(" ", 1)
        games.append(Game(m["id"], kickoff(m["date"], clock, zone),
                          m["homeTeam"], m["awayTeam"], int(m["homeScore"]),
                          int(m["awayScore"]), "home", "league", conf, conf, url))
    teams = replay(games)
    rows = data["standingsView"]["standings"]
    if len(rows) != len(teams) or len(games) != data["dataStatus"]["completedMatchCount"]:
        raise ValueError("Incomplete conference data")
    for row in rows:
        t = teams[row["team"]]
        other = places[row["team"]]
        if other["conference"] != conf:
            raise ValueError("Conflicting conference")
        stats = (t.w, t.d, t.l, t.gf, t.ga)
        if stats != tuple(other[k] for k in ("w", "d", "l", "gf", "ga")):
            print("Tracker totals differ (possible feed timing):", row["team"])
        if stats != tuple(
                row[k] for k in ("wins", "ties", "losses", "goalsFor", "goalsAgainst")):
            raise ValueError(f"Standings mismatch for {row['team']}")
    return games


# IDs found with scores dated months ahead on 2026-12-13.
DISPUTED = {"29305": "2027-03-06", **dict.fromkeys(
    ("30496", "30464", "26418", "27712", "27686"), "2027-06-08")}


def collect(read=fetch):
    places = json.loads(read(PLACES))["hd"]
    conferences = sorted({p["conference"] for p in places.values()})
    if len(places) != 134 or len(conferences) != 8:
        raise ValueError("Review changed 2026-27 membership")
    now = datetime.now(timezone.utc)
    games, skipped = [], []

    def exclude(g, reason):
        skipped.append((*astuple(g), reason))

    for conf in conferences:
        page = read(LEAGUE + conf.lower())
        for g in league_results(page, conf, places):
            if g.kickoff[:10] == DISPUTED.get(g.match_id.split("__")[-1]) or g.time > now:
                exclude(g, "future or disputed date")
            else:
                games.append(g)
    if set(replay(games)) != set(places):
        raise ValueError("League and Tracker team lists disagree")

    data = json.loads(read(FEST))
    if data["event"]["year"] != 2026 or data["age"] != "U13":
        raise ValueError("Unexpected Fest season or age")
    bracket = next(b for b in data["brackets"] if b["nick"] == "hdshowcase")
    fixtures = [m for group in bracket["groups"] for m in group["matches"]]
    if len({m["id"] for m in fixtures}) != bracket["matchCount"]:
        raise ValueError("Check Fest group structure")
    for m in fixtures:
        home, away = m["home"], m["away"]
        a, b = m["homeScore"], m["awayScore"]
        utc = datetime.fromisoformat(m["startTime"].replace("Z", "+00:00"))
        local = utc.astimezone(timezone(timedelta(hours=-7)))
        hc = places.get(home, {}).get("conference", "") if m["homeDiv"] == "hd" else ""
        ac = places.get(away, {}).get("conference", "") if m["awayDiv"] == "hd" else ""
        row = (f"fest__{m['id']}", local.isoformat(), home, away, a, b,
               "neutral", "Fest", hc, ac, FEST)
        if None in (a, b):
            skipped.append((*row, "no score"))
        elif not hc or not ac:
            skipped.append((*row, "outside Homegrown roster"))
        elif hc == ac:
            skipped.append((*row, "same conference"))
        elif utc > now:
            skipped.append((*row, "future date"))
        else:
            games.append(Game(*row))
    return games, skipped


def append(games, path=DATA):
    existing = load(path) if path.exists() else []
    known = {g.match_id: g for g in existing}
    new = []
    for game in sorted(games, key=lambda g: (g.time, g.match_id)):
        if game.match_id in known:
            if known[game.match_id] != game:
                raise ValueError(f"Source revision for {game.match_id}, review before updating")
        else:
            known[game.match_id] = game
            new.append(game)
    missing = set(known) - {g.match_id for g in games}
    if missing:
        raise ValueError(f"Previously scored games missing from full refresh: {sorted(missing)}")
    slots = [(g.time, n) for g in known.values() for n in (g.home, g.away)]
    if len(slots) != len(set(slots)):
        raise ValueError("Duplicate kickoff for one team. Check for a reissued match ID.")
    replay(known.values())
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        if not file.tell():
            writer.writerow(f.name for f in fields(Game))
        writer.writerows(map(astuple, new))
    print(f"Added {len(new)} games, {len(known)} total")


def refresh(read=fetch):
    pages = {}

    def cached(url):
        if url not in pages:
            pages[url] = read(url)
        return pages[url]

    games, skipped = collect(cached)
    now = datetime.now(timezone.utc)
    fixtures = []
    for url, page in pages.items():
        if not url.startswith(LEAGUE):
            continue
        data = json.loads(find(r'id="page-slice">(.+?)</script>', page))
        for m in data['matches']:
            if m['homeScore'] is not None or m['awayScore'] is not None:
                continue
            day = datetime.strptime(m['date'], '%m/%d/%y').date()
            if day > now.date() and m['competition'] == 'League':
                fixtures.append((m['id'], str(day), m['homeTeam'], m['awayTeam'], url))
    if len(set(r[0] for r in fixtures)) != len(fixtures):
        raise ValueError("Duplicate schedule ID")
    append(games)
    for name, header, records in [
        ("results.excluded.csv", [f.name for f in fields(Game)]+["reason"], skipped),
        ("fixtures.csv", ["match_id","date","home","away","source_url"], sorted(fixtures,key=lambda r:r[1]))]:
        with DATA.with_name(name).open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(records)
    meta = dict(retrieved=now.isoformat(), fest_timestamp=json.loads(pages[FEST])["updatedAt"],
                games=len(games), results_sha256=hashlib.sha256(DATA.read_bytes()).hexdigest(),
                sources=list(pages))
    DATA.with_name("sources.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    refresh()
