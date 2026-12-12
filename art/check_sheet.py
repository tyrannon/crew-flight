#!/usr/bin/env python3
"""GBC sprite-sheet checker (PIXEL 12-11). Usage: check_sheet.py <png> <cell_w> <cell_h> <cols> <rows> [--empty-ok N]
The image must be exactly cols*cell_w x rows*cell_h, RGBA. Every pixel fully transparent (alpha 0) or opaque (255).
Each cell is one sprite object = ONE sprite palette: at most 3 opaque colours. Every colour GBC-exact (RGB555:
each channel round(c*255/31) or c*8). Every cell non-empty, except the last N cells with --empty-ok N.
Last line: CHECK PASS or CHECK FAIL (<n> problems)."""
import sys
from PIL import Image
OK = {round(c * 255 / 31) for c in range(32)} | {c * 8 for c in range(32)}
a = sys.argv[1:]
if len(a) < 5: sys.exit(__doc__)
path, cw, ch, cols, rows = a[0], *map(int, a[1:5])
empty_ok = int(a[a.index('--empty-ok') + 1]) if '--empty-ok' in a else 0
probs = []
def p(m): probs.append(m); print('  FAIL', m)
im = Image.open(path)
if im.size != (cw * cols, ch * rows):
    p('size %s, want %dx%d' % (im.size, cw * cols, ch * rows))
else:
    im = im.convert('RGBA'); px = im.load()
    semi = {px[x, y][3] for x in range(im.width) for y in range(im.height)} - {0, 255}
    if semi: p('semi-transparent alpha values %s' % sorted(semi)[:5])
    n = cols * rows; worst = 0
    for i in range(n):
        x0, y0 = (i % cols) * cw, (i // cols) * ch
        cols_ = {px[x, y][:3] for x in range(x0, x0 + cw) for y in range(y0, y0 + ch) if px[x, y][3] == 255}
        worst = max(worst, len(cols_))
        if not cols_ and i < n - empty_ok: p('cell %d (col %d, row %d) is empty' % (i, i % cols, i // cols))
        if len(cols_) > 3: p('cell %d (col %d, row %d) has %d colours, want <= 3' % (i, i % cols, i // cols, len(cols_)))
        bad = [c for c in cols_ if any(v not in OK for v in c)]
        if bad: p('cell %d has %d non-RGB555 colours e.g. %s' % (i, len(bad), bad[:2]))
    print('  %d cells, most colours in a cell: %d' % (n, worst))
print('CHECK PASS' if not probs else 'CHECK FAIL (%d problems)' % len(probs))
sys.exit(1 if probs else 0)
