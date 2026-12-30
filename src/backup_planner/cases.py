"""Build the cases: one destination, one decision time, one arrival time, and the facts that were known at the decision time.

Run: python -m backup_planner.cases
Times are minutes after 2022-01-01 00:00 UTC.
"""
import ast
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from .airports import ALL
from .backups import near

START, STOP = pd.Timestamp("2022-01-01"), pd.Timestamp("2026-11-01")
CEILING, VISIBILITY, OPEN = 2000, 3, 25000  # the planning limit, and the value for no ceiling
STEP, LEADS = 180, (120, 240, 360, 480)
DELAY, RUN_AGE = 10, 90  # minutes until a report or forecast is used, and the age of the LAMP run
REPORT = ["ceiling", "visibility", "spread", "wind", "gust", "pressure", "rain", "direction", "temperature", "cloud", "fog", "wet"]
NOW = [f"{x}_now" for x in REPORT] + ["ceiling_3h_ago", "visibility_3h_ago", "spread_change", "pressure_change", "low_reports_24h", "low_reports_3h", "ceiling_1h_ago", "visibility_1h_ago", "low_yesterday"]
FORECAST = ["forecast_ceiling", "forecast_visibility", "forecast_cloud", "forecast_wind", "previous_ceiling", "previous_visibility", "previous_cloud", "forecast_age", "forecast_amended", "main_ceiling", "main_visibility"]
GUIDANCE = ["lamp_ceiling", "lamp_visibility", "lamp_ceiling_if_rain", "lamp_visibility_if_rain"]
LAMP = [f"{g}{x}" for x in ("_before", "_at", "_after", "_last_run") for g in GUIDANCE[:2]]
NEARBY = ["nearby_low_now", "nearby_poor_forecast", "nearby_lamp_ceiling", "nearby_lamp_visibility", "nearest_ceiling_now"]
PLACE = ["airport_code", "lead", "arrival_hour", "month"]
FACTS = PLACE + NOW + FORECAST + GUIDANCE + LAMP + NEARBY


def minutes(s):
    return ((pd.to_datetime(s, format="mixed") - START).dt.total_seconds() / 60).to_numpy()


REPORT_COLUMNS = ["station", "valid", "tmpf", "dwpf", "drct", "sknt", "gust", "vsby", "alti", "p01i", "wxcodes"] + [f"sky{k}{i}" for k in "cl" for i in range(1, 5)]
FORECAST_COLUMNS = ["station", "valid", "fx_valid", "fx_valid_end", "is_tempo", "sknt", "visibility", "skyc", "skyl", "ftype", "is_amendment", "product_id"]


def read_reports(folder="data/metar"):
    return report_table(pd.concat([pd.read_csv(f, usecols=REPORT_COLUMNS, low_memory=False) for f in sorted(Path(folder).glob("*.csv.gz"))], ignore_index=True))


def report_table(d):
    """One row for each airport report, from the columns of the archive."""
    ceiling, cloud, sky = np.full(len(d), float(OPEN)), np.full(len(d), float(OPEN)), np.zeros(len(d), bool)
    for i in range(1, 5):
        cover, height = d[f"skyc{i}"].fillna("").astype(str).str.strip(), pd.to_numeric(d[f"skyl{i}"], errors="coerce").to_numpy(float)
        sky |= (cover != "").to_numpy(bool)
        ceiling = np.where(cover.isin(["BKN", "OVC", "VV"]).to_numpy(bool) & ~np.isnan(height), np.fmin(ceiling, height), ceiling)
        cloud = np.where(cover.isin(["FEW", "SCT", "BKN", "OVC", "VV"]).to_numpy(bool) & ~np.isnan(height), np.fmin(cloud, height), cloud)
    weather = d.wxcodes.fillna("").astype(str)
    n = lambda c: pd.to_numeric(d[c], errors="coerce").to_numpy(float)
    out = pd.DataFrame({"airport": d.station.astype(str), "at": minutes(d.valid), "ceiling": np.where(sky, ceiling, np.nan), "visibility": n("vsby"), "spread": n("tmpf") - n("dwpf"), "wind": n("sknt"),
                        "gust": np.nan_to_num(n("gust")), "pressure": n("alti"), "rain": np.nan_to_num(n("p01i")), "direction": n("drct"), "temperature": n("tmpf"), "cloud": cloud,
                        "fog": weather.str.contains("BR|FG|HZ").astype(float), "wet": weather.str.contains("RA|DZ|SN|TS|PL").astype(float)})
    out = out[~(out.ceiling.isna() & out.visibility.isna())]
    out["low"] = ((out.ceiling < CEILING) | (out.visibility < VISIBILITY)).astype(int)
    return out.drop_duplicates(["airport", "at"], keep="last").sort_values(["airport", "at"], kind="stable").reset_index(drop=True)


def layers(cover, height):
    """The lowest broken or overcast layer and the lowest cloud of any kind."""
    pairs = [(c, float(h)) for c, h in zip(ast.literal_eval(cover), ast.literal_eval(height)) if h is not None]
    return min([h for c, h in pairs if c in ("BKN", "OVC", "VV")] + [OPEN]), min([h for c, h in pairs if c in ("FEW", "SCT", "BKN", "OVC", "VV")] + [OPEN])


def read_forecasts(folder="data/taf"):
    return forecast_table(pd.concat([pd.read_csv(f, usecols=FORECAST_COLUMNS, low_memory=False) for f in sorted(Path(folder).glob("*.csv.gz"))], ignore_index=True))


def forecast_table(d):
    """One row for each part of each forecast, from the columns of the archive."""
    d = d.drop_duplicates()
    sky = d[["skyc", "skyl"]].drop_duplicates()
    sky[["ceiling", "cloud"]] = [layers(*r) for r in sky.itertuples(index=False)]
    d = d.merge(sky, on=["skyc", "skyl"], how="left")
    # A temporary or probable group has its own end. It adds to the main forecast and never replaces it.
    part = d.fx_valid_end.notna() | d.is_tempo.astype(str).eq("True") | d.ftype.astype(str).str.contains("Prob|Tempo", case=False)
    out = pd.DataFrame({"airport": d.station.str[-3:], "issued": minutes(d.valid), "start": minutes(d.fx_valid), "end": minutes(d.fx_valid_end), "part": part, "ceiling": d.ceiling.astype(float),
                        "visibility": d.visibility.fillna(6.01), "cloud": d.cloud.astype(float), "wind": d.sknt.fillna(0.0), "amended": d.is_amendment.astype(str).eq("True"), "product": d.product_id})
    return out.sort_values(["airport", "issued", "product", "start"], kind="stable").reset_index(drop=True)


def read_guidance(folder="data/lamp"):
    return guidance_table(pd.concat([pd.read_parquet(f) for f in sorted(Path(folder).glob("*.parquet"))], ignore_index=True))


def guidance_table(d):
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
        base = self.v[np.where(main & (start > a) & (start < b))[0].tolist() + [before[-1]]]
        return g[:, 2].min(), g[:, 3].min(), g[:, 4].min(), g[:, 5].max(), base[:, 2].min(), base[:, 3].min()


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
        k, old, hour = (int(np.searchsorted(self.at, t - DELAY - back, "right")) - 1 for back in (0, 180, 60))
        if old < 0 or t - self.at[k] > 100:
            return None
        x, y = self.reports[k], self.reports[old]
        low = [self.low[k + 1] - self.low[np.searchsorted(self.at, t - back)] for back in (1440, 180)]
        return [*x, y[0], y[1], x[2] - y[2], x[5] - y[5], *low, self.reports[hour][0], self.reports[hour][1]]

    def yesterday(self, t, v):
        """Reports below the limit in the same two hours of the day before the arrival. They are all older than the decision time."""
        a, b = np.searchsorted(self.at, v - 1500), np.searchsorted(self.at, min(v - 1380, t - DELAY), "right")
        return self.low[b] - self.low[a]

    def lamp(self, t, v):
        """The guidance for the hours around the arrival, from the run that is 90 minutes old: the poorest values, the values of each hour, and the poorest of the run before."""
        rows = [self.guidance.get((t - RUN_AGE, v + h)) for h in (-60, 0, 60)]
        if any(r is None for r in rows):
            return None
        last = [r for r in (self.guidance.get((t - RUN_AGE - STEP, v + h)) for h in (-60, 0, 60)) if r is not None]
        return [*np.min(rows, 0), *rows[0][:2], *rows[1][:2], *rows[2][:2], *(np.min(last, 0)[:2] if last else (np.nan, np.nan))]

    def view(self, t, lead):
        """What the neighbors of this airport may use: the last report, the forecast and the guidance."""
        pair, k = self.forecast(t), int(np.searchsorted(self.at, t - DELAY, "right")) - 1
        x = pair[0].worst(t + lead - 60, t + lead + 60) if pair else None
        lamp = self.lamp(t, t + lead)
        return (self.reports[k][0], self.reports[k][1], float(x[0] < CEILING or x[1] < VISIBILITY) if x else np.nan, *(lamp[:2] if lamp else (np.nan, np.nan))) if k >= 0 else (np.nan,) * 5

    def case(self, t, lead):
        """The facts of one airport alone, or None when a source is missing or the rule already asks for an alternate."""
        v, pair = t + lead, self.forecast(t)
        if pair is None:
            return None
        new, old = pair[0].worst(v - 60, v + 60), pair[1].worst(v - 60, v + 60)
        if new is None or new[0] < CEILING or new[1] < VISIBILITY:
            return None
        now, lamp = self.now(t), self.lamp(t, v)
        if now is None or lamp is None:
            return None
        return [*now, self.yesterday(t, v), *new[:4], *(old[:3] if old else (np.nan,) * 3), t - pair[0].issued, pair[0].amended, *new[4:], *lamp]

    def outcome(self, v):
        """1 when a report from one hour before to one hour after v is below the limit, or None with fewer than two reports."""
        a, b = np.searchsorted(self.at, v - 60), np.searchsorted(self.at, v + 60, "right")
        return None if b - a < 2 else int(self.low[b] - self.low[a] > 0)


class Network:
    """All airports together. A case also uses what the six nearest airports report and expect."""

    def __init__(self, airports):
        self.airports, self.seen = airports, {}

    def nearby(self, name, t, lead):
        views = []
        for _, b in near(name)[:6]:
            if (b, t, lead) not in self.seen:
                self.seen[b, t, lead] = self.airports[b].view(t, lead)
            views.append(self.seen[b, t, lead])
        x = np.array(views)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # a column without any value gives NaN, and the trees accept it
            return [np.mean((x[:, 0] < CEILING) | (x[:, 1] < VISIBILITY)), *np.nanmean(x[:, 2:5], 0), x[0, 0]]

    def case(self, name, t, lead):
        facts = self.airports[name].case(t, lead)
        if facts is None:
            return None
        when = START + pd.Timedelta(minutes=t + lead)
        return [ALL.index(name), lead, when.hour, when.month, *facts, *self.nearby(name, t, lead)]


def build(network, first=1440, last=None):
    last = last or (STOP - START).total_seconds() / 60 - 600
    rows = []
    for t in np.arange(first, last + 1, STEP):
        network.seen.clear()
        for lead in LEADS:
            for name, a in network.airports.items():
                bad = a.outcome(t + lead)
                facts = network.case(name, t, lead) if bad is not None else None
                if facts:
                    rows.append(np.array([ALL.index(name), t, bad, *facts], np.float32))
        if t % 144000 == 0:
            print(START + pd.Timedelta(minutes=t), len(rows), flush=True)
    d = pd.DataFrame(np.array(rows), columns=["airport", "t", "bad"] + FACTS)
    d["airport"], d["bad"], d["t"] = d.airport.map(lambda k: ALL[int(k)]), d.bad.astype(int), d.t.astype(float)
    d["date"] = (START + pd.to_timedelta(d.t + d.lead, unit="min")).dt.strftime("%Y-%m-%d")
    return d


def network(r, f, g):
    return Network({a: Airport(r[r.airport == a], f[f.airport == a], g[g.airport == a]) for a in ALL})


def load():
    return network(read_reports(), read_forecasts(), read_guidance())


if __name__ == "__main__":
    Path("data/work").mkdir(parents=True, exist_ok=True)
    out = build(load())
    out.to_parquet("data/work/cases.parquet", index=False)
    print(len(out), "cases,", int(out.bad.sum()), "bad", file=sys.stderr)
