"""Dialogue: font, line breaking, encoding and the proportional text renderer.

The original engine draws every line as a row of fixed-pitch 16x16 sprites, one
per character.  Translated lines use a new format instead: the text is packed into
as few 16x16 cells as possible, and the renderer draws several proportional
glyphs into each cell.  Old-format lines still go through the original code.

    u32  0x80000000 | number of cells
    per cell: u8 x offset from the line start, u8 glyph count, u8 glyphs[]
"""
import re
import struct

from thumb import assemble

FLAG = 0x80000000
CELL = 16
SPACE = 3
MAX_CELLS = 48
BLANK_LINE = 0x082ce08c

# usable width in pixels of each line of a window
WINDOWS = {
    'box': [216] * 3,
    'tutorial': [120] * 4,
    'item': [190] + [224] * 3,
}

RENDER_HOOKS = ((0x3a88, 0xf000), (0x4034, 0xf0c0))

RENDERER = '''
entry:                      ; r0 = line, r2 = first cell, ip = attr2 base
    ldr r3, [r0]
    cmp r3, #0
    bmi packed
    push {r4,r5,r6,r7,lr}   ; old format: resume the original routine
    mov r7, r10
    mov r6, r9
    mov r5, r8
    ldr r3, =resume
    bx r3
packed:
    push {r4,r5,r6,r7,lr}
    mov r4, r8
    mov r5, r9
    mov r6, r10
    push {r4,r5,r6}
    lsl r3, r3, #1
    lsr r3, r3, #1
    mov r8, r3              ; r8 = cells left
    add r4, r0, #4          ; r4 = text
    lsl r2, r2, #24
    lsr r5, r2, #24         ; r5 = cell index
next_cell:
    mov r0, r8
    cmp r0, #0
    beq done
    sub r0, #1
    mov r8, r0
    ldr r7, =state          ; append a sprite to the text object list
    ldr r1, =0x12a
    ldrh r2, [r7, r1]
    add r3, r2, #1
    strh r3, [r7, r1]
    lsl r2, r2, #2
    add r2, r2, r7
    add r1, #4
    ldrb r0, [r7, r1]
    ldrb r3, [r4, #0]
    add r0, r0, r3
    strb r0, [r2, #0]
    add r1, #1
    ldrb r0, [r7, r1]
    strb r0, [r2, #1]
    lsl r0, r5, #2
    ldr r3, =attr
    add r0, r0, r3
    strh r0, [r2, #2]
    ldr r6, =buffer         ; clear the cell
    lsl r0, r5, #7
    add r6, r6, r0
    mov r9, r6
    mov r0, #0
    mov r1, #32
clear:
    str r0, [r6]
    add r6, #4
    sub r1, #1
    bne clear
    add r5, #1
    ldrb r0, [r4, #1]
    mov r10, r0             ; r10 = glyphs left
    add r4, #2
    mov r7, #0              ; r7 = pen position in bits
next_glyph:
    mov r0, r10
    cmp r0, #0
    beq next_cell
    sub r0, #1
    mov r10, r0
    ldrb r0, [r4]
    add r4, #1
    push {r4,r5}
    ldr r1, =widths
    ldrb r1, [r1, r0]
    push {r1}
    ldr r1, =glyphs
    lsl r0, r0, #6
    add r4, r1, r0          ; r4 = glyph rows
    mov r6, r9              ; r6 = destination
    mov r5, #16
row:
    ldr r0, [r4]
    cmp r0, #0
    beq row_done
    mov r1, r0
    lsl r1, r7
    ldr r2, [r6]
    orr r2, r1
    str r2, [r6]
    mov r1, #32
    sub r1, r1, r7
    bmi far
    lsr r0, r1
    b right
far:
    neg r1, r1
    lsl r0, r1
right:
    mov r1, #32
    ldr r2, [r6, r1]
    orr r2, r0
    str r2, [r6, r1]
row_done:
    add r4, #4
    add r6, #4
    sub r5, #1
    beq glyph_done
    cmp r5, #8
    bne row
    add r6, #32             ; lower pair of tiles
    b row
glyph_done:
    pop {r1}
    pop {r4,r5}
    lsl r1, r1, #2
    add r7, r7, r1
    b next_glyph
done:
    mov r0, r5
    pop {r4,r5,r6}
    mov r8, r4
    mov r9, r5
    mov r10, r6
    pop {r4,r5,r6,r7}
    pop {r1}
    bx r1
'''


class Font:
    def __init__(self, paths):
        self.codes, self.glyphs, self.widths = {}, [], []
        for path in paths:
            self.load(path)

    def load(self, path):
        block, rows, top = None, [], 0
        for line in open(path, encoding='utf-8'):
            line = line.rstrip('\n')
            if line.startswith('# ') and block is None or not line:
                continue
            m = re.fullmatch(r'= (.+) @(\d+)', line)
            if m:
                self._add(block, rows, top)
                block, rows, top = m[1].split(' '), [], int(m[2])
            else:
                rows.append(line.split(' '))
        self._add(block, rows, top)

    def _add(self, block, rows, top):
        if not block:
            return
        for i, ch in enumerate(block):
            assert all(len(r) == len(block) for r in rows), (block, [len(r) for r in rows])
            w = len(rows[0][i])
            assert all(len(r[i]) == w for r in rows), ch
            pixels = ['.' * w] * top + [r[i] for r in rows]
            pixels += ['.' * w] * (16 - len(pixels))
            # glyphs wider than 8 pixels are stored as two halves
            parts = [p[:8] for p in pixels], [p[8:] for p in pixels]
            codes = []
            for n, part in enumerate(parts):
                if not part[0]:
                    continue
                codes.append(len(self.glyphs))
                self.glyphs.append(struct.pack('<16I', *(
                    sum(15 << 4 * x for x, c in enumerate(r) if c == '#') for r in part)))
                self.widths.append(8 if n == 0 and w > 8 else len(part[0]) + 1)
            self.codes[ch] = codes

    def width(self, text):
        return sum(SPACE if c == ' ' else self.advance(c) for c in text)

    def advance(self, c):
        return sum(self.widths[g] for g in self.codes[c])

    def cells(self, line):
        """Pack a line into cells; returns [(x, glyph codes)]."""
        out, x = [], 0
        for part in re.split(r'(@\d+)', line):
            if re.fullmatch(r'@\d+', part):
                x = int(part[1:])
                continue
            start = None
            for c in part:
                if c == ' ':
                    # a gap inside a cell cannot be represented: close the cell
                    x += SPACE
                    start = None
                    continue
                w = self.advance(c)
                if start is None or x + w - 1 - start > CELL:
                    start = x
                    out.append((x, []))
                out[-1][1].extend(self.codes[c])
                x += w
        return out, x

    def encode(self, line):
        cells, _ = self.cells(line)
        b = struct.pack('<I', FLAG | len(cells))
        for x, g in cells:
            b += bytes([x, len(g)]) + bytes(g)
        return b + bytes(-len(b) % 4)


def wrap(font, text, widths):
    """Break a translation into display lines (greedy).

    Thoughts are in parentheses; their further lines are indented.
    """
    lines = []
    for para in text.split('|'):
        if not para.strip():
            lines.append('')
            continue
        indent = re.match(r' *', para)[0]
        hang = '  ' if para[len(indent)] == '(' else ''
        cur = ''
        for word in para[len(indent):].split(' '):
            limit = widths[min(len(lines), len(widths) - 1)]
            trial = cur + ' ' + word if cur else indent + word
            if cur and font.width(re.sub(r'@\d+', '', trial)) > limit:
                lines.append(cur)
                cur = hang + word
            else:
                cur = trial
        lines.append(cur)
    while lines and not lines[-1]:
        lines.pop()
    return lines


def load_script(paths):
    out = {}
    for p in paths:
        for n, l in enumerate(open(p, encoding='utf-8'), 1):
            l = l.rstrip('\n')
            if not l or l[0] == '#':
                continue
            i, _, t = l.partition(' ')
            assert int(i) not in out, f'{p}:{n}: duplicate id {i}'
            out[int(i)] = t
    return out


def load_pointers(path):
    out = {}
    for l in open(path):
        if l[0] == '#':
            continue
        i, *groups = l.split()
        out[int(i)] = [(c, [int(o, 16) for o in v.split(',')])
                       for c, v in (g.split(':') for g in groups)]
    return out


def insert(rom, font, script, pointers):
    """Write every message and repoint it.  Returns a list of layout errors."""
    errors, cache = [], {'': BLANK_LINE}
    for i, text in script.items():
        for window, offsets in pointers[i]:
            widths = WINDOWS[window]
            lines = wrap(font, text, widths)
            total = sum(len(font.cells(l)[0]) for l in lines)
            if len(lines) > len(widths):
                errors.append(f'{i} [{window}]: {len(lines)} lines: {lines}')
                continue
            for l, w in zip(lines, widths):
                if font.cells(l)[1] - 1 > w:
                    errors.append(f'{i} [{window}]: {font.cells(l)[1]}px > {w}: {l}')
            if total > MAX_CELLS:
                errors.append(f'{i} [{window}]: {total} cells: {lines}')
            for n in range(len(widths)):
                l = lines[n] if n < len(lines) else ''
                if l not in cache:
                    cache[l] = rom.alloc(font.encode(l))
                for o in offsets:
                    rom.u32(o + 4 * n, cache[l])
    return errors


def install_renderer(rom, font):
    glyphs = rom.alloc(b''.join(font.glyphs))
    widths = rom.alloc(bytes(font.widths))
    for hook, attr in RENDER_HOOKS:
        org = rom.here()
        code, _ = assemble(RENDERER, org, {
            'resume': 0x08000000 + hook + 8 | 1, 'state': 0x02007030,
            'buffer': 0x02004a30, 'attr': attr, 'glyphs': glyphs, 'widths': widths})
        assert rom.alloc(code) == org
        # ldr r3, [pc] / bx r3 / .word
        rom.write(hook, struct.pack('<HHI', 0x4b00, 0x4718, org | 1))
