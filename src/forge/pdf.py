"""A PDF that can be read from two places.

Inside the disc it is an ordinary PDF file with its own header, cross-reference
table and trailer. Read from the start of the big file, its %PDF- header is
another one, 43 bytes in, and a second cross-reference table serves it.

Readers disagree about whether offsets count from the header or from the true
beginning of the file. So every object is preceded by at least that much white
space, and the second table points that much too early: both kinds of reader
land either on the object or on the blanks just before it.
"""
from .deflate import zlib_stream


class Pdf:
    def __init__(self, shift):
        self.shift = shift
        self.objects = []
        self.picture = None         # number of the object that share.py writes
        self.colours = None         # number of the object with its palette

    def add(self, body=None):
        """Append an object (or reserve one, filling it in later). Returns its number."""
        self.objects.append(body)
        return len(self.objects)

    def set(self, number, body):
        self.objects[number - 1] = body

    def stream(self, data, extra=b'', raw=False):
        if not raw:
            data = zlib_stream(data, 48, 200)
            extra += b'/Filter/FlateDecode'
        return self.add(b'<<%s/Length %d>>stream\n%s\nendstream' % (extra, len(data), data))

    def portrait(self, palette):
        """The big picture. Its bytes are elsewhere."""
        self.colours = self.stream(palette)
        self.picture = self.add()
        return self.picture

    def body(self):
        """(header and objects, {number: offset in them})"""
        gap = b' ' * (self.shift - 1) + b'\n'
        out = bytearray(b'%PDF-1.7\n%\xe2\xe3\xcf\xd3\n')
        where = {}
        for i, obj in enumerate(self.objects):
            if i + 1 == self.picture:
                continue
            out += gap
            where[i + 1] = len(out)
            out += b'%d 0 obj\n%s\nendobj\n' % (i + 1, obj)
        return bytes(out), where

    def tail(self, base, where, at, root, info):
        """What ends the picture's object, and both cross-reference tables, for
        a body at offset base and a tail at offset at. where counts from base.

        Returns (bytes, end of the standalone file, startxref of the big one)."""
        out = b'\nendstream\nendobj\n'

        def table(start):
            n = len(self.objects) + 1
            return (b'xref\n0 %d\n0000000000 65535 f \n' % n
                    + b''.join(b'%010d 00000 n \n' % (where[k] + base - start) for k in range(1, n))
                    + b'trailer\n<</Size %d/Root %d 0 R/Info %d 0 R>>\n' % (n, root, info))

        inner = at + len(out) - base
        out += table(base) + b'startxref\n%d\n%%%%EOF\n' % inner
        end = at + len(out)
        out += b' ' * (self.shift - 1) + b'\n'
        outer = at + len(out) - self.shift
        # said here for tidy readers, and once more at the very end of the file, where everybody looks
        return out + table(self.shift) + b'startxref\n%d\n%%%%EOF\n' % outer, end, outer
