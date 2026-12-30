"""The README must show the numbers of the report."""
import json
from pathlib import Path

ROOT = Path(__file__).parents[1]
README, R = (ROOT / "README.md").read_text(), json.loads((ROOT / "reports/results.json").read_text())


def test_readme():
    t, o = R["test"], R["october"]
    five, b, f = t["found"]["5%"], t["backups"], t["real_flights"]["5%"]
    want = [f"{t['cases']:,}", f"{t['bad']:,}", *(f"{x:.3f}" for x in t["auc"].values()), *(f"{five[k]:,}" for k in t["auc"]), f"{1 - five['model'] / five['flagged']:.0%} of the flagged"]
    want += [f"{x:.1%}" for r in (t["rule"], o["rule"]) for x in (r["more_found"], *r["more_found_interval"])] + [f"{b[k]:.1%}" for k in ("ours_good", "guidance_good", "nearest_good")]
    want += [f"{b['our_miles']:.0f} nautical", f"was {b['nearest_miles']:.0f}", f"{f['diverted']['model']:,} against {f['diverted']['guidance']:,}", f"{-f['more_diverted_interval'][0]:.0f} fewer to {f['more_diverted_interval'][1]:.0f} more"]
    assert [x for x in want if x not in README] == []
    assert t["rule"]["passed"] and o["rule"]["passed"]


def test_page_uses_the_same_report():
    assert json.loads((ROOT / "web/data/index.json").read_text())["results"] == R
