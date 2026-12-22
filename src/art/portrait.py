"""The scene on the screen: giants on one side, monkeys on the other, the
mountain planted between them, and a lamp behind it all."""
from forge import raster

from .pen import exp, moved, poly, power, shape, shift, sqrt
from .aksara import glyph
from .puppet import Drawing, giant, monkey, mountain

# how much light each material lets through, and how far it is dyed
MATERIAL = {'leather': (9, 0), 'skin': (158, 255), 'gold': (122, 80), 'pale': (216, 26), 'cut': (255, 0),
            'mark': (112, 80)}

# palette: four ramps, by how red the light has become
RAMPS = ((0, 152), (80, 40), (168, 16), (255, 48))


def _shade(v, dye):
    """Colour of lamplight of strength v (0-1), dyed by dye (0-1)."""
    r = sqrt(v)
    amber = (min(1.0, 1.16 * r * (0.25 + 0.75 * r) + 0.10 * r), min(1.0, 0.86 * v * (0.42 + 0.58 * r) + 0.10 * v),
             min(1.0, 0.62 * v * v * (0.3 + 0.7 * v) + 0.03 * v))
    red = (min(1.0, 0.98 * r * (0.3 + 0.7 * r)), 0.24 * v * r, 0.13 * v * r)
    return tuple(int(255 * (p * (1 - dye) + q * dye) + 0.5) for p, q in zip(amber, red))


def palette(ramps=RAMPS):
    out = b''
    for dye, n in ramps:
        for i in range(n):
            out += bytes(_shade(i / (n - 1), dye / 255))
    return out


def tables(ramps):
    """One 256-entry table per ramp: strength -> palette index; and dye -> ramp."""
    to_index, base = [], 0
    for _, n in ramps:
        to_index.append(bytes(base + (v * (n - 1) + 127) // 255 for v in range(256)))
        base += n
    nearest = [min(range(len(ramps)), key=lambda k: abs(ramps[k][0] - d)) for d in range(256)]
    return to_index, nearest


LOG = 936


def scene(name=True, sign='sa'):
    """The whole picture in units: 1600 by 1000."""
    d = Drawing()
    # the armies, the far ones first
    for x, y, s in ((78, 924, 1.38), (268, 918, 1.12), (424, 928, 0.84)):
        rods(d, x, y, s, 1, giant())
    for x, y, s in ((1528, 924, 1.42), (1358, 916, 1.15), (1200, 928, 0.95)):
        rods(d, x, y, s, -1, monkey(s < 1))
    d.place(mountain(sign), shift(800, 40, 0.9))
    # the banana trunk that holds them up
    d.leather(shape([(-10, LOG + 2), (400, LOG - 3), (800, LOG), (1200, LOG - 3), (1610, LOG + 2)],
                    [(1610, LOG + 2), (1610, 1010)], [(1610, 1010), (-10, 1010)], [(-10, 1010), (-10, LOG + 2)]))
    if not name:
        return d
    # his name, cut into it
    x = 800 - 105
    for name in ('da', 'sa', 'ma', 'ka'):
        width, path = glyph(name)
        k = 0.041
        d.append(('mark', moved(path, shift(x, 957, k))))
        x += width * k
        if name == 'ma':
            d.append(('mark', moved(glyph('u')[1], shift(x, 957, k))))
    return d


def rods(d, x, y, s, face, puppet):
    """A puppet with the rods that hold it: one up the middle, one to each hand."""
    m = (-s, 0.0, 0.0, s, x, y) if face > 0 else shift(x, y, s)
    d.leather(moved(poly([(-4, -110), (4, -110), (3, 60), (-3, 60)]), m))
    d.place(puppet, m)


def picture(width=1600, height=1000, ramps=RAMPS, name=True, dither=True, sign='sa'):
    """(palette, rows of indices) of the whole scene."""
    k = width / 1600
    return lit(scene(name, sign), width, height, 800 * k, 430 * k, 960 * k, k, ramps, dither)


def part(x0, y0, x1, y1, scale, sign):
    """The same for a rectangle of it, given in units, at scale pixels to the
    unit. With sign on the door."""
    d = Drawing()
    d.place(scene(False, sign), shift(-x0, -y0))
    return lit(d, int((x1 - x0) * scale), int((y1 - y0) * scale), (800 - x0) * scale, (430 - y0) * scale, 960 * scale, scale)


def lit(drawing, width, height, cx, cy, reach, scale=1.0, ramps=RAMPS, dither=True, floor=None):
    """Hold a drawing in front of a lamp at (cx, cy). floor(y) is the least light that
    a row gets."""
    light = raster.canvas(width, height, 255)
    dye = raster.canvas(width, height, 0)
    m = shift(0, 0, scale)
    for material, path in drawing:
        a, b = MATERIAL[material]
        rows = raster.spans(path, m, width, height)
        raster.paint(light, rows, a)
        raster.paint(dye, rows, b)
    steps = 4096
    glow = []
    for i in range(steps):
        q = i / (steps - 1) * 2.2
        glow.append(int(4095 * (0.90 * exp(-2.0 * q) + 0.08 * exp(-15 * q)) + 0.5))
    fine = (steps - 1) / 2.2 / (reach * reach)
    to_index, nearest = tables(ramps)
    n = ramps[0][1]
    # open screen gets its own tables, one per cell of a 4 by 4 dither
    order = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5) if dither else (7,) * 16
    bare = [bytes(min(n - 1, (e * (n - 1) * 32 + (2 * t + 1) * 4095) // (32 * 4095)) for e in range(4096)) for t in order]
    dim = [bytes((e * v + 127) // 255 for e in range(256)) for v in range(256)]
    across = [power(x + 0.5 - cx, 2) * fine for x in range(width)]
    out = []
    for y in range(height):
        down = power(y + 0.5 - cy, 2) * 1.45 * fine
        shine = [glow[min(steps - 1, int(q + down))] for q in across]
        if floor:
            least = int(4095 * floor(y))
            shine = [max(least, e) for e in shine]
        four = bare[y % 4 * 4:y % 4 * 4 + 4] * (width // 4 + 1)
        line = bytearray([t[e] for t, e in zip(four, shine)])
        reds = dye[y]
        for x, v in enumerate(light[y]):
            if v != 255:
                line[x] = to_index[nearest[reds[x]]][dim[v][shine[x] >> 4]]
        out.append(bytes(line))
    return palette(ramps), out
