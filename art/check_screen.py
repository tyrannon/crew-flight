#!/usr/bin/env python3
"""Gate: cover.png is a real Game Boy Color background screen.
160x144, opaque, every colour RGB555-exact, every 8x8 tile <= 4 colours, and all tiles' colour sets pack into <= 8
palettes of <= 4 colours (greedy: largest sets first, each into the first palette whose union stays <= 4).
Last line: CHECK PASS ... or CHECK FAIL ..."""
import sys
from PIL import Image
p = sys.argv[1] if len(sys.argv) > 1 else 'cover.png'
im = Image.open(p)
errs = []
if im.size != (160, 144):
    errs.append('size %s, want 160x144' % (im.size,))
if im.mode == 'RGBA' and any(a != 255 for a in im.getchannel('A').getdata()):
    errs.append('has transparent pixels (a background screen is opaque)')
im = im.convert('RGB')
W, H = im.size
px = im.load()
ok555 = {round(c * 255 / 31) for c in range(32)} | {c * 8 for c in range(32)}
bad = {px[x, y] for x in range(W) for y in range(H) if any(v not in ok555 for v in px[x, y])}
if bad:
    errs.append('%d colours not RGB555-exact, e.g. %s' % (len(bad), sorted(bad)[:3]))
sets, over = [], []
for ty in range(0, H - H % 8, 8):
    for tx in range(0, W - W % 8, 8):
        s = frozenset(px[x, y] for y in range(ty, ty + 8) for x in range(tx, tx + 8))
        if len(s) > 4:
            over.append((tx // 8, ty // 8, len(s)))
        sets.append(s)
if over:
    errs.append('%d tiles have >4 colours, e.g. tile %s' % (len(over), over[:3]))
pals = []
for s in sorted(set(sets), key=len, reverse=True):
    for i, pl in enumerate(pals):
        if len(pl | s) <= 4:
            pals[i] = pl | s
            break
    else:
        pals.append(set(s))
if len(pals) > 8:
    errs.append('tiles need %d palettes (greedy), max 8' % len(pals))
colours = len({px[x, y] for x in range(W) for y in range(H)})
if errs:
    for e in errs:
        print('  ' + e)
    print('CHECK FAIL (%d problems)' % len(errs))
    sys.exit(1)
print('CHECK PASS %d colours, %d palettes, %d unique tile sets' % (colours, len(pals), len(set(sets))))
