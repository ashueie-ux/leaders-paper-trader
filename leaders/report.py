"""Dashboard page and alert text. Text from data files reaches the page only through textContent."""
import json

import pandas as pd

from . import data as D, engine, review, risk, strategy as S
from .records import CONFIG, DOCS, OUT, RESEARCH, ROOT, STATE, next_session, now_ist, read, table
from .status import working


def sectors():
    d = pd.read_csv(D.SECTORS, keep_default_na=False)
    return dict(zip(d.symbol, d.sector))


def rows(d):
    return json.loads(d.to_json(orient="records"))


def month_close(after):
    """The last trading day of the month that holds the next session, from the exchange calendar."""
    d = next_session(after)
    while next_session(d)[:7] == d[:7]:
        d = next_session(d)
    return d


def gather():
    cfg, lim, sec, base = read(CONFIG / "books.json"), read(CONFIG / "limits.json"), sectors(), S.rules()
    led, eq, res = read(STATE / "ledger.json", {"last": cfg["start_after"], "books": {}}), table("equity"), {r["id"]: r for r in review.results()}
    dates, start = sorted(eq.date.unique()), cfg["start_after"]
    ix = pd.read_csv(D.INDEX).set_index("date").nifty500 if D.INDEX.exists() else pd.Series(dtype=float)
    tri = pd.read_csv(D.TRI).set_index("date").tri if D.TRI.exists() else pd.Series(dtype=float)
    full = start in tri.index and all(d in tri.index for d in dates)
    src = tri if full else ix
    bench = {"label": "Nifty 500 with dividends" if full else "Nifty 500", "curve": [round(float(src[d] / src[start]) * 100, 3) if d in src.index and start in src.index else None for d in dates]}
    screen = read(STATE / "screen.json", {"date": None, "breadth": None, "qualified": 0, "liquid": 0, "leaders": [], "ranks": {}})
    out = []
    for c in cfg["books"]:
        b = led["books"].get(c["id"]) or engine.new_book(float(cfg["capital"]), start)
        mine = eq[eq.book == c["id"]].set_index("date").equity
        hold = [{"symbol": s, "sector": sec.get(s) or "Unmapped", "qty": x["qty"], "last": round(x["last"], 2), "value": round(x["qty"] * x["last"]), "gain": round((x["qty"] * x["last"] + x["got"]) / x["paid"] - 1, 4),
                 "since": x["entry_date"], "rank": screen["ranks"].get(s)} for s, x in b["positions"].items()]
        out.append({**{k: c.get(k) for k in ("id", "label", "role", "why", "created", "retired")}, **res[c["id"]], "capital": cfg["capital"], "equity": b["equity"], "cash": b["cash"], "exposure": b["exposure"],
                    "fall_now": 1 - b["equity"] / b["peak"], "holdings": sorted(hold, key=lambda h: -h["value"]), "sectors": risk.exposure(b, sec)[1],
                    "curve": [round(float(mine[d]) / cfg["capital"] * 100, 3) if d in mine.index else None for d in dates]})
    plan = read(STATE / "plan.json", {"for": None, "books": {}})
    flags = {r["symbol"]: r for r in rows(table("news")) if r["for"] == plan["for"]}
    d = plan["books"].get(cfg["default"], {"buy": [], "sell": []})
    orders = [{"side": side, **o, "news": flags.get(o["symbol"]) if side == "Buy" else None} for side, key in (("Sell", "sell"), ("Buy", "buy")) for o in d[key]]
    tr, al, log = table("trades"), read(STATE / "alerts.json", {"alerts": [], "warnings": []}), RESEARCH / "log.csv"
    return {"as_of": led["last"], "start": start, "built": now_ist().strftime("%Y-%m-%d %H:%M"), "default": cfg["default"], "dates": dates, "bench": bench, "books": out, "plan_for": plan["for"], "orders": orders,
            "month_close": month_close(led["last"]), "screen": screen, "floor": base["breadth_floor"], "slots": base["slots"], "keep_rank": base["keep_rank"],
            "decisions": rows(table("decisions").tail(60)), "alerts": al["alerts"], "warnings": al["warnings"],
            "trades": rows(tr[tr.book == cfg["default"]].iloc[::-1].head(150)[["date", "side", "symbol", "qty", "price", "pnl_pct", "reason"]]),
            "agents": read(ROOT / "agents" / "registry.json"), "schedule": read(CONFIG / "schedule.json"), "holidays": read(CONFIG / "holidays.json")["holidays"],
            "status": read(DOCS / "agents.json", {"updated": "", "agents": {}, "log": []}), "backtest": read(RESEARCH / "backtest.json"), "incidents": table("incidents").kind.value_counts().to_dict(),
            "need": lim["new_agents"]["incidents"], "unlocked": res[cfg["default"]]["passed"], "research": rows(pd.read_csv(log).iloc[::-1].head(40)) if log.exists() else []}


def dashboard():
    blob = json.dumps(gather(), ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text((ROOT / "leaders" / "dashboard.html").read_text().replace("/*DATA*/null", blob))
    (DOCS / ".nojekyll").write_text("")


# ---------------------------------------------------------------- alerts, posted by the workflow as a GitHub issue, which GitHub emails

def rupees(x):
    """Indian digit grouping: 12,34,567."""
    n = f"{abs(round(x))}"
    head, tail = n[:-3], n[-3:]
    while len(head) > 2:
        tail, head = head[-2:] + "," + tail, head[:-2]
    return ("-" if x < 0 else "") + "₹" + (head + "," if head else "") + tail


def pct(x, sign=True):
    return "" if x is None or pd.isna(x) else f"{x:+.1%}" if sign else f"{x:.1%}"


def grid(head, body):
    line = lambda r: "| " + " | ".join(str(x).replace("|", "/").replace("@", "") for x in r) + " |"
    return "\n".join([line(head), line(["---"] * len(head)), *(line(r) for r in body)])


def save_alert(title, parts):
    OUT.mkdir(exist_ok=True)
    (OUT / "alert.json").write_text(json.dumps({"title": title, "body": "\n\n".join(parts) + "\n\n_Paper trading only. No real orders are placed. Not investment advice._"}, ensure_ascii=False))
    print(f"ALERT READY: {title}")


def standing(d):
    b = d["bench"]["curve"]
    t = grid(["Book", "Value", "Return", "Worst fall", "Stocks", "Cash"], [[p["label"], rupees(p["equity"]), pct(p["return"]), pct(p["worst_fall"], False), len(p["holdings"]), rupees(p["cash"])] for p in d["books"] if not p["retired"]])
    return t + (f"\n\n{d['bench']['label']} since the start: {pct(b[-1] / 100 - 1)}" if b and b[-1] else "")


def evening():
    (OUT / "alert.json").unlink(missing_ok=True)
    with working("reporter", "Updating the dashboard") as say:
        d = gather()
        new = read(STATE / "alerts.json", {}).get("new", 0)
        t = [x for x in d["trades"] if x["date"] == d["as_of"]] if new else []
        if new and (t or d["orders"] or d["alerts"]):
            sells, buys = (sum(o["side"] == s for o in d["orders"]) for s in ("Sell", "Buy"))
            parts = ["### Needs attention\n" + "\n".join(f"- {x}" for x in d["alerts"])] if d["alerts"] else []
            if d["orders"]:
                parts.append(f"### Paper orders for the opening on {d['plan_for']}\n" + grid(["", "Stock", "Shares", "Last close", "Why"], [[o["side"], o["symbol"], o["qty"], round(o["close"], 2), o["reason"]] for o in d["orders"]]))
            if t:
                parts.append(f"### Filled at the opening on {d['as_of']}\n" + grid(["", "Stock", "Shares", "Price", "Result", "Why"], [[x["side"], x["symbol"], x["qty"], x["price"], pct(x["pnl_pct"]), x["reason"]] for x in t]))
            parts.append("### Where things stand\n" + standing(d))
            save_alert(f"{d['as_of']}: " + (f"{buys} to buy, {sells} to sell on {d['plan_for']}" if d["orders"] else f"{len(t)} paper fills booked" if t else "needs attention"), parts)
            say.append(f"Dashboard updated, alert ready: {buys} buys, {sells} sales planned")
        else:
            say.append("Dashboard updated. Quiet day, no alert")
    dashboard()  # after the stage closes, so the page carries the finished run


def stopped(job, why):
    save_alert(f"{now_ist():%Y-%m-%d}: {job} stopped, nothing was traded", [str(why), "The next run catches up by itself. A question about a held stock is answered in the Saturday review."])
    dashboard()


def weekly():
    d = gather()
    b = next(p for p in d["books"] if p["id"] == d["default"])
    print(standing(d))
    print(f"\nPaper gate: {b['sessions']} sessions and {b['closed']} closed trades so far. " + "; ".join(f"{k}: {'not known yet' if v is None else 'yes' if v else 'not yet'}" for k, v in b["gate"].items()))
    print("\n".join(f"- {x}" for x in d["alerts"] + d["warnings"]))
