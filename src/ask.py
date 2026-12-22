"""How many faces has that file?

A file is what the program that opens it takes it for, so this looks where such
programs look, and nowhere else. A picture is what begins like one. A ZIP
archive is what ends like one. A web page is anything with a tag near the
beginning, and a PHP script is anything at all with <?php in it.

This file works by itself: python3 ask.py PATH...
stage/page.js has the same rules in JavaScript, and tests/check.py sees to it
that the two agree.
"""
import os
import re
import sys

BIG = 1 << 26                   # of bigger files only the beginning and the end are read
HEAD, TAIL = 1 << 23, 1 << 24

# where, what is there, a short name, what it means
SIGNS = [
    (0, b'GIF8', 'gif', 'a GIF picture'), (0, b'\xff\xd8\xff', 'jpg', 'a JPEG picture'), (8, b'WEBP', 'webp', 'a WebP picture'),
    (0, b'BM', 'bmp', 'a bitmap'), (0, b'II*\0', 'tif', 'a TIFF picture'), (128, b'DICM', 'dcm', 'a picture from a hospital'),
    (0, b'MZ', 'exe', 'a Windows program'), (0, b'L\0\0\0\x01\x14\x02\0', 'lnk', 'a Windows shortcut'),
    (0, b'ITSF', 'chm', 'a Windows help file'), (0, b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1', 'ole', 'an old Office document, or an installer'),
    (0, b'{\\rt', 'rtf', 'an RTF document'), (0, b'\x7fELF', 'elf', 'a Linux program'), (0, b'\xcf\xfa\xed\xfe', 'macho', 'a Mac program'),
    (0, b'\xca\xfe\xba\xbe', 'class', 'a Java class, or a Mac program'), (0, b'\0asm', 'wasm', 'a WebAssembly module'),
    (0, b'\x1f\x8b', 'gz', 'a gzip archive'), (0, b'BZh', 'bz2', 'a bzip2 archive'), (0, b'\xfd7zXZ', 'xz', 'an xz archive'),
    (0, b'7z\xbc\xaf', '7z', 'a 7-Zip archive'), (0, b'MSCF', 'cab', 'a cabinet'), (257, b'ustar', 'tar', 'a tar archive'),
    (0, b'ID3', 'mp3', 'an MP3 song'), (0, b'OggS', 'ogg', 'an Ogg file'), (0, b'fLaC', 'flac', 'a FLAC song'),
    (4, b'ftyp', 'mp4', 'a video, or a photo from a phone'), (0, b'SQLite format 3', 'db', 'a database'),
    (0, b'\0\x01\0\0', 'ttf', 'a font'), (0, b'OTTO', 'otf', 'a font'), (0, b'wOF2', 'woff2', 'a web font'), (0, b'wOFF', 'woff', 'a web font'),
    (0, b'MM\0*', 'tif', 'a TIFF picture'), (0, b'\0\0\x01\0', 'ico', 'an icon'), (0, b'8BPS', 'psd', 'a Photoshop picture'),
    (4, b'jP  ', 'jp2', 'a JPEG 2000 picture'), (8, b'WAVE', 'wav', 'a sound'), (8, b'AVI ', 'avi', 'a video'), (0, b'\x1aE\xdf\xa3', 'mkv', 'a video'),
    (0, b'FLV\x01', 'flv', 'a video'), (0, b'dex\n0', 'dex', 'an Android program')]

TAG = re.compile(rb'<(!doctype html|html|head|body|script|title|meta|plaintext|svg|iframe|img)[\t\n\f\r />]', re.I)
SCRIPT = re.compile(rb'<script[\t\n\f\r />]', re.I)
END = re.compile(rb'</(html|body|script)>[\t\n\r ]*\Z', re.I)
PHP = re.compile(rb'<\?(php[\t\n\r ]|=[\t\n\r @(!]{0,9}(\$[a-z_]|`|[a-z_\\]{2,30}[ (\[\'"$:])[\t\n\r\x20-;=-\x7e]{1,400}?(\?>|\Z))', re.I)
FIRST = re.compile(rb'[\t\n\f\r ]*<')
ANY = re.compile(rb'</?[a-z]+[ >]', re.I)
EXIT = re.compile(rb'\n[\x20-\x7e\t]*\bexit\b[\x20-\x7e\t]*\n')
MIME = re.compile(rb'(^|\n)mime-version:', re.I), re.compile(rb'\ncontent-type:[ \t]*multipart/', re.I)
RAR = re.compile(rb'Rar!\x1a\x07(\0..s|\x01\0.....[\x01\x04])', re.S)   # versions 4 and 5, and what their first header begins with
PRINTED = bytes(range(32, 127)) + b'\t\n\r'
SEVEN = re.compile(rb"7z\xbc\xaf'\x1c\0[\0-\x09].{9}\0{3}.{4}\0{4}|MSCF\0{4}.{4}\0{4}.{4}\0{4}\x03\x01", re.S)

ARCHIVES = {'epub', 'jar', 'zip', 'py'}
WORDS = {'html', 'sh', 'php', 'phar', 'hta', 'mht'}
PROGRAMS = {'exe', 'elf', 'macho', 'class', 'wasm'}     # these are full of words that mean nothing
PICTURES = {'gif', 'jpg', 'webp', 'bmp', 'tif', 'ico', 'psd', 'jp2', 'wav', 'avi', 'mkv', 'flv', 'mp3', 'ogg', 'flac'}


def directory(b):
    """(names, how many bytes lie in front) of a ZIP archive, by the directory at its end; or None."""
    num = lambda p, n: int.from_bytes(b[p:p + n], 'little')
    base = max(0, len(b) - 66000)
    for end in reversed(list(re.finditer(rb'PK\x05\x06(?=.{18})', b[base:], re.S))):
        e = base + end.start()
        size, at = num(e + 12, 4), num(e + 16, 4)
        if e >= 76 and b[e - 76:e - 72] == b'PK\6\6':     # another record of the same, with room for bigger numbers
            e -= 76
            size, at = num(e + 40, 8), num(e + 48, 8)
        p = e - size
        if p < 0 or b[p:p + 4] != b'PK\1\2':
            p = at                  # the size is wrong, and unzip does not mind
        if p >= e or b[p:p + 4] != b'PK\1\2':
            continue
        # is the first file where it says? (of very big archives the middle is not here)
        shift, first = p - at, num(p + 42, 4)
        begin = max(0, first + shift)
        if first < 0xffffffff and len(b) < HEAD + TAIL and b[begin:begin + 4] != b'PK\3\4':
            continue
        names = []
        while p < e and b[p:p + 4] == b'PK\1\2':
            n, x, c = (num(p + k, 2) for k in (28, 30, 32))
            names.append(b[p + 46:p + 46 + n].decode('latin-1'))
            p += 46 + n + x + c
        return list(dict.fromkeys(names)), shift
    return ([], 0) if b[:4] == b'PK\5\6' else None


def tape(b):
    """The header of a tar archive adds up, even where it is too old to say 'ustar'."""
    m = re.match(rb'[ \0]{0,4}([0-7]{3,6})[ \0]', b[148:156])
    return len(b) >= 512 and bool(m) and int(m.group(1), 8) == sum(b[:148]) + 256 + sum(b[156:512])


def cartridge(b):
    """The console adds up 25 bytes of the header. One sum is right once in 256
    times, so the rest has to make sense as well."""
    if len(b) < 32768:
        return False
    x = 0
    for v in b[0x134:0x14d]:
        x = x - v - 1 & 255
    return (x == b[0x14d] and 0xc3 in (b[0x100], b[0x101]) and b[0x148] < 9 and len(b) >= 32768 << b[0x148]
            and b[0x149] < 6 and b[0x14a] < 2)


def faces(b):
    """[(short name, what it is)] for everything that the bytes b could pass for."""
    out, low = [], b.lower()
    add = lambda name, what: out.append((name, what))
    signs = {name: what for at, sign, name, what in SIGNS if b[at:at + len(sign)] == sign
             and not (len(sign) == 2 and sign.isalpha() and text(b))}       # many a text begins with BM
    program = signs.keys() & PROGRAMS
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        add('png', 'a PNG picture')
    page = not signs.keys() & {'ole', 'rtf'} and (TAG.search(b[:8192]) or FIRST.match(b[:64]) and ANY.search(b[:512]))
    # a browser finds a tag wherever it is. In a picture there is no other reason for one, nor at the very end of a program
    if page or (out or signs.keys() & PICTURES) and TAG.search(b) or program and END.search(b[-64:]):
        add('html', 'a web page')
    if cartridge(b):
        add('gb', 'a Game Boy cartridge')
    if b'%PDF-' in b[:1024]:
        add('pdf', 'a PDF document' if b'startxref' in b[-2048:] else 'a PDF document, though its end is missing')
    names, shift = directory(b) or (None, 0)
    if names and 'ole' in signs and '[Content_Types].xml' in names and 'META-INF/MANIFEST.MF' not in names:
        names = None                    # Office keeps its colours in a small archive inside the old formats
    if names and 'META-INF/container.xml' in names:
        add('epub', 'an e-book')
    if b[0x8001:0x8006] == b'CD001':
        add('iso', 'a disc that starts a computer' if b[0x8801:0x8811] == b'CD001\1EL TORITO ' else 'a disc')
    if b[:2] == b'#!':
        add('sh', 'a script for ' + re.match(rb'[\t\x20-\x7e]*', b[2:80]).group().decode('ascii').strip())
    elif EXIT.search(b[:1024]):
        add('sh', 'a shell script, if one insists')
    if names and 'META-INF/MANIFEST.MF' in names:
        add('jar', 'a Java program, and a Minecraft plugin' if 'plugin.yml' in names or 'paper-plugin.yml' in names
            else 'an Android app' if 'AndroidManifest.xml' in names else 'a Java program')
    if names is not None:
        office = '[Content_Types].xml' in names
        add('zip', 'a Word document, which is an archive' if office and any(n.startswith('word/') for n in names)
            else 'an Excel workbook, which is an archive' if office and any(n.startswith('xl/') for n in names)
            else 'an Office document, which is an archive' if office else 'an archive of %d file%s' % (len(names), 's' * (len(names) != 1)))
    if names and '__main__.py' in names:
        add('py', 'a Python program')
    if names is not None and shift > 0 and b[:4] == b'PK\3\4':
        add('zip2', 'another archive in front of that one, which some programs show instead')
    # and some that this file does not have
    out += signs.items()
    if 'tar' not in signs and tape(b):
        add('tar', 'a tar archive')
    have = {name for name, _ in out}
    if 'mp4' not in have and re.match(rb'[\0-\x1f]...(free|skip|wide|mdat|moov)', b, re.S):
        add('mp4', 'a video')
    if RAR.search(b[:HEAD]):
        add('rar', 'a RAR archive')
    if not have & {'exe', 'elf', 'macho', 'ole'}:           # those may well have one, to unpack themselves
        packed = {m.group()[:1] for m in SEVEN.finditer(b[:HEAD])}
        if b'7' in packed and '7z' not in have:
            add('7z', 'a 7-Zip archive')
        if b'M' in packed and 'cab' not in have:
            add('cab', 'a cabinet')
    if not program and PHP.search(b):
        add('php', 'a PHP script, on a server that runs them')
    if b'__halt_compiler();' in low and not program:
        add('phar', 'a PHP archive')
    if b'<hta:application' in low or b'</script' in low and SCRIPT.search(b) and (
            b'vbscript' in low or b'wscript.shell' in low if program else not page):
        add('hta', 'a Windows script, for mshta, which looks for one everywhere')
    if all(m.search(b[:8192]) for m in MIME):
        add('mht', 'a mail or a web archive, which Word opens')
    if re.match(rb'((GIF8[79]a|BM)(/\*|=[\x20-\x7e])|\xff\xd8\xff[\xe0-\xef\xfe]/\*)', b) and b'*/' in b:
        add('js', 'a piece of JavaScript')
    words = b[-65536:]
    words = words[len(words.rstrip(PRINTED)):]
    if have & {'gif', 'jpg', 'bmp'} and b.find(b'<#', 0, 64) >= 0 and words.find(b'#>', 0, -8) >= 0:
        add('ps1', 'a PowerShell script')
    have = {name for name, _ in out}
    if have and have <= {'php', 'phar'} and not text(b):
        add('more', 'something that is not text, and that I do not know')
    return out


def text(b):
    return not re.search(rb'[\0-\x08\x0e-\x1a\x1c-\x1f]', b[:8192])


def kin(found, b):
    """Do they belong together, so that it is really one face?

    An e-book is an archive by design, and so is a JAR. And words can be read
    in many ways, but nobody is fooled by that."""
    what = dict(found)
    names = set(what)
    if len(names & {'epub', 'jar', 'py'}) + (not what.get('zip', 'an archive').startswith('an archive')) > 1:
        return False                    # but no format is by design three others
    for host, guests, archive in (('python', ARCHIVES, 'zip'), ('php', {'php', 'phar'}, 'phar')):
        if archive in names and names <= guests | {'sh'}:
            return host in what.get('sh', host)
    return names <= WORDS and text(b)


def load(path):
    size = os.path.getsize(path)
    if not os.path.isfile(path):
        raise OSError(0, 'it is something else')
    with open(path, 'rb') as f:
        if size <= BIG:
            return f.read()
        head = f.read(HEAD)
        f.seek(size - TAIL)
        return head + f.read()


def below(folder, trouble):
    """The files in a folder, however deep. Links are not followed."""
    junction = getattr(os.path, 'isjunction', lambda path: False)
    folders = [folder]
    while folders:
        d = folders.pop()
        try:
            with os.scandir(d) as f:
                inside = sorted(f, key=lambda e: e.name)
        except OSError as e:
            trouble(d, e)
            continue
        yield from (e.path for e in inside if e.is_file(follow_symlinks=False))
        folders += [e.path for e in reversed(inside) if e.is_dir(follow_symlinks=False) and not junction(e.path)]


def ask(paths, out=print):
    """Name the faces of files; of the files in a folder, only those with more
    than one. Returns how many had more than one, and how many could not be read."""
    def say(line):                      # names and scripts may hold orders for the terminal
        out(re.sub('[\0-\x1f\x7f-\x9f\u200e\u200f\u2028-\u202e\u2066-\u2069]', '?', line))

    def trouble(name, e):
        nonlocal shut
        shut += 1
        say('%s: cannot be read (%s)' % (name, e.strerror))
    asked = many = shut = 0
    for path in paths:
        folder = os.path.isdir(path)
        for name in below(path, trouble) if folder else [path]:
            try:
                b = load(name)
            except OSError as e:
                trouble(name, e)
                continue
            asked += 1
            found = faces(b)
            one = len(found) < 2 or kin(found, b)
            many += not one
            if not one:
                say('%s: %d faces' % (name, len(found)))
                for _, what in found:
                    say('    ' + what)
            elif not folder:
                say('%s: %s%s' % (name, ', '.join(what for _, what in found) or 'nothing that I know', '; one face' * (len(found) > 1)))
    if asked != 1 or any(map(os.path.isdir, paths)):
        say('%d of %d files %s more than one face.' % (many, asked, 'has' if many == 1 else 'have'))
    return many, shut


def main(paths):
    sys.stdout.reconfigure(errors='backslashreplace')
    many, shut = ask(paths)
    return 1 if many else 2 if shut else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:] or ['.']))
