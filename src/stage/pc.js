// A PC with very little in it: enough of an 8086, a clock, a keyboard and the
// VGA's 256-colour mode to run the boot program of the disc.
// new PC(bytes); call .run() some 18 times a second; read .paint(pixels).
"use strict";

class PC {
  constructor(program) {
    this.mem = new Uint8Array(1 << 20);
    this.mem.set(program, 0x7c00);
    this.r = new Uint16Array(8);          // ax cx dx bx sp bp si di
    this.s = new Uint16Array(4);          // es cs ss ds
    this.ip = 0x7c00;
    this.cf = this.zf = this.sf = this.of = 0;
    this.dac = new Uint8Array(768);
    this.at = 0;                          // where the next palette byte goes
    this.keys = [];
    this.off = false;
  }

  b(seg, p) { return this.mem[(seg << 4) + (p & 0xffff) & 0xfffff]; }
  w(seg, p) { return this.b(seg, p) | this.b(seg, p + 1) << 8; }
  next() { return this.b(this.s[1], this.ip++); }
  next2() { return this.next() | this.next() << 8; }
  store(seg, p, v) { this.mem[(seg << 4) + (p & 0xffff) & 0xfffff] = v; }

  // registers by number: 8 bits (al cl dl bl ah ch dh bh) or 16
  reg(i, wide) { return wide ? this.r[i] : this.r[i & 3] >> (i & 4) * 2 & 255; }
  put(i, wide, v) {
    if (wide) this.r[i] = v;
    else this.r[i & 3] = i & 4 ? this.r[i & 3] & 255 | (v & 255) << 8 : this.r[i & 3] & 0xff00 | v & 255;
  }

  // the byte that says which operands: this.g is the register, get and set the other
  operand() {
    const m = this.next(), mod = m >> 6, rm = m & 7, [, , , bx, , bp, si, di] = this.r;
    this.g = m >> 3 & 7;
    this.direct = mod === 3 ? rm : -1;
    if (mod === 3) return;
    let seg = rm === 2 || rm === 3 || rm === 6 && mod ? 2 : 3;
    let p = [bx + si, bx + di, bp + si, bp + di, si, di, bp, bx][rm];
    if (rm === 6 && !mod) p = this.next2();
    if (mod === 1) p += this.next() << 24 >> 24;
    if (mod === 2) p += this.next2();
    this.seg = this.s[this.over < 0 ? seg : this.over];
    this.p = p;
  }
  get(wide) { return this.direct >= 0 ? this.reg(this.direct, wide) : wide ? this.w(this.seg, this.p) : this.b(this.seg, this.p); }
  set(wide, v) {
    if (this.direct >= 0) return this.put(this.direct, wide, v);
    this.store(this.seg, this.p, v);
    if (wide) this.store(this.seg, this.p + 1, v >> 8);
  }

  flags(v, wide) {
    const top = wide ? 0x8000 : 128;
    this.zf = (v & top * 2 - 1) === 0;
    this.sf = (v & top) !== 0;
    return v & top * 2 - 1;
  }
  alu(op, a, b, wide) {                   // add or adc sbb and sub xor cmp
    const size = wide ? 0x10000 : 256;
    let v;
    if (op === 1 || op === 4 || op === 6) {
      this.cf = this.of = 0;
      return this.flags(op === 1 ? a | b : op === 4 ? a & b : a ^ b, wide);
    }
    if (op === 0 || op === 2) v = a + b + (op === 2 && this.cf ? 1 : 0);
    else v = a - b - (op === 3 && this.cf ? 1 : 0);
    this.cf = v < 0 || v >= size;
    this.of = ((op === 0 || op === 2 ? ~(a ^ b) : a ^ b) & (a ^ v) & size >> 1) !== 0;
    return this.flags(v, wide);
  }
  jump(c) {
    const t = [this.of, this.cf, this.zf, this.cf || this.zf, this.sf, 0, this.sf !== this.of, this.zf || this.sf !== this.of][c >> 1];
    return !!t !== !!(c & 1);
  }
  push(v) { this.r[4] -= 2; this.store(this.s[2], this.r[4], v); this.store(this.s[2], this.r[4] + 1, v >> 8); }
  pop() { const v = this.w(this.s[2], this.r[4]); this.r[4] += 2; return v; }

  bios(n) {
    const ah = this.r[0] >> 8;
    if (n === 0x16 && ah === 1) this.zf = !this.keys.length;
    if (n === 0x16 && ah === 0) this.r[0] = this.keys.shift() || 0;
    if (n === 0x15) this.off = true;
  }

  // one string instruction: a4 movs, aa stos, ac lods, and the wide ones
  string(op) {
    const wide = op & 1, n = wide ? 2 : 1, src = this.s[this.over < 0 ? 3 : this.over];
    for (let i = 0; i < n; i++) {
      const v = op < 0xa6 || op > 0xab ? this.b(src, this.r[6] + i) : this.r[0] >> i * 8 & 255;
      if (op > 0xab) this.put(i * 4, 0, v);
      else this.store(this.s[0], this.r[7] + i, v);
    }
    if (op < 0xa6 || op > 0xab) this.r[6] += n;
    if (op < 0xac) this.r[7] += n;
  }

  // run until it sleeps, one tick of the clock later than the last time
  run(limit = 4e6) {
    this.mem[0x46c]++;
    while (limit-- > 0 && !this.off) {
      this.over = -1;
      let rep = 0, op;
      for (;;) {
        op = this.next();
        if ((op & 0xe7) === 0x26) this.over = op >> 3 & 3;
        else if (op === 0xf2 || op === 0xf3) rep = 1;
        else break;
      }
      const wide = op & 1, r = this.r;
      if (op < 0x40 && (op & 7) < 6) {
        const k = op >> 3;
        if ((op & 7) > 3) {
          const v = this.alu(k, this.reg(0, wide), wide ? this.next2() : this.next(), wide);
          if (k !== 7) this.put(0, wide, v);
        } else {
          this.operand();
          const a = this.get(wide), b = this.reg(this.g, wide);
          const v = op & 2 ? this.alu(k, b, a, wide) : this.alu(k, a, b, wide);
          if (k !== 7) op & 2 ? this.put(this.g, wide, v) : this.set(wide, v);
        }
      } else if (op < 0x20) (op & 7) === 6 ? this.push(this.s[op >> 3]) : this.s[op >> 3] = this.pop();
      else if (op < 0x50 && op > 0x3f) {
        const c = this.cf;
        r[op & 7] = this.alu(op & 8 ? 5 : 0, r[op & 7], 1, 1);
        this.cf = c;
      } else if (op < 0x58 && op > 0x4f) this.push(r[op & 7]);
      else if (op < 0x60 && op > 0x57) r[op & 7] = this.pop();
      else if ((op & 0xf0) === 0x70) {
        const d = this.next() << 24 >> 24;
        if (this.jump(op & 15)) this.ip += d;
      } else if (op >= 0xa4 && op < 0xae && op !== 0xa8 && op !== 0xa9) {
        if (!rep) this.string(op);
        else while (r[1]) { this.string(op); r[1]--; }
      } else if (op >= 0xb0 && op < 0xb8) this.put(op & 7, 0, this.next());
      else if (op >= 0xb8 && op < 0xc0) r[op & 7] = this.next2();
      else switch (op) {
        case 0x80: case 0x81: case 0x83: {
          this.operand();
          const a = this.get(wide), b = op === 0x81 ? this.next2() : op === 0x83 ? this.next() << 24 >> 24 & 0xffff : this.next();
          const v = this.alu(this.g, a, b, wide);
          if (this.g !== 7) this.set(wide, v);
          break;
        }
        case 0x84: case 0x85: this.operand(); this.alu(4, this.get(wide), this.reg(this.g, wide), wide); break;
        case 0x88: case 0x89: this.operand(); this.set(wide, this.reg(this.g, wide)); break;
        case 0x8a: case 0x8b: this.operand(); this.put(this.g, wide, this.get(wide)); break;
        case 0x8c: this.operand(); this.set(1, this.s[this.g]); break;
        case 0x8e: this.operand(); this.s[this.g] = this.get(1); break;
        case 0xa0: case 0xa1: case 0xa2: case 0xa3: {
          this.seg = this.s[this.over < 0 ? 3 : this.over]; this.p = this.next2(); this.direct = -1;
          op & 2 ? this.set(wide, this.reg(0, wide)) : this.put(0, wide, this.get(wide));
          break;
        }
        case 0xa8: this.alu(4, r[0] & 255, this.next(), 0); break;
        case 0xa9: this.alu(4, r[0], this.next2(), 1); break;
        case 0xc3: this.ip = this.pop(); break;
        case 0xc6: case 0xc7: this.operand(); this.set(wide, wide ? this.next2() : this.next()); break;
        case 0xcd: this.bios(this.next()); break;
        case 0xd0: case 0xd1: {           // shifts by one: only the plain ones
          this.operand();
          const v = this.get(wide), top = wide ? 0x8000 : 128;
          if (this.g === 4) { this.cf = (v & top) !== 0; this.set(wide, this.flags(v << 1, wide)); }
          else if (this.g === 5) { this.cf = v & 1; this.set(wide, this.flags(v >> 1, wide)); }
          else throw Error("shift " + this.g);
          break;
        }
        case 0xe2: { const d = this.next() << 24 >> 24; if (--r[1]) this.ip += d; break; }
        case 0xe8: { const d = this.next2(); this.push(this.ip); this.ip += d; break; }
        case 0xe9: { const d = this.next2(); this.ip += d; break; }
        case 0xea: { const p = this.next2(); this.s[1] = this.next2(); this.ip = p; break; }
        case 0xeb: { const d = this.next() << 24 >> 24; this.ip += d; break; }
        case 0xec: this.put(0, 0, 0); break;
        case 0xee: {
          const v = r[0] & 255;
          if (r[2] === 0x3c8) this.at = v * 3;
          if (r[2] === 0x3c9) { this.dac[this.at] = v; this.at = (this.at + 1) % 768; }
          break;
        }
        case 0xf4: this.ip &= 0xffff; return;
        case 0xf6: case 0xf7: {
          this.operand();
          const v = this.get(wide);
          if (this.g === 0) { this.alu(4, v, wide ? this.next2() : this.next(), wide); break; }
          if (this.g !== 4) throw Error("f6 /" + this.g);
          const m = v * this.reg(0, wide);
          if (wide) { r[0] = m; r[2] = m / 65536; } else r[0] = m;
          break;
        }
        case 0xfa: case 0xfb: case 0xfc: break;
        case 0xfe: case 0xff: {
          this.operand();
          if (this.g > 1) throw Error("ff /" + this.g);
          const c = this.cf;
          this.set(wide, this.alu(this.g ? 5 : 0, this.get(wide), 1, wide));
          this.cf = c;
          break;
        }
        default: throw Error("no such instruction here: " + op.toString(16));
      }
      this.ip &= 0xffff;
    }
  }

  // 320 by 200 pixels, as 32-bit numbers
  paint(out) {
    const c = new Uint32Array(256), d = this.dac;
    for (let i = 0; i < 256; i++) c[i] = 0xff000000 | (d[i * 3 + 2] * 255 / 63) << 16 | (d[i * 3 + 1] * 255 / 63) << 8 | d[i * 3] * 255 / 63;
    for (let i = 0; i < 64000; i++) out[i] = c[this.mem[0xa0000 + i]];
  }
}
