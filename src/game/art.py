"""Turn the drawings in tiles.txt, font.txt and logo.txt into Game Boy tiles."""
from art.aksara import ORDER, glyph
from forge import raster

SHADE = {'.': 0, '-': 1, '+': 2, '#': 3}


def pack(rows, w, h):
    """Rows of shade numbers to 16-byte tiles, left to right, top to bottom."""
    out = bytearray()
    for ty in range(h):
        for tx in range(w):
            for y in range(8):
                px = rows[ty * 8 + y][tx * 8:tx * 8 + 8]
                lo = hi = 0
                for v in px:
                    lo = lo << 1 | v & 1
                    hi = hi << 1 | v >> 1
                out += bytes((lo, hi))
    return bytes(out)


def drawings(text):
    """{name: (width, height, rows)}"""
    out, name = {}, None
    for line in text.split('\n'):
        if line.startswith(';') or not line.strip():
            continue
        if line[0] == '@':
            name, w, h = line[1:].split()[:3]
            out[name] = (int(w), int(h), [])
        else:
            w, h, rows = out[name]
            rows.append([SHADE[c] for c in line.ljust(w * 8, '.')])
    for name, (w, h, rows) in out.items():
        assert len(rows) == h * 8 and all(len(r) == w * 8 for r in rows), name
    return out


def tiles(text):
    return {n: pack(rows, w, h) for n, (w, h, rows) in drawings(text).items()}


def font(text):
    """[(character, 16-byte tile)], ink in the darkest shade."""
    out, names, rows = [], '', []
    for line in text.split('\n') + ['= ']:
        if line.startswith('= '):
            for k, ch in enumerate(names):
                cell = [[0] * 8] + [[0] + [3 if c == '#' else 0 for c in r[k * 7:k * 7 + 6]] + [0] for r in rows]
                out.append((ch, pack(cell, 1, 1)))
            names, rows = line[2:], []
        elif line and line[0] != ';':
            rows.append(line)
    return out


def logo(text):
    """Six letters, 2 by 2 tiles each; the ink gets lighter towards the top."""
    lines = [r for r in text.split('\n') if r and r[0] != ';']
    out = b''
    for k in range(6):
        rows = []
        for y, r in enumerate(lines):
            cell = r[k * 18:k * 18 + 16]
            under = lines[y + 1][k * 18:k * 18 + 16] if y + 1 < 16 else '.' * 16
            rows.append([0 if c != '#' else 2 if u != '#' or y % 4 == 3 and y > 8 else 3 for c, u in zip(cell, under)])
        out += pack(rows, 2, 2)
    return out


def letters():
    """The twenty aksara, 3 by 2 tiles each, drawn from the outlines."""
    out = b''
    for name in ORDER:
        width, path = glyph(name)
        big = raster.canvas(24 * 4, 16 * 4)
        kx = min(0.0205, 23.0 / width) * 4
        raster.fill(big, path, (kx, 0, 0, 0.0215 * 4, (24 * 4 - width * kx) / 2, 14.0 * 4), 255)
        rows = []
        for y in range(16):
            row = []
            for x in range(24):
                s = sum(big[y * 4 + j][x * 4 + i] for i in range(4) for j in range(4)) / 4080
                row.append(3 if s > 0.52 else 0)
            rows.append(row)
        out += pack(rows, 3, 2)
    return out
