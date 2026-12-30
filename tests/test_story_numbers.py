"""The story page and the README must show the numbers of the reports."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
load = lambda name: json.loads((ROOT / name).read_text())
PAGE, README = (re.sub(r"<[^>]+>", " ", (ROOT / f).read_text()) for f in ("site/index.html", "README.md"))
DATA = json.loads((ROOT / "site/data.js").read_text().removeprefix("export default ").rstrip(";\n"))


def test_numbers_of_the_test():
    r, s = load("reports/results.json"), load("reports/shares.json")
    t, five, b = r["test"], r["test"]["found"]["5%"], r["test"]["backups"]
    want = [f"{t['cases']:,}", f"{t['bad']:,}", *(f"{five[k]:,}" for k in t["auc"]), *(f"{v:.3f}" for v in t["auc"].values()), f"{t['rule']['more_found']:.1%}", f"{r['october']['rule']['more_found']:.1%}", f"{b['ours_good']:.1%}", f"{b['nearest_good']:.1%}", f"{s['flights']:,}", f"1 in {round(s['flights'] / s['bad'])} "]
    assert [(n, x) for n, text in (("page", PAGE), ("readme", README)) for x in want if x not in text] == []
    f = t["real_flights"]
    assert 8.5 < f["diverted_per_1000_bad"] / f["diverted_per_1000_good"] < 9
    assert DATA["shares"] == [[x["share"], x["right"], x["found"]] for x in s["shares"]] and round(DATA["shares"][4][1] * 100) == 41


def test_numbers_of_the_cloud_replays():
    r = load("reports/live.json")
    clean, twice, faults = (r["replays"][k] for k in ("clean", "twice", "faults"))
    assert max(clean["largest_difference"], twice["largest_difference"]) < 1e-6 and not (clean["missing"] or twice["missing"] or twice["repeated"])
    want = [f"All {clean['expected']:,} expected answers", f"{faults['missing']} of {faults['expected']:,}", f"{max(x['seconds_longest'] for x in (clean, twice, faults)):.0f} seconds", f"{r['reader']['equal_reports']:,} of {r['reader']['reports']:,} reports", f"all {r['reader']['forecasts']} forecasts"]
    assert [(n, x) for n, text in (("page", PAGE), ("readme", README)) for x in want if x not in text] == []


def test_the_evening_and_the_missed_storm():
    late = [city for m, city in DATA["flights"] if 1200 <= m < 1380]
    assert (len(late), sum(map(bool, late)), DATA["group"], round(DATA["chance"], 2), round(DATA["guidance"], 2)) == (44, 17, [24, 10], .75, .75)
    storm = [c for c in load("web/data/2025-08-20.json")["cases"] if c["a"] == "ATL" and c["bad"] and c["dv"]]
    assert (sum(c["n"] for c in storm), sum(c["dv"] for c in storm)) == (139, 46)


def test_film_captions():
    spoken = " ".join(x for x in (ROOT / "site/media/captions.vtt").read_text().split("\n") if x and "-->" not in x)
    five, clean = load("reports/results.json")["test"], load("reports/live.json")["replays"]["clean"]
    found = five["found"]["5%"]
    for x in ("Of 44 flights", "17 diverted", "75 percent chance", "guidance also gave 75", f"{five['rule']['more_found'] * 100:.0f} percent more", f"{100 - 100 * found['model'] / found['flagged']:.0f} percent of its flags", f"All {clean['expected']:,} answers"):
        assert x in spoken, x
