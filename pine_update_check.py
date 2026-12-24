#!/usr/bin/env python3
'''pine_update_check: will this update reset your users' settings on TradingView?

    python pine_update_check.py old.pine new.pine

It compares two versions of a Pine Script indicator and lists
  - the changes that are known to reset the Style and Visibility tabs of everyone who updates,
  - every input that goes back to its default,
  - whether the color pickers disappear from the Style tab.

The rules were measured on TradingView on December 22 and 23, 2026, see MEASUREMENTS.md.
It reads the two files and nothing else: no network, no account, no packages. It is not a compiler.
Exit code: 0 Style is kept, 1 Style is reset, 3 unsure, 2 the files could not be compared.
Not affiliated with TradingView.
'''
import argparse
import difflib
import json
import re
import sys
import textwrap
from collections import Counter

TAIL = ' format precision force_overlay'
PLOTS = {
    'plot': 'series title color linewidth style trackprice histbase offset join editable show_last display' + TAIL + ' linestyle',
    'plotshape': 'series title style location color offset text textcolor editable size show_last display' + TAIL,
    'plotchar': 'series title char location color offset text textcolor editable size show_last display' + TAIL,
    'plotarrow': 'series title colorup colordown offset minheight maxheight editable show_last display' + TAIL,
    'plotcandle': 'open high low close title color wickcolor editable show_last bordercolor display' + TAIL,
    'plotbar': 'open high low close title color editable show_last display' + TAIL,
}
PAINT = {
    'fill': 'a b color title editable show_last fillgaps display',
    'bgcolor': 'color offset editable show_last title display force_overlay',
    'barcolor': 'color offset editable show_last title display',
}
WITH_LIMITS = 'defval title minval maxval step tooltip inline group confirm display active'
WITH_OPTIONS = 'defval title options tooltip inline group confirm display active'
SIMPLE = 'defval title tooltip inline group confirm display active'
INPUTS = {
    'input': 'defval title tooltip inline group display active',
    'input.int': WITH_LIMITS, 'input.float': WITH_LIMITS, 'input.bool': SIMPLE,
    'input.string': WITH_OPTIONS, 'input.timeframe': WITH_OPTIONS, 'input.session': WITH_OPTIONS,
    'input.enum': WITH_OPTIONS, 'input.symbol': SIMPLE, 'input.color': SIMPLE, 'input.time': SIMPLE,
    'input.price': SIMPLE, 'input.source': 'defval title tooltip inline group display active confirm',
    'input.text_area': 'defval title tooltip group confirm display active',
}
HEAD = {
    'indicator': 'title shorttitle overlay format precision scale max_bars_back timeframe timeframe_gaps '
                 'explicit_plot_zorder max_lines_count max_labels_count max_boxes_count calc_bars_count '
                 'max_polylines_count dynamic_requests behind_chart',
    'strategy': 'title shorttitle overlay format precision scale',
}
TYPES = {
    'table': ('table.new', 'position columns rows bgcolor frame_color frame_width border_color border_width force_overlay'),
    'line': ('line.new', 'x1 y1 x2 y2 xloc extend color style width force_overlay'),
    'box': ('box.new', 'left top right bottom border_color border_width border_style extend xloc bgcolor text '
                       'text_size text_color'),
    'label': ('label.new', 'x y text xloc yloc color style textcolor size textalign tooltip'),
    'polyline': ('polyline.new', 'points curved closed xloc line_color fill_color line_style line_width force_overlay'),
    'linefill': ('linefill.new', 'line1 line2 color'),
}
OTHER = {
    'hline': 'price title color linestyle linewidth editable display',
    'alertcondition': 'condition title message',
    'alert': 'message freq',
    'table.cell': 'table_id column row text width height text_color text_halign text_valign text_size bgcolor tooltip',
    'color.new': 'color transp',
    'color.rgb': 'red green blue transp',
}
SIG = {}
for group in (PLOTS, PAINT, INPUTS, HEAD, OTHER):
    SIG.update(group)
for call_name, params in TYPES.values():
    SIG[call_name] = params

# Colors TradingView fills in by itself when the argument is missing. They count as colors of the script.
FILLED = {
    'table.cell': [('text_color', 'the default text color of a table cell')],
    'label.new': [('color', 'the default color of a label'), ('textcolor', 'the default text color of a label')],
    'line.new': [('color', 'the default color of a line')],
    'box.new': [('border_color', 'the default border color of a box'), ('bgcolor', 'the default background of a box')],
}
QUIET_HEAD = {'title', 'shorttitle', 'calc_bars_count', 'max_bars_back', 'max_lines_count', 'max_labels_count',
              'max_boxes_count', 'max_polylines_count'}
# Changing one of these resets Style. The value is TradingView's default.
HEAD_RESETS = {'overlay': 'false', 'precision': '', 'format': 'format.inherit', 'scale': '', 'explicit_plot_zorder': 'false',
               'behind_chart': 'true'}
DATA = {'series', 'open', 'high', 'low', 'close', 'title'}
COLORS = {'color', 'colorup', 'colordown', 'textcolor', 'wickcolor', 'bordercolor'}
DEFAULTS = {'linewidth': '1', 'display': 'display.all', 'editable': 'true', 'trackprice': 'false',
            'join': 'false', 'offset': '0'}
OWN_DEFAULTS = {'plot': {'style': 'plot.style_line', 'linestyle': 'plot.linestyle_solid'}, 'plotshape': {'style': 'shape.xcross'},
                'hline': {'linestyle': 'hline.style_solid'}}
SOURCES = {'open', 'high', 'low', 'close', 'hl2', 'hlc3', 'ohlc4', 'hlcc4', 'volume'}
WORDS = {'true', 'false', 'na', 'and', 'or', 'not', 'if', 'else', 'switch', 'for', 'while', 'to', 'by', 'in'}
NAMED_COLORS = 'aqua|black|blue|fuchsia|gray|green|lime|maroon|navy|olive|orange|purple|red|silver|teal|white|yellow'
NOT_MEASURED = ' (not measured)'

CALL = re.compile(r'(?<![\w.])(' + '|'.join(re.escape(x) for x in sorted(SIG, key=len, reverse=True)) + r')\s*\(')
NAMED = re.compile(r'\s*([A-Za-z_]\w*)\s*=(?!=)')
ASSIGN = re.compile(r'(?m)^[ \t]*(?:(?:var|varip|const|simple|series|export)[ \t]+)*'
                    r'(?:[A-Za-z_][\w.]*(?:<[^>\n]*>)?(?:\[\])?[ \t]+)?([A-Za-z_]\w*)[ \t]*:?=(?![=>])[ \t]*')
LIT = re.compile(r'#[0-9A-Fa-f]{8}\b|#[0-9A-Fa-f]{6}\b|(?<![\w.])color\.(?:' + NAMED_COLORS + r')\b')
CHART = re.compile(r'\bchart\.(?:bg|fg)_color\b')
GRADIENT = re.compile(r'\bcolor\.from_gradient\s*\(')
IDENT = re.compile(r'(?<![\w.#])([A-Za-z_]\w*)(?![\w]|\s*[.(])')
NUMBER = re.compile(r'[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?')
ANY_INPUT = re.compile(r'(?<![\w.])input(?:\.\w+)?\s*\(')
VERSION = re.compile(r'(?m)^\s*//\s*@version\s*=\s*(\d+)')
# For compiler warnings. A wrapped line is indented by something other than a multiple of four.
CALLED = re.compile(r'(?<![\w.])(ta\.\w+|[A-Za-z_]\w*)\s*\(')
LAZY = re.compile(r'(?<![\w.])(?:and|or)\b')
WRAPPED = re.compile(r'\n([ \t]+)\S')
FUNC = re.compile(r'(?:(?:export|method)[ \t]+)*([A-Za-z_]\w*)[ \t]*\(.*?\)[ \t]*=>', re.S)
OPENS = re.compile(r'(?:[^=]*?=\s*)?(else\s+if|if|else|switch)\b(.*)', re.S)
DECLARED = re.compile(r'(?:(?:var|varip|const|simple|series)[ \t]+)*(?:[A-Za-z_][\w.]*(?:<[^>\n]*>)?(?:\[\])?[ \t]+)?'
                      r'([A-Za-z_]\w*)[ \t]*=(?![=>])')


def scan(text):
    '''Comments become blanks. In the mask the inside of strings is hidden as well.'''
    raw, mask, i, n = list(text), list(text), 0, len(text)
    while i < n:
        c = text[i]
        if c == '/' and text[i:i + 2] == '//':
            while i < n and text[i] != '\n':
                raw[i] = mask[i] = ' '
                i += 1
        elif c in '"\'':
            i += 1
            while i < n and text[i] != c and text[i] != '\n':
                mask[i] = '_'
                if text[i] == '\\' and i + 1 < n and text[i + 1] != '\n':
                    i += 1
                    mask[i] = '_'
                i += 1
            i += 1
        else:
            i += 1
    return ''.join(raw), ''.join(mask)


def closing(mask, start):
    depth = 0
    for i in range(start, len(mask)):
        if mask[i] in '([{':
            depth += 1
        elif mask[i] in ')]}':
            depth -= 1
            if depth == 0:
                return i
    return None


def pieces(mask, a, b):
    out, depth, s = [], 0, a
    for i in range(a, b):
        ch = mask[i]
        if ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        elif ch == ',' and depth == 0:
            out.append((s, i))
            s = i + 1
    if mask[s:b].strip():
        out.append((s, b))
    return out


def squeeze(s):
    return ' '.join(s.split())


def flat(s):
    return re.sub(r'\s+', '', s or '')


def bare(v):
    return v[2:] if v[:2] in ('s:', 'n:') else v


class Script:
    def __init__(self, text):
        text = text.replace('\r\n', '\n')
        self.version = (VERSION.findall(text) or [''])[0]
        self.lines, self.rows = text.split('\n'), text.strip('\n').count('\n') + 1
        self.raw, self.mask = scan(text)
        self.depth, d = [], 0
        for ch in self.mask:
            if ch in ')]}':
                d -= 1
            self.depth.append(d)
            if ch in '([{':
                d += 1
        self.sets = {}
        for m in ASSIGN.finditer(self.mask):
            if self.depth[m.start(1)] > 0:
                continue
            j = m.end()
            while j < len(self.mask) and not (self.mask[j] == '\n' and self.depth[j] <= 0):
                j += 1
            self.sets.setdefault(m.group(1), []).append(squeeze(self.raw[m.end():j]))
        self.calls, self.errors = [], []
        for m in CALL.finditer(self.mask):
            line = self.mask.count('\n', 0, m.start()) + 1
            end = closing(self.mask, m.end() - 1)
            if end is None:
                self.errors.append('line %d: %s( is never closed' % (line, m.group(1)))
                continue
            self.calls.append(self.read(m.group(1), m.start(), m.end(), end, line))
        if not self.of(HEAD):
            self.errors.append('no indicator() call found, pass the whole script')

    def read(self, name, start, a, b, line):
        sig = SIG[name].split()
        parts = pieces(self.mask, a, b)
        free = [p for p in parts if not NAMED.match(self.mask[p[0]:p[1]])]
        if name in ('input.int', 'input.float') and len(free) > 2 and \
                self.raw[free[2][0]:free[2][1]].strip().startswith('['):
            sig = WITH_OPTIONS.split()
        args, at, pos = {}, {}, 0
        for s, e in parts:
            m = NAMED.match(self.mask[s:e])
            if m:
                key, s = m.group(1), s + m.end()
            else:
                key = sig[pos] if pos < len(sig) else 'arg%d' % pos
                pos += 1
            part = self.raw[s:e]
            args[key] = squeeze(part)
            at[key] = (e - len(part.lstrip()), s + len(part.rstrip()))
        head = self.mask[self.mask.rfind('\n', 0, start) + 1:start]
        var = ASSIGN.match(head)
        return {'name': name, 'args': args, 'at': at, 'line': line, 'var': var.group(1) if var else None}

    def of(self, names):
        names = {names} if isinstance(names, str) else set(names)
        return [c for c in self.calls if c['name'] in names]

    def follow(self, e, depth=0):
        '''The expression behind a name that is assigned exactly once.'''
        e = (e or '').strip()
        if depth < 6 and re.fullmatch(r'[A-Za-z_]\w*', e) and len(self.sets.get(e, ())) == 1:
            return self.follow(self.sets[e][0], depth + 1)
        return e

    def lit(self, e):
        e = self.follow(e)
        if len(e) > 1 and e[0] in '"\'' and e[-1] == e[0] and e[0] not in e[1:-1]:
            return 's:' + e[1:-1]
        if NUMBER.fullmatch(e):
            return 'n:%g' % float(e)
        return flat(e)

    def live(self, e, depth=0):
        '''active: False = constant, True = reads an input, None = a name this file does not explain.'''
        e = self.follow(e)
        mask = scan(e)[1]
        if ANY_INPUT.search(mask):
            return True
        state = False
        for name in IDENT.findall(mask):
            if name in WORDS or not name.strip('_'):
                continue
            values = self.sets.get(name, ()) if depth < 6 else ()
            found = [self.live(v, depth + 1) for v in values]
            if True in found:
                return True
            if not values or None in found:
                state = None
        return state

    def stamp(self, e, places, depth=0):
        '''An active expression in which every input is replaced by its place in the list.'''
        e = (e or '').strip()
        out, last = '', 0
        for m in IDENT.finditer(scan(e)[1]):
            name = m.group(1)
            if name in places:
                text = '#%d' % places[name]
            elif name not in WORDS and depth < 6 and len(self.sets.get(name, ())) == 1:
                text = '(' + self.stamp(self.sets[name][0], places, depth + 1) + ')'
            else:
                continue
            out += e[last:m.start(1)] + text
            last = m.end(1)
        return flat(out + e[last:])

    def mix(self, call):
        '''color.new and color.rgb: constant (only constants), runtime (calculated) or ? (not visible).'''
        state = 'constant'
        for v in call['args'].values():
            e = self.follow(v)
            if LIT.fullmatch(e) or NUMBER.fullmatch(e):
                continue
            if re.fullmatch(r'[A-Za-z_]\w*', e) and e not in self.sets:
                state = '?'
            else:
                return 'runtime'
        return state

    def kind(self, e, depth=0):
        e = self.follow(e)
        mask = scan(e)[1]
        if CHART.search(mask) or GRADIENT.search(mask):
            return 'runtime'
        if e in ('', 'na') or LIT.fullmatch(e) or mask.startswith('input.color('):
            return 'constant'
        for name in IDENT.findall(mask):
            if name not in WORDS and depth < 6:
                if any(self.kind(v, depth + 1) == 'runtime' for v in self.sets.get(name, ()) if v != e):
                    return 'runtime'
        m = re.match(r'color\.(new|rgb)\s*\(', mask)
        if m:
            inner = Script(e).calls
            return self.mix(inner[0]) if inner else '?'
        return 'constant' if LIT.search(mask) else '?'

    def runtime(self):
        '''True: a color is worked out while the script runs. None: cannot tell from the file.'''
        if CHART.search(self.mask):
            return True, 'chart.bg_color or chart.fg_color'
        if GRADIENT.search(self.mask):
            return True, 'color.from_gradient()'
        state = False
        for c in self.of(('color.new', 'color.rgb')):
            k = self.mix(c)
            if k == 'runtime':
                return True, 'line %d: a value that is not constant inside %s()' % (c['line'], c['name'])
            if k == '?':
                state = None
        return state, ''

    def colors(self):
        out = {}
        for m in LIT.finditer(self.mask):
            t = m.group()
            out.setdefault(t.upper() if t[0] == '#' else t, self.mask.count('\n', 0, m.start()) + 1)
        for c in self.calls:
            if c['name'] in ('color.new', 'color.rgb') and self.mix(c) == 'constant':
                out.setdefault('%s(%s)' % (c['name'], ', '.join(self.follow(v) for v in c['args'].values())), c['line'])
            for param, label in FILLED.get(c['name'], ()):
                if param not in c['args']:
                    out.setdefault(label, c['line'])
        return out

    def title(self, c):
        t = bare(self.lit(c['args'].get('title', '')))
        return '"%s"' % t if t else '(no title)'

    def used(self, name):
        '''Is the variable read anywhere beside the place that sets it?'''
        return not name or len(re.findall(r'(?<![\w.])%s(?!\w)' % re.escape(name), self.mask)) > 1

    def steady(self, e, depth=0):
        '''True when the value cannot change during the run: only constants, inputs, timeframe.* and syminfo.*.'''
        mask = scan(self.follow(e))[1].strip()
        if depth > 6 or not mask or re.match(r'(?:if|switch|for|while)\b|input\.source\b', mask):
            return False
        if ANY_INPUT.match(mask) and closing(mask, mask.index('(')) == len(mask) - 1:
            return True
        mask = re.sub(r'(?<![\w.])(?:timeframe|syminfo)\.\w+\b(?!\s*\()', '1', mask)
        if any(m.group(1) not in WORDS for m in re.finditer(r'([A-Za-z_]\w*)\s*[.(]', mask)):
            return False
        return all(x in WORDS or not x.strip('_') or len(self.sets.get(x, ())) == 1 and self.steady(self.sets[x][0], depth + 1)
                   for x in IDENT.findall(mask))

    def guarded(self, a, p):
        '''Does the call at p stand behind and, or or ? in its own expression? Looks back as far as a.'''
        depth, skip = 0, False
        for i in range(p - 1, a - 1, -1):
            ch = self.mask[i]
            if ch in ')]}':
                depth += 1
            elif ch in '([{':
                depth, skip = max(0, depth - 1), skip and depth > 0
            elif depth == 0 and ch == ',':
                skip = True
            elif depth == 0 and not skip and (ch == '?' or LAZY.match(self.mask, i)):
                return True
        return False

    def end_of(self, i):
        '''End of the statement that starts at i. Brackets and wrapped lines belong to it.'''
        while True:
            while i < len(self.mask) and not (self.mask[i] == '\n' and self.depth[i] <= 0):
                i += 1
            m = WRAPPED.match(self.mask, i)
            if not m or len(m.group(1).expandtabs(4)) % 4 == 0:
                return i
            i = m.end() - 1

    def block_kind(self, head, before):
        '''func, type, calm (a condition that cannot change during the run), block, or ? when the file starts indented.
        before is the kind of the last block at the same depth, for else.'''
        if not head:
            return '?'
        if re.match(r'(?:export\s+)?(?:type|enum)\b', head):
            return 'type'
        if FUNC.match(head):
            return 'func'
        m = OPENS.match(head)
        if not m or m.group(1).startswith('else') and before != 'calm':
            return 'block'
        return 'calm' if m.group(1) == 'else' or self.steady(m.group(2)) else 'block'

    def warnings(self):
        '''Places the editor underlines: line, column, length, code, text, sure. Sure are a second title in one inline row
        (CW10026) and a name declared again with = in a block (CW10013). Only likely are ta.* calls, also through a function of
        the script, in a block (CW10003) or behind and, or, ? (CW10002).'''
        out, rows = [], set()

        def add(a, b, code, sure):
            line, column = self.mask.count('\n', 0, a) + 1, a - self.mask.rfind('\n', 0, a)
            out.append((line, column, b - a, code, squeeze(self.raw[a:b])[:50], sure))

        for c in self.of(INPUTS):
            row, title = (bare(self.lit(c['args'].get(p, ''))) for p in ('inline', 'title'))
            if row and title:
                row = (row, bare(self.lit(c['args'].get('group', ''))))
                if row in rows:
                    add(*c['at']['title'], 'CW10026', True)
                rows.add(row)
        scopes, own, last, head, pad, inside, i = [(0, '', set())], set(), {}, '', 0, '', 0
        while i < len(self.mask):
            e = self.end_of(i)
            text = self.mask[i:e].rstrip()
            body = text.lstrip()
            if body:
                a = i + len(text) - len(body)
                outer, pad = pad, len(text[:a - i].expandtabs(4))
                while scopes[-1][0] > pad:
                    scopes.pop()
                if pad > scopes[-1][0]:
                    last[outer] = self.block_kind(head, last.get(outer, ''))
                    scopes.append((pad, last[outer], set()))
                kinds = [s[1] for s in scopes]
                hot, f = 'block' in kinds or '?' in kinds, FUNC.match(body)
                inside = f.group(1) if f else inside if 'func' in kinds else ''
                for m in CALLED.finditer(self.mask, a, e):
                    if m.group(1)[:3] == 'ta.' or m.group(1) in own:
                        if inside:
                            own.add(inside)
                        if hot or self.guarded(a, m.start()):
                            end = closing(self.mask, m.end() - 1) or m.end()
                            add(m.start(), end + 1, 'CW10003' if hot else 'CW10002', False)
                d = None if kinds[-1] == 'type' or body.startswith('for ') else DECLARED.match(body)
                if d:
                    if any(d.group(1) in s[2] for s in scopes[:-1]):
                        add(a, i + len(text), 'CW10013', kinds[-1] in ('block', 'calm'))
                    scopes[-1][2].add(d.group(1))
                head = body
            i = e + 1
        return sorted(out)


def pair(old, new, names):
    '''(matched pairs, removed, added, order changed)'''
    o, n = old.of(names), new.of(names)

    def key(s, c):
        a = c['args']
        return c['name'], s.lit(a['title']) if 'title' in a else '?' + flat(a.get('series', a.get('price', '')))

    ko, kn = [key(old, c) for c in o], [key(new, c) for c in n]
    if ko == kn:
        return list(zip(o, n)), [], [], False
    same_calls = [k[0] for k in ko] == [k[0] for k in kn]
    if same_calls and Counter(ko) != Counter(kn):
        return list(zip(o, n)), [], [], False
    rest, both, gone = list(range(len(n))), [], []
    for i, c in enumerate(o):
        hit = next((j for j in rest if kn[j] == ko[i]), None)
        if hit is None:
            gone.append(c)
        else:
            rest.remove(hit)
            both.append((c, n[hit]))
    return both, gone, [n[j] for j in rest], not gone and not rest


def values(a, b):
    '''The arguments of two matching calls, with the defaults of TradingView filled in.'''
    own = OWN_DEFAULTS.get(a['name'], {})
    for p in sorted(set(a['args']) | set(b['args'])):
        default = own.get(p, DEFAULTS.get(p, ''))
        yield p, a['args'].get(p, default), b['args'].get(p, default)


def color_change(old, x, new, y):
    a, b = old.follow(x), new.follow(y)
    ka, kb = old.kind(a), new.kind(b)
    if flat(a) == flat(b) and ka == kb:
        return ''
    if ka == kb == 'runtime':
        return 'runtime'
    if '?' in (ka, kb):
        return '?'
    if '?' in a and '?' in b and LIT.findall(scan(a)[1]) == LIT.findall(scan(b)[1]) and 'color.new' not in a + b:
        return ''
    return 'reset'


def inputs_of(s):
    out = []
    for c in s.of(INPUTS):
        a = c['args']
        typ, value = c['name'][6:], s.lit(a.get('defval', ''))
        if c['name'] == 'input':
            raw = s.follow(a.get('defval', ''))
            typ = ('string' if value[:2] == 's:' else ('float' if '.' in raw else 'int') if value[:2] == 'n:' else
                   'bool' if value in ('true', 'false') else 'color' if value.startswith(('#', 'color.')) else
                   'source' if value in SOURCES else '?')
        named = 'title' in a
        out.append({'line': c['line'], 'var': c['var'], 'named': named, 'args': a, 's': s, 'type': typ, 'def': value,
                    'title': bare(s.lit(a['title'])) if named else c['var'] or '',
                    'group': bare(s.lit(a.get('group', '""')))})
    return out


def limits(i, j):
    out = []
    for p, word, worse in (('minval', 'smallest', lambda x, y: y > x), ('maxval', 'largest', lambda x, y: y < x)):
        x, y = i['s'].lit(i['args'].get(p, '')), j['s'].lit(j['args'].get(p, ''))
        if y[:2] == 'n:' and x != y and (x[:2] != 'n:' or worse(float(x[2:]), float(y[2:]))):
            out.append('the %s value is now %s, a user whose value is outside goes back to the default' % (word, y[2:]))
    if 'options' in i['args'] and 'options' in j['args']:
        lists = []
        for k in (i, j):
            text = k['s'].follow(k['args']['options'])
            mask = scan(text)[1]
            lists.append([bare(k['s'].lit(text[a:b])) for a, b in pieces(mask, 1, len(text) - 1)])
        lost = [x for x in lists[0] if x not in lists[1]]
        if lost:
            out.append('option removed: %s, a user who chose it goes back to the default' % ', '.join(lost))
    return out


def compare_inputs(old, new):
    o, n = inputs_of(old), inputs_of(new)
    words = {'title': 'title', 'group': 'group', 'type': 'type', 'def': 'default'}

    def key(i):
        return i['title'], i['group'], i['type'], i['def']

    def label(i):
        return '"%s"' % i['title'] if i['title'] else 'input without a title (%s)' % (i['var'] or 'line %d' % i['line'])

    slots = {}
    for j in n:
        slots.setdefault(key(j), []).append(j)
    seen, hit, late = Counter(), set(), []
    res = {'kept': 0, 'reset': [], 'shifted': [], 'check': [], 'removed': [], 'new': []}
    new_vars = {j['var'] for j in n if j['var']}
    for i in o:
        k = key(i)
        row, pos = slots.get(k, []), seen[k]
        seen[k] += 1
        if pos >= len(row):
            late.append(i)
            continue
        j = row[pos]
        hit.add(id(j))
        if len(row) > 1 and i['var'] and j['var'] != i['var'] and i['var'] in new_vars:
            res['shifted'].append('%s, old line %d: the value of the user moves to %s. Inputs that look the same are matched by '
                                  'their order. Put the new one last or give it a title.' % (label(i), i['line'], j['var']))
            continue
        res['kept'] += 1
        for text in limits(i, j):
            res['check'].append('%s, line %d: %s.' % (label(i), j['line'], text))
    left = [j for j in n if id(j) not in hit]
    for i in late:
        j = (next((x for x in left if (x['title'], x['group']) == (i['title'], i['group'])), None)
             or next((x for x in left if x['var'] and x['var'] == i['var']), None)
             or next((x for x in left if x['title'] and x['title'] == i['title']), None))
        if not j:
            res['removed'].append(label(i))
            continue
        left.remove(j)
        diff = ['%s changed from %s to %s' % (words[p], bare(i[p]) or 'empty', bare(j[p]) or 'empty') for p in words if i[p] != j[p]]
        extra = '' if i['named'] or i['title'] == j['title'] else ' (without a title, the variable name is the title)'
        res['reset'].append('%s, line %d: %s%s' % (label(i), j['line'], ', '.join(diff), extra))
    if res['shifted']:
        old_vars = {i['var'] for i in o if i['var']}
        left = [j for j in n if j['var'] not in old_vars]
    res['new'] = [label(j) for j in left]
    return res, left


def color_moves(o, n):
    '''Every input.color whose place in the list changed, then those that only swapped places, then those that are gone.'''
    a = [(k, i) for k, i in enumerate(o, 1) if i['type'] == 'color']
    b = [(k, j) for k, j in enumerate(n, 1) if j['type'] == 'color']

    def name(i):
        return i['title'], i['group']

    if len(a) == len(b):
        both = list(zip(a, b))
        same = Counter(name(i) for _, i in a) == Counter(name(j) for _, j in b)
        swapped = [i for (_, i), (_, j) in both if name(i) != name(j)] if same else []
    else:
        both, swapped = [], []
        for k, i in a:
            hit = next((x for x in b if name(x[1]) == name(i)), None)
            if hit:
                both.append(((k, i), hit))
    kept = {name(j) for _, j in b}
    dropped = ([i for _, i in a if name(i) not in kept] or [i for _, i in a][-1:]) if len(a) > len(b) else []
    return [(j, k, m) for (k, _), (m, j) in both if k != m], swapped, dropped


def actives(s, rows):
    '''Inputs whose active reads another input: their place, and the condition with inputs written as places.'''
    places = {i['var']: k for k, i in enumerate(rows, 1) if i['var']}
    out = []
    for k, i in enumerate(rows, 1):
        state = s.live(i['args'].get('active', 'true'))
        if state is not False:
            out.append({'row': i, 'place': k, 'text': s.stamp(i['args']['active'], places), 'sure': bool(state)})
    return out


def active_changes(old, new, o, n):
    '''Added, changed, moved or removed: all four reset Style, in every kind of script.'''
    before, out = actives(old, o), []
    for y in actives(new, n):
        j = y['row']
        x = next((x for x in before if (x['row']['title'], x['row']['group']) == (j['title'], j['group'])), None)
        if x:
            before.remove(x)
            if (x['text'], x['place']) == (y['text'], y['place']):
                continue
        if not x:
            text = 'input "%s" got an active that reads another input' % j['title']
        elif x['text'] != y['text']:
            text = 'input "%s": its active changed, or the input it reads moved to another place' % j['title']
        else:
            text = 'input "%s", whose active reads another input, moved from place %d to %d' % (j['title'], x['place'], y['place'])
        out.append((text, j, False, y['sure'] or bool(x and x['sure']), 'moved' if x else 'new'))
    return out + [('input "%s" lost the active that read another input' % x['row']['title'], x['row'], True, x['sure'], 'gone')
                  for x in before]


def warning_changes(old, new, was, now):
    '''(box, text): a compiler warning that appears, goes or moves to another line or column resets Style.'''
    def lines(rows):
        return ', '.join(str(x) for x in sorted(set(rows))) or 'none'

    def differ(a, b):
        rest, alone = Counter(w[:4] for w in b), []
        for w in a:
            if rest[w[:4]]:
                rest[w[:4]] -= 1
            else:
                alone.append(w)
        return alone

    for rows, s, word in ((was, old, 'old'), (now, new, 'new')):
        if rows and rows[-1] > len(s.lines):
            raise ValueError('--%s-warnings names line %d, but the %s script has %d lines' % (word, rows[-1], word, len(s.lines)))
    shift, out, fresh = new.rows - old.rows, [], set()
    (sa, la), (sb, lb) = ([[w for w in s.warnings() if w[5] == sure] for sure in (True, False)] for s in (old, new))
    gone, came = differ(sa, sb), differ(sb, sa)
    if gone or came:
        word = 'added' if not gone else 'removed' if not came else 'moved to another line or column'
        out.append(('resets', 'compiler warning %s (%s): old line %s, new line %s' % (
            word, ', '.join(sorted({w[3] for w in gone + came})), lines(w[0] for w in gone), lines(w[0] for w in came))))
    elif was is not None and now is not None and was != now:
        out.append(('resets', 'compiler warning added, removed or moved: underlined lines %s in the old version, %s in the new one' % (
            lines(was), lines(now))))
    if was is not None:
        place = {}
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old.lines, new.lines, autojunk=False).get_opcodes():
            for k in range(i1, i2):
                place[k + 1] = ('?' if tag == 'replace' and i2 - i1 != j2 - j1 else tag, j1 + k - i1 + 1)
            if tag != 'equal':
                fresh.update(range(j1 + 1, j2 + 1))
        for x in sorted(set(was) - {w[0] for w in sa}):
            tag, y = place.get(x, ('?', 0))
            if tag == 'delete' or tag != '?' and y != x:
                if now is None:
                    out.append(('resets', 'the compiler warning of old line %d %s' % (
                        x, 'is gone' if tag == 'delete' else 'moved to line %d' % y)))
            elif tag != 'equal':
                same = tag == 'replace' and len(old.lines[x - 1]) == len(new.lines[y - 1])
                out.append(('notes' if same else 'unsure', 'line %d has a compiler warning and was changed: Style is reset unless the '
                            'warning stays in the same columns' % x))
    if now is None:
        gone, came = (differ(la, lb) if was is None else []), differ(lb, la)
        came = [w for w in came if was is None or w[0] in fresh]
        spots = ['old line %d' % w[0] for w in gone] + ['new line %d (%s)' % (w[0], w[4]) for w in came]
        if spots:
            out.append(('ask', 'Does the editor underline a line in orange? Possible places: %s%s. Style is reset when a warning appears, '
                               'disappears or moves. For a definite answer add the underlined lines, for example '
                               '--old-warnings 26 --new-warnings 27, or none.' % (
                                   '; '.join(spots[:5]), ' and %d more' % (len(spots) - 5) if len(spots) > 5 else '')))
    if shift and was is None and not out:
        out.append(('notes', 'The number of lines changed (%+d). No compiler warning seems to move, but this tool does not know every '
                             'warning. If the editor underlines a line in orange below your change, Style is reset.' % shift))
    return out


def compare(old_text, new_text, old_warnings=None, new_warnings=None):
    '''Compare two scripts. The two lists hold the lines that the editor underlines in orange, None means unknown.'''
    old, new = Script(old_text), Script(new_text)
    errors = ['old script: ' + x for x in old.errors] + ['new script: ' + x for x in new.errors]
    if errors:
        raise ValueError('; '.join(errors))
    resets, unsure, ask, notes, advice = [], [], [], [], []

    def put(box, text, line=None, was=False):
        box.append('%sline %d: %s' % ('old ' if was else '', line, text) if line else text)

    def advise(text):
        if text not in advice:
            advice.append(text)

    if old.version != new.version:
        put(unsure, 'the Pine version changed from %s to %s (not measured)' % (old.version or 1, new.version or 1))
    elif new.version != '6':
        put(notes, 'The rules were measured on Pine Script v6.')
    if new.of('strategy'):
        put(notes, 'The rules were measured on indicators, not on strategies.')

    both, gone, fresh, moved = pair(old, new, PLOTS)
    for c in fresh:
        put(resets, 'new %s %s' % (c['name'], new.title(c)), c['line'])
    for c in gone:
        put(resets, '%s %s is gone' % (c['name'], old.title(c)), c['line'], True)
    if moved:
        put(resets, 'the order of the plots changed')
    for a, b in both:
        for p, x, y in values(a, b):
            if p in DATA:
                continue
            name = '%s %s' % (b['name'], new.title(b))
            shown = '%s: %s changed from %s to %s' % (name, p, old.follow(x) or 'none', new.follow(y) or 'none')
            if p in COLORS:
                r = color_change(old, x, new, y)
                if r == 'reset':
                    put(resets, shown, b['line'])
                elif r == 'runtime':
                    put(notes, '%s: a color picked while the script runs changed, that does not reset Style' % name, b['line'])
                elif r == '?':
                    put(unsure, shown + ' (the file does not show where the color comes from)', b['line'])
            elif old.lit(x) != new.lit(y):
                if p in ('linewidth', 'display', 'style'):
                    put(resets, shown, b['line'])
                else:
                    put(unsure, shown + NOT_MEASURED, b['line'])

    both, gone, fresh, moved = pair(old, new, 'hline')
    for c in fresh:
        put(resets, 'new hline %s' % new.title(c), c['line'])
    for c in gone:
        put(resets, 'hline %s is gone' % old.title(c), c['line'], True)
    for a, b in both:
        for p, x, y in values(a, b):
            if old.lit(x) != new.lit(y):
                shown = 'hline %s: %s changed from %s to %s' % (new.title(b), p, old.follow(x) or 'none', new.follow(y) or 'none')
                if p in ('price', 'linestyle', 'color'):
                    put(resets, shown, b['line'])
                else:
                    put(unsure, shown + NOT_MEASURED, b['line'])

    for name in PAINT:
        o, n = old.of(name), new.of(name)
        ko, kn = ([flat(str(sorted(c['args'].items()))) for c in rows] for rows in (o, n))
        if len(n) > len(o):
            put(resets, 'new %s()' % name, next((c for c, k in zip(n, kn) if k not in ko), n[-1])['line'])
        elif len(n) < len(o) and name == 'bgcolor':
            put(resets, 'a bgcolor() is gone')
        elif ko != kn:
            put(unsure, '%s() %s' % (name, 'is gone' if len(n) < len(o) else 'changed') + NOT_MEASURED)

    o, n = old.of('alertcondition'), new.of('alertcondition')
    if len(o) == len(n):
        for a, b in zip(o, n):
            for p in ('title', 'message'):
                if old.lit(a['args'].get(p, '')) != new.lit(b['args'].get(p, '')):
                    put(resets, 'the %s of an alertcondition() changed' % p, b['line'])
    elif len(n) > len(o):
        put(resets, 'new alertcondition()', n[-1]['line'])
    else:
        put(resets, 'an alertcondition() is gone')
    o, n = old.of('alert'), new.of('alert')
    if n and not o:
        put(resets, 'the first alert() of the script', n[0]['line'])
    elif o and not n:
        put(resets, 'the last alert() of the script is gone')

    for t, (call, _) in TYPES.items():
        o, n = old.of(call), new.of(call)
        if n and not o:
            put(resets, 'the first %s of the script' % t, n[0]['line'])
        elif o and not n:
            tried = t in ('label', 'line', 'table', 'box')
            put(resets if tried else unsure, 'the last %s of the script is gone%s' % (t, '' if tried else NOT_MEASURED))

    (ra, wa), (rb, wb) = old.runtime(), new.runtime()
    chart = 'chart.' in wa and 'chart.' in wb
    ca, cb = old.colors(), new.colors()
    plus, minus = [c for c in cb if c not in ca], [c for c in ca if c not in cb]
    listed = '; '.join(filter(None, ['new color: ' + ', '.join(plus) if plus else '',
                                     'color no longer in the code: ' + ', '.join(minus) if minus else '']))
    if ra and rb:
        if listed:
            put(notes, listed + '. The script picks a color while it runs, so this does not reset Style.')
    elif rb and not ra:
        put(resets, 'the first color that is picked while the script runs: ' + wb)
    elif ra and not rb:
        put(unsure, 'the script no longer picks a color while it runs (not measured)')
    elif listed and ra is False and rb is False:
        # A default color was measured for table cells only.
        guess = all(c.startswith('the default') and 'table cell' not in c for c in plus + minus)
        put(unsure if guess else resets, listed + (' (measured only for table cells)' if guess else ''))
    elif listed:
        put(unsure, listed + ' (the file does not show whether the value inside color.new() is constant)')

    o, n = old.of(HEAD), new.of(HEAD)
    for p in sorted(set(o[0]['args']) | set(n[0]['args'])):
        x, y = (s[0]['args'].get(p, HEAD_RESETS.get(p, '')) for s in (o, n))
        # dynamic_requests kept Style in a script without requests. With requests it was not tried.
        quiet = p in QUIET_HEAD or p == 'dynamic_requests' and 'request.' not in old.mask + new.mask
        if old.lit(x) == new.lit(y) or quiet:
            continue
        put(resets if p in HEAD_RESETS else unsure, '%s(): %s changed from %s to %s%s' % (
            n[0]['name'], p, x or 'none', y or 'none', '' if p in HEAD_RESETS else NOT_MEASURED), n[0]['line'])
        if p == 'overlay':
            put(notes, 'After overlay changes, a copy that is already on a chart stays where it is. Only a newly added one uses the other pane.')

    inputs, fresh = compare_inputs(old, new)
    for j in fresh:
        if j['type'] == 'color':
            put(unsure if rb else resets, 'new color input "%s"%s' % (
                j['title'], ' (not measured in a script that picks a color while it runs)' if rb else ''), j['line'])

    o, n = inputs_of(old), inputs_of(new)
    moves, swapped, dropped = color_moves(o, n)
    for j, was, now in moves:
        text = 'color input "%s" moved from place %d to %d in the list of inputs' % (j['title'], was, now)
        if ra and rb and chart:
            put(notes, text + '. The script picks a color by the chart background, so this does not reset Style.', j['line'])
        elif ra is not False or rb is not False:
            put(unsure, text + ' (measured only with constant colors and with chart.bg_color)', j['line'])
        else:
            put(resets, text, j['line'])
            advise('Put the new input at the very end of the list. Instead of deleting an old input, keep it with active = false '
                   'or put the new one in its place.')
    for rows, word in ((swapped, 'color inputs swapped places: '), (dropped, 'color input is gone: ')):
        if not rows or ra and rb:
            continue
        text = word + ', '.join('"%s"' % i['title'] for i in rows)
        if not any(old.used(i['var']) for i in rows):
            if rows is swapped:
                put(notes, text + '. The code does not use them, so this does not reset Style.')
            else:
                put(unsure, text + ' (the code did not use it, not measured)')
        elif ra is False and rb is False:
            put(resets, text)
        else:
            put(unsure, text + ' (measured only in scripts with constant colors)')
    for text, row, was, sure, how in active_changes(old, new, o, n):
        put(resets if sure else unsure, text + ('' if sure else ' (the file does not show whether that name is an input)'), row['line'], was)
        if how == 'new':
            advise('active = false is safe. An active that reads another input is not, so explain the dependency in the tooltip instead.')
        elif how == 'moved':
            advise('Put new inputs at the very end of the list. An input whose active reads another input, and the input it reads, '
                   'have to keep their places.')

    for box, text in warning_changes(old, new, old_warnings, new_warnings):
        put({'resets': resets, 'unsure': unsure, 'ask': ask, 'notes': notes}[box], text)
        if box != 'notes':
            advise('Style is kept when the underlined line stays where it was: add new lines below it, or delete the same number of '
                   'comment or blank lines above it.')
    marked = sorted({w[0] for w in new.warnings() if w[5]})
    if resets and marked:
        advise('This version resets Style anyway, so fix the compiler warnings now (line %s). Then a later version can add lines '
               'without a reset.' % ', '.join(map(str, marked)))

    if rb and new.of(PLOTS):
        pickers = 'the plots have none (%s)%s' % (wb, ', they disappear with this update' if ra is False else '')
    else:
        pickers = 'not affected' if rb is False else 'cannot tell from the file' if rb is None else 'there are no plots'
    release = []
    if resets:
        release.append('This update resets your choices in the Style and Visibility tabs of the settings once. If you changed colors '
                       'or line width, hid anything or limited the timeframes there, please set it again.')
    if inputs['reset']:
        release.append('These settings return to their defaults: %s.' % ', '.join(x.split(', line')[0] for x in inputs['reset']))
    return {'style': 'RESET' if resets else 'UNSURE' if unsure or ask else 'KEPT', 'resets': resets, 'not_measured': unsure,
            'questions': ask, 'notes': notes, 'inputs': inputs, 'color_pickers': pickers, 'advice': advice,
            'release_note': ' '.join(release)}


def report(r):
    i, out = r['inputs'], []

    def add(head, rows):
        out.append(head)
        out.extend(textwrap.fill(x, 100, initial_indent='  ', subsequent_indent='    ') for x in rows)

    add('Style and Visibility: ' + r['style'], r['resets'])
    for head, rows in (('Also check:' if r['resets'] else 'Not sure:', r['not_measured'] + r['questions']), ('Notes:', r['notes'])):
        if rows:
            add(head, rows)
    add('Inputs: %d kept, %d back to default, %d removed, %d new' % (
        i['kept'], len(i['reset']), len(i['removed']), len(i['new'])), i['reset'] + i['shifted'] + i['check'])
    add('Color pickers: ' + r['color_pickers'], [])
    if r['advice']:
        add('Advice:', r['advice'])
    if r['release_note']:
        add('For your release notes:', [r['release_note']])
    return '\n'.join(out)


def warning_lines(text):
    if text.strip().lower() in ('', 'none', '0'):
        return []
    try:
        return sorted({int(x) for x in text.split(',')})
    except ValueError:
        raise argparse.ArgumentTypeError('write line numbers such as 26,31, or none')


def main(argv=None):
    p = argparse.ArgumentParser(prog='pine_update_check', description='Will this update reset the settings of your users on TradingView?')
    p.add_argument('old', help='the version your users have now')
    p.add_argument('new', help='the version you want to publish')
    p.add_argument('--old-warnings', type=warning_lines, metavar='LINES',
                   help='lines that the editor underlines in orange in the old version, such as 26,31, or none')
    p.add_argument('--new-warnings', type=warning_lines, metavar='LINES', help='the same for the new version')
    p.add_argument('--json', action='store_true', help='print the result as JSON')
    a = p.parse_args(argv)
    try:
        texts = []
        for path in (a.old, a.new):
            with open(path, encoding='utf-8-sig') as f:
                texts.append(f.read())
        r = compare(*texts, old_warnings=a.old_warnings, new_warnings=a.new_warnings)
    except (OSError, ValueError) as e:
        p.exit(2, 'pine_update_check: %s\n' % e)
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    print(json.dumps(r, ensure_ascii=False, indent=1) if a.json else report(r))
    return {'KEPT': 0, 'RESET': 1}.get(r['style'], 3)


if __name__ == '__main__':
    sys.exit(main())
