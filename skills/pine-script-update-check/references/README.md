# Alert dialog

[Full README](https://github.com/FibAlgo/pine-script-update-check) · TradingView can change this at any time.

### 5. Which lines cause the “can get repainted” caution

When a user creates an alert on your script, TradingView may show an orange caution that the script “can get repainted”. We opened the alert window for 18 small scripts:

| Caution | No caution |
|---|---|
| `request.security()` on another timeframe, also with `close[1]` and `lookahead_on` | `alert()`, also next to an `alertcondition()` |
| `timenow` | `time_close`, `time == last_bar_time` |
| `varip` | `bar_index`, `bar_index == last_bar_index` |
| `barstate.islast`, `isnew`, `isrealtime`, `ishistory`, `islastconfirmedhistory` | `barstate.isconfirmed`, `barstate.isfirst` |
| | `table`, `line`, `box`, `label`, `chart.fg_color`, `request.currency_rate()` |

- TradingView's [help page on repainting](https://www.tradingview.com/support/solutions/43000478429-script-or-strategy-gives-different-results-after-refreshing-the-page-repainting/) also names `barstate.isconfirmed`, `barstate.isfirst` and `bar_index`. None of them caused the caution here.
- To draw a panel on the last bar, `bar_index == last_bar_index` can replace `barstate.islast`. Both gave the same answer in 75 live calculations and on 8 new bars of a 5-second BTCUSDT chart.
- Use that for drawing only. If the condition of your alert can still change later, the caution is right.

<sub>Measured December 23, 2026, BTC, 1h, seen in the alert window on the web. No alert was created.</sub>
