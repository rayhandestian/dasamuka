"""Put the Game Boy face together: tiles, maps, colours, tunes, program."""
from art.aksara import ORDER
from art.pen import exp, sqrt
from forge.gbasm import Assembler

from . import art, music

FACES = ['front_shut', 'front_open', 'left_shut', 'left_open', 'right_shut', 'right_open', 'gone']
HERO = ['stand', 'run1', 'run2', 'leap', 'fall', 'hold', 'hurt']
WORD = 'sa ba la wa na ra pa dha ja ya'.split()
# (row, column, kind) of the ten faces in a block of 16 by 10 tiles
SEATS = [(1, 7, 'front'), (3, 5, 'left'), (3, 9, 'right'), (5, 3, 'left'), (5, 7, 'front'), (5, 11, 'right'),
         (7, 1, 'left'), (7, 5, 'left'), (7, 9, 'right'), (7, 13, 'right')]


def invert(tile):
    return bytes(255 - b for b in tile)


def rgb(r, g, b):
    v = r * 31 // 255 | (g * 31 // 255) << 5 | (b * 31 // 255) << 10
    return bytes((v & 255, v >> 8))


def lamp(v):
    """Colour of lamplight of strength v, as in the portrait."""
    r = sqrt(v)
    return (int(255 * min(1, 1.2 * r * (0.3 + 0.7 * r) + 0.1 * r)), int(255 * min(1, 0.92 * v * (0.45 + 0.55 * r) + 0.1 * v)),
            int(255 * min(1, 0.62 * v * v)))


INK, AMBER, BROWN, LIGHT = (18, 4, 4), (226, 140, 54), (120, 48, 14), (255, 204, 118)
SCREEN = [[LIGHT, AMBER, BROWN, INK], [LIGHT, (204, 40, 26), (116, 14, 12), INK],
          [(255, 232, 176), (220, 48, 32), (96, 22, 14), INK]] + [[LIGHT, AMBER, BROWN, INK]] * 5
SPRITES = [[INK, (252, 240, 212), (196, 118, 48), INK], [INK, (255, 226, 150), (208, 42, 28), INK],
           [INK, (255, 240, 160), (250, 152, 40), (110, 14, 10)], [INK, (255, 240, 200), (232, 150, 70), (90, 34, 12)]]


def palettes():
    out = b''
    for level in (0, 0.3, 0.62, 1):
        for group in (SCREEN, SPRITES + SPRITES[:1] * 4):
            for pal in group:
                for c in pal:
                    out += rgb(*[int(v * level) for v in c])
    return out


def glow():
    """32 bands of light, six tables: dark to full, then two flickers."""
    out = b''
    for k in (0, 0.3, 0.62, 1.0, 0.93, 0.965):
        for i in range(32):
            y = (i * 4 + 2 - 50) / 84
            out += rgb(*lamp(k * (0.16 + 0.84 * exp(-y * y))))
    return out


def scenery(tile, kind):
    """The block of tiles the ten faces sit in: hair, or the mountain."""
    p = 'hair' if kind == 'hair' else 'mt'
    height = 10 if kind == 'hair' else 11
    m = [[0] * 16 for _ in range(height)]
    if kind == 'hair':
        m[0][7], m[0][8] = tile['hair_l'], tile['hair_r']
    else:
        m[0][7], m[0][8] = tile['mt_tip'], tile['mt_tip'] + 1
    for y in range(1, 9):
        left = 7 - y
        for x in range(max(0, left), 16 - max(0, left)):
            m[y][x] = tile[p + '_fill']
        if left >= 0:
            m[y][left], m[y][15 - left] = tile[p + '_l'], tile[p + '_r']
        elif kind != 'hair':
            m[y][0], m[y][15] = tile['mt_side_l'], tile['mt_side_r']
    for r, c, _ in SEATS:
        if any(q[0] == r and q[1] == c + 4 for q in SEATS):
            for k in range(4):
                m[r + k // 2][c + 2 + k % 2] = tile[p + '_gap'] + k
        for k in range(4):
            m[r + k // 2][c + k % 2] = tile['gone'] + k
    if kind == 'hair':
        m[9] = [tile['hair_foot']] * 16
    else:
        for y in (9, 10):
            m[y] = [tile['mt_side_l']] + [tile['mt_base'] if y == 9 else tile['mt_fill']] * 14 + [tile['mt_side_r']]
            for k in (0, 1):
                m[y][7 + k] = tile['mt_door'] + (y - 9) * 2 + k
    return bytes(t for row in m for t in row)


def badge():
    """48 by 8 pixels in the order the console's start-up code reads them.

    A real Game Boy compares this field with the maker's own trademark and will
    not start a cartridge that carries anything else. This one carries his face
    and his name. His horns are four bytes by which some emulators recognise a
    cartridge at all. See the README for what to do about a real console."""
    letters = {'D': '1100 1010 1001 1001 1001 1010 1100', 'A': '0110 1001 1001 1111 1001 1001 1001',
               'S': '0111 1000 1000 0110 0001 0001 1110', 'M': '10001 11011 10101 10001 10001 10001 10001',
               'U': '1001 1001 1001 1001 1001 1001 0110', 'K': '1001 1010 1100 1100 1010 1001 1001'}
    rows = '11000110 11100110 11100110 11010110 11111110 10111010 11111110 01000100'.split()
    for ch in 'DASAMUKA':
        for y, bits in enumerate(letters[ch].split()):
            rows[y] += bits + '0'
    rows = [r.ljust(48, '0')[:48] for r in rows]
    out = bytearray()
    for half in (0, 4):
        for x in range(0, 48, 4):
            n = [int(rows[half + k][x:x + 4], 2) for k in range(4)]
            out += bytes((n[0] << 4 | n[1], n[2] << 4 | n[3]))
    return bytes(out)


def rows_of(data, name, width=16):
    out = [name + ':']
    for i in range(0, len(data), width):
        out.append('        db ' + ', '.join('%d' % b for b in data[i:i + width]))
    return '\n'.join(out)


def build(read):
    """read(name) gives the text of a file in this folder. Returns 32768 bytes
    and the assembler, for its symbols."""
    draw = art.tiles(read('tiles.txt'))
    letters = art.font(read('font.txt'))
    const, tile = {}, {}

    # sprites
    obj = b''.join(draw['hero_' + h] for h in HERO)
    for i, h in enumerate(HERO):
        const['O_' + h.upper()] = 9 * i
    for names, label in ((['head_front'], 'O_FRONT'), (['head_side'], 'O_SIDE'), (['ghost'], 'O_GHOST'),
                         (['fire1', 'fire2', 'rock', 'rock', 'wisp1', 'wisp2', 'flame1', 'flame2'], 'O_FIRE'),
                         (['puff1', 'puff2'], 'O_PUFF'), (['spark'], 'O_SPARK'), (['corner'], 'O_CORNER'), (['arrow'], 'T_ARROW')):
        const[label] = len(obj) // 16
        obj += b''.join(draw[n] for n in names)
    assert len(obj) <= 128 * 16

    # background
    bg = bytes(16)
    chars = {' ': 0}
    for ch, data in letters:
        chars[ch] = len(bg) // 16
        bg += data
    for n in FACES + ['hair_l', 'hair_r', 'hair_fill', 'hair_foot', 'hair_gap', 'mt_l', 'mt_r', 'mt_fill', 'mt_side_l',
                      'mt_side_r', 'mt_base', 'mt_tip', 'mt_gap', 'mt_door', 'log', 'heart', 'heart_gone']:
        tile[n] = len(bg) // 16
        bg += draw[n]
    glyphs = dict(letters)
    tile['ink'] = len(bg) // 16
    for ch in '0123456789:':
        bg += invert(glyphs[ch])
    tile['logo'] = len(bg) // 16
    bg += art.logo(read('logo.txt'))
    tile['letters'] = len(bg) // 16
    bg += art.letters()
    count = len(bg) // 16
    assert count <= 256, count
    const.update(T_GONE=tile['gone'], T_LOG=tile['log'], T_HEART=tile['heart'], T_INK=tile['ink'], T_LETTERS=tile['letters'],
                 T_DIGIT=chars['0'], T_COLON=chars[':'], T_COUSIN=count - 2, COUSIN_AT=0x8800 + (count - 2 - 128) * 16,
                 OBJ_BYTES=len(obj), BG_BYTES=len(bg), LETTER_HERE=ORDER.index(WORD[2]),
                 GONG_PITCH=2048 - 65536 // 59)
    for label, note in (('NOTE_A', "3'"), ('NOTE_B', "5'"), ('NOTE_C', "6'"), ('NOTE_D', "2''")):
        const[label] = music.register(note)

    slots = b''
    for r, c, kind in SEATS:
        at = r * 32 + c
        shut, opened = tile[kind + '_shut'], tile[kind + '_open']
        slots += bytes((at & 255, at >> 8, shut, opened, 16 + c * 8 + 8, r * 8 + 8,
                        const['O_FRONT' if kind == 'front' else 'O_SIDE'], 0x31 if kind == 'right' else 0x11))
    logo_map = [[], []]
    for ch in 'DASAMUKA':
        k = tile['logo'] + 'DASMUK'.index(ch) * 4
        logo_map[0] += [k, k + 1]
        logo_map[1] += [k + 2, k + 3]
    from art.pen import PI, sin
    sway = bytes(int(15.5 * sin(2 * PI * i / 64) + 16.5) - 16 & 255 for i in range(64))
    bob = bytes(int(2.6 * sin(2 * PI * i / 64) + 3.1) for i in range(64))
    data = [
        rows_of(palettes(), 'Palettes'), rows_of(slots, 'Slots', 8), rows_of(sway, 'SwayX'), rows_of(bob, 'SwayY'),
        rows_of(bytes((255, 255, 255, 254, 254, 254, 249, 228, 249, 228, 208, 224)), 'Greys', 3),
        rows_of(scenery(tile, 'hair'), 'MapHair'), rows_of(scenery(tile, 'mountain'), 'MapMount'),
        rows_of(bytes(logo_map[0] + logo_map[1]), 'MapLogo'),
        rows_of(bytes(ORDER.index(w) for w in WORD), 'TheWord'),
        rows_of(bytes(chars[c] for n in ORDER for c in n.upper().ljust(3)), 'Names', 3),
        rows_of(music.table(), 'Notes'), rows_of(music.table(True), 'GongNotes'), rows_of(music.gong_wave(), 'GongWave')]
    data += [rows_of(v, k, 24) for k, v in music.songs().items()]
    data += ['TilesObj:', 'incbin obj', 'TilesBg:', 'incbin bg', 'TilesLast equ TilesBg + BG_BYTES - 32',
             'TilesCousin:', 'incbin cousin', 'org (@ + 255) & 0xff00', rows_of(glow(), 'Lamp')]
    head = ['%s equ %d' % kv for kv in const.items()] + ['charmap "%s", %d' % kv for kv in chars.items()]
    header = 'org $104\n incbin badge\n org $134\n incbin title\n org $143\n db $80, 48, 48, 0, 0, 0, 0, 1, $33, 0'

    asm = Assembler({'obj': obj, 'bg': bg, 'cousin': draw['cousin1'] + draw['cousin2'], 'badge': badge(),
                     'title': b'DASAMUKA'})
    code = asm.run([('constants', '\n'.join(head)), ('header', header)]
                   + [(n, read(n)) for n in ('main.asm', 'sound.asm', 'fight.asm', 'scenes.asm', 'text.asm')]
                   + [('data', '\n'.join(data))])
    rom = bytearray(32768)
    for at, b in code.items():
        rom[at] = b
    asm.top = max(a for a in code)
    return bytes(rom), asm
