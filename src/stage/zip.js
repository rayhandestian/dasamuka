// What is in a file, according to the directory at its end. The page begins
// with this, and gets the rest of its scripts out of the archive with it.
"use strict";

const bytes = dasa;                       // this very file
const latin = new TextDecoder("windows-1252");

async function inflate(data, format = "deflate-raw") {
  const s = new Blob([data]).stream().pipeThrough(new DecompressionStream(format));
  return new Uint8Array(await new Response(s).arrayBuffer());
}

const u16 = (b, p) => b[p] | b[p + 1] << 8, u32 = (b, p) => (u16(b, p) | u16(b, p + 2) << 16) >>> 0;
function directory(b) {
  const u64 = (p) => u32(b, p) + u32(b, p + 4) * 2 ** 32, out = new Map();
  for (let end = b.length - 22; end >= Math.max(0, b.length - 66000); end--) {
    if (u32(b, end) !== 0x06054b50) continue;
    let e = end, size = u32(b, e + 12), at = u32(b, e + 16);
    if (e >= 76 && u32(b, e - 76) === 0x06064b50) { e -= 76; size = u64(e + 40); at = u64(e + 48); }   // the same, with room for bigger numbers
    let p = e - size;
    if (p < 0 || u32(b, p) !== 0x02014b50) p = at;      // the size is wrong, and unzip does not mind
    if (p >= e || u32(b, p) !== 0x02014b50) continue;
    // is the first file where it says? (of very big archives the middle is not here)
    const shift = p - at, first = u32(b, p + 42);
    if (first !== 0xffffffff && b.length < 0x1800000 && u32(b, Math.max(0, first + shift)) !== 0x04034b50) continue;
    while (p < e && u32(b, p) === 0x02014b50) {
      const n = u16(b, p + 28);
      out.set(latin.decode(b.slice(p + 46, p + 46 + n)), { method: u16(b, p + 10), packed: u32(b, p + 20), size: u32(b, p + 24), at: u32(b, p + 42) + shift });
      p += 46 + n + u16(b, p + 30) + u16(b, p + 32);
    }
    out.shift = shift;
    return out;
  }
  return u32(b, 0) === 0x06054b50 ? out : null;
}
const files = directory(bytes);
async function file(name) {
  const f = files.get(name), from = f.at + 30 + u16(bytes, f.at + 26) + u16(bytes, f.at + 28);
  const data = bytes.slice(from, from + f.packed);
  return f.method ? inflate(data) : data;
}
const words = async (name) => new TextDecoder().decode(await file(name));

(async () => {
  for (const name of ["leaf", "gb", "pc", "page"]) {
    const script = document.createElement("script");
    script.textContent = await words(`stage/${name}.js`);
    document.body.append(script);
  }
})();
