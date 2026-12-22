"""The mountain with ten faces in it.

Coordinates: x from -330 to 330 with 0 down the middle, y from 0 at the tip to
1000 at the foot. Four materials:

    leather  opaque
    skin     painted thin, the lamp shines through it red
    gold     leaf on parchment, the lamp shines through it brown
    pale     thinner still, for the white monkey
    cut      a hole
"""
from .aksara import glyph
from .pen import (PI, cos, sin, curve, flat, length, mirror, moved, oval, petal, poly, scroll, shape, shift, sqrt,
                  stroke, taper, times, walk)


class Drawing(list):
    """(material, path) in painting order."""

    def leather(self, *paths):
        self.extend(('leather', p) for p in paths)

    def skin(self, *paths):
        self.extend(('skin', p) for p in paths)

    def gold(self, *paths):
        self.extend(('gold', p) for p in paths)

    def pale(self, *paths):
        self.extend(('pale', p) for p in paths)

    def cut(self, *paths):
        self.extend(('cut', p) for p in paths)

    def place(self, other, matrix):
        self.extend((m, moved(p, matrix)) for m, p in other)


def beads(line, spacing, r, start=None):
    n = length(line)
    start = spacing / 2 if start is None else start
    k = max(1, int((n - 2 * start) / spacing + 0.5))
    step = (n - 2 * start) / k
    out = []
    for x, y, _, _ in walk(line, step * 0.99999, start):
        out += oval(x, y, r)
    return out


def dashes(line, long, gap, width):
    out = []
    n = length(line)
    k = max(1, int(n / (long + gap)))
    step = n / k
    fine = walk(line, step / 6 * 0.99999)
    for i in range(k):
        seg = fine[i * 6:i * 6 + 6]
        if len(seg) < 3:
            continue
        a = [(x + s * width / 2, y - c * width / 2) for x, y, c, s in seg]
        b = [(x - s * width / 2, y + c * width / 2) for x, y, c, s in seg]
        out += shape(a, b[::-1])
    return out


def offset(line, d):
    """Points moved to the right of the direction of travel by d."""
    out = []
    n = len(line)
    for i, (x, y) in enumerate(line):
        x0, y0 = line[max(0, i - 1)]
        x1, y1 = line[min(n - 1, i + 1)]
        dx, dy = x1 - x0, y1 - y0
        q = sqrt(dx * dx + dy * dy) or 1.0
        out.append((x - dy / q * d, y + dx / q * d))
    return out


# ---------------------------------------------------------------- the faces

def profile():
    """A face looking left, in a box of about 100 by 110."""
    d = Drawing()
    head = shape(
        [(63, 27), (50, 33), (38, 38), (27, 41), (15, 38), (5, 41), (2, 48), (7, 54), (17, 57), (25, 59)],
        [(25, 59), (18, 62), (10, 64), (6, 69)],
        [(6, 69), (18, 71), (30, 72), (38, 74)],
        [(38, 74), (30, 78), (20, 79), (12, 82)],
        [(12, 82), (16, 90), (26, 95), (42, 97), (60, 93), (74, 84), (84, 70), (88, 54), (86, 40), (78, 30)],
    )
    # everything sits on a dark shape a little larger than itself
    back = shape(
        [(60, 18), (46, 28), (36, 33), (27, 36), (14, 32), (1, 35), (-4, 48), (2, 58), (14, 62)],
        [(14, 62), (2, 66), (1, 74), (16, 77)],
        [(16, 77), (7, 80), (6, 86), (14, 96), (28, 101), (44, 103), (64, 99), (80, 89), (92, 73), (97, 54),
         (95, 38), (84, 24)],
    )
    # hair at the nape, in curls
    for x, y, r in ((95, 78, 9), (100, 62, 9), (101, 46, 8), (86, 92, 8), (74, 101, 7)):
        d.leather(oval(x, y, r))
        d.cut(scroll(x, y, r * 0.62, 2.5, 1.1, 1, 1.5))
    d.leather(back)
    d.skin(head)
    # crown: three steps leaning back, a leaf in front, a bird's head behind
    crown = shape([(38, 34), (36, 22), (44, 10), (58, 2), (72, -12), (92, -22)],
                  [(92, -22), (88, -10), (94, 4), (102, 18), (100, 34)],
                  [(100, 34), (80, 26), (60, 25), (38, 34)])
    d.leather(crown)
    d.gold(shape([(47, 19), (58, 9), (74, 7), (90, 15), (94, 26)], [(94, 26), (78, 19), (62, 18), (47, 25)]))
    d.gold(shape([(64, 1), (76, -10), (86, -16)], [(86, -16), (84, -6), (87, 5)], [(87, 5), (76, 0), (64, 1)]))
    d.cut(beads(flat(curve([(44, 29), (60, 22), (80, 23), (97, 31)])), 5.2, 1.5))
    d.cut(beads(flat(curve([(62, 5), (76, 2), (90, 10)])), 4.6, 1.2))
    d.leather(beads(flat(curve([(54, 17), (72, 12), (90, 20)])), 7, 1.7))
    # the leaf on the brow
    d.leather(petal(44, 32, 30, 8, 8, 7))
    d.gold(petal(43, 29, 33, 13, 4.5, 4))
    d.cut(petal(42, 27, 36, 17, 1.6))
    # brow, eye
    d.leather(stroke([(26, 41), (34, 35), (46, 34), (58, 38)], taper(6, 1, 1.5, 0.45)))
    d.leather(oval(45, 49, 12, 10.5))
    d.cut(oval(44, 49, 9, 7.6))
    d.leather(oval(41.5, 49.5, 4.2, 4.2))
    d.cut(oval(40.2, 48.2, 1.3))
    d.leather(stroke([(56, 50), (63, 53), (70, 51)], taper(3.2, 2, 0.5, 0.2)))
    # nose: nostril and the curl beside it
    d.leather(stroke([(7, 50), (12, 47), (19, 49), (23, 55)], taper(2.6, 0.6, 0.8)))
    d.leather(oval(9, 52, 2))
    d.leather(stroke([(27, 58), (32, 52), (31, 46)], taper(2.4, 0.8, 0.5)))
    # mouth: dark, then teeth, then two fangs
    d.leather(shape([(7, 69), (20, 70), (32, 71), (42, 72), (47, 69)], [(47, 69), (44, 77), (32, 80), (20, 80), (11, 82)],
                    [(11, 82), (14, 76), (7, 69)]))
    d.cut(*[poly([(x, 71 + (x - 10) * 0.05), (x + 4.2, 71.3 + (x - 10) * 0.05), (x + 3.6, 75.6), (x + 0.6, 75.4)])
            for x in (13, 18.2, 23.4, 28.6, 33.8)])
    d.cut(shape([(15, 81), (11, 72), (12, 62), (17, 55)], [(17, 55), (17, 64), (18, 73), (21, 80)]))
    d.cut(shape([(37, 75), (36, 82), (32, 88)], [(32, 88), (41, 84), (43, 76)]))
    # moustache, beard, cheek
    d.leather(stroke([(24, 62), (36, 63), (48, 60), (57, 63), (60, 70), (55, 74)], taper(4.6, 1, 1, 0.35)))
    d.leather(stroke([(20, 90), (34, 89), (48, 86), (58, 79)], taper(3.4, 0.6, 0.6)))
    for i in range(6):
        t = i / 5
        d.leather(petal(20 + 34 * t, 95 + 2 * sin(PI * t), 16 + 40 * t, 107 + 3 * sin(PI * t), 2.6))
    # ear and its ornament
    d.leather(oval(78, 56, 9.5))
    d.gold(oval(78, 56, 7))
    d.cut(oval(78, 56, 3.4))
    d.leather(oval(78, 56, 1.4))
    for k in range(4):
        a = -0.2 - 0.42 * k
        d.leather(petal(78 + 8 * cos(a), 56 + 8 * sin(a), 78 + 27 * cos(a - 0.1), 56 + 27 * sin(a - 0.1), 3.6))
        d.cut(petal(78 + 11 * cos(a), 56 + 11 * sin(a), 78 + 21 * cos(a - 0.08), 56 + 21 * sin(a - 0.08), 1.1))
    return d


def frontal(fine=True):
    """A face looking straight out, x from -50 to 50, y from -25 to 100.
    Without the beads when it is meant to be small."""
    d = Drawing()

    def both(material, *paths):
        for p in paths:
            d.append((material, p))
            d.append((material, mirror(p)))

    # hair
    for x, y, r in ((49, 34, 8), (53, 48, 8.5), (52, 63, 8.5), (45, 77, 8), (35, 88, 7)):
        both('leather', oval(x, y, r))
        both('cut', scroll(x, y, r * 0.62, 0.4, 1.1, -1, 1.5))
    half = [(0, 14), (22, 15), (38, 22), (45, 36), (46, 52), (43, 66), (34, 80), (18, 91), (0, 95)]
    outer = [(x * 1.13 + (0 if x == 0 else 0.5), (y - 54) * 1.12 + 54) for x, y in half]
    d.leather(shape(outer, [(-x, y) for x, y in outer][::-1]))
    d.skin(shape(half, [(-x, y) for x, y in half][::-1]))
    # crown
    d.leather(shape([(-46, 27), (-44, 12), (-34, 2), (-20, -6), (-9, -18), (0, -34)],
                    [(0, -34), (9, -18), (20, -6), (34, 2), (44, 12), (46, 27)],
                    [(46, 27), (24, 21), (0, 19), (-24, 21), (-46, 27)]))
    d.gold(shape([(-38, 17), (-26, 7), (0, 3), (26, 7), (38, 17)], [(38, 17), (20, 12), (0, 10.5), (-20, 12), (-38, 17)]))
    d.gold(shape([(-19, -2), (-8, -13), (0, -25)], [(0, -25), (8, -13), (19, -2)], [(19, -2), (0, -5), (-19, -2)]))
    if fine:
        d.cut(beads(flat(curve([(-41, 21), (-22, 16.5), (0, 15), (22, 16.5), (41, 21)])), 5.4, 1.5))
        d.leather(beads(flat(curve([(-31, 12), (0, 6.5), (31, 12)])), 8, 1.7))
        d.cut(beads(flat(curve([(-24, 0.5), (0, -1.5), (24, 0.5)])), 5, 1.2))
    d.cut(petal(0, -8, 0, -20, 2.2))
    for x, a in ((30, 0.5), (41, 0.9)):
        both('leather', petal(x, 6 + (x - 30) * 0.7, x + 24 * sin(a), 6 - 26 * cos(a), 5))
        both('cut', petal(x + 5 * sin(a), 1 + (x - 30) * 0.6, x + 17 * sin(a), 6 - 18 * cos(a), 1.5))
    # leaf on the brow
    d.leather(petal(0, 33, 0, 12, 7))
    d.gold(petal(0, 30, 0, 16, 4))
    d.cut(petal(0, 28, 0, 19, 1.4))
    # brows and eyes
    both('leather', stroke([(5, 37), (13, 30), (26, 29), (37, 34), (41, 28)], taper(6.5, 2, 1, 0.4)))
    both('leather', oval(20, 44, 12.5, 11))
    both('cut', oval(20, 44, 9.4, 8))
    both('leather', oval(18.5, 45, 4.4))
    both('cut', oval(17, 43.4, 1.3))
    both('leather', stroke([(32, 46), (38, 49), (43, 46)], taper(3, 2, 0.5, 0.2)))
    # nose
    d.leather(shape([(-15, 62), (-13, 54), (-6, 52), (-4, 44)], [(-4, 44), (4, 44)], [(4, 44), (6, 52), (13, 54), (15, 62)],
                    [(15, 62), (8, 66), (0, 64), (-8, 66), (-15, 62)]))
    d.skin(shape([(-12, 61), (-10, 56), (-4.5, 54), (-2, 45)], [(-2, 45), (2, 45)], [(2, 45), (4.5, 54), (10, 56), (12, 61)],
                 [(12, 61), (7, 63.5), (0, 61), (-7, 63.5), (-12, 61)]))
    both('leather', oval(6.5, 60, 2.2, 1.8))
    # mouth
    d.leather(shape([(-36, 65), (-20, 70), (0, 69), (20, 70), (36, 65)], [(36, 65), (30, 78), (15, 86), (0, 87.5), (-15, 86), (-30, 78), (-36, 65)]))
    d.cut(*[poly([(x - 2.3, 71.2), (x + 2.3, 71.2), (x + 1.8, 76), (x - 1.8, 76)]) for x in (-15, -10, -5, 0, 5, 10, 15)])
    d.skin(shape([(-13, 82), (-6, 78.5), (0, 80), (6, 78.5), (13, 82)], [(13, 82), (0, 86), (-13, 82)]))
    both('cut', shape([(19, 71), (24, 71)], [(24, 71), (28, 64), (28, 56)], [(28, 56), (22, 62), (19, 71)]))
    both('cut', shape([(20, 72), (23, 80), (29, 84)], [(29, 84), (27, 77), (25, 72)]))
    # moustache, cheeks, beard
    both('leather', stroke([(9, 67), (20, 65), (31, 60), (39, 62), (41, 55)], taper(4.2, 1.5, 0.8, 0.35)))
    both('leather', scroll(37, 54, 4.6, 0.6, 1.0, 1, 1.7))
    for i in range(-3, 4):
        d.leather(petal(i * 7.5, 94 - abs(i) * 2.2, i * 9.5, 107 - abs(i) * 2.6, 2.8))
    # ear ornaments
    both('leather', oval(49, 50, 8))
    both('gold', oval(49, 50, 5.8))
    both('cut', oval(49, 50, 2.6))
    return d


# -------------------------------------------------------------- the mountain

RIM = [(0, 0), (3, 34), (11, 80), (34, 152), (82, 238), (143, 325), (205, 415), (262, 506), (302, 590),
       (320, 670), (314, 745), (284, 812), (244, 862), (214, 905), (206, 940), (212, 975), (222, 1000)]

# where the ten faces sit: (row, x, y, size); negative x looks left, 0 straight out
SEATS = [(1, 0, 318, 1.0),
         (2, -82, 457, 1.02), (2, 82, 457, 1.02),
         (3, -161, 601, 1.04), (3, 0, 603, 1.12), (3, 161, 601, 1.04),
         (4, -196, 743, 0.98), (4, -67, 748, 1.02), (4, 67, 748, 1.02), (4, 196, 743, 0.98)]


class Dice:
    """A small, dull, perfectly repeatable random number generator."""

    def __init__(self, seed):
        self.state = seed

    def __call__(self):
        self.state = self.state * 1103515245 + 12345 & 0x7fffffff
        return (self.state >> 8 & 0xffff) / 65536


def leaf(kind, d):
    """Leaves of unit length, pointing along +x."""
    if kind == 0:
        d.leather(petal(0, 0, 1, 0, 0.25))
        d.cut(petal(0.13, 0, 0.82, 0, 0.055))
    elif kind == 1:
        for a, n in ((0.62, 0.72), (-0.62, 0.72), (0, 1.0)):
            d.leather(petal(0, 0, n * cos(a), n * sin(a), 0.19 * n + 0.02))
        for a, n in ((0.62, 0.72), (-0.62, 0.72), (0, 1.0)):
            d.cut(petal(0.2 * cos(a), 0.2 * sin(a), n * 0.82 * cos(a), n * 0.82 * sin(a), 0.036))
    elif kind == 2:
        for s in (1, -1):
            d.leather(scroll(0.34, 0.26 * s, 0.26, PI * (0.5 - 0.0) * -s, 1.2, s, 0.1))
            d.leather(petal(0.0, 0.0, 0.3, 0.02 * s, 0.05))
        d.leather(petal(0.1, 0, 1, 0, 0.12))
        d.cut(petal(0.35, 0, 0.86, 0, 0.03))
    else:
        for k in range(7):
            a = 2 * PI * k / 7
            d.leather(petal(0.5 + 0.08 * cos(a), 0.08 * sin(a), 0.5 + 0.5 * cos(a), 0.5 * sin(a), 0.13))
        d.cut(oval(0.5, 0, 0.13))
        d.leather(oval(0.5, 0, 0.055))


def foliage(d, taken, free, seed=7):
    """Pack leaves into whatever room is left, the big ones first.

    taken is a raster, one byte per unit, nonzero where something already is."""
    from forge import raster
    height, width = len(taken), len(taken[0])
    dice = Dice(seed)
    probe = [(0.0, 0.0), (0.2, 0.14), (0.2, -0.14), (0.45, 0.2), (0.45, -0.2), (0.45, 0.0),
             (0.7, 0.14), (0.7, -0.14), (0.9, 0.05), (0.9, -0.05), (1.0, 0.0), (0.25, 0.0), (0.7, 0.0)]
    for size, step in ((58, 7), (48, 6), (39, 5), (31, 5), (25, 4), (20, 4), (15.5, 3), (12, 3), (9, 3)):
        y = 60.0
        while y < free:
            x = 0.0
            while x < width - 340:
                px, py = x + dice() * step, y + dice() * step
                # outward and upward, away from the root
                dx, dy = px * 0.95 + 6, (py - 980) * 0.62
                wob = (dice() - 0.5) * 1.3
                dx, dy = dx - dy * wob, dy + dx * wob
                n = sqrt(dx * dx + dy * dy)
                c, s = dx / n, dy / n
                grow = size + 2.5
                ok = True
                for u, v in probe:
                    qx = int(px + (u * grow - 1.5) * c - v * grow * s + 340)
                    qy = int(py + (u * grow - 1.5) * s + v * grow * c)
                    if not (340 <= qx < width and 0 <= qy < height) or taken[qy][qx]:
                        ok = False
                        break
                if ok:
                    roll = dice()
                    kind = (0 if size < 18 else 1 if roll < 0.42 else 2 if roll < 0.62 else 3 if roll < 0.7 else 0)
                    m = (size * c, size * s, -size * s, size * c, px, py)
                    one = Drawing()
                    leaf(kind, one)
                    d.place(one, m)
                    d.place([(a, mirror(moved(b, m))) for a, b in one], shift(0, 0))
                    g = grow + 1.5
                    raster.fill(taken, petal(0, 0, 1, 0, 0.29), (g * c, g * s, -g * s, g * c, px - 2 * c + 340, py - 2 * s), 255)
                x += step
            y += step


def occupied(d, width=680, height=1010):
    """Rasterise a drawing's outlines, one byte per unit."""
    from forge import raster
    grid = raster.canvas(width, height, 255)
    for material, path in d:
        raster.fill(grid, path, shift(340, 0), 0 if material == 'cut' else 255)
    return grid


def mountain(sign='sa'):
    """sign: the letter on the door, a different one in every face, or None."""
    d = Drawing()

    def both(material, *paths):
        for p in paths:
            d.append((material, p))
            d.append((material, mirror(p)))

    right = flat(curve(RIM), 4.0)
    # ---- the leather itself, with a frilled edge
    frill = []
    at = 30.0
    line = offset(right, -2.0)
    while True:
        spot = walk(line, 1e9, at)
        if not spot or spot[0][1] > 985:
            break
        r = min(5.2, 1.2 + at * 0.026)
        frill += oval(spot[0][0], spot[0][1], r)
        at += r * 1.66
    both('leather', frill)
    d.leather(shape([p for p in RIM], [(-x, y) for x, y in RIM][::-1]))

    def band(at, first=0, last=1010):
        return [p for p in offset(right, at) if p[0] > 3 and first <= p[1] <= last]

    # ---- the border: a slit, a row of beads, a slit, a row of flames
    both('cut', dashes(band(7.5, 60, 985), 27, 6, 2.3))
    both('cut', beads(band(15.5, 84, 985), 9.4, 2.7, 0))
    both('cut', dashes(band(23.5, 110, 985), 27, 6, 2.3))
    inner = band(54, 0, 822)
    for x, y, c, s in walk(band(28.5, 150, 985), 17.2):
        if y > 822:
            continue
        # pointing up the edge and inwards
        q = lambda u, v: (x - c * u - s * v, y - s * u + c * v)
        both('cut', shape([q(-10, 21), q(-9, 12), q(-1, 4), q(12, 2)], [q(12, 2), q(5, 9), q(4, 16), q(6, 21)],
                          [q(6, 21), q(-2, 19), q(-10, 21)]))
        both('leather', petal(*q(-5, 18), *q(3, 7), 1.7))

    # ---- the space inside
    foot = 826
    room = [p for p in inner if p[1] > 128]
    room = [(0.0, room[0][1] - 52)] + room + [(room[-1][0] - 6, foot)]
    d.cut(shape(room, [(-x, y) for x, y in room][::-1]))

    # ---- the tree
    d.leather(stroke([(0, foot + 4), (0, 640), (0, 420), (0, 250), (0, 150)], lambda t: 30 - 21 * t))
    for k in range(34):
        y = foot - 6 - k * 18.5
        w = 11.5 - k * 0.24
        if y > 205:
            d.cut(shape([(-w, y - 5), (0, y + 2), (w, y - 5)], [(w, y - 5), (w, y - 1.6), (0, y + 5.4), (-w, y - 1.6)],
                        [(-w, y - 1.6), (-w, y - 5)]))
    for points, w in (([(6, 815), (60, 822), (130, 822), (205, 812), (238, 790)], 11),
                      ([(5, 690), (60, 684), (120, 676), (190, 676), (246, 664)], 10),
                      ([(4, 540), (50, 532), (108, 526), (170, 528), (208, 512)], 9),
                      ([(3, 396), (40, 390), (84, 388), (128, 382)], 7.5)):
        both('leather', stroke(points, taper(w, w, 2.5, 0.05)))
        both('leather', scroll(points[-1][0] - 2, points[-1][1] - 10, 11, 1.3, 1.25, -1, 4))

    # ---- the ten
    faces = Drawing()
    side, front = profile(), frontal()
    for _, x, y, s in SEATS:
        if x < 0:
            faces.place(side, times(shift(x, y, s), shift(-51, -45)))
        elif x > 0:
            faces.place(side, times((-s, 0, 0, s, x, y), shift(-51, -45)))
        else:
            faces.place(front, times(shift(x, y, s), shift(0, -45)))

    # ---- leaves wherever there is room
    taken = occupied(d + faces)
    foliage(d, taken, foot)
    d.extend(faces)
    crown(d, both)
    gate(d, both, foot, sign)
    return d


def crown(d, both):
    """The bud at the top of the tree."""
    d.leather(shape([(0, 74), (7, 104), (17, 126), (16, 146), (0, 158)], [(0, 158), (-16, 146), (-17, 126), (-7, 104), (0, 74)]))
    d.gold(shape([(0, 92), (6, 114), (10, 130), (0, 146)], [(0, 146), (-10, 130), (-6, 114), (0, 92)]))
    d.cut(petal(0, 141, 0, 108, 2.4))


def letter(name, x, y, height):
    """A Javanese letter centred on (x, y)."""
    width, path = glyph(name)
    k = height / 546
    return moved(path, shift(x - width / 2 * k, y + height / 2, k))


DOOR = (0, 932, 39)         # middle and height of the letter on it


def gate(d, both, foot, sign):
    """The door at the foot of the mountain, its stairs, and the wings beside it."""
    d.cut(poly([(-206, foot + 9), (206, foot + 9), (206, foot + 12), (-206, foot + 12)]))
    both('cut', beads([(74, foot + 21), (196, foot + 21)], 10.5, 2.5))
    # wings: ranks of feathers, longest underneath, each with a slit
    for rank, (n, long, w, reach) in enumerate(((8, 124, 11, 1.2), (7, 92, 10, 1.15), (6, 60, 8.5, 1.1))):
        for k in range(n):
            t = k / (n - 1)
            a = 0.06 - reach * t
            x0, y0 = 62, 975 - 10 * t
            r = long * (1 - 0.26 * t)
            tip = (x0 + r * cos(a), y0 + r * sin(a) * 0.98)
            both('leather', petal(x0, y0, tip[0], tip[1], w))
            both('gold', petal(x0 + (tip[0] - x0) * 0.5, y0 + (tip[1] - y0) * 0.5, x0 + (tip[0] - x0) * 0.95, y0 + (tip[1] - y0) * 0.95, w * 0.42))
            both('cut', petal(x0 + (tip[0] - x0) * 0.6, y0 + (tip[1] - y0) * 0.6, x0 + (tip[0] - x0) * 0.9, y0 + (tip[1] - y0) * 0.9, 1.3))
    both('leather', oval(66, 972, 15))
    both('gold', oval(66, 972, 11))
    both('leather', scroll(66, 972, 8, 2.2, 1.2, 1, 3))
    # the house: a stepped roof, a door frame, and behind the door the light
    d.leather(shape([(-88, 878), (-60, 866), (-40, 846), (-24, 838), (0, 812)], [(0, 812), (24, 838), (40, 846), (60, 866), (88, 878)],
                    [(88, 878), (78, 890), (66, 888)], [(66, 888), (66, 970), (-66, 970), (-66, 888)], [(-66, 888), (-78, 890), (-88, 878)]))
    d.gold(shape([(-58, 872), (-36, 856), (-20, 846), (0, 826)], [(0, 826), (20, 846), (36, 856), (58, 872)], [(58, 872), (0, 866), (-58, 872)]))
    d.leather(stroke([(-34, 859), (0, 852), (34, 859)], 3))
    d.cut(petal(0, 846, 0, 831, 2.2))
    d.cut(beads(flat(curve([(-72, 881), (0, 875), (72, 881)])), 6.6, 1.9))
    d.cut(shape([(-46, 968), (-46, 906), (-30, 892), (0, 888), (30, 892), (46, 906), (46, 968)], [(46, 968), (-46, 968)]))
    if sign:
        d.leather(letter(sign, *DOOR))
    both('leather', oval(60, 898, 3), oval(60, 960, 3))
    both('cut', dashes([(56, 896), (56, 966)], 12, 5, 1.8))
    # stairs
    for k in range(4):
        w = 56 + 9 * k
        y = 968 + 8 * k
        d.leather(poly([(-w, y), (w, y), (w, y + 9), (-w, y + 9)]))
        d.cut(poly([(-w + 5, y + 2.4), (w - 5, y + 2.4), (w - 5, y + 4.4), (-w + 5, y + 4.4)]))


# ------------------------------------------------------------- the two armies
# Both face left and stand on (0, 0).

def limb(points, a, b):
    return stroke(points, lambda t: a + (b - a) * t)


def ring(x, y, r):
    return [('leather', oval(x, y, r)), ('gold', oval(x, y, r * 0.72)), ('cut', oval(x, y, r * 0.32))]


def monkey(white=False):
    """Hanoman, who is white, or one of his many cousins, who are not."""
    d = Drawing()
    coat = 'pale' if white else 'gold'
    # tail
    tail = [(30, -196), (84, -160), (126, -196), (122, -268), (106, -330), (124, -392), (164, -398)]
    d.leather(stroke(tail, taper(15, 13, 7, 0.1)))
    d.leather(scroll(164, -420, 22, PI / 2, 1.3, -1, 7))
    line = flat(curve(tail), 3)
    d.cut(beads(line[8:-8], 17, 1.9))
    # far arm, far leg
    d.leather(limb([(30, -298), (74, -262), (66, -204)], 15, 9))
    d.leather(limb([(66, -210), (58, -188), (40, -176)], 8, 3), limb([(66, -208), (52, -196), (34, -194)], 6, 2))
    d.leather(limb([(18, -150), (52, -84), (28, -14)], 30, 13))
    d.leather(shape([(38, -20), (30, -4), (-22, -3), (-30, -10)], [(-30, -10), (-8, -16), (18, -24), (38, -20)]))
    # near leg, lifted
    d.leather(limb([(-22, -152), (-84, -132), (-66, -48)], 31, 13))
    d.leather(shape([(-56, -52), (-62, -34), (-108, -30), (-116, -38)], [(-116, -38), (-94, -44), (-76, -56), (-56, -52)]))
    # body
    d.leather(shape([(-50, -304), (-30, -316), (8, -318), (42, -306)], [(42, -306), (34, -270), (20, -222)],
                    [(20, -222), (-24, -220)], [(-24, -220), (-40, -262), (-50, -304)]))
    d.append((coat, shape([(-38, -302), (-6, -310), (30, -302)], [(30, -302), (22, -262), (8, -232)], [(8, -232), (-16, -230)],
                          [(-16, -230), (-30, -264), (-38, -302)])))
    d.leather(stroke([(-36, -296), (-8, -276), (28, -294)], 5), stroke([(-8, -276), (-4, -232)], 4))
    d.extend(ring(-8, -272, 10))
    # the checked cloth
    cloth = shape([(-34, -232), (-4, -226), (30, -234)], [(30, -234), (66, -184), (52, -136)], [(52, -136), (10, -122), (-44, -130)],
                  [(-44, -130), (-56, -176), (-34, -232)])
    d.leather(cloth)
    for row in range(5):
        for col in range(6):
            if (row + col) % 2 == 0:
                y = -216 + row * 17
                x = -44 + col * 17 + row * 1.5
                if -50 + abs(row - 3) * 3 < x < 40 and not (row == 0 and (col == 0 or col == 5)):
                    d.cut(poly([(x + 1.5, y + 1), (x + 14.5, y + 2), (x + 14, y + 14.5), (x + 1, y + 13.5)]))
    d.leather(stroke([(-36, -230), (-4, -222), (32, -232)], 11))
    d.cut(beads(flat(curve([(-32, -229), (-4, -221.5), (28, -230)])), 7, 2))
    # sash
    d.leather(shape([(-20, -222), (-10, -180), (-24, -120), (-14, -96)], [(-14, -96), (4, -112), (6, -170), (0, -222)]))
    d.gold(petal(-8, -212, -12, -110, 5))
    # near arm, raised, with the long thumbnail
    d.leather(limb([(-42, -298), (-94, -268), (-118, -318)], 16, 9))
    for pts, a, b in (([(-117, -312), (-126, -340), (-120, -360)], 7, 2), ([(-117, -314), (-138, -334), (-140, -352)], 7, 2),
                      ([(-114, -312), (-146, -318), (-158, -330)], 7, 1.5), ([(-114, -308), (-104, -336), (-88, -352)], 7, 1.5)):
        d.leather(limb(pts, a, b))
    d.extend(ring(-97, -268, 9))
    d.extend(ring(-114, -303, 7.5))
    d.extend(ring(70, -258, 9))
    # head: neck, hair, muzzle
    d.leather(limb([(-4, -308), (-14, -336)], 30, 30))
    face = Drawing()
    face.leather(shape([(-40, -398), (-58, -390), (-68, -378), (-82, -374), (-94, -366), (-94, -354), (-84, -348)],
                    [(-84, -348), (-66, -346)], [(-66, -346), (-82, -340), (-88, -331), (-80, -318), (-60, -309), (-30, -310)],
                    [(-30, -310), (8, -328), (16, -362), (0, -392), (-22, -403), (-40, -398)]))
    face.append((coat, shape([(-44, -386), (-58, -381), (-68, -370), (-82, -367), (-88, -361), (-80, -354), (-64, -351)],
                          [(-64, -351), (-52, -342), (-68, -336), (-81, -332), (-74, -323), (-56, -316), (-36, -318)],
                          [(-36, -318), (-20, -334), (-20, -364), (-32, -384), (-44, -386)])))
    face.skin(shape([(-80, -345), (-66, -349), (-48, -346)], [(-48, -346), (-56, -336), (-78, -335)], [(-78, -335), (-80, -345)]))
    face.leather(stroke([(-84, -350), (-66, -350), (-50, -344), (-44, -336)], taper(3.4, 1.5, 1)),
              stroke([(-84, -334), (-68, -334), (-54, -340)], taper(3, 1.5, 1)))
    face.cut(*[poly([(x, -349.5), (x + 5, -349), (x + 4.2, -343.6), (x + 0.8, -343.6)]) for x in (-76, -70.4, -64.8, -59.2)])
    face.cut(petal(-76, -334, -81, -351, 2.8))
    face.leather(oval(-50, -367, 10.5, 9.5))
    face.cut(oval(-50.5, -367, 7.6, 6.8))
    face.leather(oval(-52.5, -366.5, 3.5))
    face.leather(stroke([(-66, -378), (-52, -383), (-37, -376)], taper(4.5, 1, 1)))
    face.leather(oval(-83, -362, 1.9))
    face.leather(stroke([(-40, -326), (-30, -336), (-28, -350)], taper(2.6, 0.6, 0.6)))
    for k in range(5):
        a = 1.75 + 0.33 * k
        face.leather(petal(-26 + 30 * cos(a), -346 + 32 * sin(a), -26 + 47 * cos(a + 0.12), -346 + 47 * sin(a + 0.12), 4.5))
    # a muzzle, not a snout
    pinch = lambda v: v if v > -46 else -46 + (v + 46) * 0.8
    for material, path in face:
        d.append((material, [[tuple(pinch(v) if i % 2 == 0 else v for i, v in enumerate(q)) for q in sub] for sub in path]))
    # crest and crown
    d.leather(scroll(-14, -424, 25, 2.3, 1.35, 1, 10))
    d.leather(shape([(-50, -390), (-40, -410), (-16, -414), (10, -396), (18, -372)], [(18, -372), (0, -382), (-24, -386), (-50, -390)]))
    d.cut(beads(flat(curve([(-42, -396), (-20, -400), (2, -390), (12, -378)])), 6.6, 1.9))
    d.leather(petal(-48, -386, -62, -414, 7))
    d.gold(petal(-49, -390, -58, -408, 3.6))
    d.leather(scroll(28, -360, 15, 3.4, 1.2, 1, 6))
    d.extend(ring(-4, -350, 9.5))
    for k in range(3):
        a = -0.5 - 0.5 * k
        d.leather(petal(-4 + 8 * cos(a), -350 + 8 * sin(a), -4 + 30 * cos(a), -350 + 30 * sin(a), 4.5))
        d.cut(petal(-4 + 12 * cos(a), -350 + 12 * sin(a), -4 + 24 * cos(a), -350 + 24 * sin(a), 1.4))
    return d


def giant():
    """A giant of Alengka."""
    d = Drawing()
    # the winged halo on his back
    d.leather(shape([(20, -230), (78, -250), (122, -310), (128, -390), (96, -452)], [(96, -452), (92, -400), (66, -360)],
                    [(66, -360), (30, -320), (20, -230)]))
    for k in range(6):
        t = k / 5
        x, y = 44 + 58 * t, -262 - 132 * t
        d.cut(petal(x, y, x + 16 - 24 * t, y - 38 - 8 * t, 5))
    d.leather(scroll(112, -276, 20, 3.6, 1.3, 1, 7), scroll(128, -330, 18, 3.4, 1.3, 1, 6), scroll(126, -384, 16, 3.2, 1.3, 1, 6))
    # far arm and leg
    d.leather(limb([(56, -322), (112, -270), (84, -200)], 27, 14))
    d.leather(limb([(84, -206), (66, -184), (44, -180)], 10, 4), limb([(84, -204), (62, -196), (44, -200)], 8, 3))
    d.leather(limb([(26, -160), (64, -92), (50, -18)], 48, 20))
    d.leather(shape([(66, -28), (56, -4), (-6, -2), (-16, -11)], [(-16, -11), (12, -19), (34, -34), (66, -28)]))
    # near leg
    d.leather(limb([(-28, -160), (-72, -96), (-62, -20)], 50, 20))
    d.leather(shape([(-46, -30), (-54, -4), (-116, -2), (-126, -11)], [(-126, -11), (-98, -19), (-78, -36), (-46, -30)]))
    # trunk
    d.leather(shape([(-72, -326), (-40, -346), (30, -348), (72, -330)], [(72, -330), (60, -270), (46, -208)],
                    [(46, -208), (-44, -200)], [(-44, -200), (-82, -240), (-72, -326)]))
    d.skin(shape([(-58, -318), (-20, -334), (36, -334), (58, -322)], [(58, -322), (48, -262), (34, -222)], [(34, -222), (-38, -214)],
                 [(-38, -214), (-66, -246), (-58, -318)]))
    d.leather(stroke([(-56, -312), (-6, -284), (54, -316)], 7), stroke([(-52, -300), (-6, -270), (50, -304)], 3))
    d.extend(ring(-6, -276, 13))
    d.leather(oval(-28, -240, 4))
    # cloth
    d.leather(shape([(-52, -216), (0, -208), (50, -220)], [(50, -220), (92, -172), (74, -118)], [(74, -118), (10, -98), (-70, -110)],
                    [(-70, -110), (-88, -166), (-52, -216)]))
    for row in range(4):
        for col in range(7):
            x = -66 + col * 21 + (row % 2) * 10.5
            y = -190 + row * 21
            if -72 + abs(row - 2) * 5 < x < 70 - abs(row - 1.5) * 4:
                d.gold(petal(x - 7, y, x + 7, y, 4.6), petal(x, y - 7, x, y + 7, 4.6))
    d.leather(stroke([(-52, -214), (0, -204), (50, -216)], 15))
    d.cut(beads(flat(curve([(-48, -213), (0, -203.5), (46, -215)])), 9, 2.7))
    d.leather(shape([(-24, -206), (-12, -150), (-32, -80), (-18, -54)], [(-18, -54), (6, -76), (10, -150), (4, -206)]))
    d.gold(petal(-9, -192, -15, -72, 7))
    # near arm with a club
    d.leather(limb([(-128, -300), (-168, -404)], 9, 26), oval(-169, -407, 16))
    d.cut(beads([(-138, -330), (-164, -396)], 13, 2.6))
    d.leather(limb([(-60, -316), (-112, -258), (-132, -312)], 29, 15))
    for k in range(4):
        d.leather(limb([(-124, -304 - k * 7), (-146, -308 - k * 7), (-150, -298 - k * 7)], 7, 4))
    d.extend(ring(-108, -262, 12))
    d.extend(ring(106, -268, 12))
    # head
    d.leather(limb([(0, -330), (-6, -364)], 56, 60))
    d.place(profile(), times(shift(-6, -400, 1.28), shift(-58, -52)))
    return d
