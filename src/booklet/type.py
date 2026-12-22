"""Setting type: how wide the letters are, and where to break the lines."""

_ROMAN = ('250 333 408 500 500 833 778 180 333 333 500 564 250 333 250 278 500 500 500 500 500 500 500 500 500 500 278 278 564 564 564 444 '
          '921 722 667 667 722 611 556 722 722 333 389 722 611 889 722 722 556 722 667 556 611 722 722 944 722 722 611 333 278 333 469 500 '
          '333 444 500 444 500 444 333 500 500 278 278 500 278 778 500 500 500 500 333 389 278 500 500 722 500 500 444 480 200 480 541')
_ITALIC = ('250 333 420 500 500 833 778 214 333 333 500 675 250 333 250 278 500 500 500 500 500 500 500 500 500 500 333 333 675 675 675 500 '
           '920 611 611 667 722 611 611 722 722 333 444 667 556 833 667 722 611 722 611 500 556 722 611 833 611 556 556 389 278 389 422 500 '
           '333 500 500 444 500 444 278 500 500 278 278 444 278 722 500 500 500 500 389 389 278 500 444 667 444 444 389 400 275 400 541')
_BOLD = ('250 333 555 500 500 1000 833 278 333 333 500 570 250 333 250 278 500 500 500 500 500 500 500 500 500 500 333 333 570 570 570 500 '
         '930 722 667 722 722 667 611 778 778 389 500 778 667 944 722 778 611 778 722 556 667 722 722 1000 722 722 667 333 278 333 581 500 '
         '333 500 556 444 556 444 333 500 556 278 333 556 278 833 556 500 556 556 444 389 333 556 500 722 500 500 444 394 220 394 520')
WIDTH = {f: {chr(32 + i): int(w) for i, w in enumerate(t.split())} for f, t in (('R', _ROMAN), ('I', _ITALIC), ('B', _BOLD))}
for _f, _q in (('R', (333, 333, 444, 444, 500, 1000)), ('I', (333, 333, 556, 556, 500, 889)), ('B', (333, 333, 500, 500, 500, 1000))):
    WIDTH[_f].update(zip('\u2018\u2019\u201c\u201d\u2013\u2014', _q))
for _i in range(33, 127):
    WIDTH.setdefault('C', {' ': 600})[chr(_i)] = 600
MARK = {'*': 'I', '^': 'B', '`': 'C'}


def curl(s):
    """Straight quotes to curly ones."""
    out = ''
    for i, ch in enumerate(s):
        opens = i == 0 or s[i - 1] in ' (\n*^\u2014'
        out += {"'": '\u2018' if opens else '\u2019', '"': '\u201c' if opens else '\u201d'}.get(ch, ch)
    return out


def width(s, font, size):
    return sum(WIDTH[font][c] for c in s) * size / 1000


def words(s, font='R'):
    """[[(font, text), ...] for every word]; *italic* ^bold^ `typed`"""
    out, now = [[]], font
    piece = ''
    for ch in curl(s) + ' ':
        if ch in MARK or ch in ' \n':
            if piece:
                out[-1].append((now, piece))
                piece = ''
            if ch in MARK:
                now = font if now == MARK[ch] else MARK[ch]
            elif out[-1]:
                out.append([])
        else:
            piece += ch
    return out[:-1]


def breaks(widths, space, room):
    """Where to break: the way that leaves the least ragged edge."""
    n = len(widths)
    best = [(0.0, 0)] + [None] * n
    for j in range(1, n + 1):
        total = -space
        for i in range(j, 0, -1):
            total += widths[i - 1] + space
            if total > room and i < j:
                break
            loose = (room - total) / room
            cost = best[i - 1][0] + (0 if j == n and loose < 0.75 else loose * loose) + 0.004
            if j == n and i == n and n > 1:
                cost += 0.05            # a word alone on the last line
            if best[j] is None or cost < best[j][0]:
                best[j] = cost, i - 1
    out, j = [], n
    while j:
        out.append((best[j][1], j))
        j = best[j][1]
    return out[::-1]


def escape(s):
    raw = s.encode('cp1252')
    return raw.replace(b'\\', b'\\\\').replace(b'(', b'\\(').replace(b')', b'\\)')
