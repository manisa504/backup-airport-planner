"""Compare saved replay answers with the locked test. Run: python -m backup_planner.live_check <folder with answers/ and runs/> 2026-07-16"""
import json
import sys
from pathlib import Path

import pandas as pd

from .cases import START

LIMIT = 1e-6


def rows(root, table, name):
    return pd.DataFrame([json.loads(x) for f in sorted((Path(root) / table).glob(f"{name}-*.jsonl")) for x in f.read_text().splitlines()])


def expected(day):
    d = pd.read_parquet("data/work/scored-test.parquet")
    first = (pd.Timestamp(day) - START).total_seconds() / 60 + 540
    d = d[(d.t >= first) & (d.t < first + 1440)]
    return d.assign(decision_time=(START + pd.to_timedelta(d.t, unit="min")).dt.strftime("%Y-%m-%dT%H:%M:%SZ"), lead_hours=(d.lead // 60).astype(int))


def compare(answers, want):
    key = ["airport", "decision_time", "lead_hours"]
    m = want.merge(answers, on=key, how="outer", indicator=True)
    both = m[m._merge == "both"]
    return {"expected": len(want), "answers": len(answers), "missing": int((m._merge == "left_only").sum()), "repeated": int(answers.duplicated(key).sum()), "largest_difference": float((both.model - both.chance).abs().max()),
            "without_answer": m[m._merge == "left_only"].groupby("decision_time").size().to_dict(), "extra": int((m._merge == "right_only").sum())}


if __name__ == "__main__":
    root, day = sys.argv[1:]
    for name in ("clean", "twice", "faults"):
        r = rows(root, "runs", name)
        print(name, json.dumps(compare(rows(root, "answers", name), expected(day))), r.status.value_counts().to_dict(), r[(r.missing != "") | (r.problems != "[]")][["decision_time", "missing", "problems"]].values.tolist())
