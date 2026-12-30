"""Compare the methods. Run: python -m backup_planner.evaluate choices | test | october"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from .airports import DESTINATIONS
from .backups import near, order
from .cases import CEILING, VISIBILITY, GUIDANCE, Airport, read_reports
from .model import SEED, methods

PERIODS = {"choices": ("2022-01-02", "2024-12-31", "2025-01-01", "2025-06-30"), "test": ("2022-01-02", "2025-06-30", "2025-07-01", "2026-09-30"), "october": ("2022-01-02", "2025-06-30", "2026-10-01", "2026-10-31")}
NAMES, SHARES = ("forecast", "guidance", "model"), (0.02, 0.05, 0.10)


def top(chance, share):
    return np.argsort(-chance, kind="stable")[:int(len(chance) * share)]


def interval(values):
    return [float(v) for v in np.percentile(np.asarray(values), [2.5, 97.5])]


def groups(keys):
    _, i = np.unique(np.asarray(keys), return_inverse=True)
    order_ = np.argsort(i, kind="stable")
    return np.split(order_, np.flatnonzero(np.diff(i[order_])) + 1)


def score(d):
    y = d.bad.to_numpy()
    out = {"cases": len(d), "bad": int(y.sum()), "auc": {k: float(roc_auc_score(y, d[k])) for k in NAMES} if 0 < y.sum() < len(y) else None}
    out["found"] = {f"{s:.0%}": {"flagged": int(len(d) * s), **{k: int(y[top(d[k].to_numpy(), s)].sum()) for k in NAMES}} for s in SHARES}
    return out


def compare(d, rounds=1000):
    """The two parts of the pass rule, with whole dates drawn again."""
    y, m, g = d.bad.to_numpy(), d.model.to_numpy(), d.guidance.to_numpy()
    more = lambda i: y[i][top(m[i], .05)].sum() / y[i][top(g[i], .05)].sum() - 1
    gain = lambda i: roc_auc_score(y[i], m[i]) - roc_auc_score(y[i], g[i])
    every, days, rng = np.arange(len(d)), groups(d.date), np.random.default_rng(SEED)
    draws = [np.concatenate([days[j] for j in rng.integers(0, len(days), len(days))]) for _ in range(rounds)]
    a, b = interval([more(i) for i in draws]), interval([gain(i) for i in draws])
    out = {"more_found": float(more(every)), "more_found_interval": a, "auc_gain": float(gain(every)), "auc_gain_interval": b}
    return {**out, "passed": bool(out["more_found"] >= .05 and a[0] > 0 and out["auc_gain"] >= .02 and b[0] > 0)}


def weather():
    """The airports with their reports only. The outcome needs nothing else."""
    r, none, empty = read_reports(), pd.DataFrame(columns=["issued", "product"]), pd.DataFrame(columns=["run", "valid", *GUIDANCE])
    return {a: Airport(g, none, empty) for a, g in r.groupby("airport")}


def backups(d, airports: dict[str, Airport]):
    """For each bad arrival: the nearest backup and the one that the project puts first, and the weather there an hour later."""
    chance = {(a, t, l): (p, g) for a, t, l, p, g in zip(d.airport, d.t, d.lead, d.model, d.guidance)}
    rows, none = [], 0
    for r in d[(d.bad == 1) & d.airport.isin(DESTINATIONS)].itertuples():
        options = [(m, b, chance[(b, r.t, r.lead)]) for m, b in near(r.airport) if (b, r.t, r.lead) in chance]
        options = [(m, b, p[0], airports[b].outcome(r.t + r.lead + 60), p[1]) for m, b, p in options]
        options = [o for o in options if o[3] is not None]
        if not options:
            none += 1
            continue
        first = min(options)
        ours = next(o for o in options if o[1] == order([o[:3] for o in options])[0][1])
        lamp = next(o for o in options if o[1] == order([(o[0], o[1], o[4]) for o in options])[0][1])
        rows.append((r.date, len(options), first[0], 1 - first[3], ours[0], 1 - ours[3], lamp[0], 1 - lamp[3]))
    x = pd.DataFrame(rows, columns=["date", "options", "near_miles", "near_good", "our_miles", "our_good", "lamp_miles", "lamp_good"])
    days = groups(x.date)

    def between(gap):
        rng = np.random.default_rng(SEED)
        return interval([gap[np.concatenate([days[j] for j in rng.integers(0, len(days), len(days))])].mean() for _ in range(1000)])

    choice = x[x.options > 1]
    return {"bad_arrivals": len(x), "without_any_option": none, "nearest_good": float(x.near_good.mean()), "ours_good": float(x.our_good.mean()), "difference_interval": between((x.our_good - x.near_good).to_numpy()), "guidance_good": float(x.lamp_good.mean()), "over_guidance_interval": between((x.our_good - x.lamp_good).to_numpy()), "guidance_miles": float(x.lamp_miles.mean()), "nearest_miles": float(x.near_miles.mean()),
            "our_miles": float(x.our_miles.mean()), "same_airport": float((x.near_miles == x.our_miles).mean()), "with_a_choice": {"arrivals": len(choice), "nearest_good": float(choice.near_good.mean()), "ours_good": float(choice.our_good.mean())}}


def flights(d, path="data/work/flights.parquet"):
    f = pd.read_parquet(path).merge(d[["airport", "t", "lead", "date", "bad", *NAMES]], left_on=["Dest", "t", "lead"], right_on=["airport", "t", "lead"])
    dv, y = f.Diverted.to_numpy(int), f.bad.to_numpy(int)
    out = {"flights": len(f), "bad_weather": int(y.sum()), "diverted": int(dv.sum()), "diverted_per_1000_bad": float(1000 * dv[y == 1].mean()), "diverted_per_1000_good": float(1000 * dv[y == 0].mean())}
    for s in SHARES:
        chosen = {k: top(f[k].to_numpy(), s) for k in NAMES}
        out[f"{s:.0%}"] = {"flagged": int(len(f) * s), "bad_weather": {k: int(y[i].sum()) for k, i in chosen.items()}, "diverted": {k: int(dv[i].sum()) for k, i in chosen.items()}}
    a, b, days, rng = np.zeros(len(f)), np.zeros(len(f)), groups(f.date), np.random.default_rng(SEED)
    a[top(f.model.to_numpy(), .05)], b[top(f.guidance.to_numpy(), .05)] = 1, 1
    gap = np.array([((a - b) * dv)[i].sum() for i in days])
    out["5%"]["more_diverted_interval"] = interval([gap[rng.integers(0, len(days), len(days))].sum() for _ in range(2000)])
    return out


def main(stage):
    a, b, c, e = PERIODS[stage]
    d = pd.read_parquet("data/work/cases.parquet")
    train, test = d[d.date.between(a, b)], d[d.date.between(c, e)].copy()
    for k, m in methods().items():
        test[k] = m.fit(train).chance(test)
        print(k, "ready", flush=True)
    home = test[test.airport.isin(DESTINATIONS)].reset_index(drop=True)
    print(json.dumps(score(home)), flush=True)
    out = {"periods": {"train": [a, b], "test": [c, e]}, "limit": {"ceiling": CEILING, "visibility": VISIBILITY}, "training_cases": len(train), **score(home), "rule": compare(home)}
    out["matches"] = [[float(g.model.mean()), float(g.bad.mean()), len(g)] for _, g in home.groupby(pd.qcut(home.model, 10, labels=False, duplicates="drop"))]
    parts = {**{f"airport {k}": g for k, g in home.groupby("airport")}, **{f"hours {k // 60:.0f}": g for k, g in home.groupby("lead")}}
    winter = home.month.isin([10, 11, 12, 1, 2, 3])
    good = (home.ceiling_now.fillna(1e5) > 3000) & (home.visibility_now.fillna(10) > 5)
    parts |= {"winter": home[winter], "summer": home[~winter], "good weather now": home[good], "poor weather now": home[~good]}
    out["groups"] = {k: score(g) for k, g in parts.items()}
    print(json.dumps(out["rule"]), flush=True)
    path = Path("reports/results.json" if stage != "choices" else "data/work/choices.json")
    if stage != "choices":
        test[["airport", "t", "lead", "date", "bad", *NAMES]].to_parquet(f"data/work/scored-{stage}.parquet", index=False)
        out["real_flights"] = flights(home)
        out["backups"] = backups(test, weather())
    saved = json.loads(path.read_text()) if path.exists() else {}
    path.write_text(json.dumps({**saved, stage: out}, indent=1) + "\n")
    print(json.dumps(out["rule"]), json.dumps(out.get("backups")), json.dumps(out.get("real_flights")))


if __name__ == "__main__":
    main(sys.argv[1])
