"""ISO 9660 + Joliet + El Torito, for a disc with one folder."""

SECTOR = 2048
# fixed sector numbers; 0-15 are the system area, which the standard leaves alone
PVD, BOOT, SVD, STOP, PT_L, PT_M, JPT_L, JPT_M, ROOT, JROOT, CATALOG = range(16, 27)
LENGTH = 11                     # sectors
WHEN = (2026, 12, 22, 12, 0, 0)


def b16(v):
    return v.to_bytes(2, 'little') + v.to_bytes(2, 'big')


def b32(v):
    return v.to_bytes(4, 'little') + v.to_bytes(4, 'big')


def record(name, sector, size, folder=False):
    y, mo, d, h, mi, s = WHEN
    pad = b'' if len(name) % 2 else b'\0'
    body = (b'\0' + b32(sector) + b32(size) + bytes([y - 1900, mo, d, h, mi, s, 0])
            + bytes([2 if folder else 0, 0, 0]) + b16(1) + bytes([len(name)]) + name + pad)
    return bytes([len(body) + 1]) + body


def _fill(text, n, wide):
    if wide:
        raw = text.encode('utf-16-be')[:n & ~1]
        return raw + b'\0 ' * ((n - len(raw)) // 2) + b'\0' * (n % 2)
    return text.upper().encode('ascii')[:n].ljust(n)


def _descriptor(kind, wide, sectors, root, table, table_be, title):
    stamp = b'%04d%02d%02d%02d%02d%02d00\0' % WHEN
    never = b'0' * 16 + b'\0'
    t = lambda s, n: _fill(s, n, wide)
    out = (bytes([kind]) + b'CD001\1\0' + t('', 32) + t(title, 32) + bytes(8) + b32(sectors)
           + (b'%/E'.ljust(32, b'\0') if wide else bytes(32))
           + b16(1) + b16(1) + b16(SECTOR) + b32(10)
           + table.to_bytes(4, 'little') + bytes(4) + table_be.to_bytes(4, 'big') + bytes(4)
           + record(b'\0', root, SECTOR, True)
           + t('', 128) + t('', 128) + t('', 128) + t('ONE FILE TEN FACES', 128)
           + t('', 37) + t('', 37) + t('', 37) + stamp + stamp + never + never + b'\1')
    return out.ljust(SECTOR, b'\0')


def _root(sector, files):
    out = record(b'\0', sector, SECTOR, True) + record(b'\1', sector, SECTOR, True)
    for name, start, size in sorted(files):
        out += record(name, start, size)
    assert len(out) <= SECTOR
    return out.ljust(SECTOR, b'\0')


def _catalog(image, size):
    head = bytearray(b'\1\0\0\0' + b'Dasamuka'.ljust(24, b'\0') + b'\0\0\x55\xaa')
    total = sum(int.from_bytes(head[i:i + 2], 'little') for i in range(0, 32, 2))
    head[28:30] = (-total & 0xffff).to_bytes(2, 'little')
    entry = b'\x88\0\0\0\0\0' + (-(-size // 512)).to_bytes(2, 'little') + image.to_bytes(4, 'little')
    return (bytes(head) + entry).ljust(SECTOR, b'\0')


def volume(sectors, files, boot, title):
    """The sectors from 16 to 26.

    files: (name, first sector, size), the name as a person would write it.
    boot: (first sector, size) of the program that a PC starts."""
    short = [((n.upper().replace(' ', '_') + ';1').encode('ascii'), a, z) for n, a, z in files]
    wide = [((n + ';1').encode('utf-16-be'), a, z) for n, a, z in files]
    eltorito = (b'\0CD001\1' + b'EL TORITO SPECIFICATION'.ljust(64, b'\0')
                + CATALOG.to_bytes(4, 'little')).ljust(SECTOR, b'\0')
    path = lambda s, o: (b'\1\0' + s.to_bytes(4, o) + (1).to_bytes(2, o) + b'\0\0').ljust(SECTOR, b'\0')
    out = [
        _descriptor(1, False, sectors, ROOT, PT_L, PT_M, title),
        eltorito,
        _descriptor(2, True, sectors, JROOT, JPT_L, JPT_M, title),
        b'\xffCD001\1'.ljust(SECTOR, b'\0'),
        path(ROOT, 'little'), path(ROOT, 'big'), path(JROOT, 'little'), path(JROOT, 'big'),
        _root(ROOT, short), _root(JROOT, wide),
        _catalog(*boot)]
    return b''.join(out)
