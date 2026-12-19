"""Client for fin-primitives Pro (https://fin.tensorust.com): the same indicators, run as
hosted compute on your own data.

The library computes indicators on your machine. Pro runs the heavy work for you:

- ``backtest``: a rule-based strategy over a whole universe in one call (Sharpe, Sortino,
  drawdown, trades, equity curve, per-symbol results), with a benchmark and Monte Carlo;
- ``sweep``: a parameter grid, with the probabilistic and deflated Sharpe ratio of every
  combination, so the best result is judged against everything else that was tried, and
  out-of-sample or walk-forward validation of the selection;
- ``optimize``: HRP, risk parity, minimum variance or maximum Sharpe weights;
- ``risk``: historical, parametric and Cornish-Fisher VaR/CVaR, component VaR and factor
  betas for your positions;
- ``signals`` and monitors: rule state on the last bar, and scheduled checks that post new
  entries and exits to your webhook;
- run history, and any stored run as CSV (``run_csv``).

Pro sells compute, not market data: send your own bars (a pandas DataFrame, a dict of
DataFrames, CSV text or bar arrays) or an https URL you control. Rules are expressions over
indicator names from :func:`fin_primitives.catalogue`::

    from fin_primitives import pro

    client = pro.Client()   # reads FIN_PRIMITIVES_PRO_KEY; free and paid plans at
                            # https://fin.tensorust.com/api/checkout?product=fin&plan=free&channel=pypi
    result = client.sweep(
        data=frames,        # {"AAPL": df, "MSFT": df, ...} with close (and high/low/open/volume) columns
        strategy={
            "indicators": {"rsi": ["rsi", "$n"], "trend": ["sma", 200]},
            "entry": "rsi < $lo and close > trend",
            "exit": "rsi > 55",
        },
        grid={"n": [7, 14, 21], "lo": [20, 25, 30]},
    )
    print(result["best"]["params"], result["best"]["deflated_sharpe_prob"])

Only the standard library is used; pandas is needed only if you pass DataFrames.
"""

from __future__ import annotations

import json
import math
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional

__all__ = ["Client", "ProError", "bars_payload", "PRICING_URL"]

DEFAULT_URL = "https://fin.tensorust.com"
KEY_ENV = "FIN_PRIMITIVES_PRO_KEY"
PRICING_URL = "https://fin.tensorust.com/api/checkout?product=fin&plan=free&channel=pypi"


class ProError(Exception):
    """The service refused the request (``status`` 400 bad input, 401 key, 402 subscription,
    403 plan limit) or could not be reached (``status`` 0)."""

    def __init__(self, status: int, message: str):
        super().__init__(f"fin-primitives Pro: HTTP {status}: {message}")
        self.status = status
        self.message = message


def _num(x: Any) -> Optional[float]:
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) or math.isinf(f) else f


def _frame_bars(df: Any) -> Dict[str, list]:
    cols = {str(c).lower(): c for c in df.columns}
    if "close" not in cols:
        raise ValueError("each DataFrame needs a close column")
    if "date" in cols:
        times = [str(t) for t in df[cols["date"]]]
    else:
        times = [str(t) for t in df.index]
    out: Dict[str, list] = {"t": times, "c": [_num(v) for v in df[cols["close"]]]}
    for name, k in (("open", "o"), ("high", "h"), ("low", "l"), ("volume", "v")):
        if name in cols:
            out[k] = [_num(v) for v in df[cols[name]]]
    keep = [i for i, c in enumerate(out["c"]) if c is not None]
    return {k: [v[i] for i in keep] for k, v in out.items()}


def bars_payload(data: Any) -> Any:
    """Turns what you have into the service's ``data`` field.

    Accepts a dict of DataFrames keyed by symbol, one long DataFrame with ``symbol``, ``date``
    and ``close`` columns, CSV text, or ``{symbol: {"t": [...], "c": [...], ...}}``.
    """
    if isinstance(data, str):
        return data
    if hasattr(data, "to_csv") and hasattr(data, "columns"):
        cols = {str(c).lower() for c in data.columns}
        if not {"symbol", "close"} <= cols:
            raise ValueError("a single DataFrame needs symbol, date and close columns; pass {symbol: DataFrame} otherwise")
        return data.to_csv(index="date" not in cols)
    if isinstance(data, dict):
        out = {}
        for sym, v in data.items():
            if hasattr(v, "columns"):
                out[str(sym)] = _frame_bars(v)
            elif isinstance(v, dict) and "t" in v and "c" in v:
                out[str(sym)] = {k: list(v[k]) for k in ("t", "o", "h", "l", "c", "v") if k in v}
            else:
                raise ValueError(f"bars for {sym}: pass a DataFrame or {{'t': [...], 'c': [...]}}")
        return out
    raise ValueError("data must be a DataFrame, a dict of DataFrames, CSV text or bar arrays")


Opener = Callable[[urllib.request.Request, float], Any]


def _default_open(req: urllib.request.Request, timeout: float) -> Any:
    return urllib.request.urlopen(req, timeout=timeout)  # noqa: S310 (https by default)


class Client:
    """A fin-primitives Pro API client."""

    def __init__(self, key: Optional[str] = None, url: Optional[str] = None, timeout: float = 330.0, _open: Opener = _default_open):
        self.key = (key or os.environ.get(KEY_ENV, "")).strip()
        if not self.key.startswith("fpp_"):
            raise ValueError(f"a fin-primitives Pro key starts with fpp_live_ (set {KEY_ENV}; free and paid plans at {PRICING_URL})")
        self.url = (url or os.environ.get("FIN_PRIMITIVES_PRO_URL") or DEFAULT_URL).rstrip("/")
        self.timeout = timeout
        self._open = _open

    def _req(self, method: str, path: str, body: Optional[dict] = None) -> Any:
        data = None if body is None else json.dumps(body, allow_nan=False).encode()
        req = urllib.request.Request(self.url + path, data=data, method=method, headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json", "User-Agent": "fin-primitives-pro-python"})
        try:
            with self._open(req, self.timeout) as r:
                return json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            try:
                msg = json.loads(e.read() or b"{}").get("error", "request failed")
            except ValueError:
                msg = "request failed"
            raise ProError(e.code, msg) from None
        except urllib.error.URLError as e:
            raise ProError(0, str(e.reason)) from None

    def _run(self, op: str, data: Any, data_url: Optional[str], extra: Dict[str, Any]) -> dict:
        body: Dict[str, Any] = {k: v for k, v in extra.items() if v is not None}
        if data_url:
            body["data_url"] = data_url
        elif data is not None:
            body["data"] = bars_payload(data)
        else:
            raise ValueError("pass data or data_url")
        return self._req("POST", f"/api/fin/run?op={op}", body)

    def backtest(self, strategy: dict, data: Any = None, data_url: Optional[str] = None, benchmark: Optional[str] = None, monte_carlo: Optional[int] = None, periods_per_year: Optional[float] = None, top: Optional[int] = None) -> dict:
        """``benchmark``: a symbol in the data to compare against (alpha, beta, tracking error,
        information ratio). ``monte_carlo``: block-bootstrap paths for outcome percentiles."""
        return self._run("backtest", data, data_url, {"strategy": strategy, "benchmark": benchmark, "monte_carlo": monte_carlo, "periods_per_year": periods_per_year, "top": top})

    def sweep(self, strategy: dict, grid: Dict[str, List[Any]], data: Any = None, data_url: Optional[str] = None, rank_by: Optional[str] = None, oos_fraction: Optional[float] = None, walk_forward: Optional[int] = None, periods_per_year: Optional[float] = None, top: Optional[int] = None) -> dict:
        """``oos_fraction``: hold back the last part of the data, choose on the rest, score on it.
        ``walk_forward``: number of anchored folds, each choosing on earlier bars only."""
        return self._run("sweep", data, data_url, {"strategy": strategy, "grid": grid, "rank_by": rank_by, "oos_fraction": oos_fraction, "walk_forward": {"folds": walk_forward} if walk_forward else None, "periods_per_year": periods_per_year, "top": top})

    def optimize(self, data: Any = None, data_url: Optional[str] = None, method: str = "hrp", max_weight: Optional[float] = None, symbols: Optional[List[str]] = None, lookback: Optional[int] = None) -> dict:
        """Long-only weights: ``hrp``, ``risk_parity``, ``min_variance``, ``max_sharpe`` or ``equal``."""
        return self._run("optimize", data, data_url, {"method": method, "max_weight": max_weight, "symbols": symbols, "lookback": lookback})

    def risk(self, positions: List[dict], data: Any = None, data_url: Optional[str] = None, factors: Optional[List[str]] = None, levels: Optional[List[float]] = None, horizon: Optional[int] = None, lookback: Optional[int] = None) -> dict:
        return self._run("risk", data, data_url, {"positions": positions, "factors": factors, "levels": levels, "horizon": horizon, "lookback": lookback})

    def signals(self, strategy: dict, data: Any = None, data_url: Optional[str] = None) -> dict:
        return self._run("signals", data, data_url, {"strategy": strategy})

    def runs(self) -> dict:
        return self._req("GET", "/api/fin/runs")

    def get_run(self, run_id: str) -> dict:
        return self._req("GET", "/api/fin/run?id=" + urllib.parse.quote(run_id))

    def run_csv(self, run_id: str, part: Optional[str] = None) -> str:
        """A stored run as CSV text (``part``: equity, symbols, sweep, risk, optimize or signals)."""
        q = "/api/fin/run?format=csv&id=" + urllib.parse.quote(run_id) + (f"&part={urllib.parse.quote(part)}" if part else "")
        req = urllib.request.Request(self.url + q, headers={"Authorization": f"Bearer {self.key}", "User-Agent": "fin-primitives-pro-python"})
        try:
            with self._open(req, self.timeout) as r:
                return r.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            raise ProError(e.code, "request failed") from None

    def monitors(self) -> dict:
        return self._req("GET", "/api/fin/monitor")

    def put_monitor(self, name: str, data_url: str, strategy: dict, webhooks: List[str]) -> dict:
        return self._req("PUT", "/api/fin/monitor", {"name": name, "data_url": data_url, "strategy": strategy, "webhooks": webhooks})

    def run_monitor(self, name: str) -> dict:
        return self._req("POST", "/api/fin/monitor?name=" + urllib.parse.quote(name))

    def delete_monitor(self, name: str) -> dict:
        return self._req("DELETE", "/api/fin/monitor?name=" + urllib.parse.quote(name))
