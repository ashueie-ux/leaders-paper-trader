"""The paper book. Orders decided at one close are filled at the next official opening: sales, then the market brake, then buys.

No language model has any say in here. All share counts are whole shares as traded that day.
"""
import copy

from .records import next_session
from .strategy import decide


def new_book(capital, start_after):
    return {"start_after": start_after, "capital": capital, "cash": capital, "equity": capital, "peak": capital, "max_drawdown": 0.0,
            "exposure": 1.0, "positions": {}, "orders": None}


def slip(value20, r):
    return r["slippage_large"] if value20 >= r["large_value"] else r["slippage_small"]


def ends(p, t):
    """(last session of its week, last session of its month)"""
    d = p.dates[t].date()
    n = p.dates[t + 1].date() if t + 1 < len(p.dates) else type(d).fromisoformat(next_session(d))
    return n.isocalendar()[:2] != d.isocalendar()[:2], (n.year, n.month) != (d.year, d.month)


def tradable(p, t, j, last=None):
    """False for a stock that did not trade, or was locked at one price. A sale only waits when the lock was downwards."""
    if not p.traded[t, j]:
        return False
    if p.raw_high[t, j] > p.raw_low[t, j]:
        return True
    return last is not None and p.raw_close[t, j] >= last


def med_value(p, t, j):
    import numpy as np
    v = p.value[max(0, t - 60):t + 1, j]
    v = v[~np.isnan(v)][-20:]
    return float(np.median(v)) if len(v) else 0.0


def step(b, p, t, r, halt=False, freeze=False):
    """Process session t. Returns (trades, skips, notes, snapshot or None)."""
    day, trades, skips, notes = str(p.dates[t].date()), [], [], []
    pos, o = b["positions"], b["orders"]
    row = lambda side, sym, qty, px, fee, **k: trades.append({"date": day, "side": side, "symbol": sym, "qty": qty, "price": round(px, 4), "value": round(qty * px, 2), "fee": round(fee, 2), **k})
    skip = lambda side, sym, why: skips.append({"date": day, "side": side, "symbol": sym, "reason": why})
    for sym, x in pos.items():
        f = p.factors.get((t, sym))
        if f:
            q = x["qty"] / f
            whole = int(q + 1e-6)
            x["last"] *= f
            b["cash"] += (q - whole) * x["last"]
            x["qty"], x["entry"] = whole, x["entry"] * f
            notes.append(f"{sym}: split, bonus or demerger on {day}, price factor {f:.4g}")

    def sell(sym, qty, why, signal):
        x, j = pos[sym], p.col[sym]
        px, gone = float(p.raw_open[t, j]), qty == x["qty"]
        fee = qty * px * (r["charges_sell"] + slip(med_value(p, t - 1, j), r)) + r["dp_charge"]
        b["cash"] += qty * px - fee
        x["got"] += qty * px - fee
        x["qty"] -= qty
        row("SELL", sym, qty, px, fee, reason=why, signal=signal, entry_date=x["entry_date"], entry=round(x["entry"], 4),
            pnl=round(x["got"] - x["paid"], 2) if gone else None, pnl_pct=round(x["got"] / x["paid"] - 1, 5) if gone else None)
        if gone:
            del pos[sym]

    def buy(sym, money, why, signal):
        j = p.col[sym]
        px, v = float(p.raw_open[t, j]), med_value(p, t - 1, j)
        rate = r["charges_buy"] + slip(v, r)
        qty = int(min(money, r["max_share_of_value"] * v, b["cash"] / (1 + rate)) / px)
        if qty <= 0:
            skip("BUY", sym, "No cash left, or one share costs more than the order")
            return
        fee = qty * px * rate
        b["cash"] -= qty * px + fee
        x = pos.setdefault(sym, {"qty": 0, "paid": 0.0, "got": 0.0, "entry": px, "entry_date": day, "signal": signal, "last": px, "missing": 0})
        x["entry"] = (x["entry"] * x["qty"] + px * qty) / (x["qty"] + qty)
        x["qty"] += qty
        x["paid"] += qty * px + fee
        row("BUY", sym, qty, px, fee, reason=why, signal=signal, entry_date=x["entry_date"], entry=round(x["entry"], 4), pnl=None, pnl_pct=None)

    wait = {}
    if o and not freeze:
        for sym, why in o["sell"].items():
            if sym not in pos:
                continue
            if tradable(p, t, p.col[sym], pos[sym]["last"]):
                sell(sym, pos[sym]["qty"], why, o["decided"])
            else:
                wait[sym] = why
                skip("SELL", sym, "Locked at one price or not traded, sale waits")
        w, new = b["exposure"], o["exposure"]
        if new < w:
            for sym in [s for s in pos if s not in wait]:
                q = int(pos[sym]["qty"] * (1 - new / w))
                if q and tradable(p, t, p.col[sym], pos[sym]["last"]):
                    sell(sym, q, "Market brake: position cut to half", o["decided"])
            b["exposure"] = new
        elif new > w and not halt:
            for sym in [s for s in pos if s not in wait]:
                if tradable(p, t, p.col[sym]):
                    buy(sym, pos[sym]["qty"] * (new / w - 1) * float(p.raw_open[t, p.col[sym]]), "Market brake released", o["decided"])
            b["exposure"] = new
        for sym in o["buy"]:
            if len(pos) >= r["slots"]:
                break
            if sym in pos:
                continue
            if halt or not tradable(p, t, p.col[sym]):
                skip("BUY", sym, "Buying is switched off" if halt else "Locked at one price or not traded, buy dropped")
                continue
            buy(sym, b["equity"] / r["slots"] * b["exposure"], "Leader near its high", o["decided"])
    b["orders"] = None
    for sym, x in list(pos.items()):
        j = p.col[sym]
        if p.traded[t, j]:
            x["last"], x["missing"] = float(p.raw_close[t, j]), 0
            continue
        x["missing"] += 1
        if x["missing"] >= r["write_off_after"]:
            fee = x["qty"] * x["last"] * r["charges_sell"]
            b["cash"] += x["qty"] * x["last"] - fee
            got = x["got"] + x["qty"] * x["last"] - fee
            row("SELL", sym, x["qty"], x["last"], fee, reason=f"Not traded for {x['missing']} sessions, closed at its last price", signal=day, entry_date=x["entry_date"],
                entry=round(x["entry"], 4), pnl=round(got - x["paid"], 2), pnl_pct=round(got / x["paid"] - 1, 5))
            notes.append(f"{sym} has not traded for {x['missing']} sessions. The book closed it at its last price, which may be too kind.")
            del pos[sym]
    b["equity"] = b["cash"] + sum(x["qty"] * x["last"] for x in pos.values())
    b["peak"] = max(b["peak"], b["equity"])
    b["max_drawdown"] = max(b["max_drawdown"], 1 - b["equity"] / b["peak"])
    week, month = ends(p, t)
    snap = None
    if week or month:
        new, snap = decide(p, t, r, list(pos), b["exposure"], week, month)
        new["sell"] = {**{k: v for k, v in wait.items() if k in pos}, **new["sell"]}
        if new["sell"] or new["buy"] or new["exposure"] != b["exposure"]:
            b["orders"] = new
    elif wait:
        b["orders"] = {"decided": day, "exposure": b["exposure"], "sell": wait, "buy": []}
    return trades, skips, notes, snap


def plan(b, r, p, halt=False):
    """The waiting orders with estimated share counts at the last close, for people to read. The book itself is not touched."""
    o, t = b["orders"], len(p.dates) - 1
    if not o:
        return {"sell": [], "buy": []}
    q = copy.deepcopy(b["positions"])
    out = {"sell": [], "buy": []}
    cash, change = b["cash"], o["exposure"] / b["exposure"]
    for sym, why in o["sell"].items():
        if sym in q:
            x = q.pop(sym)
            out["sell"].append({"symbol": sym, "qty": x["qty"], "close": x["last"], "reason": why})
            cash += x["qty"] * x["last"]
    for sym, x in q.items():
        n = int(x["qty"] * abs(change - 1))
        if n and change < 1:
            out["sell"].append({"symbol": sym, "qty": n, "close": x["last"], "reason": "Market brake: position cut to half"})
            cash += n * x["last"]
        elif n and not halt:
            out["buy"].append({"symbol": sym, "qty": n, "close": x["last"], "reason": "Market brake released"})
            cash -= n * x["last"]
    spare = r["slots"] - len(q)
    for sym in [] if halt else o["buy"]:
        if spare <= 0:
            break
        px, v = float(p.raw_close[t, p.col[sym]]), med_value(p, t, p.col[sym])
        n = int(min(b["equity"] / r["slots"] * o["exposure"], r["max_share_of_value"] * v, max(cash, 0) / 1.004) / px)
        if n:
            out["buy"].append({"symbol": sym, "qty": n, "close": px, "reason": "Leader near its high"})
            cash -= n * px * 1.004
            spare -= 1
    return out
