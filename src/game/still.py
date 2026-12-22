"""A moment of the game, for the booklet: put together from the same tiles and
colours, without a Game Boy to do it."""
from art.pen import exp

from .art import drawings, font
from .build import LIGHT, SCREEN, SEATS, SPRITES, lamp


def scene(read, opened=(), gone=(), sway=0, sprites=(), hearts=5, clock='00:42'):
    """(palette, 144 rows of 160 bytes). sprites is a list of (drawing, x, y,
    palette, turned round), x and y its top left corner."""
    art = drawings(read('tiles.txt'))
    colours, rows = [], [bytearray(160) for _ in range(144)]

    def number(c):
        if c not in colours:
            colours.append(c)
        return colours.index(c)
    light = []                      # behind it all
    for y in range(144):
        v = (y // 4 * 4 + 2 - 50) / 84
        light.append(number(lamp(0.16 + 0.84 * exp(-v * v))))
        rows[y][:] = bytes(light[-1:]) * 160

    def put(shades, x, y, pal, turned=False):
        """Shade 0 is a hole if pal has nothing for it."""
        for v, row in enumerate(shades):
            for u, s in enumerate(row[::-1] if turned else row):
                if 0 <= x + u < 160 and 0 <= y + v < 144:
                    if pal[s] is not None:
                        rows[y + v][x + u] = light[y + v] if pal[s] == LIGHT and y < 128 else number(pal[s])

    def tile(name, x, y, pal=SCREEN[0]):
        put(art[name][2], x, y, pal)

    left, top = 16 + sway, 5        # his hair
    for y in range(10):
        for x in range(16):
            edge = 7 - y
            name = ('hair_foot' if y == 9 else 'hair_l' if x == edge else 'hair_r' if x == 15 - edge
                    else 'hair_fill' if edge < x < 15 - edge else None)
            if name:
                tile(name, left + x * 8, top + y * 8)
    for r, c, _ in SEATS:
        if (r, c + 4) in [q[:2] for q in SEATS]:
            tile('hair_gap', left + c * 8 + 16, top + r * 8)
    for i, (r, c, kind) in enumerate(SEATS):
        name = 'gone' if i in gone else kind + ('_open' if i in opened else '_shut')
        tile(name, left + c * 8, top + r * 8, SCREEN[0] if i in gone else SCREEN[1])
    for x in range(0, 160, 8):
        tile('log', x, 128)
    for i in range(5):
        tile('heart' if i < hearts else 'heart_gone', 8 + 8 * i, 136, SCREEN[2])
    glyphs = dict(font(read('font.txt')))
    for i, ch in enumerate(clock):
        data = glyphs[ch]
        put([[(data[v * 2] >> 7 - u & 1) for u in range(8)] for v in range(8)], 112 + i * 8, 136, [None, LIGHT])
    for name, x, y, pal, turned in sprites:
        put(art[name][2], x, y, [None] + SPRITES[pal][1:], turned)
    return b''.join(bytes(c) for c in colours).ljust(768, b'\0'), [bytes(r) for r in rows]
