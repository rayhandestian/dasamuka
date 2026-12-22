// A PDF reader for one booklet: it knows what the booklet uses, and nothing more.
// leaves = await openLeaves(bytes, portrait); leaves.draw(n, canvas, scale)
"use strict";

// Names come out as "/Name", strings as { text }, references as { ref }.
class Tokens {
  constructor(b, p = 0) { this.b = b; this.p = p; }
  blank() {
    for (; this.p < this.b.length; this.p++) {
      if (this.b[this.p] === 37) while (this.b[this.p] !== 10 && this.b[this.p] !== 13) this.p++;
      else if (this.b[this.p] > 32) break;
    }
  }
  word() {
    let w = "";
    for (; this.p < this.b.length; this.p++) {
      const c = String.fromCharCode(this.b[this.p]);
      if (c <= " " || w && "/<>[]()%".includes(c)) break;
      w += c;
    }
    return w;
  }
  next() {
    this.blank();
    const c = this.b[this.p], two = c === this.b[this.p + 1];
    if (c === undefined) return undefined;
    if (c === 60 && two) {                                  // << dictionary >>
      const d = {};
      for (this.p += 2; ;) {
        this.blank();
        if (this.b[this.p] === 62) { this.p += 2; return d; }
        const k = this.next();
        d[k.slice(1)] = this.next();
      }
    }
    if (c === 91) {                                         // [ array ]
      const a = [];
      for (this.p++; ;) {
        this.blank();
        if (this.b[this.p] === 93) { this.p++; return a; }
        a.push(this.next());
      }
    }
    if (c === 40) {                                         // ( string )
      let t = "";
      for (this.p++; this.b[this.p] !== 41; this.p++) {
        if (this.b[this.p] === 92) this.p++;
        t += String.fromCharCode(this.b[this.p]);
      }
      this.p++;
      return { text: t };
    }
    if (c === 60) {                                         // < hex >
      const h = [];
      for (this.p++; this.b[this.p] !== 62; this.p += 2) h.push(parseInt(String.fromCharCode(this.b[this.p], this.b[this.p + 1]), 16));
      this.p++;
      return Uint8Array.from(h);
    }
    const w = this.word();
    if (w[0] === "/") return w;
    if (isNaN(w)) return { op: w };
    const back = this.p;                                    // 12 0 R
    if (/^\d+$/.test(w)) {
      this.blank();
      if (this.word() === "0") {
        this.blank();
        if (this.word() === "R") return { ref: +w };
      }
      this.p = back;
    }
    return +w;
  }
}

async function openLeaves(bytes, portrait) {
  const tail = new TextDecoder("latin1").decode(bytes.slice(-1024));
  const table = new Tokens(bytes, +tail.slice(tail.lastIndexOf("startxref") + 9).trim().split(/\s/)[0]);
  table.word(); table.next();
  const count = table.next(), objects = [];
  table.blank();
  const first = table.p;
  for (let i = 1; i < count; i++) {
    const t = new Tokens(bytes, parseInt(new TextDecoder().decode(bytes.slice(first + i * 20, first + i * 20 + 10)), 10));
    t.next(); t.next(); t.next();
    const o = objects[i] = { d: t.next() };
    t.blank();
    if (t.word() !== "stream") continue;
    const from = t.p + 1, d = o.d;
    if (d.DecodeParms) o.image = portrait;                  // its first row is not in the booklet
    else o.data = await inflate(bytes.slice(from, from + d.Length), "deflate");
  }
  table.p = first + count * 20;
  table.next();
  const see = (v) => v && v.ref ? objects[v.ref].d : v;
  const trailer = table.next();
  return new Leaves(objects, see(see(see(trailer.Root).Pages)).Kids.map(see), see);
}

const FACES_OF = { "/Times-Roman": "", "/Times-Italic": "italic ", "/Times-Bold": "bold ", "/Courier": "" };

class Leaves {
  constructor(objects, pages, see) { this.objects = objects; this.pages = pages; this.see = see; }

  draw(n, canvas, scale) {
    const page = this.pages[n], [, , w, h] = page.MediaBox;
    canvas.width = Math.round(w * scale);
    canvas.height = Math.round(h * scale);
    const c = canvas.getContext("2d");
    c.setTransform(scale, 0, 0, -scale, 0, h * scale);
    this.said = "";
    this.run(c, this.objects[page.Contents.ref].data, this.see(page.Resources));
  }

  picture(o) {
    if (o.image) return o.image;
    const d = o.d, palette = d.ColorSpace[3], k = document.createElement("canvas");
    k.width = d.Width; k.height = d.Height;
    const c = k.getContext("2d"), im = c.createImageData(k.width, k.height);
    o.data.forEach((v, i) => { for (let j = 0; j < 3; j++) im.data[i * 4 + j] = palette[v * 3 + j]; im.data[i * 4 + 3] = 255; });
    c.putImageData(im, 0, 0);
    return o.image = k;
  }

  lamp(c, sh) {
    const [x0, y0, r0, x1, y1, r1] = sh.Coords, g = c.createRadialGradient(x0, y0, r0, x1, y1, r1);
    const rgb = (v) => `rgb(${v.map((q) => q * 255)})`, [a, b] = sh.Function.Functions;
    g.addColorStop(0, rgb(a.C0)); g.addColorStop(sh.Function.Bounds[0], rgb(a.C1)); g.addColorStop(1, rgb(b.C1));
    c.fillStyle = g;
    c.fillRect(-2000, -2000, 5000, 5000);
  }

  letters(c, font, size, items, res) {
    for (const it of items) {
      if (typeof it === "number") { c.translate(-it / 1000 * size, 0); continue; }
      if (font.Subtype !== "/Type3") {
        c.save();
        c.scale(size / 100, -size / 100);
        c.font = FACES_OF[font.BaseFont] + "100px " + (font.BaseFont === "/Courier" ? '"Courier New",Courier,monospace' : '"Times New Roman",Times,serif');
        c.fillText(new TextDecoder("windows-1252").decode(Uint8Array.from(it.text, (q) => q.charCodeAt())), 0, 0);
        c.restore();
        continue;
      }
      for (const ch of it.text) {
        const proc = font.CharProcs[ch], k = font.FontMatrix[0] * size;
        if (proc) {
          c.save(); c.scale(k, k);
          this.run(c, this.objects[proc.ref].data, res);
          c.restore();
        }
        c.translate(font.Widths[ch.charCodeAt() - font.FirstChar] * k, 0);
      }
    }
  }

  run(c, data, res) {
    const t = new Tokens(data), rgb = ([r, g, b]) => `rgb(${r * 255},${g * 255},${b * 255})`, see = this.see;
    let a = [], font, size;
    c.beginPath();
    for (let v; (v = t.next()) !== undefined;) {
      if (!v.op) { a.push(v); continue; }
      switch (v.op) {
        case "q": c.save(); break;
        case "Q": c.restore(); break;
        case "cm": c.transform(...a); break;
        case "J": c.lineCap = ["butt", "round", "square"][a[0]]; break;
        case "j": c.lineJoin = ["miter", "round", "bevel"][a[0]]; break;
        case "w": c.lineWidth = a[0]; break;
        case "rg": c.fillStyle = rgb(a); break;
        case "RG": c.strokeStyle = rgb(a); break;
        case "m": c.moveTo(...a); break;
        case "l": c.lineTo(...a); break;
        case "c": c.bezierCurveTo(...a); break;
        case "re": c.rect(...a); break;
        case "f": c.fill(); c.beginPath(); break;
        case "S": c.stroke(); c.beginPath(); break;
        case "sh": this.lamp(c, see(see(res.Shading)[a[0].slice(1)])); break;
        case "Do": {
          const ref = res.XObject[a[0].slice(1)], o = this.objects[ref.ref];
          c.save();
          if (o.d.Subtype === "/Form") this.run(c, o.data, res);
          else {
            const im = this.picture(o), w = o.d.Width, h = o.d.Height;
            c.transform(1 / w, 0, 0, -1 / h, 0, 1);
            c.drawImage(im, 0, (im.naturalHeight || h) - h, w, h, 0, 0, w, h);
          }
          c.restore();
          c.beginPath();
          break;
        }
        case "Tf": font = see(res.Font[a[0].slice(1)]); size = a[1]; break;
        case "Tm": this.at = a; break;
        case "Tj": case "TJ":
          this.said += (v.op === "TJ" ? a[0] : a).map((q) => q.text || "").join("") + " ";
          c.save();
          c.transform(...this.at);
          this.letters(c, font, size, v.op === "TJ" ? a[0] : a, res);
          c.restore();
          c.beginPath();
      }
      a = [];
    }
  }
}
