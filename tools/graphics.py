"""Redraw the Japanese lettering in the graphics.

Everything is described by the files in gfx/.  Sprites are addressed through the
game's own screen-loading tables and metasprites, so a label can be drawn on a
plain canvas and is then cut back into the tiles it came from.
"""
import os
import re
import struct

import numpy as np

GFX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gfx')
LANG = ['en']
OBJ_W = ((8, 16, 32, 64), (16, 32, 32, 64), (8, 8, 16, 32))
OBJ_H = ((8, 16, 32, 64), (8, 8, 16, 32), (16, 32, 32, 64))


def data(name):
    """A file of gfx/, or its replacement for the current language (gfx/es/)."""
    local = os.path.join(GFX, LANG[0], name)
    return local if os.path.exists(local) else os.path.join(GFX, name)


# ---------------------------------------------------------------- lettering

class DisplayFont:
    """Lettering drawn as text in one of the font files."""

    def __init__(self, path):
        self.glyphs = {}
        block, rows = None, []
        for line in list(open(path, encoding='utf-8')) + ['= @0']:
            line = line.rstrip('\n')
            if line.startswith('= ') and '@' in line:
                for i, ch in enumerate(block or ()):
                    self.glyphs[ch] = np.array([[c == '#' for c in r[i]] for r in rows])
                block, rows = line.split(' ')[1:-1], []
            elif line.startswith('# ') or not line:
                continue
            else:
                rows.append(line.split(' '))

    def render(self, text, gap=1, space=5):
        """Set a text; "~" moves the next letter one pixel closer."""
        pen = {' ': space, '~': -1}
        return _compose([pen[c] if c in pen else self.glyphs[c] for c in text], gap, 12)


class PlainFont:
    """The dialogue font, optionally emboldened."""

    def __init__(self, font):
        self.font = font

    def render(self, text, gap=1, bold=False, space=3, top=1, rows=12):
        out = []
        for c in text:
            if c == ' ':
                out.append(space)
                continue
            cols = []
            for code in self.font.codes[c]:
                r = struct.unpack('<16I', self.font.glyphs[code])
                w = self.font.widths[code]
                cols.append(np.array([[(v >> 4 * x & 15) > 0 if x < 8 else False
                                       for x in range(w)] for v in r]))
            g = np.concatenate(cols, 1)[:, :-1]
            if bold:
                g = np.pad(g, ((0, 0), (0, 1)))
                g[:, 1:] |= g[:, :-1].copy()
            out.append(g[top:top + rows])
        return _compose(out, gap, rows)


def _compose(glyphs, gap, height):
    """Put glyphs side by side; numbers move the pen."""
    x, placed = 0, []
    for g in glyphs:
        if isinstance(g, int):
            x += g
            continue
        placed.append((x, g))
        x += g.shape[1] + gap
    w = max(p + g.shape[1] for p, g in placed)
    out = np.zeros((height, w), bool)
    for p, g in placed:
        out[:g.shape[0], p:p + g.shape[1]] |= g
    return out


def shift(m, dx, dy):
    out = np.zeros_like(m)
    h, w = m.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = \
        m[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


def grow(m, diagonal=True):
    out = m.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if diagonal or not (dx and dy):
                out |= shift(m, dx, dy)
    return out


def place(shape, mask, x, y):
    """Put a small mask on an empty one of the given shape."""
    out = np.zeros(shape, bool)
    h, w = mask.shape
    assert x >= 0 and x + w <= shape[1], 'text is %d px too wide' % (x + w - shape[1] if x >= 0 else -2 * x)
    ys = [r for r in range(h) if 0 <= y + r < shape[0]]
    assert not mask[[r for r in range(h) if r not in ys]].any(), 'text is too tall'
    out[y + ys[0]:y + ys[-1] + 1, x:x + w] = mask[ys[0]:ys[-1] + 1]
    return out


# ------------------------------------------------------------ sprite access

class Screen:
    """What one of the game's loading tables puts in video memory."""

    def __init__(self, rom, table):
        self.rom, self.origin, self.maps = rom, {}, []
        while True:
            src, kind, dst, size = struct.unpack_from('<4I', rom.data, table)
            if not (0x08300000 <= src < 0x08800000 and dst >> 24 in (5, 6)):
                break
            if dst >> 24 == 6:
                src -= 0x08000000
                if kind == 1:
                    self.maps.append(src)
                else:
                    for i in range(0, size, 32):
                        self.origin[(dst & 0x1ffff) + i] = src + i
            table += 16

    def tile(self, vram, data=None):
        return get_tile(data or self.rom.data, self.origin[vram])


def get_tile(data, at):
    b = np.frombuffer(bytes(data[at:at + 32]), np.uint8)
    return np.stack([b & 15, b >> 4], -1).reshape(8, 8)


def flip(t, horizontal, vertical):
    if horizontal:
        t = t[:, ::-1]
    return t[::-1] if vertical else t


def put_tile(rom, at, t):
    t = np.asarray(t, np.uint8).reshape(32, 2)
    rom.write(at, bytes(t[:, 0] | t[:, 1] << 4))


class Sprite:
    """A metasprite as an editable canvas of colour indices."""

    def __init__(self, screen, at):
        self.screen, rom = screen, screen.rom
        n, zero, p = struct.unpack_from('<HHI', rom.data, at)
        assert zero == 0 and 0 < n < 64, hex(at)
        objs = []
        for i in range(n):
            a, b, c, x, y = struct.unpack_from('<3H2h', rom.data, p - 0x08000000 + 12 * i)
            objs.append((x, y, OBJ_W[a >> 14][b >> 14], OBJ_H[a >> 14][b >> 14], c & 1023,
                         b >> 12 & 1, b >> 13 & 1))
        x0, y0 = min(o[0] for o in objs), min(o[1] for o in objs)
        self.tiles = []     # x, y, video memory address, horizontal and vertical flip
        for x, y, w, h, t, hf, vf in objs:
            for ty in range(h // 8):
                for tx in range(w // 8):
                    px = w - 8 - tx * 8 if hf else tx * 8
                    py = h - 8 - ty * 8 if vf else ty * 8
                    self.tiles.append((x - x0 + px, y - y0 + py,
                                       0x10000 + 32 * (t + ty * (w // 8) + tx), hf, vf))
        self.shape = (max(t[1] for t in self.tiles) + 8, max(t[0] for t in self.tiles) + 8)

    def read(self, data=None):
        im = np.zeros(self.shape, np.uint8)
        for x, y, v, hf, vf in reversed(self.tiles):
            t = flip(self.screen.tile(v, data), hf, vf)
            r = im[y:y + 8, x:x + 8]
            r[t > 0] = t[t > 0]
        return im

    def write(self, im):
        for x, y, v, hf, vf in self.tiles:
            if y >= im.shape[0]:
                continue
            put_tile(self.screen.rom, self.screen.origin[v], flip(im[y:y + 8, x:x + 8], hf, vf))


class Raw:
    """A plain run of tiles, `width` tiles per row."""

    def __init__(self, rom, at, width, height):
        self.rom, self.at, self.w, self.h = rom, at, width, height

    def cells(self):
        for i in range(self.w * self.h):
            yield self.at + 32 * i, slice(i // self.w * 8, i // self.w * 8 + 8), slice(i % self.w * 8, i % self.w * 8 + 8)

    def read(self, data=None):
        im = np.zeros((self.h * 8, self.w * 8), np.uint8)
        for at, y, x in self.cells():
            im[y, x] = get_tile(data or self.rom.data, at)
        return im

    def write(self, im):
        for at, y, x in self.cells():
            put_tile(self.rom, at, im[y, x])


class Sheet(Raw):
    """Part of a sheet with 32 tiles per row.

    `col,row,width,height`; "/" stacks several pieces, "+" puts them side by side.
    """

    def __init__(self, rom, at, spec):
        self.rom, self.at, self.places = rom, at, []
        x = y = 0
        for piece in re.findall(r'[/+]?[^/+]+', spec):
            col, row, w, h = map(int, piece.lstrip('/+').split(','))
            if piece[0] == '/':
                x, y = 0, self.h
            elif piece[0] == '+':
                x, y = self.w, 0
            self.places += [(at + 32 * (32 * (row + j) + col + i), x + i, y + j)
                            for j in range(h) for i in range(w)]
            self.w, self.h = x + w, y + h

    def cells(self):
        for at, x, y in self.places:
            yield at, slice(y * 8, y * 8 + 8), slice(x * 8, x * 8 + 8)


# ------------------------------------------------------------------- styles

PILLS = {   # colour of the plain middle part of each kind of button, by row
    'pill': 'eedd4bbbbbbbddee',
    'small': 'eddd4bbbbbbbbdde',
    'file': 'edd4bbbbbbbbbdde',
    'pink': 'e99288888888899e',
}


class Styles:
    def __init__(self, big, medium, narrow, plain, caps):
        self.big, self.medium, self.narrow = big, medium, narrow
        self.plain, self.caps = plain, caps

    def lettering(self, text, room, size=None):
        """Largest lettering that fits: big, medium, narrow, plain."""
        options = [('big', lambda: self.big.render(text, 2)),
                   ('big1', lambda: self.big.render(text, space=4)),
                   ('medium', lambda: self.medium.render(text, 2)),
                   ('medium1', lambda: self.medium.render(text, space=4)),
                   ('narrow', lambda: self.narrow.render(text, space=4)),
                   ('narrow1', lambda: self.narrow.render(text, space=3)),
                   ('plain', lambda: self.plain.render(text, 2, space=4)),
                   ('plain1', lambda: self.plain.render(text))]
        names = [n for n, _ in options]
        for n, f in options[names.index(size) if size else 0:]:
            m = f()
            if m.shape[1] <= room:
                return n, m
        raise ValueError('%r does not fit in %d px (needs %d)' % (text, room, m.shape[1]))

    def layout(self, text, room, size=None):
        """Lettering for `text`, which may place words with <x>: [(x, mask)]."""
        parts = re.split(r'<(\d+)>', text)
        if len(parts) == 1:
            name, m = self.lettering(text, room, size)
            return name, [(None, m)]
        out = []
        for x, t in zip(parts[1::2], parts[2::2]):
            name, m = self.lettering(t, room, size or 'big')
            out.append((int(x), m))
        return name, out

    def button(self, im, text, kind='pill', size=None, fixed=0, end=None, left=None,
               right=None, open=0, margin=None):
        """White or purple lettering on a rounded button.

        The button is cut to the length of its text unless `fixed`.  With `end`
        the text is placed that far from the right edge, and the button loses
        its left part instead; `left` and `right` set its bounds.  `open` leaves the
        right side open for a number.  Returns the canvas and the left cut.
        """
        old, rows = im.copy(), [int(c, 16) for c in PILLS[kind]]
        cols = np.where((old > 0).any(0))[0]
        x0, x1 = cols[0], cols[-1] + 1
        edge, margin = 5, margin or (8 if kind == 'pill' else 6)
        name, parts = self.layout(text, x1 - x0 - margin * (1 if open else 2), size)
        w = parts[0][1].shape[1]
        if parts[0][0] is None:
            x = x0 + margin
            if fixed and not open:
                x = x0 + (x1 - x0 - w + 1) // 2
            elif end:
                x = x1 - end - w
                left = x - margin if left is None else left
            parts = [(x, parts[0][1])]
        right = right or x1 if fixed or end else min(x1, parts[-1][0] + parts[-1][1].shape[1] + margin)
        if left:
            x0 = left
        im[:] = 0
        letters = (3, 15, 10, 12) if kind != 'pink' else (3, 15, 11)
        for y in range(16):
            im[y, x0:right] = rows[y]
            a = old[y, cols[0]:cols[0] + edge]
            b = old[y, x1 - edge:x1]
            im[y, x0:x0 + edge] = np.where(np.isin(a, letters), rows[y], a)
            if not open:
                im[y, right - edge:right] = np.where(np.isin(b, letters), rows[y], b)
        top = 3 if name.startswith('plain') else 2
        m = np.zeros(im.shape, bool)
        for x, part in parts:
            m |= place(im.shape, part, x, top)
        left_edge, right_edge = shift(m, -1, 0) & ~m, shift(m, 1, 0) & ~m
        slits = left_edge & right_edge      # shading would close them
        left_edge, right_edge = left_edge & ~slits, right_edge & ~slits
        under = shift(m, 0, 1) & ~m
        if kind == 'pink':
            body = m | left_edge
            im[grow(body) & ~body] = 11
        else:
            body = m | left_edge | right_edge | under
            im[shift(body, 0, -1) & ~body & np.isin(im, [13, 4])] = 4
            im[shift(body, -1, 0) & ~body & (im == 13)] = 11
            im[right_edge | under] = 10
        im[left_edge] = 3
        im[m] = 15
        return im, x0 - cols[0]

    def special_story(self, im, text):
        """Two joined buttons; only the upper one is lettered here."""
        return self.button(im[:16].copy(), text, fixed=1)[0]


    def outlined(self, im, text, fill=6, outline=1, size='narrow', align='center', top=2):
        """Lettering with a one pixel outline on a transparent background."""
        im[:] = 0
        name, m = self.lettering(text, im.shape[1], size)
        room = im.shape[1] - m.shape[1]
        m = place(im.shape, m, room // 2 if align == 'center' else min(1, room), top)
        im[grow(m)] = outline
        im[m] = fill
        return im

    def clean(self, im, text):
        """Remove the rest of an old letter from the corner of a button."""
        im[np.isin(im, [3, 10, 12, 15])] = 11
        return im

    def tiny(self, im, text):
        """Outlined small capitals that fill one row of tiles."""
        m = self.caps.render(text, 0)
        m = place(im.shape, m, (im.shape[1] - m.shape[1]) // 2, 1)
        im[:] = grow(m)
        im[m] = 7
        im[5:][m[5:]] = 6
        return im

    PLATE = ('.......444 .....44444 ...4444333 ..44433333 .4443333a2 .44333a222 44433a2222 44333a2222 '
             '4433a22222 4433a22222 4433a22222 4433a22222 4433a22222 4433a22222 4433a22222 4433a22222 '
             '44333a2222 44433a2222 .44333a222 .4443333a2 ..44433333 ...4444333 .....44444 .......444').split()

    def plate(self, im, text, sparkle=0, paw=0, size=None):
        """Name plate; the colours of the name come from the old lettering."""
        old, h, w = im.copy(), 24, 48

        def colour(rows):
            v = old[rows, 6:40]
            v = v[~np.isin(v, [0, 2, 3, 4, 10])]
            return np.bincount(v).argmax()
        for y, row in enumerate(self.PLATE):
            left = [0 if c == '.' else int(c, 16) for c in row]
            right = [2 if v == 10 else v for v in left[::-1]]
            im[y] = left + [left[-1] if y not in (4, 19) else 10] * (w - 20) + right
        lines = text.split('/')
        if len(lines) == 1:
            m = self.lettering(text, 39, size)[1]
            jobs = [(m, 7, colour(slice(5, 19)))]
        else:
            jobs = [(self.caps.render(l, 1, space=3), y, colour(r))
                    for l, y, r in zip(lines, (5, 12), (slice(5, 9), slice(15, 19)))]
        for m, y, c in jobs:
            m = place(im.shape, m, (w - m.shape[1]) // 2, y)
            shade = (shift(m, 1, 0) | shift(m, 0, 1)) & ~m & (im == 2)
            im[shade] = 10
            im[m] = c
        if sparkle:
            for y, x in ((7, 3), (17, 5), (5, 44), (16, 43)):
                im[y - 2:y + 3, x] = im[y, x - 2:x + 3] = 5
                im[y - 1:y + 2, x] = im[y, x - 1:x + 2] = 7
                im[y, x] = 15
        if paw:
            v = old[:6, 33:]
            im[:6, 33:][np.isin(v, [5, 8, 10])] = v[np.isin(v, [5, 8, 10])]
        return im

    def gradient(self, im, m, ramp='aaaaabbccd', shadow=14, top=0):
        """Blue to yellow lettering of the green key hints."""
        im[shift(m, 1, 1) | shift(m, 1, 0)] = shadow
        ys = np.where(m)[0].min() if m.any() else 0
        for y in range(m.shape[0]):
            k = min(max(y - (top or ys), 0), len(ramp) - 1)
            im[y][m[y]] = int(ramp[k], 16)

    def balloon(self, im, text):
        """Green speech bubble with a key hint (one or two lines)."""
        letters = im >= 10
        im[letters] = 8
        im[:12] = 0
        im[12][letters[12]] = 7
        im[29][letters[29]] = 9
        im[30:] = 0
        lines = text.split('/')
        for n, l in enumerate(lines):
            m = self.lettering(l, 56)[1]
            y = 15 if len(lines) == 1 else (8, 19)[n]
            x = (64 - m.shape[1]) // 2 if len(lines) == 1 else (5, 59 - m.shape[1])[n]
            self.gradient(im, place(im.shape, m, x, y), 'aaaabbccdd')
        return im

    def r_button(self, im, text):
        """Corner tab that explains what the R Button does."""
        lower = ['.3322'] * 4 + ['.33322', '..3322', '..33222', '...3322', '...33222', '....33222',
                 '.....333222222222', '......33332222222', '.......333333222222', '.........33333333',
                 '............3333', '']
        rows = {16 + i: r for i, r in enumerate(lower)}
        im[:] = 0
        for y in range(1, 31):
            r = rows[y if y >= 16 else 32 - y]
            fill = 1 if 6 < y < 26 else 2 if 3 < y < 29 else 3
            im[y] = ([0 if c == '.' else int(c) for c in r] + [fill] * 32)[:32]
        for t, y, c, size in zip(text.split('/'), (3, 15), (5, 4), ('plain', 'big')):
            m = self.lettering(t, 30, size)[1]
            m = place(im.shape, m, 31 - m.shape[1], y)
            im[grow(m)] = 1
            im[shift(m, 1, 1)] = 6
            im[m] = c
        return im

    def trade_bar(self, im, text):
        """`text` replaces the first word; the arrow and START move along."""
        rest = im[:, 43:93].copy()
        inner = im[2:14, 6:122]
        inner[inner >= 10] = 8
        inner[np.isin(inner, [1])] = 8
        m = self.lettering(text, 48, 'big1')[1]
        im[2:14, 6:122] = 8
        im[2:14, 62:112] = rest[2:14]
        self.gradient(im, place(im.shape, m, 16, 3), 'aaabbccdd')
        return im


    def ribbon(self, im, text, ink=8, soft=7, paper=6):
        """Flat heading on a paper ribbon, between its two stars.

        <n> in front of the text gives the column where it has to end.
        """
        h, w = 11, im.shape[1]
        inside = im[3:3 + h]
        # the ribbon ends in a notch: one line of ink and up to 3 soft pixels
        line = np.where(im[1] == ink)[0]
        first, last = line[0], line[-1]
        ends = np.zeros((h, w), bool)
        for row, end in zip(inside, ends):
            for x, step in ((first, 1), (last, -1)):
                near = np.where(row[x:x + 12] == ink)[0] if step > 0 else \
                    np.where(row[x:max(x - 12, 0):-1] == ink)[0]
                if not len(near):
                    continue
                x += step * near[0]
                stop = x + step
                while row[stop] == soft and abs(stop - x) < 4:
                    stop += step
                end[min(x, stop + 1):max(x + 1, stop)] = True
                end[first:x] |= step > 0        # what shows through the notch
                end[x:last + 1] |= step < 0
        # clear every other shape with ink in it
        todo = (inside != paper) & ~ends
        todo[:, :first] = todo[:, last + 1:] = False
        kept = ends.any(0)
        kept[:first] = kept[last + 1:] = True
        for start in zip(*np.where(todo)):
            if not todo[start]:
                continue
            todo[start] = False
            shape, stack = [], [start]
            while stack:
                y, x = stack.pop()
                shape.append((y, x))
                for v in range(max(y - 1, 0), min(y + 2, h)):
                    for u in range(max(x - 1, 0), min(x + 2, w)):
                        if todo[v, u]:
                            todo[v, u] = False
                            stack.append((v, u))
            ys, xs = np.array(shape).T
            if len(shape) > 25 and not (inside[ys, xs] == ink).any():
                kept[xs] = True
            else:
                inside[ys, xs] = paper
        gaps = np.split(np.where(~kept)[0], np.where(np.diff(np.where(~kept)[0]) > 1)[0] + 1)
        gap = max(gaps, key=len)
        lo, hi = gap[0] + 1, gap[-1]
        im[2, lo:hi] = im[14, lo:hi] = soft
        for y in (1, 15):       # the old letters cut into the border
            if (im[y, lo:hi] == ink).mean() > .5:
                im[y, lo:hi] = ink
        end = re.match(r'<(\d+)>', text)
        text = re.sub(r'<\d+>', '', text)
        m = self.big.render(text, 2, space=6)
        heavy = m.shape[1] < hi - lo - 2
        if not heavy:
            m = self.lettering(text, hi - lo)[1]
        x = int(end[1]) - m.shape[1] if end else (lo + hi - m.shape[1]) // 2
        # line the last word up with the tile grid so that headings share tiles
        if heavy and ' ' in text:
            last = (x + m.shape[1] - self.big.render(text.split(' ')[-1], 2).shape[1]) % 8
            for step in (-last, 8 - last) if last < 4 else (8 - last, -last):
                if lo < x + step and x + step + m.shape[1] + 1 < hi:
                    x += step
                    break
        m = place(im.shape, m, x, 3)
        near = sum(shift(m, *d).astype(int) for d in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        im[(near >= 2) & ~m & (im == paper)] = soft
        im[m] = ink
        return im

    def ribbon2(self, im, text):
        return self.ribbon(im, text, 3, 2, 1)

    museum = ribbon2

    def keybar(self, im, text):
        """Green bar: <action> -> SELECT, <action> -> START."""
        select, start = im[11:22, 39:94].copy(), im[11:22, 184:235].copy()
        for y in range(8, 24):
            im[y, 5:235] = 7 if y == 8 else 9 if y == 23 else 8
        for t, x, key, at in zip(text.split('/'), (8, 146), (select, start), (54, 181)):
            m = self.lettering(t, min(44, at - x))[1]
            self.gradient(im, place(im.shape, m, x, 11), 'aaaaabbccd')
            im[11:22, at:at + key.shape[1]] = key
        im[9:22, 0:8] = np.where(im[9:22, 0:8] >= 10, 8, im[9:22, 0:8])
        im[9:22, 232:] = np.where(im[9:22, 232:] >= 10, 8, im[9:22, 232:])
        return im

    def panel(self, im, text):
        """Outlined captions of the battle panel: <next orbs>/<attack orbs>."""
        # the checked paper repeats every 16 lines; rows 6 and up use the next
        # palette, where its colours are numbered one lower
        clean = im[48:64].copy()
        clean[0] = im[64]
        down = np.arange(16)
        down[5:7] = 6, 7
        for y in (*range(3, 12), *range(40, 48)):
            im[y, 8:40] = down[clean[y % 16, 8:40]]
        im[48, 8:40] = clean[0, 8:40]
        for t, y, edge in zip(text.split('/'), (4, 41), (5, 1)):
            m = self.caps.render(t, 1)
            m = place(im.shape, m, (48 - m.shape[1]) // 2, y)
            im[grow(m)] = edge
            im[m] = 15
        return im

    def score(self, im, text):
        """Purple framed box; a leading > sets the text at the right end."""
        cols = np.where(im[8] > 0)[0]
        x0, x1 = cols[0], cols[-1] + 1
        for y, c in enumerate('ee99abbbbbbb99ee'):
            im[y, x0 + 7:x1 - 7] = int(c, 16)
        m = self.lettering(text.lstrip('>'), 60)[1]
        x = x1 - 9 - m.shape[1] if text[0] == '>' else (x0 + x1 - m.shape[1]) // 2
        im[place(im.shape, m, x, 3)] = 14
        return im


# ------------------------------------------------------------------- driver

def parse(path):
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.split('#')[0].strip()
        if line:
            target, style, *rest = line.split(' ', 2)
            style, _, opts = style.partition(':')
            opts = dict(o.split('=') for o in opts.split(',')) if opts else {}
            yield n, target, style, {k: int(v) if v.isdigit() else v for k, v in opts.items()}, \
                rest[0] if rest else ''


def edit_metasprites(rom):
    """gfx/sprites.txt: rearrange the objects of a metasprite in place.

    An object given as <tile>=<other> gets a private copy of its tiles there.
    """
    for line in open(data('sprites.txt'), encoding='utf-8'):
        line = line.split('#')[0].split()
        if not line:
            continue
        *table, run, index = line[0].split(':')
        at = int(run, 16) + 8 * int(index)
        n, _, p = struct.unpack_from('<HHI', rom.data, at)
        p -= 0x08000000
        old = [bytes(rom.data[p + 12 * i:p + 12 * i + 12]) for i in range(n)]
        new = []
        for spec in line[1:]:
            tile, x, y = spec.split(',')
            tile, _, other = tile.partition('=')
            src = next(o for o in old if struct.unpack_from('<H', o, 4)[0] & 1023 == int(tile, 16))
            old.remove(src)
            if other:
                a, b, c = struct.unpack_from('<3H', src)
                origin = Screen(rom, int(table[0], 16)).origin
                for i in range(OBJ_W[a >> 14][b >> 14] * OBJ_H[a >> 14][b >> 14] // 64):
                    start = origin[0x10000 + 32 * (int(tile, 16) + i)]
                    rom.write(origin[0x10000 + 32 * (int(other, 16) + i)], rom.data[start:start + 32])
                src = src[:4] + struct.pack('<H', c & ~1023 | int(other, 16)) + src[6:]
            new.append(src[:6] + struct.pack('<2h', int(x), int(y)) + src[10:])
        assert len(new) <= n
        rom.write(p, b''.join(new))
        rom.write(at, struct.pack('<H', len(new)))


def move_sprite(rom, at, dx):
    n, _, p = struct.unpack_from('<HHI', rom.data, at)
    for i in range(n):
        o = p - 0x08000000 + 12 * i + 6
        rom.write(o, struct.pack('<h', struct.unpack_from('<h', rom.data, o)[0] + int(dx)))


def insert(rom, font, lang='en'):
    LANG[0] = lang
    edit_metasprites(rom)
    big, medium, narrow, caps = (DisplayFont(data(name + '.txt')) for name in (
        'display_font', 'medium_font', 'narrow_font', 'small_caps'))
    st = Styles(big, medium, narrow, PlainFont(font), caps)
    screens, sprites, done = {}, {}, []
    original = bytes(rom.data)      # labels are derived from the untouched tiles
    for n, target, style, opts, text in parse(data('labels.txt')):
        try:
            table, run, index = target.split(':')
            if table in ('raw', 'sheet'):   # raw:<ROM offset>:<width>x<height>
                sprite = Raw(rom, int(run, 16), *map(int, index.split('x'))) \
                    if table == 'raw' else Sheet(rom, int(run, 16), index)
                im = getattr(st, style)(sprite.read(original), text, **opts)
                sprite.write(im)
                done.append((n, sprite, im))
                continue
            table = int(table, 16)
            screen = screens.get(table) or screens.setdefault(table, Screen(rom, table))
            at = int(run, 16) + 8 * int(index)
            sprite = Sprite(screen, at)
            im = getattr(st, style)(sprite.read(original), text, **opts)
            if isinstance(im, tuple):
                im, cut = im
                sprites[screen, at] = sprites[screen, at + 8] = cut
            sprite.write(im)
            done.append((n, sprite, im))
        except (AssertionError, ValueError) as e:
            raise SystemExit('gfx/labels.txt:%d: %s' % (n, e))
    # labels that share tiles must agree on them
    clashes = []
    for n, sprite, im in done:
        bad = np.argwhere(sprite.read()[:im.shape[0]] != im)
        if len(bad):
            clashes.append('gfx/labels.txt:%d: shared tiles differ at x=%d..%d, y=%d..%d' % (
                n, bad[:, 1].min(), bad[:, 1].max(), bad[:, 0].min(), bad[:, 0].max()))
    if clashes:
        raise SystemExit('\n'.join(clashes))
    # buttons that lost their left part move left to stay aligned
    for (_, at), cut in sprites.items():
        if cut:
            move_sprite(rom, at, -cut)
    backgrounds(rom, st)
    strokes = Strokes()
    banners(rom, strokes)
    logos(rom, strokes)
    copyright_notice(rom)
    credits(rom)


# -------------------------------------------------------------- backgrounds

class Layer:
    """A 32x20 tilemap together with the tiles that are loaded for it."""

    def __init__(self, rom, tables, at, base):
        self.rom, self.at = rom, at
        self.tiles = None       # tile number -> ROM offset, same for all tables
        for t in tables:
            origin = Screen(rom, t).origin
            here = {n: origin[base + 32 * n] for n in range(1024) if base + 32 * n in origin}
            self.tiles = here if self.tiles is None else \
                {n: o for n, o in self.tiles.items() if here.get(n) == o}

    def cell(self, x, y):
        return struct.unpack_from('<H', self.rom.data, self.at + 2 * (32 * y + x))[0]

    def rom_tile(self, x, y):
        return self.tiles.get(self.cell(x, y) & 1023)

    def read(self, x, y, w, h):
        im = np.zeros((h * 8, w * 8), np.uint8)
        for j in range(h):
            for i in range(w):
                v, at = self.cell(x + i, y + j), self.rom_tile(x + i, y + j)
                if at is not None:
                    im[j * 8:j * 8 + 8, i * 8:i * 8 + 8] = \
                        flip(get_tile(self.rom.data, at), v & 0x400, v & 0x800)
        return im


def backgrounds(rom, st):
    layers, jobs = {}, []
    for line in open(data('headings.txt'), encoding='utf-8'):
        line = line.split('#')[0].strip()
        if not line:
            continue
        tables, at, base, style, *rest = line.split(' ', 5)
        at = int(at, 16)
        if at not in layers:
            layers[at] = Layer(rom, [int(t, 16) for t in tables.split(',')], at, int(base, 16))
        if style != 'use':
            area = tuple(map(int, rest[0].split(',')))
            im = getattr(st, style)(layers[at].read(*area), rest[1] if len(rest) > 1 else '')
            jobs.append((layers[at], area, im))

    # tiles that only the old lettering used can be given to the new one
    redrawn = {(l.at, x + i, y + j) for l, (x, y, w, h), _ in jobs for i in range(w) for j in range(h)}
    old, needed = set(), set()
    for l in layers.values():
        for y in range(20):
            for x in range(32):
                (old if (l.at, x, y) in redrawn else needed).add(l.rom_tile(x, y))
    free = old - needed - {None}
    stock = {}      # tile contents -> ROM offsets that hold them
    for at in needed - {None}:
        stock.setdefault(get_tile(rom.data, at).tobytes(), set()).add(at)
    # the screens with the fewest usable tiles choose first
    for l, (x, y, w, h), im in sorted(jobs, key=lambda j: len(free & set(j[0].tiles.values()))):
        number = {o: n for n, o in l.tiles.items()}
        for j in range(h):
            for i in range(w):
                t = np.ascontiguousarray(im[j * 8:j * 8 + 8, i * 8:i * 8 + 8])
                v = l.cell(x + i, y + j) & 0xf000
                for bits, f in ((0, t), (0x400, t[:, ::-1])):
                    at = next((o for o in stock.get(f.tobytes(), ()) if o in number), None)
                    if at is not None:
                        break
                else:
                    bits, usable = 0, sorted(free & set(number))
                    if not usable:
                        raise SystemExit('gfx/headings.txt: no free tiles left for %x' % l.at)
                    at = usable[-1]
                    free.remove(at)
                    put_tile(rom, at, t)
                    stock.setdefault(t.tobytes(), set()).add(at)
                rom.write(l.at + 2 * (32 * (y + j) + x + i), struct.pack('<H', v | bits | number[at]))


# ------------------------------------------------------- logo and big banners

class Strokes:
    """Letters made of round brush strokes, measured as distance fields."""

    def __init__(self):
        self.glyphs = {}
        for line in open(data('strokes.txt'), encoding='utf-8'):
            if line[0] in '#\n':
                continue
            c, width, paths = line.split(' ', 2)
            self.glyphs[c] = int(width), [self.path(p.strip()) for p in paths.split(';')]

    @staticmethod
    def path(text):
        smooth, ellipse = text[0] == '~', text[0] == 'o'
        p = np.array([list(map(float, q.split(','))) for q in text.lstrip('~o').split()])
        if ellipse:
            a = np.linspace(0, 2 * np.pi, 33)
            return p[0] + p[1] * np.stack([np.cos(a), np.sin(a)], 1)
        if smooth:      # Catmull-Rom spline
            q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
            t = np.linspace(0, 1, 8, endpoint=False)[:, None]
            parts = [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 +
                            (3 * b - a - 3 * c + d) * t ** 3)
                     for a, b, c, d in zip(q, q[1:], q[2:], q[3:])]
            return np.vstack(parts + [p[-1:]])
        return p

    def width(self, c, sx):
        return self.glyphs[c][0] * sx / 100

    def distance(self, shape, c, x, y, sx, sy, angle=0):
        """Distance of every pixel to the strokes; x,y is the baseline start."""
        yy, xx = np.mgrid[0:shape[0], 0:shape[1]].astype(float)
        best = np.full(shape, 1e9)
        cos, sin = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        for p in self.glyphs[c][1]:
            u, v = p[:, 0] * sx / 100, (p[:, 1] - 100) * sy / 100
            q = np.stack([x + u * cos - v * sin, y + u * sin + v * cos], 1)
            for (ax, ay), (bx, by) in zip(q, q[1:]):
                dx, dy = bx - ax, by - ay
                n = dx * dx + dy * dy or 1
                t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / n, 0, 1)
                best = np.minimum(best, np.hypot(xx - ax - t * dx, yy - ay - t * dy))
        return best


def banners(rom, s):
    """The 64x32 words that drop into the battle fields."""
    words = [l.strip() for l in open(data('banners.txt'), encoding='utf-8') if l[0] not in '#\n']
    #         ring outline light fill shade
    for at, text, (ring, line, light, fill, shade), bands in zip(
            (0x513b18, 0x513f18, 0x514318, 0x514718), words,
            ((12, 8, 12, 13, 15), (14, 1, 7, 4, 3), (9, 14, 9, 15, 14), (9, 14, 9, 15, 14)),
            (None, None, (15, 1, 13, 2), (15, 1, 13, 2))):
        shape, brush, height = (32, 64), 2.1, 15
        gap = 7.2 if len(text) < 5 else 6.0
        if len(text) > 5:       # a finer pen keeps the letters open
            brush, height, gap = 1.35, 16, 4.6
        sx = min(16, (54 - 2 * brush - gap * (len(text) - 1)) /
                 sum(s.width(c, 1) for c in text))
        total = sum(s.width(c, sx) for c in text) + gap * (len(text) - 1)
        x = (63 - total) / 2
        d = np.full(shape, 1e9)
        for i, c in enumerate(text):
            d = np.minimum(d, s.distance(shape, c, x, 23.5 + (-1, 1)[i % 2], sx, height))
            x += s.width(c, sx) + gap
        im = np.zeros(shape, np.uint8)
        body = d < brush
        im[d < brush + 2.3] = ring
        im[d < brush + 1.3] = line
        im[body] = fill
        if bands:
            for y in range(32):
                im[y][body[y]] = bands[0 if y < 13 else 1 if y < 16 else 2 if y < 20 else 3]
        im[body & ~shift(body, 1, 1) & shift(body, -1, -1)] = light
        im[body & ~shift(body, -1, -1) & shift(body, 1, 1)] = shade
        for j in range(4):
            for i in range(8):
                put_tile(rom, at + 32 * (8 * j + i), im[8 * j:8 * j + 8, 8 * i:8 * i + 8])


def rgb(v):
    return np.array([v >> 16, v >> 8 & 255, v & 255], float)


def inside(polygon, shape):
    """Even-odd fill of a polygon."""
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]] + 0.01
    out = np.zeros(shape, bool)
    for (ax, ay), (bx, by) in zip(polygon, np.roll(polygon, -1, 0)):
        if ay != by:
            out ^= ((ay > yy) != (by > yy)) & (xx < (bx - ax) * (yy - ay) / (by - ay) + ax)
    return out


class Picture:
    """An 8 bit background that is edited in RGB."""

    def __init__(self, rom, tiles, count, tilemap, w, h, wide, palette, colours):
        self.rom, self.at, self.count, self.map = rom, tiles, count, tilemap
        self.w, self.h, self.fmt = w, h, '<H' if wide else 'B'
        self.step = struct.calcsize(self.fmt)
        p = np.frombuffer(bytes(rom.data[palette:palette + 512]), '<u2').astype(int)
        self.palette = np.stack([p & 31, p >> 5 & 31, p >> 10 & 31], 1)[:colours] * 8.0
        self.index = np.zeros((h * 8, w * 8), np.uint8)
        for y in range(h):
            for x in range(w):
                t = tiles + 64 * self.cell(x, y)
                self.index[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = \
                    np.frombuffer(bytes(rom.data[t:t + 64]), np.uint8).reshape(8, 8)
        self.old, self.image = self.index.copy(), self.palette[np.minimum(self.index, colours - 1)]

    def cell(self, x, y):
        v = struct.unpack_from(self.fmt, self.rom.data, self.map + self.step * (32 * y + x))[0]
        assert v < 1024
        return v

    def store(self, reserved=()):
        changed = (self.image != self.palette[np.minimum(self.old, len(self.palette) - 1)]).any(2)
        shown = self.index > 0
        back = shown & ~changed & (self.old > 0)
        self.index[back] = self.old[back]
        ys, xs = np.where(shown & (changed | (self.old == 0)))
        diff = np.abs(self.image[ys, xs][:, None] - self.palette[None, 1:])
        self.index[ys, xs] = 1 + (diff ** 2 @ np.array([3, 4, 2])).argmin(1)
        cells = [(x, y) for y in range(self.h) for x in range(self.w)]
        number = {c: self.cell(*c) for c in cells}
        block = {(x, y): self.index[y * 8:y * 8 + 8, x * 8:x * 8 + 8].tobytes() for x, y in cells}
        before = {(x, y): self.old[y * 8:y * 8 + 8, x * 8:x * 8 + 8].tobytes() for x, y in cells}
        same = {c for c in cells if block[c] == before[c]}
        stock = {block[c]: number[c] for c in same}
        free = sorted(set(range(self.count)) - {number[c] for c in same} - set(reserved), reverse=True)
        for c in cells:
            if c in same:
                continue
            if block[c] not in stock:
                if not free:
                    raise SystemExit('gfx/logo.txt: the logo needs too many tiles')
                stock[block[c]] = free.pop()
                self.rom.write(self.at + 64 * stock[block[c]], block[c])
            self.rom.write(self.map + self.step * (32 * c[1] + c[0]), struct.pack(self.fmt, stock[block[c]]))


FINE = 4        # the logo is drawn this many times larger


def ramp(colours, t):
    """Blend through evenly spaced colours; t is 0 at the first, 1 at the last."""
    colours = np.array([rgb(c) for c in colours])
    t = np.clip(t, 0, 1) * (len(colours) - 1)
    i = np.minimum(t.astype(int), len(colours) - 2)
    return colours[i] + (colours[i + 1] - colours[i]) * (t - i)[..., None]


def star(xx, yy, x, y, r):
    """Mask of a five pointed star."""
    a = np.pi * np.arange(10) / 5 - np.pi / 2
    radius = np.where(np.arange(10) % 2, r * 0.48, r)
    points = np.stack([x + radius * np.cos(a), y + radius * np.sin(a)], 1)
    out = np.zeros(xx.shape, bool)
    for (ax, ay), (bx, by) in zip(points, np.roll(points, -1, 0)):
        if ay != by:
            out ^= ((ay > yy) != (by > yy)) & (xx < (bx - ax) * (yy - ay) / (by - ay) + ax)
    return out


class Logo:
    """Draws the logo; all sizes are title screen pixels."""

    def __init__(self, strokes):
        self.strokes, self.words, self.orbs, self.lines = strokes, [], [], {}
        for line in open(data('logo.txt'), encoding='utf-8'):
            key, *rest = line.split('#')[0].split() or ('',)
            if key in ('erase', 'plate'):
                self.lines[key] = self.points(rest)
            elif key in ('band', 'tag'):
                self.lines[key] = float(rest[0]), self.points(rest[1:])
            elif key == 'opening':
                self.lines[key] = float(rest[0])
            elif key == 'orb':
                self.orbs.append((*map(float, rest[:3]), int(rest[3], 16)))
            elif key == 'word':
                self.words.append(self.layout(*rest))

    @staticmethod
    def points(words):
        return np.array([list(map(float, p.split(','))) for p in words])

    def layout(self, style, text, x, y, sx, sy, brush, gap, bounce, tilt, *colours):
        x, y, sy, brush, gap = map(float, (x, y, sy, brush, gap))
        numbers = lambda v: [float(n) for n in v.split(',')] * (len(text) if ',' not in v else 1)
        letters = []
        for i, (c, w, up, angle) in enumerate(zip(text, numbers(sx), numbers(bounce), numbers(tilt))):
            letters.append((c, x + brush, y + up, w, sy, brush, angle,
                            [int(v, 16) for v in colours[i % len(colours)].split('/')]))
            x += self.strokes.width(c, w) + 2 * brush + gap
        return style, letters

    def draw(self, shape, scale, origin):
        """RGB picture and coverage of the logo for a picture of this shape."""
        k = FINE * scale
        big = shape[0] * FINE, shape[1] * FINE
        yy, xx = (np.mgrid[0:big[0], 0:big[1]] + 0.5) / k
        xx, yy = xx - origin[0] / scale, yy - origin[1] / scale
        colour, cover = np.zeros(big + (3,)), np.zeros(big, bool)
        far = np.full(big, 1e9)

        def put(mask, value):
            colour[mask] = value[mask] if isinstance(value, np.ndarray) and value.ndim == 3 else value
            cover[mask] = True

        def near(path):
            """Distance to a line, in title screen pixels."""
            out = far.copy()
            for (ax, ay), (bx, by) in zip(path, path[1:]):
                dx, dy = bx - ax, by - ay
                t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / (dx * dx + dy * dy or 1), 0, 1)
                out = np.minimum(out, np.hypot(xx - ax - t * dx, yy - ay - t * dy))
            return out

        def measure(letter):
            c, x, y, sx, sy, brush, angle, colours = letter
            margin = brush + 9
            rows = np.where((yy[:, 0] > y - sy * 1.1 - margin) & (yy[:, 0] < y + sy * 0.3 + margin))[0]
            cols = np.where((xx[0] > x - margin) & (xx[0] < x + self.strokes.width(c, sx) + margin + 3))[0]
            box = np.s_[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
            d = far.copy()
            d[box] = self.strokes.distance((len(rows), len(cols)), c, (x - xx[0, cols[0]]) * k,
                                           (y - yy[rows[0], 0]) * k, sx * k, sy * k, angle) / k - brush
            return d

        fields = [(style, l, measure(l)) for style, letters in self.words for l in letters]
        group = lambda name: np.minimum.reduce([d for s, _, d in fields if s == name] + [far])
        main, sub, tag = group('big'), group('sub'), group('tag')
        plate = main - 2.9
        plate[inside((self.lines['plate'] * k + (np.array(origin) * FINE)), big)] = -1
        r, path = self.lines['band']
        band = np.minimum(near(path) - r, sub - 2.0)
        r, path = self.lines['tag']
        label = np.minimum(near(path) - r, tag - 1.6)
        balls = np.minimum.reduce([np.hypot(xx - x, yy - y) - r for x, y, r, _ in self.orbs] + [far])

        # sticker: dark contour, white rim, then the plates
        whole = np.minimum.reduce([plate, band, label + 1.3, balls])
        put(whole < 2.5, ramp((0x984898, 0xB840A0, 0xF03060, 0xD82828), (yy - 8) / 74))
        put(whole < 1.35, rgb(0xF8F8F8))
        put(label < 0, ramp((0xF8F8F8, 0xF8F0B8), (yy - 4) / 11))
        put(band < 0, ramp((0x2878D0, 0x286098), (yy - 68) / 12))
        put((band < 0) & (band > -0.9), rgb(0x90D8F8))
        put(plate < 0, ramp((0xF8B8D0, 0xF890A0, 0xF85878), (yy - 10) / 56))

        for x, y, r, base in self.orbs:
            d = np.hypot(xx - x, yy - y)
            put(d < r, rgb(base) * 0.62)
            shine = np.hypot(xx - x + r * 0.3, yy - y + r * 0.35) / (1.45 * r)
            put(d < r - 0.8, ramp((0xF8F8F8, base, base, base), shine))
            put(star(xx, yy, x, y + 0.2, r * 0.66), rgb(0xF8F040))
            put(np.hypot((xx - x + r * 0.45) * 0.8, yy - y + r * 0.55) < r * 0.2, rgb(0xF8F8F8))

        for style, (c, x, y, sx, sy, brush, angle, tones), d in fields:
            if style == 'big':
                put(d < 1.35, rgb(0xF8F8D8))
        for style, (c, x, y, sx, sy, brush, angle, tones), d in fields:
            t = (yy - (y - sy - brush)) / (sy + 2 * brush)
            if style == 'big':
                put(d < 0, rgb(tones[3]))
                body = d < -0.8
                put(body, ramp(tones[:3], t))
                # gloss along the upper left of the strokes
                n = max(1, int(round(0.33 * brush * k)))
                moved = np.roll(d, (-n, -n), (0, 1)) + brush
                put(body & (moved < brush * 0.24) & (t < 0.62), rgb(0xF8F8F8))
                if c in 'i!':       # the dots carry a star
                    low = y - sy * (0.88 if c == 'i' else 0.025)
                    cx = x if c == 'i' else x + self.strokes.width(c, sx) / 2
                    put(np.hypot(xx - cx, yy - low) < brush + 0.5, rgb(tones[3]))
                    put(np.hypot(xx - cx, yy - low) < brush - 0.3, rgb(tones[1]))
                    put(star(xx, yy, cx, low + 0.2, brush * 0.95), rgb(0xF8F840))
            elif style == 'sub':
                put(d < 0.9, rgb(0x304858))
        for style, (c, x, y, sx, sy, brush, angle, tones), d in fields:
            if style != 'big':
                t = (yy - (y - sy - brush)) / (sy + 2 * brush)
                put(d < 0.1, ramp(tones[:3], t))

        block = lambda a: a.reshape(shape[0], FINE, shape[1], FINE, -1).mean((1, 3))
        alpha = block(cover.astype(float))[..., 0]
        return block(colour * cover[..., None]) / np.maximum(alpha, 1e-6)[..., None], alpha


def heal(image, hole):
    """Fill a hole in a picture smoothly from its edges."""
    image = image.copy()
    todo = hole.copy()
    while todo.any():       # first guess from the outside in
        total, count = np.zeros(image.shape), np.zeros(hole.shape)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ok = shift(~todo, dx, dy)
            total += np.roll(image, (dy, dx), (0, 1)) * ok[..., None]
            count += ok
        edge = todo & (count > 0)
        image[edge] = total[edge] / count[edge][:, None]
        todo &= ~edge
    for _ in range(300):
        mean = sum(np.roll(image, s, (0, 1)) for s in ((0, 1), (0, -1), (1, 0), (-1, 0))) / 4
        image[hole] = mean[hole]
    return image


def logos(rom, strokes):
    logo = Logo(strokes)
    title = Picture(rom, 0x3a9a58, 640, 0x3b3c58, 30, 20, True, 0x3b3a58, 256)
    colour, alpha = logo.draw(title.index.shape, 1, (0, 0))
    hole = inside(logo.lines['erase'], title.index.shape)
    title.image = heal(title.image, hole)
    title.image += (colour - title.image) * alpha[..., None]
    title.store()

    opening = Picture(rom, 0x405278, 256, 0x40d878, 32, 32, False, 0x409278, 236)
    k = logo.lines['opening']
    colour, alpha = logo.draw(opening.index.shape, k, (128 - 171 * k, 116 - 43 * k))
    opening.index[:] = alpha >= 0.5
    opening.image[:] = opening.palette[0]
    opening.image[alpha >= 0.5] = colour[alpha >= 0.5]
    opening.store()


# ------------------------------------------------------------ copyright screen

def copyright_notice(rom):
    """Spell the notice with the original letters plus the missing ones."""
    tiles, tilemap, base = 0x3a7538, 0x3a9558, 256
    cells = [(x, y) for y in range(20) for x in range(30)]
    entry = lambda x, y: struct.unpack_from('<H', rom.data, tilemap + 2 * (32 * y + x))[0]
    screen = np.zeros((160, 240), np.uint8)
    for x, y in cells:
        if entry(x, y) >= base:
            screen[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = \
                get_tile(rom.data, tiles + 32 * ((entry(x, y) & 1023) - base))
    attr = entry(2, 8) & 0xf000
    glyphs, new = {' ': np.zeros((16, 8), np.uint8)}, np.zeros_like(screen)
    lines = [l for l in open(data('copyright.txt'), encoding='utf-8').read().split('\n')
             if l and not l.startswith('# ')]
    while lines:
        key, rest = lines.pop(0).split(' ', 1)
        if key == 'new':
            art = [lines.pop(0) for _ in range(16)]
            glyphs[rest] = np.array([[c == '#' for c in r] for r in art], np.uint8)
        elif key == 'old':
            x, y, w, letters = rest.split(' ', 3)
            for i, c in enumerate(letters):
                at = int(x) + int(w) * i
                if c != ' ':
                    glyphs[c] = screen[int(y):int(y) + 16, at:at + int(w)]
        elif key == 'line':
            x, y, words = rest.split(' ', 2)
            line = np.hstack([glyphs[c] for c in words])
            new[int(y):int(y) + 16, int(x):int(x) + line.shape[1]] = line
    stock = {bytes(64): 0}
    for x, y in cells:
        n = stock.setdefault(new[y * 8:y * 8 + 8, x * 8:x * 8 + 8].tobytes(), len(stock))
        rom.write(tilemap + 2 * (32 * y + x), struct.pack('<H', attr | base + n))
    if len(stock) > 256:
        raise SystemExit('gfx/copyright.txt: too many different tiles')
    for t, n in stock.items():
        put_tile(rom, tiles + 32 * n, np.frombuffer(t, np.uint8).reshape(8, 8))


# -------------------------------------------------------------- staff credits

def credits(rom):
    """The pages are tilemaps; each letter is one tile wide and two high."""
    tile = {' ': 0, '<': 2, '>': 3, '*': 0x2c2}
    for i in range(26):
        tile[chr(97 + i)] = 0x24e + i if i < 18 else 0x280 + i - 18
        tile[chr(65 + i)] = 0x288 + i if i < 24 else 0x2c0 + i - 24
    page, y = None, 0
    for line in open(data('credits.txt'), encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('# '):
            continue
        if line.startswith('page '):
            page, y = 0x39fef8 + 0x800 * (int(line[5:]) - 1), 1
            rom.write(page, bytes(0x500))
            continue
        assert len(line) < 30 and y < 19, 'gfx/credits.txt: ' + line
        for x, c in enumerate(line, 1):
            if tile[c]:
                rom.write(page + 2 * (32 * y + x), struct.pack('<H', tile[c]))
                rom.write(page + 2 * (32 * (y + 1) + x), struct.pack('<H', tile[c] + 32))
        y += 2
