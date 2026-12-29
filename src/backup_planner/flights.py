"""Airline flights to the 30 destinations, with planned times in UTC, from the monthly BTS files in data/raw.

Run: python -m backup_planner.flights
A flight takes the newest decision time that is at least one hour before its planned departure.
"""
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .airports import DESTINATIONS, ZONE
from .cases import LEADS, START, STEP

USE = ["FlightDate", "Reporting_Airline", "Flight_Number_Reporting_Airline", "Origin", "Dest", "CRSDepTime", "CRSArrTime", "CRSElapsedTime", "Distance", "Cancelled", "Diverted", "DivReachedDest", "DivArrDelay", "Div1Airport"]


def clock(x):
    return (x // 100 * 60 + x % 100).astype(int)


def month(path):
    with zipfile.ZipFile(path) as z, z.open(next(n for n in z.namelist() if n.endswith(".csv"))) as f:
        d = pd.read_csv(f, usecols=USE, low_memory=False)
    d = d[d.Dest.isin(DESTINATIONS) & (d.Cancelled == 0) & d.CRSElapsedTime.notna()].copy()
    # The planned arrival is a local clock time. It belongs to the next day when it is much earlier than the departure.
    late = clock(d.CRSArrTime) < clock(d.CRSDepTime) - 180
    local = pd.to_datetime(d.FlightDate) + pd.to_timedelta(clock(d.CRSArrTime) + 1440 * late, unit="min")
    arrive = pd.Series(pd.NaT, index=d.index, dtype="datetime64[ns]")
    for zone in set(ZONE[a] for a in DESTINATIONS):
        k = d.Dest.map(ZONE) == zone
        arrive[k] = local[k].dt.tz_localize(zone, ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC").dt.tz_localize(None)
    d["arrive"] = (arrive - START).dt.total_seconds() / 60
    d["depart"] = d.arrive - d.CRSElapsedTime
    d["t"] = np.floor((d.depart - 60) / STEP) * STEP
    d["lead"] = np.round((d.arrive - d.t) / 120) * 120
    return d[d.lead.isin(LEADS)].drop(columns=["Cancelled", "CRSElapsedTime"])


if __name__ == "__main__":
    files = [f for f in sorted(Path("data/raw").glob("*.zip")) if f.stem >= "202506"]
    with ProcessPoolExecutor(3) as pool:
        d = pd.concat(pool.map(month, files), ignore_index=True)
    d.to_parquet("data/work/flights.parquet", index=False)
    print(len(d), "flights,", int(d.Diverted.sum()), "diverted")
