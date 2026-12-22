"""A very small Thumb assembler: just enough for the text renderer hook."""
import re
import struct

_ALU = {'and': 0, 'eor': 1, 'lsl': 2, 'lsr': 3, 'asr': 4, 'tst': 8, 'neg': 9,
        'cmp': 10, 'orr': 12, 'mul': 13, 'bic': 14}
_COND = {'beq': 0, 'bne': 1, 'bcs': 2, 'bcc': 3, 'bmi': 4, 'bpl': 5,
         'bhi': 8, 'bls': 9, 'bge': 10, 'blt': 11, 'bgt': 12, 'ble': 13}


def _reg(s):
    return {'sp': 13, 'lr': 14, 'pc': 15}.get(s) if not re.fullmatch(r'r\d+', s) else int(s[1:])


def _imm(s, syms):
    s = s.lstrip('#=')
    return syms[s] if s in syms else int(s, 0)


def assemble(src, org, syms=None):
    """Assemble `src` at address `org`; returns (bytes, labels)."""
    syms = dict(syms or {})
    code, labels, pool = [], {}, []
    pc = org
    for raw in src.splitlines():
        line = raw.split(';')[0].strip()
        if not line:
            continue
        if line.endswith(':'):
            labels[line[:-1]] = pc
            continue
        code.append((pc, line))
        pc += 2
    pc = (pc + 3) & ~3
    pool_at = pc

    def literal(v):
        if v not in pool:
            pool.append(v)
        return pool_at + 4 * pool.index(v)

    names = {**syms, **labels}
    out = bytearray()
    for pc, line in code:
        out += struct.pack('<H', _encode(line, pc, names, literal))
    while len(out) & 3:
        out += b'\0\0'
    for v in pool:
        out += struct.pack('<I', v & 0xffffffff)
    return bytes(out), labels


def _encode(line, pc, names, literal):
    op, _, rest = line.partition(' ')
    rest = rest.strip()
    if op in ('push', 'pop'):
        v = 0xb400 if op == 'push' else 0xbc00
        for r in rest.strip('{}').split(','):
            r = _reg(r.strip())
            v |= 0x100 if r > 7 else 1 << r
        return v
    if op == 'b' or op in _COND:
        d = names[rest] - pc - 4
        if op == 'b':
            assert -2048 <= d < 2048, line
            return 0xe000 | (d >> 1 & 0x7ff)
        assert -256 <= d < 256, line
        return 0xd000 | _COND[op] << 8 | (d >> 1 & 0xff)
    if op == 'bx':
        return 0x4700 | _reg(rest) << 3
    m = re.fullmatch(r'(\w+), \[(\w+), (#?\w+)\]', rest) or \
        re.fullmatch(r'(\w+), \[(\w+)()\]', rest)
    if m:
        d, b = _reg(m[1]), _reg(m[2])
        if m[3].startswith('r'):
            base = {'str': 0x5000, 'strh': 0x5200, 'strb': 0x5400,
                    'ldr': 0x5800, 'ldrh': 0x5a00, 'ldrb': 0x5c00}[op]
            return base | _reg(m[3]) << 6 | b << 3 | d
        base, size = {'str': (0x6000, 4), 'ldr': (0x6800, 4), 'strb': (0x7000, 1),
                      'ldrb': (0x7800, 1), 'strh': (0x8000, 2), 'ldrh': (0x8800, 2)}[op]
        i = _imm(m[3], names) if m[3] else 0
        assert i % size == 0 and i // size < 32, line
        return base | i // size << 6 | b << 3 | d
    a = [x.strip() for x in rest.split(',')]
    if op == 'ldr' and a[1].startswith('='):
        off = literal(_imm(a[1], names)) - ((pc + 4) & ~3)
        return 0x4800 | _reg(a[0]) << 8 | off >> 2
    d = _reg(a[0])
    if op == 'mov' and a[1].startswith('r'):
        s = _reg(a[1])
        return 0x4600 | (d & 8) << 4 | s << 3 | d & 7
    if op in ('mov', 'cmp', 'add', 'sub') and len(a) == 2 and a[1][0] == '#':
        i = _imm(a[1], names)
        assert 0 <= i < 256 and d < 8, line
        return {'mov': 0x2000, 'cmp': 0x2800, 'add': 0x3000, 'sub': 0x3800}[op] | d << 8 | i
    if op in ('add', 'sub') and len(a) == 3:
        s = _reg(a[1])
        if a[2][0] == '#':
            i = _imm(a[2], names)
            assert 0 <= i < 8, line
            return (0x1c00 if op == 'add' else 0x1e00) | i << 6 | s << 3 | d
        return (0x1800 if op == 'add' else 0x1a00) | _reg(a[2]) << 6 | s << 3 | d
    if op in ('lsl', 'lsr', 'asr') and len(a) == 3:
        return {'lsl': 0, 'lsr': 0x800, 'asr': 0x1000}[op] | _imm(a[2], names) << 6 | _reg(a[1]) << 3 | d
    if op in _ALU:
        return 0x4000 | _ALU[op] << 6 | _reg(a[1]) << 3 | d
    raise SyntaxError(line)
