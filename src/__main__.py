"""The puppeteer: makes the whole file again, out of the source inside it.

    python3 dasamuka.py              make it, and compare it with this file
    python3 dasamuka.py --faces DIR  make it, and put it in DIR under ten names
    python3 dasamuka.py --map        say who reads which bytes
    python3 dasamuka.py --ask PATH   say how many faces other files have

Any of the ten names will do. They install nothing, fetch nothing and leave
nothing behind; only --faces writes anything.
"""
import hashlib
import json
import os
import sys
import time
from binascii import crc32
from zipfile import ZipFile

sys.dont_write_bytecode = True          # nothing is left behind
HERE = os.path.dirname(__file__) or '.'
PACKED = os.path.isfile(HERE)           # running out of the archive, not out of a folder
NAMES = 'png html gb pdf epub iso sh jar zip py'.split()

SOURCES = """README.txt LICENSE.txt __main__.py ask.py plugin.yml
forge/__init__.py forge/deflate.py forge/png.py forge/pdf.py forge/share.py forge/zipw.py forge/iso.py forge/crcfix.py
forge/layout.py forge/raster.py forge/gbasm.py forge/x86.py forge/jvm.py
art/__init__.py art/pen.py art/puppet.py art/portrait.py art/title.py art/aksara.py art/OFL.txt art/vector.py
game/__init__.py game/build.py game/art.py game/music.py game/still.py game/tiles.txt game/font.txt game/logo.txt
game/main.asm game/fight.asm game/scenes.asm game/sound.asm game/text.asm
stage/__init__.py stage/build.py stage/loader.html stage/page.html stage/page.css stage/zip.js stage/page.js
stage/leaf.js stage/gb.js stage/pc.js
booklet/__init__.py booklet/build.py booklet/type.py
tale/__init__.py tale/build.py tale/en.txt tale/id.txt
boot/__init__.py boot/build.py boot/boot.asm
herald/__init__.py herald/build.py
duta/__init__.py duta/build.py duta/duta.j""".split()

MANIFEST = b'Manifest-Version: 1.0\r\nMain-Class: duta.Main\r\nCreated-By: the puppeteer\r\n\r\n'
WIDTH, HEIGHT = 1920, 1200
MAP_ROOM = 2400                 # bytes set aside for map.json

STEPS = (('.png', 'the portrait, %d by %d' % (WIDTH, HEIGHT)), ('.gb', 'the game'), ('.pdf', 'the booklet'), ('.iso', 'the shadow'),
         ('.sh', 'the herald'), ('.jar', 'the envoy'), ('.html', 'the stage'), ('.epub', 'the tale'), ('.zip', 'the workshop'),
         ('.py', 'and I fold them together'))
HELLO = 'I am the tenth face, the puppeteer. I take the others out of my own chest and\nmake them again. It takes about a quarter of a minute.\n'
SAME = ('\n%d bytes made again, and every one of them is where it was.\nsha256 %s\n\nMy letter is YA:\n\n%s\n')


def read(name):
    if PACKED:
        with ZipFile(HERE) as z:
            return z.read(name)
    with open(os.path.join(HERE, *name.split('/')), 'rb') as f:
        return f.read().replace(b'\r\n', b'\n')


def build(say=lambda ext: None):
    """Returns (the file, its regions)."""
    from art import portrait
    from booklet import build as booklet
    from boot import build as boot
    from duta import build as duta
    from forge import layout, share, zipw
    from game import build as game
    from herald import build as herald
    from stage import build as stage
    from tale import build as tale

    in_game = lambda name: read('game/' + name).decode('ascii')
    say('.png')
    palette, rows = share.arrange(*portrait.picture(WIDTH, HEIGHT))
    say('.gb')
    rom, _ = game.build(in_game)
    say('.pdf')
    leaves = layout.ready(lambda pdf: booklet.build(pdf, palette, in_game))
    say('.iso')
    shadow = boot.build(read)
    say('.sh')
    voice = herald.build()
    say('.jar')
    made = duta.build(read, WIDTH)
    say('.html')
    made['stage.html'] = stage.build(read)
    made['transcript.txt'] = transcript().encode()
    made['map.json'] = b' ' * MAP_ROOM
    say('.epub')
    book = tale.build(read, SOURCES + sorted(made))
    say('.zip')
    entry = zipw.Entry
    entries = [entry('mimetype', b'application/epub+zip', store=True), entry('META-INF/container.xml', tale.CONTAINER)]
    entries += [entry(n, read(n)) for n in SOURCES[:2]]
    entries += [entry(n, book[n]) for n in book]
    entries += [entry('META-INF/MANIFEST.MF', MANIFEST)]
    entries += [entry(n, made[n], store=n == 'map.json') for n in sorted(made)]
    entries += [entry(n, read(n)) for n in SOURCES[2:]]
    by_name = {e.name.decode(): e for e in entries}
    say('.py')

    def on_layout(regions, places):
        """The page wants to know where everything is."""
        e = by_name['map.json']
        text = json.dumps(dict(places, regions=[list(r) for r in regions]), separators=(',', ':'), sort_keys=True).encode()
        if len(text) > MAP_ROOM:
            raise ValueError('map.json needs %d bytes' % len(text))
        e.data = e.packed = text.ljust(MAP_ROOM)
        e.crc = crc32(e.data)

    return layout.assemble(rom, palette, rows, shadow, voice, read('stage/loader.html').replace(b'\n', b''), entries,
                           by_name['stage.html'], leaves, b'The tenth face makes the other nine: python3 on this file.\nWhat follows is the end of a PDF, and the end of a picture:', on_layout)


def letter():
    from herald.build import sign
    text = '\n'.join('  ' + ln for ln in sign('ya', 5))
    try:
        text.encode(sys.stdout.encoding or 'ascii')
    except UnicodeEncodeError:
        text = text.translate({ord(c): '#' for c in set(text) if c > '~'})
    return text


def transcript():
    from herald.build import sign
    steps = ''.join('  %-6s %s\n' % s for s in STEPS)
    return HELLO + '\n' + steps + SAME % (1 << 20, '@SUM@', '\n'.join('  ' + ln for ln in sign('ya', 5)))


def main(args):
    if args[:1] == ['--ask'] and args[1:]:
        import ask
        return ask.main(args[1:])
    if args and args[0] not in ('--map', '--faces') or len(args) != {'--faces': 2}.get(args[0] if args else '', len(args[:1])):
        print(__doc__.strip())
        return 2
    quiet = args[:1] == ['--map']
    if args[:1] == ['--faces']:
        os.makedirs(args[1], exist_ok=True)
    began = [0.0]
    words = dict(STEPS)

    def say(ext):
        if quiet:
            return
        now = time.time()
        if began[0]:
            print('%5.1f s' % (now - began[0]))
        began[0] = now
        print('  %-6s %-32s' % (ext, words[ext]), end='', flush=True)

    if not quiet:
        print(HELLO)
    made, regions = build(say)
    if quiet:
        for start, end, what, who in regions:
            print('%06x  %8d  %-46s %s' % (start, end - start, what, who.replace(' ', ', ')))
        return 0
    print('%5.1f s' % (time.time() - began[0]))
    digest = hashlib.sha256(made).hexdigest()
    if args[:1] == ['--faces']:
        places = [os.path.join(args[1], 'dasamuka.' + ext) for ext in NAMES]
        index = os.path.join(args[1], 'index.html')     # for web servers, if there is one of him already
        if os.path.exists(index):
            with open(index, 'rb') as f:
                places += [index] * (f.read(41)[37:] == b'daSa')
        for place in places:
            with open(place, 'wb') as f:
                f.write(made)
        print('\nTen files of %d bytes in %s\nsha256 %s' % (len(made), args[1], digest))
        return 0
    if not PACKED:
        print('\n%d bytes\nsha256 %s' % (len(made), digest))
        return 0
    with open(HERE, 'rb') as f:
        mine = f.read()
    if mine == made:
        print(SAME % (len(made), digest, letter()))
        return 0
    if mine in made:
        print('\n%d bytes made again. This file is a piece of them, from %06x on: did you take\nit off the disc?\nsha256 %s\n\n%s'
              % (len(made), made.index(mine), digest, letter()))
        return 0
    if len(mine) != len(made):
        print('\nI made %d bytes, and this file has %d. It is not what it was.' % (len(made), len(mine)))
    else:
        wrong = [i for i in range(len(made)) if mine[i] != made[i]]
        print('\n%d bytes are not what they were. The first is at %06x.' % (len(wrong), wrong[0]))
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
