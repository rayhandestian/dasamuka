"""Choose four bytes so that a CRC-32 comes out as wanted."""
from binascii import crc32

_TABLE = []
for _i in range(256):
    _c = _i
    for _ in range(8):
        _c = _c >> 1 ^ (0xedb88320 if _c & 1 else 0)
    _TABLE.append(_c)
_BACK = [0] * 256           # top byte of a table entry -> its index
for _i, _c in enumerate(_TABLE):
    _BACK[_c >> 24] = _i


def _undo(state, data):
    """The register before data, given the register after it."""
    for b in reversed(data):
        k = _BACK[state >> 24]
        state = (state ^ _TABLE[k]) << 8 & 0xffffffff | k ^ b
    return state


def forge(before, after, target):
    """x such that crc32(before + x + after) == target."""
    have = crc32(before) ^ 0xffffffff
    need = _undo(target ^ 0xffffffff, after)
    # running the register back over four zero bytes and comparing gives them
    return (_undo(need, bytes(4)) ^ have).to_bytes(4, 'little')
