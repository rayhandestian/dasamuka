"""One picture for two readers.

PNG keeps its picture in a zlib stream: two bytes of header, some blocks, a
checksum. PDF does the same. The picture on the cover of the booklet is the
portrait, so the file holds it once:

    78 01 [first row ... "9 0 obj <<...>>stream" 78 01] [all the other rows] checksum
    PNG starts reading here                       PDF starts reading here

The first row is stored without compression, and its last pixels happen to
spell the beginning of a PDF object. The palette is arranged so that letters
and blanks are all nearly black; nobody has noticed yet. The checksum serves
both, because the row is made to add nothing to it: Adler-32 is two sums, and
both come out at zero again after the last pixel.
"""
from .deflate import adler32, deflate

PRIME = 65521
TEXT = (b'%d 0 obj\n<</Type/XObject/Subtype/Image/Width %d/Height %d/BitsPerComponent 8/ColorSpace[/Indexed/DeviceRGB 255 %d 0 R]'
        b'/Filter/FlateDecode/DecodeParms<</Predictor 15/Columns %d>>/Length %d>>stream\n')
FILL = 75                   # about what the sums ask for, for a row of 1920


def arrange(palette, rows):
    """Give the darkest colours the numbers that the text needs."""
    colours = [palette[i * 3:i * 3 + 3] for i in range(256)]
    by_light = sorted(range(256), key=lambda i: (2 * colours[i][0] + 5 * colours[i][1] + colours[i][2], i))
    first = [32]
    for d in range(1, 6):
        first += [FILL + d, FILL - d]
    first.insert(1, FILL)
    used = first + sorted(set(TEXT + b'0123456789x\1') - set(first))
    numbers = used + [i for i in range(256) if i not in used]
    table = bytearray(256)
    new = bytearray(768)
    for old, number in zip(by_light, numbers):
        table[old] = number
        new[number * 3:number * 3 + 3] = colours[old]
    return bytes(new), [r.translate(bytes(table)) for r in rows]


def neutral(width, tail):
    """A row of dark pixels, with its filter byte, that ends in tail and leaves
    the checksum as it was."""
    n = width + 1
    row = bytearray([0]) + bytes([FILL]) * (width - len(tail)) + tail
    free = width - len(tail)
    row = bytearray(row)
    lack = -sum(row) % PRIME
    each, more = divmod(lack, free)
    if each > 120:                      # nearer from above
        each, more = divmod(lack - PRIME, free)
    for i in range(1, free + 1):
        row[i] += each + (i <= more)
    lack = -(n + sum((n - i) * v for i, v in enumerate(row))) % PRIME
    a, b = 1, free
    while lack:                         # up on the left, down on the right
        d = min(lack, b - a)
        row[a] += 1
        row[a + d] -= 1
        lack -= d
        a, b = a + 1, b - 1
    assert sum(row) % PRIME == 0 and adler32(bytes(row)) == 1
    return bytes(row)


def weave(rows, number, palette_number, blanks, tail):
    """Returns (zlib stream for PNG, where the PDF object's text begins in it).

    blanks  white space wanted before that text
    tail    bytes that follow the stream before the PDF can say endstream"""
    width = len(rows[0])
    body = b''.join(b'\0' + bytes(r) for r in rows[1:])
    packed = deflate(body, 16, 128) + adler32(body).to_bytes(4, 'big')
    text = TEXT % (number, width, len(rows) - 1, palette_number, width, 2 + len(packed) + tail)
    row = neutral(width, b'\n' + b' ' * blanks + text + b'\x78\x01')     # a new line ends any comment
    head = b'\x78\x01\0' + len(row).to_bytes(2, 'little') + (len(row) ^ 0xffff).to_bytes(2, 'little')
    return head + row + packed, len(head) + len(row) - 2 - len(text)
