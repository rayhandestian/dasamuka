"""Tunes for four channels, in slendro.

Slendro divides the octave into five steps of nearly the same size, which no
piano can do. The Game Boy's tone registers are fine enough to get within a
few cents of it. The tunes are new, but built the old way: a skeleton melody
(balungan), a gong-chime anticipating it in pairs, small gongs marking off the
line and the big one closing it.
"""

CENTS = {'1': 0, '2': 231, '3': 474, '5': 717, '6': 955}
BASE = 268.0                # the note 1, in Hz; note 6 below it is about 233


def ratio(cents):
    """2 ** (cents / 1200), from additions and multiplications only."""
    x = cents / 1200 * 0.6931471805599453
    term = total = 1.0
    for k in range(1, 24):
        term *= x / k
        total += term
    return total


def register(note, wave=False):
    """A note such as 3, 3' (octave up) or 3, (octave down) to a tone register."""
    octave = note.count("'") - note.count(',')
    f = BASE * ratio(CENTS[note[0]] + 1200 * octave)
    return int(2048 - (65536 if wave else 131072) / f + 0.5)


NAMES = [d + o for o in (',', '', "'", "''") for d in '12356']


def table(wave=False):
    out = b''
    for n in NAMES:
        r = register(n, wave)
        out += bytes((r & 255, r >> 8))
    return out


def number(note):
    return NAMES.index(note) + 1


def up(note):
    return note + "'" if ',' not in note else note.replace(',', '', 1)


def down(note):
    low = note[:-1] if note.endswith("'") else note + ','
    return low if low in NAMES else note


def rows(balungan, style):
    """[(saron, bonang, gong, drum)]: four rows for every two skeleton notes.

    balungan is a string of notes; (n) marks the stroke of the big gong."""
    notes, gongs = [], []
    for w in balungan.split():
        gongs.append(w[0] == '(')
        notes.append(w.strip('()'))
    out = []
    for i in range(0, len(notes), 2):
        a, b = notes[i], notes[i + 1]
        end = gongs[i + 1]
        beat = i // 2
        if style == 'fight':
            out += [(a, up(a), None, 1), (None, up(b), down(a), 3),
                    (b, up(a), None, 2 if beat % 2 else 1), (None, up(b), 'GONG' if end else down(b), 3)]
        elif style == 'calm':
            out += [(a, None, None, 0), (None, up(a), None, 3), (b, up(b), None, 0),
                    (None, up(b) if beat % 2 else None, 'GONG' if end else (down(b) if beat % 2 else None), 1 if end else 0)]
        else:
            out += [(a, up(a), down(a) if beat % 2 else None, 1), (None, up(b), None, 0),
                    (b, up(a), None, 0), (None, up(b), 'GONG' if end else None, 3)]
    return out


def song(balungan, style, frames):
    """Bytes: frames per row, then rows of three bytes, then $ff.

    byte 0: saron note | drum << 5;  byte 1: bonang note;  byte 2: gong note"""
    out = bytearray([frames])
    for saron, bonang, gong, drum in rows(balungan, style):
        g = 0 if gong is None else 31 if gong == 'GONG' else number(gong)
        out += bytes(((number(saron) if saron else 0) | drum << 5, number(bonang) if bonang else 0, g))
    return bytes(out + b'\xff')


FIGHT = """6 5 6 5  2 3 5 (3)   2 1 2 1  3 5 2 (3)
           6 1' 6 1'  5 6 5 (3)   6 5 3 2  5 3 2 (1)
           2 1 2 1  3 5 6 (5)   3 5 3 5  6 1' 6 (5)
           1' 6 5 3  6 5 3 (2)   3 2 3 2  3 5 1' (6)"""

TITLE = """3 2 6, 1  3 2 1 (6,)   1 2 3 5  6 5 3 (2)
           5 3 2 1  2 1 6, (5,)   6, 1 2 3  2 1 2 (6,)"""

UNDER = """2 1 6, 5,  6, 1 2 (1)   3 5 3 2  1 2 1 (6,)"""


def songs():
    return {'SongFight': song(FIGHT, 'fight', 7), 'SongTitle': song(TITLE, 'calm', 13),
            'SongUnder': song(UNDER, 'calm', 17), 'SongLast': song(FIGHT, 'fight', 6)}


# one cycle of a struck bronze bowl, more or less: a fundamental and two partials
def gong_wave():
    from art.pen import PI, sin
    out = []
    for i in range(32):
        a = 2 * PI * i / 32
        out.append(int(7.5 + 5.2 * sin(a) + 1.9 * sin(2 * a + 0.8) + 0.9 * sin(5 * a) + 0.5))
    out = [max(0, min(15, v)) for v in out]
    return bytes(out[i] << 4 | out[i + 1] for i in range(0, 32, 2))
