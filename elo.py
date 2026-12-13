"""Replay the dated result ledger. Python 3.10+, standard library only."""
import argparse
import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

DATA = Path(__file__).with_name("results.csv")
NW = "Northwest"


@dataclass(frozen=True)
class Game:
    match_id: str
    kickoff: str
    home: str
    away: str
    home_goals: int
    away_goals: int
    venue_type: str
    competition: str
    home_conf: str
    away_conf: str
    source_url: str

    @property
    def time(self):
        return datetime.fromisoformat(self.kickoff)

    def __post_init__(self):
        if (self.time.utcoffset() is None or self.home == self.away
                or min(self.home_goals, self.away_goals) < 0
                or self.venue_type not in ("home", "neutral")
                or self.competition not in ("league", "Fest")
                or not all((self.match_id, self.home, self.away, self.home_conf,
                            self.away_conf, self.source_url))):
            raise ValueError(f"Invalid game: {self}")


def load(path=DATA):
    games = []
    with path.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            for key in ("home_goals", "away_goals"):
                row[key] = int(row[key])
            games.append(Game(**row))
    if len({g.match_id for g in games}) != len(games):
        raise ValueError("Duplicate match ID")
    return sorted(games, key=lambda g: (g.time, g.match_id))


def expected(diff):
    return 1 / (1 + 10 ** (-diff / 400))


def multiplier(n):
    if n <= 1:
        return 1
    return 1.5 if n == 2 else (11 + n) / 8


@dataclass
class Team:
    conference: str
    rating: float = 1500
    played: int = 0
    last: float = 0
    w: int = 0
    d: int = 0
    l: int = 0
    gf: int = 0
    ga: int = 0
    homes: int = 0
    opposition: float = 0
    venue: float = 0
    margin: float = 0
    fest: float = 0

    @property
    def league_games(self):
        return self.w + self.d + self.l

    @property
    def ppg(self):
        return (3 * self.w + self.d) / self.league_games


def update(teams, g, league_k=30, cross_k=40, advantage=60, margins=True):
    for name, conf in ((g.home, g.home_conf), (g.away, g.away_conf)):
        if teams.setdefault(name, Team(conf)).conference != conf:
            raise ValueError(f"Conflicting conferences for {name}")
    home, away = teams[g.home], teams[g.away]
    diff = home.rating - away.rating
    p = expected(diff + (advantage if g.venue_type == "home" else 0))
    k = cross_k if g.home_conf != g.away_conf else league_k
    n = g.home_goals - g.away_goals
    actual = 1 if n > 0 else 0.5 if n == 0 else 0
    base = k * (actual - p)
    delta = base * (multiplier(abs(n)) if margins else 1)
    for t, sign in ((home, 1), (away, -1)):
        t.played += 1
        t.last = sign * delta
        t.rating += t.last
        if g.competition == "Fest":
            t.fest += t.last
            continue
        t.w += sign * n > 0
        t.d += n == 0
        t.l += sign * n < 0
        t.gf += g.home_goals if sign == 1 else g.away_goals
        t.ga += g.away_goals if sign == 1 else g.home_goals
        t.homes += sign == 1 and g.venue_type == "home"
        # Split the update above K(actual - .5) at the real pregame ratings.
        t.opposition += sign * k * (0.5 - expected(diff))
        t.venue += sign * k * (expected(diff) - p)
        t.margin += sign * (delta - base)


def replay(games, league_k=30, cross_k=40, advantage=60, margins=True):
    teams = {}
    for g in sorted(games, key=lambda g: (g.time, g.match_id)):
        update(teams, g, league_k, cross_k, advantage, margins)
    return dict(sorted(teams.items(), key=lambda item: (-item[1].rating, item[0])))


def compare(teams):
    names = [n for n, t in teams.items() if t.conference == NW and t.league_games]
    def points_key(n):
        t = teams[n]
        return -t.ppg, (t.ga - t.gf) / t.league_games, n
    order = sorted(names, key=points_key)
    print("Northwest • league PPG vs Elo • positive shift = higher in Elo")
    print(f"{'Team':31}  PPG  Rank Elo# Shift    Elo   W-D-L   H/A   OppΔ  SiteΔ   GDΔ   FestΔ")
    for rank, name in enumerate(names, 1):
        t = teams[name]
        pos = order.index(name) + 1
        print(f"{name:31} {t.ppg:5.3f} {pos:4} {rank:4} {pos-rank:+5} {t.rating:7.1f}"
              f" {t.w:2}-{t.d}-{t.l:<2} {t.homes:2}/{t.league_games-t.homes:<2}"
              f" {t.opposition:+6.1f} {t.venue:+6.1f} {t.margin:+6.1f} {t.fest:+7.1f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--as-of", type=datetime.fromisoformat, metavar="YYYY-MM-DD")
    parser.add_argument("--league-only", action="store_true")
    parser.add_argument("--compare", action="store_true")
    parser.add_argument("--league-k", type=float, default=30)
    parser.add_argument("--cross-k", type=float, default=40)
    parser.add_argument("--home", type=float, default=60)
    parser.add_argument("--no-g", action="store_true")
    args = parser.parse_args()
    games = [g for g in load(args.data)
             if (not args.as_of or g.time.date() <= args.as_of.date())
             and (not args.league_only or g.competition == "league")]
    teams = replay(games, args.league_k, args.cross_k, args.home, not args.no_g)
    if args.compare:
        compare(teams)
        return
    print("MLS NEXT U13 Homegrown • provisional national ratings")
    print(f"{'Team':38} {'Conference':14}    Elo  GP    Last")
    for name, t in teams.items():
        print(f"{name:38} {t.conference:14} {t.rating:6.1f} {t.played:3} {t.last:+7.2f}")


if __name__ == "__main__":
    main()
