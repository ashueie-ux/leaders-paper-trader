# Audits

## 2027-01-02: FAIL

The ledger is correct up to 31 December, but Friday's evening run failed, so the 1 January session is not booked yet.

| Step | Result | Evidence |
|---|---|---|
| Tests | PASS | 11 passed, including 2 added today |
| Ledger rebuild | PASS | `verify`: 3 sessions replayed; values, holdings and trade counts match |
| Rules, limits, books, engine | PASS | Only the first commit, 353ec9b, touches them. The rules fingerprint is the same in every audit row. `research/log.csv` does not exist yet because nothing has been changed |
| Trade prices against another source | UNKNOWN | No trades booked yet, so none to sample. As a check on the data only, 1 January open and close for DIVISLAB, KRISHANA, SAMBHV, ETERNAL and MACPOWER match the NSE Bhavcopy tool |
| Weekday runs | FAIL | Scheduled runs for 29, 30 and 31 December succeeded. Both runs for 1 January (53202445100 and 53211717789) failed with "File is not a zip file" |
| Alerts | FAIL | The crash was not a handled error, so no alert was raised. The alert for 31 December was raised as issue 1 |
| Incidents and late flags | PASS | One late price file on 29 December, one stopped evening on 1 January, no late sessions |
| Special sessions | UNKNOWN | A web search found no announced weekend or holiday session beyond the one on file, but the full NSE circular list was not read |
