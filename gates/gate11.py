#!/usr/bin/env python3
"""PIXEL step 11 gate (12-11): NAME ENTRY for new records. Usage: <harness venv python> gate11.py build/flight.gbc [outdir]
Temp copy of the ROM, fresh cart RAM each run, buttons only. Reads the .ram (layout as gate10).
 K  SELECT+START recording flight -> name entry appears at the first stage card (on_name_entry 1), screenshot; START confirms
    without muting -> the saved table has KAIYA with the flight's rings; flight resumes (level 2, frames rising).
 E  fresh run: RIGHT x4, UP once (last letter A -> B), START -> the row reads KAIYB.
 O  once per flight: after confirming, the next stage card (stage 3) does not show name entry again, and the row keeps the name
    with an updated (>=) score.
 D  the ordinary demo never shows name entry.
Last line: GATE11 PASS ... or GATE11 FAIL <why>."""
import os, sys, shutil, tempfile
os.environ.setdefault('PYSDL2_DLL_PATH', '')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from title import skip_title
from pyboy import PyBoy

src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(src) or '.'
os.makedirs(out, exist_ok=True)
S = {}
for l in open(os.path.splitext(src)[0] + '.noi'):
    p = l.split()
    if len(p) == 3 and p[0] == 'DEF' and p[1].startswith('_'): S[p[1][1:]] = int(p[2], 16)
need = ['on_name_entry', 'name_cursor', 'flight_rings', 'level', 'music_muted', 'frames_drawn', 'on_title']
miss = [n for n in need if n not in S]
if miss: print('GATE11 FAIL missing symbols: ' + ' '.join(miss)); sys.exit(1)
fails = []

def fresh():
    tmp = tempfile.mkdtemp(prefix='cf_gate11_'); rom = os.path.join(tmp, 'game.gbc'); shutil.copy(src, rom); return tmp, rom
def table(rom):
    d = open(rom + '.ram', 'rb').read()
    a = b = 0
    for x in d[0:75]: a = (a + x) & 255; b = (b + a) & 255
    ok = d[0:4] == b'CREW' and (d[75], d[76]) == (a, b)
    return [(d[5 + 14 * k:17 + 14 * k].rstrip(b'\0').decode('ascii', 'replace'), d[17 + 14 * k] | (d[18 + 14 * k] << 8)) for k in range(5)], ok
def tap(pb, b, n=1):
    for _ in range(n): pb.button_press(b); pb.tick(4, False); pb.button_release(b); pb.tick(8, False)
def r16(pb, n): return pb.memory[S[n]] | (pb.memory[S[n] + 1] << 8)
def to_entry(rom, shot=None):
    pb = PyBoy(rom, window='null', cgb=True, sound_emulated=False); pb.tick(100, False); skip_title(pb, S)
    pb.button_press('select'); pb.button_press('start'); pb.tick(4, False); pb.button_release('select'); pb.button_release('start')
    for t in range(60 * 120):
        pb.tick(1, False)
        if pb.memory[S['on_name_entry']]:
            pb.tick(20, True)
            if shot: pb.screen.image.convert('RGB').resize((480, 432), 0).save(os.path.join(out, shot))
            return pb, r16(pb, 'flight_rings')
    return pb, None

# K + O
tmp, rom = fresh()
pb, rings = to_entry(rom, 'g11_name_entry.png')
if rings is None: fails.append('K name entry never appeared'); pb.stop(save=False)
else:
    tap(pb, 'start'); pb.tick(120, False)
    mu, ne = pb.memory[S['music_muted']], pb.memory[S['on_name_entry']]
    f0 = r16(pb, 'frames_drawn'); pb.tick(120, False); f1 = r16(pb, 'frames_drawn')
    pb.stop(save=True); rows, ok = table(rom)
    print('K entry at %d rings; after START: on_name_entry %d, muted %d, frames +%d; table %s (checksum %s)' % (rings, ne, mu, (f1 - f0) & 0xFFFF, rows, ok))
    if ne: fails.append('K START did not confirm')
    if mu: fails.append('K START toggled mute')
    if ((f1 - f0) & 0xFFFF) < 30: fails.append('K flight did not resume')
    if not ok or ('KAIYA', rings) not in rows: fails.append('K no KAIYA %d row' % rings)
shutil.rmtree(tmp, ignore_errors=True)

# O: a second fresh run plays the same flight on to the stage-3 card

tmp, rom = fresh()
pb, rings = to_entry(rom)
if rings is not None:
    tap(pb, 'start'); again = 0; lv3 = None
    for t in range(60 * 150):
        pb.tick(1, False)
        if pb.memory[S['on_name_entry']]: again += 1
        if pb.memory[S['level']] == 3 and lv3 is None: lv3 = r16(pb, 'flight_rings'); pb.tick(240, False); break
    pb.stop(save=True); rows, ok = table(rom)
    print('O same flight to stage 3: rings %s, name entry frames again %d, table %s' % (lv3, again, rows))
    if again: fails.append('O name entry shown twice in one flight')
    if lv3 is None: fails.append('O never reached stage 3')
    elif not any(n == 'KAIYA' and s == lv3 for n, s in rows): fails.append('O row not updated to %d under KAIYA' % lv3)
    if sum(1 for n, _ in rows if n == 'KAIYA') != 2: fails.append('O expected the default KAIYA 120 plus one flight row')
else: pb.stop(save=False)
shutil.rmtree(tmp, ignore_errors=True)

# E
tmp, rom = fresh()
pb, rings = to_entry(rom)
if rings is None: fails.append('E name entry never appeared'); pb.stop(save=False)
else:
    tap(pb, 'right', 4); cur = pb.memory[S['name_cursor']]; tap(pb, 'up'); tap(pb, 'start'); pb.tick(120, False)
    pb.stop(save=True); rows, ok = table(rom)
    print('E edit: cursor %d after RIGHT x4; table %s' % (cur, rows))
    if ('KAIYB', rings) not in rows: fails.append('E edited name KAIYB not saved')
shutil.rmtree(tmp, ignore_errors=True)

# D
tmp, rom = fresh()
pb = PyBoy(rom, window='null', cgb=True, sound_emulated=False); pb.tick(100, False); seen = 0
for t in range(60 * 150):
    pb.tick(1, False)
    if pb.memory[S['on_name_entry']]: seen += 1
    if pb.memory[S['level']] == 2: pb.tick(300, False); break
pb.stop(save=False); shutil.rmtree(tmp, ignore_errors=True)
print('D demo: name entry frames %d' % seen)
if seen: fails.append('D the demo showed name entry')
print('GATE11 FAIL ' + '; '.join(fails) if fails else 'GATE11 PASS')
