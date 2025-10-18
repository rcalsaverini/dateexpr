import datetime
import time

from dateexpr import DateParam
from dateexpr.dateexpr import (
    AbsoluteDate,
    AbsoluteDateTime,
    DateExprAdapter,
    KeywordDate,
    RelativeDuration,
    KEYWORDS,
    _ISO_DATE_RE,
    _ISO_DURATION_RE,
    _RFC3339_RE,
    _SIMPLE_REL_RE,
    _parse_rfc3339_dt,
    _parse_simple_rel,
)


def test_parse_simple_relative_performance():
    iterations = 50_000
    start = time.perf_counter()
    for _ in range(iterations):
        _parse_simple_rel("+2d")
    duration = time.perf_counter() - start
    assert duration < 0.30


def _naive_coerce(expr: str):
    xs = expr.strip()
    if xs in KEYWORDS:
        return KeywordDate(keyword=xs)
    if _RFC3339_RE.match(xs):
        return AbsoluteDateTime(dt=_parse_rfc3339_dt(xs))
    if _ISO_DATE_RE.match(xs):
        return AbsoluteDate(d=datetime.date.fromisoformat(xs))
    if _ISO_DURATION_RE.match(xs) or _SIMPLE_REL_RE.match(xs):
        return RelativeDuration(iso=xs)
    relaxed = xs.lower().replace("in ", "+").replace(" ", "")
    if relaxed.endswith("days"):
        relaxed = relaxed.replace("days", "d")
    if relaxed.endswith("day"):
        relaxed = relaxed.replace("day", "d")
    if _SIMPLE_REL_RE.match(relaxed):
        return RelativeDuration(iso=relaxed)
    raise ValueError(expr)


def test_dateexpr_coerce_batch_performance():
    expressions = [
        "2025-10-17T12:34:56Z",
        "2025-10-17",
        "+P2D",
        "+2d",
        "start_of_day",
        "-3h",
        "in 5 days",
    ]
    iterations = 5_000
    start = time.perf_counter()
    for _ in range(iterations):
        for expr in expressions:
            DateExprAdapter.coerce(expr)
    optimized_duration = time.perf_counter() - start

    start = time.perf_counter()
    for _ in range(iterations):
        for expr in expressions:
            _naive_coerce(expr)
    naive_duration = time.perf_counter() - start

    assert optimized_duration <= naive_duration * 0.85


def test_dateparam_resolve_timezone_cache_performance():
    dp = DateParam(expr="now")
    ref = datetime.datetime(2025, 1, 1, tzinfo=datetime.timezone.utc)
    iterations = 10_000
    start = time.perf_counter()
    for _ in range(iterations):
        dp.resolve(ref=ref, tz="UTC")
    duration = time.perf_counter() - start
    assert duration < 0.05
