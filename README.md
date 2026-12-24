# Will your Pine Script v6 update reset your users' settings?

**English** · [简体中文](README.zh-CN.md)

**An indicator you use was updated, your colors and line widths are back to default, and the lines you hid are showing again? It isn’t your mistake.** One changed line in the new code can do that.

**For script authors:** here is which changes do that and which don't, from about 150 updates of small test scripts on TradingView on December 22 and 23, 2026. A Python file checks your own update against the results.

Also here: [which lines cause the “can get repainted” caution](#5-which-lines-cause-the-can-get-repainted-caution) and [which values change after a reload](#6-live-and-after-a-reload-which-values-change).

<img src='images/reset.svg' width='880' alt='A user chose colors, widths and a hidden plot. One new color in a table cell puts all of them back to default.'>

TradingView's blog says “Update on chart” works by [“retaining values in the script's ‘Settings’ tabs”](https://www.tradingview.com/blog/en/pine-script-editor-updates-38650). The Inputs tab is safer: an input goes back to its default when you change its title, group, type or default, and the other inputs stay as they are. The Style tab is all or nothing. **One change marked “Reset” puts every choice in Style back to default, also for plots you didn't touch, and the Visibility tab with it.**

| You change | Style and Visibility |
|---|---|
| Add, remove or reorder a `plot()`, add or remove an `hline()` | **Reset** |
| A plot's default color, `linewidth`, `style` or `display` | **Reset** |
| Use a new color, even in one table cell, or remove the last use of a color | **Reset** |
| Add the first `table`, `line`, `box`, `label`, `linefill` or `polyline` | **Reset** |
| [Add an input above an `input.color()`](#2-a-new-input-belongs-at-the-end) | **Reset** |
| Add an `input.color()` | **Reset** |
| Add, change or remove an `active` that reads another input | **Reset** |
| Add an `alertcondition()`, or change its title or message | **Reset** |
| Add the first `alert()` | **Reset** |
| Change `overlay`, `precision`, `format` or `scale` | **Reset** |
| [Move a compiler warning, even with one comment line](#1-a-comment-line-can-reset-everyones-colors) | **Reset** |
| Add an input at the very end, or set `active = false` on an old one | Kept |
| Change the title of a plot, or the title or short title of the indicator | Kept |
| Change `calc_bars_count`, `max_lines_count` or a similar limit | Kept |
| Add another `table`, `line`, `box` or `label` in colors the code already has | Kept |
| Change the text, position or size of a table | Kept |
| Add a second `alert()`, or change the text of one | Kept |
| Add a calculation or a `request.security()` | Kept |

<sub>Measured December 22 (OANDA:XAUUSD, 1h) and December 23, 2026 (BINANCE:BTCUSDT, 1h) on the web chart: one change per update, then we read the settings again. Visibility was read on December 23 only. TradingView can change this at any time. [All changes with their day](MEASUREMENTS.md)</sub>

- **A new table cell needs a text color.** Without one, TradingView's default color counts as a new color, and Style is reset.
- **Scripts that pick a color by the chart background are different.** If one color depends on `chart.bg_color`, neither a new color nor an input above an `input.color()` reset anything. Three things still did: another constant plot color, a constant plot color that now depends on the background, and an `active` that reads another input.
- **We did not test** removing `fill()` or `barcolor()`, removing the last `linefill` or `polyline`, the `linewidth` of an `hline()`, or `timeframe` in `indicator()`.

**To keep everyone's choices:**

1. Put a new input at the very end of the inputs.
2. Don't delete an old input. Leave it and set `active = false`.
3. If the editor underlines something in orange, keep that line where it is. Add code below the last underline. If a line has to go above it, such as a new input, delete a comment or blank line above it.
4. If a reset can't be avoided, put all such changes into one release, fix the compiler warnings in it too, and tell users in the release notes.

## Check your update

[`pine_update_check.py`](pine_update_check.py) is one file for Python 3.9 or later, without packages. Save the version your users have now as `old.pine` (the Pine Editor has it under “Version history”) and your new code as `new.pine`. The tool reads the two files and sends nothing anywhere.

```text
$ python pine_update_check.py examples/old.pine examples/new.pine
Style and Visibility: RESET
  line 5: color input "Fast color" moved from place 2 to 3 in the list of inputs
Notes:
  The number of lines changed (+1). No compiler warning seems to move, but this tool does not know
    every warning. If the editor underlines a line in orange below your change, Style is reset.
Inputs: 3 kept, 0 back to default, 0 removed, 1 new
Color pickers: not affected
Advice:
  Put the new input at the very end of the list. Instead of deleting an old input, keep it with
    active = false or put the new one in its place.
For your release notes:
  This update resets your choices in the Style and Visibility tabs of the settings once. If you
    changed colors or line width, hid anything or limited the timeframes there, please set it again.
```

With the same input [at the end of the inputs](examples/new-input-last.pine), the answer is `KEPT`.

The tool is not a compiler and doesn't find every compiler warning. When it asks, give it the lines that the editor underlines: `--old-warnings 26 --new-warnings 27`, or `none`. In CI or a shell script, use the exit code (0 kept, 1 reset, 3 unsure) or `--json`.

## Ask Claude Code or Codex

“Will users lose their hidden plots if I put a checkbox above a color input?” The [skill](skills/pine-script-update-check/SKILL.md) compares two local files and checks the relevant measurements. It separates an alert warning from a change you can actually see after a reload.

From your project, run `npx skills add FibAlgo/pine-script-update-check --skill pine-script-update-check` and select Claude Code or Codex. Or copy the **whole** [pine-script-update-check folder](skills/pine-script-update-check) into `.claude/skills/` (Claude Code) or `.agents/skills/` (Codex) in the project.

Start a new session and ask: **“Use pine-script-update-check on old.pine and new.pine. What resets, what happens to existing alerts, and what might change on reload?”**

The checker needs Python 3.9+ and sends nothing over the network. Your AI assistant's own data settings still apply. The measurements come with the skill; update it to get newer results.

## 1. A comment line can reset everyone's colors

When the Pine Editor underlines something in orange, the place of that underline matters. If it appears, disappears or moves to another line or column, Style is reset. We found nothing about this in the documentation.

| One change | Style |
|---|---|
| One comment line at the very top, the warning moves down | **Reset** |
| One line of code above the warning | **Reset** |
| One line of code above it, and one comment line less above it, so the warning keeps its line number | Kept |
| Two lines below the warning | Kept |
| A comment at the end of the underlined line | Kept |
| A new warning: `=` instead of `:=` in a block (CW10013), a second title in one `inline` row ([CW10026](https://www.tradingview.com/pine-script-docs/errors/CW10026/)), a `ta.` call moved into an `if` ([CW10003](https://www.tradingview.com/pine-script-docs/errors/CW10003/)) | **Reset** |

The warning about a short title that is too long doesn't count.

Published updates behaved the same way. Two of our free indicators got the same five lines at the top. One had seven warnings below them, and Style was reset. The other had none, and Style was kept.

<sub>Measured December 23, 2026, BINANCE:BTCUSDT, 1h, read in the settings after each update: nine changes to test scripts, two published updates.</sub>

## 2. A new input belongs at the end

| One change | Style |
|---|---|
| New input above an `input.color()` | **Reset** |
| The same input in the middle, below the `input.color()` | Kept |
| The same input at the very end | Kept |
| `active = false` on an old input | Kept |
| `active = length > 8` on an old input, so it reads another input | **Reset** |

Our explanation, not TradingView's: a color input is recognized by its place in the list. The other results fit. Style was kept when two inputs above the color swapped places, and when one was replaced by another. It was reset when one was removed.

The value of an input is a separate matter. It stays as long as title, group, type and default are the same, the value is inside `minval` and `maxval`, and the chosen option still exists.

<sub>Measured December 22, 2026, OANDA:XAUUSD, 1h, read in the settings after each of 23 updates.</sub>

## Not about settings

Four more things, measured from December 22 to 24.

### 3. `calc_bars_count` in `indicator()` also shortens your requests

On a 1-hour chart:

| `indicator()` | Request | Bars in the script | Bars in the request |
|---|---|---:|---:|
| no limit | 4h | 23,507 | 6,149 |
| **500** | 4h | 500 | **125** |
| **500** | 1D | 500 | **20** |
| 500 | 4h, `calc_bars_count = 3000` | 500 | 3,000 |
| no limit | the chart's own symbol and timeframe, one request with 500, one with 4000 | **4,000** | 4,000 |
| 500 | the chart's own symbol and timeframe, 2000 | **2,000** | 2,000 |

- **A request without its own limit** gets the limit in `indicator()` × chart timeframe ÷ requested timeframe: 500 ÷ 4 = 125. An EMA 200 from 4h or 1D was `na`. Give the request its own `calc_bars_count`.
- **A request for the chart's own symbol and timeframe** sets the limit of the whole script, up or down. We saw two exceptions: Bar Replay, and a request whose symbol changes in a loop.
- **Two requests for the same symbol and timeframe** share one set of bars, and the larger limit counts.

<sub>Measured December 22, 2026, OANDA:XAUUSD, 1h, bars counted with `ta.cum(1)`. Bar Replay: GBPUSD, 1h. Loop: December 23, OANDA:XAUUSD, 1h.</sub>

### 4. Two crosses in one line: with an EMA 3, 18% were missing

```pine
float e = ta.ema(close, 3)

// 6,392 crosses
bool cross = ta.crossover(close, e) or ta.crossunder(close, e)

// 7,758 crosses
bool up   = ta.crossover(close, e)
bool down = ta.crossunder(close, e)
bool both = up or down
```

In v6, `or` [stops as soon as the answer is known](https://www.tradingview.com/pine-script-docs/migration-guides/to-pine-version-6/). On a bar where the first call is true, the second one doesn't run, and next time it compares with an old value. So a cross back on the very next bar is lost. The editor warns about it (CW10002), it just doesn't say how much is lost.

Fixing the line removes a warning, and that resets Style. Do it in a release that resets Style anyway.

In a `for` loop, all turns of one `ta.` call share one history. Only the result of the last turn was right.

<sub>Measured December 22, 2026, OANDA:XAUUSD, 1h, 23,508 bars, counted by the script. Loop: BTCUSDT, XAUUSD and GBPUSD, 1h.</sub>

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

### 6. Live and after a reload: which values change

A small script wrote its values to Pine Logs each time a live candle closed. Then we reloaded the page, added the script again and compared the same candles: 30 on a 1-minute chart with 5-minute data, 60 on a 10-second chart with 1-minute data.

| In the script | Live, as the candle closes | After a reload | Candles with another value |
|---|---|---|---:|
| `request.security()` for the `close` of a higher timeframe | The price at that moment | The last closed higher candle | **71 of 90** |
| The same with `close[1]` and `lookahead_on` | The last closed higher candle | The same | 0 |
| `ta.crossover(close, ta.ema(close, 3))`, read at the close | 12 crosses | The same 12 | 0 |
| The same cross at any moment of the candle, kept in `varip` | 15 crosses | 12, three were gone by the close | **3** |
| “Was this candle ever green?”, kept in `varip` | 64 candles | 43, only those that closed green | **21** |
| A `varip` counter of calculations | 9 to 272 | 1 | **90** |
| `timenow - time_close` | 0 to 5 seconds | The age of the candle | **90** |
| Open, high, low, close, volume, `bar_index` | | The same | 0 |

TradingView's manual [explains why](https://www.tradingview.com/pine-script-docs/concepts/repainting/), and its advice held on all 90 candles: `close[1]` with `lookahead_on` for a higher timeframe, `barstate.isconfirmed` for the chart's own.

Three things we did not find in its pages on repainting and the execution model:

- **With `request.security()` in the script, the closing calculation usually runs twice,** here on 83 of 90 candles. The values are the same, but a `varip` counter counts both and `log.info()` writes two lines. A script without a request ran once at the close on all 42 candles we watched.
- **Live, a higher timeframe is not always in step with the chart.** On 15 of 90 candles its `close` was not the close of the chart's candle. 12 times it was already the first price of the next candle, twice it was about 5 USDT (0.01%) behind, once it was one tick off. On the 16 candles that also closed the higher candle, it was right.
- **Opening Pine Logs restarts the script,** and so does closing it. Live candles become history, so open it before you start to watch.

To repeat it, use [`examples/live-and-reload.pine`](examples/live-and-reload.pine).

<sub>Measured December 24, 2026, BINANCE:BTCUSDT, web chart, Premium account, read in Pine Logs. One market, one morning. A data provider can also correct a candle later. We did not test alerts. TradingView can change this at any time. [Both charts](MEASUREMENTS.md#live-and-after-a-reload)</sub>

### Smaller ones

| You write | TradingView does |
|---|---|
| `for i = 0 to array.size(a) - 1` with an empty array | Runs twice, with 0 and −1. Use `for x in a` |
| `str.tostring(x, format.price)` | Writes a text like “price100”. Use `format.mintick` |
| `array.includes(a, na)`, `array.indexof(a, na)` | `false` and −1, even if the array contains `na` |
| `math.round_to_mintick(x)` and `format.mintick` | Can differ at exactly half a tick. With a tick of 0.001, 3600.0015 became the number 3600.001 and the text 3600.002 |
| `ta.percentile_nearest_rank()`, `ta.percentile_linear_interpolation()` with `na` in the window | Not what we expected on 12 and 19 of 291 bars. Remove the `na` values first |

<sub>Measured December 22, 2026, OANDA:XAUUSD, 1h, outputs of test scripts. Apart from the percentiles, these don't depend on the number of bars.</sub>

## How far this goes

- **Editor and published updates.** The rules come from “Update on chart” in the Pine Editor. We also installed four published updates of our own free indicators, and all four [followed the rules](MEASUREMENTS.md#published-updates). They covered a plot color, an input default, comment lines and compiler warnings, but no new input and no `active`.
- **Where.** Web chart, Premium account. We didn't test the free plan, the phone app or saved layouts.
- **Indicators only.** No strategies, no libraries.
- **It can change.** TradingView can change any of this without notice.
- **Repeat it.** Put a small script on a chart, hide a plot, pick a color, make one change and press “Update on chart”. [`test_pine_update_check.py`](test_pine_update_check.py) has a small before and after script for each rule. If you see something else, please open an issue with both scripts.

## License

[MIT](LICENSE). Not affiliated with TradingView. TradingView and Pine Script are trademarks of TradingView, Inc.

---

[35 free TradingView indicators](https://fibalgo.com/library?utm_source=github&utm_medium=referral&utm_campaign=pine-script-update-check&utm_content=readme) (order blocks, fair value gaps, liquidity, Wyckoff) open with a [free FibAlgo account](https://fibalgo.com/signup?plan=basic&utm_source=github&utm_medium=referral&utm_campaign=pine-script-update-check&utm_content=readme).
