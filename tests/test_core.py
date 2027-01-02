import copy, io
from datetime import date, datetime

import numpy as np
import pandas as pd
import pytest

from leaders import data as D, engine, review, strategy as S
from leaders.data import Panel, find_gaps

R = S.rules()
T = 420


def panel(adj=(), edit=None, n=40, sessions=T):
    """Made-up prices: each stock drifts up at its own speed, the index is flat."""
    rng = np.random.default_rng(1)
    dates = pd.bdate_range("2025-01-01", periods=sessions)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, (T, n)), axis=0) + np.linspace(0, 1, T)[:, None] * np.linspace(-0.6, 1.4, n))[:sessions]
    raw = {"open": close * 0.999, "high": close * 1.01, "low": close * 0.99, "close": close.copy(), "volume": np.full_like(close, 1e7), "value": np.full_like(close, 1e9), "weak": np.zeros_like(close)}
    if edit:
        edit(raw)
    names = [f"S{i:02d}" for i in range(n)]
    return Panel(dates, names, raw, np.full((sessions, 2), 1000.0), {}, pd.DataFrame(list(adj), columns=["symbol", "date", "factor"]))


def run(p, first=300, last=None, **k):
    b, trades = engine.new_book(1e6, "x"), []
    for t in range(first, last or len(p.dates)):
        a, _, _, _ = engine.step(b, p, t, R, **k)
        trades += a
    return b, trades


def test_rules_are_frozen(tmp_path, monkeypatch):
    f = tmp_path / "rules.json"
    f.write_text(S.RULES.read_text().replace("30", "31"))
    monkeypatch.setattr(S, "RULES", f)
    with pytest.raises(S.RulesChanged):
        S.rules()


def test_no_look_ahead():
    whole, cut = panel(), panel(sessions=360)
    a, b = S.snapshot(whole, 350, R), S.snapshot(cut, 350, R)
    np.testing.assert_allclose(a.score, b.score)
    assert (a.qualify == b.qualify).all() and a.qualify.any()


def test_buys_the_session_after_month_end_at_the_open():
    p = panel()
    b, trades = run(p)
    assert trades and len(b["positions"]) <= R["slots"]
    for x in trades:
        t = [str(d.date()) for d in p.dates].index(x["date"])
        assert x["price"] == pytest.approx(p.raw_open[t, p.col[x["symbol"]]], abs=1e-3)
        assert p.dates[t].month != p.dates[t - 1].month or "brake" in x["reason"]


def test_cash_adds_up():
    b, trades = run(panel())
    flow = sum((x["value"] if x["side"] == "SELL" else -x["value"]) - x["fee"] for x in trades)
    assert b["cash"] == pytest.approx(1e6 + flow, abs=1) and b["cash"] >= 0


def test_split_keeps_value():
    p = panel()
    b, _ = run(p, last=400)
    sym = next(iter(b["positions"]))
    j = p.col[sym]

    def halve(raw):
        for k in ("open", "high", "low", "close"):
            raw[k][400:, j] /= 2
    q = panel(adj=[(sym, str(p.dates[400].date()), 0.5)], edit=halve)
    x, y = copy.deepcopy(b), copy.deepcopy(b)
    engine.step(x, p, 400, R)
    engine.step(y, q, 400, R)
    if sym in x["positions"]:
        assert y["positions"][sym]["qty"] == 2 * x["positions"][sym]["qty"]
    assert y["equity"] == pytest.approx(x["equity"], rel=1e-6)
    assert not [g for g in find_gaps(q) if g[0] == sym]


def test_locked_stock_is_not_bought():
    p = panel()
    _, trades = run(p)
    x = next(x for x in trades if x["side"] == "BUY")
    t, j = [str(d.date()) for d in p.dates].index(x["date"]), p.col[x["symbol"]]

    def lock(raw):
        for k in ("open", "high", "low"):
            raw[k][t, j] = raw["close"][t, j]
    _, again = run(panel(edit=lock))
    assert not [y for y in again if y["symbol"] == x["symbol"] and y["date"] == x["date"]]


def test_brake_halves_positions():
    p = panel()
    b, _ = run(p, last=400)
    before = {s: x["qty"] for s, x in b["positions"].items()}
    b["orders"] = {"decided": "d", "exposure": 0.5, "sell": {}, "buy": []}
    engine.step(b, p, 400, R)
    assert before and all(before[s] / 2 <= x["qty"] <= before[s] / 2 + 1 for s, x in b["positions"].items())


def test_switches():
    assert not run(panel(), halt=True)[0]["positions"]
    assert not run(panel(), freeze=True)[1]


def test_rule_changes_are_locked_before_the_gate(monkeypatch):
    monkeypatch.setattr(review, "unlocked", lambda: False)
    with pytest.raises(SystemExit):
        review.add_challenger("C1", "slots=-6", "test", "2026-12-28")


def test_web_page_instead_of_zip_stops_cleanly(monkeypatch):
    answers = [b"<html>busy</html>", b"PK data"]
    monkeypatch.setattr(D.time, "sleep", lambda s: None)
    monkeypatch.setattr(D.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(answers.pop(0) if len(answers) > 1 else answers[0]))
    assert D.get("https://example.com/a.zip") == b"PK data"
    answers[:] = [b"<html>busy</html>"]
    with pytest.raises(D.DataError):
        D.get("https://example.com/a.zip")
    assert D.get("https://example.com/a.csv") == b"<html>busy</html>"


def test_run_after_midnight_asks_for_the_session_that_ended():
    assert D.last_closed_day(datetime(2027, 1, 2, 2, 59)) == date(2027, 1, 1)
    assert D.last_closed_day(datetime(2027, 1, 1, 20, 17)) == date(2027, 1, 1)
