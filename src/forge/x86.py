"""An assembler for as much of the 8086 as the boot program uses.

    name:            label (.name is local)
    db 1, "text"     dw expr     incbin name     align n
    mov ax, [si+2]   the usual instructions; a memory operand without a
                     register beside it needs 'byte' or 'word'
"""
import re

R16 = {'ax': 0, 'cx': 1, 'dx': 2, 'bx': 3, 'sp': 4, 'bp': 5, 'si': 6, 'di': 7}
R8 = {'al': 0, 'cl': 1, 'dl': 2, 'bl': 3, 'ah': 4, 'ch': 5, 'dh': 6, 'bh': 7}
SEG = {'es': 0, 'cs': 1, 'ss': 2, 'ds': 3}
BASE = {'bx+si': 0, 'bx+di': 1, 'bp+si': 2, 'bp+di': 3, 'si': 4, 'di': 5, 'bp': 6, 'bx': 7}
ALU = {'add': 0, 'or': 1, 'adc': 2, 'sbb': 3, 'and': 4, 'sub': 5, 'xor': 6, 'cmp': 7}
SHIFT = {'rol': 0, 'ror': 1, 'rcl': 2, 'rcr': 3, 'shl': 4, 'shr': 5, 'sar': 7}
UNARY = {'not': 2, 'neg': 3, 'mul': 4, 'imul': 5, 'div': 6}
JCC = {'jo': 0, 'jno': 1, 'jc': 2, 'jb': 2, 'jnc': 3, 'jae': 3, 'jz': 4, 'je': 4, 'jnz': 5, 'jne': 5, 'jbe': 6, 'ja': 7,
       'js': 8, 'jns': 9, 'jl': 12, 'jge': 13, 'jle': 14, 'jg': 15, 'loop': 0xe2 - 0x70, 'jcxz': 0xe3 - 0x70}
PLAIN = {'cli': 0xfa, 'sti': 0xfb, 'cld': 0xfc, 'ret': 0xc3, 'lodsb': 0xac, 'lodsw': 0xad, 'stosb': 0xaa, 'stosw': 0xab,
         'movsb': 0xa4, 'movsw': 0xa5, 'rep': 0xf3, 'nop': 0x90, 'hlt': 0xf4, 'cbw': 0x98, 'pusha': 0x60, 'popa': 0x61}


class Assembler:
    def __init__(self, blobs=None):
        self.blobs = blobs or {}

    def value(self, text):
        t = re.sub(r'(?<![\w.])\.(\w+)', lambda m: self.scope + '__' + m.group(1), text)
        try:
            return int(eval(t.replace('/', '//'), {'__builtins__': {}}, self.names))
        except NameError:
            if self.final:
                raise
            return 0x7000

    def run(self, text, origin):
        self.names = {}
        for self.final in (False, False, True):
            self.scope, self.origin, self.out = '', origin, bytearray()
            for line in text.split('\n'):
                self.text = line = line.split(';')[0].strip()
                m = re.match(r'(\.?\w+):\s*(.*)$', line)
                if m:
                    n, line = m.groups()
                    if n[0] == '.':
                        n = self.scope + '__' + n[1:]
                    else:
                        self.scope = n
                    self.names[n] = origin + len(self.out)
                if line:
                    op, _, rest = line.partition(' ')
                    self.one(op, [a.strip() for a in re.split(r',(?=(?:[^"]*"[^"]*")*[^"]*$)', rest)] if rest else [])
        return bytes(self.out)

    def put(self, *b):
        self.out += bytes(x & 255 for x in b)

    def word(self, v):
        self.put(v, v >> 8)

    def memory(self, reg, text):
        """ModRM bytes for [text], with reg in the middle field."""
        text = re.sub(r'\s', '', text)
        regs = re.findall(r'\b(bx|bp|si|di)\b', text)
        rest = re.sub(r'\b(bx|bp|si|di)\b', '', text)
        rest = re.sub(r'\+(?=[+)]|$)|^\+', '', rest)
        d = self.value(rest) if rest else 0
        if not regs:
            self.put(reg << 3 | 6)
            self.word(d)
            return
        rm = BASE['+'.join(sorted(regs, key='bx bp si di'.split().index))]
        if rest and not (-128 <= d <= 127 and re.match(r'^[-+]?\d+$', rest)):
            self.put(0x80 | reg << 3 | rm)
            self.word(d)
        elif d or rm == 6:
            self.put(0x40 | reg << 3 | rm, d)
        else:
            self.put(reg << 3 | rm)

    def one(self, op, a):
        put = self.put
        size = None
        for i, x in enumerate(a):
            for word, n in (('byte ', 0), ('word ', 1)):
                if x.startswith(word):
                    size, a[i] = n, x[5:].strip()
        kind = ['r16' if x in R16 else 'r8' if x in R8 else 'seg' if x in SEG else 'mem' if x[:1] == '[' else 'imm' for x in a]
        if op in PLAIN:
            put(PLAIN[op])
            if a:
                self.one(a[0], [])
        elif op == 'db':
            for x in a:
                put(*(x[1:-1].encode() if x[0] == '"' else [self.value(x)]))
        elif op == 'dw':
            for x in a:
                self.word(self.value(x))
        elif op == 'align':
            put(*[0] * (-(self.origin + len(self.out)) % self.value(a[0])))
        elif op == 'incbin':
            self.out += self.blobs[a[0]]
        elif op == 'int':
            put(0xcd, self.value(a[0]))
        elif op in JCC:
            d = self.value(a[0]) - self.origin - len(self.out) - 2
            if self.final and not -128 <= d <= 127:
                raise ValueError('%s: too far (%d)' % (self.text, d))
            put(0x70 + JCC[op], d)
        elif op in ('call', 'jmp') and ':' in a[0]:
            s, o = a[0].split(':')
            put(0xea)
            self.word(self.value(o))
            self.word(self.value(s))
        elif op in ('call', 'jmp'):
            d = self.value(a[0]) - self.origin - len(self.out) - 3
            put(0xe8 if op == 'call' else 0xe9)
            self.word(d)
        elif op in ('push', 'pop'):
            if kind[0] == 'seg':
                put((6 if op == 'push' else 7) | SEG[a[0]] << 3)
            else:
                put((0x50 if op == 'push' else 0x58) | R16[a[0]])
        elif op in ('in', 'out'):
            put({'in': {'al': 0xec}, 'out': {'dx': 0xee}}[op][a[0]])
        elif op in ('inc', 'dec'):
            k = 0 if op == 'inc' else 1
            if kind[0] == 'r16':
                put(0x40 | k << 3 | R16[a[0]])
            elif kind[0] == 'r8':
                put(0xfe, 0xc0 | k << 3 | R8[a[0]])
            else:
                put(0xfe | size)
                self.memory(k, a[0][1:-1])
        elif op in SHIFT:
            wide = kind[0] == 'r16'
            put((0xd2 if a[1] == 'cl' else 0xd0) | wide, 0xc0 | SHIFT[op] << 3 | (R16 if wide else R8)[a[0]])
        elif op in UNARY:
            if kind[0] == 'mem':
                put(0xf6 | size)
                self.memory(UNARY[op], a[0][1:-1])
            else:
                wide = kind[0] == 'r16'
                put(0xf6 | wide, 0xc0 | UNARY[op] << 3 | (R16 if wide else R8)[a[0]])
        elif op == 'mov' and 'seg' in kind:
            if kind[0] == 'seg':
                put(0x8e, 0xc0 | SEG[a[0]] << 3 | R16[a[1]])
            else:
                put(0x8c, 0xc0 | SEG[a[1]] << 3 | R16[a[0]])
        elif op in ('mov', 'test', 'xchg') or op in ALU:
            if kind[1] == 'imm':
                v = self.value(a[1])
                if op == 'mov' and kind[0] != 'mem':
                    if kind[0] == 'r16':
                        put(0xb8 | R16[a[0]])
                        self.word(v)
                    else:
                        put(0xb0 | R8[a[0]], v)
                    return
                wide = size if kind[0] == 'mem' else kind[0] == 'r16'
                code, sub = (0xc6, 0) if op == 'mov' else (0xf6, 0) if op == 'test' else (0x80, ALU[op])
                put(code | bool(wide))
                if kind[0] == 'mem':
                    self.memory(sub, a[0][1:-1])
                else:
                    put(0xc0 | sub << 3 | (R16 if wide else R8)[a[0]])
                put(v)
                if wide:
                    put(v >> 8)
            else:
                into = kind[0] != 'mem'                # register on the left?
                reg, other, ok = (a[0], a[1], kind[1]) if into else (a[1], a[0], kind[0])
                wide = reg in R16
                code = 0x88 if op == 'mov' else 0x84 if op == 'test' else 0x86 if op == 'xchg' else ALU[op] << 3
                put(code | (2 if into and op not in ('test', 'xchg') else 0) | wide)
                n = (R16 if wide else R8)[reg]
                if ok == 'mem':
                    self.memory(n, other[1:-1])
                else:
                    put(0xc0 | n << 3 | (R16 if wide else R8)[other])
        else:
            raise ValueError('what is %r?' % self.text)
