# Every change we measured

[Back to the README](README.md)

**How.** We put a small test script on a chart and changed its settings. Then we made one change in the Pine Editor, pressed “Update on chart” and read the settings again. On December 22 we had picked a color and a line width, hidden a plot and changed an input. On December 23 we had hidden a plot, switched off “Inputs in status line” and switched off one timeframe in the Visibility tab.

About 110 updates on December 22 and more than 40 on December 23, 2026, in an unsaved tab, on the web, with a Premium account. Times are UTC+3. **TradingView can change any of this at any time.**

| Day | Chart | Time of the Style tests |
|---|---|---|
| December 22, 2026 | OANDA:XAUUSD, 1h | 10:17 to 12:19 |
| December 23, 2026 | BINANCE:BTCUSDT, 1h | mostly 15:55 to 16:13 |

## Style and Visibility

“Reset” means that everything we had chosen in Style went back to default, also for plots that did not change. On December 23 we read the Visibility tab too, and it was reset together with Style.

| One change | Result | December |
|---|---|---|
| Only a comment changes, in a script without compiler warnings | Kept | 22 |
| Add a `plot()`, also one that is invisible | **Reset** | 22 |
| Remove a `plot()`, change the order of plots | **Reset** | 22 |
| Default color, `linewidth` or `display` of a plot | **Reset** | 22 |
| `style` of a plot, shape of a `plotshape()` | **Reset** | 23 |
| Title of a plot | Kept | 22 |
| Add an `hline()`, change its price | **Reset** | 22 |
| Remove an `hline()`, change its color or style | **Reset** | 23 |
| Add `bgcolor()` | **Reset** | 22 |
| Remove `bgcolor()`, add `fill()`, add `barcolor()` | **Reset** | 23 |
| New input at the very end, also in a group or with `display.none` | Kept | 22 |
| New input above an `input.color()`, or one removed from above it | **Reset** | 22 |
| New `input.color()` | **Reset** | 22 |
| Remove an `input.color()` that a plot uses, or swap two of them | **Reset** | 23 |
| Swap two `input.color()` that the code does not use | Kept | 23 |
| `active = false` on an old input | Kept | 22 |
| `active` that reads another input: add it, change it, remove it, or move either input to another place | **Reset** | 22 |
| Title of an input (only this input goes back to its default) | Kept | 23 |
| A color that is new in the code, or the last use of a color removed, also in a table cell | **Reset** | 22 |
| A new table or cell without a color: TradingView's default color counts as new | **Reset** | 22 |
| Only the transparency of a color | **Reset** | 23 |
| `var color x = #…` becomes `color x = #…` | Kept | 22 |
| First color picked at run time: `chart.bg_color`, `color.from_gradient()`, `color.new()` with an input color | **Reset** | 23 |
| First `table`, `line`, `box` or `label`, each on its own | **Reset** | 22 |
| First `linefill` or `polyline` | **Reset** | 23 |
| Remove the last `label` | **Reset** | 22 |
| Remove the last `table`, `line` or `box` | **Reset** | 23 |
| Second `line`, `box`, `label` or `table` in colors the code already has | Kept | 22 |
| Text, new cells, position and size of a table, without a new color | Kept | 22 |
| Add an `alertcondition()`, also a second one; change its title or message | **Reset** | 22 |
| Remove an `alertcondition()` | **Reset** | 23 |
| First `alert()` | **Reset** | 22 |
| Second `alert()`, another `alert()` text, remove one of two `alert()` | Kept | 22 |
| Remove the last `alert()` | **Reset** | 23 |
| Title, short title, `calc_bars_count`, limits such as `max_lines_count` | Kept | 22 |
| `overlay`, `precision`, `format`, `scale`, `explicit_plot_zorder`, `behind_chart` | **Reset** | 23 |
| `dynamic_requests = false` in a script without requests | Kept | 23 |
| New calculations, `request.security()` | Kept | 22 |

**Not tested:** removing `fill()` or `barcolor()`, removing the last `linefill` or `polyline`, `linewidth` of an `hline()`, `timeframe` in `indicator()`.

### Scripts that pick a color by the chart background

December 22. At least one color depends on `chart.bg_color`. These scripts have no color pickers, so we only looked at hidden plots.

| One change | Result |
|---|---|
| Text color or background of a table cell, a plot color that depends on the background | Kept |
| New input above an `input.color()` | Kept |
| Three old inputs get `active = false`, one new input at the very end | Kept |
| Constant color of a plot | **Reset** |
| Constant color of a plot becomes one that depends on the background | **Reset** |
| `active` that reads another input | **Reset** |

### Compiler warnings

December 23. The warning is the orange underline in the Pine Editor.

| One change | Result | Time |
|---|---|---|
| One line above the underlined line | **Reset** | 16:02 |
| One comment line at the very top | **Reset** | 16:10 |
| One line more above it, one comment line less above it, the warning stays on its line | Kept | 16:01 |
| Two lines below it | Kept | 16:01 |
| A comment at the end of the underlined line | Kept | 16:10 |
| 6 instead of 5 in the underlined call, same columns | Kept | 16:01 |
| `float z = 2.0` instead of `z := 2.0` in a block, CW10013 appears | **Reset** | 16:08 |
| A title for the second input of an `inline` row, CW10026 appears | **Reset** | 16:09, twice |
| A `ta.` call moved into an `if`, CW10003 appears | **Reset** | 14:40 |

Moving a `ta.` call back out of the `if` makes the warning disappear, and that was a reset too. We saw it in one of our free indicators on the same day.

An `if` whose condition only reads an input gives no warning, and Style is kept.

### The place of an input

December 22, 11:59 to 12:19. At the start one plot was cyan and 3 px, one yellow and 4 px, one hidden, and one input was 9 instead of 7. The input kept its 9 every time.

| One change | Result | Time |
|---|---|---|
| New input above the `input.color()` that a plot uses | **Reset** | 12:03, again 12:04 |
| The same input at the very end | Kept | 12:00 |
| `active = false` on an old input | Kept | 12:00 |
| `active` on an old input, reading the input above it | **Reset** | 12:01, again 12:05 |
| New input at the top, but the plot color is constant and there is no `input.color()` | Kept | 12:06 |

Above an `input.color()`, in the same session: one input removed, reset. Two inputs swapped, kept. One input replaced by another type, kept.

## A single input

December 22. An input keeps the user's value as long as its **title, group, type and default** stay the same. Otherwise only this input goes back to the new default.

- **Also back to default:** the value is outside a new `minval` or `maxval`, or the chosen option is gone.
- **No effect on the value:** order, a new input in between, another input removed, `active`, tooltip, `inline`, variable name, a new option, order of the options, `input.int()` instead of `input()`.
- **Inputs without a title** that share group, type and default are matched by order. After one more was added at the top, all values moved by one.
- A user who never touched an input gets the new default.

## Color pickers

| In the code | In the Style tab |
|---|---|
| Constant color, also in `var color` | Picker |
| `input.color()` | Picker “Color 0” |
| `close > open ? #… : #…` | Pickers “Color 0” and “Color 1” |
| One plot color depends on `chart.bg_color` | **All** plots lose their picker, only `hline()` keeps it |
| Only a table text depends on `chart.bg_color` | The same |
| `color.from_gradient()`, or `color.new()` with an input color, used only for a `line` (December 23) | `plot`, `plotshape` and `bgcolor` lose it, `hline` keeps it, the `fill` row disappears |

The manual [says the same](https://www.tradingview.com/pine-script-docs/visuals/colors/#maintaining-automatic-color-selectors) about calculated colors.

## Published updates

We put an old version of our own free indicators on the chart, made our choices and installed the published update.

| Difference between the versions | Style | December |
|---|---|---|
| Default color of one plot, default of one input | **Reset**, and only that input went back to its default | 22 |
| Two comment lines, nothing else | Kept | 22 |
| Five lines at the top, seven compiler warnings below them moved by five lines | **Reset** | 23 |
| The same five lines at the top, no compiler warning below them | Kept | 23 |

The old version stayed on the chart until we clicked the purple “Update available” icon next to the name. We did not see the rule for new inputs or `active` in a published update.

To repeat it: open the source code of an indicator, click its version at the bottom, choose “Version history”, then “Add version to chart” ([help page](https://www.tradingview.com/support/solutions/43000746752-how-to-apply-an-older-version-of-an-indicator-to-the-chart/)).

## `calc_bars_count`

December 22, 08:53 to 09:09, OANDA:XAUUSD, 1h. The numbers are calculated bars, `ta.cum(1)`.

| `indicator()` | Requests and their own limits | Script | Requests |
|---|---|---:|---|
| no limit | 4h and EURUSD 1h, no limit | 23,507 | 4h 6,149, EURUSD 24,727 |
| 500 | 4h, 1D and GBPUSD 1h, no limit | 500 | 4h 125, 1D 20, GBPUSD 500 |
| 500 | 4h with 3000, EURUSD 1h with 2000 | 500 | 4h 3,000, EURUSD 2,000 |
| no limit | 1D with 300 | 23,507 | 1D 300 |
| no limit | two for 4h, one with 500, one without a limit | 23,507 | both 6,149 |
| no limit | two for the chart's own symbol and timeframe, 500 and 4000 | 4,000 | both 4,000 |
| 500 | one for the chart's own symbol and timeframe, 2000 | 2,000 | 2,000 |

Two exceptions to the last two rows, where a request for the chart's own symbol and timeframe sets the limit of the whole script:

- **Bar Replay** (GBPUSD, 1h): live, the limit of the request counted for the script too. In Replay the script kept the limit in `indicator()`.
- **A request whose symbol changes in a loop** (December 23, OANDA:XAUUSD, 1h): the chart's own symbol kept the limit in `indicator()`, the other symbols got the limit of the request. There is no error message.

## `ta.` calls and higher timeframes

December 22, OANDA:XAUUSD, 1h.

| Test | Result |
|---|---|
| `close` crossing EMA 3, each call on its own line | 7,758 crosses on 23,508 bars |
| The same, both calls joined with `or` | 6,392 crosses |
| One `ta.` call in a `for` loop, on BTCUSDT, XAUUSD and GBPUSD | Only the last turn is right, compared to six decimals |
| `request.security(sym, "240", close)` | Changes on the 1h bar that reaches the 4h close, no exception on 23,506 bars |
| `close[1]` with `lookahead_on` | The last closed value from the first bar on, no exception |
| Holidays and early closes | About 28 places where the last 1h bar of a 4h bar never came. Don't count “every fourth bar” |

## The “can get repainted” caution

December 23, 20:22 to 20:41, BTC, 1h, web, Premium account. 18 small scripts, no alert was created. The table is in the [README](README.md#5-which-lines-cause-the-can-get-repainted-caution).

`bar_index == last_bar_index` and `barstate.islast` were compared on a 5-second BTCUSDT chart with `calc_bars_count = 500`: the same answer in 75 live calculations and on 8 new bars.

**Not tested:** `request.security()` on the chart's own timeframe, `request.security_lower_tf()`, the phone app, the free plan.

## Live and after a reload

December 24, 2026, BINANCE:BTCUSDT, web, Premium account. The script wrote its values with `log.info()` when `barstate.isconfirmed` was true: first live, then again after the page was reloaded and the script was added a second time. The numbers are candles.

| | 1-minute chart, 5-minute data | 10-second chart, 1-minute data |
|---|---:|---:|
| Time (UTC) | 05:00 to 05:29 | 05:05:00 to 05:14:50 |
| Candles compared | 30 | 60 |
| Another open, high, low, close, volume or `bar_index` | 0 | 0 |
| Another value: `request.security()`, `close` | 24 | 47 |
| The same, only candles that also close the higher candle | 0 of 6 | 0 of 10 |
| Another value: `close[1]` with `lookahead_on` | 0 | 0 |
| `close` crosses above EMA 3 at the close, live and after | 5 and 5 | 7 and 7 |
| The same cross at any moment, `varip`, live and after | 6 and 5 | 9 and 7 |
| Ever green, `varip`, live and after | 25 and 21 | 39 and 22 |
| Calculations per live candle | 126 to 272 | 9 to 53 |
| Closing calculation ran twice | 27 | 56 |
| Live `close` of the higher timeframe is not the close of the chart's candle | 2 | 13 |

The closing calculation ran once on seven candles, and all seven also closed the higher candle. A second script without `request.security()`, on the 10-second chart from 05:06:10 to 05:13:00 UTC, ran once at the close on 42 of 42 candles.

**Not tested:** alerts, other symbols, `request.security()` on the chart's own timeframe, `request.security_lower_tf()`, strategies.

## Smaller results

December 22, OANDA:XAUUSD, 1h, outputs of test scripts.

| Code | Result |
|---|---|
| `for i = 0 to array.size(a) - 1`, empty array | Runs twice, 0 and −1 |
| `str.tostring(x, format.price)` | A text like “price100” |
| `"#.##%"` | Multiplies by 100: 5.25 becomes 525% |
| `format.volume` | Rounds below 1,000 to whole numbers: 12.345 becomes 12, 0.5 becomes 1 |
| `math.round_to_mintick()` and `format.mintick` | With a tick of 0.001, 3600.0015 became the number 3600.001 and the text 3600.002 |
| `==`, `<=`, `>=` | Differences below 1e-10 count as equal |
| `%` | Takes the sign of the dividend: −5 % 3 = −2 |
| `na` text | Behaves like an empty text, `na("")` is `true` |
| `str.format()` with a date or time | Writes UTC. For chart time use `str.format_time(t, format, syminfo.timezone)` |
| `ta.vwap(source, anchor)` | `na` until the first anchor |
| `timeframe.change()` | `false` on the first bar |
| `ta.percentile_nearest_rank()`, `ta.percentile_linear_interpolation()` with `na` in the window | Not as expected on 12 and 19 of 291 bars |
| `array.sort()` | Puts `na` last in ascending and first in descending order |
| `array.includes(a, na)`, `array.indexof(a, na)` | `false` and −1, even if the array contains `na` |
| `chart.bg_color`, `chart.fg_color` in the dark theme | #0F0F0F and #DBDBDB |
| `color.black` | #363A45 |
