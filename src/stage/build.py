"""Put the stage page together: its markup, style and shapes, and enough script
to find the rest of its scripts in the archive."""
import json
import re

from art import title
from art.aksara import glyph
from art.pen import moved, shape, shift
from art.puppet import RIM, frontal, profile
from art.vector import svg

INKS = {'leather': '#130300', 'skin': '#a81c12', 'gold': '#8f4312', 'cut': '#ffd98c'}


def symbol(name, drawing):
    """An SVG group, one path for every run of the same material."""
    runs = []
    for material, path in drawing:
        if runs and runs[-1][0] == material:
            runs[-1][1].extend(path)
        else:
            runs.append((material, list(path)))
    return '<g id="%s">%s</g>' % (name, ''.join('<path fill="%s" d="%s"/>' % (INKS[m], svg(p)) for m, p in runs))


def build(read):
    text = lambda name: read('stage/' + name).decode('ascii')
    side = shift(-51, -45)
    shapes = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>%s%s'
              '<symbol id="mountain" viewBox="-340 0 680 1000" preserveAspectRatio="none"><path d="%s"/></symbol></defs></svg>') % (
        symbol('side', [(m, moved(p, side)) for m, p in profile()]),
        symbol('front', [(m, moved(p, shift(0, -45))) for m, p in frontal()]),
        svg(shape(RIM, [(-x, y) for x, y in RIM][::-1]), 0))
    page = text('page.html')
    words = set(''.join(re.findall(r'"([A-Z][A-Z ?]+)"', page + text('page.js'))))
    caps = {ch: [title.glyph(ch)[0], svg(title.glyph(ch)[1])] for ch in sorted(words - {' '})}
    caps.update(gap=title.GAP, space=title.SPACE, kern={k: v for k, v in title.KERN.items() if set(k) <= words})
    wide, ba = glyph('ba')
    script = 'const CAPS = %s;\n%s' % (json.dumps(caps, separators=(',', ':'), sort_keys=True), text('zip.js').strip())
    for mark, value in (('@CSS@', text('page.css').strip()), ('@SHAPES@', shapes), ('@JS@', script),
                        ('@BA@', svg(moved(ba, shift((1500 - wide) / 2, 780)), 0))):
        page = page.replace(mark, value)
    return page.encode('ascii')
