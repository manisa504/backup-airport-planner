"""The two scheduled programs: `collect` keeps the public files as received, `decide` answers for the next arrivals and saves the answers once.

python -m backup_planner.live collect [--hours 3]
python -m backup_planner.live decide [--set NAME --at 2026-07-16T09:00]     a past time makes it a replay of stored files
Set BUCKET and DATASET to use Google Cloud. Without them, everything stays in the folder data/live.
"""
import argparse
import gzip
import io
import json
import math
import os
import pickle
import sys
import time
import uuid
from pathlib import Path

import numpy as np
import pandas as pd

from . import live_sources
from .airports import ALL
from .backups import near, order
from .cases import FACTS, GUIDANCE, LEADS, START, forecast_table, guidance_table, network, report_table
from .sources import CYCLES

STAMP, KEEP = "%Y%m%dT%H%M%S", pd.Timedelta(hours=27)


def now():
    return pd.Timestamp.now(tz="UTC").tz_localize(None)


class Folder:
    """Files and tables on this computer, for tests and rehearsals."""

    def __init__(self, root="data/live"):
        self.root = Path(root)

    def names(self, prefix):
        return sorted(str(p.relative_to(self.root / "raw")) for p in (self.root / "raw" / prefix).rglob("*") if p.is_file())

    def read(self, name):
        return (self.root / "raw" / name).read_bytes()

    def keep(self, name, body):
        path = self.root / "raw" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)

    def save(self, table, key, rows):
        """Save the rows once. A second save with the same key changes nothing and returns False."""
        path = self.root / table / f"{key}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(path, "x") as f:
                f.write("".join(json.dumps(r) + "\n" for r in rows))
        except FileExistsError:
            return False
        return True


class Cloud:
    """Files in Cloud Storage and tables in BigQuery."""

    def __init__(self, bucket, dataset):
        from google.cloud import bigquery, storage
        self.bucket, self.big, self.dataset = storage.Client().bucket(bucket), bigquery.Client(location="us-central1"), dataset

    def names(self, prefix):
        return sorted(b.name for b in self.bucket.list_blobs(prefix=prefix + "/"))

    def read(self, name):
        return self.bucket.blob(name).download_as_bytes(raw_download=True)

    def keep(self, name, body):
        self.bucket.blob(name).upload_from_string(body, content_type="application/octet-stream")

    def save(self, table, key, rows):
        """BigQuery accepts a job name only once, so two starts of the same decision cannot both add rows."""
        from google.api_core.exceptions import Conflict
        from google.cloud import bigquery
        settings = bigquery.LoadJobConfig(source_format="NEWLINE_DELIMITED_JSON", write_disposition="WRITE_APPEND", create_disposition="CREATE_NEVER")
        for attempt in range(5):  # a job that failed added nothing, and its name is used up
            name = f"{table}-{key}-{attempt}"
            try:
                self.big.load_table_from_json(rows, f"{self.dataset}.{table}", job_id=name, job_config=settings).result()
                return True
            except Conflict:
                job = self.big.get_job(name)
                try:
                    job.result()
                    return False
                except Exception as problem:
                    print("an earlier save failed:", problem, flush=True)
            except Exception as problem:
                print("the save failed:", problem, flush=True)
        raise RuntimeError(f"could not save {table} {key}")


def store():
    return Cloud(os.environ["BUCKET"], os.environ["DATASET"]) if os.environ.get("BUCKET") else Folder()


def collect(s, hours=3, area="live"):
    """Keep the newest files. One source that fails does not stop the others."""
    problems, t = [], now()

    def fetch(kind, url, part=""):
        try:
            body = live_sources.get(url)
            s.keep(f"{area}/{kind}/{now():{STAMP}}{part}.gz", gzip.compress(body, mtime=0))
            return True
        except Exception as problem:
            problems.append(f"{kind}: {problem}")

    for i, url in enumerate(live_sources.report_urls(hours, 28 if hours <= 3 else 8)):
        fetch("reports", url, f"-{i}")
        time.sleep(1)
    fetch("forecasts", live_sources.forecast_url())
    have = {n.split("/")[-1][:13] for n in s.names(f"{area}/guidance")}
    for day in (t.normalize() - pd.Timedelta(days=1), t.normalize()):
        for c in CYCLES:
            run = day + pd.Timedelta(hours=int(c[:2]), minutes=30)
            if pd.Timedelta(minutes=12) <= t - run <= pd.Timedelta(hours=8) and f"{run:%Y%m%dT%H%M}" not in have:
                try:
                    body = live_sources.get(live_sources.LAMP + c[:2])
                    if set(live_sources.bulletin(body).run) != {run}:
                        raise ValueError("the file holds another run")
                    s.keep(f"{area}/guidance/{run:%Y%m%dT%H%M}-{now():{STAMP}}.gz", gzip.compress(body, mtime=0))
                except Exception as problem:
                    problems.append(f"guidance {run}: {problem}")
    return problems


def received(name):
    return pd.to_datetime(name.split("/")[-1].removesuffix(".gz").split("-")[1 if "/guidance/" in name else 0], format=STAMP)


READERS = {"reports": (live_sources.reports, lambda b: pd.read_csv(io.BytesIO(b))), "forecasts": (live_sources.forecasts, lambda b: pd.read_csv(io.BytesIO(b))), "guidance": (live_sources.bulletin, lambda b: pd.read_parquet(io.BytesIO(b)))}
TABLES = {"reports": report_table, "forecasts": forecast_table, "guidance": guidance_table}


def read(s, area, until):
    """All stored files of the last 27 hours, and a list of the files that could not be read."""
    out, problems, good = {}, [], {}
    for kind in READERS:
        parts = []
        for name in s.names(f"{area}/{kind}"):
            at = received(name)
            if not until - KEEP <= at <= until:
                continue
            try:
                parts.append(READERS[kind][area != "live"](gzip.decompress(s.read(name))))
                good[kind] = max(good.get(kind, at), at)
            except Exception as problem:
                problems.append(f"{name}: {type(problem).__name__}")
        out[kind] = TABLES[kind](pd.concat(parts, ignore_index=True)) if parts else None
    # Without a forecast file from the last 65 minutes, a newer forecast could exist and the program would not know it.
    if "forecasts" in good and until - good["forecasts"] > pd.Timedelta(minutes=65):
        out["forecasts"], _ = None, problems.append("no readable forecast file from the last 65 minutes")
    return out, problems


def plain(x):
    return None if x is None or (isinstance(x, (float, np.floating)) and not math.isfinite(x)) else round(float(x), 6)


def answer(net, model, at):
    """The answers for one decision time."""
    t, rows = (at - START).total_seconds() / 60, []
    for lead in LEADS:
        for a in ALL:
            facts = net.case(a, t, lead)
            if facts:
                rows.append((a, lead, facts))
    if not rows:
        return []
    p = model.predict_proba(np.array([f for _, _, f in rows], np.float32))[:, 1]
    chance = {(a, lead): float(x) for (a, lead, _), x in zip(rows, p)}
    out = []
    for a, lead, facts in rows:
        options = order([(m, b, chance[b, lead]) for m, b in near(a) if (b, lead) in chance])
        out.append({"airport": a, "lead_hours": lead // 60, "arrival": f"{at + pd.Timedelta(minutes=lead):%Y-%m-%dT%H:%M:%SZ}", "chance": chance[a, lead],
                    "backups": json.dumps([[b, m, round(x, 6)] for m, b, x in options[:4]]), "facts": json.dumps(dict(zip(FACTS, map(plain, facts))))})
    return out


def outcomes(net, at):
    """What the reports say about the arrivals that ended between 3 hours and 1 hour before this decision time."""
    t, rows = (at - START).total_seconds() / 60, []
    for v in np.arange(t - 240, t - 60, 60):
        for a in ALL:
            bad = net.airports[a].outcome(v)
            if bad is not None:
                rows.append({"airport": a, "arrival": f"{START + pd.Timedelta(minutes=v):%Y-%m-%dT%H:%M:%SZ}", "bad": bool(bad)})
    return rows


def decide(s, model, area="live", at=None):
    begun, live = now(), at is None
    at = begun.floor("3h") if live else at
    problems = collect(s) if live else []
    files, damaged = read(s, area, now() if live else at + pd.Timedelta(minutes=1))
    problems += damaged
    missing = [k for k, v in files.items() if v is None]
    if "guidance" not in missing and not (files["guidance"].run == (at - START).total_seconds() / 60 - 90).any():
        missing.append("guidance")
    rows, seen = [], []
    if files["reports"] is not None:
        empty = {"forecasts": pd.DataFrame(columns=["airport", "issued", "product"]), "guidance": pd.DataFrame(columns=["airport", "run", "valid", *GUIDANCE])}
        net = network(files["reports"], *(files[k] if files[k] is not None else empty[k] for k in ("forecasts", "guidance")))
        rows, seen = ([] if missing else answer(net, model, at)), outcomes(net, at)
    base = {"set_name": area, "decision_time": f"{at:%Y-%m-%dT%H:%M:%SZ}"}
    saved_at = f"{now():%Y-%m-%dT%H:%M:%S.%fZ}"
    key = f"{area}-{at:%Y%m%dT%H%M}"
    added = s.save("answers", key, [{**base, "answered_at": saved_at, **r} for r in rows]) if rows else None
    if seen:
        s.save("outcomes", key, [{"set_name": area, "decision_time": base["decision_time"], **r} for r in seen])
    status = "no answer" if not rows else "saved" if added else "already saved"
    run = {**base, "started_at": f"{begun:%Y-%m-%dT%H:%M:%S.%fZ}", "finished_at": f"{now():%Y-%m-%dT%H:%M:%S.%fZ}", "status": status, "answers": len(rows) if added else 0, "missing": ", ".join(missing), "problems": json.dumps(problems)}
    s.save("runs", f"{key}-{uuid.uuid4().hex[:8]}", [run])
    print(json.dumps(run), flush=True)
    return run


def main():
    a = argparse.ArgumentParser()
    a.add_argument("task", choices=["collect", "decide"])
    a.add_argument("--hours", type=int, default=3)
    a.add_argument("--set", default="live")
    a.add_argument("--at")
    a = a.parse_args()
    s = store()
    if a.task == "collect":
        problems = collect(s, a.hours)
        print(json.dumps({"collected": True, "problems": problems}), flush=True)
        sys.exit(1 if len(problems) > 3 else 0)
    with open(os.environ.get("MODEL", "live/model.pkl"), "rb") as f:
        model = pickle.load(f)
    decide(s, model, a.set, pd.Timestamp(a.at) if a.at else None)


if __name__ == "__main__":
    main()
