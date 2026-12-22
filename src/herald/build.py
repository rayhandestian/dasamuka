"""The herald: a face in a terminal, in 256 colours, two by two dots to a
character, and beside it what he has to say."""
from art import portrait
from art.aksara import glyph
from art.pen import moved, poly, shift
from art.puppet import Drawing, frontal
from forge import raster

COLUMNS, LINES = 44, 23

SAYS = """
{b}DASAMUKA{n}
the king who has ten faces

You woke the seventh, the herald.
My letter is PA:

{pa}

The others answer when you give
this same file another name:

{b}.png{n}   a portrait
{b}.html{n}  a stage
{b}.gb{n}    a game
{b}.pdf{n}   a booklet
{b}.epub{n}  a tale
{b}.iso{n}   a disc that starts a PC
{b}.jar{n}   a window, or a plugin
{b}.zip{n}   the workshop
{b}.py{n}    he who makes it all again
"""

BLOCKS = ' ▘▝▀▖▌▞▛▗▚▐▜▄▙▟█'       # bit 0 top left, 1 top right, 2 and 3 below


# the colours of a 256-colour terminal that are used, by number
PENS = {16: (0, 0, 0), 52: (95, 0, 0), 88: (135, 0, 0), 124: (175, 0, 0), 160: (215, 0, 0), 130: (175, 95, 0),
        172: (215, 135, 0), 214: (255, 175, 0), 221: (255, 215, 95), 229: (255, 255, 175)}


def far(a, b):
    r, g, blue = a[0] - b[0], a[1] - b[1], a[2] - b[2]
    return 3 * r * r + 6 * g * g + blue * blue


def picture():
    """Two dots to a column and two to a line, twice as high as they are wide."""
    k = 8
    d = Drawing()
    w, h = COLUMNS * k, LINES * 2 * k
    d.leather(poly([(w / 2 - 9, h * 0.8), (w / 2 + 9, h * 0.8), (w / 2 + 7, h), (w / 2 - 7, h)]))
    d.place(frontal(False), shift(w / 2, h * 0.25, w / 126))
    d.leather(poly([(-9, h - 2 * k), (w + 9, h - 2 * k), (w + 9, h + 9), (-9, h + 9)]))
    pal, rows = portrait.lit(d, w, h, w / 2, h * 0.46, h * 0.75, dither=False)
    out = []
    for y in range(0, h, k):
        line = []
        for x in range(0, w, k // 2):
            sums = [0, 0, 0]
            for v in range(y, y + k):
                for u in rows[v][x:x + k // 2]:
                    for c in range(3):
                        sums[c] += pal[u * 3 + c]
            line.append(tuple(min(255, s * 2 * 5 // (k * k * 4)) for s in sums))
        out.append(line)
    return out


def paint(dots):
    """Lines of text for a terminal."""
    grain = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)
    pens = []
    for y, line in enumerate(dots):
        half = [min(PENS, key=lambda p: far(PENS[p], [v + (grain[y % 4 * 4 + x % 4] - 7.5) * v / 30 for v in c]))
                for x, c in enumerate(line[:COLUMNS])]
        pens.append(half + half[::-1])
    out = []
    for y in range(0, len(dots), 2):
        line, was = '', (None, None)
        for x in range(0, len(dots[0]), 2):
            four = [pens[y][x], pens[y][x + 1], pens[y + 1][x], pens[y + 1][x + 1]]
            here = sorted(set(four))
            pairs = [(a, b) for i, a in enumerate(here) for b in here[i:]] if len(here) > 1 else [(here[0], here[0])]

            def cost(pair):
                return sum(min(far(PENS[pair[0]], PENS[c]), far(PENS[pair[1]], PENS[c])) for c in four)
            fore, back = min(pairs, key=lambda p: (cost(p), p))
            mask = sum((far(PENS[fore], PENS[c]) < far(PENS[back], PENS[c])) << i for i, c in enumerate(four))
            if fore == back:
                mask, fore = 0, None
            if fore is not None and (fore == was[1] or back == was[0]):
                mask, fore, back = 15 - mask, back, fore        # saves a change of colours
            codes = []
            if fore is not None and fore != was[0]:
                codes.append('38;5;%d' % fore)
            if back != was[1]:
                codes.append('48;5;%d' % back)
            if codes:
                line += '\x1b[' + ';'.join(codes) + 'm'
            was = was[0] if fore is None else fore, back
            line += BLOCKS[mask]
        out.append(line + '\x1b[0m')
    return out


def sign(name, lines=4):
    """A letter in block characters."""
    width, path = glyph(name)
    k = 8
    h = lines * 2 * k
    w = int(width * h / 546) * 2
    columns = -(-w // (2 * k))
    spots = raster.canvas(columns * 2 * k, h)
    raster.fill(spots, moved(path, shift(0, h - 1, h / 546 * 2, h / 546)), shift(0, 0), 255)
    out = []
    for y in range(0, h, 2 * k):
        line = ''
        for x in range(0, columns * 2 * k, 2 * k):
            mask = 0
            for i, (u, v) in enumerate(((0, 0), (k, 0), (0, k), (k, k))):
                if sum(sum(row[x + u:x + u + k]) for row in spots[y + v:y + v + k]) > 128 * k * k:
                    mask |= 1 << i
            line += BLOCKS[mask]
        out.append(line)
    return out


def build():
    face = paint(picture())
    words = SAYS.strip('\n').format(b='\x1b[1m', n='\x1b[0m', pa='\n'.join(sign('pa'))).split('\n')
    words = [''] * ((len(face) - len(words)) // 2) + words
    words += [''] * (len(face) - len(words))
    text = '\n'.join(f + '  ' + w for f, w in zip(face, words))
    return ('#!/bin/sh\ntail -n +3 "$0";exit\n\x1b[H\x1b[2J' + text + '\n').encode()
