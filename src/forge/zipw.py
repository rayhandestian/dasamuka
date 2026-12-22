"""ZIP: local records and the central directory, kept apart so that the
directory can live in a different PNG chunk from the files it lists."""
from binascii import crc32

from .deflate import deflate

STAMP = (2026 - 1980 << 9 | 12 << 5 | 22, 12 << 11)      # date, time


class Entry:
    def __init__(self, name, data, store=False):
        self.name = name.encode('ascii')
        self.data = data
        packed = data if store else deflate(data, 48, 200)
        self.method = 0 if store or len(packed) >= len(data) else 8
        self.packed = packed if self.method else data
        self.crc = crc32(data)
        self.offset = None

    def _common(self):
        return (self.method.to_bytes(2, 'little')
                + STAMP[1].to_bytes(2, 'little') + STAMP[0].to_bytes(2, 'little')
                + self.crc.to_bytes(4, 'little')
                + len(self.packed).to_bytes(4, 'little') + len(self.data).to_bytes(4, 'little')
                + len(self.name).to_bytes(2, 'little') + b'\0\0')

    def head(self):
        return b'PK\3\4\x14\0\0\0' + self._common() + self.name

    def local(self):
        return self.head() + self.packed

    def start(self):
        """Where the packed bytes begin in the finished file."""
        return self.offset + 30 + len(self.name)

    def central(self, base):
        return (b'PK\1\2\x14\3\x14\0\0\0' + self._common() + b'\0\0\0\0\0\0'
                + (0o100644 << 16).to_bytes(4, 'little')
                + (self.offset - base).to_bytes(4, 'little') + self.name)


def locals_at(entries, base):
    out = []
    for e in entries:
        e.offset = base
        rec = e.local()
        out.append(rec)
        base += len(rec)
    return b''.join(out)


def directory(entries, at, comment_length, base=0):
    """Central directory at offset `at`, with offsets counted from `base`."""
    cd = b''.join(e.central(base) for e in entries)
    n = len(entries).to_bytes(2, 'little')
    return (cd + b'PK\5\6\0\0\0\0' + n + n + len(cd).to_bytes(4, 'little')
            + at.to_bytes(4, 'little') + comment_length.to_bytes(2, 'little'))
