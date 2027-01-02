# Improvement notes

## 2027-01-02

- **Fault:** both evening runs for 1 January crashed. NSE answered a zip request with something else. Which date's file it was is not in the log, and the same addresses answered normally on Saturday morning, so the exact cause is not known.
- **Seen in the logs:** GitHub starts the evening run 5 to 7 hours late, after midnight in India. The run then also asked NSE for the new calendar day, which had no session yet.
- **Fix:** a wrong answer is now retried, then stops the run cleanly with an alert. A run before 16:00 asks only for dates up to the day before, and logs a missing file after midnight too. Two tests added. No rule, limit or booked trade is affected.
- **To watch:** the `late` mark compares the plan's date with the session being booked. When a run catches up two sessions, the first (the one missed) is marked on time and the second late. Left alone, because it writes to the ledger records.
- **Gate:** 3 of 63 sessions, 0 of 30 closed trades. No rule change considered. No new agent: no fault kind has been logged three times.
