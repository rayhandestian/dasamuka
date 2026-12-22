"""Capital letters cut from leather.

They are 100 units high with their tops at y = 0. Thick strokes are pierced the
way a puppet is, by a row of holes that the light comes through.
"""
from .pen import curve, flat, length, moved, oval, petal, power, shape, shift, sqrt, stroke, taper, total, walk
from .puppet import Drawing

GAP, SPACE = 11, 34


def soft(x):
    """x to the three quarters: a quick start and a slow finish."""
    return sqrt(x * sqrt(x))


def flared(w, more, n=4):
    """Width of a stroke that opens out at both ends."""
    return lambda t: w + more * power(abs(2 * t - 1), n)


def pierced(points):
    """Dots, a leaf in the middle, dots."""
    out = []
    n = length(points)
    spots = walk(points, n / 200)
    leaf = [spots[86], spots[114]]
    out += petal(leaf[0][0], leaf[0][1], leaf[1][0], leaf[1][1], 3.6)
    for i in list(range(4, 80, max(8, int(200 * 7.2 / n)))) + list(range(196, 120, -max(8, int(200 * 7.2 / n)))):
        out += oval(spots[i][0], spots[i][1], 2.1)
    return out


def bar(points, width):
    return stroke(points, width, count=24)


def leg(points, width):
    """A stroke whose ends are level, however much it leans. The width is
    measured level as well."""
    line = flat(curve(points), 2.0)
    n = len(line) - 1
    left = [(x - width(i / n) / 2, y) for i, (x, y) in enumerate(line)]
    right = [(x + width(i / n) / 2, y) for i, (x, y) in enumerate(line)]
    return shape(left[::3] + left[-1:], right[::-3] + right[:1])


def stem(d, x=13, top=0, foot=100):
    d.leather(bar([(x, top), (x, (top + foot) / 2), (x, foot)], flared(23, 9)))
    d.cut(pierced([(x, top + 12), (x, foot - 12)]))


def thin(d, x, w=10):
    d.leather(bar([(x, 0), (x, 50), (x, 100)], flared(w, 9)))


def arm(d, x0, x1, y, rise=0):
    """A level stroke with a wedge at its far end, which hangs to one side."""
    s = 1 if x1 > x0 else -1
    d.leather(shape([(x0, y - 5), (x1 - s * 12, y - 4.5), (x1 + s * 2, y - 5 - max(0, -rise))],
                    [(x1 + s * 2, y - 5 - max(0, -rise)), (x1 - s * 1, y + 5 + max(0, rise))],
                    [(x1 - s * 1, y + 5 + max(0, rise)), (x1 - s * 9, y + 5), (x0, y + 5)]))


def bowl(d, points, w=26, holes=None):
    """A round stroke, thin where it begins and ends."""
    d.leather(stroke(points, lambda t: 11 + (w - 11) * (1 - power(2 * t - 1, 4))))
    if holes:
        d.cut(pierced(holes))


def _a(d):
    d.leather(leg([(41, -14), (27, 44), (6, 100)], lambda t: 3 + 8 * t + 13 * power(max(0, 2 * t - 1), 5)))
    d.leather(leg([(41, -14), (56, 40), (76, 100)], lambda t: 3 + 26 * soft(min(1, 2.6 * t)) + 9 * power(max(0, 2 * t - 1), 4)))
    d.leather(stroke([(20, 63), (42, 67), (64, 63)], 8))
    d.leather(petal(42, 66, 42, 85, 5.5))
    d.cut(petal(42, 69, 42, 80, 1.9))
    d.cut(pierced([(51, 22), (60, 54), (72, 89)]))
    return 86


def _b(d):
    stem(d)
    bowl(d, [(15, 5), (38, 5), (57, 13), (62, 26), (52, 40), (20, 46)], 19)
    bowl(d, [(20, 46), (54, 50), (70, 69), (60, 88), (38, 95), (15, 95)], 22, [(61, 58), (69, 71), (62, 83)])
    return 82


def _c(d):
    d.leather(stroke([(70, 22), (58, 7), (40, 3), (21, 16), (13, 50), (21, 84), (42, 97), (62, 92), (76, 74)],
                     lambda t: 8 + 18 * (1 - power(2 * t - 1, 2))))
    d.leather(oval(68, 24, 7.5))
    d.cut(oval(68, 24, 2.4))
    d.cut(pierced([(23, 18), (14, 50), (23, 82)]))
    return 80


def _d(d):
    stem(d)
    bowl(d, [(15, 5.5), (36, 6), (60, 16), (74, 50), (60, 84), (36, 94), (15, 94.5)], 26,
         [(60, 24), (71, 37), (74, 50), (71, 63), (60, 76)])
    return 87


def _e(d):
    stem(d)
    arm(d, 15, 60, 5, 10)
    arm(d, 20, 52, 48)
    arm(d, 15, 65, 95, -10)
    return 68


def _f(d):
    stem(d)
    arm(d, 15, 60, 5, 10)
    arm(d, 20, 52, 48)
    return 62


def _g(d):
    _c(d)
    d.leather(leg([(74, 56), (74, 78), (72, 94)], lambda t: 21 - 6 * t))
    d.leather(leg([(74, 54), (74, 60)], lambda t: 32))
    return 88


def _h(d):
    stem(d)
    stem(d, 75)
    d.leather(stroke([(18, 49), (44, 52), (70, 49)], 9))
    d.leather(petal(44, 50, 44, 70, 5.5))
    d.cut(petal(44, 54, 44, 65, 1.9))
    return 88


def _i(d):
    stem(d)
    return 26


def _j(d):
    d.leather(stroke([(27, 0), (27, 30), (27, 70), (22, 96), (4, 108)], lambda t: 24 - 15 * power(max(0, 2 * t - 1), 2) + 8 * power(max(0, 1 - 2 * t), 4)))
    d.leather(oval(5, 105, 7.5))
    d.cut(oval(5, 105, 2.4))
    d.cut(pierced([(27, 10), (27, 78)]))
    return 40


def _k(d):
    stem(d)
    d.leather(leg([(78, 0), (54, 28), (20, 62)], lambda t: 15 + 11 * power(max(0, 1 - 2 * t), 4)))
    d.leather(leg([(43, 36), (57, 64), (80, 100)], lambda t: 4 + 29 * soft(min(1, 2.4 * t)) + 7 * power(max(0, 2 * t - 1), 4)))
    d.cut(pierced([(46, 52), (74, 91)]))
    return 92


def _l(d):
    stem(d)
    arm(d, 15, 62, 95, -10)
    return 65


def _m(d):
    d.leather(leg([(14, 0), (10, 50), (6, 100)], flared(10, 10)))
    d.leather(leg([(17, 0), (33, 42), (52, 90)], lambda t: 26 + 4 * power(1 - t, 6) - 24 * power(t, 5)))
    d.leather(leg([(90, 0), (72, 42), (52, 90)], lambda t: 14 - 11 * power(t, 2)))
    stem(d, 97)
    d.cut(pierced([(23, 16), (46, 74)]))
    return 113


def _n(d):
    thin(d, 9)
    d.leather(leg([(13, 0), (42, 46), (74, 104)], lambda t: 28 - 21 * power(t, 5)))
    thin(d, 77)
    d.cut(pierced([(24, 18), (62, 80)]))
    return 86


def _o(d):
    for s in (-1, 1):
        d.leather(stroke([(47 - s * 6, 3.5), (47 + s * 20, 13), (47 + s * 33, 50), (47 + s * 20, 87), (47 - s * 6, 96.5)],
                         lambda t: 8 + 19 * (1 - power(2 * t - 1, 2))))
        d.cut(pierced([(47 + s * 25, 22), (47 + s * 33, 50), (47 + s * 25, 78)]))
    return 94


def _p(d):
    stem(d)
    bowl(d, [(15, 5), (40, 5), (62, 15), (67, 32), (56, 50), (20, 57)], 22, [(60, 17), (66.5, 32), (59, 46)])
    return 78


def _q(d):
    _o(d)
    d.leather(stroke([(48, 82), (62, 98), (84, 112), (104, 108)], taper(15, 3, 3, 0.4)))
    return 98


def _r(d):
    stem(d)
    bowl(d, [(15, 5), (40, 5), (60, 14), (64, 29), (53, 45), (20, 51)], 20)
    d.leather(leg([(36, 46), (55, 70), (76, 100)], lambda t: 4 + 29 * soft(min(1, 2.4 * t)) + 7 * power(max(0, 2 * t - 1), 4)))
    d.cut(pierced([(44, 57), (70, 91)]))
    return 86


def _s(d):
    d.leather(stroke([(66, 24), (56, 8), (36, 3), (17, 12), (13, 28), (24, 42), (44, 52), (60, 64), (62, 80), (46, 95), (24, 97), (8, 86), (3, 70)],
                     lambda t: 7 + 19 * (1 - power(2 * t - 1, 2))))
    d.leather(oval(64, 24, 7.5), oval(5, 72, 7.5))
    d.cut(oval(64, 24, 2.4), oval(5, 72, 2.4))
    d.cut(pierced([(18, 16), (15, 28), (25, 41), (45, 52), (59, 64), (60, 78), (54, 86)]))
    return 78


def _t(d):
    stem(d, 40)
    arm(d, 42, 76, 5, 12)
    arm(d, 38, 4, 5, 12)
    return 80


def _u(d):
    d.leather(stroke([(13, 0), (13, 30), (14, 66), (24, 90), (44, 97), (64, 90), (73, 66), (74, 30), (75, 0)],
                     lambda t: (24 - 13 * min(1, max(0, (t - 0.3) / 0.4))) + 9 * power(abs(2 * t - 1), 14), count=48))
    d.cut(pierced([(13, 10), (13.5, 66)]))
    return 88


def _v(d):
    d.leather(leg([(14, 0), (28, 50), (43, 106)], lambda t: 28 + 6 * power(1 - t, 6) - 25 * power(t, 4)))
    d.leather(leg([(77, 0), (60, 50), (43, 106)], lambda t: 12 + 9 * power(1 - t, 6) - 9 * power(t, 3)))
    d.cut(pierced([(17.5, 14), (34, 74)]))
    return 86


def _w(d):
    for x in (0, 48):
        part = Drawing()
        _v(part)
        d.place(part, shift(x, 0))
    return 134


def _x(d):
    d.leather(leg([(16, 0), (42, 50), (70, 100)], lambda t: 28 + 8 * power(abs(2 * t - 1), 5)))
    d.leather(leg([(74, 0), (44, 50), (10, 100)], lambda t: 13 + 9 * power(abs(2 * t - 1), 5)))
    d.cut(pierced([(22, 12), (64, 89)]))
    return 86


def _y(d):
    d.leather(leg([(15, 0), (30, 32), (45, 62)], lambda t: 28 + 6 * power(1 - t, 6) - 6 * t))
    d.leather(leg([(78, 0), (62, 32), (45, 62)], lambda t: 13 + 9 * power(1 - t, 6)))
    d.leather(bar([(44, 48), (44, 74), (44, 100)], lambda t: 23 + 9 * power(max(0, 2 * t - 1), 4)))
    d.cut(pierced([(20, 12), (36, 46)]))
    return 88


def _z(d):
    arm(d, 68, 8, 5, 12)
    d.leather(leg([(62, 0), (40, 48), (16, 100)], lambda t: 28))
    arm(d, 12, 72, 95, -12)
    d.cut(pierced([(57, 14), (22, 86)]))
    return 78


def _0(d):
    _o(d)
    return 94


def _1(d):
    stem(d, 30)
    d.leather(shape([(32, 0), (18, 14), (2, 20)], [(2, 20), (4, 27)], [(4, 27), (20, 24), (32, 22)]))
    return 44


def _2(d):
    d.leather(stroke([(7, 28), (14, 9), (34, 2), (55, 12), (57, 34), (37, 64), (8, 95)], lambda t: 7 + 16 * (1 - power(2 * t - 1.0, 2))))
    d.leather(oval(8, 28, 7.5))
    d.cut(oval(8, 28, 2.4))
    arm(d, 4, 68, 95, -12)
    return 72


def _3(d):
    d.leather(stroke([(6, 22), (18, 5), (40, 2), (56, 18), (46, 38), (22, 45)], lambda t: 7 + 13 * (1 - power(2 * t - 1, 2))))
    d.leather(stroke([(22, 45), (50, 49), (62, 70), (48, 93), (22, 98), (4, 80)], lambda t: 7 + 16 * (1 - power(2 * t - 1, 2))))
    d.leather(oval(7, 22, 7), oval(5, 80, 7.5))
    d.cut(oval(7, 22, 2.2), oval(5, 80, 2.4))
    return 72


def _4(d):
    stem(d, 54)
    d.leather(leg([(48, 0), (28, 34), (6, 68)], lambda t: 13))
    d.leather(bar([(2, 69), (38, 69), (76, 69)], 11))
    return 78


def _5(d):
    d.leather(leg([(16, 0), (14, 22), (10, 46)], lambda t: 12))
    arm(d, 12, 62, 6, 8)
    d.leather(stroke([(10, 44), (38, 39), (62, 54), (60, 82), (36, 98), (2, 88)], lambda t: 7 + 16 * (1 - power(2 * t - 1, 2))))
    return 72


def _6(d):
    d.leather(stroke([(64, 2), (34, 14), (13, 50), (17, 84), (40, 97)], lambda t: 6 + 18 * (1 - power(2 * t - 1.0, 2))))
    d.leather(stroke([(38, 97), (60, 90), (67, 68), (55, 48), (34, 47), (16, 60)], lambda t: 7 + 14 * (1 - power(2 * t - 0.8, 2))))
    return 76


def _7(d):
    arm(d, 66, 6, 5, 12)
    d.leather(leg([(60, 0), (44, 40), (30, 100)], lambda t: 26))
    d.cut(pierced([(56, 14), (32, 88)]))
    return 74


def _8(d):
    for s in (-1, 1):
        d.leather(stroke([(37 - s * 5, 3), (37 + s * 20, 11), (37 + s * 20, 33), (37 - s * 4, 47)], lambda t: 7 + 10 * (1 - power(2 * t - 1, 2))))
        d.leather(stroke([(37 - s * 6, 46), (37 + s * 21, 55), (37 + s * 26, 80), (37 - s * 5, 97)], lambda t: 7 + 14 * (1 - power(2 * t - 1, 2))))
    return 76


def _9(d):
    part = Drawing()
    _6(part)
    d.place(part, (-1.0, 0.0, 0.0, -1.0, 74.0, 100.0))
    return 76


def _dot(d):
    d.leather(oval(12, 90, 11))
    d.cut(oval(12, 90, 3))
    return 24


def _ask(d):
    d.leather(stroke([(7, 27), (15, 9), (36, 2), (58, 13), (58, 34), (39, 49), (33, 70)], lambda t: 6 + 18 * (1 - power(2 * t - 1, 2))))
    d.leather(oval(8, 27, 7.5), oval(33, 90, 10))
    d.cut(oval(8, 27, 2.4), oval(33, 90, 2.8))
    d.cut(pierced([(50, 7), (59, 24), (44, 45)]))
    return 70


KERN = {'DA': -9, 'AS': -2, 'SA': -8, 'AM': 3, 'UK': 1, 'KA': -5, 'TA': -14, 'AT': -12, 'LT': -16, 'AW': -12, 'WA': -12, 'AY': -14,
        'YA': -14, 'FA': -14, 'PA': -14, 'LA': -2, 'TO': -5, 'RA': -4, 'OW': -8, 'WO': -8, 'AK': 2, 'AC': -5, 'LL': 2, 'AV': -12, 'LE': 2}


def area(contour):
    points = flat(contour, 6.0)
    return total(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])) / 2


def back(contour):
    """The same outline the other way round."""
    out = [contour[-1][-2:]]
    for seg, before in zip(contour[:0:-1], contour[-2::-1]):
        end = before[-2:]
        out.append(end if len(seg) == 2 else seg[2:4] + seg[0:2] + end)
    return out


def glyph(ch):
    """(width, path). Outlines run one way and holes the other, so that filling
    it leaves the holes open."""
    d = Drawing()
    width = globals()['_' + {'.': 'dot', '?': 'ask'}.get(ch, ch.lower())](d)
    path = []
    for material, part in d:
        for contour in part:
            path.append(contour if (area(contour) > 0) == (material == 'leather') else back(contour))
    return width, path


def write(text):
    """(path, width)"""
    out, x = [], 0
    for i, ch in enumerate(text):
        if ch == ' ':
            x += SPACE
            continue
        x += KERN.get(text[max(0, i - 1):i + 1], 0)
        width, path = glyph(ch)
        out += moved(path, shift(x, 0))
        x += width + GAP
    return out, x - GAP
