"""Append-only text records in state/, and small helpers shared by the commands."""
import csv, hashlib, json, os, subprocess
from datetime import datetime, timedelta, date
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
STATE, CONFIG, OUT, DOCS, RESEARCH = (ROOT / d for d in ("state", "config", "out", "docs", "research"))
FIELDS = {
    "trades": ["date", "book", "side", "symbol", "qty", "price", "value", "fee", "reason", "signal", "entry_date", "entry", "pnl", "pnl_pct", "late"],
    "skips": ["date", "book", "side", "symbol", "reason"],
    "equity": ["date", "book", "equity", "cash", "holdings", "exposure", "drawdown", "nifty500", "halt", "freeze", "late"],
    "decisions": ["date", "week_end", "month_end", "breadth", "exposure", "qualified", "sells", "buys"],
    "news": ["date", "for", "symbol", "flag", "note", "source"],
    "incidents": ["time", "kind", "detail"],
    "audit": ["time", "command", "result", "prices_to", "prices_sha256", "rules_sha256", "code", "sessions", "trades", "detail"],
}


def log(name, rows):
    path = STATE / f"{name}.csv"
    fresh = not path.exists()
    path.parent.mkdir(exist_ok=True)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, FIELDS[name], lineterminator="\n")
        if fresh:
            w.writeheader()
        w.writerows(rows)


def table(name):
    f = STATE / f"{name}.csv"
    return pd.read_csv(f, keep_default_na=False, na_values=[""]) if f.exists() else pd.DataFrame(columns=FIELDS[name])


def read(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def write(path, obj):
    path.parent.mkdir(exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def now_ist():
    return datetime.now(ZoneInfo("Asia/Kolkata"))


def next_session(last):
    """The first trading day after `last`, from the exchange calendar."""
    cal = read(CONFIG / "holidays.json")
    d = date.fromisoformat(str(last)) + timedelta(1)
    while str(d) not in cal["special_sessions"] and (d.weekday() > 4 or str(d) in cal["holidays"]):
        d += timedelta(1)
    return str(d)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16] if path.exists() else ""


def incident(kind, detail):
    """A fault worth remembering. Three of one kind allow the improver to create an agent for it."""
    log("incidents", [{"time": now_ist().strftime("%Y-%m-%d %H:%M"), "kind": kind, "detail": " ".join(str(detail).split())[:300]}])


def audit(command, result, prices=None, sessions=0, trades=0, detail=""):
    code = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    log("audit", [{"time": now_ist().strftime("%Y-%m-%d %H:%M"), "command": command, "result": result, "prices_to": prices.name[:10] if prices else "",
                   "prices_sha256": sha(prices) if prices else "", "rules_sha256": sha(CONFIG / "rules.json"), "code": code, "sessions": sessions,
                   "trades": trades, "detail": " ".join(str(detail).split())[:300]}])
