#!/usr/bin/env python3
"""PIXEL step 6 gate (12-11): STAGE 2 "Sunset Run". Usage: <harness venv python> gate6.py build/flight.gbc [outdir]
Real ROM in PyBoy, buttons only.
 H  SELECT+UP on pilot select -> level 2 within 4 s; screenshot; fps per second >= 24 for 20 s (avg reported).
 C  stage 2 sky colours differ from stage 1 (view rows 40..80 colour sets overlap < 50%), and the brightest wire/ring colour
    in the view keeps contrast against the dominant sky colour (luma difference >= 60 of 255).
 F  attract: level goes 1 -> 2 after the first boss, then on to the next stage after stage 2's boss (1 on step 6-8, 3 from step 9), within 240 s; frames may pause
    only for the ~2 s stage title cards (<= 3 s per transition).
Last line: GATE6 PASS ... or GATE6 FAIL <why>."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from title import skip_title
os.environ.setdefault('PYSDL2_DLL_PATH', '')
from pyboy import PyBoy
from collections import Counter

rom = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(rom) or '.'
os.makedirs(out, exist_ok=True)
S = {}
for l in open(os.path.splitext(rom)[0] + '.noi'):
    p = l.split()
    if len(p) == 3 and p[0] == 'DEF' and p[1].startswith('_'): S[p[1][1:]] = int(p[2], 16)
miss = [n for n in ('level', 'stage', 'frames_drawn', 'vbl_count', 'bosses_beaten') if n not in S]
if miss: print('GATE6 FAIL missing symbols: ' + ' '.join(miss)); sys.exit(1)
fails = []
def boot(skip=True):
    pb = PyBoy(rom, window='null', cgb=True, sound_emulated=False); pb.tick(100, False)
    if skip: skip_title(pb, S)
    return pb
def r16(pb, n): return pb.memory[S[n]] | (pb.memory[S[n] + 1] << 8)
luma = lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
def view_colours(im):
    px = im.load(); return Counter(px[x, y] for y in range(40, 81) for x in range(8, 152))

# stage 1 reference: normal launch
pb = boot(); pb.button_press('a'); pb.tick(4, False); pb.button_release('a'); pb.tick(240, True)
s1 = pb.screen.image.convert('RGB'); s1.resize((480, 432), 0).save(os.path.join(out, 'g6_stage1.png')); c1 = view_colours(s1)
pb.stop(save=False)

# H
pb = boot(); pb.button_press('select'); pb.button_press('up'); pb.tick(4, False); pb.button_release('select'); pb.button_release('up')
lv = 0
for t in range(240):
    pb.tick(1, False); lv = pb.memory[S['level']]
    if lv == 2: break
pb.tick(200, True)
s2 = pb.screen.image.convert('RGB'); s2.resize((480, 432), 0).save(os.path.join(out, 'g6_stage2.png')); c2 = view_colours(s2)
per = []
for sec in range(20):
    f0, v0 = r16(pb, 'frames_drawn'), r16(pb, 'vbl_count'); pb.tick(60, sec % 5 == 0)
    if sec % 5 == 0: pb.screen.image.convert('RGB').resize((480, 432), 0).save(os.path.join(out, 'g6_stage2_%02d.png' % sec))
    f1, v1 = r16(pb, 'frames_drawn'), r16(pb, 'vbl_count')
    per.append(((f1 - f0) & 0xFFFF) * 60.0 / max(1, (v1 - v0) & 0xFFFF))
lv_end = pb.memory[S['level']]
pb.stop(save=False)
print('H SELECT+UP: level %d (still %d after 20 s); fps min %.1f avg %.1f' % (lv, lv_end, min(per), sum(per) / len(per)))
if lv != 2: fails.append('H SELECT+UP did not reach level 2')
if min(per) < 24: fails.append('H stage 2 fps dipped to %.1f' % min(per))

# C
k1, k2 = set(c1), set(c2)
overlap = len(k1 & k2) / max(1, len(k2))
sky = c2.most_common(1)[0][0]
brightest = max(k2, key=luma)
print('C colours: stage1 %d, stage2 %d, overlap %.0f%%; stage2 sky %s, brightest %s, luma gap %.0f' % (len(k1), len(k2), overlap * 100, sky, brightest, luma(brightest) - luma(sky)))
if overlap >= 0.5: fails.append('C stage 2 colours too close to stage 1 (%.0f%% shared)' % (overlap * 100))
if luma(brightest) - luma(sky) < 60: fails.append('C weak contrast on the stage 2 sky')

# F
pb = boot(skip=False); seq = [1]; stall = 0; lastf = r16(pb, 'frames_drawn'); launched = False
for sec in range(240):
    pb.tick(60, False)
    lv = pb.memory[S['level']]
    if lv and lv != seq[-1]: seq.append(lv)
    f = r16(pb, 'frames_drawn')
    if f != lastf: launched = True
    elif launched: stall += 1
    lastf = f
    if len(seq) >= 3: break
pb.stop(save=False)
print('F attract level sequence %s by %d s, stalls %d' % (seq, sec, stall))
if seq[:2] != [1, 2] or len(seq) < 3 or seq[2] == 2: fails.append('F attract flow %s, want 1 -> 2 -> (next stage)' % seq)
if stall > 3 * (len(seq) - 1): fails.append('F stalled %d s (title cards allow 3 s each)' % stall)
print('GATE6 FAIL ' + '; '.join(fails) if fails else 'GATE6 PASS stage2_fps_min=%.1f' % min(per))
