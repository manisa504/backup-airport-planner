"""Write site/data.js: one evening in San Diego from the raw files, and the test results from the reports. Run: python site/build_data.py"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
HOME = pd.Timestamp("2025-10-30 07:00")  # midnight in San Diego, in UTC
CITY = {"LAX": "Los Angeles", "PHX": "Phoenix", "LAS": "Las Vegas", "ONT": "Ontario", "SMF": "Sacramento"}

r = pd.read_csv(ROOT / "data/metar/2025-07.csv.gz", usecols=["station", "valid", "vsby"], low_memory=False)
r = r[(r.station == "SAN") & (r.valid >= "2025-10-30 23:00") & (r.valid <= "2025-10-31 07:00")]
sight = [[int((pd.Timestamp(v) - HOME).total_seconds() // 60), float(m)] for v, m in zip(r.valid, r.vsby)]

f = pd.read_parquet(ROOT / "data/work/flights.parquet", filters=[("Dest", "==", "SAN"), ("FlightDate", "in", ["2025-10-30", "2025-10-31"])])
f["m"] = f.arrive - (HOME - pd.Timestamp("2022-01-01")).total_seconds() / 60
f = f[(f.m >= 1020) & (f.m < 1440)].sort_values(["m", "Reporting_Airline", "Flight_Number_Reporting_Airline"])
flights = [[int(m), CITY[a] if d else 0] for m, d, a in zip(f.m, f.Diverted, f.Div1Airport)]

day = json.loads((ROOT / "web/data/2025-10-30.json").read_text())
case = next(c for c in day["cases"] if c["a"] == "SAN" and c["k"] == 5 and c["h"] == 4)
s = pd.read_parquet(ROOT / "data/work/scored-test.parquet", filters=[("airport", "==", "SAN")])
t = (pd.Timestamp("2025-10-31") - pd.Timestamp("2022-01-01")).total_seconds() / 60
one = s[(s.t == t) & (s.lead == 240)].iloc[0]
shares = json.loads((ROOT / "reports/shares.json").read_text())
out = {"sight": sight, "flights": flights, "chance": case["p"], "guidance": round(float(one.guidance), 4), "backup": case["backups"][0], "group": [case["n"], case["dv"]],
       "shares": [[x["share"], x["right"], x["found"]] for x in shares["shares"]]}
(ROOT / "site/data.js").write_text("export default " + json.dumps(out, separators=(",", ":")) + ";\n")
late = [x for x in flights if 1200 <= x[0] < 1380]
print({k: v for k, v in out.items() if k not in ("sight", "flights", "shares")}, len(flights), "flights,", sum(1 for x in flights if x[1]), "diverted; from 8 to 11 pm", len(late), sum(1 for x in late if x[1]))
