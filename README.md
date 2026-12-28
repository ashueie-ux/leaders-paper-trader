# Leaders Near Highs: paper trader

A cloud paper-trading test of one momentum strategy on NSE stocks, run by a team of agents. **No real orders are placed, and the strategy is not proven.**

- [Trading rules](RULES.md)
- [Backtest report](research/strategy.md)
- Dashboard: `docs/index.html`, published with GitHub Pages when the repository is public

| When (IST) | Job | Agents |
|---|---|---|
| Weekdays 20:17 | [Evening run](.github/workflows/evening.yml), on GitHub Actions | Data, Corporate actions, Market brake, Paper trader, Risk, Screener, Planner, Reporter |
| Saturday 11:37 | [Review](agents/review.md), a scheduled Claude task | News, Auditor, Improver |

Plain Python makes every trading decision. The Claude agents read news, audit and repair. They cannot change an order.

**Alerts:** when there are orders, fills or a problem, the evening run opens a GitHub issue assigned to the owner, and GitHub emails it. Quiet days send nothing.

**Data:** NSE's official daily files, with Yahoo for splits and late index closes.

Run the tests with `python3 -m pytest -q`. This is a research tool, not investment advice.
