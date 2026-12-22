"""Shapes made of cubic curves, and the few functions needed to bend them.

math.sin and friends may differ in the last digit from one C library to the
next, which would be enough to change a pixel. These do not.
"""
from math import sqrt        # exactly rounded everywhere, by IEEE 754

PI = 3.141592653589793


def sin(x):
    x = x - 2 * PI * int(x / (2 * PI))
    if x > PI:
        x -= 2 * PI
    elif x < -PI:
        x += 2 * PI
    if x > PI / 2:
        x = PI - x
    elif x < -PI / 2:
        x = -PI - x
    y = x * x
    return x * (1 - y / 6 * (1 - y / 20 * (1 - y / 42 * (1 - y / 72 * (1 - y / 110 * (1 - y / 156 * (1 - y / 210)))))))


def cos(x):
    return sin(x + PI / 2)


def exp(x):
    """Good to about nine digits, which is more than a shade of brown needs."""
    n = 0
    while x < -0.25 or x > 0.25:
        x *= 0.5
        n += 1
    r = 1 + x * (1 + x / 2 * (1 + x / 3 * (1 + x / 4 * (1 + x / 5 * (1 + x / 6 * (1 + x / 7))))))
    for _ in range(n):
        r *= r
    return r


def power(x, n):
    """x to a whole power, by multiplying: ** asks the C library too."""
    out = 1.0
    for _ in range(n):
        out *= x
    return out


def total(numbers):
    """sum() rounds differently since Python 3.12."""
    out = 0.0
    for v in numbers:
        out += v
    return out


def shift(x, y, s=1.0, sy=None):
    return (s, 0.0, 0.0, s if sy is None else sy, x, y)


def times(m, k):
    """Apply k first, then m."""
    a, b, c, d, e, f = m
    p, q, r, s, t, u = k
    return (a * p + c * q, b * p + d * q, a * r + c * s, b * r + d * s, a * t + c * u + e, b * t + d * u + f)


def moved(path, m):
    a, b, c, d, e, f = m
    out = []
    for sub in path:
        out.append([tuple(v for i in range(0, len(seg), 2)
                          for v in (a * seg[i] + c * seg[i + 1] + e, b * seg[i] + d * seg[i + 1] + f))
                    for seg in sub])
    return out


# A path is a list of closed outlines; an outline is [(x, y), segment, ...],
# a segment being (x, y) for a line or (x1, y1, x2, y2, x, y) for a curve.

def poly(points):
    return [[tuple(p) for p in points]]


def smooth(points, tension=1.0, closed=True):
    """A curve through the points (Catmull-Rom)."""
    n = len(points)
    k = tension / 6
    out = [tuple(points[0])]
    for i in range(n if closed else n - 1):
        p0 = points[i - 1] if closed or i else points[0]
        p1 = points[i]
        p2 = points[(i + 1) % n]
        p3 = points[(i + 2) % n] if closed or i + 2 < n else points[-1]
        out.append((p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k,
                    p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k, p2[0], p2[1]))
    return [out]


def curve(points, tension=1.0):
    """Like smooth, but open, and only the segments (for building outlines)."""
    return smooth(points, tension, False)[0]


def shape(*parts):
    """One outline from corner-separated runs of points; each run is smooth."""
    out = []
    for run in parts:
        seg = curve(run) if len(run) > 1 else [tuple(run[0])]
        if out:
            if out[-1][-2:] != seg[0]:
                out.append(seg[0])
            out += seg[1:]
        else:
            out = seg
    return [out]


K = 0.5522847498307936


def oval(x, y, rx, ry=None):
    ry = rx if ry is None else ry
    a, b = rx * K, ry * K
    return [[(x + rx, y), (x + rx, y + b, x + a, y + ry, x, y + ry),
             (x - a, y + ry, x - rx, y + b, x - rx, y), (x - rx, y - b, x - a, y - ry, x, y - ry),
             (x + a, y - ry, x + rx, y - b, x + rx, y)]]


def petal(x0, y0, x1, y1, left, right=None):
    """A leaf from one point to another, bulging left and right of the way."""
    right = left if right is None else right
    dx, dy = x1 - x0, y1 - y0
    n = sqrt(dx * dx + dy * dy) or 1.0
    ux, uy = -dy / n, dx / n
    p = lambda t, w: (x0 + dx * t + ux * w, y0 + dy * t + uy * w)
    a, b, c, d = p(0.3, right), p(0.75, right * 0.8), p(0.75, -left * 0.8), p(0.3, -left)
    return [[(x0, y0), a + b + (x1, y1), c + d + (x0, y0)]]


def flat(seg_path, step=3.0):
    """Points along an open or closed outline."""
    out = [seg_path[0]]
    x0, y0 = seg_path[0]
    for seg in seg_path[1:]:
        if len(seg) == 2:
            out.append(seg)
        else:
            x1, y1, x2, y2, x3, y3 = seg
            d = abs(x1 - x0) + abs(y1 - y0) + abs(x2 - x1) + abs(y2 - y1) + abs(x3 - x2) + abs(y3 - y2)
            n = max(2, min(40, int(d / step) + 1))
            for i in range(1, n + 1):
                t = i / n
                u = 1 - t
                a, b, c, e = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
                out.append((a * x0 + b * x1 + c * x2 + e * x3, a * y0 + b * y1 + c * y2 + e * y3))
        x0, y0 = seg[-2:]
    return out


def walk(points, spacing, start=0.0, stop=None):
    """(x, y, angle cosine, sine) at even distances along a polyline."""
    out = []
    want, gone = start, 0.0
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dx, dy = x1 - x0, y1 - y0
        n = sqrt(dx * dx + dy * dy)
        if n == 0:
            continue
        while want <= gone + n:
            if stop is not None and want > stop:
                return out
            t = (want - gone) / n
            out.append((x0 + dx * t, y0 + dy * t, dx / n, dy / n))
            want += spacing
        gone += n
    return out


def length(points):
    return total(sqrt((b[0] - a[0]) * (b[0] - a[0]) + (b[1] - a[1]) * (b[1] - a[1])) for a, b in zip(points, points[1:]))


def stroke(points, width, tension=1.0, count=None, raw=False):
    """A brush stroke through the points. width is a number, or a function of
    how far along it is, from 0 to 1."""
    line = points if raw else flat(curve(points, tension), 2.0)
    total = length(line)
    n = count or max(4, min(48, int(total / 7) + 3))
    w = width if callable(width) else (lambda t: width)
    pts = walk(line, total / n * 0.999999)
    left, right = [], []
    for i, (x, y, c, s) in enumerate(pts):
        h = w(i / (len(pts) - 1)) / 2
        left.append((x + s * h, y - c * h))
        right.append((x - s * h, y + c * h))
    return shape(left, right[::-1])


def taper(w, head=0.0, tail=0.0, peak=0.5):
    """Width that swells from head to w and dies away to tail."""
    def f(t):
        if t < peak:
            u = t / peak
            return head + (w - head) * (1 - (1 - u) * (1 - u))
        u = (1 - t) / (1 - peak)
        return tail + (w - tail) * (1 - (1 - u) * (1 - u))
    return f


def scroll(x, y, r, a, turns, hand=1, w=4.0, grow=0.0):
    """The curl every Javanese ornament is made of: starts on the rim at angle a
    and winds in to a round end."""
    n = int(16 * turns) + 2
    pts = []
    for i in range(n + 1):
        t = i / n
        q = r * (1 - 0.86 * t) + grow * (1 - t) * (1 - t)
        b = a + hand * 2 * PI * turns * t
        pts.append((x + q * cos(b), y + q * sin(b)))
    end = pts[-1]
    return stroke(pts, lambda t: w * (0.55 + 0.45 * (1 - t)), count=max(10, int(14 * turns))) + oval(end[0], end[1], w * 0.75)


def mirror(path):
    return moved(path, (-1.0, 0.0, 0.0, 1.0, 0.0, 0.0))
