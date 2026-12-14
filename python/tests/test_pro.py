import io
import json
import urllib.error

import pytest

from fin_primitives import pro


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def _client(reply=None, status=200):
    seen = []

    def opener(req, timeout):
        seen.append((req.get_method(), req.full_url, json.loads(req.data) if req.data else None, req.headers.get("Authorization")))
        if status != 200:
            raise urllib.error.HTTPError(req.full_url, status, "x", {}, io.BytesIO(json.dumps({"error": "plan limit: 50 symbols per run"}).encode()))
        return _Resp(json.dumps(reply or {}).encode())

    return pro.Client(key="fpp_live_x", url="https://example.test", _open=opener), seen


def test_rejects_other_keys(monkeypatch):
    monkeypatch.delenv("FIN_PRIMITIVES_PRO_KEY", raising=False)
    with pytest.raises(ValueError):
        pro.Client()
    with pytest.raises(ValueError):
        pro.Client(key="lbp_live_x")


def test_sweep_request_shape():
    c, seen = _client({"best": {"params": {"n": 14}}})
    bars = {"A": {"t": ["2024-01-01", "2024-01-02"], "c": [1.0, 2.0]}}
    out = c.sweep({"entry": "close > 0", "exit": "close < 0"}, {"n": [7, 14]}, data=bars)
    assert out["best"]["params"] == {"n": 14}
    method, url, body, auth = seen[0]
    assert (method, url, auth) == ("POST", "https://example.test/api/fin/run?op=sweep", "Bearer fpp_live_x")
    assert body["grid"] == {"n": [7, 14]} and body["data"] == bars and "rank_by" not in body


def test_errors_carry_status():
    c, _ = _client(status=403)
    with pytest.raises(pro.ProError) as e:
        c.backtest({"entry": "close > 0", "exit": "close < 0"}, data_url="https://example.test/bars.csv")
    assert e.value.status == 403 and "plan limit" in e.value.message


def test_dataframes_become_bars():
    pd = pytest.importorskip("pandas")
    df = pd.DataFrame({"Close": [1.0, float("nan"), 3.0], "High": [1.5, 2.5, 3.5]}, index=pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-03"]))
    p = pro.bars_payload({"AAPL": df})
    assert p["AAPL"]["c"] == [1.0, 3.0] and p["AAPL"]["h"] == [1.5, 3.5] and len(p["AAPL"]["t"]) == 2
    long = pd.DataFrame({"symbol": ["A", "A"], "date": ["2024-01-01", "2024-01-02"], "close": [1, 2]})
    assert pro.bars_payload(long).splitlines()[0] == "symbol,date,close"
    with pytest.raises(ValueError):
        pro.bars_payload(pd.DataFrame({"close": [1]}))
