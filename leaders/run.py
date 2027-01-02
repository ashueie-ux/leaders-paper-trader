"""Commands the scheduled jobs run. AGENTS.md says when each one is used.

  python3 -m leaders.run evening                 the whole weekday job: fetch, close, report
  python3 -m leaders.run fetch                   data and corporate-action agents; lists what needs a decision
  python3 -m leaders.run mark-gap SYM DAY KIND   record a jump in a held stock as "demerger" or "real"
  python3 -m leaders.run close                   regime, trader, risk, screener and planner agents
  python3 -m leaders.run report                  reporter agent: dashboard and alert text
  python3 -m leaders.run notices                 NSE announcements of the last ten sessions for the planned buys
  python3 -m leaders.run news SYM FLAG NOTE URL  record a news flag (clear, caution or avoid) on a planned buy
  python3 -m leaders.run verify                  rebuild the ledger from the first session and compare (auditor)
  python3 -m leaders.run review                  paper results, gate progress and incident counts
  python3 -m leaders.run weekly                  text of the weekly summary
  python3 -m leaders.run incident KIND DETAIL    log a fault
  python3 -m leaders.run challenger ID CHANGE WHY | retire ID WHY | add-agent ID NAME DOES JOB KIND
"""
import json, sys
from datetime import date

import numpy as np

from . import data as D, engine, report, review, risk, strategy as S
from .records import CONFIG, STATE, audit, incident, log, next_session, now_ist, read, table, write
from .status import working


def books(cfg):
    return [b for b in cfg["books"] if not b.get("retired")]


def load_state(cfg):
    s = read(STATE / "ledger.json") or {"last": cfg["start_after"], "books": {}}
    for b in books(cfg):
        rules = review.book_rules(b)
        old = s["books"].setdefault(b["id"], {**engine.new_book(float(cfg["capital"]), s["last"]), "rules": rules})
        if old["rules"] != rules:
            raise SystemExit(f"Book {b['id']}: the rules differ from the ledger. Changed rules need a new book.")
    return s


def held(state):
    """{symbol: first entry date} over every book."""
    out = {}
    for b in state["books"].values():
        for sym, x in b["positions"].items():
            out[sym] = min(out.get(sym, "9999"), x["entry_date"])
    return out


def follow_renames(state):
    ren = D.read_renames()
    if not len(ren):
        return
    new = lambda k: D.renamed(k, state["last"], ren)
    for b in state["books"].values():
        b["positions"] = {new(k): v for k, v in b["positions"].items()}
        if b["orders"]:
            b["orders"]["sell"] = {new(k): v for k, v in b["orders"]["sell"].items()}
            b["orders"]["buy"] = [new(k) for k in b["orders"]["buy"]]


def check_coverage(p):
    n = p.traded.sum(axis=1)
    usual = np.median(n[-22:-1])
    if n[-1] < 0.9 * usual:
        raise D.DataError(f"Only {n[-1]} stocks traded on {p.dates[-1].date()}, usually about {int(usual)}")


def questions(p, mine):
    """Jumps no recorded action explains: (in stocks held at the time, all others)."""
    d = D.read_adjustments()
    known = set(zip(d.symbol[d.kind != "split"], d.date.astype(str)[d.kind != "split"]))
    ask, rest = [], []
    for s, day, f in D.find_gaps(p):
        if (s, day) not in known:
            (ask if s in mine and day > mine[s] else rest).append((s, day, f))
    return ask, rest


def make_veto(c, state):
    """A challenger may leave out stocks the news agent marked "avoid". The original rules never do."""
    b = state["books"][c["id"]]
    if not c.get("overrides", {}).get("skip_flagged") or not b["orders"]:
        return
    d = table("news")
    bad = set(d.symbol[(d.flag == "avoid") & (d.date == b["orders"]["decided"])])
    b["orders"]["buy"] = [s for s in b["orders"]["buy"] if s not in bad]


# ---------------------------------------------------------------- evening

def fetch():
    cfg = read(CONFIG / "books.json")
    state, now = load_state(cfg), now_ist()
    today = D.last_closed_day(now)
    with working("data", "Downloading NSE price files") as say:
        D.DAILY.mkdir(parents=True, exist_ok=True)
        D.refresh_reference()
        have = len(D.sessions())
        new = D.update(today, start=date.fromisoformat(cfg["history_from"]), workers=12)
        p = D.load()
        check_coverage(p)
        D.update_tri(date.fromisoformat(cfg["start_after"]), today)
        say.append(f"{p.traded[-1].sum():,} stocks priced for {p.dates[-1].date()}, {have + len(new):,} sessions of history")
        if str(p.dates[-1].date()) < str(today) and next_session(p.dates[-1].date()) <= str(today):
            say.append(f"The file for {today} is not out yet")
            if now.hour >= 20 or today < now.date():  # before the evening run it is simply too early
                incident("late price file", f"No NSE file for {today} at {now:%Y-%m-%d %H:%M}")
    with working("actions", "Checking splits, bonuses and jumps") as say:
        value = np.median(np.nan_to_num(p.value)[-60:], axis=0)
        mine = held(state)
        since = p.dates[-30].date() if D.ADJ.exists() else p.dates[0].date()
        errors = D.refresh_splits(sorted({p.syms[j] for j in np.argsort(-value)[:1200]} | set(mine)), since)
        newest = {a[:2]: a for d in p.dates[-6:] for a in D.nse_actions(d.date())}
        notes = D.reconcile(p, sorted(newest.values()))
        p = D.load()
        ask, rest = questions(p, mine)
        D.mark_unexplained(rest)
        if ask:  # NSE's own list settles a demerger without anyone's judgement
            split_off = set().union(*(D.nse_demergers(d.date()) for d in p.dates[-6:]))
            known = [a for a in ask if a[:2] in split_off]
            D.add_adjustments([(s, d, f, "demerger", "NSE's corporate-action list") for s, d, f in known])
            ask = [a for a in ask if a not in known]
        say.append(f"{len(D.read_adjustments()):,} price adjustments on file, {len(notes)} corrected from NSE's list, {len(ask)} questions on held stocks")
        if errors:
            incident("split check failed", f"{len(errors)} stocks: {errors[0]}")
        for s, d, f in ask:
            incident("price jump in a held stock", f"{s} {d} {f - 1:+.1%}")
            print(f"DECIDE: held stock {s} opened {f - 1:+.1%} on {d}. Find out why, then run mark-gap {s} {d} demerger|real")


def mark_gap(symbol, day, kind):
    f = [g for s, d, g in D.find_gaps(D.load()) if s == symbol and d == day]
    if not f or kind not in ("demerger", "real"):
        raise SystemExit("No unexplained jump for that stock and date, or the kind is not demerger/real")
    D.add_adjustments([(symbol, day, f[0] if kind == "demerger" else 1.0, kind, "checked by an agent")])


def close():
    cfg, ctl, lim, base = read(CONFIG / "books.json"), read(CONFIG / "control.json"), read(CONFIG / "limits.json"), S.rules()
    p = D.load()
    check_coverage(p)
    state = load_state(cfg)
    follow_renames(state)
    ask, _ = questions(p, held(state))
    if ask:
        raise D.DataError("Unexplained price jump in a holding: " + ", ".join(f"{s} on {d}" for s, d, _ in ask) + ". Run mark-gap first.")
    days = [str(d.date()) for d in p.dates]
    if state["last"] not in days:
        raise D.DataError(f"Prices do not reach back to the last processed session, {state['last']}")
    todo, T = [t for t, d in enumerate(days) if d > state["last"]], len(days) - 1
    old_plan = read(STATE / "plan.json", {})
    with working("regime", "Counting stocks above their 200-day average") as say:
        snap = S.snapshot(p, T, base)
        week, month = engine.ends(p, T)
        weak = snap.breadth < base["breadth_floor"]
        say.append(f"{snap.breadth:.0%} of {int(snap.liquid.sum())} liquid stocks are above it. " + ("The brake is checked today" if week else "The brake is next checked at the week's last close")
                   + (": positions go to half" if week and weak else ": full size" if week else ""))
    live, missed, alerts = books(cfg), [], []
    out = {"trades": [], "skips": [], "equity": [], "decisions": []}
    with working("trader", f"Booking fills for {len(todo)} session(s)") as say:
        for t in todo:
            day, late = days[t], int(old_plan.get("for") not in (None, days[t]))
            for c in live:
                b, r = state["books"][c["id"]], review.book_rules(c)
                before = b["equity"]
                make_veto(c, state)
                a, k, notes, dec = engine.step(b, p, t, r, halt=ctl["halt_buys"] or ctl["halt_all"], freeze=ctl["halt_all"])
                out["trades"] += [{**x, "book": c["id"], "late": late} for x in a]
                out["skips"] += [{**x, "book": c["id"]} for x in k]
                alerts += [f"{c['label']}: {x}" for x in notes]
                out["equity"].append({"date": day, "book": c["id"], "equity": round(b["equity"], 2), "cash": round(b["cash"], 2), "holdings": len(b["positions"]), "exposure": b["exposure"],
                                      "drawdown": round(1 - b["equity"] / b["peak"], 5), "nifty500": round(float(p.n500[t]), 2), "halt": int(ctl["halt_buys"] or ctl["halt_all"]), "freeze": int(ctl["halt_all"]), "late": late})
                if dec and c["id"] == cfg["default"]:
                    w, m = engine.ends(p, t)
                    o = b["orders"] or {"sell": {}, "buy": [], "exposure": b["exposure"]}
                    out["decisions"].append({"date": day, "week_end": int(w), "month_end": int(m), "breadth": round(dec.breadth, 4), "exposure": o["exposure"],
                                             "qualified": int(dec.qualify.sum()), "sells": len(o["sell"]), "buys": len(o["buy"])})
                why = risk.must_halt(b, c["label"], b["equity"] / before - 1, lim, day)
                if why and not ctl["halt_buys"]:
                    ctl["halt_buys"], ctl["note"] = True, why
            state["last"] = day
            if late:
                missed.append(day)
                incident("missed session", day)
        if missed:
            alerts.append(f"Processed late: {', '.join(missed[:5])}{' and more' if len(missed) > 5 else ''}. Trades on late sessions are marked and are not a timely record.")
        k = [x["side"] for x in out["trades"]]
        say.append(f"{k.count('BUY')} buys and {k.count('SELL')} sales booked" if todo else "No new session to book")
    with working("risk", "Checking limits") as say:
        sec = report.sectors()
        warn = [w for c in live for w in risk.warnings(state["books"][c["id"]], c["label"], sec, lim)]
        off = ctl["halt_buys"] or ctl["halt_all"]
        if off:
            alerts.append("Safety switch is on: " + (ctl["note"] or "set by hand"))
        say.append(f"{len(warn)} warnings. Buying is " + ("off" if off else "on"))
    with working("screener", "Ranking the leaders") as say:
        keep = {s: i for i, s in enumerate(S.ranked(p, snap, snap.hold_ok), 1)}
        good = S.ranked(p, snap, snap.qualify)
        one = lambda s: {"symbol": s, "sector": sec.get(s) or "Unmapped", "rank": keep[s], "score": round(float(snap.score[p.col[s]]), 1), "return_6m": round(float(snap.return_6m[p.col[s]]), 3),
                         "from_high": round(float(snap.from_high[p.col[s]]), 3), "close": round(float(p.raw_close[T, p.col[s]]), 2)}
        write(STATE / "screen.json", {"date": days[T], "breadth": round(snap.breadth, 4), "liquid": int(snap.liquid.sum()), "qualified": len(good), "leaders": [one(s) for s in good[:40]],
                                      "ranks": {s: keep.get(s) for s in held(state)}})
        say.append(f"{len(good)} stocks qualify. Top three: {', '.join(good[:3])}")
    with working("planner", "Writing the next orders") as say:
        nxt = next_session(days[-1])
        orders = {c["id"]: {"sell": [], "buy": []} if ctl["halt_all"] else engine.plan(state["books"][c["id"]], review.book_rules(c), p, halt=ctl["halt_buys"]) for c in live}
        d = orders[cfg["default"]]
        say.append(f"For {nxt}: {len(d['buy'])} buys, {len(d['sell'])} sales" if d["buy"] or d["sell"] else f"Nothing to trade on {nxt}. Stocks change after each month's last close")
    for name, rows in out.items():  # everything is computed; save it together
        log(name, rows)
    write(CONFIG / "control.json", ctl)
    write(STATE / "ledger.json", state)
    write(STATE / "plan.json", {"as_of": days[-1], "for": nxt, "books": orders})
    write(STATE / "alerts.json", {"date": days[-1], "alerts": list(dict.fromkeys(alerts)), "warnings": warn, "new": len(todo)})
    audit("close", "ok", D.DAILY / f"{days[-1]}.csv.gz", len(todo), len(out["trades"]), f"plan for {nxt}")
    print("PLANNED BUYS: " + (", ".join(planned()) or "none"))


def planned():
    return sorted({o["symbol"] for v in read(STATE / "plan.json", {"books": {}})["books"].values() for o in v["buy"]})


def notices():
    names = planned()
    found = D.notices(names, D.sessions()[-10:])
    for s in names:
        print(f"== {s}")
        print("\n".join(f"{d}: {t}" for x, d, t in found if x == s) or "no announcements")


def news(symbol, flag, text, source):
    plan = read(STATE / "plan.json")
    if flag not in ("clear", "caution", "avoid") or symbol not in planned():
        raise SystemExit("The flag must be clear, caution or avoid, and the stock must be a planned buy")
    log("news", [{"date": plan["as_of"], "for": plan["for"], "symbol": symbol, "flag": flag, "note": " ".join(text.split())[:200], "source": source[:300]}])


# ---------------------------------------------------------------- audit

def verify():
    """Rebuild every session from raw prices and the frozen rules, and compare with the saved ledger."""
    cfg, saved = read(CONFIG / "books.json"), read(STATE / "ledger.json")
    S.rules()
    if not saved or saved["last"] == cfg["start_after"]:
        print("VERIFY: nothing to check yet, no session has been processed.")
        return
    p, eq, tr, bad = D.load(), table("equity"), table("trades"), []
    days = [str(d.date()) for d in p.dates]
    for c in cfg["books"]:
        old = saved["books"].get(c["id"])
        if not old:
            continue
        r, e = review.book_rules(c), eq[eq.book == c["id"]].set_index("date")
        b, n = engine.new_book(float(cfg["capital"]), old["start_after"]), 0
        for t, d in enumerate(days):
            if old["start_after"] < d <= saved["last"] and d in e.index:
                make_veto(c, {"books": {c["id"]: b}})
                a, _, _, _ = engine.step(b, p, t, r, halt=bool(e.halt[d]), freeze=bool(e.freeze[d]))
                n += len(a)
                if abs(b["equity"] - e.equity[d]) > 0.02:
                    bad.append(f"{c['id']} {d}: replay {b['equity']:.2f}, ledger {e.equity[d]:.2f}")
                    break
        qty = lambda x: {s: z["qty"] for s, z in x["positions"].items()}
        if qty(b) != qty(old):
            bad.append(f"{c['id']}: holdings differ")
        if n != (tr.book == c["id"]).sum():
            bad.append(f"{c['id']}: {n} trades in the replay, {(tr.book == c['id']).sum()} in the ledger")
    audit("verify", "different" if bad else "ok", D.DAILY / f"{days[-1]}.csv.gz", detail="; ".join(bad))
    if bad:
        incident("ledger mismatch", bad[0])
        print("VERIFY FAILED: " + "; ".join(bad))
        sys.exit(3)
    print(f"VERIFY OK: {eq.date.nunique()} sessions replayed. Values, holdings and trade counts match.")


def evening():
    fetch()
    close()
    report.evening()


COMMANDS = {"evening": evening, "fetch": fetch, "close": close, "report": report.evening, "weekly": report.weekly, "verify": verify, "review": review.show, "news": news, "notices": notices,
            "mark-gap": mark_gap, "incident": incident, "dashboard": report.dashboard,
            "challenger": lambda *a: review.add_challenger(*a, str(now_ist().date())), "retire": lambda *a: review.retire(*a, str(now_ist().date())),
            "add-agent": lambda *a: review.add_agent(*a, str(now_ist().date()))}


def main(args):
    if not args or args[0] not in COMMANDS:
        raise SystemExit(__doc__)
    try:
        COMMANDS[args[0]](*args[1:])
    except (D.DataError, S.RulesChanged) as e:
        audit(args[0], "stopped", detail=e)
        incident(f"{args[0]} stopped", e)
        report.stopped(args[0], e)
        print(f"STOPPED, nothing was traded: {e}")
        sys.exit(2)


if __name__ == "__main__":
    main(sys.argv[1:])
