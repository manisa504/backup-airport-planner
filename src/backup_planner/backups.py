"""Backup airports near a destination and the choice between them."""
import csv
import math
from functools import lru_cache

from .airports import ALL

REACH, SAFE = 350, 0.05  # nautical miles, and the highest chance of bad weather for the nearest airport to be put first


@lru_cache
def positions(path="data/airports.csv"):
    with open(path, encoding="utf-8") as f:
        return {r["iata_code"]: (float(r["latitude_deg"]), float(r["longitude_deg"])) for r in csv.DictReader(f) if r["iata_code"] in ALL and r["type"] != "closed"}


def miles(a, b):
    (p, q), (r, s) = positions()[a], positions()[b]
    p, q, r, s = map(math.radians, (p, q, r, s))
    return 3440.065 * 2 * math.asin(math.sqrt(math.sin((r - p) / 2) ** 2 + math.cos(p) * math.cos(r) * math.sin((s - q) / 2) ** 2))


@lru_cache
def near(airport):
    return sorted((round(miles(airport, b), 1), b) for b in ALL if b != airport and miles(airport, b) <= REACH)


def order(options):
    """Options are (miles, airport, chance). The nearest one with a chance of at most 5% comes first, or the lowest chance when none is that good."""
    good = sorted(o for o in options if o[2] <= SAFE)
    return good + sorted((o for o in options if o[2] > SAFE), key=lambda o: (o[2], o[0]))
