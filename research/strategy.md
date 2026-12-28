# Our strategy: Leaders Near Highs (v2)

Prepared 28 Dec 2026. Built from @SnehaSSR's rules, then changed where testing showed they lost money.
Status: **ready for paper trading, not for real money yet.** Not investment advice.

## 1. Result

After trading costs, before tax, starting with Rs 10 lakh:

| | CAGR | Max drawdown | Sharpe |
|---|---|---|---|
| **Our strategy, 2013 to 2026** | **27.1%** | **-29.2%** | 1.25 |
| Nifty 500 with dividends | 13.6% | -38.2% | 0.89 |
| SnehaSSR's rules as first written down | 8.2% | -53.2% | 0.49 |

| Period | Use | Our CAGR | Our drawdown | Nifty 500 CAGR | Nifty 500 drawdown |
|---|---|---|---|---|---|
| 2013 to 2022 | Used to choose the rules | 25.6% | -28.6% | 14.0% | -38.2% |
| 2023 to 2026 | Opened once, after rules were fixed | 33.4% | -29.1% | 12.7% | -18.4% |

After estimated tax (20% short-term, 12.5% long-term, plus 4% cess), CAGR is about 23% for 2013 to 2026 and 28% for 2023 to 2026.

**Plan for less than this.** Reasonable stress cases gave 18% to 29% CAGR, with drawdowns of 25% to 40%.

## 2. The rules

**Universe.** NSE main-board shares (EQ or BE series) with at least 252 sessions of history and median traded value of Rs 5 crore or more over 20 sessions.

**Month end, after the close: which stocks qualify to buy**
1. Close above the 200-day average
2. Close above the 150-day (30-week) average, and that average is higher than 20 sessions ago
3. Beats the Nifty 500 over both 63 and 126 sessions
4. Close within 15% of the 3-year high (or of the highest price since listing, if shorter)

**Score.** 126-session return divided by the standard deviation of daily returns over 126 sessions. This favours steady climbers over wild ones.

**Portfolio.** 30 equal slots of about 3.3% each. Fill free slots with the highest scores. Buy at the next session's open.

**Sell at the next open after month end if any of these is true**
1. Close is below the 200-day average
2. Median traded value has dropped below Rs 5 crore
3. Score is outside the top 60 among liquid stocks above their 200-day average

**Market brake, checked on the last session of each week.** If fewer than 40% of liquid stocks are above their 200-day average, cut every holding to half. Return to full size when it is back to 40% or more.

**Never:** buy a stock locked at one price all day, put more than 1% of a stock's daily traded value in one order, or borrow.

There is no stop-loss and no profit target. A 20% or 25% trailing stop was tested and lowered CAGR by about 2 to 3 points.

## 3. What came from SnehaSSR and what changed

| Her idea | Verdict | In our strategy |
|---|---|---|
| Stage 2 uptrend, rising 30-week average | Kept | Yes |
| Relative strength against the Nifty | Kept, though it added little beside the score | Yes |
| Stocks near multi-year highs | Kept | Yes, within 15% |
| Buy on the breakout day with high volume | About 11% to 12% CAGR across variants, below the index | Dropped |
| Tight stop below the breakout candle | 84% to 86% of trades lost | Dropped |
| Selling in thirds | Lowered CAGR by about 3 points | Dropped |
| Strong sector first | Helped breakout trades | Not tested with the new rules |
| Earnings growth of 15% or more | Tested on NSE's own past results: lower CAGR in 2013 to 2022 | Left out, see section 5a |

Turning her words into numbers was our work, so the 8.2% measures our version of her rules, not her own trading.

## 4. Year by year (%)

| | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ours | -0.6 | 72.6 | 15.5 | -16.4 | 101.7 | -7.8 | 6.6 | 64.8 | 89.8 | -5.0 | 67.9 | 42.7 | -8.7 | 33.5 |
| Nifty 500 | 5.2 | 39.7 | 0.6 | 5.2 | 37.4 | -2.3 | 8.9 | 18.3 | 31.6 | 4.3 | 27.4 | 16.4 | 7.9 | 0.5 |

It trailed the index in 6 of 14 years (2013, 2016, 2018, 2019, 2022, 2025). Most of the profit comes from a few strong years.

Trades: 1,541. About 45% made money: average win +27.5%, average loss -12.1%, median holding about 47 sessions. The portfolio turns over about 7 times a year.

## 5. Stress test (2013 to 2022)

| Case | CAGR | Max drawdown |
|---|---|---|
| Base | 25.6% | -28.6% |
| Costs doubled | 23.3% | -33.2% |
| Costs tripled | 19.5% | -34.5% |
| 1% slippage on every order | 18.9% | -36.4% |
| Orders one day late | 24.5% | -33.9% |
| Orders three days late | 24.7% | -40.0% |
| Every stock that stops trading goes to zero | 23.5% | -29.1% |
| Rebalance 3, 7, 10 or 15 sessions later | 22.2% to 25.7% | -29.7% to -38.1% |
| 24 or 36 stocks instead of 30 | 29.0% / 22.8% | -29.3% / -36.4% |
| Within 12% or 18% of the high | 24.5% / 27.1% | -28.5% / -29.3% |
| Score over 100 or 150 days | 22.3% / 23.8% | -33.2% / -29.0% |
| No market brake | 26.9% | -35.8% |
| Only stocks trading Rs 20 crore or more | 17.9% | -32.1% |
| Capital Rs 1 crore | 25.4% | -27.8% |
| Capital Rs 10 crore | 13.5% | -18.1% |

- **Capacity:** works up to about Rs 1 crore. At Rs 10 crore, the 1% order limit leaves much of the money idle.
- **Worst falls:** -28.6% (January to June 2022, not recovered by the end of 2022) and -28.4% (September 2018 to March 2020, recovered August 2020).
- **Reshuffled history (2,000 runs):** the typical worst drawdown was -36.5%, and 1 run in 10 lost more than half. Be ready for a deeper fall than -29%.

### 5a. Earnings filter

Tested on 14,769 quarterly result filings from NSE. Each result counted only after its broadcast time. The four versions and the pass mark were fixed before the data was joined. To pass, a version had to beat both comparison rows below on 2013 to 2022.

| Version | CAGR 2013 to 2022 | Max drawdown | CAGR 2023 to 2026 (information only) |
|---|---|---|---|
| **Our strategy, no earnings filter** | **25.6%** | **-28.6%** | 33.4% |
| Only stocks with results data | 21.7% | -35.2% | 32.0% |
| Sales and profit both up 15% or more | 14.5% | -39.2% | 33.2% |
| Same, or a loss turned to profit (SnehaSSR's rule) | 17.2% | -41.5% | 30.2% |
| Profit up, or turned positive | 21.8% | -36.5% | 28.2% |
| Same, and sell when it fails | 23.7% | -32.3% | 28.1% |

None passed, so the rules stay as they are. A likely reason is that a strong price already reflects good results. Results were missing for about 12% to 24% of candidates before 2021, which weakens this test. The "only stocks with results data" row shows how much of the drop comes from that gap.

### 5b. Does the start date matter?

Starting fresh in each of 132 different months and holding for three years:

| | Worst 5% | Median | Best 5% |
|---|---|---|---|
| Our CAGR | 13.0% | 26.0% | 45.8% |
| Nifty 500 CAGR | 4.5% | 14.8% | 23.4% |

It beat the index from every start month, though these windows overlap heavily, so they are far fewer than 132 independent tests. **Recent starts were weaker:** money put in at the start of January 2024 made 11.5% a year to December 2026, against 8.1% for the index.

## 6. Could it be luck?

| Check | Result | Pass? |
|---|---|---|
| Beats random picks from the same qualifying stocks (1,000 runs) | Beat all 1,000; random median 15.9% | Yes |
| Beats random liquid stocks (1,000 runs) | Beat all 1,000; random median 8.0% | Yes |
| Beats the index on 2023 to 2026, drawdown under 35% (limits set in advance) | 33.4% against 12.7%, -29.1% | Yes |
| Profitable at double costs and with nearby settings | Yes | Yes |
| Profitable without its best 5% of trades | Average trade falls from +5.8% to -0.85% | **No** |
| Deflated Sharpe, which allows for the 1,152 runs tried (needs 95%) | 87% | **No** |
| Chance that picking the best variant was overfitting (needs under 20%) | 74% | **No** |

The three failures matter. Skipping the few big winners would wipe out the gains, so every signal has to be followed. And because many variants were tried, part of the 2013 to 2022 return is probably selection luck. The 2023 to 2026 result is the stronger evidence, but it is not perfectly clean: this project had already studied breakouts in those years.

For comparison, momentum index values (before fund costs) rose 11.5% a year (Nifty200 Momentum 30) and 18.5% a year (Nifty Midcap150 Momentum 50) from the end of 2022 to 28 Dec 2026, against 30.8% for ours on the same dates within the 2013 to 2026 run.

## 7. Limits

- Prices are NSE's own daily files, including delisted stocks. Splits, bonuses, rights and demergers were adjusted. Of 68 stocks compared with Yahoo, 58 matched; three of the 10 differences were traced and our prices looked right in two of them. A few small errors may remain.
- Dividends are not credited to our strategy, but they are in the index figure. That works against us.
- Brokerage is taken as zero. Slippage is assumed at 0.10% for large and 0.25% for smaller stocks. Real fills may be worse.
- Many holdings are small companies that can lock at the lower circuit, when selling is impossible.
- Two test programs written separately agreed on the 2013 to 2022 result (25.6% and 26.9% CAGR). The lower one is reported.
- A month-end sell-check bug was found and fixed during testing. Results above are after the fix.

## 8. Before using real money

1. Paper trade for at least 3 months and 30 closed trades.
2. Then start with about a quarter of the planned amount.
3. Stop new buys and review if drawdown passes -44% (1.5 times the backtest's worst).
4. Do not change the rules during paper trading.
