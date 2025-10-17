import datetime
import pytest

from dateexpr.dateexpr import DateParam, QueryWindow, RelativeDuration
from dateutil.relativedelta import relativedelta


def test_absolute_datetime_round_trip():
    inp = "2025-10-17T12:34:56Z"
    dp = DateParam(expr=inp)
    resolved = dp.resolve(tz="UTC")
    assert isinstance(resolved, datetime.datetime)
    assert resolved.isoformat() == "2025-10-17T12:34:56+00:00"
    assert dp.to_api() == inp


def test_absolute_date_round_trip():
    inp = "2025-10-17"
    dp = DateParam(expr=inp)
    resolved = dp.resolve()
    assert isinstance(resolved, datetime.date)
    assert resolved.isoformat() == inp
    assert dp.to_api() == inp


def test_relative_duration_parsing():
    dp = DateParam(expr="+P2D")
    ref = datetime.datetime(2025, 10, 17, 0, 0, tzinfo=datetime.timezone.utc)
    resolved = dp.resolve(ref=ref, tz="UTC")
    assert resolved == ref + relativedelta(days=2)
    assert dp.to_api() == "+P2D"


def test_simple_relative_shorthand():
    dp = DateParam(expr="+2d")
    ref = datetime.datetime(2025, 10, 17, 12, 0, tzinfo=datetime.timezone.utc)
    resolved = dp.resolve(ref=ref, tz="UTC")
    assert resolved == ref + relativedelta(days=2)
    assert dp.to_api() == "+2d"


def test_keyword_start_end_of_day():
    ref = datetime.datetime(2025, 10, 17, 12, 0, tzinfo=datetime.timezone.utc)
    start_dp = DateParam(expr="start_of_day")
    end_dp = DateParam(expr="end_of_day")
    start = start_dp.resolve(ref=ref, tz="UTC")
    end = end_dp.resolve(ref=ref, tz="UTC")
    assert start == datetime.datetime(2025, 10, 17, 0, 0, tzinfo=datetime.timezone.utc)
    assert end == datetime.datetime(2025, 10, 17, 23, 59, 59, 999999, tzinfo=datetime.timezone.utc)


def test_query_window_resolution():
    ref = datetime.datetime(2025, 10, 17, 12, 0, tzinfo=datetime.timezone.utc)
    window = QueryWindow(start="-P1D", end="+P1D")
    start, end = window.start.resolve(ref=ref, tz="UTC"), window.end.resolve(ref=ref, tz="UTC")
    assert start == ref + relativedelta(days=-1)
    assert end == ref + relativedelta(days=1)