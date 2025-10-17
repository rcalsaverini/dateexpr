# dateexpr

`dateexpr` provides a Pydantic-friendly type for dealing with a variety of
date/time expressions. It supports:

* RFC‑3339 datetimes (e.g. `2025-10-17T13:45:30Z`)
* ISO‑8601 dates (e.g. `2025-10-17`)
* ISO‑8601 durations (e.g. `P3D`, `PT2H30M`)
* Simple relative durations (e.g. `+2d`, `-3h`)
* Keywords (e.g. `now`, `today`, `start_of_day`, `end_of_month`)

The main entry point is the `DateParam` type, which can be used as a
field in Pydantic models. It handles validation and coercion of input
values and exposes methods to resolve expressions into concrete
datetimes or dates and to serialise expressions back into strings.

## Quickstart

```python
from dateexpr import DateParam, QueryWindow

# Parse an absolute datetime
dp = DateParam(expr="2025-10-17T12:34:56Z")
dt = dp.resolve(tz="UTC")
assert dt.isoformat() == "2025-10-17T12:34:56+00:00"

# Parse a relative duration
dp_rel = DateParam(expr="+P2D")
future_dt = dp_rel.resolve(ref=dt, tz="UTC")
assert future_dt == dt + timedelta(days=2)

# Use in a window
window = QueryWindow(start="2025-10-17", end="+P1D")
start_val, end_val = window.resolved_interval(tz="UTC")
```

The `DateParam.to_api()` method returns a string suitable for API
payloads, preserving relative durations and keywords where appropriate.

## Testing

Install optional test dependencies and run the test suite using pytest:

```sh
pip install -e .[test]
pytest -q
```