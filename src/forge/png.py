"""PNG: chunks, row filters, and nothing else."""
from binascii import crc32

from .deflate import zlib_stream

SIGNATURE = b'\x89PNG\r\n\x1a\n'


def chunk(kind, data):
    return len(data).to_bytes(4, 'big') + kind + data + crc32(kind + data).to_bytes(4, 'big')


def header(width, height):
    """Signature and IHDR for an 8-bit palette image: always 33 bytes."""
    return SIGNATURE + chunk(b'IHDR', width.to_bytes(4, 'big') + height.to_bytes(4, 'big') + b'\x08\x03\0\0\0')


def image(rows, chain=16, nice=128, size=1 << 18):
    """IDAT chunks for a list of palette rows. No filtering: neighbouring
    palette numbers mean nothing to each other, and it comes out smaller."""
    data = zlib_stream(b''.join(b'\0' + bytes(r) for r in rows), chain, nice)
    return b''.join(chunk(b'IDAT', data[i:i + size]) for i in range(0, len(data), size))


END = chunk(b'IEND', b'')
