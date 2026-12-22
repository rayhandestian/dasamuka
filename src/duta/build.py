"""Class files and pictures for the envoy."""
from art import portrait
from art.pen import oval, poly, shift
from art.puppet import Drawing, frontal, letter
from forge import jvm, png


def door(width):
    """The part of the portrait round the door, with another letter on it.
    Returns (x, y, png file)."""
    k = width / 1600
    x0, y0, x1, y1 = 750, 830, 850, 915
    return int(x0 * k), int(y0 * k), picture(*portrait.part(x0, y0, x1, y1, k, 'dha'))


def picture(pal, rows):
    return png.header(len(rows[0]), len(rows)) + png.chunk(b'PLTE', pal) + png.image(rows) + png.END


def face():
    """One face at rest, for a map: 128 by 128. His letter shines through the
    log that he is stuck in."""
    d = Drawing()
    d.leather(poly([(61, 90), (67, 90), (66, 112), (62, 112)]))
    d.place(frontal(), shift(64, 31, 0.8))
    d.leather(poly([(-1, 108), (129, 108), (129, 129), (-1, 129)]))
    d.cut(letter('dha', 64, 118.5, 13))
    for x in (14, 34, 94, 114):
        d.gold(oval(x, 118.5, 2))
    return picture(*portrait.lit(d, 128, 128, 64, 56, 86))


def build(read, width):
    x, y, patch = door(width)
    text = read('duta/duta.j').decode().replace('DOOR_X', str(x)).replace('DOOR_Y', str(y))
    out = {name + '.class': data for name, data in jvm.assemble(text).items()}
    out['duta/door.png'] = patch
    out['duta/map.png'] = face()
    return out
