// A Game Boy, grey or in colour, for cartridges without a mapper chip.
// new GameBoy(bytes); set .keys; call .frame(); read .pixels and .sound.
"use strict";

class GameBoy {
  constructor(rom, colour = true) {
    this.rom = rom;
    this.colour = colour && rom[0x143] > 127;
    this.vram = new Uint8Array(0x4000);
    this.wram = new Uint8Array(0x2000);
    this.oam = new Uint8Array(160);
    this.io = new Uint8Array(256);        // and high memory
    this.pal = new Uint8Array(128);       // colour palettes, background then sprites
    this.rgb = new Uint32Array(64);
    this.pixels = new Uint32Array(160 * 144);
    this.keys = 0;                        // bits: right left up down a b select start
    this.rate = 48000;
    this.sound = new Float32Array(4096);  // left, right, left, right
    this.soundAt = 0;
    // state after the start-up program
    this.a = this.colour ? 0x11 : 1;
    this.f = 0xb0;
    this.b = 0; this.c = 0x13; this.d = 0; this.e = 0xd8; this.h = 1; this.l = 0x4d;
    this.sp = 0xfffe; this.pc = 0x100;
    this.ime = 0; this.wake = 0; this.halted = false;
    this.dot = 0; this.windowLine = 0; this.div = 0; this.tima = 0;
    this.done = false;
    this.io[0x40] = 0x91; this.io[0x47] = 0xfc; this.io[0x26] = 0x80;
    this.chan = [0, 1, 2, 3].map(() => ({ on: 0, len: 0, vol: 0, env: 0, phase: 0, freq: 0, sweep: 0, lfsr: 0x7fff }));
    this.sampleT = 0; this.seqT = 0; this.seq = 0;
    this.dcL = 0; this.dcR = 0;
  }

  // ---- memory
  read(p) {
    if (p < 0x8000) return this.rom[p];
    if (p < 0xa000) return this.vram[p - 0x8000 + (this.io[0x4f] & 1) * 0x2000];
    if (p < 0xc000) return 255;
    if (p < 0xfe00) return this.wram[p & 0x1fff];
    if (p < 0xfea0) return this.oam[p - 0xfe00];
    if (p < 0xff00) return 255;
    p &= 255;
    const io = this.io;
    switch (p) {
      case 0x00: {
        let k = 15;
        if (!(io[0] & 16)) k &= ~this.keys;
        if (!(io[0] & 32)) k &= ~(this.keys >> 4);
        return 0xc0 | io[0] & 0x30 | k & 15;
      }
      case 0x04: return this.div >> 8;
      case 0x0f: return io[p] | 0xe0;
      case 0x26: return 0x70 | io[p] & 0x80 | this.chan.reduce((s, c, i) => s | (c.on ? 1 << i : 0), 0);
      case 0x41: return 0x80 | io[p] & 0x78 | (io[0x44] === io[0x45] ? 4 : 0) | this.mode();
      case 0x4f: return this.colour ? io[p] | 0xfe : 255;
      case 0x69: return this.pal[io[0x68] & 63];
      case 0x6b: return this.pal[64 + (io[0x6a] & 63)];
    }
    return io[p];
  }

  write(p, v) {
    if (p < 0x8000) return;
    if (p < 0xa000) { this.vram[p - 0x8000 + (this.io[0x4f] & 1) * 0x2000] = v; return; }
    if (p < 0xc000) return;
    if (p < 0xfe00) { this.wram[p & 0x1fff] = v; return; }
    if (p < 0xfea0) { this.oam[p - 0xfe00] = v; return; }
    if (p < 0xff00) return;
    p &= 255;
    const io = this.io;
    if (p >= 0x10 && p < 0x27) { this.soundWrite(p, v); return; }
    switch (p) {
      case 0x04: this.div = 0; return;
      case 0x44: return;
      case 0x40:
        if (io[p] & 128 && !(v & 128)) { this.dot = 0; io[0x44] = 0; this.windowLine = 0; }
        break;
      case 0x46:
        for (let i = 0; i < 160; i++) this.oam[i] = this.read(v << 8 | i);
        break;
      case 0x4f: if (!this.colour) return; break;
      case 0x69: this.colourWrite(0x68, 0, v); return;
      case 0x6b: this.colourWrite(0x6a, 64, v); return;
    }
    io[p] = v;
  }

  colourWrite(index, base, v) {
    const at = base + (this.io[index] & 63);
    this.pal[at] = v;
    if (this.io[index] & 128) this.io[index] = 128 | this.io[index] + 1 & 63;
    const w = this.pal[at & ~1] | this.pal[at | 1] << 8;
    const five = n => n << 3 | n >> 2;
    this.rgb[at >> 1] = 0xff000000 | five(w >> 10 & 31) << 16 | five(w >> 5 & 31) << 8 | five(w & 31);
  }

  // ---- processor
  frame() {
    this.done = false;
    this.soundAt = 0;
    let limit = 200000;
    while (!this.done && limit-- > 0) {
      const wanted = this.io[0x0f] & this.io[0xff] & 31;
      if (wanted) {
        this.halted = false;
        if (this.ime) {
          const n = 31 - Math.clz32(wanted & -wanted);
          this.ime = 0;
          this.io[0x0f] &= ~(1 << n);
          this.push(this.pc);
          this.pc = 0x40 + n * 8;
          this.tick(5);
        }
      }
      if (this.wake) { this.ime = 1; this.wake = 0; }
      this.tick(this.halted ? 1 : this.step());
    }
  }

  push(v) {
    this.sp = this.sp - 1 & 0xffff; this.write(this.sp, v >> 8);
    this.sp = this.sp - 1 & 0xffff; this.write(this.sp, v & 255);
  }
  pop() {
    const v = this.read(this.sp) | this.read(this.sp + 1 & 0xffff) << 8;
    this.sp = this.sp + 2 & 0xffff;
    return v;
  }
  next() { const v = this.read(this.pc); this.pc = this.pc + 1 & 0xffff; return v; }
  next2() { return this.next() | this.next() << 8; }

  get(i) {
    switch (i) {
      case 0: return this.b; case 1: return this.c; case 2: return this.d; case 3: return this.e;
      case 4: return this.h; case 5: return this.l; case 6: return this.read(this.h << 8 | this.l);
    }
    return this.a;
  }
  set(i, v) {
    switch (i) {
      case 0: this.b = v; break; case 1: this.c = v; break; case 2: this.d = v; break; case 3: this.e = v; break;
      case 4: this.h = v; break; case 5: this.l = v; break; case 6: this.write(this.h << 8 | this.l, v); break;
      default: this.a = v;
    }
  }
  pair(i) {
    return i === 0 ? this.b << 8 | this.c : i === 1 ? this.d << 8 | this.e : i === 2 ? this.h << 8 | this.l : this.sp;
  }
  setPair(i, v) {
    v &= 0xffff;
    if (i === 0) { this.b = v >> 8; this.c = v & 255; }
    else if (i === 1) { this.d = v >> 8; this.e = v & 255; }
    else if (i === 2) { this.h = v >> 8; this.l = v & 255; }
    else this.sp = v;
  }
  test(i) { return i === 0 ? !(this.f & 128) : i === 1 ? this.f & 128 : i === 2 ? !(this.f & 16) : this.f & 16; }

  alu(op, v) {
    const a = this.a, carry = this.f >> 4 & 1;
    let r;
    switch (op) {
      case 0: r = a + v; this.f = (a & 15) + (v & 15) > 15 ? 32 : 0; break;
      case 1: r = a + v + carry; this.f = (a & 15) + (v & 15) + carry > 15 ? 32 : 0; break;
      case 3: r = a - v - carry; this.f = 64 | ((a & 15) - (v & 15) - carry < 0 ? 32 : 0); break;
      case 4: r = a & v; this.f = 32; break;
      case 5: r = a ^ v; this.f = 0; break;
      case 6: r = a | v; this.f = 0; break;
      default: r = a - v; this.f = 64 | ((a & 15) < (v & 15) ? 32 : 0);
    }
    if (r < 0 || r > 255) this.f |= 16;
    r &= 255;
    if (!r) this.f |= 128;
    if (op !== 7) this.a = r;
  }

  shift(op, v) {
    const carry = this.f >> 4 & 1;
    let out, r;
    switch (op) {
      case 0: out = v >> 7; r = v << 1 | out; break;
      case 1: out = v & 1; r = v >> 1 | out << 7; break;
      case 2: out = v >> 7; r = v << 1 | carry; break;
      case 3: out = v & 1; r = v >> 1 | carry << 7; break;
      case 4: out = v >> 7; r = v << 1; break;
      case 5: out = v & 1; r = v >> 1 | v & 128; break;
      case 6: out = 0; r = v << 4 | v >> 4; break;
      default: out = v & 1; r = v >> 1;
    }
    r &= 255;
    this.f = (r ? 0 : 128) | out << 4;
    return r;
  }

  // One instruction; returns the machine cycles it took.
  step() {
    const op = this.next(), y = op >> 3 & 7, z = op & 7;
    if (op >> 6 === 1) {
      if (op === 0x76) { this.halted = true; return 1; }
      this.set(y, this.get(z));
      return y === 6 || z === 6 ? 2 : 1;
    }
    if (op >> 6 === 2) { this.alu(y, this.get(z)); return z === 6 ? 2 : 1; }
    if (op < 64) {
      const p = y >> 1;
      switch (z) {
        case 0: {
          if (y === 0) return 1;
          if (y === 1) { const n = this.next2(); this.write(n, this.sp & 255); this.write(n + 1 & 0xffff, this.sp >> 8); return 5; }
          if (y === 2) { this.next(); return 1; }
          const d = this.next() << 24 >> 24;
          if (y > 3 && !this.test(y - 4)) return 2;
          this.pc = this.pc + d & 0xffff;
          return 3;
        }
        case 1: {
          if (!(y & 1)) { this.setPair(p, this.next2()); return 3; }
          const a = this.pair(2), b = this.pair(p);
          this.f = this.f & 128 | ((a & 0xfff) + (b & 0xfff) > 0xfff ? 32 : 0) | (a + b > 0xffff ? 16 : 0);
          this.setPair(2, a + b);
          return 2;
        }
        case 2: {
          const at = this.pair(Math.min(p, 2));
          if (y & 1) this.a = this.read(at); else this.write(at, this.a);
          if (p > 1) this.setPair(2, at + (p === 2 ? 1 : -1));
          return 2;
        }
        case 3: this.setPair(p, this.pair(p) + (y & 1 ? -1 : 1)); return 2;
        case 4: { const v = this.get(y) + 1 & 255; this.set(y, v); this.f = this.f & 16 | (v ? 0 : 128) | (v & 15 ? 0 : 32); return y === 6 ? 3 : 1; }
        case 5: { const v = this.get(y) - 1 & 255; this.set(y, v); this.f = this.f & 16 | 64 | (v ? 0 : 128) | ((v & 15) === 15 ? 32 : 0); return y === 6 ? 3 : 1; }
        case 6: this.set(y, this.next()); return y === 6 ? 3 : 2;
      }
      switch (y) {
        case 0: case 1: case 2: case 3: this.a = this.shift(y, this.a); this.f &= 16; return 1;
        case 4: {
          let a = this.a, c = this.f & 16;
          if (this.f & 64) { if (this.f & 32) a -= 6; if (c) a -= 0x60; }
          else { if (c || a > 0x99) { a += 0x60; c = 16; } if (this.f & 32 || (this.a & 15) > 9) a += 6; }
          this.a = a & 255;
          this.f = this.f & 64 | (this.a ? 0 : 128) | c;
          return 1;
        }
        case 5: this.a ^= 255; this.f |= 96; return 1;
        case 6: this.f = this.f & 128 | 16; return 1;
      }
      this.f = this.f & 128 | ~this.f & 16;
      return 1;
    }
    switch (z) {
      case 0: {
        if (y < 4) { if (!this.test(y)) return 2; this.pc = this.pop(); return 5; }
        if (y === 4) { this.write(0xff00 | this.next(), this.a); return 3; }
        if (y === 6) { this.a = this.read(0xff00 | this.next()); return 3; }
        const n = this.next(), s = this.sp;
        this.f = ((s & 15) + (n & 15) > 15 ? 32 : 0) | ((s & 255) + n > 255 ? 16 : 0);
        const r = s + (n << 24 >> 24) & 0xffff;
        if (y === 5) { this.sp = r; return 4; }
        this.setPair(2, r);
        return 3;
      }
      case 1: {
        const p = y >> 1;
        if (!(y & 1)) {
          const v = this.pop();
          if (p === 3) { this.a = v >> 8; this.f = v & 0xf0; } else this.setPair(p, v);
          return 3;
        }
        if (p === 0) { this.pc = this.pop(); return 4; }
        if (p === 1) { this.pc = this.pop(); this.ime = 1; return 4; }
        if (p === 2) { this.pc = this.pair(2); return 1; }
        this.sp = this.pair(2);
        return 2;
      }
      case 2: {
        if (y < 4) { const n = this.next2(); if (!this.test(y)) return 3; this.pc = n; return 4; }
        if (y === 4) { this.write(0xff00 | this.c, this.a); return 2; }
        if (y === 6) { this.a = this.read(0xff00 | this.c); return 2; }
        const n = this.next2();
        if (y === 5) this.write(n, this.a); else this.a = this.read(n);
        return 4;
      }
      case 3: {
        if (y === 0) { this.pc = this.next2(); return 4; }
        if (y === 6) { this.ime = 0; this.wake = 0; return 1; }
        if (y === 7) { this.wake = 1; return 1; }
        if (y !== 1) return 1;
        const cb = this.next(), r = cb & 7, n = cb >> 3 & 7, v = this.get(r);
        if (cb >> 6 === 1) { this.f = this.f & 16 | 32 | (v >> n & 1 ? 0 : 128); return r === 6 ? 3 : 2; }
        this.set(r, cb < 64 ? this.shift(n, v) : cb < 192 ? v & ~(1 << n) : v | 1 << n);
        return r === 6 ? 4 : 2;
      }
      case 4: {
        const n = this.next2();
        if (y > 3 || !this.test(y)) return 3;
        this.push(this.pc); this.pc = n;
        return 6;
      }
      case 5: {
        if (!(y & 1)) { this.push(y === 6 ? this.a << 8 | this.f : this.pair(y >> 1)); return 4; }
        const n = this.next2();
        this.push(this.pc); this.pc = n;
        return 6;
      }
      case 6: this.alu(y, this.next()); return 2;
    }
    this.push(this.pc); this.pc = y * 8;
    return 4;
  }

  // ---- everything that goes on meanwhile
  mode() {
    if (!(this.io[0x40] & 128)) return 0;
    return this.io[0x44] > 143 ? 1 : this.dot < 80 ? 2 : this.dot < 252 ? 3 : 0;
  }

  tick(m) {
    const io = this.io;
    let t = m * 4;
    const before = this.div;
    this.div = this.div + t & 0xffff;
    if (io[7] & 4) {
      const bit = [10, 4, 6, 8][io[7] & 3];
      this.tima += (this.div >> bit) - (before >> bit) & 0xffff >> bit;
      while (this.tima > 0) {
        this.tima--;
        io[5]++;
        if (!io[5]) { io[5] = io[6]; io[0x0f] |= 4; }
      }
    }
    this.soundTick(t);
    if (!(io[0x40] & 128)) {              // screen off: still count frames
      this.dot += t;
      if (this.dot > 70223) { this.dot -= 70224; this.pixels.fill(0xff000000); this.done = true; }
      return;
    }
    const was = this.mode();
    this.dot += t;
    if (this.dot > 455) {
      this.dot -= 456;
      const line = io[0x44] = (io[0x44] + 1) % 154;
      if (line === 0) this.windowLine = 0;
      if (line === io[0x45] && io[0x41] & 64) io[0x0f] |= 2;
      if (line === 144) { io[0x0f] |= 1; if (io[0x41] & 16) io[0x0f] |= 2; this.done = true; }
      else if (line < 144 && io[0x41] & 32) io[0x0f] |= 2;
    }
    if (was === 3 && this.mode() === 0) { this.line(io[0x44]); if (io[0x41] & 8) io[0x0f] |= 2; }
  }

  line(ly) {
    const io = this.io, lcdc = io[0x40], vram = this.vram, col = this.colour;
    const greys = [0xffffffff, 0xffaaaaaa, 0xff555555, 0xff000000];
    const shade = (reg, v) => greys[io[reg] >> v * 2 & 3];
    const solid = new Uint8Array(168);      // background colour numbers, +4 where it insists on being in front
    const at = ly * 160, out = this.pixels;
    const strip = (map, mx, my, from, to) => {
      for (let x = from; x < to; x++, mx = mx + 1 & 255) {
        const cell = map + (my >> 3) * 32 + (mx >> 3), tile = vram[cell], attr = col ? vram[cell + 0x2000] : 0;
        const row = attr & 64 ? 7 - (my & 7) : my & 7;
        const base = (lcdc & 16 ? tile * 16 : 0x1000 + (tile << 24 >> 24) * 16) + row * 2 + (attr & 8 ? 0x2000 : 0);
        const bit = attr & 32 ? mx & 7 : 7 - (mx & 7);
        const v = vram[base] >> bit & 1 | (vram[base + 1] >> bit & 1) << 1;
        solid[x] = v | (attr & 128 ? 4 : 0);
        out[at + x] = col ? this.rgb[(attr & 7) * 4 + v] : shade(0x47, v);
      }
    };
    if (col || lcdc & 1) strip(lcdc & 8 ? 0x1c00 : 0x1800, io[0x43], io[0x42] + ly & 255, 0, 160);
    else out.fill(greys[0], at, at + 160);
    if (lcdc & 32 && ly >= io[0x4a] && io[0x4b] < 167 && (col || lcdc & 1)) {
      const wx = io[0x4b] - 7;
      strip(lcdc & 64 ? 0x1c00 : 0x1800, wx < 0 ? -wx : 0, this.windowLine++, Math.max(0, wx), 160);
    }
    if (!(lcdc & 2)) return;
    const tall = lcdc & 4 ? 16 : 8, found = [];
    for (let i = 0; i < 160 && found.length < 10; i += 4) {
      const y = ly - (this.oam[i] - 16);
      if (y >= 0 && y < tall) found.push([col ? i : this.oam[i + 1] * 160 + i, i, y]);
    }
    found.sort((p, q) => q[0] - p[0]);      // the most important last
    for (const [, i, y] of found) {
      const x = this.oam[i + 1] - 8, attr = this.oam[i + 3];
      const tile = tall === 16 ? this.oam[i + 2] & 254 : this.oam[i + 2];
      const base = tile * 16 + (attr & 64 ? tall - 1 - y : y) * 2 + (col && attr & 8 ? 0x2000 : 0);
      for (let k = 0; k < 8; k++) {
        const px = x + k;
        if (px < 0 || px > 159) continue;
        const bit = attr & 32 ? k : 7 - k;
        const v = vram[base] >> bit & 1 | (vram[base + 1] >> bit & 1) << 1;
        if (!v) continue;
        const under = solid[px];
        if (under & 3 && (attr & 128 || under & 4) && (!col || lcdc & 1)) continue;
        out[at + px] = col ? this.rgb[32 + (attr & 7) * 4 + v] : shade(attr & 16 ? 0x49 : 0x48, v);
      }
    }
  }

  // ---- sound: two pulses, a wave, noise
  soundWrite(p, v) {
    const io = this.io;
    if (!(io[0x26] & 128) && p !== 0x26) return;
    io[p] = v;
    if (p === 0x26) { if (!(v & 128)) { for (let i = 0x10; i < 0x26; i++) io[i] = 0; this.chan.forEach(c => { c.on = 0; }); } return; }
    if (p > 0x23) return;
    const n = (p - 0x10) / 5 | 0, r = (p - 0x10) % 5, base = 0x10 + n * 5, ch = this.chan[n];
    if (r === 1) ch.len = n === 2 ? 256 - v : 64 - (v & 63);
    if (r === 2 && n !== 2 && !(v & 0xf8) || r === 0 && n === 2 && !(v & 128)) ch.on = 0;
    if (r > 2) ch.freq = io[base + 3] | (io[base + 4] & 7) << 8;
    if (r === 4 && v & 128) {
      ch.on = n === 2 ? io[base] >> 7 : io[base + 2] & 0xf8 ? 1 : 0;
      if (!ch.len) ch.len = n === 2 ? 256 : 64;
      ch.vol = io[base + 2] >> 4;
      ch.env = io[base + 2] & 7;
      ch.sweep = io[base] >> 4 & 7 || 8;
      ch.lfsr = 0x7fff;
      if (n === 2) ch.phase = 0;
    }
  }

  soundTick(t) {
    this.seqT += t;
    if (this.seqT > 8191) {
      this.seqT -= 8192;
      this.seq = this.seq + 1 & 7;
      this.chan.forEach((ch, n) => {
        const base = 0x10 + n * 5, io = this.io;
        if (!(this.seq & 1) && io[base + 4] & 64 && ch.len && !--ch.len) ch.on = 0;
        if (this.seq === 7 && n !== 2 && ch.env && !--ch.env) {
          const e = io[base + 2];
          ch.env = e & 7;
          ch.vol = Math.max(0, Math.min(15, ch.vol + (e & 8 ? 1 : -1)));
        }
        if (n === 0 && (this.seq & 3) === 2 && io[0x10] & 0x70 && ch.on && !--ch.sweep) {
          ch.sweep = io[0x10] >> 4 & 7 || 8;
          const d = ch.freq >> (io[0x10] & 7);
          if (io[0x10] & 7) ch.freq += io[0x10] & 8 ? -d : d;
          if (ch.freq > 2047) { ch.on = 0; ch.freq = 2047; }
        }
      });
    }
    const each = 4194304 / this.rate;
    this.sampleT += t;
    while (this.sampleT >= each) {
      this.sampleT -= each;
      if (this.soundAt < this.sound.length - 1) this.sample(each);
    }
  }

  sample(t) {
    const io = this.io, duty = [0.125, 0.25, 0.5, 0.75];
    let left = 0, right = 0;
    for (let n = 0; n < 4; n++) {
      const ch = this.chan[n], base = 0x10 + n * 5;
      if (!ch.on) continue;
      let v;
      if (n < 2) {
        const step = t / (32 * (2048 - ch.freq)), w = duty[io[base + 1] >> 6];
        ch.phase = (ch.phase + step) % 1;
        // a pulse whose edges are averaged over the sample they fall in
        const q = ch.phase, k = Math.min(1, step);
        let high = q < w ? 1 : 0;
        if (q < k) high = q / k; else if (q >= w && q < w + k) high = 1 - (q - w) / k;
        v = high * ch.vol;
      } else if (n === 2) {
        ch.phase = (ch.phase + t / (64 * (2048 - ch.freq))) % 1;
        const i = ch.phase * 32 | 0, b = io[0x30 + (i >> 1)];
        const loud = io[0x1c] >> 5 & 3;
        v = loud ? (i & 1 ? b & 15 : b >> 4) >> loud - 1 : 0;
      } else {
        const r = io[0x22], period = (r & 7 ? (r & 7) * 16 : 8) << (r >> 4);
        ch.phase += t / period;
        let sum = 0, count = 0;
        while (ch.phase >= 1) {
          ch.phase--;
          const x = (ch.lfsr ^ ch.lfsr >> 1) & 1;
          ch.lfsr = ch.lfsr >> 1 | x << 14;
          if (r & 8) ch.lfsr = ch.lfsr & ~64 | x << 6;
          sum += ~ch.lfsr & 1; count++;
        }
        v = (count ? sum / count : ~ch.lfsr & 1) * ch.vol;
      }
      if (io[0x25] >> 4 + n & 1) left += v;
      if (io[0x25] >> n & 1) right += v;
    }
    left *= (io[0x24] >> 4 & 7) + 1;
    right *= (io[0x24] & 7) + 1;
    // the capacitor on the way out takes away anything constant
    this.dcL += (left - this.dcL) * 0.004;
    this.dcR += (right - this.dcR) * 0.004;
    this.sound[this.soundAt++] = (left - this.dcL) / 480;
    this.sound[this.soundAt++] = (right - this.dcR) / 480;
  }
}
if (typeof module !== "undefined") module.exports = GameBoy;
