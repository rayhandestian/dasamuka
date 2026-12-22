"""Draws docs/card.png, the picture that chats show with a link to this place.
Run it after a change to the drawings."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
from art import title
from art.pen import moved, shape, shift
from art.portrait import lit, rods
from art.puppet import Drawing, giant, monkey, mountain
from forge import png

NAMES = '.PNG .HTML .GB .PDF .EPUB .ISO .SH .JAR .ZIP .PY'.split()
W, H, SCALE = 2000, 1000, 0.64
LOG = 884                               # where the banana trunk begins

d = Drawing()
for x, y, s in ((74, 878, 1.38), (262, 870, 1.2), (440, 864, 1.02), (604, 876, 0.84)):
    rods(d, x, y, s, 1, giant())
for x, y, s in ((1950, 878, 1.42), (1765, 870, 1.24), (1590, 864, 1.08), (1416, 876, 0.92)):
    rods(d, x, y, s, -1, monkey(s < 1))
d.place(mountain(), shift(W / 2, 28, 0.862))
d.leather(shape([(-10, LOG + 2), (500, LOG - 3), (1000, LOG), (1500, LOG - 3), (W + 10, LOG + 2)],
                [(W + 10, LOG + 2), (W + 10, H + 10)], [(W + 10, H + 10), (-10, H + 10)], [(-10, H + 10), (-10, LOG + 2)]))

# dasa, ten, and muka, face, with the mountain between them
path, wide = title.write('DASA')
d.leather(moved(path, shift(W / 2 - 128 - wide * 1.72, 62, 1.72)))
d.leather(moved(title.write('MUKA')[0], shift(W / 2 + 128, 62, 1.72)))

words = [title.write(name) for name in NAMES]
x, k = 62, 0.5
gap = (W - 2 * x - sum(wide for _, wide in words) * k) / (len(words) - 1)
for path, wide in words:
    d.cut(moved(path, shift(x, LOG + 34, k)))
    x += wide * k + gap

width, height = int(W * SCALE), int(H * SCALE)
palette, rows = lit(d, width, height, W / 2 * SCALE, 420 * SCALE, 1060 * SCALE, SCALE, floor=lambda y: 0.62 if y > (LOG + 6) * SCALE else 0)
with open(os.path.join(HERE, 'card.png'), 'wb') as f:
    f.write(png.header(width, height) + png.chunk(b'PLTE', palette) + png.image(rows) + png.END)
