"""Read the public live sources and give them the columns of the archives that trained the model."""
import json
import re
import ssl
import time
import urllib.request

import certifi
import pandas as pd

from .airports import ALL
from .cases import FORECAST_COLUMNS, REPORT_COLUMNS
from .sources import guidance

AWC = "https://aviationweather.gov/api/data/"
LAMP = "https://lamp.mdl.nws.noaa.gov/lamp/Data/bull/lavlamp."
TRUST = ssl.create_default_context(cafile=certifi.where())
SKY = re.compile(r"(CLR|SKC|FEW|SCT|BKN|OVC|VV)(\d{3})?(?:CB|TCU)?$")
WEATHER = re.compile(r"(?:VC|[-+])?(?:MI|PR|BC|DR|BL|SH|TS|FZ)*(?:DZ|RA|SN|SG|IC|PL|GR|GS|UP|BR|FG|FU|VA|DU|SA|HZ|PY|PO|SQ|FC|SS|DS)*$")


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "backup-airport-planner-demo/0.1"}), context=TRUST, timeout=60) as answer:
                return answer.read()
        except Exception:
            if attempt == 3:
                raise
            time.sleep(10 * (attempt + 1))


def miles(text):
    """"1 1/2SM" is 1.5, "M1/4SM" is 0.25, "1/8SM" is 0.12 and "P6SM" is 6.01, as in the archive."""
    if text.startswith("P"):
        return float(text[1:-2]) + 0.01
    parts = text.lstrip("M")[:-2].split()
    return round(sum(float(a) / float(b) for a, b in ((*p.split("/"), 1)[:2] for p in parts)), 2)


def report(raw, station, seen):
    """One airport report from its text."""
    body, _, remarks = raw.partition(" RMK")
    out = dict.fromkeys(REPORT_COLUMNS) | {"station": station[-3:], "valid": seen, "wxcodes": ""}
    if m := re.search(r"\b(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?KT", body):
        out |= {"drct": None if m[1] == "VRB" else float(m[1]), "sknt": float(m[2]), "gust": float(m[3]) if m[3] else None}
    if m := re.search(r"(?:(?<=\s)(\d{1,2}) )?(?<=\s)([MP]?\d{1,2}(?:/\d{1,2})?SM)", body):
        out["vsby"] = miles(f"{m[1]} {m[2]}" if m[1] and "/" in m[2] else m[2])
    if m := re.search(r"\bA(\d{4})\b", body):
        out["alti"] = int(m[1]) / 100
    celsius = lambda t: -float(t[1:]) if t.startswith("M") else float(t)
    if m := re.search(r"\bT([01])(\d{3})([01])(\d{3})\b", remarks):
        temperature, dew = (int(b) / 10 * (-1 if a == "1" else 1) for a, b in ((m[1], m[2]), (m[3], m[4])))
        out |= {"tmpf": round(temperature * 1.8 + 32), "dwpf": round(dew * 1.8 + 32)}  # as the archive does, whole degrees only when the report has this group
    elif m := re.search(r"\s(M?\d{2})/(M?\d{2})(?=\s|$)", body):
        out |= {"tmpf": round(celsius(m[1]) * 1.8 + 32, 2), "dwpf": round(celsius(m[2]) * 1.8 + 32, 2)}
    if m := re.search(r"\bP(\d{4})\b", remarks):
        out["p01i"] = int(m[1]) / 100 or 0.0001
    layers, words = [], body.split()
    for w in words[3:]:
        if m := SKY.match(w):
            layers.append((m[1], float(m[2]) * 100 if m[2] else None))
        elif WEATHER.match(w) and not w.isdigit():
            out["wxcodes"] = f"{out['wxcodes']} {w}".strip()
    for i, (cover, height) in enumerate(layers[:4], 1):
        out[f"skyc{i}"], out[f"skyl{i}"] = cover, height
    return out


def reports(body):
    return pd.DataFrame([report(x["rawOb"], x["icaoId"], pd.Timestamp(x["obsTime"], unit="s").strftime("%Y-%m-%d %H:%M")) for x in json.loads(body)], columns=REPORT_COLUMNS)


def forecasts(body):
    rows, text = [], lambda t: pd.Timestamp(t, unit="s").strftime("%Y-%m-%d %H:%M")
    for x in json.loads(body):
        issued = pd.Timestamp(x["issueTime"]).strftime("%Y-%m-%d %H:%M")
        for i, p in enumerate(x["fcsts"]):
            part = p["fcstChange"] in ("TEMPO", "PROB") or bool(p["probability"])
            clouds = [("VV" if c["cover"] == "OVX" else c["cover"], c["base"] if c["base"] is not None else p["vertVis"]) for c in p["clouds"] or []]
            see = p["visib"]  # the archive has no speed for a wind of variable direction, and the model learned from it
            rows.append((x["icaoId"], issued, issued if i == 0 else text(p["timeFrom"]), text(p["timeTo"]) if part else None, part, None if p["wdir"] == "VRB" else p["wspd"], None if see in (None, "") else 6.01 if str(see).endswith("+") else float(see),
                         str([c for c, _ in clouds]), str([h for _, h in clouds]), "Temporary" if part else "Forecast", "TAF AMD" in x["rawTAF"], f"{x['icaoId']}-{issued}"))
    return pd.DataFrame(rows, columns=FORECAST_COLUMNS)


def report_urls(hours, size):
    return [f"{AWC}metar?format=json&hours={hours}&ids=" + ",".join("K" + a for a in ALL[i:i + size]) for i in range(0, len(ALL), size)]


def forecast_url():
    return f"{AWC}taf?format=json&ids=" + ",".join("K" + a for a in ALL)


def bulletin(body):
    return guidance(body.decode("ascii", "ignore").splitlines())
