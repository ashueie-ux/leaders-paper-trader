# Spec v1 (frozen 2026-12-28 before any run). Numbers marked * are ours, not SnehaSSR's.
Universe: NSE EQ/BE from daily bhavcopy (delisted included), median 20d value >= Rs 5 cr*, >=252 sessions history.
Sector: in top 30%* of macro sectors by median 3-month return, >=3 stocks* with a fresh breakout in last 20 sessions.
Business: sales & profit growth YoY >=15%, or loss-to-profit. Tested separately if point-in-time results can be had.
Stage: close > 150d (30wk) average, average higher than 20 sessions ago; close > 200d average (the owner's standing rule).
Strength: beats Nifty 500 over 63 and 126 sessions*.
Setup A: close above highest high of prior 750 sessions (or all history if shorter), first such close in 20 sessions*.
Setup B: within 60 sessions* after an A signal: low within 3%* of the level, close >= level, close up on day.
Volume: A-day traded value >= 1.5x* 20d average.
Entry: next open; skipped if locked at one price, or stop wider than 8%*. Stop: signal-day low.
Size: risk 1%* of equity, max 10 positions*, max 15%* each, max 1% of 20d value, no leverage. Rank: 6-month return. Capital Rs 10 lakh*.
Exit 1: sell 1/3* when close > 1.25x 50d average. Exit 2: sell 1/3* on lower high + close under last swing low (5-bar pivots).
Exit 3: rest on weekly close < 150d average. Stops intraday, gap fills at open, no sale while locked limit-down.
Costs: STT 0.1% both, stamp 0.015% buy, exchange+SEBI+GST 0.0038% both, DP Rs 15.34/sale, slippage 0.10% (>=Rs 50 cr/day) or 0.25%. Zero brokerage. Idle cash earns 0. Dividends ignored.
Development period 2013-2022. Check period 2023-2026, opened once after choices are fixed. It is NOT a clean holdout: this project already studied breakouts on it.
Improvement rule: variants ranked on 2013-2022 only by CAGR/max drawdown; a variant must also beat v1 in both 2013-17 and 2018-22, and neighbours of its settings must hold up.

## v1 result, 2013-2022: CAGR 10.3%, max drawdown -53.2% (Nifty 500 TRI 14.0%, -38.2%). Engine tests passed. v1 loses to the index.
## Improvement grid, declared before running (2013-2022 only)
signal {A breakout, A+retest}; sector filter {on, off}; fixed stop from signal close {8,12,16,20%}; trend exit weekly close below {50d,100d,150d}; partial sales {on, off}; market {none, no new buys when Nifty 500 < its 200d average, same + sell all}; positions {10 at 10%, 20 at 5%}. Equal weight. 2x2x4x3x2x3x2 = 576 trials.

## Grid 1 result: median variant CAGR 12%, drawdown -40%. Helpful on average: sector filter, 12% stop, slow 150d exit, no partial sales. Index filter did little.
## Round 2, declared before running (2013-2022 only)
2a Breakouts with those settings: signal {A, A+retest}; rank {6m return, 6m/volatility, (6m+12m)/volatility}; market checked weekly {none, breadth (share of liquid stocks above their 200d average) <40% stops new buys, same + sell all}; positions {10,15,20}; median traded value {5,20 cr}. 108 trials.
2b Leaders, no breakout trigger: month-end ranking of liquid stocks above rising 150d and 200d averages that beat the Nifty 500; score {6m/vol, 12m/vol, (6m+12m)/vol}; hold top {15,20,30}, sell when outside top 2N or below 200d average at month end; within {any, 15%} of the 3-year high; market {none, index <200d sell all, breadth <40% sell all}; {5,20 cr}. 108 trials.

## Round 2 result: breakouts (2a) median CAGR about 11%. Leaders (2b) median about 20%, drawdown about -43%; within 15% of the 3-year high helped, market switches did not help CAGR.
## Round 3, declared before running (2013-2022 only): cut drawdown of leaders near highs
score {6m/vol, (6m+12m)/vol}; hold {20,30}; trailing stop from peak close {none,20%,25%}; weekly exit below 150d average {off,on}; exposure overlay, set weekly, cost 0.3% of change {none, volatility target 15% (40-day), half exposure when breadth <40%}. 72 trials.
Choice rule: highest median CAGR/drawdown over the setting and its one-step neighbours, not the single best row.

BUG FIX: in the first run of rounds 2b and 3 the month-end sell check only ran when month end was also a week end (90 of 203 months). Fixed and both rounds rerun; the first runs stay counted as trials.

## CHOSEN v2, frozen before opening 2023-2026
Two settings tied on the choice rule (0.832 with a 25% trailing stop, 0.831 without). The simpler one without the trailing stop is taken.
Month end, after close: eligible = EQ/BE, median 20d value >= Rs 5 cr, >=252 sessions, close > rising 150d average and > 200d average, beats Nifty 500 over 63 and 126 sessions, close within 15% of the 3-year high. Score = 126-session return / 126-day daily volatility. Hold 30 equal slots. Sell at next open if below 200d average, under Rs 5 cr, or outside the top 60 by score among liquid stocks above their 200d average. Fill free slots with the highest-scoring eligible stocks. No stop, no partial sales.
Weekly: if fewer than 40% of liquid stocks are above their 200d average, cut every holding to half; restore when back to 40% or more.
Success on 2023-2026 (set now): CAGR above Nifty 500 TRI and max drawdown no worse than -35%.

## Earnings filter test, declared before any earnings data was joined
Latest quarter whose broadcast time is before the rebalance date, against the same quarter a year earlier (same consolidated/standalone type; consolidated preferred; within 200 days old). Applied to new buys only, everything else is v2.
E1 sales >=15% and profit >=15%; E2 = E1 or loss-to-profit (her rule); E3 profit up at all or loss-to-profit; E4 also sell holdings failing E3. No data = not bought; control C0 = v2 limited to stocks with data.
Adopt only if CAGR and CAGR/drawdown both beat C0 and v2 on 2013-2022, and CAGR beats C0 in both halves. 2023-2026 is spent, so it is shown for information only.

## Earnings result: none of E1-E4 beat v2 or passed the rule. v2 stays. (First run had lakhs/rupees mixed; fixed and rerun, same conclusion.)
