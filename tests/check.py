"""Is it all ten things?

    python3 tests/check.py
    python3 tests/check.py --mounted DIR    if the disc is open in DIR

Reads the file with programs that know nothing about it, as many of them as
there are on this machine, and with a few small readers written here, which
share no code with the writers in src/. Needs nothing but Python; says what it
could not try.
"""
import hashlib
import io
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = 'png html gb pdf epub iso sh jar zip py'.split()
FILE = os.path.join(ROOT, 'dasamuka.png')
B = open(FILE, 'rb').read()
failed, skipped = [], []
sys.dont_write_bytecode = True


def check(what, ok, detail=''):
    print('%s  %s%s' % ('  ok  ' if ok else 'FAILED', what, '  (%s)' % detail if detail else ''))
    if not ok:
        failed.append(what)


def tool(*args, **kw):
    """(exit code, output) of a program, or None if it is not here."""
    path = shutil.which(args[0])
    if path and 'system32' in path.lower():
        path = None             # not a shell, but the door to one that may not be there
    try:
        p = path and subprocess.run((path,) + args[1:], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=300, **kw)
    except OSError:
        p = None                # it is here, and will not start
    if not p or b'Unable to locate a Java' in p.stdout:         # what a Mac says that has none
        if args[0] not in skipped:
            skipped.append(args[0])
        return None
    return p.returncode, p.stdout


def node(*args):
    """The same for Node, if it is not too old for what is asked of it."""
    r = tool('node', '--version')
    old = r and int(re.match(rb'v(\d+)', r[1]).group(1)) < 14
    if old and 'node' not in skipped:
        skipped.append('node')
    return None if old else r and tool('node', '-e', *args)


def put(path, data):
    with open(path, 'wb') as f:
        f.write(data)


def be(p, n=4, b=B):
    return int.from_bytes(b[p:p + n], 'big')


def le(p, n=4, b=B):
    return int.from_bytes(b[p:p + n], 'little')


def one_file():
    print('\nOne file')
    digests = {hashlib.sha256(open(os.path.join(ROOT, 'dasamuka.' + e), 'rb').read()).hexdigest() for e in NAMES}
    digests.add(hashlib.sha256(open(os.path.join(ROOT, 'index.html'), 'rb').read()).hexdigest())
    check('the ten names and index.html hold the same bytes', len(digests) == 1, min(digests))
    check('it is a whole mebibyte', len(B) == 1 << 20)
    code, out = tool(sys.executable, FILE)
    check('it makes itself again', code == 0 and b'every one of them is where it was' in out, out.decode('utf-8', 'replace')[-300:] if code else '')
    code, out = tool(sys.executable, os.path.join(ROOT, 'src'))
    check('src/ makes the same file', digests.pop().encode() in out)


def chunks(at):
    """The PNG chunks from a signature at an offset: (name, start, length, CRC is right)."""
    assert B[at:at + 8] == b'\x89PNG\r\n\x1a\n'
    at += 8
    while True:
        n, name = be(at), B[at + 4:at + 8]
        yield name, at + 8, n, zlib.crc32(B[at + 4:at + 8 + n]) == be(at + 8 + n)
        at += 12 + n
        if name == b'IEND':
            assert at == len(B)
            return


def png():
    print('\n.png')
    found = {}
    for title, at in (('picture', 0), ('picture on the disc', B.rindex(b'\x89PNG\r\n\x1a\n', 0, B.index(b'PLTE', 1 << 19)))):
        parts = list(chunks(at))
        check('%s: chunks %s, every CRC right' % (title, ' '.join(p[0].decode() for p in parts)), all(p[3] for p in parts))
        check('%s: strangers are marked as such' % title, all(p[0][0] & 32 and p[0][1] & 32 and not p[0][2] & 32 for p in parts
                                                            if p[0] not in (b'IHDR', b'PLTE', b'IDAT', b'IEND')))
        w, h = be(at + 16), be(at + 20)
        idat = [p for p in parts if p[0] == b'IDAT'][0]
        d = zlib.decompressobj()
        rows = d.decompress(B[idat[1]:idat[1] + idat[2]])
        check('%s: %d by %d pixels, and not a byte left over' % (title, w, h), len(rows) == h * (w + 1) and d.eof and not d.unused_data)
        found[title] = w, h, rows, idat
    w, h, rows, idat = found['picture']
    text = re.search(rb'(\d+) 0 obj\n<<.*?/Length (\d+)>>stream\n', rows[:w + 1], re.S)
    d = zlib.decompressobj()
    start = B.index(text.group(), idat[1]) + len(text.group())
    again = d.decompress(B[start:start + int(text.group(2))])
    check('the first row of pixels ends in a PDF object, which holds the other rows', d.eof and again == rows[w + 1:])


def html():
    print('\n.html')
    # what a browser does to the bytes on the way into the page
    at = B.index(b'<plaintext>') + 11
    text = B[at:].replace(b'\r\n', b'\n').replace(b'\r', b'\n')
    table = text.index(b'\n@@NL') + 5
    out, k = bytearray(), 0
    for i, line in enumerate(text.split(b'\n')):
        if i:
            v = (text[table + k // 3] - 65) // 3 ** (k % 3) % 3
            out += (b'\n', b'\r', b'\r\n')[v]
            k += 1
        out += line
    check('the page can undo what the browser did to its line endings', bytes(out) == B[at:], '%d of them' % k)
    head = B[:at]
    check('one tag opens the page, and nothing before it looks like one', head.index(b'<') == 0x150 and b'<script>' in head)


def cartridge():
    print('\n.gb')
    for title, rom in (('from the start', B[:32768]), ('by itself', zipfile.ZipFile(FILE).read('game.gb'))):
        x = 0
        for v in rom[0x134:0x14d]:
            x = x - v - 1 & 255
        check('header checksum, %s' % title, x == rom[0x14d], rom[0x134:0x13f].rstrip(b'\0').decode())
        check('no mapper, 32 KB, runs in colour and in grey', rom[0x147:0x149] == b'\0\0' and rom[0x143] == 0x80)
    try:
        import PIL                                  # PyBoy's pictures need it
        from pyboy import PyBoy
        assert PIL
    except ImportError:
        skipped.append('pyboy')
        return
    for colour in (True, False):
        p = PyBoy(os.path.join(ROOT, 'dasamuka.gb'), window='null', cgb=colour)
        for _ in range(600):
            p.tick(1, True)
        check('PyBoy shows the title, %s' % ('in colour' if colour else 'in grey'), len(p.screen.image.convert('RGB').getcolors()) >= 4)
        p.stop(save=False)


def pdf():
    print('\n.pdf')
    head = B.index(b'%PDF-')
    check('the header is in the first kilobyte', head < 1024, 'byte %d' % head)

    def walk(b, shift, title):
        """Follow the last startxref in b, with offsets counted from shift."""
        at = int(b[b.rindex(b'startxref') + 9:].split()[0]) + shift
        assert not b[at:].index(b'xref') or not b[at:b.index(b'xref', at)].strip()
        at = b.index(b'xref', at)
        n = int(b[at + 5:at + 30].split()[1])
        first = b.index(b'\n', at + 5) + 1
        good = 0
        for i in range(1, n):
            p = int(b[first + 20 * i:first + 20 * i + 10]) + shift
            good += b[p:p + 400].lstrip().startswith(b'%d 0 obj' % i)
        check('%s: all %d objects are where the table says' % (title, n - 1), good == n - 1)
    walk(B, head, 'counting from the header')
    walk(B, 0, 'counting from the start of the file')
    files = disc()
    walk(files['04 booklet.pdf'], 0, 'the copy on the disc')
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, 'b.pdf')
        put(path, files['04 booklet.pdf'])
        for f in (os.path.join(ROOT, 'dasamuka.pdf'), path):
            r = tool('qpdf', '--check', f)
            r and check('qpdf finds nothing wrong', r[0] == 0 and b'WARNING' not in r[1])
            r = tool('pdftotext', f, '-')
            r and check('pdftotext reads it', b'THE WORKSHOP' in r[1] and b'rror' not in r[1])
            r = tool('mutool', 'draw', '-F', 'txt', f)
            r and check('mutool reads it', b'THE WORKSHOP' in r[1])


def archive():
    print('\n.zip .jar .epub .py')
    z = zipfile.ZipFile(FILE)
    check('Python: every member is sound', z.testzip() is None, '%d members' % len(z.namelist()))
    r = tool('unzip', '-tqq', os.path.join(ROOT, 'dasamuka.zip'))
    r and check('unzip agrees', r[0] == 0)
    src = os.path.join(ROOT, 'src')
    ours = [n for n in z.namelist() if os.path.exists(os.path.join(src, *n.split('/')))]
    check('the sources in it are the ones in src/', len(ours) > 50 and all(
        z.read(n) == open(os.path.join(src, *n.split('/')), 'rb').read().replace(b'\r\n', b'\n') for n in ours), '%d files' % len(ours))
    r = tool('java', '-Djava.awt.headless=true', '-jar', os.path.join(ROOT, 'dasamuka.jar'))
    r and check('java runs it', r[0] == 0 and b'I am the eighth face' in r[1])
    book = disc()['05 tale.epub']
    check('the book on the disc begins with its type, as it must', book[:4] == b'PK\3\4' and book[30:58] == b'mimetypeapplication/epub+zip')
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, 'tale.epub')
        put(path, book)
        z = zipfile.ZipFile(io.BytesIO(book))
        listed = {os.path.normpath(os.path.join('tale', h)).replace('\\', '/') for h in re.findall(r'href="([^"]+)" media', z.read('tale/tale.opf').decode())}
        held = {n for n in z.namelist() if n not in ('mimetype', 'tale/tale.opf') and not n.startswith('META-INF')}
        check('the book lists everything it holds', listed == held)
        r = tool('epubcheck', path)
        r and check('epubcheck finds nothing wrong', b'0 fatals / 0 errors / 0 warnings' in r[1])


def disc():
    """{name: contents} according to the Joliet folder."""
    p = 16 * 2048
    while B[p] != 2:
        assert B[p + 1:p + 6] == b'CD001' and B[p] != 255
        p += 2048
    at, size = le(p + 156 + 2), le(p + 156 + 10)
    out, q = {}, at * 2048
    while B[q] and q < at * 2048 + size:
        if not B[q + 25] & 2:
            name = B[q + 33:q + 33 + B[q + 32]].decode('utf-16-be').split(';')[0]
            start, length = le(q + 2) * 2048, le(q + 10)
            out[name] = B[start:start + length]
        q += B[q]
    return out


def iso():
    print('\n.iso')
    files = disc()
    check('nine files on the disc, and the sixth is missing', [n[:2] for n in sorted(files)] == '01 02 03 04 05 07 08 09 10'.split(), ', '.join(sorted(files)))
    boot = 17 * 2048
    check('it says it can start a PC', B[boot + 7:boot + 30] == b'EL TORITO SPECIFICATION')
    check('each of the nine is a piece of the whole', all(f in B for f in files.values()), 'they add up to %d bytes' % sum(map(len, files.values())))
    r = tool('isoinfo', '-J', '-f', '-i', os.path.join(ROOT, 'dasamuka.iso'))
    r and check('isoinfo sees the same files', all(n.encode() in r[1] for n in files))
    r = tool('xorriso', '-indev', os.path.join(ROOT, 'dasamuka.iso'), '-lsl')
    r and check('xorriso too', all(n.encode() in r[1] for n in files))
    r = node('''
        const fs = require("fs"), vm = require("vm"), b = fs.readFileSync(process.argv[1]);
        vm.runInThisContext(fs.readFileSync(process.argv[2], "utf8") + ";globalThis.PC = PC");
        const pc = new PC(b.slice(b.readUInt32LE(26 * 2048 + 40) * 2048).slice(0, b.readUInt16LE(26 * 2048 + 38) * 512));
        for (let i = 0; i < 200; i++) pc.run();
        const eyes = new Set(), px = new Uint32Array(64000); pc.paint(px);
        for (let i = 240; i < 250; i++) eyes.add(pc.dac[i * 3]);
        console.log(new Set(px).size > 100 && eyes.has(63) ? "awake" : "asleep");''', FILE, os.path.join(ROOT, 'src', 'stage', 'pc.js'))
    r and check('the boot program draws its picture and opens its eyes', b'awake' in r[1], r[1].decode()[-200:].strip())


def mounted(folder):
    print('\nThe disc, as this computer shows it')
    for name, data in sorted(disc().items()):
        try:
            check(name, open(os.path.join(folder, name), 'rb').read() == data, '%d bytes' % len(data))
        except OSError as e:
            check(name, False, str(e))


def shell():
    print('\n.sh')
    for name in ('sh', 'dash', 'bash', 'zsh', 'mksh', 'busybox'):
        r = tool(*(['busybox', 'sh'] if name == 'busybox' else [name]) + [os.path.join(ROOT, 'dasamuka.sh')])
        if r:
            shown = r[1].split(b'\x1b[2J')[-1]
            check('%s shows the face, and leaves it on the screen' % name, r[0] == 0 and b'My letter is PA' in shown and b'not found' not in shown)


def strangers():
    """Files with two faces, as attackers make them; and what the page and the puppeteer say about them."""
    print("\nOther people's files")
    sys.path.insert(0, os.path.join(ROOT, 'src'))
    import ask

    def packed(*names):
        f = io.BytesIO()
        with zipfile.ZipFile(f, 'w') as z:
            for n in names:
                z.writestr(n, 'x')
        return f.getvalue()
    rar = b'Rar!\x1a\x07\x00\xcf\x90s\x00\x00\x0d\x00'
    hosts = {'jpg': b'\xff\xd8\xff\xe0\0\x10JFIF\0', 'png': B[:33], 'bmp': b'BM\x3a\0\0\0', 'gif': b'GIF89a\1\0\1\0\0\0\0',
             'lnk': b'L\0\0\0\1\x14\2\0\0\0\0\0', 'exe': b'MZ\x90\0\3\0', 'ole': b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1', 'ttf': b'\0\1\0\0\0\x0f',
             'chm': b'ITSF\3\0\0\0', 'pdf': b'%PDF-1.4\n%\xe2\xe3\n', 'rar': rar, 'zip': packed('a')}
    guests = {'hta': b'<script language="VBScript">CreateObject("WScript.Shell")</script>', 'php': b'<?php system($_GET[0]); ?>',
              'phar': b'<?php __HALT_COMPILER(); ?>', 'zip': packed('a', 'b'), 'jar': packed('META-INF/MANIFEST.MF'), 'rar': rar}
    # who was seen with whom, according to "On the Abuse and Detection of Polyglot Files" (arXiv 2407.01529), table 1
    seen = {'hta': 'jpg png bmp gif lnk exe ole rar zip ttf chm pdf', 'php': 'jpg png bmp gif ttf rar zip lnk pdf', 'phar': 'jpg png bmp gif',
            'zip': 'jpg png gif pdf bmp', 'jar': 'jpg png gif pdf ole bmp', 'rar': 'jpg png bmp gif'}
    samples = [((g, h), hosts[h] + bytes(9000) + guests[g]) for g in seen for h in seen[g].split()]
    samples += [(('js', h), sign + b'/*' + bytes(300) + b'*/=1;alert(1)') for h, sign in (('gif', b'GIF89a'), ('bmp', b'BM'))]
    samples += [(('ps1', h), hosts[h] + b'<#' + bytes(300) + b'#>\nWrite-Host hello') for h in ('jpg', 'bmp', 'gif')]
    # and some that somebody thought of while testing this
    samples += [(('gif', 'php'), b'GIF89a<?=strrev("olleh")?>'), (('jpg', 'html'), hosts['jpg'] + bytes(50000) + b'<svg onload="alert(1)">'),
                (('jpg', 'js'), b'\xff\xd8\xff\xe0/*' + bytes(300) + b'*/=1;alert(1)'), (('wav', 'jar'), b'RIFF\0\0\0\0WAVE' + guests['jar']),
                (('jpg', '7z'), hosts['jpg'] + b"7z\xbc\xaf'\x1c\0\4" + b'\1' * 9 + bytes(3) + b'\1' * 4 + bytes(4)),
                (('zip', 'zip2'), packed('a') + packed('b')), (('zip', 'jar', 'epub'), packed('META-INF/MANIFEST.MF', 'META-INF/container.xml'))]
    good = 0
    for names, b in samples:
        found = ask.faces(b)
        good += set(names) <= {n for n, _ in found} and not ask.kin(found, b)
    check('it knows the pairs that were seen in attacks', good == len(samples), '%d of %d' % (good, len(samples)))
    check('and himself', [n for n, _ in ask.faces(B)] == NAMES)
    ours = [os.path.join(d, n) for d, _, names in os.walk(os.path.join(ROOT, 'src')) for n in names if n[-4:] != '.pyc']
    lone = [p for p in ours if len(ask.faces(ask.load(p))) < 2 or ask.kin(ask.faces(ask.load(p)), ask.load(p))]
    check('and nothing strange in src/', len(lone) == len(ours), ', '.join(set(ours) - set(lone)))
    with tempfile.TemporaryDirectory() as d:
        for i, (_, b) in enumerate(samples + [((), ask.load(p)) for p in ours] + [((), f) for f in disc().values()]):
            put(os.path.join(d, '%04d' % i), b)
        r = node("""
            const fs = require("fs"), vm = require("vm"), [dir, zip, page] = process.argv.slice(1), text = (p) => fs.readFileSync(p, "utf8");
            vm.runInThisContext('const latin = new TextDecoder("windows-1252");' + text(zip).split("const u16")[1].replace(/^/, "const u16").split("const files")[0]
                + "const SIGNS" + text(page).split("const SIGNS")[1].split("const COUNT")[0] + ";globalThis.ask = (b) => { const f = facesOf(b); return [f, !!kin(f, b)]; }");
            for (const n of fs.readdirSync(dir).sort()) console.log(JSON.stringify(ask(new Uint8Array(fs.readFileSync(dir + "/" + n)))));
            """, d, os.path.join(ROOT, 'src', 'stage', 'zip.js'), os.path.join(ROOT, 'src', 'stage', 'page.js'))
        if r:
            here = []
            for n in sorted(os.listdir(d)):
                b = ask.load(os.path.join(d, n))
                here.append([[list(f) for f in ask.faces(b)], bool(ask.kin(ask.faces(b), b))])
            there = [json.loads(ln) for ln in r[1].decode('utf-8').splitlines()] if not r[0] else r[1][-300:]
            odd = [pair for pair in zip(here, there) if pair[0] != pair[1]]
            check('the page and the puppeteer agree about all of them', here == there, str(odd or there)[:300] if here != there else '%d files' % len(here))


def tools():
    print('\nThe workshop')
    sys.path.insert(0, os.path.join(ROOT, 'src'))
    from forge import crcfix, deflate
    rnd = random.Random(10)
    good = 0
    for i in range(200):
        n = rnd.choice((0, 1, 2, 3, 100, 5000, 40000))
        data = bytes(rnd.choices(range(rnd.choice((1, 2, 7, 256))), k=n))
        if i % 3 == 0:
            data = data[:300] * (n // 300 + 1)
        good += zlib.decompress(deflate.zlib_stream(data)) == data
    check('the compressor and zlib understand each other', good == 200, '%d of 200' % good)
    good = 0
    for _ in range(200):
        a, b, want = os.urandom(rnd.randrange(50)), os.urandom(rnd.randrange(50)), rnd.getrandbits(32)
        good += zlib.crc32(a + crcfix.forge(a, b, want) + b) == want
    check('checksums can be made to order', good == 200, '%d of 200' % good)


if __name__ == '__main__':
    sys.stdout.reconfigure(errors='replace')
    if sys.argv[1:2] == ['--mounted']:
        mounted(sys.argv[2])
    else:
        for part in (one_file, png, html, cartridge, pdf, archive, iso, shell, strangers, tools):
            part()
    if skipped:
        print('\nNot on this machine, so not asked: ' + ', '.join(skipped))
    print('\n%s' % ('All of it.' if not failed else '%d things are wrong: %s' % (len(failed), '; '.join(failed))))
    sys.exit(bool(failed))
