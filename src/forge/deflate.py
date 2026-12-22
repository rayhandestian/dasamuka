"""DEFLATE (RFC 1951), compressing only, written to give the same bytes everywhere.

LZ77 with hash chains and one-step lazy matching, then dynamic Huffman blocks
with length-limited codes from package-merge.
"""

WINDOW = 32768
MAXLEN = 258

# length -> (symbol, extra bits, base), distance likewise
_LEN = [None] * 259
_c, _l = 257, 3
for _e, _n in ((0, 8), (1, 4), (2, 4), (3, 4), (4, 4), (5, 4)):
    for _ in range(_n):
        for _k in range(1 << _e):
            if _l + _k < 258:
                _LEN[_l + _k] = (_c, _e, _k)
        _l += 1 << _e
        _c += 1
_LEN[258] = (285, 0, 0)

_DBASE = []
_d, _c = 1, 0
for _e in range(14):
    for _ in range(4 if _e == 0 else 2):
        _DBASE.append((_d, _e))
        _d += 1 << _e
_DSYM = {}


def _dist(d):
    """distance -> (symbol, extra bits, extra value)"""
    if d < 5:
        return d - 1, 0, 0
    e = (d - 1).bit_length() - 2
    s = 2 * e + 2 + ((d - 1) >> e & 1)
    return s, e, d - _DBASE[s][0]


def tokens(data, chain=32, nice=128, lazy=True):
    """LZ77. A token is a byte value, or length << 16 | distance."""
    n = len(data)
    head = {}
    prev = [-1] * n
    out = []
    put = out.append
    get = head.get
    i = 0
    held = 0            # length of the match waiting from position i-1
    held_d = 0
    end = n - 2
    while i < n:
        best = 0
        bd = 0
        if i < end:
            key = data[i:i + 3]
            j = get(key, -1)
            if j >= 0:
                lim = i - WINDOW
                room = n - i
                if room > MAXLEN:
                    room = MAXLEN
                floor = held if held > 2 else 2
                left = chain if held < nice else chain >> 2
                best = floor
                while j >= lim and j >= 0 and left > 0:
                    if best >= room:
                        break
                    if data[j + best] == data[i + best] and data[j:j + best + 1] == data[i:i + best + 1]:
                        # extend in steps, C-speed comparisons
                        k = best + 1
                        while k + 32 <= room and data[j + k:j + k + 32] == data[i + k:i + k + 32]:
                            k += 32
                        while k < room and data[j + k] == data[i + k]:
                            k += 1
                        best = k
                        bd = i - j
                        if k >= nice:
                            break
                    j = prev[j]
                    left -= 1
                if bd == 0:
                    best = 0
                elif best == 3 and bd > 8192:
                    best = 0
            prev[i] = get(key, -1)
            head[key] = i
        if held:
            if best > held:
                put(data[i - 1])        # the later match is better: give up one byte
                held, held_d = best, bd
                i += 1
                continue
            put(held << 16 | held_d)
            stop = i - 1 + held
            i += 1
            m = stop if stop < end else end
            if held > 64 and held_d == 1:
                i = max(i, m - 3)       # inside a run every position looks alike
            while i < m:
                key = data[i:i + 3]
                prev[i] = get(key, -1)
                head[key] = i
                i += 1
            i = stop
            held = 0
            continue
        if best:
            if lazy and best < nice:
                held, held_d = best, bd
                i += 1
                continue
            put(best << 16 | bd)
            stop = i + best
            i += 1
            m = stop if stop < end else end
            if best > 64 and bd == 1:
                i = max(i, m - 3)
            while i < m:
                key = data[i:i + 3]
                prev[i] = get(key, -1)
                head[key] = i
                i += 1
            i = stop
            continue
        put(data[i])
        i += 1
    if held:
        put(held << 16 | held_d)
    return out


def lengths(freq, limit):
    """Optimal code lengths no longer than limit (package-merge)."""
    used = [(f, (s,)) for s, f in enumerate(freq) if f]
    res = [0] * len(freq)
    if not used:
        return res
    if len(used) == 1:
        res[used[0][1][0]] = 1
        return res
    used.sort()
    row = used
    for _ in range(limit - 1):
        pairs = [(row[k][0] + row[k + 1][0], row[k][1] + row[k + 1][1])
                 for k in range(0, len(row) - 1, 2)]
        row = sorted(used + pairs, key=lambda t: t[0])
    for _, syms in row[:2 * len(used) - 2]:
        for s in syms:
            res[s] += 1
    return res


def codes(lens):
    """Canonical codes, already bit-reversed for a little-endian stream."""
    count = [0] * 17
    for n in lens:
        count[n] += 1
    count[0] = 0
    code, nxt = 0, [0] * 17
    for b in range(1, 17):
        code = (code + count[b - 1]) << 1
        nxt[b] = code
    out = []
    for n in lens:
        if n:
            c = nxt[n]
            nxt[n] += 1
            out.append((int(bin(c)[2:].zfill(n)[::-1], 2), n))
        else:
            out.append((0, 0))
    return out


class Bits:
    def __init__(self):
        self.acc = 0
        self.n = 0
        self.out = []

    def put(self, value, count):
        self.acc |= value << self.n
        self.n += count
        if self.n >= 512:
            self.out.append((self.acc & (1 << 512) - 1).to_bytes(64, 'little'))
            self.acc >>= 512
            self.n -= 512

    def align(self):
        self.n = self.n + 7 & ~7

    def bytes(self):
        return b''.join(self.out) + self.acc.to_bytes(self.n + 7 >> 3, 'little')


_ORDER = (16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15)


def _rle(lens):
    """Run-length code the code lengths: (symbol, extra bits, extra value)."""
    out, i = [], 0
    while i < len(lens):
        v, j = lens[i], i
        while j < len(lens) and lens[j] == v:
            j += 1
        run = j - i
        i = j
        if v == 0:
            while run >= 11:
                k = min(run, 138)
                out.append((18, 7, k - 11))
                run -= k
            if run >= 3:
                out.append((17, 3, run - 3))
                run = 0
        else:
            out.append((v, 0, 0))
            run -= 1
            while run >= 3:
                k = min(run, 6)
                out.append((16, 2, k - 3))
                run -= k
        out += [(v, 0, 0)] * run
    return out


def _block(bits, toks, last):
    lf = [0] * 286
    df = [0] * 30
    dcache = _DSYM
    for t in toks:
        if t < 256:
            lf[t] += 1
        else:
            lf[_LEN[t >> 16][0]] += 1
            d = t & 65535
            s = dcache.get(d)
            if s is None:
                s = dcache[d] = _dist(d)
            df[s[0]] += 1
    lf[256] = 1
    if not any(df):
        df[0] = 1
    ll, dl = lengths(lf, 15), lengths(df, 15)
    hl = max(257, max(i for i, v in enumerate(ll) if v) + 1)
    hd = max(1, max(i for i, v in enumerate(dl) if v) + 1)
    rle = _rle(ll[:hl] + dl[:hd])
    cf = [0] * 19
    for s, _, _ in rle:
        cf[s] += 1
    cl = lengths(cf, 7)
    hc = max(4, max(k for k, s in enumerate(_ORDER) if cl[s]) + 1)
    bits.put(last | 2 << 1, 3)
    bits.put(hl - 257, 5)
    bits.put(hd - 1, 5)
    bits.put(hc - 4, 4)
    for s in _ORDER[:hc]:
        bits.put(cl[s], 3)
    cc = codes(cl)
    for s, e, v in rle:
        c, n = cc[s]
        bits.put(c | v << n, n + e)
    lc, dc = codes(ll), codes(dl)
    # one table for every length, with its extra bits folded in
    lt = [None] * 259
    for k in range(3, 259):
        s, e, v = _LEN[k]
        c, n = lc[s]
        lt[k] = (c | v << n, n + e)
    dt = {}
    acc, nb, out = bits.acc, bits.n, bits.out
    for t in toks:
        if t < 256:
            c, n = lc[t]
            acc |= c << nb
            nb += n
        else:
            c, n = lt[t >> 16]
            acc |= c << nb
            nb += n
            d = t & 65535
            p = dt.get(d)
            if p is None:
                s, e, v = dcache[d]
                c, n = dc[s]
                p = dt[d] = (c | v << n, n + e)
            acc |= p[0] << nb
            nb += p[1]
        if nb >= 256:
            out.append((acc & (1 << 256) - 1).to_bytes(32, 'little'))
            acc >>= 256
            nb -= 256
    bits.acc, bits.n = acc, nb
    bits.put(*lc[256])


def deflate(data, chain=32, nice=128, block=24000):
    """Raw DEFLATE stream for data."""
    data = bytes(data)
    toks = tokens(data, chain, nice)
    bits = Bits()
    if not toks:
        return b'\x03\x00'
    for i in range(0, len(toks), block):
        _block(bits, toks[i:i + block], 1 if i + block >= len(toks) else 0)
    return bits.bytes()


def adler32(data):
    a, b = 1, 0
    for i in range(0, len(data), 3800):
        for x in data[i:i + 3800]:
            a += x
            b += a
        a %= 65521
        b %= 65521
    return b << 16 | a


def zlib_stream(data, chain=32, nice=128):
    """The same, in the zlib wrapping that PNG and PDF want."""
    return b'\x78\xda' + deflate(data, chain, nice) + adler32(data).to_bytes(4, 'big')
