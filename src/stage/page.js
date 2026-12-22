// The stage. Everything it shows, it reads out of `dasa`, which is the file
// that this page came from.
"use strict";

const $ = (s, at = document) => at.querySelector(s);
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

function make(tag, props = {}, ...inside) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k in e ? e[k] = v : e.setAttribute(k, v);
  e.append(...inside);
  return e;
}

// ---- capitals cut from leather
function cut(text) {
  let x = 0, d = "";
  [...text].forEach((ch, i) => {
    if (ch === " ") { x += CAPS.space; return; }
    x += CAPS.kern[text.slice(i - 1, i + 1)] || 0;
    const [w, path] = CAPS[ch];
    d += `<path transform="translate(${x} 0)" d="${path}"/>`;
    x += w + CAPS.gap;
  });
  return `<svg viewBox="0 -14 ${x - CAPS.gap} 128" role="img" aria-label="${text[0] + text.slice(1).toLowerCase()}">${d}</svg>`;
}
for (const h of document.querySelectorAll("[data-cut]")) h.innerHTML = cut(h.dataset.cut);

// Read from the disc, the first part of the file is missing here, but the
// picture has another beginning and so has the rest.
const blobs = {};
function link(type) {
  return blobs[type] ||= URL.createObjectURL(new Blob([bytes.part ? bytes.slice(MAP.picture) : bytes], { type }));
}

let MAP;
const EXT = "png html gb pdf epub iso sh jar zip py".split(" ");
const heads = $("#heads"), cloth = $("#cloth"), screen_ = $("#screen");
let now = -1, leave = null, turn = 0;

const picture = (data, props) => {
  const im = make("img", props);
  im.src = URL.createObjectURL(new Blob([data]));
  im.onload = () => URL.revokeObjectURL(im.src);
  return im;
};
const portrait = () => link.portrait ||= new Promise((done) => {
  const im = new Image();
  im.onload = () => done(im);
  im.src = link("image/png");
});

// ---- the ten
const FACES = [
  ["PORTRAIT", `<p>Dasamuka: <i>dasa</i>, ten; <i>muka</i>, face. He is the king of Alengka in wayang kulit, the shadow plays of Java, and at rest he shows only one of them.</p>
    <p>A picture viewer reads the size, and then meets a chunk called daSa, which it has never heard of. The rule for such chunks is to skip them. This one is more than half of the file, and everything else is in it.</p>`,
  "Open it."],
  ["STAGE", `<p>This page. A browser goes through the noise at the top until it finds something it knows, and that is a script of some fourteen hundred letters, which unpacks the rest.</p>
    <p>On the screen is the file as it lies on your disk. Every dot is one byte, a thousand and twenty-four to a row. Point at one, and the heads that read it look up.</p>`,
  "Open it in a browser. It works from a disk as well as from a server."],
  ["GAME", `<p>You are Hanoman, the white monkey. Hit a face when its eyes are open, and catch the head before it lands: whatever of him touches the earth, lives.</p>
    <p>This is a Game Boy, running the first 32,768 bytes of the file. The part of a disc that a disc reader never looks at is also 32,768 bytes, which is how they came to live together.</p>`,
  "Give it to anything that plays Game Boy games."],
  ["BOOKLET", `<p>Eight pages to keep beside the lamp: the story, how to play, what he throws, and how to read the letters.</p>
    <p>The cover is not a copy of the portrait. The last dots of the portrait's first row spell the beginning of a picture, in the language of PDF, and both go on from there with the same bytes.</p>`,
  "Open it in a PDF reader."],
  ["TALE", `<p>There is a mountain on Java with a row of hot springs that never stop muttering. Somebody has had the time to learn what they say. In English and in Indonesian.</p>`,
  "Put it on an e-reader."],
  ["SHADOW", `<p>What a PC does when it starts from the disc. It is running here, in a very small PC made for the purpose: the program is the one on the disc, and it never touches a dot again once the picture is up. Everything that moves is a colour that changes.</p>
    <p>Opened as a disc, he shows nine faces at once, as nine ordinary files. The tenth is in your hand.</p>`,
  "Mount it, or start a virtual machine from it, or burn it."],
  ["HERALD", `<p>What a terminal shows. The picture before it is all noise to a shell, which complains about it, line after line, until it comes to one that makes sense.</p>`,
  "<code>sh dasamuka.sh</code>"],
  ["ENVOY", `<p>As a program it opens a window. In the plugins folder of a Minecraft server it is a plugin: type <code>/dasamuka</code>, and he sends you this map with his face on it.</p>`,
  "<code>java -jar dasamuka.jar</code>"],
  ["WORKSHOP", `<p>Everything that went into the file is still in it. The source is here, and so are the things made from it: the page, the tale, the plugin.</p>
    <p>There is nobody else's code in it. The assemblers for three processors are here, and the compressor, and the program that draws.</p>`,
  "Unzip it."],
  ["PUPPETEER", `<p>Python runs an archive if there is a program in it with the right name. This one takes the source out of the file it is in, makes the whole file again from nothing but that, and compares the two.</p>
    <p>It needs no packages, no network, and a quarter of a minute. The number on the screen is that of the file this page came from. It should say the same one.</p>`,
  "<code>python3 dasamuka.py</code>"],
];

// Each gets a function that says whether it is still wanted. Whoever has waited
// for something has to ask before touching the stage.
const SHOW = [
  async (wanted) => {
    const im = (await portrait()).cloneNode();
    im.className = "whole";
    im.alt = "A mountain of cut leather with ten red faces in it, between giants and monkeys, in front of a lamp";
    if (wanted()) cloth.append(im);
  },
  showMap, showGame, showLeaves, showTale, showDisc, showHerald,
  async (wanted) => {
    const data = await file("duta/map.png");
    if (wanted()) cloth.append(make("div", { className: "jar" }, picture(data, { className: "dots", alt: "A red face with fangs, 128 by 128 dots, for a map" })));
  },
  showZip, showPython,
];

// ---- every byte a dot
const COLOURS = { png: "#f0a03c", html: "#fff0c4", gb: "#dd3b2a", pdf: "#a5b84f", iso: "#46a59c", sh: "#d86fa4", zip: "#6f8be0", "": "#33241c" };
const colourOf = ([, , , who]) => COLOURS[who.split(" ")[0]];

function showMap() {
  const size = 1024, dots = make("canvas", { width: size, height: size, className: "dots" }), veil = make("canvas", { width: size, height: size, className: "dots" });
  const c = dots.getContext("2d"), im = c.createImageData(size, size), px = new Uint32Array(im.data.buffer);
  for (const r of MAP.regions) {
    const [red, green, blue] = colourOf(r).match(/\w\w/g).map((h) => parseInt(h, 16));
    const shade = Uint32Array.from({ length: 256 }, (_, v) => { const k = v ? .28 + .72 * v / 255 : .1; return 0xff000000 | blue * k << 16 | green * k << 8 | red * k; });
    for (let i = r[0]; i < r[1]; i++) px[i] = shade[bytes[i]];
  }
  c.putImageData(im, 0, 0);
  const list = make("ol"), hex = make("pre", { ariaHidden: "true" }), field = make("div", {}, dots, veil), v = veil.getContext("2d");
  MAP.regions.forEach((r, i) => {
    const li = make("li", { onmouseenter: () => point(i), onclick: () => point(i) }, r[2], make("b", {}, (r[1] - r[0]).toLocaleString("en")));
    li.style.setProperty("--c", colourOf(r));
    list.append(li);
  });
  function look(at) {
    hex.textContent = Array.from({ length: 6 }, (_, k) => {
      const from = (at & ~7) + k * 8, row = [...bytes.slice(from, from + 8)];
      return from.toString(16).padStart(6, "0") + "  " + row.map((q) => q.toString(16).padStart(2, "0")).join(" ").padEnd(25) +
        row.map((q) => q > 31 && q < 127 ? String.fromCharCode(q) : ".").join("");
    }).join("\n");
  }
  function point(i, at) {
    const r = MAP.regions[i];
    [...list.children].forEach((li, k) => li.classList.toggle("on", k === i));
    v.clearRect(0, 0, size, size);
    v.fillStyle = "#12050299";
    v.fillRect(0, 0, size, size);
    // cut the region out of the veil: a part of a row, whole rows, a part of a row
    const y0 = r[0] >> 10, y1 = r[1] >> 10;
    for (let y = y0; y <= y1; y++) {
      const a = y === y0 ? r[0] & 1023 : 0, b = y === y1 ? r[1] & 1023 : 1024;
      v.clearRect(a, y, b - a, 1);
    }
    lit(r[3].split(" "));
    at ??= r[0];
    look(at);
    if (at === r[0]) list.children[i].scrollIntoView({ block: "nearest" });
  }
  field.onpointermove = field.onpointerdown = (e) => {
    const b = field.getBoundingClientRect(), x = (e.clientX - b.x) / b.width * size | 0, y = (e.clientY - b.y) / b.height * size | 0;
    const at = Math.max(0, Math.min(bytes.length - 1, y * size + x)), i = MAP.regions.findIndex((r) => at < r[1]);
    point(i, at);
    list.children[i].scrollIntoView({ block: "nearest" });
  };
  field.setAttribute("aria-label", "A map of the file, one dot for each of its bytes");
  cloth.append(make("div", { className: "map" }, field, make("aside", {}, list, hex)));
  look(0);
  screen_.classList.add("map-on");
}

function lit(names) {
  [...heads.children].forEach((t, i) => t.classList.toggle("lit", names.includes(EXT[i])));
}

// ---- the game
const KEYS = { ArrowRight: 1, ArrowLeft: 2, ArrowUp: 4, ArrowDown: 8, KeyX: 16, KeyA: 16, Space: 16, KeyZ: 32, KeyB: 32, Backspace: 32, ShiftRight: 64, Enter: 128 };
let boy, scene = 0;                       // the game goes on where it was left

// In the last scene the ten heads of the page play along. The game says how far it is.
function finale(n) {
  scene = n;
  heads.classList.toggle("asking", n > 0);
  lit(n < 1 || n > 13 ? [] : n < 3 ? EXT : n < 13 ? EXT.slice(n - 2) : [EXT[4]]);
  document.body.classList.toggle("quake", n === 2);
}

function showGame() {
  boy ||= new GameBoy(bytes.slice(0, 32768));
  const canvas = make("canvas", { width: 160, height: 144, className: "dots", tabIndex: 0 }), c = canvas.getContext("2d");
  const im = c.createImageData(160, 144), sound = make("button", { type: "button" }, "Sound");
  sound.setAttribute("aria-pressed", "false");
  canvas.setAttribute("aria-label", "The game");
  const left = make("p"), right = make("p");
  left.innerHTML = "Walk \u2190 \u2192<br>Leap X or A<br>Start Enter<br>Back Z or B";
  cloth.append(make("div", { className: "game" }, left, canvas, right));
  let audio, node, queue = [], waiting = 0, alive = true, last = 0, owed = 0;

  async function noise() {
    if (audio) { audio.close(); audio = null; queue = []; waiting = 0; }
    else {
      audio = new AudioContext();
      boy.rate = audio.sampleRate;
      node = audio.createScriptProcessor(1024, 0, 2);
      node.onaudioprocess = (e) => {
        const l = e.outputBuffer.getChannelData(0), r = e.outputBuffer.getChannelData(1);
        let i = 0;
        while (i < l.length && queue.length) {
          const q = queue[0];
          for (; i < l.length && q.at < q.length; i++, waiting--) { l[i] = q[q.at++] * 2; r[i] = q[q.at++] * 2; }
          if (q.at >= q.length) queue.shift();
        }
        l.fill(0, i); r.fill(0, i);
      };
      node.connect(audio.destination);
    }
    sound.setAttribute("aria-pressed", String(!!audio));
    canvas.focus();
  }
  sound.onclick = noise;

  function step(t) {
    if (!alive) return;
    requestAnimationFrame(step);
    owed = Math.min(owed + (t - last) * .0597275, 4);
    last = t;
    for (; owed >= 1; owed--) {
      boy.frame();
      if (audio && waiting < 8192) {
        const q = boy.sound.slice(0, boy.soundAt);
        q.at = 0; queue.push(q); waiting += q.length / 2;
      }
      boy.soundAt = 0;
    }
    const n = boy.read(0xc7ff);
    if (n !== scene) finale(n);
    new Uint32Array(im.data.buffer).set(boy.pixels);
    c.putImageData(im, 0, 0);
  }
  requestAnimationFrame((t) => { last = t; step(t); });

  const held = {};
  function key(e) {
    const k = KEYS[e.code];
    if (!k || e.ctrlKey || e.metaKey || e.altKey || e.target.closest("button,input,a")) return;
    e.preventDefault();
    if (e.type === "keydown") boy.keys |= k; else boy.keys &= ~k;
  }
  const rest = () => { boy.keys = 0; };
  addEventListener("keydown", key); addEventListener("keyup", key); addEventListener("blur", rest);
  // fingers
  const pad = $("#pad"), coarse = matchMedia("(pointer: coarse)").matches;
  pad.hidden = !coarse;
  if (coarse) { sound.className = "small"; $("span", pad).append(sound); } else right.append(sound);
  screen_.classList.add("game-on");
  pad.onpointerdown = pad.onpointermove = pad.onpointerup = pad.onpointercancel = (e) => {
    e.preventDefault();
    held[e.pointerId] = e.type === "pointerup" || e.type === "pointercancel" ? 0
      : e.buttons ? +(document.elementFromPoint(e.clientX, e.clientY)?.closest("#pad button")?.dataset.key || 0) : 0;
    if (e.type === "pointerdown") e.target.releasePointerCapture?.(e.pointerId);
    boy.keys = Object.values(held).reduce((a, b) => a | b, 0);
    for (const b of pad.querySelectorAll("[data-key]")) b.classList.toggle("down", (boy.keys & b.dataset.key) !== 0);
  };
  canvas.onclick = () => { canvas.focus(); boy.keys |= 128; setTimeout(() => boy.keys &= ~128, 60); };
  canvas.focus({ preventScroll: true });
  return () => {
    alive = false; pad.hidden = true; sound.remove(); audio?.close(); boy.keys = 0;
    finale(0);
    removeEventListener("keydown", key); removeEventListener("keyup", key); removeEventListener("blur", rest);
  };
}

// ---- the booklet, two pages at a time
async function showLeaves(wanted) {
  const leaves = await openLeaves(bytes.slice(...MAP.booklet), await portrait());
  if (!wanted()) return;
  const box = make("div", { className: "leaves" }), narrow = innerWidth <= 820;
  const where = make("span", { role: "status" });
  let at = 0;
  const spreads = narrow ? leaves.pages.map((_, i) => [i]) : [[0], [1, 2], [3, 4], [5, 6], [7]];
  const draw = () => {
    const scale = Math.min(3, Math.max(1, devicePixelRatio) * box.clientHeight / 595);
    box.replaceChildren(...spreads[at].map((n) => {
      const k = make("canvas");
      leaves.draw(n, k, scale);
      k.append(make("p", {}, `Page ${n + 1}. ${leaves.said}`));     // for those who listen
      return k;
    }));
    back.disabled = !at; on.disabled = at === spreads.length - 1;
  };
  const go = (d) => { at = Math.max(0, Math.min(spreads.length - 1, at + d)); draw(); };
  const back = make("button", { type: "button", onclick: () => go(-1) }, "Back"), on = make("button", { type: "button", onclick: () => go(1) }, "Turn the page");
  screen_.classList.add("tall");
  box.onclick = (e) => go(e.clientX < box.getBoundingClientRect().x + box.clientWidth / 2 ? -1 : 1);
  const key = (e) => { if (e.key === "ArrowRight" && !e.target.closest("[role=tab]")) go(1); if (e.key === "ArrowLeft" && !e.target.closest("[role=tab]")) go(-1); };
  addEventListener("keydown", key); addEventListener("resize", draw);
  cloth.append(box, make("div", { className: "corner" }, back, on));
  draw();
  return () => { removeEventListener("keydown", key); removeEventListener("resize", draw); };
}

// ---- the tale
async function showTale(wanted) {
  const box = make("div", { className: "tale", tabIndex: 0 }), text = make("div");
  const cover = picture(await file("tale/cover.png"), { alt: "The cover of the book: the mountain, and a letter on its door" });
  if (!wanted()) return;
  const tongues = [["en", "English"], ["id", "Bahasa Indonesia"]];
  const buttons = tongues.map(([code, name]) => make("button", { type: "button", onclick: () => tell(code) }, name));
  async function tell(code) {
    const page = new DOMParser().parseFromString(await words(`tale/${code}.xhtml`), "application/xhtml+xml");
    text.lang = code;
    text.replaceChildren(...[...page.body.childNodes].map((n) => document.importNode(n, true)));
    buttons.forEach((b, i) => b.setAttribute("aria-pressed", String(tongues[i][0] === code)));
  }
  screen_.classList.add("tall");
  box.append(make("p", { className: "tongues" }, ...buttons), cover, text);
  cloth.append(box);
  await tell(/^id\b/.test(navigator.language) ? "id" : "en");
}

// ---- the disc
function showDisc() {
  const pc = new PC(bytes.slice(...MAP.boot)), canvas = make("canvas", { width: 320, height: 200, className: "whole dots", role: "img" });
  canvas.setAttribute("aria-label", "The mountain in 256 colours, its ten faces opening their eyes one after another");
  const c = canvas.getContext("2d"), im = c.createImageData(320, 200), px = new Uint32Array(im.data.buffer);
  const tick = () => { pc.run(); pc.paint(px); c.putImageData(im, 0, 0); };
  const timer = setInterval(tick, 1000 / 18.2), wake = () => pc.keys.push(0x1c0d);
  canvas.onclick = wake;
  cloth.append(canvas);
  tick();
  return () => clearInterval(timer);
}

// ---- a terminal
function showHerald() {
  const wide = 82, tall = 26, u = 12, h = 24, canvas = make("canvas", { width: wide * u, height: tall * h, className: "whole", role: "img" });
  canvas.setAttribute("aria-label", "A terminal with a red face in it, and the names of the other nine");
  canvas.style.objectFit = "contain";
  cloth.style.background = "#120804";
  const c = canvas.getContext("2d"), text = new TextDecoder().decode(bytes.slice(...MAP.herald));
  const steps = [0, 95, 135, 175, 215, 255], blocks = " \u2598\u259d\u2580\u2596\u258c\u259e\u259b\u2597\u259a\u2590\u259c\u2584\u2599\u259f\u2588";
  const colour = (n) => n < 232 ? (n -= 16, `rgb(${steps[n / 36 | 0]},${steps[(n / 6 | 0) % 6]},${steps[n % 6]})`) : `rgb(${8 + 10 * (n - 232)},${8 + 10 * (n - 232)},${8 + 10 * (n - 232)})`;
  const face = '17px "Cascadia Mono",Consolas,Menlo,"DejaVu Sans Mono",monospace';
  let x = 0, y = 0, fg = "#e8d9b8", bg = null, bold = false;
  c.fillStyle = "#120804"; c.fillRect(0, 0, canvas.width, canvas.height);
  function put(ch) {
    const X = (x + 1) * u, Y = y * h, k = blocks.indexOf(ch);
    if (bg) { c.fillStyle = bg; c.fillRect(X, Y, u, h); }
    c.fillStyle = fg;
    if (k > 0) for (let q = 0; q < 4; q++) { if (k >> q & 1) c.fillRect(X + (q & 1) * u / 2, Y + (q >> 1) * h / 2, u / 2, h / 2); }
    else if (k < 0) { c.font = (bold ? "bold " : "") + face; c.fillText(ch, X, Y + 18); }
    x++;
  }
  const say = (s) => { for (const m of s.matchAll(/\x1b\[([\d;]*)([A-Za-z])|([^\x1b])/g)) {
    if (m[3] === "\n") { x = 0; y++; }
    else if (m[3]) put(m[3]);
    else if (m[2] === "m") {
      const p = m[1].split(";").map(Number);
      for (let i = 0; i < p.length; i++) {
        if (p[i] === 0) { fg = "#e8d9b8"; bg = null; bold = false; }
        else if (p[i] === 1) bold = true;
        else if (p[i] === 38) { fg = colour(p[i + 2]); i += 2; }
        else if (p[i] === 48) { bg = colour(p[i + 2]); i += 2; }
      }
    }
  } };
  say(text.slice(text.indexOf("exit") + 5));
  say("\n$ \u2588");
  cloth.append(canvas);
}

// ---- the workshop
function showZip() {
  const list = make("ul"), box = make("div", { className: "zip" }, list, make("pre"));
  let turn = 0;
  async function open(name, li) {
    const mine = ++turn, data = await file(name);
    if (mine !== turn) return;
    [...list.children].forEach((q) => { q.classList.toggle("on", q === li); q.setAttribute("aria-selected", String(q === li)); q.tabIndex = q === li ? 0 : -1; });
    let view;
    if (/\.png$/.test(name)) view = make("div", {}, picture(data, { alt: name }));
    else if (/\.(class|gb)$/.test(name)) view = make("pre", {}, Array.from({ length: Math.ceil(data.length / 16) }, (_, k) => {
      const row = [...data.slice(k * 16, k * 16 + 16)];
      return row.map((q) => q.toString(16).padStart(2, "0")).join(" ").padEnd(49) + row.map((q) => q > 31 && q < 127 ? String.fromCharCode(q) : ".").join("");
    }).join("\n"));
    else view = make("pre", { tabIndex: 0 }, new TextDecoder().decode(data));
    box.lastChild.replaceWith(view);
  }
  // one stop for the Tab key; the arrows go up and down
  list.setAttribute("role", "listbox");
  list.setAttribute("aria-label", "The files in the archive");
  list.onkeydown = (e) => {
    const all = [...list.children], to = all[all.indexOf(document.activeElement) + ({ ArrowDown: 1, ArrowUp: -1 }[e.key] || 0)];
    if (!/^Arrow(Up|Down)$/.test(e.key) || !to) return;
    e.preventDefault(); e.stopPropagation();
    to.focus(); to.click();
  };
  for (const [name, f] of files) {
    const li = make("li", { role: "option", onclick: () => open(name, li) }, name, make("b", {}, f.size.toLocaleString("en")));
    list.append(li);
    if (name === "README.txt") open(name, li);
  }
  screen_.classList.add("tall");
  cloth.append(box);
}

// ---- the puppeteer
async function showPython(wanted) {
  let sum = "(this browser will not say)";
  try { sum = [...new Uint8Array(await crypto.subtle.digest("SHA-256", bytes))].map((v) => v.toString(16).padStart(2, "0")).join(""); } catch (e) { /* not here */ }
  if (bytes.part) sum = "(not on the disc: only a part of the file is in reach)";
  const box = make("pre", { className: "typed" });
  box.innerHTML = `<b>$ python3 dasamuka.py</b>\n${(await words("transcript.txt")).replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace("@SUM@", `<b>${sum}</b>`)}`;
  if (!wanted()) return;
  screen_.classList.add("tall");
  cloth.append(box);
}

// ---- how many faces has any other file?
// The same rules as in ask.py, which explains them.
const SIGNS = [
  [0, "GIF8", "gif", "a GIF picture"], [0, "\xff\xd8\xff", "jpg", "a JPEG picture"], [8, "WEBP", "webp", "a WebP picture"],
  [0, "BM", "bmp", "a bitmap"], [0, "II*\0", "tif", "a TIFF picture"], [128, "DICM", "dcm", "a picture from a hospital"],
  [0, "MZ", "exe", "a Windows program"], [0, "L\0\0\0\x01\x14\x02\0", "lnk", "a Windows shortcut"],
  [0, "ITSF", "chm", "a Windows help file"], [0, "\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "ole", "an old Office document, or an installer"],
  [0, "{\\rt", "rtf", "an RTF document"], [0, "\x7fELF", "elf", "a Linux program"], [0, "\xcf\xfa\xed\xfe", "macho", "a Mac program"],
  [0, "\xca\xfe\xba\xbe", "class", "a Java class, or a Mac program"], [0, "\0asm", "wasm", "a WebAssembly module"],
  [0, "\x1f\x8b", "gz", "a gzip archive"], [0, "BZh", "bz2", "a bzip2 archive"], [0, "\xfd7zXZ", "xz", "an xz archive"],
  [0, "7z\xbc\xaf", "7z", "a 7-Zip archive"], [0, "MSCF", "cab", "a cabinet"], [257, "ustar", "tar", "a tar archive"],
  [0, "ID3", "mp3", "an MP3 song"], [0, "OggS", "ogg", "an Ogg file"], [0, "fLaC", "flac", "a FLAC song"],
  [4, "ftyp", "mp4", "a video, or a photo from a phone"], [0, "SQLite format 3", "db", "a database"],
  [0, "\0\x01\0\0", "ttf", "a font"], [0, "OTTO", "otf", "a font"], [0, "wOF2", "woff2", "a web font"], [0, "wOFF", "woff", "a web font"],
  [0, "MM\0*", "tif", "a TIFF picture"], [0, "\0\0\x01\0", "ico", "an icon"], [0, "8BPS", "psd", "a Photoshop picture"],
  [4, "jP  ", "jp2", "a JPEG 2000 picture"], [8, "WAVE", "wav", "a sound"], [8, "AVI ", "avi", "a video"], [0, "\x1aE\xdf\xa3", "mkv", "a video"],
  [0, "FLV\x01", "flv", "a video"], [0, "dex\n0", "dex", "an Android program"]];
const ARCHIVES = ["epub", "jar", "zip", "py"], WORDS = ["html", "sh", "php", "phar", "hta", "mht"], PROGRAMS = ["exe", "elf", "macho", "class", "wasm"];
const PICTURES = ["gif", "jpg", "webp", "bmp", "tif", "ico", "psd", "jp2", "wav", "avi", "mkv", "flv", "mp3", "ogg", "flac"], TAGS = ["!doctype html", "html", "head", "body", "script", "title", "meta", "plaintext", "svg", "iframe", "img"];
const isText = (b) => !/[\0-\x08\x0e-\x1a\x1c-\x1f]/.test(latin.decode(b.subarray(0, 8192)));

function facesOf(b) {
  const n = b.length, out = [];
  const has = (p, s) => { for (let i = 0; i < s.length; i++) if (b[p + i] !== s.charCodeAt(i)) return false; return true; };
  const find = (s, from, to) => latin.decode(b.subarray(Math.max(0, from), Math.max(0, to))).search(s) >= 0;
  // s, given in small letters, anywhere at all, in letters of any size, if what follows suits as well
  const seek = (s, then, far = 1) => [...new Set(s[0] + s[0].toUpperCase())].some((c) => {
    for (let p = b.indexOf(c.charCodeAt()); p >= 0; p = b.indexOf(c.charCodeAt(), p + 1)) {
      let i = 1;
      while (i < s.length && (b[p + i] | (b[p + i] > 64 && b[p + i] < 91 ? 32 : 0)) === s.charCodeAt(i)) i++;
      if (i === s.length && (!then || then.test(latin.decode(b.subarray(p + i, p + i + far))))) return true;
    }
    return false;
  });
  const add = (name, what) => out.push([name, what]), have = (...names) => out.some((q) => names.includes(q[0]));
  const signs = SIGNS.filter(([p, s]) => has(p, s) && !(/^[A-Z]{2}$/.test(s) && isText(b))).map((q) => q.slice(2)), is = (...names) => signs.some((q) => names.includes(q[0])), program = is(...PROGRAMS);
  if (has(0, "\x89PNG\r\n\x1a\n")) add("png", "a PNG picture");
  const page = !is("ole", "rtf") && (find(/<(!doctype html|html|head|body|script|title|meta|plaintext|svg|iframe|img)[\t\n\f\r />]/i, 0, 8192)
      || find(/^[\t\n\f\r ]*</, 0, 64) && find(/<\/?[a-z]+[ >]/i, 0, 512));
  // a browser finds a tag wherever it is. In a picture there is no other reason for one, nor at the very end of a program
  if (page || (have("png") || is(...PICTURES)) && TAGS.some((q) => seek("<" + q, /[\t\n\f\r />]/)) || program && find(/<\/(html|body|script)>[\t\n\r ]*$/i, n - 64, n)) add("html", "a web page");
  if (n >= 32768) {
    let x = 0;
    for (let i = 0x134; i < 0x14d; i++) x = x - b[i] - 1 & 255;
    // one sum is right once in 256 times, so the rest has to make sense as well
    if (x === b[0x14d] && (b[0x100] === 0xc3 || b[0x101] === 0xc3) && b[0x148] < 9 && n >= 32768 << b[0x148] && b[0x149] < 6 && b[0x14a] < 2) add("gb", "a Game Boy cartridge");
  }
  if (find(/%PDF-/, 0, 1024)) add("pdf", find(/startxref/, n - 2048, n) ? "a PDF document" : "a PDF document, though its end is missing");
  let zip = directory(b);
  if (is("ole") && zip?.has("[Content_Types].xml") && !zip.has("META-INF/MANIFEST.MF")) zip = null;   // Office keeps its colours in a small archive inside the old formats
  const names = zip && [...zip.keys()];
  if (zip?.has("META-INF/container.xml")) add("epub", "an e-book");
  if (has(0x8001, "CD001")) add("iso", has(0x8801, "CD001\x01EL TORITO ") ? "a disc that starts a computer" : "a disc");
  if (has(0, "#!")) add("sh", "a script for " + /^[\t\x20-\x7e]*/.exec(latin.decode(b.slice(2, 80)))[0].trim());
  else if (find(/\n[\x20-\x7e\t]*\bexit\b[\x20-\x7e\t]*\n/, 0, 1024)) add("sh", "a shell script, if one insists");
  if (zip?.has("META-INF/MANIFEST.MF")) add("jar", zip.has("plugin.yml") || zip.has("paper-plugin.yml") ? "a Java program, and a Minecraft plugin" : zip.has("AndroidManifest.xml") ? "an Android app" : "a Java program");
  if (zip) add("zip", zip.has("[Content_Types].xml") ? names.some((q) => q.startsWith("word/")) ? "a Word document, which is an archive" : names.some((q) => q.startsWith("xl/")) ? "an Excel workbook, which is an archive" : "an Office document, which is an archive" : `an archive of ${names.length} file${names.length === 1 ? "" : "s"}`);
  if (zip?.has("__main__.py")) add("py", "a Python program");
  if (zip?.shift > 0 && has(0, "PK\x03\x04")) add("zip2", "another archive in front of that one, which some programs show instead");
  // and some that this file does not have
  out.push(...signs);
  if (!have("tar") && n >= 512) {         // the header of a tar archive adds up, even where it is too old to say "ustar"
    let sum = 256;
    for (let i = 0; i < 512; i++) if (i < 148 || i > 155) sum += b[i];
    if (sum === parseInt((/^[ \0]{0,4}([0-7]{3,6})[ \0]/.exec(latin.decode(b.subarray(148, 156))) || [])[1], 8)) add("tar", "a tar archive");
  }
  if (!have("mp4") && find(/^[\0-\x1f]...(free|skip|wide|mdat|moov)/s, 0, 8)) add("mp4", "a video");
  if (find(/Rar!\x1a\x07(\0..s|\x01\0.....[\x01\x04])/s, 0, 1 << 23)) add("rar", "a RAR archive");
  if (!have("exe", "elf", "macho", "ole")) {
    const packed = [...latin.decode(b.subarray(0, 1 << 23)).matchAll(/7z\xbc\xaf'\x1c\0[\0-\x09].{9}\0{3}.{4}\0{4}|MSCF\0{4}.{4}\0{4}.{4}\0{4}\x03\x01/gs)].map((q) => q[0][0]);
    if (packed.includes("7") && !have("7z")) add("7z", "a 7-Zip archive");
    if (packed.includes("M") && !have("cab")) add("cab", "a cabinet");
  }
  if (!program && (seek("<?php", /[\t\n\r ]/) || seek("<?=", /^[\t\n\r @(!]{0,9}(\$[a-z_]|`|[a-z_\\]{2,30}[ (\['"$:])[\t\n\r -;=-~]{1,400}?(\?>|$)/i, 444))) add("php", "a PHP script, on a server that runs them");
  if (!program && seek("__halt_compiler();")) add("phar", "a PHP archive");
  if (seek("<hta:application") || seek("<script", /[\t\n\f\r />]/) && seek("</script") && (program ? seek("vbscript") || seek("wscript.shell") : !page)) add("hta", "a Windows script, for mshta, which looks for one everywhere");
  if (find(/(^|\n)mime-version:/i, 0, 8192) && find(/\ncontent-type:[ \t]*multipart\//i, 0, 8192)) add("mht", "a mail or a web archive, which Word opens");
  if (find(/^((GIF8[79]a|BM)(\/\*|=[ -~])|\xff\xd8\xff[\xe0-\xef\xfe]\/\*)/, 0, 16) && seek("*/")) add("js", "a piece of JavaScript");
  if (have("gif", "jpg", "bmp") && find(/<#/, 0, 64)) {
    let p = n;
    while (p > 0 && p > n - 65536 && (b[p - 1] > 31 && b[p - 1] < 127 || [9, 10, 13].includes(b[p - 1]))) p--;
    if (find(/#>/, p, n - 8)) add("ps1", "a PowerShell script");
  }
  if (out.length && out.every((q) => ["php", "phar"].includes(q[0])) && !isText(b)) add("more", "something that is not text, and that I do not know");
  return out;
}

// An e-book is an archive by design, and so is a JAR. And words can be read in
// many ways, but nobody is fooled by that. Either is one face, not several.
function kin(found, b) {
  const all = (names) => found.every((q) => names.includes(q[0])), what = Object.fromEntries(found);
  // but no format is by design three others
  if (["epub", "jar", "py"].filter((q) => q in what).length + !(what.zip ?? "an archive").startsWith("an archive") > 1) return "";
  for (const [host, guests, archive] of [["python", ARCHIVES, "zip"], ["php", ["php", "phar"], "phar"]])
    if (archive in what && all([...guests, "sh"])) return !what.sh || what.sh.includes(host) ? "These go together by design" : "";
  return all(WORDS) && isText(b) ? "It is all plain text, which can be read in many ways" : "";
}

const COUNT = ["NO FACE", "ONE FACE", "TWO FACES", "THREE FACES", "FOUR FACES", "FIVE FACES", "SIX FACES", "SEVEN FACES", "EIGHT FACES", "NINE FACES", "TEN FACES", "TOO MANY"];
let asked = 0;
async function judge(f) {
  const mine = ++asked, tell = $("#tell");
  let found = [], family = "", read = true, chance = "That hardly ever happens by accident.";
  try {
    // of a very big file the beginning and the end will do: that is where everybody looks
    const part = f.size > 1 << 26 ? new Blob([f.slice(0, 1 << 23), f.slice(-(1 << 24))]) : f;
    const b = new Uint8Array(await part.arrayBuffer());
    found = facesOf(b);
    family = found.length > 1 && kin(found, b);
    if (found.some((q) => q[0] === "html") && found.every((q) => ["html", "tar", ...ARCHIVES].includes(q[0]))) chance = "The page may be a file in the archive that was put there without compression. A browser would show it all the same.";
  } catch (e) { read = false; }
  if (mine !== asked) return;
  heads.classList.add("asking");
  lit(found.map((q) => q[0]));
  $("#word h2").innerHTML = cut(COUNT[family ? 1 : Math.min(found.length, 11)]);
  tell.replaceChildren(make("p", {}, !read ? f.name + " cannot be read. If it is a folder, try the files in it." : !found.length ? f.name + " is nothing that I know." : found.length === 1 ? `${f.name} is ${found[0][1]}, and nothing else that I know.` : f.name + " is"));
  if (found.length > 1) tell.append(make("ul", {}, ...found.map((q) => make("li", {}, q[1]))), make("p", {}, family ? family + ", so that is really one face." : chance));
  $("#word aside").hidden = true;
  heads.scrollIntoView({ block: "center", behavior: calm ? "auto" : "smooth" });
  now = -1;                               // so that any head can be chosen again
}
$("#ask input").onchange = (e) => { if (e.target.files[0]) judge(e.target.files[0]); };
addEventListener("dragover", (e) => { e.preventDefault(); document.body.classList.add("over"); });
addEventListener("dragleave", (e) => { if (!e.relatedTarget) document.body.classList.remove("over"); });
addEventListener("drop", (e) => { e.preventDefault(); document.body.classList.remove("over"); if (e.dataTransfer.files[0]) judge(e.dataTransfer.files[0]); });

// ---- the lamp
const dark = $("#dark"), lamp = $("#lamp");
lamp.onclick = () => { dark.hidden = false; $("button", dark).focus(); };
dark.onclick = () => { dark.hidden = true; lamp.focus(); };
addEventListener("keydown", (e) => { if (e.key === "Escape" && !dark.hidden) dark.onclick(); });

// ---- choosing
function strip() {
  const s = $("#strip"), c = s.getContext("2d");
  c.clearRect(0, 0, 1024, 1);
  c.fillStyle = "#4a2208"; c.fillRect(0, 0, 1024, 1);
  c.fillStyle = "#ffbd5c";
  for (const r of MAP.regions) if (r[3].split(" ").includes(EXT[now])) c.fillRect(Math.floor(r[0] / 1024), 0, Math.max(3, Math.ceil((r[1] - r[0]) / 1024)), 1);
}

async function choose(i, quietly) {
  if (i === now) return;
  const mine = ++turn;
  now = i;
  heads.classList.remove("asking");
  lit([]);
  [...heads.children].forEach((t, k) => { t.setAttribute("aria-selected", String(k === i)); t.tabIndex = k === i ? 0 : -1; });
  cloth.setAttribute("aria-labelledby", "t" + i);
  $("#word aside").hidden = false;
  const [title, tell, how] = FACES[i];
  $("#word h2").innerHTML = cut(title);
  $("#tell").innerHTML = tell;
  $("#how").innerHTML = how;
  const save = $("#save");
  save.textContent = "Save as dasamuka." + EXT[i];
  save.download = "dasamuka." + EXT[i];
  save.href = link("application/octet-stream");
  save.parentNode.hidden = save.parentNode.nextElementSibling.hidden = !!bytes.part;
  strip();
  if (!quietly) history.replaceState(null, "", "#" + EXT[i]);
  // in a shadow play the mountain is carried across the screen between two scenes
  if (!quietly && !calm) {
    const k = $("#kayon");
    k.classList.remove("sweep"); k.getBoundingClientRect(); k.classList.add("sweep");
    await new Promise((r) => setTimeout(r, 440));
    if (mine !== turn) return;
  }
  leave?.();
  leave = null;
  cloth.replaceChildren();
  cloth.style.background = screen_.className = "";
  // on a small screen the heads are far from the stage
  const box = screen_.getBoundingClientRect(), wanted = () => mine === turn;
  if (!quietly && (box.top < 0 || box.bottom > innerHeight)) screen_.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
  const after = await SHOW[i](wanted);
  if (wanted()) leave = after; else after?.();
}

EXT.forEach((ext, i) => {
  const t = make("button", { type: "button", role: "tab", id: "t" + i, onclick: () => choose(i) });
  const which = i === 4 || i === 5 ? "front" : "side";
  t.innerHTML = `<svg viewBox="-62 -40 124 150" aria-hidden="true"><use href="#${which}"${i > 5 ? ' transform="scale(-1 1)"' : ""}/></svg><span>.${ext}</span>`;
  t.setAttribute("aria-controls", "cloth");
  t.setAttribute("aria-label", `.${ext}, ${FACES[i][0].toLowerCase()}`);
  heads.append(t);
});
heads.onkeydown = (e) => {
  const d = { ArrowRight: 1, ArrowLeft: 9 }[e.key];
  if (!d) return;
  e.preventDefault(); e.stopPropagation();
  heads.children[([...heads.children].indexOf(document.activeElement) + d) % 10].focus();
};

(async () => {
  MAP = JSON.parse(await words("map.json"));
  const start = () => Math.max(0, EXT.indexOf(location.hash.slice(1)));
  await choose(start(), true);
  addEventListener("hashchange", () => choose(start()));
  document.head.append(make("link", { rel: "icon", href: "data:image/svg+xml," + encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-62 -38 124 146">${$("#front").innerHTML}</svg>`) }));
})();
