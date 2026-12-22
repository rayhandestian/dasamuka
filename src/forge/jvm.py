"""An assembler for Java class files.

    class public duta/Duta extends org/bukkit/plugin/java/JavaPlugin
    field private img Ljava/awt/image/BufferedImage;
    method public main ([Ljava/lang/String;)V stack 4 locals 2
        aload 0
        ldc "text"
        invokevirtual java/io/PrintStream println (Ljava/lang/String;)V
      again:
        goto again
    end

Written as version 49 (Java 5), the last one whose code the machine checks for
itself instead of asking the compiler for hints.
"""
import re

ACCESS = {'public': 1, 'private': 2, 'static': 8, 'final': 16}
SIMPLE = {'aconst_null': 1, 'aaload': 0x32, 'aastore': 0x53, 'pop': 0x57, 'dup': 0x59, 'dup_x1': 0x5a, 'iadd': 0x60, 'isub': 0x64,
          'imul': 0x68, 'idiv': 0x6c, 'ireturn': 0xac, 'areturn': 0xb0, 'return': 0xb1, 'arraylength': 0xbe, 'athrow': 0xbf}
LOCAL = {'iload': 0x15, 'aload': 0x19, 'istore': 0x36, 'astore': 0x3a}
JUMP = {'ifeq': 0x99, 'ifne': 0x9a, 'iflt': 0x9b, 'if_icmpne': 0xa0, 'if_icmplt': 0xa1, 'goto': 0xa7, 'ifnull': 0xc6, 'ifnonnull': 0xc7}
CLASSY = {'new': 0xbb, 'anewarray': 0xbd, 'checkcast': 0xc0, 'instanceof': 0xc1}
FIELD = {'getstatic': 0xb2, 'putstatic': 0xb3, 'getfield': 0xb4, 'putfield': 0xb5}
CALL = {'invokevirtual': 0xb6, 'invokespecial': 0xb7, 'invokestatic': 0xb8, 'invokeinterface': 0xb9}


def u2(v):
    return (v & 0xffff).to_bytes(2, 'big')


class Pool:
    def __init__(self):
        self.items, self.index = [], {}

    def add(self, blob):
        if blob not in self.index:
            self.items.append(blob)
            self.index[blob] = len(self.items)
        return self.index[blob]

    def text(self, s):
        b = s.encode()
        return self.add(b'\x01' + u2(len(b)) + b)

    def klass(self, name):
        return self.add(b'\x07' + u2(self.text(name)))

    def string(self, s):
        return self.add(b'\x08' + u2(self.text(s)))

    def member(self, tag, owner, name, kind):
        o = self.klass(owner)
        nt = self.add(b'\x0c' + u2(self.text(name)) + u2(self.text(kind)))
        return self.add(bytes([tag]) + u2(o) + u2(nt))


def slots(kind):
    """How many arguments an interface call takes, itself included."""
    return 1 + len(re.findall(r'\[*(?:L[^;]*;|[BCFISZ])', kind[1:kind.index(')')]))


def assemble(text):
    """{class name: class file} for all the classes in text."""
    out = {}
    lines = [re.sub(r'(^|\s);.*$', '', ln).strip() for ln in text.split('\n')]
    pool = flags = this = parent = None
    fields, methods = [], []

    def finish():
        if pool is None:
            return
        me, up = pool.klass(this), pool.klass(parent)
        body = (u2(flags | 0x20) + u2(me) + u2(up) + u2(0) + u2(len(fields)) + b''.join(fields)
                + u2(len(methods)) + b''.join(methods) + u2(0))
        out[this] = (b'\xca\xfe\xba\xbe\0\0\x00\x31' + u2(len(pool.items) + 1) + b''.join(pool.items) + body)

    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line:
            continue
        w = line.split()
        if w[0] == 'class':
            finish()
            pool, fields, methods = Pool(), [], []
            at = w.index('extends')
            flags, this, parent = sum(ACCESS[x] for x in w[1:at - 1]), w[at - 1], w[at + 1]
        elif w[0] == 'field':
            fields.append(u2(sum(ACCESS[x] for x in w[1:-2])) + u2(pool.text(w[-2])) + u2(pool.text(w[-1])) + u2(0))
        elif w[0] == 'method':
            end = lines.index('end', i)
            at = w.index('stack')
            code = _code(pool, lines[i:end])
            i = end + 1
            attr = u2(int(w[at + 1])) + u2(int(w[at + 3])) + len(code).to_bytes(4, 'big') + code + u2(0) + u2(0)
            methods.append(u2(sum(ACCESS[x] for x in w[1:at - 2])) + u2(pool.text(w[at - 2])) + u2(pool.text(w[at - 1]))
                           + u2(1) + u2(pool.text('Code')) + len(attr).to_bytes(4, 'big') + attr)
        else:
            raise ValueError('what is %r?' % line)
    finish()
    return out


def _code(pool, lines):
    out, labels, fixes = bytearray(), {}, []
    for line in lines:
        if not line:
            continue
        if re.match(r'^\w+:$', line):
            labels[line[:-1]] = len(out)
            continue
        op, _, rest = line.partition(' ')
        rest = rest.strip()
        if op in SIMPLE:
            out.append(SIMPLE[op])
        elif op in LOCAL:
            out += bytes([LOCAL[op], int(rest)])
        elif op == 'int':
            v = int(rest)
            out += bytes([0x10, v & 255]) if -128 <= v < 128 else b'\x11' + u2(v)
        elif op == 'ldc':
            out += b'\x13' + u2(pool.string(rest[1:-1]) if rest[0] == '"' else pool.klass(rest))
        elif op in JUMP:
            fixes.append((len(out), rest))
            out += bytes([JUMP[op], 0, 0])
        elif op in CLASSY:
            out += bytes([CLASSY[op]]) + u2(pool.klass(rest))
        elif op in FIELD:
            out += bytes([FIELD[op]]) + u2(pool.member(9, *rest.split()))
        elif op in CALL:
            owner, name, kind = rest.split()
            face = op == 'invokeinterface'
            out += bytes([CALL[op]]) + u2(pool.member(11 if face else 10, owner, name, kind))
            if face:
                out += bytes([slots(kind), 0])
        else:
            raise ValueError('what is %r?' % line)
    for at, name in fixes:
        out[at + 1:at + 3] = u2(labels[name] - at)
    return bytes(out)
