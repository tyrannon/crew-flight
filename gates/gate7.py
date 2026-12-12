#!/usr/bin/env python3
"""PIXEL step 7 gate (12-11): the whole crew as wingmen (generalised from gate5c). Usage: <harness venv python> gate7.py build/flight.gbc [outdir]
Real ROM in PyBoy, buttons only. Crew ids (menu/ship order): 0 PIXEL 1 JARVIS 2 8B 3 ULTRON 4 MOCHI 5 ROCK LOBSTER 6 PAX 7 DUET.
 D  default (no UP/DOWN): every pilot flies its step-4 pair (PIXEL: 4,5 seen in attract before).
 P  for each pilot, cycle DOWN up to 6 times; the pairs seen must include PAX (6) or DUET (7) for every pilot, never the pilot
    itself, never the same id twice; ULTRON always has MOCHI and MOCHI always has ULTRON.
 R  a flight with PAX+DUET (or the first pair containing either) launches and keeps drawing at >= 20 fps; screenshot saved.
Last line: GATE7 PASS ... or GATE7 FAIL <why>."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from title import skip_title
os.environ.setdefault('PYSDL2_DLL_PATH', '')
from pyboy import PyBoy

rom = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(rom) or '.'
os.makedirs(out, exist_ok=True)
S = {}
for l in open(os.path.splitext(rom)[0] + '.noi'):
    p = l.split()
    if len(p) == 3 and p[0] == 'DEF' and p[1].startswith('_'): S[p[1][1:]] = int(p[2], 16)
miss = [n for n in ('wing_left', 'wing_right', 'frames_drawn', 'vbl_count') if n not in S]
if miss: print('GATE7 FAIL missing symbols: ' + ' '.join(miss)); sys.exit(1)
NAMES = ['PIXEL', 'JARVIS', '8B', 'ULTRON', 'MOCHI', 'ROCKLOBSTER', 'PAX', 'DUET', 'FRIDAY', 'DIRECTOR', 'BOB', 'KITTYSCOUT', 'CHATTY', 'DOT']
NEW = set(range(8, 14))
fails = []

def tap(pb, b, after=8):
    pb.button_press(b); pb.tick(4, False); pb.button_release(b); pb.tick(after, False)

def fly(pilot, downs, shot=None):
    pb = PyBoy(rom, window='null', cgb=True, sound_emulated=False); pb.tick(100, False); skip_title(pb, S)
    for _ in range(pilot): tap(pb, 'right')
    for _ in range(downs): tap(pb, 'down')
    tap(pb, 'a', 60)
    wl, wr = pb.memory[S['wing_left']], pb.memory[S['wing_right']]
    rd = lambda n: pb.memory[S[n]] | (pb.memory[S[n] + 1] << 8)
    f0, v0 = rd('frames_drawn'), rd('vbl_count'); pb.tick(300, shot is not None)
    f1, v1 = rd('frames_drawn'), rd('vbl_count')
    fps = ((f1 - f0) & 0xFFFF) * 60.0 / max(1, (v1 - v0) & 0xFFFF)
    if shot: pb.screen.image.convert('RGB').resize((480, 432), 0).save(os.path.join(out, shot))
    pb.stop(save=False)
    return wl, wr, fps

# D
wl, wr, _ = fly(0, 0)
print('D PIXEL default pair: %s + %s' % (NAMES[wl] if wl < 14 else wl, NAMES[wr] if wr < 14 else wr))
if {wl, wr} != {4, 5}: fails.append('D PIXEL default pair changed (%d,%d)' % (wl, wr))
# P
showcase = None
for pilot in range(6):
    pairs = []
    for d in range(10):
        wl, wr, fps = fly(pilot, d)
        pairs.append((wl, wr))
    uniq = []
    for p in pairs:
        if p not in uniq: uniq.append(p)
    print('P %-11s pairs: %s' % (NAMES[pilot], ', '.join('%s+%s' % (NAMES[a] if a < 14 else a, NAMES[b] if b < 14 else b) for a, b in uniq)))
    got = {x for p in uniq for x in p}
    if not NEW <= got: fails.append('P %s never gets %s' % (NAMES[pilot], ' '.join(NAMES[x] for x in sorted(NEW - got))))
    if not {6, 7} <= got: fails.append('P %s lost PAX or DUET' % NAMES[pilot])
    if pilot == 0: pixel_pairs = pairs
    for a, b in uniq:
        if a == b or pilot in (a, b) or a > 13 or b > 13: fails.append('P %s bad pair %d,%d' % (NAMES[pilot], a, b))
        if pilot == 3 and 4 not in (a, b): fails.append('P ULTRON without MOCHI (%d,%d)' % (a, b))
        if pilot == 4 and 3 not in (a, b): fails.append('P MOCHI without ULTRON (%d,%d)' % (a, b))
    if pilot == 0:
        for d, p in enumerate(pairs):
            if set(p) == {6, 7}: showcase = d; break
# R: fly every PIXEL pair that has a new crew member, screenshot each
done = set()
for d, (a, b) in enumerate(pixel_pairs):
    if (a, b) in done or not ({a, b} & NEW): continue
    done.add((a, b))
    wl, wr, fps = fly(0, d, 'g7_pixel_%s_%s.png' % (NAMES[a], NAMES[b]))
    print('R PIXEL with %s + %s: fps %.1f' % (NAMES[wl], NAMES[wr], fps))
    if fps < 24: fails.append('R fps %.1f with %s+%s' % (fps, NAMES[wl], NAMES[wr]))
print('GATE7 FAIL ' + '; '.join(fails) if fails else 'GATE7 PASS')
