# Pine Script v6 指标更新后，用户的设置会被重置吗？

[English](README.md) · **简体中文**

**更新指标之后，你调好的颜色和线宽没了，隐藏的线又出来了？不是你弄的，作者在新版里改一行代码就可能这样。**

**如果你是指标作者：** 哪些改动会这样，哪些不会？2026 年 12 月 22 日和 23 日，我们在 TradingView 上把小型测试脚本更新了约 150 次，结果都在这里。仓库里还有一个 Python 文件，可以拿你的新旧两版脚本对照这些结果。

另外还有：[哪些代码会触发“can get repainted”提示](#5-哪些代码会触发can-get-repainted提示)，以及[刷新之后哪些值会变](#6-实时运行与刷新之后哪些值会变)。

<img src='images/reset-zh.svg' width='880' alt='用户选好了颜色、线宽，还隐藏了一条线。表格单元格里多了一种新颜色，全部变回默认值。'>

TradingView 的博客说，“图表更新”（Update on chart）会[保留脚本“设置”标签页中的值](https://www.tradingview.com/blog/cn/pine-script-editor-updates-38650)。“输入”（Inputs）标签页基本如此：只有你在代码里改了标题、分组、类型或默认值的输入项，才会变回默认值。“样式”（Style）标签页则是要么全留，要么全丢。**只要做了下表中任何一项标为“重置”的改动，“样式”里的所有选择都会变回默认值，没改动过的 plot 也不例外，“可见性”（Visibility）标签页也一起重置。**

| 你的改动 | 样式和可见性 |
|---|---|
| 增加、删除 `plot()` 或调换它们的顺序，增加或删除 `hline()` | **重置** |
| 改 plot 的默认颜色、`linewidth`、`style` 或 `display` | **重置** |
| 用了代码里没有的新颜色（哪怕只在一个表格单元格里），或某个颜色从代码里彻底消失 | **重置** |
| 增加脚本里的第一个 `table`、`line`、`box`、`label`、`linefill` 或 `polyline` | **重置** |
| [在 `input.color()` 上方增加输入项](#2-新的输入项要放在最后) | **重置** |
| 增加 `input.color()` | **重置** |
| 新增、修改或删除读取其他输入项的 `active` | **重置** |
| 增加 `alertcondition()`，或改它的标题或消息 | **重置** |
| 增加第一个 `alert()` | **重置** |
| 改 `overlay`、`precision`、`format` 或 `scale` | **重置** |
| [编译警告换了位置，哪怕只是多了一行注释](#1-多一行注释所有人的颜色都可能重置) | **重置** |
| 在最后增加输入项，或给旧的输入项设 `active = false` | 保留 |
| 改 plot 的标题，或指标的标题、短标题 | 保留 |
| 改 `calc_bars_count`、`max_lines_count` 等上限 | 保留 |
| 再加一个 `table`、`line`、`box` 或 `label`，颜色在代码里已经有 | 保留 |
| 改表格的文字、位置或大小 | 保留 |
| 增加第二个 `alert()`，或改 `alert()` 的消息内容 | 保留 |
| 增加计算或 `request.security()` | 保留 |

<sub>实测：2026 年 12 月 22 日（OANDA:XAUUSD，1 小时）和 23 日（BINANCE:BTCUSDT，1 小时），网页版图表。每次更新只改一处，然后重新查看设置。“可见性”只在 23 日查看。TradingView 随时可能改变这些行为。[全部改动及日期（英文）](MEASUREMENTS.md)</sub>

- **新的表格单元格要写明文字颜色。** 不写的话，TradingView 的默认颜色会算作新颜色，“样式”就会重置。
- **按图表背景选颜色的脚本不一样。** 只要有一个颜色取决于 `chart.bg_color`，新增颜色、在 `input.color()` 上方增加输入项都没有引起重置。仍会重置的有三种：改 plot 的固定颜色、把固定颜色改成随背景变化、`active` 读取其他输入项。
- **没有测试的改动：** 删除 `fill()` 或 `barcolor()`，删掉最后一个 `linefill` 或 `polyline`，改 `hline()` 的 `linewidth`，改 `indicator()` 的 `timeframe`。

**想保住用户的选择：**

1. 新的输入项放在所有输入项的最后。
2. 旧的输入项不要删，留着并设为 `active = false`。
3. 如果编辑器里有橙色下划线，不要让那一行移动位置。新代码加在最后一处下划线的下方；必须加在上方时（比如新的输入项），就在它上方删掉一行注释或空行。
4. 实在避不开重置，就把这类改动集中在一个版本里，顺便修掉编译警告，并在版本注释里告诉用户。

## 检查你的更新

[`pine_update_check.py`](pine_update_check.py) 只有一个文件，需要 Python 3.9 或更高版本，不用装任何包。把用户现在用的版本存为 `old.pine`（在 Pine 编辑器的“Version history”里可以找到），新代码存为 `new.pine`。工具只读取这两个文件，不向任何地方发送数据。输出为英文。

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

同一个输入项[放到最后](examples/new-input-last.pine)，结果就是 `KEPT`（保留）。

它不是编译器，认不出所有编译警告。如果工具提示需要，请填上编辑器里带橙色下划线的行号：`--old-warnings 26 --new-warnings 27`，没有就写 `none`。在 CI 或 shell 脚本里使用时，可以读取退出码（0 保留，1 重置，3 不确定），或加 `--json`。

## 在 Claude Code 或 Codex 中使用

“在颜色输入项前加个复选框，用户隐藏的线会重新显示吗？”这个[技能](skills/pine-script-update-check/SKILL.md)会在本地对比新旧两版脚本，查阅实测记录，区分创建提醒时看到的重绘警告和刷新后实际发生的变化。

在项目目录中运行 `npx skills add FibAlgo/pine-script-update-check --skill pine-script-update-check`，选择 Claude Code 或 Codex。也可以把整个 [pine-script-update-check 文件夹](skills/pine-script-update-check)复制到项目的 `.claude/skills/`（Claude Code）或 `.agents/skills/`（Codex）下。

新开一个会话，试着问：**“请用 pine-script-update-check 对比 old.pine 和 new.pine。哪些设置会重置？已有的提醒会受影响吗？刷新后哪些值可能会变？”**

检查脚本需要 Python 3.9 或更高版本，本身不会联网。AI 助手如何处理代码仍取决于它的数据设置。实测记录随技能一起安装，更新技能即可获取新记录。

## 1. 多一行注释，所有人的颜色都可能重置

Pine 编辑器在某处画了橙色下划线时，这处下划线的位置很重要。它出现、消失，或移到别的行、别的列，“样式”都会重置。我们在官方文档里没有找到相关说明。

| 只改一处 | 样式 |
|---|---|
| 最上面加一行注释，警告下移一行 | **重置** |
| 警告上方加一行代码 | **重置** |
| 警告上方加一行代码，同时删掉上方一行注释，警告的行号不变 | 保留 |
| 警告下方加两行 | 保留 |
| 在有警告的那一行末尾加注释 | 保留 |
| 出现新警告：在代码块里把 `:=` 写成 `=`（CW10013）；同一个 `inline` 行里第二项也有标题（[CW10026](https://www.tradingview.com/pine-script-docs/errors/CW10026/)）；把 `ta.` 调用移进 `if`（[CW10003](https://www.tradingview.com/pine-script-docs/errors/CW10003/)） | **重置** |

“短标题过长”的警告不算。

已发布的指标更新时也是这样。我们有两个免费指标在最上面加了同样的五行：一个下方有七处警告，“样式”被重置；另一个下方没有警告，“样式”保留。

<sub>实测：2026 年 12 月 23 日，BINANCE:BTCUSDT，1 小时，每次更新后查看设置。测试脚本九种改动，已发布指标的更新两次。</sub>

## 2. 新的输入项要放在最后

| 只改一处 | 样式 |
|---|---|
| 在 `input.color()` 上方增加输入项 | **重置** |
| 同一个输入项放在中间，位于 `input.color()` 下方 | 保留 |
| 同一个输入项放在最后 | 保留 |
| 给旧的输入项加 `active = false` | 保留 |
| 给旧的输入项加 `active = length > 8`，让它读取另一个输入项 | **重置** |

我们的解释（不是 TradingView 的说法）：颜色输入项是按它在列表里的位置来识别的。其他结果也吻合：它上方的两项互换位置，保留；上方的一项换成另一项，保留；上方删掉一项，重置。

输入项自己的值是另一回事。只要标题、分组、类型和默认值都没变，值仍在 `minval` 和 `maxval` 之间，选中的选项也还在，就会保留。

<sub>实测：2026 年 12 月 22 日，OANDA:XAUUSD，1 小时，共 23 次更新，每次更新后查看设置。</sub>

## 与设置无关的发现

另外还测了四点，时间是 12 月 22 日至 24 日。

### 3. `indicator()` 里的 `calc_bars_count` 也会缩短请求的数据

在 1 小时图上：

| `indicator()` | 请求 | 脚本的 K 线数 | 请求得到的 K 线数 |
|---|---|---:|---:|
| 不设上限 | 4 小时 | 23,507 | 6,149 |
| **500** | 4 小时 | 500 | **125** |
| **500** | 日线 | 500 | **20** |
| 500 | 4 小时，`calc_bars_count = 3000` | 500 | 3,000 |
| 不设上限 | 图表自己的品种和周期，两个请求：500 和 4000 | **4,000** | 4,000 |
| 500 | 图表自己的品种和周期，2000 | **2,000** | 2,000 |

- **没有单独设上限的请求**，得到的 K 线数 = `indicator()` 的上限 × 图表周期 ÷ 请求周期，例如 500 ÷ 4 = 125。这时 4 小时和日线的 EMA 200 都是 `na`。请给请求单独写上 `calc_bars_count`。
- **请求的是图表自己的品种和周期时**，它的上限会作用于整个脚本，可能变短，也可能变长。我们见过两个例外：K 线回放，以及在循环里更换品种的请求。
- **两个请求的品种和周期相同时**，共用一份数据，以较大的上限为准。

<sub>实测：2026 年 12 月 22 日，OANDA:XAUUSD，1 小时，用 `ta.cum(1)` 数 K 线。K 线回放：GBPUSD，1 小时。循环：12 月 23 日，OANDA:XAUUSD，1 小时。</sub>

### 4. 两个交叉写在一行：用 EMA 3 时漏掉 18%

```pine
float e = ta.ema(close, 3)

// 6,392 次交叉
bool cross = ta.crossover(close, e) or ta.crossunder(close, e)

// 7,758 次交叉
bool up   = ta.crossover(close, e)
bool down = ta.crossunder(close, e)
bool both = up or down
```

在 v6 里，`or` [一旦能确定结果就不再往下算](https://www.tradingview.com/pine-script-docs/migration-guides/to-pine-version-6/)。如果第一个调用在某根 K 线上返回 `true`，第二个调用在这根 K 线上就不会执行，下次执行时比较的就是旧值。所以，紧接着的下一根 K 线上的反向交叉会漏掉。编辑器会给出警告（CW10002），只是不会告诉你漏了多少。

把这一行改好，警告就会消失，而警告消失也会重置“样式”。请放在本来就要重置“样式”的版本里改。

在 `for` 循环里，同一处 `ta.` 调用在各轮之间共用一份历史数据，只有最后一轮的结果是对的。

<sub>实测：2026 年 12 月 22 日，OANDA:XAUUSD，1 小时，23,508 根 K 线，由脚本计数。循环：BTCUSDT、XAUUSD、GBPUSD，1 小时。</sub>

### 5. 哪些代码会触发“can get repainted”提示

用户用你的脚本创建警报时，TradingView 可能显示橙色提示，说脚本“can get repainted”（可能重绘）。我们逐一为 18 个小脚本打开了创建警报的窗口：

| 有提示 | 没有提示 |
|---|---|
| 用 `request.security()` 请求其他周期，加上 `close[1]` 和 `lookahead_on` 也一样 | `alert()`，与 `alertcondition()` 同时使用也一样 |
| `timenow` | `time_close`、`time == last_bar_time` |
| `varip` | `bar_index`、`bar_index == last_bar_index` |
| `barstate.islast`、`isnew`、`isrealtime`、`ishistory`、`islastconfirmedhistory` | `barstate.isconfirmed`、`barstate.isfirst` |
| | `table`、`line`、`box`、`label`、`chart.fg_color`、`request.currency_rate()` |

- TradingView 的[重绘说明](https://cn.tradingview.com/support/solutions/43000478429/)也列出了 `barstate.isconfirmed`、`barstate.isfirst` 和 `bar_index`，但在这次测试里，三者都没有触发提示。
- 只想在最后一根 K 线上画面板时，可以用 `bar_index == last_bar_index` 代替 `barstate.islast`。在 BTCUSDT 5 秒图上，75 次实时计算和 8 根新 K 线中，两者结果始终一致。
- 这种替换只适合画图。如果警报条件本身之后还会变，这个提示就是对的。

<sub>实测：2026 年 12 月 23 日，BTC，1 小时，在网页版的警报窗口中查看。没有创建任何警报。</sub>

### 6. 实时运行与刷新之后：哪些值会变

每当一根实时 K 线收盘，一个小脚本就把各个值写进 Pine 日志。随后我们刷新页面，重新添加脚本，对比同一批 K 线：1 分钟图请求 5 分钟数据，30 根；10 秒图请求 1 分钟数据，60 根。

| 脚本里的写法 | 实时，收盘那一刻 | 刷新之后 | 值变了的 K 线 |
|---|---|---|---:|
| 用 `request.security()` 请求更高周期的 `close` | 当时的最新价 | 最近一根已收盘的高周期 K 线的收盘价 | **90 根中有 71 根** |
| 同上，改用 `close[1]` 加 `lookahead_on` | 最近一根已收盘的高周期 K 线的收盘价 | 相同 | 0 |
| 收盘时读取 `ta.crossover(close, ta.ema(close, 3))` | 12 次交叉 | 同样的 12 次 | 0 |
| 同一个交叉，只要在 K 线收盘前出现过就用 `varip` 记下 | 15 次交叉 | 12 次，另外 3 次到收盘时已经消失 | **3** |
| “这根 K 线中途变成过阳线吗？”，用 `varip` 记录 | 64 根 | 43 根，只剩收盘时仍是阳线的 | **21** |
| 用 `varip` 统计计算次数 | 9 到 272 次 | 1 次 | **90** |
| `timenow - time_close` | 0 到 5 秒 | 距收盘已过去多久 | **90** |
| 开高低收、成交量、`bar_index` | | 相同 | 0 |

TradingView 的手册[解释了原因（英文）](https://www.tradingview.com/pine-script-docs/concepts/repainting/)，它的建议在这 90 根 K 线上全部成立：请求更高周期时，用 `close[1]` 加 `lookahead_on`；图表自己的周期，则等 `barstate.isconfirmed`。

手册关于重绘和执行模型的两页里，我们没有找到以下三点：

- **脚本里有 `request.security()` 时，收盘那次计算通常会执行两遍，** 这里是 90 根中的 83 根。两遍的值相同，但 `varip` 计数器会记两次，`log.info()` 也会写两行。不含请求的脚本，在我们观察的 42 根 K 线上，收盘时都只执行一遍。
- **实时运行时，高周期的值不一定与图表同步。** 90 根中有 15 根，高周期的 `close` 不等于图表这根 K 线的收盘价：12 次已经是下一根 K 线的第一个价格，2 次落后约 5 USDT（0.01%），1 次相差一个最小变动价位。在同时结束高周期 K 线的 16 根上，两者一致。
- **打开 Pine 日志会让脚本重新运行，** 关闭也会。之前的实时 K 线会变成历史 K 线，所以请先打开日志，再开始观察。

想自己重做一遍，请用 [`examples/live-and-reload.pine`](examples/live-and-reload.pine)。

<sub>实测：2026 年 12 月 24 日，BINANCE:BTCUSDT，网页版图表，Premium 账户，在 Pine 日志中读取。只测了一个品种、一个上午。数据商事后也可能修正 K 线。没有测试警报。TradingView 随时可能改变这些行为。[两张图各自的结果（英文）](MEASUREMENTS.md#live-and-after-a-reload)</sub>

### 其他小发现

| 你写的 | TradingView 的结果 |
|---|---|
| `for i = 0 to array.size(a) - 1`，数组为空 | 循环执行两次（0 和 −1）。请用 `for x in a` |
| `str.tostring(x, format.price)` | 返回“price100”这样的字符串。请用 `format.mintick` |
| `array.includes(a, na)`、`array.indexof(a, na)` | `false` 和 −1，数组里有 `na` 也一样 |
| `math.round_to_mintick(x)` 与 `format.mintick` | 数值恰好落在两个最小变动价位正中间时可能不一致。最小变动价位为 0.001 时，3600.0015 取整后的数值是 3600.001，字符串却是 3600.002 |
| `ta.percentile_nearest_rank()`、`ta.percentile_linear_interpolation()`，窗口里有 `na` | 291 根 K 线中，分别有 12 根和 19 根与预期不符。请先去掉 `na` |

<sub>实测：2026 年 12 月 22 日，OANDA:XAUUSD，1 小时，测试脚本的输出。除百分位函数外，结果与 K 线数量无关。</sub>

## 适用范围

- **编辑器更新与已发布指标的更新。** 这些规律来自 Pine 编辑器里的“Update on chart”。我们还安装了自家免费指标已发布的四次更新，四次都[符合这些规律](MEASUREMENTS.md#published-updates)。这四次涉及 plot 颜色、输入项默认值、注释行和编译警告，不涉及新输入项和 `active`。
- **环境。** 网页版图表，Premium 账户。没有测试免费账户、手机应用和已保存的布局。
- **只测了指标。** 策略和库没有测试。
- **以后可能会变。** TradingView 随时可能改动，不会另行通知。
- **自己重做一遍。** 在图表上放一个小脚本，隐藏一条线，选一个颜色，然后只改一处，点“Update on chart”。[`test_pine_update_check.py`](test_pine_update_check.py) 里有每条规律的新旧两版小脚本。如果结果不同，欢迎提 Issue 并附上两版脚本，中文、英文都可以。

## 许可证

[MIT](LICENSE)。本项目与 TradingView 没有关联。TradingView 和 Pine Script 是 TradingView, Inc. 的商标。

---

注册[免费的 FibAlgo 账号](https://fibalgo.com/zh/signup?plan=basic&utm_source=github&utm_medium=referral&utm_campaign=pine-script-update-check&utm_content=readme-zh)，即可使用 35 个免费的 TradingView 指标（订单块、FVG、流动性、威科夫等）：[打开指标库](https://fibalgo.com/zh/library?utm_source=github&utm_medium=referral&utm_campaign=pine-script-update-check&utm_content=readme-zh)。
