"""The boot program and the picture it unpacks."""
from art import portrait
from art.pen import moved, oval, shift, times
from art.puppet import DOOR, SEATS, letter
from forge import raster
from forge.deflate import tokens
from forge.x86 import Assembler

RAMPS = ((0, 140), (80, 36), (168, 16), (255, 48))
EYES, SIGN = 240, 250


def eyes():
    """For each of the ten, the middles of its eyes in the scene."""
    out = []
    for _, x, y, s in SEATS:
        spots = [(20, 44), (-20, 44)] if x == 0 else [(44, 49)]
        if x == 0:
            m = times(shift(x, y, s), shift(0, -45))
        elif x < 0:
            m = times(shift(x, y, s), shift(-51, -45))
        else:
            m = times((-s, 0, 0, s, x, y), shift(-51, -45))
        m = times(shift(800, 40, 0.9), m)
        out.append([(m[0] * a + m[2] * b + m[4], m[1] * a + m[3] * b + m[5]) for a, b in spots])
    return out


def picture():
    """(720 palette bytes in VGA's 6 bits, 64000 pixels, the door's colour)"""
    pal, rows = portrait.picture(320, 200, RAMPS, name=False, dither=False, sign=None)
    rows = [bytearray(r) for r in rows]
    k = 0.2
    for i, pair in enumerate(eyes()):
        for x, y in pair:
            mask = raster.canvas(320, 200)
            raster.fill(mask, oval(x * k, y * k, 2.5, 1.9), shift(0, 0), 255)
            for v, row in enumerate(mask):
                for u, c in enumerate(row):
                    if c > 100:
                        rows[v][u] = EYES + i
            rows[int(y * k)][int(x * k)] = 0
    # the letter on the door: the same colour as the door, at first
    mask = raster.canvas(320, 200)
    raster.fill(mask, moved(letter('ra', *DOOR), shift(800 * k, 40 * k, 0.9 * k)), shift(0, 0), 255)
    door = None
    for v, row in enumerate(mask):
        for u, c in enumerate(row):
            if c > 110:
                door = rows[v][u] if door is None else door
                rows[v][u] = SIGN
    six = bytes(c >> 2 for c in pal[:720])
    return six, b''.join(rows), six[door * 3:door * 3 + 3]


def pack(data):
    out = bytearray()
    plain = bytearray()

    def flush():
        while plain:
            n = min(128, len(plain))
            out.append(n - 1)
            out.extend(plain[:n])
            del plain[:n]
    for t in tokens(data, 64, 130):
        if t < 256:
            plain.append(t)
            continue
        n, d = t >> 16, t & 65535

        flush()
        while n > 0:
            k = min(n, 130)
            if 0 < n - k < 3:
                k = n - 3
            out.append(k + 125)
            out += d.to_bytes(2, 'little')
            n -= k
    flush()
    return bytes(out)


SECTOR = 28                     # of the disc, where layout.py puts this


def build(read):
    pal, pixels, door = picture()
    blobs = {'palette': pal, 'picture': pack(pixels), 'door': door, 'packet': bytes(16)}
    text = read('boot/boot.asm').decode()
    size = len(Assembler(blobs).run(text, 0x7c00))
    # what the BIOS wants to know: how many sectors, to where, from where
    blobs['packet'] = b'\x10\0' + b''.join(v.to_bytes(2, 'little') for v in (-(-size // 2048), 0, 0x7c0, SECTOR, 0, 0, 0))
    return Assembler(blobs).run(text, 0x7c00)
