import json

import pandas as pd
import pytest

from backup_planner import live, live_sources
from backup_planner.cases import OPEN, forecast_table, report_table


def one(raw):
    return report_table(live_sources.reports(json.dumps([{"icaoId": raw.split()[0], "obsTime": 1798591980, "rawOb": raw}]))).iloc[0]


def test_a_clear_report():
    r = one("KDTW 300053Z 36008G17KT 10SM FEW140 BKN160 OVC230 02/M03 A3007 RMK AO2 SLP191 P0003 T00171033")
    assert (r.airport, r.ceiling, r.cloud, r.visibility, r.wind, r.gust, r.direction, r.pressure, r.temperature, r.spread, r.rain, r.low) == ("DTW", 16000, 14000, 10, 8, 17, 360, 30.07, 35, 9, 0.03, 0)


def test_fog_with_fractions_and_vertical_visibility():
    r = one("KIND 290721Z COR VRB03KT 1 1/2SM R05L/4000VP6000FT -RA BR VV002 00/M01 A3006 RMK AO2 SFC VIS 3/4 T00001006")
    assert (r.ceiling, r.visibility, r.fog, r.wet, r.low) == (200, 1.5, 1, 1, 1) and pd.isna(r.direction)
    assert one("KIND 290721Z 03007KT 1/8SM FG VV002 00/M01 A3006").visibility == 0.12
    assert one("KIND 290721Z 03007KT M1/4SM FG VV002 00/M01 A3006").visibility == 0.25


def test_forecast_parts():
    part = {"timeFrom": 1798588800, "timeTo": 1798696800, "fcstChange": None, "probability": None, "wdir": 330, "wspd": 8, "visib": "6+", "vertVis": None, "clouds": [{"cover": "BKN", "base": 18000}]}
    parts = [part, {**part, "fcstChange": "TEMPO", "timeFrom": 1798596000, "visib": 2, "clouds": [{"cover": "OVC", "base": 800}]}, {**part, "fcstChange": "PROB", "probability": 30, "visib": "", "clouds": []}, {**part, "fcstChange": "FM", "timeFrom": 1798660800}]
    d = forecast_table(live_sources.forecasts(json.dumps([{"icaoId": "KDTW", "issueTime": "2026-12-29T23:20:00.000Z", "rawTAF": "TAF AMD KDTW", "fcsts": parts}])))
    assert sorted(zip(d.part, d.ceiling, d.visibility)) == [(False, 18000, 6.01), (False, 18000, 6.01), (True, 800, 2), (True, OPEN, 6.01)]
    assert d.start.min() == d.issued.iloc[0] and d.amended.all() and d[~d.part].end.isna().all() and d[d.part].end.notna().all()


def test_a_second_save_changes_nothing(tmp_path):
    s = live.Folder(tmp_path)
    assert s.save("answers", "x", [{"a": 1}]) and not s.save("answers", "x", [{"a": 2}])
    assert json.loads((tmp_path / "answers/x.jsonl").read_text()) == {"a": 1}


def test_damaged_and_old_files_are_reported(tmp_path):
    s, t = live.Folder(tmp_path), pd.Timestamp("2026-07-16 09:01")
    s.keep("clean/forecasts/20260716T085000.gz", b"not a file")
    s.keep("clean/reports/20260715T010000-0.gz", b"too old to be read")
    files, problems = live.read(s, "clean", t)
    assert files == {"reports": None, "forecasts": None, "guidance": None} and len(problems) == 1 and "BadGzipFile" in problems[0]


@pytest.mark.parametrize("name,at", [("live/reports/20261230T015945-0.gz", "2026-12-30 01:59:45"), ("live/guidance/20261229T1930-20261230T020009.gz", "2026-12-30 02:00:09")])
def test_time_of_arrival(name, at):
    assert live.received(name) == pd.Timestamp(at)
