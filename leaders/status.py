"""What each agent is doing, for the dashboard. Standard library only, so it runs before anything is installed.

  python3 -m leaders.status news start "Reading news on 12 planned buys"
  python3 -m leaders.status news done "2 flagged"
  python3 -m leaders.status news failed "No source reachable"

Each call pushes one small file to the `status` branch, which the dashboard reads every minute. The same file is kept in
docs/agents.json and reaches main with the job's own commit. A failure here never stops a job.
"""
import json, os, subprocess, sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "docs" / "agents.json"
STATES = {"start": "working", "done": "done", "failed": "failed"}
KEEP = 160


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def git(*a, **k):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, timeout=60, **k)


def read():
    """The newer of the local file and the status branch, so nothing is lost when a run dies before its commit."""
    out = [{"updated": "", "agents": {}, "log": []}]
    if FILE.exists():
        out.append(json.loads(FILE.read_text()))
    r = git("show", "origin/status:agents.json")
    if not r.returncode:
        out.append(json.loads(r.stdout))
    return max(out, key=lambda d: d["updated"])


def record(agent, event, message="", when=None):
    known = {a["id"] for a in json.loads((ROOT / "agents" / "registry.json").read_text())}
    if agent not in known:
        raise SystemExit(f"Unknown agent {agent}. Known: {', '.join(sorted(known))}")
    when, d = when or now(), read()
    old = d["agents"].get(agent, {})
    message = " ".join(str(message).split())[:240]
    d["agents"][agent] = {"state": STATES[event], "message": message, "started": when if event == "start" else old.get("started", when), "finished": None if event == "start" else when}
    d["log"] = (d["log"] + [{"t": when, "agent": agent, "event": event, "message": message}])[-KEEP:]
    d["updated"] = when
    FILE.parent.mkdir(exist_ok=True)
    FILE.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")


def publish():
    """Commit the file on top of the status branch without touching the working tree. Returns a problem or None."""
    for _ in range(2):
        git("fetch", "-q", "origin", "+refs/heads/status:refs/remotes/origin/status")
        tip = git("rev-parse", "-q", "--verify", "refs/remotes/origin/status").stdout.strip()
        blob = git("hash-object", "-w", str(FILE)).stdout.strip()
        tree = git("mktree", input=f"100644 blob {blob}\tagents.json\n").stdout.strip()
        c = git("commit-tree", tree, "-m", "status", *(["-p", tip] if tip else []))
        if c.returncode:
            return c.stderr
        p = git("push", "-q", "origin", f"{c.stdout.strip()}:refs/heads/status")
        if not p.returncode:
            git("update-ref", "refs/remotes/origin/status", c.stdout.strip())
            return None
    return p.stderr


def tell(agent, event, message=""):
    try:
        record(agent, event, message)
        problem = None if os.environ.get("LEADERS_OFFLINE") else publish()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as e:
        problem = e
    print(f"[{agent}] {STATES[event]}{': ' + message if message else ''}" + (f" (dashboard not updated: {str(problem).strip()[:200]})" if problem else ""), flush=True)


@contextmanager
def working(agent, message):
    """Run a stage as an agent. Append to the yielded list to set the closing message."""
    tell(agent, "start", message)
    said = []
    try:
        yield said
    except BaseException as e:
        tell(agent, "failed", str(e) or type(e).__name__)
        raise
    tell(agent, "done", " ".join(said) or message)


if __name__ == "__main__":
    if not 3 <= len(sys.argv) <= 4 or sys.argv[2] not in STATES:
        raise SystemExit(__doc__)
    tell(*sys.argv[1:])
