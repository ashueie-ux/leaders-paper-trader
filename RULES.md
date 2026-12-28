# Paper-trading rules: Leaders Near Highs v2

**Frozen on 28 December 2026, before the first session on 29 December 2026.** No real orders are placed and there is no broker code here. The numbers are in `config/rules.json`. Every run checks that file's fingerprint before it trades.

The book starts with ₹10,00,000 of virtual money.

## Buying, after the last close of each month

A stock qualifies when all of these are true:

1. NSE main board (EQ or BE series), at least 252 sessions of history, and a median of ₹5 crore or more traded a day over 20 sessions
2. Close above its 200-day average
3. Close above its 150-day average, and that average is higher than 20 sessions ago
4. Better return than the Nifty 500 over both 63 and 126 sessions
5. Close within 15% of its highest price in the last 750 sessions

Stocks are ranked by their 126-session return divided by the standard deviation of their daily returns. The book holds up to 30, about 3.3% each. Free places go to the highest-ranked qualifiers.

## Selling, after the last close of each month

A holding is sold when it closes below its 200-day average, trades less than ₹5 crore a day, or ranks below 60th among liquid stocks above their 200-day average. There is no stop-loss and no profit target.

## Market brake, after the last close of each week

When fewer than 40% of liquid stocks are above their 200-day average, every position is cut to half. Full size returns when the share is back at 40%.

## Fills

NSE's official opening price of the next session, whole shares, sales first. A stock locked at one price all day is not filled: its sale waits and its buy is dropped. One order never exceeds 1% of the stock's daily traded value.

Costs per side: taxes and charges of about 0.10% to 0.12%, a ₹15.34 depository charge on sales, and slippage of 0.10% (₹50 crore or more a day) or 0.25%. Brokerage, dividends, interest on cash and income tax are left out.

Splits, bonuses and demergers are applied on the ex-date. A demerged part is treated as if its value stayed in the holding.

## Limits added for paper trading

| Limit | Action |
|---|---|
| The book falls 43.8% from its peak, 1.5 times the backtest's worst | Buying stops, the owner decides |
| The book moves more than 12% in one day | Buying stops until someone checks the data |
| Down 20%, one stock above 12%, one sector above 35% | Warning |

**Off switch:** set `halt_buys` or `halt_all` to `true` in `config/control.json`.

## Paper gate

63 sessions, 30 closed trades, and a 63-session return between -14.2% and +31.2% with no fall beyond 25.0%. Those are the 5% to 95% limits of the backtest's own 63-session stretches. Until then no rule may be changed.

This is a research tool, not investment advice.
