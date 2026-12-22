#!/usr/bin/env python3
"""Build the English or Spanish version of the Mirmo Zibang! battle game (GBA).

    python tools/build.py path/to/original.gba [-l en|es] [-o build]

Writes the patched ROM and a BPS patch to the output directory.
"""
import argparse
import glob
import hashlib
import os
import struct
import sys

import bps
import text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHA1 = 'dc226a1156744edc55e7f261b250b933056471da'
FREE = 0x79a800     # start of the unused space at the end of the cartridge
NAMES = {
    'en': 'mirmo-zibang-magic-orb-battle-en',
    'es': 'mirmo-zibang-batalla-de-orbes-es',      # Latin American Spanish
}


class Rom:
    def __init__(self, data):
        self.data = bytearray(data)
        self.free = FREE

    def here(self):
        return 0x08000000 + self.free

    def alloc(self, b):
        at = self.free
        assert all(x == 0xff for x in self.data[at:at + len(b)]), 'free space is in use'
        self.write(at, b)
        self.free = (at + len(b) + 3) & ~3
        assert self.free <= len(self.data), 'ROM is full'
        return 0x08000000 + at

    def write(self, off, b):
        self.data[off:off + len(b)] = b

    def u32(self, off, v):
        self.write(off, struct.pack('<I', v))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('rom')
    ap.add_argument('-o', '--out', default=os.path.join(ROOT, 'build'))
    ap.add_argument('-l', '--lang', choices=sorted(NAMES), default='en')
    ap.add_argument('--no-graphics', action='store_true')
    a = ap.parse_args()
    original = open(a.rom, 'rb').read()
    if hashlib.sha1(original).hexdigest() != SHA1:
        sys.exit('This is not the original Japanese ROM (expected SHA-1 %s).' % SHA1)

    rom = Rom(original)
    # letters that only one language needs are in a font file of their own
    fonts = [os.path.join(ROOT, 'script', n) for n in ('font.txt', 'font_%s.txt' % a.lang)]
    font = text.Font([p for p in fonts if os.path.exists(p)])
    text.install_renderer(rom, font)
    script = text.load_script(sorted(glob.glob(os.path.join(ROOT, 'script', a.lang, '*.txt'))))
    pointers = text.load_pointers(os.path.join(ROOT, 'script', 'pointers.txt'))
    errors = text.insert(rom, font, script, pointers)
    if errors:
        sys.exit('\n'.join(errors) + '\n%d layout errors' % len(errors))
    if not a.no_graphics:
        import graphics
        graphics.insert(rom, font, a.lang)

    name = os.path.join(a.out, NAMES[a.lang])
    os.makedirs(a.out, exist_ok=True)
    with open(name + '.gba', 'wb') as f:
        f.write(rom.data)
    with open(name + '.bps', 'wb') as f:
        f.write(bps.create(original, bytes(rom.data)))
    print('%d messages, %d KB of free space left' % (len(script), (len(rom.data) - rom.free) >> 10))


if __name__ == '__main__':
    main()
