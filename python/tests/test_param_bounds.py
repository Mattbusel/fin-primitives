"""Oversized integer parameters raise ValueError instead of aborting or panicking.

Before the bound, `fp.compute("atr", close, 2**40)` made the allocator fail and Rust aborted
the whole interpreter ("memory allocation of 17592186044416 bytes failed"), and a period near
2**63 raised pyo3's PanicException ("capacity overflow"), which `except Exception` misses.
The abort cases run in a subprocess so a regression fails the test instead of killing pytest.
"""
import subprocess
import sys

import numpy as np
import pytest

import fin_primitives as fp

CLOSE = np.linspace(100.0, 110.0, 50)
LIMIT = 1 << 24

# Pyodide (emscripten) cannot start processes, so the abort checks that need one are skipped
# there. On its 32-bit usize, ints at or above 2**32 are refused even earlier, as OverflowError.
needs_processes = pytest.mark.skipif(
    sys.platform == "emscripten", reason="emscripten cannot start processes"
)
WIDE_USIZE = sys.maxsize > 2**32


@pytest.mark.parametrize(
    "key,params",
    [
        ("atr", (2**40,)),
        ("sma", (2**40,)),
        ("adaptive_rsi", (5, 10, 2**63 - 1)),
        ("adaptive_rsi", (5, 10, 2**40)),
        ("sma", (LIMIT + 1,)),
    ],
)
@needs_processes
def test_oversized_param_is_a_value_error(key, params):
    code = (
        "import numpy as np, fin_primitives as fp\n"
        f"close = np.linspace(100.0, 110.0, 50)\n"
        "try:\n"
        f"    fp.compute({key!r}, close, *{params!r}, high=close + 1, low=close - 1)\n"
        "    print('NO_ERROR')\n"
        "except ValueError as e:\n"
        "    print('VALUE_ERROR', e)\n"
        "except BaseException as e:\n"
        "    print('OTHER', type(e).__name__, e)\n"
    )
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, f"interpreter died (rc={p.returncode}): {p.stderr[-300:]}"
    assert p.stdout.startswith("VALUE_ERROR"), p.stdout + p.stderr[-300:]
    assert "too large" in p.stdout


@needs_processes
def test_every_indicator_rejects_oversized_int_params():
    """All catalogue indicators, each integer parameter set to 2**40 in turn (one subprocess)."""
    code = r'''
import numpy as np, fin_primitives as fp
from decimal import Decimal
c = np.linspace(100.0, 110.0, 60)
bad = []
for e in fp.catalogue():
    sane = [5 if t == "int" else Decimal("2") if t == "decimal" else 2.0 if t.startswith("float")
            else [1, 2, 3, 4] if t == "int[4]" else True if t == "bool" else "2"
            for _, t in e["params"]]
    for i, (_, t) in enumerate(e["params"]):
        if t not in ("int", "int[4]"):
            continue
        p = list(sane)
        p[i] = [2**40] * 4 if t == "int[4]" else 2**40
        try:
            fp.compute(e["key"], c, *p, high=c + 1, low=c - 1, open=c, volume=c * 0 + 1000.0)
            bad.append((e["key"], i, "returned"))
        except ValueError:
            pass
        except BaseException as ex:
            bad.append((e["key"], i, type(ex).__name__))
print("BAD", bad[:20], len(bad))
'''
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=600)
    assert p.returncode == 0, f"interpreter died (rc={p.returncode}): {p.stderr[-300:]}"
    assert p.stdout.strip().endswith(" 0"), p.stdout[-1000:]


def test_streaming_classes_bound_period():
    sizes = [LIMIT + 1] + ([2**40] if WIDE_USIZE else [])
    for cls in (fp.PySMA, fp.PyEMA, fp.PyRSI):
        for n in sizes:
            with pytest.raises(ValueError, match="too large"):
                cls("x", n)


def test_normal_periods_still_work():
    out = fp.compute("atr", CLOSE, 14, high=CLOSE + 1, low=CLOSE - 1)
    assert len(out) == len(CLOSE)
    assert np.isfinite(np.asarray(out, dtype="float64")[-1])
    assert len(fp.compute("sma", CLOSE, LIMIT)) == len(CLOSE)  # the limit itself is accepted


def test_scale_factors_are_not_bounded_like_windows():
    """`annualization` sizes nothing, so one-second bars (31,536,000 a year) still work."""
    out = fp.compute("historical_volatility", CLOSE, 20, 365 * 24 * 3600)
    assert np.isfinite(np.asarray(out, dtype="float64")[-1])
    if WIDE_USIZE:  # on a 32-bit usize, 2**32 is refused earlier, as OverflowError
        with pytest.raises(ValueError, match="too large"):
            fp.compute("historical_volatility", CLOSE, 20, 2**32)


ALTERNATING = [1e18 if i % 2 else 1e-18 for i in range(60)]
STEP = [0.0] * 30 + [1e20] * 30


@pytest.mark.parametrize(
    "key,params,data",
    [
        ("amplitude_ratio", (), ALTERNATING),
        ("anchored_vwap", (), STEP),
        ("bollinger_width", (5, "2"), ALTERNATING),
    ],
)
@pytest.mark.parametrize("mode", ["float", "exact"])
def test_decimal_overflow_is_a_value_error_not_a_panic(key, params, data, mode):
    """Accepted-but-extreme inputs overflow exact decimal math; that must stay catchable."""
    c = np.asarray(data)
    cols = {"high": c * 1.01, "low": c * 0.99, "open": c, "volume": np.abs(c) + 1.0}
    if mode == "exact":
        c = [repr(v) for v in c.tolist()]
        cols = {k: [repr(v) for v in v.tolist()] for k, v in cols.items()}
    with pytest.raises(ValueError, match="too extreme"):
        fp.compute(key, c, *params, mode=mode, **cols)
