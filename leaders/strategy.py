"""The frozen rules, "Leaders Near Highs v2". RULES.md says the same in words.

Everything here looks only at prices up to the close it is asked about. config/rules.json holds the numbers and is fingerprinted.
"""
import hashlib, json, warnings
from collections import namedtuple
from pathlib import Path

import numpy as np
import pandas as pd

RULES = Path(__file__).resolve().parent.parent / "config" / "rules.json"
FROZEN = "d2e18327faca30c718e3e0ed4469e37834bca3713e414b53c1ab3909b0d6ef44"
Snapshot = namedtuple("Snapshot", "score qualify hold_ok above200 breadth liquid value20 return_6m from_high")


class RulesChanged(Exception):
    pass


def rules():
    raw = RULES.read_bytes()
    if hashlib.sha256(raw).hexdigest() != FROZEN:
        raise RulesChanged("config/rules.json is not the frozen version. Nothing was traded.")
    return json.loads(raw)


def one_stock(o, r):
    """Measures for one stock at its last bar. `o` holds its own bars only, oldest first."""
    c, h, v = o["close"], o["high"], o["value"]
    n = len(c)
    if n < r["min_history"]:
        return None
    ma = lambda k, back=0: c[n - back - k:n - back].mean()
    s = r["stage_average"]
    return {
        "value20": np.median(v[-20:]),
        "above200": c[-1] > ma(200),
        "stage": c[-1] > ma(s) and ma(s) > ma(s, r["stage_rising_over"]),
        "mom": c[-1] / c[-1 - r["score_days"]] - 1,
        "r63": c[-1] / c[-64] - 1, "r126": c[-1] / c[-127] - 1,
        "near": c[-1] / h[max(0, n - 1 - r["high_days"]):-1].max() - 1,
    }


def snapshot(p, t, r):
    """Every measure the rules need at the close of session t, for all stocks."""
    N = len(p.syms)
    score, value, ret, near = (np.full(N, np.nan) for _ in range(4))
    qualify, hold_ok, above, liquid = (np.zeros(N, bool) for _ in range(4))
    first = max(0, t - r["high_days"] - 60)
    # daily volatility over calendar sessions; a gap of up to five sessions is bridged
    k = r["score_days"]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        win = pd.DataFrame(p.close[max(0, t - k - 6):t + 1])
        lr = np.log(win.ffill(limit=5)).diff().where(win.notna()).values[-k:]
        vol = np.where((~np.isnan(lr)).sum(0) >= 100, np.nanstd(lr, axis=0, ddof=1), np.nan)
    idx63, idx126 = p.n500[t] / p.n500[t - 63] - 1, p.n500[t] / p.n500[t - 126] - 1
    days = p.dates.values.astype("datetime64[D]").astype(int)
    for j in np.flatnonzero(p.traded[t]):
        b = np.flatnonzero(p.traded[first:t + 1, j]) + first
        gap = np.flatnonzero(np.diff(days[b]) > 180)  # a stock back after half a year starts a new history
        if len(gap):
            b = b[gap[-1] + 1:]
        m = one_stock({"close": p.close[b, j], "high": p.high[b, j], "value": p.value[b, j]}, r)
        if m is None:
            continue
        value[j], ret[j], near[j] = m["value20"], m["r126"], m["near"]
        liquid[j] = m["value20"] >= r["min_value"] and not p.weak[t, j]
        above[j] = m["above200"]
        score[j] = m["mom"] / vol[j] if vol[j] > 0 else np.nan
        hold_ok[j] = liquid[j] and above[j] and not np.isnan(score[j])
        qualify[j] = hold_ok[j] and m["stage"] and m["r63"] > idx63 and m["r126"] > idx126 and m["near"] >= -r["near_high"]
    breadth = float((liquid & above).sum() / max(liquid.sum(), 1))
    return Snapshot(score, qualify, hold_ok, above, breadth, liquid, value, ret, near)


def ranked(p, s, mask):
    j = np.flatnonzero(mask)
    return [p.syms[k] for k in j[np.argsort(-s.score[j], kind="stable")]]


def decide(p, t, r, held, exposure, week_end, month_end):
    """Orders decided at the close of session t for the next opening."""
    s = snapshot(p, t, r)
    if week_end:
        exposure = r["weak_exposure"] if s.breadth < r["breadth_floor"] else 1.0
    out = {"decided": str(p.dates[t].date()), "exposure": exposure, "sell": {}, "buy": []}
    if month_end:
        keep = ranked(p, s, s.hold_ok)
        rank = {x: i for i, x in enumerate(keep, 1)}
        for x in held:
            j = p.col[x]
            if x not in rank:
                out["sell"][x] = ("Not traded at the month end" if not p.traded[t, j] else "Closed below its 200-day average" if not s.above200[j]
                                  else "Too little trading" if not s.liquid[j] else "No score")
            elif rank[x] > r["keep_rank"]:
                out["sell"][x] = f"Rank fell to {rank[x]}, limit {r['keep_rank']}"
        stay = set(held) - set(out["sell"])
        out["buy"] = [x for x in ranked(p, s, s.qualify) if x not in held or x in out["sell"]][:2 * r["slots"]]
        out["buy"] = [x for x in out["buy"] if x not in out["sell"] and x not in stay]
    return out, s
