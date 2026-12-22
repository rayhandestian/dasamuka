"""Draws docs/map.svg: who reads which bytes. Run it after a change to src/."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = 'png html gb pdf epub iso sh jar zip py'.split()
INK = dict(png='#f0a03c', html='#fff0c4', gb='#dd3b2a', pdf='#a5b84f', iso='#46a59c', sh='#d86fa4')
W, LANE, LEFT, RIGHT = 1000, 21, 62, 18


def panel(regions, last, y, title, ticks):
    room = W - LEFT - RIGHT
    x = lambda at: LEFT + at / last * room
    out = ['<text x="%d" y="%d" fill="#f6e9cc" font-size="17">%s</text>' % (LEFT, y - 12, title)]
    for i, name in enumerate(NAMES):
        top = y + i * LANE
        out.append('<text x="%d" y="%d" fill="#ffbd5c" font-size="15" text-anchor="end">.%s</text>' % (LEFT - 9, top + 14, name))
        out.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#241008"/>' % (LEFT, top + 2, room, LANE - 4))
        for start, size, readers in regions:
            if name in readers and start < last:
                a, b = x(start), x(min(last, start + size))
                out.append('<rect x="%.1f" y="%d" width="%.1f" height="%d" fill="%s"/>'
                           % (min(a, W - RIGHT - 2.5), top + 2, max(2.5, b - a), LANE - 4, INK.get(name, '#6f8be0')))
    foot = y + len(NAMES) * LANE
    for at, label in ticks:
        out.append('<path d="M%.1f %dv5" stroke="#8a6a45"/><text x="%.1f" y="%d" fill="#b79c70" font-size="13" text-anchor="middle">%s</text>'
                   % (x(at), foot, x(at), foot + 19, label))
    return out


text = subprocess.run([sys.executable, os.path.join(HERE, '..', 'src'), '--map'], stdout=subprocess.PIPE, check=True).stdout.decode()
regions = [(int(ln[:6], 16), int(ln[6:16]), ln[65:].split(', ')) for ln in text.splitlines()]
first = panel(regions, 1 << 20, 52, 'The whole file, 1,048,576 bytes',
              [(0, '0'), (32768, '32 K'), (1 << 18, '256 K'), (1 << 19, '512 K'), (3 << 18, '768 K'), (1 << 20, '1 M')])
second = panel(regions, 3072, 338, 'Its first 3,072 bytes', [(i * 256, '%d' % (i * 256)) for i in range(13)])
height = 338 + len(NAMES) * LANE + 34
with open(os.path.join(HERE, 'map.svg'), 'w', newline='\n') as f:
    f.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="Palatino, \'Palatino Linotype\', Georgia, serif">\n'
            '<rect width="100%%" height="100%%" fill="#0a0302"/>\n%s\n</svg>\n' % (W, height, '\n'.join(first + second)))
