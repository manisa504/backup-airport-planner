"""Build the cases: one destination, one decision time, one arrival time, and the facts that were known at the decision time.

Run: python -m backup_planner.cases
Times are minutes after 2022-01-01 00:00 UTC.
"""
import ast
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .airports import ALL

START, STOP = pd.Timestamp("2022-01-01"), pd.Timestamp("2026-11-01")
CEILING, VISIBILITY, OPEN = 2000, 3, 25000  # the planning limit, and the value for no ceiling
STEP, LEADS = 180, (120, 240, 360, 480)
DELAY, RUN_AGE = 10, 90  # minutes until a report or forecast is used, and the age of the LAMP run
REPORT = ["ceiling", "visibility", "spread", "wind", "gust", "pressure", "rain", "direction", "temperature"]
NOW = [f"{x}_now" for x in REPORT] + ["ceiling_3h_ago", "visibility_3h_ago", "spread_change", "pressure_change", "low_reports_24h", "low_reports_3h"]
FORECAST = ["forecast_ceiling", "forecast_visibility", "forecast_cloud", "forecast_wind", "previous_ceiling", "previous_visibility", "previous_cloud", "forecast_age", "forecast_amended"]
GUIDANCE = ["lamp_ceiling", "lamp_visibility", "lamp_ceiling_if_rain", "lamp_visibility_if_rain"]
PLACE = ["airport_code", "lead", "arrival_hour", "month"]
FACTS = PLACE + NOW + FORECAST + GUIDANCE


def minutes(s):
    return ((pd.to_datetime(s, format="mixed") - START).dt.total_seconds() / 60).to_numpy()


def read_reports(folder="data/metar"):
    use = ["station", "valid", "tmpf", "dwpf", "drct", "sknt", "gust", "vsby", "alti", "p01i"] + [f"sky{k}{i}" for k in "cl" for i in range(1, 5)]
    d = pd.concat([pd.read_csv(f, usecols=use, low_memory=False) for f in sorted(Path(folder).glob("*.csv.gz"))], ignore_index=True)
    ceiling, sky = np.full(len(d), float(OPEN)), np.zeros(len(d), bool)
    for i in range(1, 5):
        cover, height = d[f"skyc{i}"].astype("string").str.strip().fillna(""), pd.to_numeric(d[f"skyl{i}"], errors="coerce").to_numpy(float)
        sky |= (cover != "").to_numpy()
        ceiling = np.where(cover.isin(["BKN", "OVC", "VV"]).to_numpy() & ~np.isnan(height), np.fmin(ceiling, height), ceiling)
    n = lambda c: pd.to_numeric(d[c], errors="coerce").to_numpy(float)
    out = pd.DataFrame({"airport": d.station.astype(str), "at": minutes(d.valid), "ceiling": np.where(sky, ceiling, np.nan), "visibility": n("vsby"), "spread": n("tmpf") - n("dwpf"), "wind": n("sknt"),
                        "gust": np.nan_to_num(n("gust")), "pressure": n("alti"), "rain": np.nan_to_num(n("p01i")), "direction": n("drct"), "temperature": n("tmpf")})
    out = out[~(out.ceiling.isna() & out.visibility.isna())]
    out["low"] = ((out.ceiling < CEILING) | (out.visibility < VISIBILITY)).astype(int)
    return out.drop_duplicates(["airport", "at"], keep="last").sort_values(["airport", "at"], kind="stable").reset_index(drop=True)


def layers(cover, height):
    """The lowest broken or overcast layer and the lowest cloud of any kind."""
    pairs = [(c, float(h)) for c, h in zip(ast.literal_eval(cover), ast.literal_eval(height)) if h is not None]
    return min([h for c, h in pairs if c in ("BKN", "OVC", "VV")] + [OPEN]), min([h for c, h in pairs if c in ("FEW", "SCT", "BKN", "OVC", "VV")] + [OPEN])


def read_forecasts(folder="data/taf"):
    use = ["station", "valid", "fx_valid", "fx_valid_end", "is_tempo", "sknt", "visibility", "skyc", "skyl", "ftype", "is_amendment", "product_id"]
    d = pd.concat([pd.read_csv(f, usecols=use, low_memory=False) for f in sorted(Path(folder).glob("*.csv.gz"))], ignore_index=True).drop_duplicates()
    sky = d[["skyc", "skyl"]].drop_duplicates()
    sky[["ceiling", "cloud"]] = [layers(*r) for r in sky.itertuples(index=False)]
    d = d.merge(sky, on=["skyc", "skyl"], how="left")
    # A temporary or probable group has its own end. It adds to the main forecast and never replaces it.
    part = d.fx_valid_end.notna() | d.is_tempo.astype(str).eq("True") | d.ftype.astype(str).str.contains("Prob|Tempo", case=False)
    out = pd.DataFrame({"airport": d.station.str[-3:], "issued": minutes(d.valid), "start": minutes(d.fx_valid), "end": minutes(d.fx_valid_end), "part": part, "ceiling": d.ceiling.astype(float),
                        "visibility": d.visibility.fillna(6.01), "cloud": d.cloud.astype(float), "wind": d.sknt.fillna(0.0), "amended": d.is_amendment.astype(str).eq("True"), "product": d.product_id})
    return out.sort_values(["airport", "issued", "product", "start"], kind="stable").reset_index(drop=True)


def read_guidance(folder="data/lamp"):
    d = pd.concat([pd.read_parquet(f) for f in sorted(Path(folder).glob("*.parquet"))], ignore_index=True)
    out = pd.DataFrame({"airport": d.airport, "run": minutes(d.run), "valid": minutes(d.run.dt.floor("h")) + 60 * d.step})
    for new, old in zip(GUIDANCE, ("cig", "vis", "ccg", "cvs")):
        out[new] = pd.to_numeric(d[old], errors="coerce")
    return out.drop_duplicates(["airport", "run", "valid"], keep="last")


class Forecast:
    """One issued forecast. `worst` reads the poorest conditions between two times, temporary and probable groups included."""

    def __init__(self, rows):
        self.issued, self.amended, self.part = float(rows.issued.iloc[0]), float(rows.amended.iloc[0]), rows.part.to_numpy(bool)
        self.v = rows[["start", "end", "ceiling", "visibility", "cloud", "wind"]].to_numpy(float)

    def worst(self, a, b):
        start, end, main = self.v[:, 0], self.v[:, 1], ~self.part
        use = np.where(main & (start > a) & (start < b))[0].tolist() + np.where(self.part & (start < b) & (end > a))[0].tolist()
        before = np.where(main & (start <= a))[0]
        if not len(before):
            return None
        g = self.v[use + [before[-1]]]
        return g[:, 2].min(), g[:, 3].min(), g[:, 4].min(), g[:, 5].max()


class Airport:
    """What is known about one airport. Every read takes a decision time and uses nothing newer."""

    def __init__(self, reports, forecasts, guidance):
        self.at, self.low = reports["at"].to_numpy(float), np.r_[0, np.cumsum(reports.low.to_numpy())]
        self.reports = reports[REPORT].to_numpy(float)
        self.forecasts = [Forecast(g) for _, g in forecasts.groupby(["issued", "product"], sort=True)]
        self.issued = np.array([f.issued for f in self.forecasts])
        self.guidance = {(r, v): x for r, v, x in zip(guidance.run, guidance.valid, guidance[GUIDANCE].to_numpy(float))}

    def forecast(self, t):
        j = int(np.searchsorted(self.issued, t - DELAY, "right")) - 1
        return (self.forecasts[j], self.forecasts[j - 1]) if j >= 1 and t - self.issued[j] <= 720 else None

    def now(self, t):
        k, old = (int(np.searchsorted(self.at, t - DELAY - back, "right")) - 1 for back in (0, 180))
        if old < 0 or t - self.at[k] > 100:
            return None
        x, y = self.reports[k], self.reports[old]
        low = [self.low[k + 1] - self.low[np.searchsorted(self.at, t - back)] for back in (1440, 180)]
        return [*x, y[0], y[1], x[2] - y[2], x[5] - y[5], *low]

    def lamp(self, t, v):
        """The poorest value from one hour before to one hour after the arrival, from the run that is 90 minutes old."""
        rows = [self.guidance.get((t - RUN_AGE, v + h)) for h in (-60, 0, 60)]
        return None if any(r is None for r in rows) else np.min(rows, 0)

    def case(self, t, lead):
        """The facts of one case, or None when a source is missing or the rule already asks for an alternate."""
        v, pair = t + lead, self.forecast(t)
        if pair is None:
            return None
        new, old = pair[0].worst(v - 60, v + 60), pair[1].worst(v - 60, v + 60)
        if new is None or new[0] < CEILING or new[1] < VISIBILITY:
            return None
        now, lamp = self.now(t), self.lamp(t, v)
        if now is None or lamp is None:
            return None
        return [*now, *new, *(old[:3] if old else (np.nan,) * 3), t - pair[0].issued, pair[0].amended, *lamp]

    def outcome(self, v):
        """1 when a report from one hour before to one hour after v is below the limit, or None with fewer than two reports."""
        a, b = np.searchsorted(self.at, v - 60), np.searchsorted(self.at, v + 60, "right")
        return None if b - a < 2 else int(self.low[b] - self.low[a] > 0)


def place(airport, t, lead):
    when = START + pd.Timedelta(minutes=t + lead)
    return [ALL.index(airport), lead, when.hour, when.month]


def build(airports, first=1440, last=None):
    last = last or (STOP - START).total_seconds() / 60 - 600
    rows = []
    for name, a in airports.items():
        for t in np.arange(first, last + 1, STEP):
            for lead in LEADS:
                facts = a.case(t, lead)
                bad = a.outcome(t + lead) if facts else None
                if bad is not None:
                    rows.append((name, t, bad, *place(name, t, lead), *facts))
        print(name, len(rows), flush=True)
    d = pd.DataFrame(rows, columns=["airport", "t", "bad"] + FACTS)
    d["date"] = (START + pd.to_timedelta(d.t + d.lead, unit="min")).dt.strftime("%Y-%m-%d")
    return d


def load():
    r, f, g = read_reports(), read_forecasts(), read_guidance()
    return {a: Airport(r[r.airport == a], f[f.airport == a], g[g.airport == a]) for a in ALL}


if __name__ == "__main__":
    Path("data/work").mkdir(parents=True, exist_ok=True)
    out = build(load())
    out.to_parquet("data/work/cases.parquet", index=False)
    print(len(out), "cases,", int(out.bad.sum()), "bad", file=sys.stderr)
