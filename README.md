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

## Status

**Maturity: Experimental.** A small implemented library; no stable API or production-support commitment is implied.

## Why use it?

API clients often need to express a date relative to a reference time without resolving it prematurely. DateParam preserves the expression for transport and resolves it when a caller supplies the relevant time context. Calendar dates remain distinct from timestamps; month and year durations use calendar arithmetic rather than a fixed number of seconds. Pass an explicit reference time and time zone for reproducible results.

## Quickstart

```python
from datetime import timedelta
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

## Development

This project is configured as a `src/`-layout package. We recommend using
[`uv`](https://github.com/astral-sh/uv) to manage the development workflow:

```sh
uv pip install -e .[test]
uv run pytest
```

If you do not have `uv` available you can still use `pip` and `pytest`
directly; the configuration remains standards-compliant.

To verify that the package can be published to and installed from PyPI, use
the included helper script. It builds the distribution, installs the freshly
created wheel into an isolated virtual environment (including the optional
test dependencies), and executes the test suite against that installation:

```sh
scripts/verify-package.sh
```

If you prefer to run the steps manually, the sequence is:

```sh
python -m build
python -m venv /tmp/dateexpr-wheel-test
/tmp/dateexpr-wheel-test/bin/pip install dist/dateexpr-*.whl
/tmp/dateexpr-wheel-test/bin/pip install dist/dateexpr-*.whl[test]
PYTHONPATH='' /tmp/dateexpr-wheel-test/bin/python -m pytest -q
```

## License

The original source code and project documentation are licensed under the [Apache License 2.0](LICENSE). Third-party dependencies retain their own licenses.
