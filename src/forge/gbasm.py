"""An assembler for the Game Boy's processor (SM83).

One instruction or directive per line; ';' starts a comment.

    name:   .local:         labels; locals belong to the last full label
    NAME equ expr           a constant
    org expr                move to a ROM address
    ram expr                move the RAM pointer
    var NAME, size          set aside RAM
    db 1, "text", x   dw x   ds count [, fill]
    incbin name             bytes handed over by the build script
    charmap "A", 1          what a character in db "..." turns into

Expressions are Python's, with $1f and %101 for hex and binary, and low(), high().
"""
import re

R8 = {'b': 0, 'c': 1, 'd': 2, 'e': 3, 'h': 4, 'l': 5, '[hl]': 6, 'a': 7}
R16 = {'bc': 0, 'de': 1, 'hl': 2, 'sp': 3}
STACK = {'bc': 0, 'de': 1, 'hl': 2, 'af': 3}
CC = {'nz': 0, 'z': 1, 'nc': 2, 'c': 3}
ALU = {'add': 0, 'adc': 1, 'sub': 2, 'sbc': 3, 'and': 4, 'xor': 5, 'or': 6, 'cp': 7}
ROT = {'rlc': 0, 'rrc': 1, 'rl': 2, 'rr': 3, 'sla': 4, 'sra': 5, 'swap': 6, 'srl': 7}
PLAIN = {'nop': b'\0', 'halt': b'\x76', 'stop': b'\x10\0', 'di': b'\xf3', 'ei': b'\xfb', 'ret': b'\xc9', 'reti': b'\xd9',
         'daa': b'\x27', 'cpl': b'\x2f', 'scf': b'\x37', 'ccf': b'\x3f', 'rlca': b'\7', 'rrca': b'\x0f', 'rla': b'\x17', 'rra': b'\x1f'}


class AsmError(Exception):
    pass


def split(text):
    """Commas outside brackets and quotes."""
    out, depth, quote, cur = [], 0, False, ''
    for ch in text:
        if ch == '"':
            quote = not quote
        if not quote:
            if ch in '([':
                depth += 1
            elif ch in ')]':
                depth -= 1
            elif ch == ',' and depth == 0:
                out.append(cur.strip())
                cur = ''
                continue
        cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


class Assembler:
    def __init__(self, blobs=None):
        self.blobs = blobs or {}
        self.names = {'low': lambda v: v & 255, 'high': lambda v: v >> 8 & 255, '__builtins__': {}}
        self.charmap = {}
        self.code = {}
        self.last = False

    def value(self, text):
        t = re.sub(r'\$([0-9a-fA-F]+)\b', r'0x\1', text)
        t = re.sub(r'(?<![\w)\]])%([01]+)\b', r'0b\1', t)
        t = re.sub(r'(?<![\w.)])\.(\w+)', lambda m: self.scope.replace('.', '_') + '__' + m.group(1), t)
        t = t.replace('@', str(self.pc))
        try:
            return int(eval(t, self.names))
        except NameError as e:
            if self.last:
                raise AsmError('%s: %s' % (self.where, e))
            return 0
        except Exception as e:
            raise AsmError('%s: cannot work out %r (%s)' % (self.where, text, e))

    def run(self, sources):
        """sources: [(file name, text)]. Returns {address: byte}."""
        for self.last in (False, True):
            self.pc, self.rp, self.scope, self.code = 0, 0xc000, '', {}
            for name, text in sources:
                for i, line in enumerate(text.split('\n')):
                    self.where = '%s:%d' % (name, i + 1)
                    self.line(line)
        return self.code

    def define(self, name, v):
        if self.last and self.names.get(name) != v:
            raise AsmError('%s: %s moved from %r to %r' % (self.where, name, self.names.get(name), v))
        if not self.last and name in self.names:
            raise AsmError('%s: %s defined twice' % (self.where, name))
        self.names[name] = v

    def emit(self, *data):
        for b in data:
            if self.pc in self.code:
                raise AsmError('%s: byte %04x written twice' % (self.where, self.pc))
            self.code[self.pc] = b & 255
            self.pc += 1

    def byte(self, text):
        v = self.value(text)
        if self.last and not -128 <= v <= 255:
            raise AsmError('%s: %s = %d does not fit a byte' % (self.where, text, v))
        return v & 255

    def line(self, line):
        if ';' in line:
            q = False
            for i, ch in enumerate(line):
                if ch == '"':
                    q = not q
                elif ch == ';' and not q:
                    line = line[:i]
                    break
        line = line.strip()
        m = re.match(r'(\.?\w+):\s*(.*)$', line)
        if m:
            name, line = m.groups()
            if name[0] == '.':
                self.define(self.scope + '__' + name[1:], self.pc)
            else:
                self.scope = name
                self.define(name, self.pc)
        if not line:
            return
        m = re.match(r'(\w+)\s+equ\s+(.*)$', line)
        if m:
            self.define(m.group(1), self.value(m.group(2)))
            return
        op, _, rest = line.partition(' ')
        op = op.lower()
        args = split(rest)
        try:
            self.instruction(op, args)
        except (KeyError, IndexError, ValueError):
            raise AsmError('%s: what is %r?' % (self.where, line))

    def instruction(self, op, args):
        emit = self.emit
        if op == 'org':
            self.pc = self.value(args[0])
        elif op == 'ram':
            self.rp = self.value(args[0])
        elif op == 'var':
            self.define(args[0], self.rp)
            self.rp += self.value(args[1]) if len(args) > 1 else 1
        elif op == 'charmap':
            self.charmap[args[0][1:-1]] = self.value(args[1])
        elif op == 'db':
            for a in args:
                if a[0] == '"':
                    for ch in a[1:-1]:
                        if ch not in self.charmap:
                            raise AsmError('%s: no tile for %r' % (self.where, ch))
                        emit(self.charmap[ch])
                else:
                    emit(self.byte(a))
        elif op == 'dw':
            for a in args:
                v = self.value(a)
                emit(v, v >> 8)
        elif op == 'ds':
            fill = self.byte(args[1]) if len(args) > 1 else 0
            emit(*[fill] * self.value(args[0]))
        elif op == 'incbin':
            emit(*self.blobs[args[0]])
        elif op in PLAIN and not args:
            emit(*PLAIN[op])
        elif op in ('ld', 'ldh'):
            self.load(op, *args)
        elif op in ('push', 'pop'):
            emit((0xc5 if op == 'push' else 0xc1) | STACK[args[0]] << 4)
        elif op in ALU:
            if op == 'add' and args[0] == 'hl':
                emit(0x09 | R16[args[1]] << 4)
            elif op == 'add' and args[0] == 'sp':
                emit(0xe8, self.byte(args[1]))
            else:
                src = args[-1]
                if len(args) == 2 and args[0] != 'a':
                    raise ValueError
                if src in R8:
                    emit(0x80 | ALU[op] << 3 | R8[src])
                else:
                    emit(0xc6 | ALU[op] << 3, self.byte(src))
        elif op in ('inc', 'dec'):
            if args[0] in R8:
                emit((4 if op == 'inc' else 5) | R8[args[0]] << 3)
            else:
                emit((3 if op == 'inc' else 0x0b) | R16[args[0]] << 4)
        elif op in ('jp', 'call'):
            if args == ['hl']:
                emit(0xe9)
                return
            base = 0xc3 if op == 'jp' else 0xcd
            if len(args) == 2:
                base = (0xc2 if op == 'jp' else 0xc4) | CC[args[0]] << 3
            v = self.value(args[-1])
            emit(base, v, v >> 8)
        elif op == 'jr':
            base = 0x20 | CC[args[0]] << 3 if len(args) == 2 else 0x18
            d = self.value(args[-1]) - self.pc - 2
            if self.last and not -128 <= d <= 127:
                raise AsmError('%s: jr reaches %d bytes' % (self.where, d))
            emit(base, d)
        elif op == 'ret':
            emit(0xc0 | CC[args[0]] << 3)
        elif op == 'rst':
            emit(0xc7 | self.value(args[0]))
        elif op in ROT:
            emit(0xcb, ROT[op] << 3 | R8[args[0]])
        elif op in ('bit', 'res', 'set'):
            emit(0xcb, {'bit': 0x40, 'res': 0x80, 'set': 0xc0}[op] | self.value(args[0]) << 3 | R8[args[1]])
        else:
            raise ValueError

    def load(self, op, dst, src):
        emit = self.emit
        if op == 'ldh':
            if dst == '[c]':
                emit(0xe2)
            elif src == '[c]':
                emit(0xf2)
            elif dst == 'a':
                emit(0xf0, self.high_page(src))
            else:
                emit(0xe0, self.high_page(dst))
        elif dst in R8 and src in R8:
            if dst == src == '[hl]':
                raise ValueError
            emit(0x40 | R8[dst] << 3 | R8[src])
        elif dst == 'a' and src in ('[bc]', '[de]', '[hl+]', '[hl-]'):
            emit({'[bc]': 0x0a, '[de]': 0x1a, '[hl+]': 0x2a, '[hl-]': 0x3a}[src])
        elif src == 'a' and dst in ('[bc]', '[de]', '[hl+]', '[hl-]'):
            emit({'[bc]': 0x02, '[de]': 0x12, '[hl+]': 0x22, '[hl-]': 0x32}[dst])
        elif dst == 'sp' and src == 'hl':
            emit(0xf9)
        elif dst == 'hl' and src.startswith('sp'):
            emit(0xf8, self.byte(src[2:]))
        elif dst in R16:
            v = self.value(src)
            emit(0x01 | R16[dst] << 4, v, v >> 8)
        elif dst[0] == '[' and src == 'sp':
            v = self.value(dst[1:-1])
            emit(0x08, v, v >> 8)
        elif dst == 'a' and src[0] == '[':
            v = self.value(src[1:-1])
            emit(0xfa, v, v >> 8)
        elif dst[0] == '[' and dst != '[hl]' and src == 'a':
            v = self.value(dst[1:-1])
            emit(0xea, v, v >> 8)
        elif dst in R8:
            emit(0x06 | R8[dst] << 3, self.byte(src))
        else:
            raise ValueError

    def high_page(self, text):
        v = self.value(text[1:-1])
        if self.last and not 0xff00 <= v <= 0xffff:
            raise AsmError('%s: %s is not in the high page' % (self.where, text))
        return v & 255
