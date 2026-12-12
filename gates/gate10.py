#!/usr/bin/env python3
"""PIXEL step 10 gate (12-11): HIGH SCORES in battery cart RAM. Usage: <harness venv python> gate10.py build/flight.gbc [outdir]
Works on a TEMP COPY of the ROM so PyBoy's <rom>.ram never touches the build folder. Real ROM in PyBoy, buttons only.
SRAM layout (NOTES.md): 0-3 'CREW', 4 version 1, five 14-byte rows at 5,19,33,47,61 (12 ASCII name bytes, zero padded, + uint16 LE
rings), 75-76 checksum A,B (A+=byte, B+=A, mod 256, over bytes 0-74).
 H  cart header: type 0x1B (MBC5+RAM+BATTERY), RAM size code >= 2 (8 KB).
 F  fresh (no .ram): boot writes defaults (score_saves >= 1); the idle title shows TOP PILOTS (on_scores 1, on_title 1) within 12 s;
    saved table == KAIYA 120, JARVIS 80, MOCHI 50, 8B 30, BOB 10 with a valid checksum.
 R  SELECT+START test flight (step 11+: START confirms the prefilled name): after the first stage card the table holds a PIXEL
    (or KAIYA with name entry) row with that flight's rings (> 10, beats BOB 10),
    still sorted, checksum valid; mute untouched.
 P  reboot with the same .ram: no rewrite at boot (score_saves 0) and the file is unchanged after a plain boot + title idle.
 D  the ordinary attract demo through its first stage card leaves the table unchanged.
 C  corrupt one byte -> boot restores the defaults (score_saves >= 1, valid checksum).
Last line: GATE10 PASS ... or GATE10 FAIL <why>."""
import os, sys, shutil, tempfile
os.environ.setdefault('PYSDL2_DLL_PATH', '')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from title import skip_title
from pyboy import PyBoy

src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(src) or '.'
os.makedirs(out, exist_ok=True)
tmp = tempfile.mkdtemp(prefix='cf_gate10_')
rom = os.path.join(tmp, 'game.gbc'); shutil.copy(src, rom); shutil.copy(os.path.splitext(src)[0] + '.noi', os.path.join(tmp, 'game.noi'))
ram = rom + '.ram'
S = {}
for l in open(os.path.join(tmp, 'game.noi')):
    p = l.split()
    if len(p) == 3 and p[0] == 'DEF' and p[1].startswith('_'): S[p[1][1:]] = int(p[2], 16)
need = ['on_title', 'on_scores', 'score_saves', 'flight_rings', 'level', 'music_muted']
miss = [n for n in need if n not in S]
if miss: print('GATE10 FAIL missing symbols: ' + ' '.join(miss)); sys.exit(1)
fails = []
DEFAULTS = [('KAIYA', 120), ('JARVIS', 80), ('MOCHI', 50), ('8B', 30), ('BOB', 10)]

def table():
    if not os.path.exists(ram): return None, 'no .ram file'
    d = open(ram, 'rb').read()
    if d[0:4] != b'CREW' or d[4] != 1: return None, 'bad header %r v%d' % (d[0:4], d[4])
    a = b = 0
    for x in d[0:75]: a = (a + x) & 255; b = (b + a) & 255
    if (d[75], d[76]) != (a, b): return None, 'bad checksum'
    rows = []
    for k in range(5):
        r = d[5 + 14 * k: 19 + 14 * k]
        rows.append((r[:12].rstrip(b'\0').decode('ascii', 'replace'), r[12] | (r[13] << 8)))
    return rows, 'ok'

def boot():
    return PyBoy(rom, window='null', cgb=True, sound_emulated=False)
def r16(pb, n): return pb.memory[S[n]] | (pb.memory[S[n] + 1] << 8)

# H
h = open(rom, 'rb').read()
print('H cart type %02x, RAM size code %02x' % (h[0x147], h[0x149]))
if h[0x147] != 0x1B: fails.append('H cart type %02x, want 1B' % h[0x147])
if h[0x149] < 2: fails.append('H no 8 KB RAM declared')

# F
pb = boot(); pb.tick(100, False)
saves0 = pb.memory[S['score_saves']]; seen_scores = None
for t in range(60 * 14):
    pb.tick(1, False)
    if pb.memory[S['on_scores']] and seen_scores is None:
        seen_scores = t; ot = pb.memory[S['on_title']]
        pb.tick(30, True); pb.screen.image.convert('RGB').resize((480, 432), 0).save(os.path.join(out, 'g10_top_pilots.png'))
pb.stop(save=True)
rows, why = table()
print('F fresh: score_saves %d at boot; TOP PILOTS at %s frames; table %s (%s)' % (saves0, seen_scores, rows, why))
if saves0 < 1: fails.append('F defaults not written on a fresh cart')
if seen_scores is None: fails.append('F TOP PILOTS never shown within 14 s idle')
elif ot != 1: fails.append('F on_title not 1 on the scores screen')
if rows != DEFAULTS: fails.append('F saved table %s != defaults' % (rows,))

# R
pb = boot(); pb.tick(100, False); skip_title(pb, S)
pb.button_press('select'); pb.button_press('start'); pb.tick(4, False); pb.button_release('select'); pb.button_release('start')
rings_at_card = None
entered = False
for t in range(60 * 120):
    pb.tick(1, False)
    if 'on_name_entry' in S and pb.memory[S['on_name_entry']] and not entered:   # step 11+: confirm the prefilled name
        entered = True; pb.tick(20, False)
        pb.button_press('start'); pb.tick(4, False); pb.button_release('start')
    if pb.memory[S['level']] == 2 and rings_at_card is None:
        rings_at_card = r16(pb, 'flight_rings')
        pb.tick(30, True); pb.screen.image.convert('RGB').resize((480, 432), 0).save(os.path.join(out, 'g10_stage_card.png'))
        pb.tick(240, False); break
mu = pb.memory[S['music_muted']]
pb.stop(save=True)
rows, why = table()
print('R test flight: rings at the stage-2 card %s; muted %d; table %s (%s)' % (rings_at_card, mu, rows, why))
if rings_at_card is None: fails.append('R test flight never reached stage 2')
elif rows is None: fails.append('R table unreadable: ' + why)
else:
    want = 'KAIYA' if entered else 'PIXEL'   # step 11+ records the entered (prefilled KAIYA) name; earlier ROMs the pilot
    if not any(n == want and s == rings_at_card for n, s in rows): fails.append('R no %s %d row' % (want, rings_at_card))
    if rings_at_card <= 10: fails.append('R flight rings %d do not beat BOB 10' % rings_at_card)
    if [s for _, s in rows] != sorted([s for _, s in rows], reverse=True): fails.append('R table not sorted')
    if sum(1 for n, s in rows if n == want and s == rings_at_card) != 1: fails.append('R more than one row for one flight')
if mu: fails.append('R SELECT+START toggled mute')
after_r = open(ram, 'rb').read() if os.path.exists(ram) else b''

# P
pb = boot(); pb.tick(100, False); sv = pb.memory[S['score_saves']]
pb.tick(60 * 6, False); pb.stop(save=True)
same = open(ram, 'rb').read() == after_r
print('P reboot: score_saves %d at boot; file unchanged after title idle: %s' % (sv, same))
if sv != 0: fails.append('P a valid save was rewritten at boot')
if not same: fails.append('P table changed on a plain reboot')

# D
pb = boot(); pb.tick(100, False)
for t in range(60 * 150):
    pb.tick(1, False)
    if pb.memory[S['level']] == 2: pb.tick(240, False); break
lv = pb.memory[S['level']]; pb.stop(save=True)
same = open(ram, 'rb').read() == after_r
print('D attract demo reached level %d; table unchanged: %s' % (lv, same))
if lv != 2: fails.append('D demo never reached stage 2')
if not same: fails.append('D the ordinary demo changed the table')

# C
d = bytearray(open(ram, 'rb').read()); d[10] ^= 0x5A; open(ram, 'wb').write(bytes(d))
pb = boot(); pb.tick(100, False); sv = pb.memory[S['score_saves']]; pb.stop(save=True)
rows, why = table()
print('C corrupt byte 10: score_saves %d at boot; table %s (%s)' % (sv, rows, why))
if sv < 1 or rows != DEFAULTS: fails.append('C corrupt save did not restore the defaults')

shutil.rmtree(tmp, ignore_errors=True)
print('GATE10 FAIL ' + '; '.join(fails) if fails else 'GATE10 PASS')
