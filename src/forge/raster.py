"""Fill paths into rows of bytes, with exact area coverage.

Each outline adds, per row, how much it changes the covered area at each
column; summing along the row gives the coverage. Long covered stretches are
filled in one go, so the cost goes by the length of the edges.
"""
from art.pen import flat

_blend = {}


def _table(value, cover):
    key = value << 8 | cover
    t = _blend.get(key)
    if t is None:
        t = _blend[key] = bytes([(b * (255 - cover) + value * cover + 127) // 255 for b in range(256)])
    return t


def spans(path, matrix, width, height, step=1.5):
    """{row: {column: change in coverage}} for a path under a matrix."""
    a, b, c, d, e, f = matrix
    rows = {}
    for sub in path:
        pts = [(a * x + c * y + e, b * x + d * y + f) for x, y in
               flat(sub, step / max(0.01, abs(a) + abs(b)))]
        x0, y0 = pts[-1]
        for x1, y1 in pts:
            if y0 != y1:
                if y0 < y1:
                    sign, xa, ya, xb, yb = 1.0, x0, y0, x1, y1
                else:
                    sign, xa, ya, xb, yb = -1.0, x1, y1, x0, y0
                if yb > 0 and ya < height:
                    slope = (xb - xa) / (yb - ya)
                    if ya < 0:
                        xa -= ya * slope
                        ya = 0.0
                    if yb > height:
                        yb = float(height)
                    y = int(ya)
                    x = xa
                    while y < yb:
                        top = ya if y < ya else y
                        low = yb if y + 1 > yb else y + 1
                        dy = low - top
                        nx = x + slope * dy
                        row = rows.get(y)
                        if row is None:
                            row = rows[y] = {}
                        v = sign * dy
                        lo, hi = (x, nx) if x < nx else (nx, x)
                        if lo < 0:
                            lo = 0.0
                            if hi < 0:
                                hi = 0.0
                        if hi > width:
                            hi = float(width)
                            if lo > width:
                                lo = float(width)
                        i = int(lo)
                        j = int(hi)
                        if i == j:
                            m = (lo + hi) / 2 - i
                            row[i] = row.get(i, 0.0) + v * (1 - m)
                            row[i + 1] = row.get(i + 1, 0.0) + v * m
                        else:
                            # spread over several columns by exact area
                            k = v / (hi - lo)
                            r = i + 1 - lo
                            area = k * r * r / 2
                            row[i] = row.get(i, 0.0) + area
                            done = area
                            q = i + 1
                            run = k * r
                            while q < j:
                                here = run + k / 2
                                row[q] = row.get(q, 0.0) + here - done
                                done = here
                                run += k
                                q += 1
                            r = hi - j
                            here = run + k * r - k * r * r / 2
                            row[j] = row.get(j, 0.0) + here - done
                            row[j + 1] = row.get(j + 1, 0.0) + v - here
                        x = nx
                        y += 1
            x0, y0 = x1, y1
    return rows


def paint(canvas, rows, value, strength=255):
    """Blend value into the canvas (a list of bytearrays) along the given spans."""
    width = len(canvas[0])
    for y, row in rows.items():
        line = canvas[y]
        acc = 0.0
        cols = sorted(row)
        for i, x in enumerate(cols):
            acc += row[x]
            if x >= width:
                break
            cover = int((acc if acc >= 0 else -acc) * strength + 0.5)
            if cover <= 0:
                continue
            if cover > strength:
                cover = strength
            end = cols[i + 1] if i + 1 < len(cols) else width
            if end > width:
                end = width
            if cover == 255:
                line[x:end] = bytes([value]) * (end - x)
            else:
                t = _table(value, cover)
                if end - x == 1:
                    line[x] = t[line[x]]
                else:
                    line[x:end] = line[x:end].translate(t)


def fill(canvas, path, matrix, value, strength=255):
    paint(canvas, spans(path, matrix, len(canvas[0]), len(canvas)), value, strength)


def canvas(width, height, value=0):
    return [bytearray([value]) * width for _ in range(height)]
