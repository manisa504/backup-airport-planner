import numpy as np
import pandas as pd
import pytest

from backup_planner.backups import order
from backup_planner.cases import GUIDANCE, OPEN, REPORT, Airport, layers
from backup_planner.sources import guidance

T = 6000.0  # a decision time


def reports(low_at=(), end=T + 700):
    at = np.arange(T - 1980, end, 60.0) + 1
    d = pd.DataFrame({"at": at, **{k: 1.0 for k in REPORT}, "low": [int(any(abs(a - x) < 30 for x in low_at)) for a in at]})
    return d.assign(ceiling=np.where(d.low == 1, 700.0, OPEN), visibility=10.0)


def forecast(issued, rows, product):
    d = pd.DataFrame(rows, columns=["start", "end", "part", "ceiling", "visibility"])
    return d.assign(issued=issued, product=product, amended=False, cloud=d.ceiling, wind=5.0)


GOOD = [(T - 400, np.nan, False, 5000.0, 6.01)]


def lamp():
    return pd.DataFrame([(T - 90, T + h, 8.0, 7.0, 8.0, 7.0) for h in range(-60, 660, 60)], columns=["run", "valid", *GUIDANCE])


def airport(new=GOOD, low_at=(), issued=T - 100, **k):
    f = pd.concat([forecast(T - 400, GOOD, "a"), forecast(issued, new, "b")])
    return Airport(reports(low_at, **k), f, lamp())


def test_a_good_forecast_is_a_case_and_a_poor_one_is_not():
    assert airport().case(T, 240) is not None
    assert airport([(T - 400, np.nan, False, 1900.0, 6.01)]).case(T, 240) is None
    assert airport([(T - 400, np.nan, False, 5000.0, 2.0)]).case(T, 240) is None


@pytest.mark.parametrize("start,end,counts", [(T + 200, T + 260, True), (T + 60, T + 180, False), (T + 300, T + 400, False)])
def test_a_temporary_group_counts_only_around_the_arrival(start, end, counts):
    a = airport([*GOOD, (start, end, True, 800.0, 1.0)])
    assert (a.case(T, 240) is None) == counts


def test_a_temporary_group_never_replaces_the_main_forecast():
    poor = [(T - 400, np.nan, False, 900.0, 6.01), (T + 100, T + 130, True, OPEN, 6.01)]
    assert airport(poor).case(T, 240) is None


def test_a_later_main_group_replaces_the_earlier_one():
    a = airport([(T - 400, np.nan, False, 900.0, 6.01), (T + 100, np.nan, False, 6000.0, 6.01)])
    assert a.case(T, 240) is not None and a.case(T, 120) is None


def test_the_outcome_covers_one_hour_on_each_side():
    a = airport(low_at=[T + 301])
    assert [a.outcome(T + x) for x in (240, 360, 480)] == [0, 1, 0]
    b = airport(low_at=[T + 241])
    assert b.outcome(T + 240) == 1


def test_nothing_newer_than_the_decision_time_is_used():
    full = airport([*GOOD, (T + 500, np.nan, False, 700.0, 1.0)], low_at=[T + 61, T + 241])
    cut = airport([*GOOD, (T + 500, np.nan, False, 700.0, 1.0)], end=T - 10)
    assert full.case(T, 240) == cut.case(T, 240)
    late = Airport(reports(), pd.concat([forecast(T - 400, GOOD, "a"), forecast(T - 100, GOOD, "b"), forecast(T - 5, [(T - 400, np.nan, False, 500.0, 1.0)], "c")]), lamp())
    assert late.case(T, 240) == airport().case(T, 240)


def test_missing_sources_give_no_answer():
    a = airport()
    a.guidance = {}
    assert a.case(T, 240) is None
    old = pd.concat([forecast(T - 900, GOOD, "a"), forecast(T - 800, GOOD, "b")])
    assert Airport(reports(), old, lamp()).case(T, 240) is None


def test_layers():
    assert layers("['SCT', 'BKN']", "[1500, 4000]") == (4000, 1500)
    assert layers("['VV']", "[200]") == (200, 200)
    assert layers("[]", "[]") == (OPEN, OPEN)


def test_order_puts_the_nearest_safe_airport_first():
    assert [b for _, b, _ in order([(20, "A", .3), (90, "B", .04), (60, "C", .05), (200, "D", .01)])] == ["C", "B", "D", "A"]
    assert [b for _, b, _ in order([(20, "A", .3), (90, "B", .2)])] == ["B", "A"]


def test_guidance_text():
    text = [" KDEN   GFS LAMP GUIDANCE  10/01/2026  1330 UTC", " UTC  14 15 16", *(f" {k}  " + "".join(f"{i % 9:2d} " for i in range(1, 26)) for k in ("CIG", "CCG", "VIS", "CVS"))]
    d = guidance(text)
    assert len(d) == 12 and d.cig.tolist()[:4] == ["1", "2", "3", "4"] and d.step.tolist()[0] == 1 and str(d.run[0]) == "2026-10-01 13:30:00"
