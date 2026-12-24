'''One small before and after pair for each rule of pine_update_check.py.

    python test_pine_update_check.py

To see a rule on TradingView: add the old script to a chart, change a color, a line width and an input, hide a plot,
then paste the new script and press "Update on chart".
'''
import contextlib
import io
import os
import re
import tempfile
import unittest
from pathlib import Path

from pine_update_check import compare, main

RESET, KEPT, UNSURE = 'RESET', 'KEPT', 'UNSURE'

BASE = '''//@version=6
indicator("Style test", "STYLE", overlay = false)
int len1 = input.int(7, "Length 1", minval = 1)
int len2 = input.int(21, "Length 2", minval = 1)
float r1 = ta.rsi(close, len1)
float r2 = ta.rsi(close, len2)
float r3 = ta.rsi(close, 50)
bool up = ta.crossover(r1, r2)
plot(r1, "One", #2962FF)
plot(r2, "Two", #FF6D00)
plot(r3, "Three", #089981)
hline(50, "Middle", #787B86)
plotshape(up, "Mark", shape.triangleup, location.bottom, #E91E63)
// test 0
'''
DRAWN = BASE + '''var table t = table.new(position.top_right, 1, 1, bgcolor = #2962FF)
table.cell(t, 0, 0, "x", text_color = #FF6D00, bgcolor = #089981)
var line l1 = line.new(bar_index, 50, bar_index + 1, 50, color = #787B86)
var box b1 = box.new(bar_index, 60, bar_index + 1, 40, border_color = #787B86, bgcolor = #721840)
'''
CHART = BASE + '''bool light = color.r(chart.bg_color) > 128
var color ink = light ? #B0B0B0 : #BFCAD6
var table t = table.new(position.top_right, 1, 1)
table.cell(t, 0, 0, "x", text_color = ink, bgcolor = #0C0F18)
'''
SETS = '''//@version=6
indicator("Inputs")
int a = input.int(10, "A", minval = 1, maxval = 100, group = "G")
float b = input(20, "B", tooltip = "old")
string c = input.string("Top", "C", options = ["Top", "Bottom", "Left"], inline = "x")
int d1 = input.int(5, "")
int d2 = input.int(5, "")
int d3 = input.int(5, "")
color e = input.color(#FF9800, "E")
'''
PLACE = '''//@version=6
indicator("Color test", "S1")
int length = input.int(7, "Length")
color tint = input.color(#2962FF, "Tint")
int gap = input.int(3, "Gap")
plot(close + gap, "One", tint)
plot(close + 10, "Two", #FF6D00)
plot(close + 20, "Three", #E91E63)
plot(length, "Value", #787B86, display = display.status_line)
'''
NIGHT = '''color ink = color.r(chart.bg_color) > 128 ? #000000 : #FFFFFF
var table t = table.new(position.top_right, 2, 1)
if barstate.islast
    table.cell(t, 0, 0, "A", text_color = tint)
    table.cell(t, 1, 0, "B", text_color = ink)
'''
ROWS = '''//@version=6
indicator("Style test", "TC", overlay = false, max_lines_count = 50)
// blank 1
// blank 2
int len = input.int(7, "Length")
color ca = input.color(#2962FF, "Color A")
color cb = input.color(#FF6D00, "Color B")
float r1 = ta.rsi(close, len)
float r2 = ta.rsi(close, 21)
p1 = plot(r1, "One", ca)
p2 = plot(r2, "Two", cb)
plot(88, "Three", #089981)
hline(50, "Middle", #787B86)
bool over = r1 > 70
plotshape(over, "Mark", shape.triangleup, location.bottom, #E91E63)
fill(p1, p2, color.new(#2962FF, 90), title = "Fill")
bgcolor(over ? #089981 : na, title = "Background")
alertcondition(over, "Over", "Over")
var line l1 = line.new(bar_index, 50, bar_index + 1, 50, color = #787B86)
var table t = table.new(position.top_right, 1, 1, bgcolor = #787B86)
var box b1 = box.new(bar_index, 60, bar_index + 1, 40, border_color = #787B86, bgcolor = #787B86)
if barstate.islast
    alert("One", alert.freq_once_per_bar_close)
float z = 1.0
if r1 > 50
    z := 2.0
float extra = close * 2
// end
'''


def sub(text, a, b):
    if a not in text:
        raise ValueError('not in the script: ' + a)
    return text.replace(a, b, 1)


def first_rules():
    B, D, C = BASE, DRAWN, CHART
    cond = 'alertcondition(up, "Up", "Crossed")\n'
    call = 'if up\n    alert("One", alert.freq_once_per_bar_close)\n'
    lab = 'label.new(bar_index, 50, "a")\n'
    own = 'label.new(bar_index, 50, "", color = #2962FF, textcolor = #2962FF)\n'
    two, three = 'plot(r2, "Two", #FF6D00)\n', 'plot(r3, "Three", #089981)\n'
    run = sub(sub(C, 'bool up', 'color main = color.r(chart.bg_color) > 128 ? #006046 : #2962FF\nbool up'),
              'plot(r1, "One", #2962FF)', 'plot(r1, "One", main)')
    return [
        ('comment', B, sub(B, 'test 0', 'test 1'), KEPT),
        ('new number input at the end', B, B + 'int more = input.int(1, "More")\n', KEPT),
        ('new plot', B, B + 'plot(close, "Four", #2962FF)\n', RESET),
        ('invisible plot', B, B + 'plot(80, "Space", color = na, display = display.pane, editable = false)\n', RESET),
        ('default color', B, sub(B, '#2962FF', '#00BCD4'), RESET),
        ('first table', B, B + 'var table t = table.new(position.top_right, 1, 1)\n', RESET),
        ('first line', B, B + 'var line l = line.new(bar_index, 80, bar_index, 80, color = na)\n', RESET),
        ('first box', B, B + 'var box k = box.new(bar_index, 80, bar_index, 80, border_color = na, bgcolor = na)\n', RESET),
        ('first label, color already in the code', B, B + own, RESET),
        ('last label gone', B + own, B, RESET),
        ('bgcolor, color already in the code', B, B + 'bgcolor(up ? #E91E63 : na, title = "Background")\n', RESET),
        ('order of plots', B, sub(B, two + three, three + two), RESET),
        ('title and short title', B, sub(sub(B, 'Style test', 'New name'), 'STYLE', 'S1'), KEPT),
        ('short title and calc_bars_count', B, sub(B, '"STYLE", overlay = false', '"S2", overlay = false, calc_bars_count = 5000'), KEPT),
        ('max_bars_back and max_lines_count', B, sub(B, 'overlay = false', 'overlay = false, max_bars_back = 500, max_lines_count = 500'), KEPT),
        ('plot title', B, sub(B, '"One"', '"First"'), KEPT),
        ('plot gone', B, sub(B, three, ''), RESET),
        ('linewidth', B, sub(B, '"Two", #FF6D00', '"Two", #FF6D00, linewidth = 2'), RESET),
        ('display', B, sub(B, '"Two", #FF6D00', '"Two", #FF6D00, display = display.pane'), RESET),
        ('hline price', B, sub(B, 'hline(50', 'hline(55'), RESET),
        ('new hline', B, B + 'hline(30, "Low", #787B86)\n', RESET),
        ('first alertcondition', B, B + cond, RESET),
        ('second alertcondition', B + cond, B + cond + 'alertcondition(r1 > 70, "High", "High")\n', RESET),
        ('alertcondition title and message', B + cond, B + sub(sub(cond, '"Up"', '"Above"'), 'Crossed', 'Cross'), RESET),
        ('alertcondition message', B + cond, B + sub(cond, 'Crossed', 'Crossed!'), RESET),
        ('first alert', B, B + call, RESET),
        ('second alert', B + call, B + call + '    alert("Two", alert.freq_once_per_bar_close)\n', KEPT),
        ('alert text', B + call, B + sub(call, 'One', 'First'), KEPT),
        ('new calculation', B, B + 'float z = ta.ema(close, 20) * 2\n', KEPT),
        ('bool and string input', B, B + 'bool x1 = input.bool(true, "X")\nstring x2 = input.string("a", "Y")\n', KEPT),
        ('timeframe input and request', B, B + 'string tf = input.timeframe("240", "TF")\nfloat h = request.security("", tf, close)\n', KEPT),
        ('source input', B, B + 'float src = input.source(close, "Source")\n', KEPT),
        ('hidden input in a new group', B, B + 'int g1 = input.int(1, "Hidden", group = "New", display = display.none)\n', KEPT),
        ('color input, color already in the code', B, B + 'color rc = input.color(#2962FF, "Color")\n', RESET),
        ('first color by chart background', B, B + 'color back = chart.bg_color\n', RESET),
        ('var removed', sub(B, 'bool up', 'var color main = #2962FF\nbool up'), sub(B, 'bool up', 'color main = #2962FF\nbool up'), KEPT),
        ('second line', D, D + 'var line l2 = line.new(bar_index, 50, bar_index, 50, color = na)\n', KEPT),
        ('second box', D, D + 'var box b2 = box.new(bar_index, 1, bar_index, 1, border_color = na, bgcolor = na)\n', KEPT),
        ('second table, old colors', D, D + 'var table t2 = table.new(position.bottom_right, 1, 1, bgcolor = #2962FF)\n'
         'table.cell(t2, 0, 0, "y", text_color = #FF6D00)\n', KEPT),
        ('second table, new color', D, D + 'var table t2 = table.new(position.bottom_right, 1, 1, bgcolor = #123456)\n', RESET),
        ('cell without a color', D, D + 'table.cell(t, 0, 0, "z")\n', RESET),
        ('cell text', D, sub(D, '"x"', '"new text"'), KEPT),
        ('new cell, old color', D, D + 'table.cell(t, 0, 0, "q", text_color = #FF6D00)\n', KEPT),
        ('new cell, new color', D, D + 'table.cell(t, 0, 0, "q", text_color = #00FF00)\n', RESET),
        ('cell text color', D, sub(D, 'text_color = #FF6D00', 'text_color = #AABBCC'), RESET),
        ('table position', D, sub(D, 'position.top_right', 'position.bottom_left'), KEPT),
        ('color gone from the code', D, sub(D, 'bgcolor = #721840', 'bgcolor = na'), RESET),
        ('second label, same defaults', D + lab, D + lab + lab, KEPT),
        ('second label, new color', D + lab, D + lab + 'label.new(bar_index, 50, "b", color = #00FF00, textcolor = #00FF00)\n', RESET),
        ('colors by background for the first time', B, C, RESET),
        ('by background: table text', C, sub(C, '#B0B0B0', '#424B56'), KEPT),
        ('by background: cell background', C, sub(C, '#0C0F18', '#721840'), KEPT),
        ('by background: constant plot color', C, sub(C, '#FF6D00', '#00BCD4'), RESET),
        ('by background: constant plot color becomes calculated', C, run, RESET),
        ('by background: calculated plot color', run, sub(run, '#006046 : #2962FF', '#0083A7 : #FF9800'), KEPT),
        ('fill', B, B + 'fill(p1, p2, #2962FF)\n', RESET),
        ('not measured: another label without a color', B + own, B + own + lab, UNSURE),
        ('not measured: hline width', B, sub(B, '"Middle", #787B86', '"Middle", #787B86, linewidth = 2'), UNSURE),
        ('colors in comments and strings do not count', B, B + '// #ABCDEF\nstring m = "#ABCDEF // plot(x)"\n', KEPT),
    ]


def place_rules():
    '''The place of an input, and active.'''
    R = PLACE
    flag, cap = 'bool extra = input.bool(true, "Extra")\n', 'int limit = input.int(30, "Limit")\n'
    top, tint, gap, end = 'int length', 'color tint', 'int gap', 'plot(close + gap'

    def above(text, mark, line):
        return sub(text, mark, line + mark)

    def lock(text, e):
        return sub(text, '"Gap")', '"Gap", active = %s)' % e)

    fixed = sub(sub(R, 'color tint = input.color(#2962FF, "Tint")\n', ''), '"One", tint', '"One", #2962FF')
    F1 = above(fixed, top, flag)
    inside = sub(R, '"One", tint', '"One", #2962FF')
    T = inside + 'var table t = table.new(position.top_right, 1, 1)\ntable.cell(t, 0, 0, "A", text_color = tint)\n'
    N = inside + NIGHT
    before = above(N, top, 'bool past = input.bool(true, "Past")\n')
    grey = sub(sub(lock(before, 'false'), '"Tint")', '"Tint", active = false)'), '"Length")', '"Length", active = false)')
    E = F1 + sub(NIGHT, 'text_color = tint', 'text_color = ink')
    L1 = lock(E, 'extra')
    L2 = above(L1, top, cap)
    L3 = above(L2, end, 'int tail = input.int(40, "Tail")\n')
    return [
        ('short title only', R, sub(R, 'S1', 'S2'), KEPT),
        ('new input above the color input', R, above(R, tint, flag), RESET),
        ('new input at the top', R, above(R, top, flag), RESET),
        ('new input at the end', R, above(R, end, flag), KEPT),
        ('new input in the middle, below the color input', R, above(R, gap, flag), KEPT),
        ('active = false', R, lock(R, 'false'), KEPT),
        ('active reads another input', R, lock(R, 'length > 8'), RESET),
        ('active condition changed', lock(R, 'length > 8'), lock(R, 'length > 5'), RESET),
        ('active unchanged', lock(R, 'length > 5'), sub(lock(R, 'length > 5'), 'S1', 'S2'), KEPT),
        ('active removed', lock(R, 'length > 5'), R, RESET),
        ('constant colors, new input at the top', fixed, F1, KEPT),
        ('constant colors, active reads another input', F1, lock(F1, 'extra'), RESET),
        ('new input above the one that active reads', lock(F1, 'extra'), above(lock(F1, 'extra'), 'bool extra', cap), RESET),
        ('color input used only in a table, new input above', T, above(T, tint, flag), RESET),
        ('by background: new input above the color input', N, above(N, tint, flag), KEPT),
        ('by background: the same, color input used by a plot', R + NIGHT, above(R + NIGHT, top, flag), KEPT),
        ('by background: three active = false and a new input at the end', before, above(grey, end, flag), KEPT),
        ('by background: active reads another input', E, L1, RESET),
        ('two inputs above swapped', above(R, top, flag), above(R, tint, flag), KEPT),
        ('input above the color input removed', above(R, tint, flag), R, RESET),
        ('removed input replaced by another', above(R, top, flag), above(R, top, cap), KEPT),
        ('new input above the one that has active', L1, L2, RESET),
        ('new input at the end of a script with active', L2, L3, KEPT),
        ('new last input with its own active', L3, above(L3, end, 'int late = input.int(50, "Late", active = extra)\n'), RESET),
    ]


def second_rules():
    '''Everything measured on December 23. The options are the lines underlined in the editor.'''
    R = ROWS

    def cut(start):
        return ''.join(x for x in R.splitlines(True) if not x.startswith(start))

    def head(more):
        return sub(R, 'max_lines_count = 50', 'max_lines_count = 50, ' + more)

    def up(text):
        return sub(text, 'int len', 'int none = 0\nint len')

    a, b = 'color ca = input.color(#2962FF, "Color A")\n', 'color cb = input.color(#FF6D00, "Color B")\n'
    loose = sub(sub(R, '"One", ca', '"One", #2962FF'), '"Two", cb', '"Two", #FF6D00')
    hot = sub(R, 'z := 2.0', 'z := ta.rsi(close, 5)')
    at = hot[:hot.index('z := ta.rsi')].count('\n') + 1
    six, calm = sub(hot, '(close, 5)', '(close, 6)'), sub(hot, 'if r1 > 50', 'if len > 5')
    twin = sub(R, 'float extra', 'int i1 = input.int(1, "Low", inline = "x")\nint i2 = input.int(2, "High", inline = "x")\nfloat extra')
    single = sub(twin, '"High", inline', '"", inline')
    grey, own = '50, color = #787B86', R + 'f() =>\n    ta.ema(close, 5)\n'
    early, late = 'float ph = %s\n', 'float ph = na\nif over\n    ph := %s\n'
    return [
        ('first linefill', R, R + 'linefill.new(l1, l1, #787B86)\n', {}, RESET),
        ('first polyline', R, R + 'polyline.new(array.from(chart.point.now(50)), line_color = #787B86)\n', {}, RESET),
        ('fill added', cut('fill('), R, {}, RESET),
        ('barcolor added', R, R + 'barcolor(over ? #089981 : na)\n', {}, RESET),
        ('plot style', R, sub(R, '"One", ca', '"One", ca, style = plot.style_stepline'), {}, RESET),
        ('shape of plotshape', R, sub(R, 'shape.triangleup', 'shape.circle'), {}, RESET),
        ('hline gone', R, cut('hline('), {}, RESET),
        ('hline style', R, sub(R, '"Middle", #787B86', '"Middle", #787B86, hline.style_dotted'), {}, RESET),
        ('hline color, already in the code', R, sub(R, '"Middle", #787B86', '"Middle", #E91E63'), {}, RESET),
        ('bgcolor gone', R, cut('bgcolor('), {}, RESET),
        ('alertcondition gone', R, cut('alertcondition('), {}, RESET),
        ('last alert gone', R, sub(R, 'if barstate.islast\n    alert("One", alert.freq_once_per_bar_close)\n', ''), {}, RESET),
        ('last line gone', R, cut('var line'), {}, RESET),
        ('last table gone', R, cut('var table'), {}, RESET),
        ('last box gone', R, cut('var box'), {}, RESET),
        ('transparency only', R, sub(R, '#2962FF, 90', '#2962FF, 80'), {}, RESET),
        ('first color.from_gradient', R, sub(R, grey, '50, color = color.from_gradient(r1, 0, 100, #787B86, #2962FF)'), {}, RESET),
        ('color of the user inside color.new', R, sub(R, grey, '50, color = color.new(ca, 90)'), {}, RESET),
        ('constant instead of the color input', R, sub(sub(R, a, ''), '"One", ca', '"One", #2962FF'), {}, RESET),
        ('two used color inputs swapped', R, sub(R, a + b, b + a), {}, RESET),
        ('two unused color inputs swapped', loose, sub(loose, a + b, b + a), {}, KEPT),
        ('overlay', R, sub(R, 'overlay = false', 'overlay = true'), {}, RESET),
        ('precision', R, head('precision = 2'), {}, RESET),
        ('format', R, head('format = format.price'), {}, RESET),
        ('scale', R, head('scale = scale.left'), {}, RESET),
        ('explicit_plot_zorder', R, head('explicit_plot_zorder = true'), {}, RESET),
        ('behind_chart', R, head('behind_chart = false'), {}, RESET),
        ('dynamic_requests without a request', R, head('dynamic_requests = false'), {}, KEPT),
        ('CW10013: = instead of := in a block', R, sub(R, 'z := 2.0', 'float z = 2.0'), {}, RESET),
        (':= without a warning', R, sub(R, 'z := 2.0', 'z := 3.0'), {}, KEPT),
        ('two inputs in a row, the second without a title', R, single, {}, KEPT),
        ('CW10026: the second one got a title', single, twin, {}, RESET),
        ('title of an input without a warning', single, sub(single, '"Low"', '"Low 2"'), {}, KEPT),
        ('CW10026: line below', twin, twin + '// one more line\n', {}, KEPT),
        ('CW10026: one comment line at the top', twin, sub(twin, '// blank 1', '// blank 0\n// blank 1'), {}, RESET),
        ('CW10026: comment at the end of the line', twin, sub(twin, '"High", inline = "x")', '"High", inline = "x") // note'), {}, KEPT),
        ('CW10026: one comment line less, one line more', twin, up(sub(twin, '// blank 2\n', '')), {}, KEPT),
        ('CW10003: one comment line less, one line more', hot, up(sub(hot, '// blank 2\n', '')), {'old_warnings': [at]}, KEPT),
        ('CW10003: two lines below', hot, hot + 'float s1 = 1.0\nfloat s2 = 2.0\n', {'old_warnings': [at]}, KEPT),
        ('CW10003: another number in the same columns', hot, six, {'old_warnings': [at]}, KEPT),
        ('CW10003: the same, lines of both versions given', hot, six, {'old_warnings': [at], 'new_warnings': [at]}, KEPT),
        ('CW10003: line above', hot, up(hot), {'old_warnings': [at]}, RESET),
        ('CW10003: line above, lines of both versions given', hot, up(hot), {'old_warnings': [at], 'new_warnings': [at + 1]}, RESET),
        ('CW10003: line above, underlined lines not given', hot, up(hot), {}, UNSURE),
        ('ta. inside an if that only reads an input', calm, up(calm), {}, KEPT),
        ('ta. moved into an if', R + early % 'ta.pivothigh(5, 5)', R + late % 'ta.pivothigh(5, 5)', {}, UNSURE),
        ('own function with ta. moved into an if', own + early % 'f()', own + late % 'f()', {}, UNSURE),
    ]


def input_rules():
    '''(name, new script, inputs that go back to default, inputs whose value moves to another one)'''
    S = SETS
    return [
        ('title', sub(S, '"A"', '"AA"'), ['A'], 0),
        ('group', sub(S, 'group = "G"', 'group = "H"'), ['A'], 0),
        ('default', sub(S, 'input.int(10', 'input.int(12'), ['A'], 0),
        ('type', sub(S, 'int a = input.int(10', 'float a = input.float(10'), ['A'], 0),
        ('tooltip', sub(S, 'old', 'new'), [], 0),
        ('inline', sub(S, 'inline = "x"', 'inline = "y"'), [], 0),
        ('input.int instead of input', sub(S, 'input(20', 'input.int(20'), [], 0),
        ('variable name', sub(S, 'int a =', 'int size ='), [], 0),
        ('new option', sub(S, '"Left"]', '"Left", "Right"]'), [], 0),
        ('order of options', sub(S, '["Top", "Bottom", "Left"]', '["Left", "Top", "Bottom"]'), [], 0),
        ('new input in the middle', sub(S, 'string c', 'bool more = input.bool(false, "More")\nstring c'), [], 0),
        ('new input without a title at the top', sub(S, 'int a', 'int d0 = input.int(5, "")\nint a'), [], 3),
        ('new input without a title at the end', S + 'int d4 = input.int(5, "")\n', [], 0),
        ('default color', sub(S, '#FF9800', '#00BCD4'), ['E'], 0),
        ('input gone', sub(S, 'float b = input(20, "B", tooltip = "old")\n', ''), [], 0),
    ]


class Rules(unittest.TestCase):
    def check(self, cases):
        for name, old, new, options, want in cases:
            with self.subTest(name):
                got = compare(old, new, **options)
                self.assertEqual(got['style'], want, got['resets'] + got['not_measured'] + got['questions'])

    def test_first_day(self):
        self.check([(name, old, new, {}, want) for name, old, new, want in first_rules()])

    def test_place_and_active(self):
        self.check([(name, old, new, {}, want) for name, old, new, want in place_rules()])

    def test_second_day(self):
        self.check(second_rules())

    def test_inputs(self):
        for name, new, reset, shifted in input_rules():
            with self.subTest(name):
                got = compare(SETS, new)['inputs']
                self.assertEqual([re.match(r'"([^"]*)"', x).group(1) for x in got['reset']], reset)
                self.assertEqual(len(got['shifted']), shifted)
        for new, word in ((sub(SETS, 'maxval = 100', 'maxval = 50'), 'largest'), (sub(SETS, '"Bottom", ', ''), 'Bottom')):
            got = compare(SETS, new)['inputs']
            self.assertEqual((len(got['check']), got['reset']), (1, []))
            self.assertIn(word, got['check'][0])

    def test_not_measured(self):
        self.assertEqual(compare(sub(BASE, 'version=6', 'version=5'), BASE)['style'], UNSURE)
        for old, new in ((BASE, 'plot(close)'), (BASE, BASE + 'plot(close')):
            with self.assertRaises(ValueError):
                compare(old, new)
        with self.assertRaises(ValueError):
            compare(BASE, BASE, old_warnings=[999])

    def test_skill_matches_repo(self):
        # Installers copy only the skill directory. Keep the offline files in sync.
        root = Path(__file__).resolve().parent
        skill = root / 'skills' / 'pine-script-update-check'
        for name, folder in [('pine_update_check.py', 'scripts'), ('MEASUREMENTS.md', 'references'), ('LICENSE', '')]:
            self.assertEqual((root / name).read_bytes(), (skill / folder / name).read_bytes(), name)
        readme = (root / 'README.md').read_text(encoding='utf-8')
        section = readme[readme.index('### 5. '):readme.index('### 6. ')].strip()
        self.assertIn(section, (skill / 'references' / 'README.md').read_text(encoding='utf-8'))

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = [os.path.join(folder, name) for name in ('old.pine', 'new.pine')]
            for path, text in zip(paths, (BASE, BASE + 'plot(close, "Four", #2962FF)\n')):
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(text)
            for args, code, word in ((paths, 1, 'RESET'), ([paths[0]] * 2, 0, 'KEPT'), (paths + ['--json'], 1, '"release_note"')):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(main(args), code)
                self.assertIn(word, out.getvalue())


if __name__ == '__main__':
    unittest.main()
