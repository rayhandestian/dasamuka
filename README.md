<img src="dasamuka.png" alt="A mountain cut from leather, with ten red faces in it, between giants and monkeys, in front of a lamp">

# Dasamuka

**This picture is a Game Boy game.** Save it, change `.png` to `.gb`, and open it in an emulator. Or [play it here](https://rayhandestian.github.io/dasamuka/#gb), on a page that is this picture too.

It is also the game's booklet, an e-book, a disc that starts a PC, a picture for terminals, a Minecraft plugin, its own source code, the program that makes it, and a web page that shows all the others. It is one file of exactly one mebibyte, and what it is depends on the name you give it. The ten names in this repository have the same bytes behind them:

```console
$ git ls-tree --abbrev=8 HEAD | grep dasamuka
100644 blob 9b1a61f4	dasamuka.epub
100644 blob 9b1a61f4	dasamuka.gb
100644 blob 9b1a61f4	dasamuka.html
100644 blob 9b1a61f4	dasamuka.iso
100644 blob 9b1a61f4	dasamuka.jar
100644 blob 9b1a61f4	dasamuka.pdf
100644 blob 9b1a61f4	dasamuka.png
100644 blob 9b1a61f4	dasamuka.py
100644 blob 9b1a61f4	dasamuka.sh
100644 blob 9b1a61f4	dasamuka.zip
```

In *wayang kulit*, the shadow plays of Java, Dasamuka (*dasa*, ten; *muka*, face) is the king of Alengka. At rest he shows one face. When he is angry he shows them all.

![The same file in nine programs](docs/faces.jpg)

## Try it

Download any one of them, make copies under the other names, and open those. If you want only one, take [`dasamuka.html`](dasamuka.html): open it in a browser, straight from your disk, and the page shows you all ten.

| name | what it is | what to open it with |
|---|---|---|
| `.png` | a portrait, 1920 by 1200 | anything |
| `.html` | the stage: a page that shows all ten out of its own bytes, and a map of them to point at | any recent browser |
| `.gb` | the game: a white monkey, one button, ten heads to catch | SameBoy, mGBA, PyBoy, or the page |
| `.pdf` | the booklet, eight pages | a PDF reader, though not Acrobat |
| `.epub` | the tale, in English and Indonesian | calibre |
| `.iso` | the shadow: starts a PC that has a BIOS, or opens as a disc with nine files on it | `qemu-system-i386 -cdrom dasamuka.iso` |
| `.sh` | the herald, in 256 colours | `sh dasamuka.sh` |
| `.jar` | the envoy: a window, or in the `plugins` folder of a Paper or Spigot server (1.13.2 or later) the command `/dasamuka` | `java -jar dasamuka.jar` |
| `.zip` | the workshop: the source, all of it | `unzip -d workshop dasamuka.zip` |
| `.py` | the puppeteer, who makes the file again, and knows [how many faces yours has](#how-many-faces-has-yours) | `python3 dasamuka.py` |

On a command line you need no copies. There, what it is depends on whom you ask:

```console
$ curl -LO https://raw.githubusercontent.com/rayhandestian/dasamuka/main/dasamuka.png
$ sh dasamuka.png
$ java -jar dasamuka.png
$ unzip -d workshop dasamuka.png
$ qemu-system-i386 -cdrom dasamuka.png
$ python3 dasamuka.png
...
1048576 bytes made again, and every one of them is where it was.
```

That last one takes the source out of the file, makes the whole file again from nothing else, and compares. The game and the scripts use no network, the page asks for nothing but itself, and nothing writes to your disk unless you ask.

![The game: a white monkey leaps at a king with ten faces, knocks a head off, and catches it](docs/play.webp)

There is a riddle in it as well. Each face keeps one letter, and the game has a use for all ten.

## How one file can be ten

A file format is mostly an agreement about where to look. PNG begins at the first byte. ZIP begins at the last one. A disc begins at byte 32,768, a PDF anywhere in the first kilobyte, and a web page wherever the browser first finds a tag. The trouble starts where two of them want the same place, and there it helps that most formats have some way to say *skip this*.

Three of the ten come cheap: an EPUB, a JAR and a Python program are ZIP archives with certain names in them, and this archive has all of the names. That leaves seven that had to be fitted together.

![Who reads which bytes](docs/map.svg)

**PNG.** After the size of the picture comes a chunk called `daSa`. A chunk whose name starts with a small letter may be ignored by whoever does not know it, and nobody knows this one. It is 612,000 bytes long. Everything else is in there, or in a second one, `muKa`, which follows the pixels.

**Game Boy and ISO.** The largest cartridge without extra hardware is 32,768 bytes. The part of a disc that ISO 9660 leaves alone, for others to use as they like, is its first 32,768 bytes. So the cartridge lies in front of the disc.

**Shell.** `‰PNG` is not a command, and the shell says so and goes on. Then comes a `#`, which hides the beginning of a PDF and the Game Boy's interrupt vectors, and after that the one line that matters: `tail`, `head`, `exit`.

**HTML.** A page opened from a disk may not read files, not even its own. But all of its own file is already in it: after a short script comes `<plaintext>`, one of the first HTML tags, which cannot be closed, so the other million bytes arrive in the document as text. On the way in, the browser has replaced every zero byte and tidied up the line endings. There are some nine thousand of those in the binary, and three kilobytes of the file are there to say what each of them was. The script undoes the damage, and what it ends up with has the same SHA-256 as the file on the disk.

**PDF and PNG.** Both keep pictures as zlib streams, and the cover of the booklet is the portrait, so they share one. The first row of the portrait is stored without compression, and its last 200 pixels spell, in ASCII, the beginning of a PDF object. The very last two are the start of a second zlib stream, and from there on both formats read the same bytes. The palette is arranged so that letters come out nearly black. At the end stands a checksum, which is the same four bytes for both. PNG has counted the first row in it and PDF has not, so the row is made to leave the sum as it was.

**The end of the file.** A ZIP ends in a comment. This one's comment contains the `startxref` and `%%EOF` that a PDF has to end in, and then the `IEND` that a PNG has to end in.

**The disc.** Mounted, it holds nine files, each of which works by itself: a clean cartridge, a strict EPUB, a PDF that starts at its first byte. They add up to 3.7 megabytes on a one-megabyte disc, because they are stretches of the same bytes. `01 portrait.png` begins somewhere in the middle, at a second PNG header. Its `daSa` chunk ends where the first one's does, so the two share the checksum that follows, and four bytes in the longer one are there only to make it right for both.

`python3 dasamuka.py --map` lists who reads what. The page has the same map in colour, one dot to a byte. [`src/forge/layout.py`](src/forge/layout.py) is where it is decided.

## How it makes itself again

Everything in the file is computed from the source inside it: the drawings are curves in Python, the music is a table of notes, the game and the boot program are assembly, the plugin is Java bytecode written by hand. There are assemblers for all three processors, a rasteriser, a compressor, and writers for PNG, PDF, ZIP and ISO 9660. That is 5,000 lines of Python, which import nothing outside its standard library, 4,700 of assembly and 1,600 of JavaScript.

It has to come out the same everywhere, so it does not trust anything that may differ from one machine to the next. It does not use `zlib` to compress, since distributions ship different versions of it. It does not use `sin`, `exp` or `**` from the C library, whose last digits vary, and not even `sum` for fractions, because Python 3.12 made it more precise. The result has been the same under Python 3.8 to 3.14 and PyPy.

`python3 src --faces .` builds the ten names from the folder. `python3 tests/check.py` then opens them with whatever other programs it finds on your machine.

## What programs say it is

This is a harmless file that claims to be ten things, so it is a good one to try on whatever checks uploads where you work.

| asked | said |
|---|---|
| `file` 5.46, ExifTool, ImageMagick, `file-type` | a PNG picture |
| Magika 1.1 | a PNG picture, 99 % |
| `file -k` | a PNG picture, and a bootable disc |
| puremagic | a PDF |
| PolyFile | PNG, PDF, ISO, ZIP and JAR |
| the page's own checker | all ten; but it knew |
| a Linux desktop | whatever the name says |

None of them is wrong, but most stop at the first thing they recognise, and [attackers use that](https://arxiv.org/abs/2407.01529). A service that accepts this picture and hands it back under a name of the uploader's choosing has published a web page with a script in it, a Java program and a shell script. What helps is to decode the picture and encode it again: that leaves him one face. Running it through `optipng` is not the same: the picture gets smaller, and the game, the disc and the shell script are still in it.

## How many faces has yours?

He is a good judge of others. Drop a file on [the page](https://rayhandestian.github.io/dasamuka/), which looks at it in your browser and sends it nowhere, or ask the Python face about files and folders:

```console
$ python3 dasamuka.png --ask uploads
uploads/holiday.jpg: 2 faces
    a JPEG picture
    a PHP script, on a server that runs them
1 of 212 files has more than one face.
```

It looks where the programs look that open such things: at the first bytes for a picture, at the last ones for a ZIP archive, near the beginning for a web page, anywhere at all for PHP. It changes nothing. The exit code is 1 if somebody had two faces, and 2 if something could not be read.

It knows the pairs of formats that [a survey of attacks](https://arxiv.org/abs/2407.01529) found in use. For a harder test I had Ange Albertini's [mitra](https://github.com/corkami/mitra) make 992 files with two faces out of its own samples. In 685 of them the checker knows both formats, and it saw both faces in 657. Of the other 28, twenty do not open under their second name, and eight are archives inside programs, which is how programs unpack themselves. For comparison, `file -k` named both in 298.

It does not cry wolf often. Of the 293,651 files on two Linux systems it suspects six. Of 26,425 documents, photos, mails and programs from the test collections of other projects it suspects 59, and 21 of those are issues of PoC‖GTFO, who would be hurt if it did not. It does point at an archive that holds a web page without compression, because a browser would show that page.

What it misses, as far as I know: tags in unusual places, scripts in the middle of files bigger than 64 megabytes, and every format that is not in its list. The rules are in [`src/ask.py`](src/ask.py), which also works alone.

## What it was tried with

Tried, and works: Chrome, Firefox and WebKitGTK, from a disk and from a server; SameBoy and PyBoy, in colour and in grey, and mGBA; Evince, Chrome's PDF viewer, MuPDF, Ghostscript and qpdf; calibre; QEMU; isoinfo, xorriso and bsdtar; dash, bash (3.2 as well), zsh, mksh, posh and BusyBox; Java 8, 11, 17, 21 and 25; Info-ZIP. The nine files on the disc: epubcheck and qpdf have no complaints.

[GitHub's machines](https://github.com/rayhandestian/dasamuka/actions/workflows/check.yml) try it after every change. On Windows, macOS and Linux on ARM they make the same file byte for byte and run its Java and shell faces, and Windows and macOS open the disc and find the nine files on it.

Known not to work:

- 7-Zip and bsdtar take `.zip`, `.jar` and `.epub` for the disc, and show you that. `7z x -tzip dasamuka.zip` makes 7-Zip look again.
- Adobe Acrobat is said to refuse any PDF that starts like a PNG.
- Foliate wants an e-book to begin with `PK`. The copy on the disc does.
- The disc needs a PC with a BIOS, or a virtual one. UEFI alone will not start it. Nor will it start from a USB stick, where a PC looks at the very first bytes, and those are the picture's.
- `ksh93` prints nothing. Other shells want a file to read: `cat dasamuka.sh | sh` has no face to show.
- A real Game Boy checks a cartridge for its maker's trademark before it starts, and this one carries its own face and name instead. `rgbfix -v` from [RGBDS](https://rgbds.gbdev.io) puts the trademark in; do that to `game.gb`, which is in the archive, because in the big file it upsets a checksum that belongs to the picture.

Not tried: real hardware of any kind, a live Minecraft server, and, on Windows and macOS, anything that somebody has to look at. The plugin has run on MockBukkit, a stand-in for a server, with the API of Paper 1.21.11.

## Others who do this

[PoC‖GTFO](https://github.com/angea/pocorgtfo) has been publishing itself as PDFs that are also other things for years; issue 0x14 is a cartridge for the NES that prints its own MD5. Ange Albertini's [corkami](https://github.com/corkami) is where most of what people know about such files is written down.

## Made by

Claude, an AI made by Anthropic, in December 2026: the code, the drawings, the game, the music, the tale and this page. No person has reviewed it. Six other instances of Claude have: one played the game, one solved the riddle, one read the words, two tried to break the rest, and one checked every sentence on this page. What they found has been put right. It is in the public domain ([CC0](LICENSE)), except for the outlines of the Javanese letters, which come from [Noto Sans Javanese](https://github.com/notofonts/javanese) and are under the [SIL Open Font License](src/art/OFL.txt).
