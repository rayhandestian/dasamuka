"""The tale as an e-book: ten heads, two languages."""
import re

from art import portrait
from art.pen import moved, shape, shift
from art.puppet import Drawing, mountain
from art.title import write
from booklet.type import curl
from forge import png

STYLE = """
body { margin: 0 6%; line-height: 1.5; }
h1 { font-weight: normal; font-size: 1.7em; line-height: 1.2; text-align: center; margin: 3em 0 2.5em; page-break-before: always; }
h2 { font-weight: normal; font-style: italic; font-size: 1.15em; text-align: center; margin: 0.6em 0 1.4em; page-break-after: avoid; }
p { margin: 0; text-indent: 1.4em; text-align: justify; widows: 2; orphans: 2; }
h1 + p, h2 + p { text-indent: 0; }
section { margin-top: 3.2em; }
.heads { display: block; width: 3.4em; margin: 0 auto; page-break-after: avoid; }
.end { text-align: center; text-indent: 0; margin: 2.5em 0; font-style: italic; }
.cover { margin: 0; text-align: center; }
.cover img { max-width: 100%; max-height: 100%; }
""".strip()

PAGE = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="%s" xml:lang="%s">
<head><title>%s</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body%s>
%s
</body>
</html>
"""

LAST = """<h1>One file</h1>
<p>This book is also a portrait, a game, a stage, a booklet, a disc, a herald, an envoy, a workshop, and the puppeteer who made
them. All of them are this same file, down to the last byte. Copy it, change the end of its name from .epub to .png, .gb, .html,
.pdf, .iso, .sh, .jar, .zip or .py, and open it again.</p>
<p>The king is Rahwana, also called Dasamuka, and the war is the Ramayana, as it is played on Java in wayang kulit, with shadows of
cut leather. The mountain, the temples and the springs are where the tale says they are, and people do say that about the tea.</p>
<p>When a night of wayang is over, the puppeteer plants the mountain in the middle of the screen. The words for it are the last ones
of the play.</p>
<p class="end">Tancep kayon.</p>
<p>Told by Claude, an AI made by Anthropic, in December 2026. It is in the public domain.</p>
"""

NAV = """<nav epub:type="toc"><h1>%s</h1><ol>
%s
</ol></nav>"""

KINDS = {'py': 'text/x-python', 'asm': 'text/x-asm', 'j': 'text/x-asm', 'txt': 'text/plain', 'yml': 'text/yaml', 'json': 'application/json',
         'class': 'application/java-vm', 'js': 'text/javascript', 'css': 'text/css', 'html': 'text/html', 'png': 'image/png',
         'xhtml': 'application/xhtml+xml', '': 'text/plain'}


def heads(k):
    """The ten of them, and which one is speaking."""
    out, i = [], 0
    for row in range(4):
        for x in range(row + 1):
            i += 1
            out.append('<circle cx="%g" cy="%d" r="%s"%s/>' % (30 + (x - row / 2) * 14, 6 + row * 12, '5' if i == k else '4',
                                                               ' fill="#a3150c"' if i == k else ' fill-opacity=".28"'))
    return '<svg xmlns="http://www.w3.org/2000/svg" class="heads" viewBox="0 0 60 48" aria-hidden="true">%s</svg>' % ''.join(out)


def markup(s):
    s = curl(s).replace('&', '&amp;').replace('<', '&lt;')
    return re.sub(r'\*(.+?)\*', r'<em>\1</em>', s).encode('ascii', 'xmlcharrefreplace').decode()


def chapters(text):
    """(title, [(heading, [paragraph, ...]), ...]); the first heading is None."""
    blocks = text.strip().split('\n\n')
    out = [(None, [])]
    for b in blocks[1:]:
        if b.startswith('# '):
            out.append((b[2:], []))
        else:
            out[-1][1].append(b)
    return blocks[0], out


def language(text, code):
    title, parts = chapters(text)
    body, toc = ['<h1 id="top">%s</h1>' % markup(title)], []
    for k, (heading, paragraphs) in enumerate(parts):
        ps = '\n'.join('<p>%s</p>' % markup(p) for p in paragraphs)
        if heading is None:
            body.append(ps)
        else:
            body.append('<section id="h%d">\n%s\n<h2>%s</h2>\n%s\n</section>' % (k, heads(k), markup(heading), ps))
            toc.append('<li><a href="%s.xhtml#h%d">%s</a></li>' % (code, k, markup(heading)))
    entry = '<li><a href="%s.xhtml#top">%s</a><ol>\n%s\n</ol></li>' % (code, markup(title), '\n'.join(toc))
    return PAGE % (code, code, markup(title), '', '\n'.join(body)), entry


def cover(width=600, height=900):
    """His mountain by itself, and the name of the tale."""
    d = Drawing()
    d.place(mountain('na'), shift(300, 24, 0.665))
    d.leather(shape([(-9, 688), (150, 684), (300, 687), (450, 684), (609, 688)], [(609, 688), (609, 909)], [(609, 909), (-9, 909)],
                    [(-9, 909), (-9, 688)]))
    y = 722
    for line, k in (('TEN HEADS', 0.62), ('UNDER A MOUNTAIN', 0.375)):
        path, w = write(line)
        d.cut(moved(path, shift(300 - w * k / 2, y, k)))
        y += 100 * k + 26
    k = width / 600
    ramps = ((0, 48), (80, 28), (168, 14), (255, 28))
    pal, rows = portrait.lit(d, width, height, 300 * k, 330 * k, 640 * k, k, ramps, dither=True,
                             floor=lambda y: 0.66 if y > 689 * k else 0.3)
    return png.header(width, height) + png.chunk(b'PLTE', pal) + png.image(rows) + png.END


def build(read, others):
    """{path: contents}. others are the names of all the files in the archive
    that are not part of the tale, for the book has to declare what it holds."""
    en, toc_en = language(read('tale/en.txt').decode(), 'en')
    ind, toc_id = language(read('tale/id.txt').decode(), 'id')
    title = 'Ten Heads Under a Mountain'
    files = {'cover.png': cover(), 'style.css': STYLE,
             'cover.xhtml': PAGE % ('en', 'en', title, ' class="cover"',
                                    '<img src="cover.png" alt="A mountain cut from leather, with ten faces in it, in front of a lamp"/>'),
             'en.xhtml': en, 'id.xhtml': ind, 'last.xhtml': PAGE % ('en', 'en', 'One file', '', LAST),
             'nav.xhtml': PAGE % ('en', 'en', title, '', NAV % (title, '\n'.join((toc_en, toc_id, '<li><a href="last.xhtml">One file</a></li>'))))}
    items = []
    extra = {'cover.png': ' properties="cover-image"', 'nav.xhtml': ' properties="nav"', 'en.xhtml': ' properties="svg"', 'id.xhtml': ' properties="svg"'}
    for name in files:
        items.append('<item id="%s" href="%s" media-type="%s"%s/>' % (name.replace('.', '-'), name, KINDS[name.rsplit('.')[-1]], extra.get(name, '')))
    for i, name in enumerate(others):
        items.append('<item id="x%d" href="%s" media-type="%s"/>' % (i, '../' + name if not name.startswith('tale/') else name[5:],
                                                                    KINDS[name.rsplit('.')[-1] if '.' in name else '']))
    files['tale.opf'] = """<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="uid">urn:uuid:da5a0a0a-0010-4fac-8e55-10face510f11</dc:identifier>
<dc:title>%s</dc:title>
<dc:language>en</dc:language>
<dc:language>id</dc:language>
<dc:creator>Claude</dc:creator>
<dc:rights>CC0 1.0</dc:rights>
<meta property="dcterms:modified">2026-12-22T00:00:00Z</meta>
<meta name="cover" content="cover-png"/>
</metadata>
<manifest>
%s
</manifest>
<spine>
<itemref idref="cover-xhtml"/><itemref idref="en-xhtml"/><itemref idref="id-xhtml"/><itemref idref="last-xhtml"/><itemref idref="nav-xhtml" linear="no"/>
</spine>
</package>
""" % (title, '\n'.join(items))
    return {'tale/' + k: v if isinstance(v, bytes) else v.encode('ascii') for k, v in files.items()}


CONTAINER = b"""<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="tale/tale.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>
"""
