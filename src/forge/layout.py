"""Where every byte goes.

    000000  PNG signature, IHDR
    000021  PNG chunk `daSa`, which a picture viewer skips, holding:
              000029  a comment line for sh, with a PDF header and Game Boy
                      vectors inside it
              000068  the one line of shell script that matters
              000100  Game Boy cartridge header
              000150  the web page's loader
              000a00  the game, up to 007fff
              008000  ISO 9660 descriptors, folder
                      then, each starting on a sector of its own, the boot
                      program and the files that the disc shows when it is
                      mounted: stage.html, game.gb, herald.sh, booklet.pdf,
                      the ZIP members, and a second beginning for the picture
            PLTE
            IDAT, the picture, whose first row of pixels begins a PDF object
            PNG chunk `muKa`, which ends that object and holds the PDF tables,
            then the ZIP directory, whose comment holds startxref and %%EOF
            IEND
    100000

A Game Boy ROM without a mapper chip is 32768 bytes long. The part of a CD that
ISO 9660 promises never to look at is the first 32768 bytes. They fit exactly.
"""
import re
from base64 import b64encode
from binascii import crc32

from . import iso, png, share, zipw
from .crcfix import forge
from .pdf import Pdf

CHUNK = 33                  # where daSa begins
DATA = CHUNK + 8
PDF_AT = DATA + 2
SCRIPT = 0x68
HEADER = 0x100
PAGE = 0x150
GAME = 0xa00
ROM = 0x8000
SIZE = 1 << 20              # a whole mebibyte: cartridges come in powers of two
SECTOR = iso.SECTOR

# Bytes that would mean something to a shell if they turned up in the binary
# fields it has to stumble over before it reaches its line.
UNWELCOME = set(b'\'"`$\\()<>|&;*?[]{}~#!=%\n')


def newlines(blob):
    """How to undo what an HTML parser does to line endings.

    It turns CR LF and lone CR into LF. One base-3 digit per resulting LF says
    which it was (0 LF, 1 CR, 2 CR LF)."""
    digits = []
    i, n = 0, len(blob)
    a, b = blob.find(b'\n'), blob.find(b'\r')
    while a >= 0 or b >= 0:
        if b < 0 or 0 <= a < b:
            digits.append(0)
            i = a + 1
            a = blob.find(b'\n', i)
        elif b + 1 < n and blob[b + 1] == 10:
            digits.append(2)
            i = b + 2
            a, b = blob.find(b'\n', i), blob.find(b'\r', i)
        else:
            digits.append(1)
            i = b + 1
            b = blob.find(b'\r', i)
    return digits


def pack(digits):
    digits = digits + [0] * (-len(digits) % 3)
    return bytes(65 + digits[k] + 3 * digits[k + 1] + 9 * digits[k + 2] for k in range(0, len(digits), 3))


def fix_header(rom):
    """Game Boy header and global checksums."""
    x = 0
    for b in rom[0x134:0x14d]:
        x = x - b - 1 & 255
    rom[0x14d] = x
    rom[0x14e:0x150] = b'\0\0'
    rom[0x14e:0x150] = (sum(rom) & 0xffff).to_bytes(2, 'big')


def aligned(n):
    return -(-n // SECTOR) * SECTOR


def loader_for(source, stage, prefix, offset, first_digit, rom_at):
    # what a chat shows of a link. Nobody sends one to a page on a disc
    text = re.sub(rb'<meta [a-z]+="(og|twitter):[^>]*>', b'', source) if offset else source
    for mark, value in ((b'@A@', stage.start()), (b'@B@', stage.start() + len(stage.packed)),
                        (b'@O@', offset), (b'@K@', first_digit), (b'@R@', rom_at)):
        text = text.replace(mark, b'%7d' % value)
    return text.replace(b'@P@', b64encode(prefix))


def ready(booklet):
    """Have booklet(pdf) draw its pages and return (root object, info object)."""
    pdf = Pdf(PDF_AT)
    return (pdf,) + tuple(booklet(pdf))


def assemble(rom, palette, rows, boot, herald, loader, entries, stage, booklet, remark=b'', on_layout=None):
    """Put it all together. Returns (bytes, regions).

    rom       32768 bytes with 0x00-0x3f, 0x43-0x47, 0x4b-0xff and 0x150-0x9ff unused
    palette   768 bytes, arranged by share.arrange
    rows      the picture, one byte for a pixel
    herald    a shell script whose first line ends in the number of the first
              line of the picture that follows it
    entries   zipw.Entry list; the first must be mimetype
    stage     the entry that the loader unpacks
    booklet   what ready() returned
    on_layout function(regions, places), called whenever offsets change; may
              alter the contents, but not the length, of stored entries
    """
    clean = bytearray(rom)
    assert len(clean) == ROM
    fix_header(clean)
    # The clean copy of the game is in the archive as well: some emulators see
    # an archive first, and look for a game in there.
    cartridge = zipw.Entry('game.gb', bytes(clean), store=True)
    width, height = len(rows[0]), len(rows)
    pdf, root, info = booklet
    body, where = pdf.body()
    packed, object_at = share.weave(rows, pdf.picture, pdf.colours, PDF_AT, 12)
    middle = png.chunk(b'PLTE', palette) + png.chunk(b'IDAT', packed)

    page2_at = ROM + iso.LENGTH * SECTOR
    boot_at = page2_at + SECTOR
    assert boot_at == 28 * SECTOR           # boot/build.py counts on it
    rom2_at = aligned(boot_at + len(boot) + len(cartridge.head()))
    cartridge.offset = rom2_at - len(cartridge.head())
    boot_part = boot.ljust(cartridge.offset - boot_at, b'\0') + cartridge.head()
    herald_at = rom2_at + ROM
    table_at = herald_at + len(herald)
    room = 0                    # characters set aside for the newline table
    total = 0
    fill = slack = 0            # bytes left over: whole sectors, and the rest
    for attempt in range(30):
        # sizes first; most of these depend on nothing but each other
        table = b'\n@@NL' + b'A' * room + b'\n'
        pdf_at = aligned(table_at + len(table))
        zip_at = aligned(pdf_at + len(body))
        members = zipw.locals_at(entries, zip_at)
        inner_dir = zipw.directory(entries, len(members), 0, zip_at)
        zip_end = zip_at + len(members) + len(inner_dir)
        png2_at = aligned(zip_end + 4) + fill
        data_end = png2_at + DATA + 9
        idat_at = data_end + 4 + 780 + 8
        tail_at = data_end + 4 + len(middle) + 8
        where[pdf.picture] = idat_at + object_at - pdf_at
        tail, pdf_end, startxref = pdf.tail(pdf_at, where, tail_at, root, info)
        tail += b' ' * slack
        dir_at = tail_at + len(tail)
        comment = remark + b'\nstartxref\n%d\n%%%%EOF\n' % startxref
        after = 4 + len(png.END)
        muka = tail + zipw.directory(entries + [cartridge], dir_at, len(comment) + after) + comment
        total = tail_at + len(muka) + after
        if total != SIZE:
            short = SIZE - total
            if fill + short < 0:
                raise ValueError('too big by %d bytes' % -(fill + short))
            step = short // SECTOR * SECTOR
            if step:
                fill += step
                continue
            slack += short
            continue

        regions = _regions(locals())
        if on_layout:
            on_layout(regions, dict(picture=png2_at, game=rom2_at, booklet=(pdf_at, pdf_end), herald=(herald_at, table_at),
                                    boot=(boot_at, rom2_at)))
            members = zipw.locals_at(entries, zip_at)
            inner_dir = zipw.directory(entries, len(members), 0, zip_at)
            muka = tail + zipw.directory(entries + [cartridge], dir_at, len(comment) + after) + comment

        files = [('01 portrait.png', png2_at, SIZE - png2_at), ('02 stage.html', page2_at, SIZE - page2_at),
                 ('03 game.gb', rom2_at, ROM), ('04 booklet.pdf', pdf_at, pdf_end - pdf_at),
                 ('07 herald.sh', herald_at, len(herald))]
        files += [(n, zip_at, zip_end - zip_at) for n in
                  ('05 tale.epub', '08 envoy.jar', '09 workshop.zip', '10 puppeteer.py')]
        assert all(a % SECTOR == 0 for _, a, _ in files)
        volume = iso.volume(SIZE // SECTOR, [(n, a // SECTOR, z) for n, a, z in files],
                            (boot_at // SECTOR, len(boot)), 'Dasamuka')
        assert ROM + len(volume) == page2_at

        # the head of the file, which four readers share
        head = bytearray(rom)
        head[0:DATA] = png.header(width, height) + (data_end - DATA).to_bytes(4, 'big') + b'daSa'
        head[DATA:0x40] = b'\n#%PDF-1.7'.ljust(0x40 - DATA)
        art = herald.index(b'\n', herald.index(b'exit')) + 1
        line = b'\ntail -c +%d "$0"|head -c %d;exit\n' % (herald_at + art + 1, len(herald) - art)
        head[SCRIPT:HEADER] = line.ljust(HEADER - SCRIPT, b'\0')
        fix_header(head)
        page = loader_for(loader, stage, bytes(head[:PAGE]), 0, 0, rom2_at)
        assert b'\n' not in page and page.endswith(b'<plaintext>')
        assert len(page) < GAME - PAGE, 'loader too long by %d' % (len(page) - GAME + PAGE + 1)
        head[PAGE:GAME] = page + b'\n' + bytes(GAME - PAGE - len(page) - 1)

        mid = bytearray(head + volume)
        mid += loader_for(loader, stage, b'', page2_at, 0, rom2_at).ljust(SECTOR, b'\0')
        mid += boot_part + clean + herald + table
        mid += bytes(pdf_at - len(mid)) + body
        mid += bytes(zip_at - len(mid)) + members + inner_dir
        mid += bytes(png2_at - len(mid))
        mid += png.header(width, height) + (9).to_bytes(4, 'big') + b'daSa' + b'00000000\n'
        assert len(mid) == data_end
        rest = middle + png.chunk(b'muKa', muka) + png.END

        # line endings, counted from the first <plaintext> and from the second
        begin = PAGE + len(page)
        page2 = loader_for(loader, stage, b'', page2_at, 0, rom2_at)
        begin2 = page2_at + len(page2)
        digits = newlines(bytes(mid[begin:]) + b'\0\0\0\0' + rest)
        skipped = len(newlines(bytes(mid[begin:begin2])))
        mid[page2_at:begin2] = loader_for(loader, stage, b'', page2_at, skipped, rom2_at)
        want = pack(digits)
        if len(want) > room:
            room = len(want) + 16
            fill = slack = 0
            continue
        mid[table_at + 5:table_at + 5 + len(want)] = want

        # Two daSa chunks end at the same place, so they must have the same
        # CRC: four bytes that only the longer one covers see to that. None of
        # the bytes chosen here may look like a line ending.
        for k in range(1 << 16):
            mid[data_end - 9:data_end - 1] = b'%08x' % k
            crc = crc32(mid[png2_at + CHUNK + 4:])
            four = forge(bytes(mid[CHUNK + 4:png2_at - 4]), bytes(mid[png2_at:]), crc)
            crc = crc.to_bytes(4, 'big')
            if not set(four + crc) & {10, 13}:
                break
        mid[png2_at - 4:png2_at] = four
        assert crc32(mid[CHUNK + 4:]).to_bytes(4, 'big') == crc
        out = bytes(mid) + crc + rest
        assert len(out) == SIZE
        bad = [i for i in list(range(16, 24)) + list(range(29, 37)) if out[i] in UNWELCOME]
        assert not bad, 'a shell would trip over byte %r' % bad
        assert b'<' not in out[:PAGE]
        return out, regions
    raise RuntimeError('layout did not settle')


def _regions(v):
    """(start, end, what it is, who reads it), in order, without gaps."""
    r = [(0, CHUNK, 'PNG signature and size', 'png'),
         (CHUNK, DATA, 'chunk daSa: skip this', 'png'),
         (DATA, PDF_AT, 'here begins a comment', 'sh'),
         (PDF_AT, 0x40, 'PDF header', 'pdf'),
         (0x40, SCRIPT, 'interrupt vectors', 'gb'),
         (SCRIPT, HEADER, 'one line of shell', 'sh'),
         (HEADER, PAGE, 'cartridge header', 'gb'),
         (PAGE, GAME, 'page loader', 'html'),
         (GAME, ROM, 'the game', 'gb html'),
         (ROM, v['page2_at'], 'disc descriptors and folder', 'iso'),
         (v['page2_at'], v['boot_at'], 'page loader, for the disc', 'iso'),
         (v['boot_at'], v['rom2_at'], 'boot program', 'iso html'),
         (v['rom2_at'], v['herald_at'], 'the game again, by itself', 'gb zip iso html'),
         (v['herald_at'], v['table_at'], 'terminal picture', 'sh iso html'),
         (v['table_at'], v['pdf_at'], 'line-ending table', 'html iso'),
         (v['pdf_at'], v['zip_at'], 'the booklet', 'pdf iso html'),
         (v['zip_at'], v['zip_end'], 'ZIP members', 'zip epub jar py html iso'),
         (v['zip_end'], v['png2_at'], 'nothing', ''),
         (v['png2_at'], v['data_end'] + 4, 'the picture\'s other beginning', 'iso png'),
         (v['data_end'] + 4, v['tail_at'] - 8, 'the picture', 'png pdf iso html'),
         (v['tail_at'] - 8, v['dir_at'], 'PDF tables', 'pdf iso html'),
         (v['dir_at'], SIZE, 'ZIP directory, PDF trailer, PNG end', 'zip epub jar py pdf png html iso')]
    return [t for t in r if t[1] > t[0]]
