"""BPS patches (same-size ROMs): creation and application."""
import struct
import sys
import zlib


def _num(n):
    out = bytearray()
    while True:
        x = n & 0x7f
        n >>= 7
        if not n:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def create(src, dst):
    assert len(src) == len(dst)
    out = bytearray(b'BPS1' + _num(len(src)) + _num(len(dst)) + _num(0))
    size, at = 4096, 0
    # ranges that differ, merged when closer than 8 bytes
    diff = []
    for base in range(0, len(src), size):
        a, b = src[base:base + size], dst[base:base + size]
        if a == b:
            continue
        for i in range(len(a)):
            if a[i] != b[i]:
                if diff and base + i - diff[-1][1] < 8:
                    diff[-1][1] = base + i + 1
                else:
                    diff.append([base + i, base + i + 1])
    for s, e in diff:
        if s > at:
            out += _num((s - at - 1) << 2)                  # SourceRead
        out += _num((e - s - 1) << 2 | 1) + dst[s:e]        # TargetRead
        at = e
    if at < len(src):
        out += _num((len(src) - at - 1) << 2)
    out += struct.pack('<II', zlib.crc32(src), zlib.crc32(dst))
    return bytes(out + struct.pack('<I', zlib.crc32(out)))


def apply(src, patch):
    assert patch[:4] == b'BPS1' and zlib.crc32(patch[:-4]) == struct.unpack('<I', patch[-4:])[0]
    want_src, want_dst = struct.unpack('<II', patch[-12:-4])
    if zlib.crc32(src) != want_src:
        raise ValueError('the patch is for a different ROM')
    pos = 4

    def num():
        nonlocal pos
        n, shift = 0, 1
        while True:
            x = patch[pos]
            pos += 1
            n += (x & 0x7f) * shift
            if x & 0x80:
                return n
            shift <<= 7
            n += shift

    num(), num()
    meta = num()
    pos += meta
    out, rel = bytearray(), [0, 0]
    while pos < len(patch) - 12:
        n = num()
        mode, n = n & 3, (n >> 2) + 1
        if mode == 0:
            out += src[len(out):len(out) + n]
        elif mode == 1:
            out += patch[pos:pos + n]
            pos += n
        else:
            d = num()
            k = mode - 2
            rel[k] += -(d >> 1) if d & 1 else d >> 1
            for _ in range(n):
                out.append((src if k == 0 else out)[rel[k]])
                rel[k] += 1
    if zlib.crc32(out) != want_dst:
        raise ValueError('patched ROM is corrupt')
    return bytes(out)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit('usage: python bps.py original.gba patch.bps output.gba')
    rom, patch = (open(p, 'rb').read() for p in sys.argv[1:3])
    with open(sys.argv[3], 'wb') as f:
        f.write(apply(rom, patch))
