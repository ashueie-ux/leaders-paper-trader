# Saturday review: News, Auditor, Improver

Read `AGENTS.md` first. Work in this order.

## 0. Open questions

Run `python3 -m leaders.run fetch` (two to four minutes in a fresh container). For each `DECIDE:` line, find out why the held stock jumped, from an exchange filing or two news reports, then run `mark-gap SYMBOL DATE demerger|real`. If you cannot tell, do not guess: log it and leave it. If the weekday run had stopped for this, run `python3 -m leaders.run close` and `python3 -m leaders.run report` afterwards.

## 1. News agent

1. `python3 -m leaders.status news start "Reading company news"`
2. If `state/plan.json` has buys, `python3 -m leaders.run notices` prints what each company told NSE in the last ten sessions. Look for auditor resignation, regulator action, promoter selling or pledging, rating cuts and fund raising. Search the web once for each stock whose notices raise a question. Use a report only if you can read its date.
3. Record each one: `python3 -m leaders.run news SYMBOL clear|caution|avoid "One plain sentence with the date" "NSE announcements or the URL"`. `avoid` is only for serious trouble confirmed by a filing or two reports. Flags never stop a paper trade. They are kept so the improver can test later whether they would have helped.
4. `python3 -m leaders.status news done "N checked, N flagged"`

## 2. Auditor

Assume something is wrong and look for it.

1. `python3 -m leaders.status auditor start "Rebuilding the ledger from raw prices"`
2. `python3 -m pytest -q`, then `python3 -m leaders.run verify`.
3. `git log --oneline -- config/rules.json config/limits.json config/books.json leaders/engine.py leaders/strategy.py`. A commit since the last audit needs a matching line in `research/log.csv`. A change to the default book, the limits or the rules needs the owner's approval on record there. If there is none, that is a CRITICAL finding.
4. Take five random trades from `state/trades.csv` booked since the last audit and compare each price with another source, such as the NSE Bhavcopy tool or Groww. Prices before a later split differ by its factor.
5. Read `state/incidents.csv` and the `late` column for repeated failures. Check in GitHub Actions that every weekday run finished.
6. Add PASS, FAIL or UNKNOWN for each step, with evidence, under today's date in `research/audits.md`. What you could not check is UNKNOWN, never PASS.
7. If NSE has announced a session on a coming weekend or holiday, add it to `special_sessions` in `config/holidays.json`. In December, add the new year's holidays from the NSE circular.
8. `python3 -m leaders.status auditor done "..."`

## 3. Improver

Make the system better without fooling ourselves. "No change needed" is a good result.

1. `python3 -m leaders.status improver start "Reviewing the week"`, then `python3 -m leaders.run review`.
2. **Faults, any week:** you may fix bugs in data download, reports, the dashboard, status messages, the workflow and the job files. Add a test for each fix. `pytest`, `fetch` and `verify` must all pass. If a fix would change a booked trade, do not apply it. Describe it in the summary. Never touch `config/rules.json`, `config/limits.json`, `strategy.py`, `engine.py`, `risk.py`, `review.py` or `state/`.
3. **New agents:** if one kind of fault has been logged three times and neither code nor an existing agent can handle it, write `agents/<id>.md` with one job, its inputs, its output and a target you can measure. Then `python3 -m leaders.run add-agent ID "Name" "What it does" review "fault kind"`. The command refuses if the fault was not logged often enough. New agents can read and warn. They cannot trade, change rules or create agents. On an agent's `review` date, remove it if it missed its target.
4. **Rules, only after the paper gate:** if `improvement_unlocked` is false, stop here and do not suggest any rule change. If it is true, you may start one challenger when logged paper results support it: `python3 -m leaders.run challenger C1 near_high=0.03 "one plain sentence"`. Others: `slots`, `keep_rank`, `breadth_floor`, `weak_exposure`, `skip_flagged=1`. It runs as a separate paper book. Do not search past prices for the best number: that history has been used more than a thousand times.
5. Retire a challenger that is not clearly better after 126 sessions. Recommend one only with 63 sessions, 30 closed trades, a higher return and no larger fall than the original over the same dates. **Only the owner can replace the default book.**
6. Add what you found to `research/notes.md`. `python3 -m leaders.status improver done "..."`

## 4. Agents added later

For each entry in `agents/registry.json` with a `created` date, follow `agents/<id>.md` with its own start and done messages.

## 5. Finish

Commit and push as `AGENTS.md` says. End with a short summary for the owner: the audit verdict, `python3 -m leaders.run weekly` in plain words, anything flagged, and anything that needs their decision.
