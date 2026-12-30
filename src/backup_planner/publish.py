"""Write the files of the web page: web/data/index.json and one file for each replay day.

Run: python -m backup_planner.publish
A fixed rule picks two days for each month of the test: the day with the most flagged flights and the middle day of the same ranking.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .airports import DESTINATIONS, ZONE
from .backups import near, order
from .cases import START
from .evaluate import weather

OUT, SHOWN = Path("web/data"), 0.10  # flights are listed one by one when their chance is inside the largest share the page offers
AIRLINES = {"9E": "Endeavor", "AA": "American", "AS": "Alaska", "B6": "JetBlue", "DL": "Delta", "F9": "Frontier", "G4": "Allegiant", "HA": "Hawaiian", "MQ": "Envoy", "NK": "Spirit", "OH": "PSA", "OO": "SkyWest", "UA": "United", "WN": "Southwest", "YV": "Mesa", "YX": "Republic"}


def number(x, digits=0):
    return None if pd.isna(x) else round(float(x), digits) if digits else int(round(float(x)))


def shares(f):
    """What each share of flights with backup fuel gives on the whole test period."""
    f = f.sort_values("model", ascending=False, kind="stable")
    found, turned, rows = f.bad.cumsum().to_numpy(), f.Diverted.cumsum().to_numpy(), []
    for s in range(1, 11):
        n = int(len(f) * s / 100)
        rows.append({"share": s, "cutoff": round(float(f.model.iloc[n - 1]), 4), "flights": n, "right": round(found[n - 1] / n, 4), "found": round(found[n - 1] / found[-1], 4), "diverted": int(turned[n - 1])})
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet("data/work/scored-test.parquet")
    f = pd.read_parquet("data/work/flights.parquet").merge(d[["airport", "t", "lead", "bad", "model"]], left_on=["Dest", "t", "lead"], right_on=["airport", "t", "lead"])
    table = shares(f)
    five, low = table[4]["cutoff"], table[-1]["cutoff"]
    # A replay day holds the eight decision times from 09:00 UTC to 06:00 UTC, which is early morning to night in the United States.
    f["day"] = (START + pd.to_timedelta(f.t - 540, unit="min")).dt.strftime("%Y-%m-%d")
    f["flag"] = f.model >= five
    days = f.groupby("day").agg(flights=("bad", "size"), flagged=("flag", "sum"), bad=("bad", "sum"), diverted=("Diverted", "sum"))
    days = days[(days.index > "2025-07-01") & (days.index < "2026-09-30")]
    chosen = []
    for _, g in days.groupby(days.index.str[:7]):
        rank = g.sort_values(["flagged", "flights"], ascending=False)
        chosen += [(rank.index[0], "most"), (rank.index[len(rank) // 2], "middle")]
    facts = ["airport", "t", "lead", "ceiling_now", "visibility_now", "forecast_ceiling", "forecast_visibility", "lamp_ceiling", "lamp_visibility", "forecast_age", "low_reports_3h"]
    x = pd.read_parquet("data/work/cases.parquet", columns=facts, filters=[("date", ">=", "2025-07-01")]).merge(d[["airport", "t", "lead", "bad", "model"]], on=["airport", "t", "lead"])
    chance = {(r.airport, r.t, r.lead): r.model for r in x.itertuples()}
    after, index = weather(), []
    for day, kind in sorted(chosen):
        first = (pd.Timestamp(day) - START).total_seconds() / 60 + 540
        today, cases = f[f.day == day], []
        groups = dict(list(today.groupby(["Dest", "t", "lead"])))
        for r in x[(x.t >= first) & (x.t < first + 1440) & x.airport.isin(DESTINATIONS)].itertuples():
            g = groups.get((r.airport, r.t, r.lead))
            if g is None:
                continue
            row = {"a": r.airport, "k": int((r.t - first) // 180), "h": int(r.lead // 60), "p": round(r.model, 4), "n": len(g), "bad": int(r.bad), "dv": int(g.Diverted.sum())}
            if r.model >= low or r.bad:
                row["seen"] = [number(r.ceiling_now), number(r.visibility_now, 1), number(r.forecast_ceiling), number(r.forecast_visibility, 1), number(r.lamp_ceiling), number(r.lamp_visibility), number(r.forecast_age), number(r.low_reports_3h)]
                options = order([(m, b, chance[(b, r.t, r.lead)]) for m, b in near(r.airport) if (b, r.t, r.lead) in chance])
                row["backups"] = [[b, number(m), round(p, 4), after[b].outcome(r.t + r.lead + 60)] for m, b, p in options[:4]]
                row["out"] = len(near(r.airport)) - len(options)  # neighbors whose own forecast is below the limit or missing
                row["f"] = [[c, int(n), o, int(v - r.t), int(q)] for c, n, o, v, q in g.sort_values("arrive")[["Reporting_Airline", "Flight_Number_Reporting_Airline", "Origin", "arrive", "Diverted"]].itertuples(index=False)]
            cases.append(row)
        w = days.loc[day]
        (OUT / f"{day}.json").write_text(json.dumps({"start": f"{day}T09:00:00Z", "cases": cases}, separators=(",", ":")))
        index.append({"date": day, "kind": kind, **{k: int(w[k]) for k in ("flights", "flagged", "bad", "diverted")}})
        print(day, kind, len(cases), "cases", (OUT / f"{day}.json").stat().st_size // 1024, "KB", dict(w), flush=True)
    results = json.loads(Path("reports/results.json").read_text())
    (OUT / "index.json").write_text(json.dumps({"days": index, "shares": table, "airlines": AIRLINES, "zones": ZONE, "results": results}, separators=(",", ":")))
    Path("reports/shares.json").write_text(json.dumps({"flights": len(f), "bad": int(f.bad.sum()), "diverted": int(f.Diverted.sum()), "shares": table}, indent=1) + "\n")
    print(json.dumps(table), sorted(set(f.Reporting_Airline) - set(AIRLINES)))


if __name__ == "__main__":
    main()
