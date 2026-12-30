"""Prepare the cloud test: the trained model, and one past day cut into the files that the system would have received.

Run: python -m backup_planner.live_day 2026-07-16
The replay "clean" holds every file. In "faults", the guidance for 15:00 UTC is missing and the forecast file before 21:00 UTC is damaged.
"""
import gzip
import io
import pickle
import sys
from pathlib import Path

import pandas as pd

from .airports import ALL
from .cases import FORECAST_COLUMNS, REPORT_COLUMNS
from .evaluate import PERIODS
from .live import Folder, STAMP
from .model import methods


def train(path="live/model.pkl"):
    a, b, _, _ = PERIODS["test"]
    d = pd.read_parquet("data/work/cases.parquet")
    with open(path, "wb") as f:
        pickle.dump(methods()["model"].fit(d[d.date.between(a, b)]).m, f)


def cut(day):
    """Yield (name, bytes) for each file, in the order of arrival."""
    first, half = pd.Timestamp(day) + pd.Timedelta(hours=9), f"{day[:4]}-{'01' if day[5:7] < '07' else '07'}"
    r = pd.read_csv(f"data/metar/{half}.csv.gz", usecols=REPORT_COLUMNS, low_memory=False).assign(at=lambda x: pd.to_datetime(x.valid))
    f = pd.read_csv(f"data/taf/{half}.csv.gz", usecols=FORECAST_COLUMNS, low_memory=False).assign(at=lambda x: pd.to_datetime(x.valid, format="mixed"))
    table = lambda d: gzip.compress(d.drop(columns="at").to_csv(index=False).encode(), mtime=0)
    hours = pd.date_range(first - pd.Timedelta(hours=26), first + pd.Timedelta(hours=21), freq="h")
    moments = sorted([h - pd.Timedelta(minutes=10) for h in hours] + [h + pd.Timedelta(minutes=1) for h in pd.date_range(first, periods=8, freq="3h")])
    for i, m in enumerate(moments):
        known = m - pd.Timedelta(minutes=4)  # a report arrives about four minutes after it is made
        yield f"reports/{m:{STAMP}}-0.gz", table(r[(r["at"] > m - pd.Timedelta(hours=27 if i == 0 else 3)) & (r["at"] <= known)])
        x = f[(f["at"] > m - pd.Timedelta(hours=12)) & (f["at"] <= known)]
        newest = x["at"] == x.groupby("station")["at"].transform("max")
        yield f"forecasts/{m:{STAMP}}.gz", table(x if i == 0 else x[newest | (x["at"] > m - pd.Timedelta(hours=1))])
    for h in pd.date_range(first - pd.Timedelta(hours=3), periods=9, freq="3h"):
        run = h - pd.Timedelta(minutes=90)
        g = pd.read_parquet(f"data/lamp/{run:%Y%m-%H%M}.parquet")
        body = io.BytesIO()
        g[(g.run == run) & g.airport.isin(ALL)].to_parquet(body, index=False)
        yield f"guidance/{run:%Y%m%dT%H%M}-{run + pd.Timedelta(minutes=20):{STAMP}}.gz", gzip.compress(body.getvalue(), mtime=0)


def main(day):
    s, compact = Folder(), day.replace("-", "")
    for name, body in cut(day):
        s.keep(f"clean/{name}", body)
        s.keep(f"twice/{name}", body)
        if f"guidance/{compact}T1330" in name:
            continue
        s.keep(f"faults/{name}", body[: len(body) // 2] if name in (f"forecasts/{compact}T205000.gz", f"forecasts/{compact}T210100.gz") else body)
    print({k: len(s.names(k)) for k in ("clean", "twice", "faults")})


if __name__ == "__main__":
    if not Path("live/model.pkl").exists():
        train()
    main(sys.argv[1])
