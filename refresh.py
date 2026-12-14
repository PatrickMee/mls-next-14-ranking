"""Append verified fixtures for a single cohort season. Fail closed on conflicts."""
import hashlib
import csv
import json
import re
from dataclasses import astuple, fields
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from cohort import FIRST, campaigns, roster, check_games, select, read_season
from urllib.request import Request, urlopen

from elo import DATA, Game, load, replay, Team

BASELINE = campaigns()[0]
FEST = "https://mlsnexttracker.com/api/fest?age="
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


def league_page(page, slug, spec):
    data = json.loads(find(r'id="page-slice">(.+?)</script>', page))
    if (data["dataStatus"]["season"], data["ageGroup"], data["conference"].lower(),
            data["league"]["key"]) != (spec.season, spec.age, slug, "homegrown"):
        raise ValueError("Wrong league page or season")
    return data


def discover(spec, read=fetch):
    """Discover the live division's membership without trusting last year's size."""
    path = '/mls-next-homegrown-division/'+spec.age.lower()+'/'
    slugs = set(re.findall('href="(?:https://leaguetables[.]soccer)?'+path+'([a-z0-9-]+)/?"',
                           read(spec.league.rstrip('/'))))
    if not slugs:
        raise ValueError('No Homegrown conference links found')
    names = {}
    for slug in sorted(slugs):
        data = league_page(read(spec.league+slug),slug,spec)
        for row in data['standingsView']['standings']:
            if row['team'] in names:
                raise ValueError('Ambiguous team name: '+row['team'])
            names[row['team']] = data['conference']
    if not names:
        raise ValueError('No teams available yet')
    return names


def league_results(page, conf, places, spec=BASELINE):
    url = spec.league + conf.lower()
    data = league_page(page, conf.lower(), spec)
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
    if not set(teams).issubset({r["team"] for r in rows}) or len(games) != data["dataStatus"]["completedMatchCount"]:
        raise ValueError("Incomplete conference data")
    for row in rows:
        t = teams.get(row["team"], Team(conf))
        other = places[row["team"]]
        if other["conference"] != conf:
            raise ValueError("Conflicting conference")
        stats = (t.w, t.d, t.l, t.gf, t.ga)
        if "w" in other and stats != tuple(other[k] for k in ("w", "d", "l", "gf", "ga")):
            print("Tracker totals differ (possible feed timing):", row["team"])
        if stats != tuple(
                row[k] for k in ("wins", "ties", "losses", "goalsFor", "goalsAgainst")):
            raise ValueError(f"Standings mismatch for {row['team']}")
    return games


# IDs found with scores dated months ahead on 2026-12-13.
DISPUTED = {"29305": "2027-03-06", **dict.fromkeys(
    ("30496", "30464", "26418", "27712", "27686"), "2027-06-08")}


def collect(read=fetch, spec=BASELINE):
    clubs = roster(spec)
    places = json.loads(read(PLACES))["hd"] if spec.season==FIRST else clubs
    conferences = sorted({p["conference"] for p in clubs.values()})
    expected = {name:r['conference'] for name,r in clubs.items()}
    found = ({name:r['conference'] for name,r in places.items()} if spec.season==FIRST
             else discover(spec, read))
    if found != expected:
        raise ValueError('Review changed membership against the approved season roster')
    now = datetime.now(timezone.utc)
    games, skipped = [], []

    def exclude(g, reason):
        skipped.append((*astuple(g), reason))

    for conf in conferences:
        page = read(spec.league + conf.lower())
        for g in league_results(page, conf, places, spec):
            if g.time > now or (spec.season==FIRST and g.kickoff[:10] == DISPUTED.get(g.match_id.split("__")[-1])):
                exclude(g, "future or disputed date")
            else:
                games.append(g)
    if spec.season==FIRST and set(replay(games)) != set(places):
        raise ValueError("League and Tracker team lists disagree")

    if not spec.fest:
        return games, skipped
    url = FEST+spec.age
    data = json.loads(read(url))
    if data["event"]["year"] != spec.year or data["age"] != spec.age:
        raise ValueError("Unexpected Fest season or age")
    bracket = next(b for b in data["brackets"] if b["nick"] == spec.fest["bracket"])
    fixtures = [m for group in bracket["groups"] for m in group["matches"]]
    if len({m["id"] for m in fixtures}) != bracket["matchCount"]:
        raise ValueError("Check Fest group structure")
    for m in fixtures:
        home, away = m["home"], m["away"]
        a, b = m["homeScore"], m["awayScore"]
        utc = datetime.fromisoformat(m["startTime"].replace("Z", "+00:00"))
        local = utc.astimezone(ZoneInfo(spec.fest["zone"]))
        hc = places.get(home, {}).get("conference", "") if m["homeDiv"] == "hd" else ""
        ac = places.get(away, {}).get("conference", "") if m["awayDiv"] == "hd" else ""
        row = (f"fest__{m['id']}", local.isoformat(), home, away, a, b,
               "neutral", "Fest", hc, ac, url)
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


def refresh(read=fetch, spec=BASELINE):
    pages = {}

    def cached(url):
        if url not in pages:
            pages[url] = read(url)
        return pages[url]

    games, skipped = collect(cached, spec)
    check_games(spec, games, roster(spec))
    path = spec.folder/'results.csv'
    if path.exists():
        read_season(spec)
    if len({g.match_id for g in games})!=len(games):
        raise ValueError('Duplicate match IDs in the feed')
    if not games:
        raise ValueError('No verified scores yet. Existing files left intact.')
    now = datetime.now(timezone.utc)
    fixtures = []
    for url, page in pages.items():
        if not url.startswith(spec.league):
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
    append(games, path)
    for name, header, records in [
        ("results.excluded.csv", [f.name for f in fields(Game)]+["reason"], skipped),
        ("fixtures.csv", ["match_id","date","home","away","source_url"], sorted(fixtures,key=lambda r:r[1]))]:
        with path.with_name(name).open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(records)
    meta = dict(retrieved=now.isoformat(), fest_timestamp=json.loads(pages[FEST+spec.age])["updatedAt"] if spec.fest else None,
                games=len(games), results_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                sources=list(pages))
    meta.update(season=spec.season, age=spec.age)
    path.with_name("sources.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    refresh(spec=select(refresh=True))
