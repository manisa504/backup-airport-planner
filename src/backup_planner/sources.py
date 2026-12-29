"""Download the public weather files. A file on disk is never asked for twice.

metar: airport weather reports, Iowa Environmental Mesonet
taf:   official airport forecasts, Iowa Environmental Mesonet
lamp:  automated guidance of the National Weather Service (LAMP), from its own archive. Only the needed airports and lines are kept.
Run: python -m backup_planner.sources [metar|taf|lamp ...]
"""
import gzip
import re
import ssl
import sys
import time
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

import certifi
import pandas as pd

from .airports import ALL

FIRST, END = "2022-01-01", "2026-11-01"
IEM = "https://mesonet.agron.iastate.edu/cgi-bin/request/"
LAMP = "https://lamp.mdl.nws.noaa.gov/lamp/Data/archives/"
CYCLES = ("0130", "0430", "0730", "1030", "1330", "1630", "1930", "2230")
TRUST = ssl.create_default_context(cafile=certifi.where())
HEAD = re.compile(r"^ K([A-Z]{3})\s+GFS LAMP GUIDANCE\s+(\d+/\d+/\d{4})\s+(\d{4}) UTC")


def get(url, start):
    for attempt in range(60):
        try:
            with urllib.request.urlopen(url, context=TRUST, timeout=600) as answer:
                body = answer.read()
            if not body.startswith(start):
                raise ValueError(body[:120])
            return body
        except Exception as problem:
            if attempt == 59:
                raise
            print("try again:", problem, flush=True)
            time.sleep(min(600, 60 * (attempt + 1)) if "429" in str(problem) else 240)


def mesonet(kind):
    out = Path("data") / kind
    out.mkdir(parents=True, exist_ok=True)
    for a in pd.date_range(FIRST, END, freq="6MS", inclusive="left"):
        b = min(a + pd.DateOffset(months=6), pd.Timestamp(END))
        for k in range(0, len(ALL), 11):
            path = out / f"{a:%Y-%m}-{k // 11}.csv.gz"
            if path.is_file():
                continue
            when = [("sts", f"{a:%Y-%m-%d}T00:00Z"), ("ets", f"{b:%Y-%m-%d}T00:00Z")]
            if kind == "metar":
                ask = [("station", s) for s in ALL[k:k + 11]] + when + [("tz", "Etc/UTC"), ("format", "onlycomma"), ("missing", "empty"), ("trace", "0.0001"), ("report_type", 3), ("report_type", 4)]
                ask += [("data", v) for v in "tmpf dwpf drct sknt gust vsby alti p01i skyc1 skyc2 skyc3 skyc4 skyl1 skyl2 skyl3 skyl4 wxcodes".split()]
                body = get(IEM + "asos.py?" + urllib.parse.urlencode(ask), b"station,valid")
            else:
                ask = [("station", "K" + s) for s in ALL[k:k + 11]] + when + [("fmt", "csv")]
                body = get(IEM + "taf.py?" + urllib.parse.urlencode(ask), b"station,valid")
            path.write_bytes(gzip.compress(body, mtime=0))
            print(kind, path.name, len(body) // 1024, "KB", flush=True)
            time.sleep(20)


def guidance(lines):
    """Ceiling, visibility and their conditional groups for the first 12 hours of each run."""
    rows, station, run, block, want = [], None, None, {}, set(ALL)
    for line in lines:
        head = HEAD.match(line)
        if head:
            station, block = head[1] if head[1] in want else None, {}
            run = pd.to_datetime(f"{head[2]} {head[3]}", format="%m/%d/%Y %H%M") if station else None
        elif station and line[1:4] in ("CIG", "CCG", "VIS", "CVS"):
            block[line[1:4]] = [line[5 + 3 * i:8 + 3 * i].strip() for i in range(12)]
            if len(block) == 4:
                rows += [(station, run, i + 1, *(block[k][i] for k in ("CIG", "VIS", "CCG", "CVS"))) for i in range(12)]
                station = None
    return pd.DataFrame(rows, columns=["airport", "run", "step", "cig", "vis", "ccg", "cvs"])


def lamp():
    out = Path("data/lamp")
    out.mkdir(parents=True, exist_ok=True)
    for month in pd.date_range(FIRST, END, freq="MS", inclusive="left"):
        for cycle in CYCLES:
            path = out / f"{month:%Y%m}-{cycle}.parquet"
            if path.is_file():
                continue
            body = get(f"{LAMP}lmp_lavtxt.{month:%Y%m}.{cycle}z.gz", b"\x1f\x8b")
            d = guidance(zlib.decompress(body, 31).decode("ascii", "ignore").splitlines())
            d.to_parquet(path, index=False)
            print("lamp", path.name, d.airport.nunique(), "airports", d.run.nunique(), "runs", flush=True)


if __name__ == "__main__":
    for name in sys.argv[1:] or ("metar", "taf", "lamp"):
        lamp() if name == "lamp" else mesonet(name)
