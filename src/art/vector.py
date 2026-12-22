"""Drawings as PDF operators and as SVG paths."""


def number(v, places):
    s = '%.*f' % (places, v)
    if '.' in s:
        s = s.rstrip('0').rstrip('.')
    return '0' if s == '-0' else s


def dot(contour):
    """(x, y, r) if the contour is a circle."""
    if len(contour) == 5 and all(len(seg) == 6 for seg in contour[1:]):
        (right, y), (x, low), (left, _) = contour[0], contour[1][-2:], contour[2][-2:]
        a, b = (right - left) / 2, low - y
        if a > 0 and abs(a - b) < 0.02 * a and abs(right - a - x) < 0.02 * a:
            return x, y, a


def outline(path, places=1):
    """PDF operators for a path, not yet painted."""
    n = lambda v: number(v, places)
    out = []
    for contour in path:
        out.append('%s %s m' % (n(contour[0][0]), n(contour[0][1])))
        for seg in contour[1:]:
            out.append(' '.join(n(v) for v in seg) + (' c' if len(seg) == 6 else ' l'))
    return '\n'.join(out)


def pdf(drawing, paint, places=1):
    """PDF operators for a drawing. paint maps a material to an 'r g b' string;
    what it leaves out is not drawn."""
    out, now = [], None
    for material, path in drawing:
        colour = paint.get(material)
        if colour is None:
            continue
        if colour != now:
            out.append('%s rg %s RG' % (colour, colour))
            now = colour
        out.append(outline(path, places) + ' f')
    return '\n'.join(out)


def svg(path, places=1, scale=1.0):
    """The d attribute of a path, in relative steps, which pack better."""
    out = []
    ten = 10 ** places
    whole = lambda v: int(v * scale * ten + (0.5 if v >= 0 else -0.5))

    def step(v):
        s = number(v / ten, places)
        return s.replace('0.', '.', 1) if s.startswith(('0.', '-0.')) else s

    def join(values):
        text = ''
        for s in map(step, values):
            text += s if s[0] == '-' or not text else ' ' + s
        return text
    x = y = 0
    for contour in path:
        spot = dot(contour)
        if spot:                        # two half circles
            u, v, r = (whole(q) for q in spot)
            down = contour[1][-1] > contour[0][1]
            half = 'a%s %s 0 0 %d' % (step(r), step(r), down)
            out.append('m' + join((u + r - x, v - y)) + half + ' ' + join((-2 * r, 0)) + half + ' ' + join((2 * r, 0)) + 'z')
            x, y = u + r, v
            continue
        points = [[whole(v) for v in seg] for seg in contour]
        out.append('m' + join((points[0][0] - x, points[0][1] - y)))
        x, y = home = points[0]
        for seg in points[1:]:
            out.append(('c' if len(seg) == 6 else 'l') + join(v - (x, y)[i % 2] for i, v in enumerate(seg)))
            x, y = seg[-2:]
        out.append('z')
        x, y = home
    return ''.join(out)
