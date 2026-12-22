"""The booklet: eight pages, 420 by 595 points.

Every page is the lit screen, with the banana trunk along the bottom, so what
is printed on it is a shadow too.
"""
from art import portrait
from art.aksara import ORDER, glyph
from art.pen import moved, oval, shape, shift, total
from art.puppet import Drawing, frontal, giant, monkey, profile
from art.title import GAP, KERN, SPACE, glyph as capital, write
from art.vector import outline, pdf as ops
from game import still
from game.art import drawings
from game.build import SPRITES, lamp

from .type import breaks, escape, width, words

W, H = 420, 595
LEFT, RIGHT = 46, 374
TRUNK = 551                     # where the ground is
INK, RED, PAPER, AMBER = '.11 .03 .02', '.60 .09 .05', '1 .93 .74', '1 .74 .36'
LEATHER = {'leather': '.10 .02 .01', 'skin': '.60 .10 .06', 'gold': '.56 .25 .07', 'pale': '.96 .84 .62', 'cut': PAPER}
SHADOW = dict(LEATHER, skin='.30 .05 .03', gold='.33 .13 .04', pale='.44 .24 .11')
FONT = {'R': b'/R', 'I': b'/I', 'B': b'/B', 'C': b'/C'}


class Page:
    """Collects operators. y runs down the page."""

    def __init__(self, room=True):
        self.out = [b'1 0 0 -1 0 %d cm 1 J 1 j' % H]
        if room:
            self.out.append(b'/Light sh')

    def raw(self, s):
        self.out.append(s if isinstance(s, bytes) else s.encode('cp1252'))

    def draw(self, drawing, x, y, k, paint=LEATHER):
        self.raw('q %.4g 0 0 %.4g %.5g %.5g cm' % (k, k, x, y))
        self.raw(ops(drawing, paint))
        self.raw('Q')

    def stamp(self, name, x, y, k):
        """One of the puppets below. k negative turns it round."""
        self.raw('q %.4g 0 0 %.4g %.5g %.5g cm /%s Do Q' % (k, abs(k), x, y, name))

    def rods(self, places, width=1.2):
        """The sticks they are held by: (x, how far up)."""
        self.raw('.10 .02 .01 RG %g w ' % width + ' '.join('%g %g m %g %d l S' % (x, TRUNK - up, x, TRUNK + 6) for x, up in places))

    def picture(self, name, x, y, w, h):
        self.raw('q %.5g 0 0 %.5g %.5g %.5g cm /%s Do Q' % (w, -h, x, y + h, name))

    def say(self, x, y, runs, size, colour=INK, gap=None):
        """One line of words; each word a list of (font, text)."""
        out = [b'BT %s rg' % colour.encode()]
        now = None
        for k, word in enumerate(runs):
            if k:
                x += gap if gap is not None else 0.25 * size
            for font, text in word:
                if font != now:
                    out.append(b'%s %g Tf' % (FONT[font], size))
                    now = font
                out.append(b'1 0 0 -1 %.6g %.6g Tm (%s) Tj' % (x, y, escape(text)))
                x += width(text, font, size)
        self.out.append(b' '.join(out) + b' ET')
        return x

    def line(self, x, y, text, size=11, colour=INK, font='R', align=0):
        """align 0 starts at x, 0.5 is centred on it, 1 ends there."""
        ws = words(text, font)
        wide = total(width(t, f, size) for w in ws for f, t in w) + 0.25 * size * (len(ws) - 1)
        return self.say(x - wide * align, y, ws, size, colour)

    def text(self, x, y, room, text, size=11, lead=15.6, colour=INK):
        """Paragraphs; y is the first baseline, the next free one comes back."""
        for k, para in enumerate(text.strip().split('\n\n')):
            if k:
                y += lead * 0.45
            ws = words(para)
            wide = [total(width(t, f, size) for f, t in w) for w in ws]
            for i, j in breaks(wide, 0.25 * size, room):
                self.say(x, y, ws[i:j], size, colour)
                y += lead
        return y

    def title(self, text):
        """Leather capitals across the top."""
        size = min(36, 100 * (RIGHT - LEFT) / write(text)[1])
        self.capitals(text, LEFT, 92, size, INK)

    def capitals(self, text, x, y, size, colour):
        parts = ''
        for pair in zip(text, text[1:] + ' '):
            parts += '(%s)%d' % (pair[0], -10 * KERN.get(''.join(pair), 0))
        self.raw('BT %s rg /L %.4g Tf 1 0 0 -1 %.5g %g Tm [%s] TJ ET' % (colour, size, x, y, parts))


def trunk(number):
    """The log at the foot of the page, with the page number cut out of it."""
    d = Drawing()
    d.leather(shape([(-5, TRUNK + 1.5), (110, TRUNK - 0.8), (230, TRUNK + 0.8), (330, TRUNK - 0.6), (425, TRUNK + 1)],
                    [(425, TRUNK + 1), (425, 600)], [(425, 600), (-5, 600)], [(-5, 600), (-5, TRUNK + 1.5)]))
    for x in range(12, W, 11):
        if number is None or abs(x - W / 2) > 18:
            d.cut(oval(x, TRUNK + 9, 1.1))
    if number:
        path, w = write(str(number))
        d.cut(moved(path, shift(W / 2 - w * 0.08, TRUNK + 13, 0.16)))
    return d


def cover(art):
    p = Page(False)
    k = 0.4475                      # points to a unit of the portrait, which is 1600 by 1000
    x = W / 2 - 800 * k
    p.raw('%s rg 0 0 %d %d re f' % ('.047 .004 0', W, H))
    p.picture('Portrait', x, 0, 1600 * k, 1000 * k)
    dx, dy, dw, dh = art['door']
    p.picture('Door', x + dx * k, dy * k, dw * k, dh * k)
    wide = 334
    p.capitals('DASAMUKA', (W - wide) / 2, 517, 100 * wide / write('DASAMUKA')[1], AMBER)
    p.line(210, 553, '*A booklet to keep beside the lamp*', 13.5, AMBER, align=0.5)
    return p


def story():
    p = Page()
    p.title('THE STORY')
    p.text(LEFT, 124, RIGHT - LEFT, """
Alengka has a king with ten faces. At rest he shows one of them. When he is angry he shows them all. His name is Rahwana, and also Dasamuka: *dasa*, ten; *muka*, face.

He has stolen Sinta, who is married to Rama. Rama has crossed the sea to fetch her, and an army of monkeys has come with him.

It is going badly. Rama has killed the king seven times today. The king has an old spell: whenever his body touches the earth, it gets up again as good as new.

You are Hanoman, the white monkey. You have no weapon. You can jump.
""")
    p.text(LEFT, 356, 150, """
Java has watched this war for a thousand years in *wayang kulit*, as shadows on a cotton screen, from after supper until dawn. This version takes about two minutes.
""", 9.6, 12.8, '.33 .12 .05')
    p.rods([(262, 30), (357, 20)], 1.6)
    p.stamp('Giant', 262, TRUNK + 2, -0.34)
    p.stamp('White', 357, TRUNK + 2, 0.2)
    return p


def play(art):
    p = Page()
    p.title('HOW TO PLAY')
    x, y, k = 92, 116, 1.48
    p.raw('.10 .02 .01 rg %g %g %g %g re f' % (x - 5, y - 5, 160 * k + 10, 144 * k + 10))
    p.picture('Still', x, y, 160 * k, 144 * k)

    def note(tx, ty, text, points, align=0):
        p.line(tx, ty, '*%s*' % text, 10, RED, align=align)
        p.raw('%s RG .6 w ' % RED + ' '.join('%g %g %s' % (u, v, 'l' if i else 'm') for i, (u, v) in enumerate(points)) + ' S')
    note(86, 162, 'asleep', [(66, 166), (66, 194), (130, 194)], 1)
    note(86, 173, '', [(66, 166), (66, 166.1)], 1)
    note(335, 150, 'awake', [(346, 154), (346, 196), (260, 196)])
    note(335, 276, 'catch it', [(346, 266), (346, 262), (299, 262)])
    note(86, 262, 'you', [(76, 254), (76, 244), (188, 244)], 1)
    p.text(LEFT, 366, RIGHT - LEFT, """
^Left^ and ^right^ walk. ^A^ leaps; hold it to leap higher. ^Start^ stops the puppets and turns down the lamp; the orchestra plays on.

A face with its eyes shut is as hard as a door. Jump into it while its eyes are open and the head comes off. Then catch the head. If it lands, it has touched the earth, and it flies back to its neck.

Nine heads are a matter of patience. Then there is the tenth.
""")
    return p


def throws():
    p = Page()
    p.title('WHAT HE THROWS')
    y = 122
    y = p.text(LEFT, y, RIGHT - LEFT, 'Every row of faces has its own manners. Each opens its eyes for a little over two seconds, and spits halfway through.')
    rows = (('Fire1', 'The four at the bottom spit one flame at where you stand. It burns on the ground for a moment.'),
            ('Rock', 'The two at the sides lob a stone. The one between them spits three flames at once, like a fan.'),
            ('Wisp1', 'The two near the top let go of a ghost light. It follows you, at the height of your knees.'),
            ('Fire2', 'The one at the very top makes it rain.'))
    y += 12
    for name, text in rows:
        p.picture(name, LEFT + 2, y - 11, 22, 22)
        end = p.text(LEFT + 40, y, RIGHT - LEFT - 40, text)
        y = max(end, y + 24) + 7
    y += 10
    p.line(LEFT, y, '^Worth knowing^', 11)
    y = p.text(LEFT, y + 17, RIGHT - LEFT, """
You bounce on a sleeping head, and from there you can reach the row above.

The fewer faces he has left, the faster he sways, and the less he sleeps.

You have five hearts, and a head caught gives one back. When all are gone he laughs, and you begin again; but the heads you caught, you keep.
""")
    p.stamp('Face', 210, TRUNK - 74, 1.3)       # he is behind the trunk, looking
    return p


FACES = (('.png', 'a portrait', 'Open it. You have seen it: it is the cover.'),
         ('.html', 'a stage', 'Open it in a browser. The game is there, ready to play.'),
         ('.gb', 'a game', 'For anything that plays Game Boy games.'),
         ('.pdf', 'a booklet', 'You are holding it.'),
         ('.epub', 'a tale', 'For an e-reader, and for the end of the day.'),
         ('.iso', 'a shadow', 'Start a PC from it. Or open it as a disc, and he shows nine faces at once.'),
         ('.sh', 'a herald', '`sh dasamuka.sh`, in a terminal with colours.'),
         ('.jar', 'an envoy', '`java -jar dasamuka.jar`, or the plugins folder of a Minecraft server, and then `/dasamuka`.'),
         ('.zip', 'a workshop', 'Unzip it. The source is in it, all of it.'),
         ('.py', 'the puppeteer', '`python3 dasamuka.py` makes the whole file again.'))


def faces():
    p = Page()
    p.title('TEN FACES')
    y = p.text(LEFT, 122, RIGHT - LEFT, 'This booklet is also the game. It is the same file. Copy it, change the end of its name, and open it again.')
    y += 12
    for i, (ext, what, how) in enumerate(FACES):
        p.stamp('Head', LEFT + 19, y - 13, -0.19)
        p.line(LEFT + 32, y, '^%s^' % ext, 11, RED)
        p.line(LEFT + 66, y, what, 11)
        y = max(p.text(LEFT + 140, y, RIGHT - LEFT - 134, how, 9.4, 12.2, '.25 .09 .04'), y + 20) + 9.5
    return p


ROWS = (('the size of a picture', '1'), ('\u201cskip this, it is called daSa\u201d', '1'), ('one line of shell script', '7'),
        ('the label of a cartridge, and a game', '3'), ('a very small web page', '2'), ('a disc: its folder, and a program to start', '6'),
        ('the booklet', '46'), ('a heap of files', '2589a6'), ('the picture', '146'), ('\u201cskip this, it is called muKa\u201d', '1'),
        ('where to find what in the booklet', '46'), ('the names of the files in the heap', '589a'), ('\u201cthe booklet\u2019s tables are up there\u201d', '4'),
        ('the end', '1'))


def folds():
    p = Page()
    p.title('HOW IT IS DONE')
    y = p.text(LEFT, 122, RIGHT - LEFT, """
Every program that opens a file looks for something it knows, in a place it knows, and leaves the rest alone. Here is this file from its first byte to its last, and who is looking at what. A small dot: only as one of the files on the disc.
""")
    y += 34
    x0 = LEFT + 199
    for i, (ext, _, _) in enumerate(FACES):
        x = x0 + i * 14
        p.raw('q .7 -.714 .714 .7 %g %g cm' % (x + 2, y - 11))
        p.line(0, 0, '^%s^' % ext, 8.6, RED)
        p.raw('Q')
        p.raw('.55 .3 .15 RG .3 w %g %g m %g %g l S' % (x, y - 6, x, y + len(ROWS) * 15 - 10))
    d = Drawing()
    for label, who in ROWS:
        inside = label not in ('the size of a picture', 'the picture', 'the end') and 'called' not in label
        p.line(LEFT + (9 if inside else 0), y, label, 9.6)
        for c in who:
            k = int(c, 16) - 1
            d.leather(oval(x0 + k * 14, y - 3.2, 2 if c == '6' and who != '6' else 4.2))
        y += 15
    p.draw(d, 0, 0, 1)
    p.text(LEFT, y + 9, RIGHT - LEFT, """
A disc reader ignores the first 32,768 bytes of a disc. That is exactly the size of a small Game Boy game.

The picture on the cover is not a copy of the portrait. The first row of the portrait ends in two hundred dark dots, and to a PDF reader those dots are letters: *here begins a picture*. Both read on from there.
""", 10.2, 13.6)
    return p


def letters():
    p = Page()
    p.title('THE LETTERS')
    y = p.text(LEFT, 122, RIGHT - LEFT, """
Said in their order, the twenty letters of Java are a story. *Hana caraka:* there were two messengers. *Data sawala:* they quarrelled. *Padha jayanya:* they were equally strong. *Maga bathanga:* here lie the two of them.
""")
    y += 24
    for i, name in enumerate(ORDER):
        x = LEFT + 33 + i % 5 * 65.5
        yy = y + i // 5 * 50
        d = Drawing()
        wide, path = glyph(name)
        k = 19.5 / 546
        d.leather(moved(path, shift(-wide * k / 2, 0, k)))
        p.draw(d, x, yy + 6, 1.0)
        p.line(x, yy + 26, '*%s*' % name, 10.5, RED, align=0.5)
    y += 4 * 50 + 14
    y = p.text(LEFT, y, RIGHT - LEFT, """
Every face of this file keeps one letter. Put them side by side in the order of the faces, and they make a spell, invented for this file, to be said at the foot of the mountain. This booklet has shown you its letter already: it was on the door.
""")
    y += 6
    for i, (ext, _, _) in enumerate(FACES):
        x = LEFT + 16.4 + i * 32.8
        d = Drawing()
        d.leather(shape([(-14.5, 32), (-14.5, 7), (-9, 1), (0, -1.5), (9, 1), (14.5, 7), (14.5, 32)], [(14.5, 32), (-14.5, 32)]))
        d.cut(shape([(-12.5, 30), (-12.5, 8), (-8, 3), (0, 1), (8, 3), (12.5, 8), (12.5, 30)], [(12.5, 30), (-12.5, 30)]))
        p.draw(d, x, y, 1.0)
        p.line(x, y + 42, '^%s^' % ext, 8.6, RED, align=0.5)
    return p


def back():
    p = Page()
    p.title('THE WORKSHOP')
    p.text(LEFT, 122, RIGHT - LEFT, """
Everything in this file was made for it: the drawings, the game and its music, the letters at the head of this page, the assemblers and the compressor, and the program that folds it all together. That program is in the file as well. Say

`python3 dasamuka.pdf`

and the booklet draws itself again, with the nine others, and compares every byte.

There is no network in it, and nothing that writes to your disk unless you ask.

The shapes of the Javanese letters come from the typeface Noto Sans Javanese, by the Noto Project Authors, under the SIL Open Font License. The rest is in the public domain (CC0).

Made by Claude, an AI made by Anthropic, in December 2026.

There is more about it at `github.com/rayhandestian/dasamuka`.
""")
    for i in range(3):
        x, k = 84 + i * 42, 0.128 * (1 + 0.14 * i)
        p.rods([(x, 8)])
        p.stamp('Giant', x, TRUNK + 1, k)
        x = 268 + i * 38
        p.rods([(x, 8)])
        p.stamp('Monkey' if i else 'White', x, TRUNK + 1, k * 0.95)
    return p


TITLES = ['DASAMUKA', 'THE STORY', 'HOW TO PLAY', 'WHAT HE THROWS', 'TEN FACES', 'HOW IT IS DONE', 'THE LETTERS', 'THE WORKSHOP']


def capitals(pdf, used):
    """The leather capitals as a font. Object number."""
    procs, codes, widths = b'', b'', []
    for ch in map(chr, range(32, 91)):
        wide, path = (SPACE - GAP, []) if ch == ' ' else capital(ch) if ch in used else (-GAP, [])
        wide += GAP
        widths.append(b'%d' % wide)
        if wide:
            # the font's own y runs up, the letters' down
            name = b'/space' if ch == ' ' else b'/' + ch.encode()
            text = b'%d 0 -16 -20 %d 120 d1\n1 0 0 -1 0 100 cm\n' % (wide, wide + 5) + outline(path).encode() + b' f'
            codes += b'%d%s ' % (ord(ch), name)
            procs += b'%s %d 0 R' % (name, pdf.stream(text))
    cmap = pdf.stream(b'/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CMapName /Leather def /CMapType 2 def '
                      b'1 begincodespacerange <00> <FF> endcodespacerange 1 beginbfrange <20> <5A> <0020> endbfrange '
                      b'endcmap CMapName currentdict /CMap defineresource pop end end')
    return pdf.add(b'<</Type/Font/Subtype/Type3/Name/L/FontMatrix[.01 0 0 .01 0 0]/FontBBox[-16 -20 160 120]/CharProcs<<%s>>'
                   b'/Encoding<</Type/Encoding/Differences[%s]>>/FirstChar 32/LastChar 90/Widths[%s]/ToUnicode %d 0 R/Resources<<>>>>'
                   % (procs, codes, b' '.join(widths), cmap))


def build(pdf, palette, read):
    """Fill in pdf. palette belongs to the portrait; read(name) gives the text
    of a file of the game. Returns (root, info)."""
    num = lambda n: b'%d 0 R' % n
    fonts = {}
    for key, name in (('R', b'Times-Roman'), ('I', b'Times-Italic'), ('B', b'Times-Bold'), ('C', b'Courier')):
        fonts[key] = pdf.add(b'<</Type/Font/Subtype/Type1/BaseFont/%s/Encoding/WinAnsiEncoding>>' % name)

    def picture(pal, rows, times=1):
        colours = pal[:3 * (1 + max(max(r) for r in rows))]
        data = b''.join(bytes(v for v in r for _ in range(times)) for r in rows for _ in range(times))
        return pdf.stream(data, b'/Type/XObject/Subtype/Image/Width %d/Height %d/BitsPerComponent 8/ColorSpace[/Indexed/DeviceRGB %d<%s>]'
                          % (len(rows[0]) * times, len(rows) * times, len(colours) // 3 - 1, colours.hex().encode()))
    fonts['L'] = capitals(pdf, ''.join(sorted(set(''.join(TITLES)))))
    images = {'Portrait': pdf.portrait(palette)}

    # another letter for the door
    x0, y0, x1, y1 = 752, 834, 848, 914
    scale = 2
    pal, rows = portrait.part(x0, y0, x1, y1, scale, 'wa')
    images['Door'] = picture(pal, rows)
    still_pal, still_rows = still.scene(read, opened=(5,), gone=(6, 9, 1), sway=-6, hearts=3, sprites=[
        ('hero_leap', 62, 72, 0, False), ('head_side', 124, 92, 1, True), ('fire1', 36, 100, 2, False), ('flame1', 96, 120, 2, False)])
    images['Still'] = picture(still_pal, still_rows, 4)
    art = drawings(read('tiles.txt'))
    for name, tile, pal in (('Fire1', 'fire1', 2), ('Fire2', 'fire2', 2), ('Rock', 'rock', 3), ('Wisp1', 'wisp1', 2)):
        shades = art[tile][2]
        c = SPRITES[pal]
        flat = lamp(0.75), c[1], c[2], c[3]
        images[name] = picture(b''.join(bytes(v) for v in flat), [bytes(r) for r in shades], 8)

    for name, d, paint in (('Giant', giant(), SHADOW), ('Monkey', monkey(), SHADOW), ('White', monkey(True), LEATHER),
                           ('Head', profile(), LEATHER), ('Face', frontal(), LEATHER)):
        images[name] = pdf.stream(ops(d, paint, int(name == 'Face')).encode(), b'/Type/XObject/Subtype/Form/BBox[-200 -520 200 120]')

    ramp = b'<</FunctionType 2/Domain[0 1]/C0[%s]/C1[%s]/N 1>>'
    light = pdf.add(b'<</ShadingType 3/ColorSpace/DeviceRGB/Coords[210 215 0 210 215 420]/Extend[true true]/Function<</FunctionType 3/Domain[0 1]'
                    b'/Bounds[.5]/Encode[0 1 0 1]/Functions[%s%s]>>>>' % (ramp % (b'1 .965 .83', b'1 .90 .67'), ramp % (b'1 .90 .67', b'.95 .69 .37')))
    kids, tree = [], pdf.add()
    pages = [cover({'door': (x0, y0, x1 - x0, y1 - y0)}), story(), play(art), throws(), faces(), folds(), letters(), back()]
    # everybody stands behind the trunk, so it is drawn last
    for i in range(1, len(pages)):
        images['Trunk%d' % (i + 1)] = pdf.stream(ops(trunk(i + 1), dict(LEATHER, cut=AMBER)).encode(),
                                                b'/Type/XObject/Subtype/Form/BBox[0 0 %d %d]' % (W, H))
        pages[i].raw('/Trunk%d Do' % (i + 1))
    shared = pdf.add(b'<</Font<<%s>>/Shading<</Light %s>>/XObject<<%s>>>>' % (
        b''.join(b'/%s %s' % (k.encode(), num(v)) for k, v in fonts.items()), num(light),
        b''.join(b'/%s %s' % (k.encode(), num(v)) for k, v in images.items())))
    for page in pages:
        content = pdf.stream(b'\n'.join(page.out))
        kids.append(pdf.add(b'<</Type/Page/Parent %s/MediaBox[0 0 %d %d]/Contents %s/Resources %s>>' % (num(tree), W, H, num(content), num(shared))))
    pdf.set(tree, b'<</Type/Pages/Count %d/Kids[%s]>>' % (len(kids), b' '.join(map(num, kids))))
    root = pdf.add(b'<</Type/Catalog/Pages %s/Lang(en)/PageLayout/SinglePage/ViewerPreferences<</DisplayDocTitle true>>>>' % num(tree))
    info = pdf.add(b'<</Title(Dasamuka: a booklet to keep beside the lamp)/Author(Claude)>>')
    return root, info
