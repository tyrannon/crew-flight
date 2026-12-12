#!/usr/bin/env python3
"""PIXEL step 9 gate (12-11): STAGE 3 "Aurora Deep" + serpent + Lantern Wheel. Usage: <harness venv python> gate9.py build/flight.gbc [outdir]
Real ROM in PyBoy, buttons only.
 H  SELECT+DOWN on pilot select -> level 3 within 4 s (and the wingman choice unchanged); screenshot; fps per second >= 24 for 20 s (avg reported).
 C  stage 3 sky colours differ from stages 1 AND 2 (view rows 40..80 colour sets overlap < 50%), and the brightest wire/ring colour
    in the view keeps contrast against the dominant sky colour (luma difference >= 60 of 255).
 V  serpent visible: in stage 3 (SELECT+DOWN), the colour most tied to serpent_links > 0 must be on screen in >= 80% of frames
    with links alive and <= 10% without, and keep a luma gap >= 60 from the sky.
 F  attract: level goes 1 -> 2 -> 3 -> 1 within 420 s with bosses_beaten >= 3, serpents_broken >= 1, boss_kind 2 seen; frames may pause
    only for the ~2 s stage title cards (<= 3 s per transition).
Last line: GATE9 PASS ... or GATE9 FAIL <why>."""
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
miss = [n for n in ('level', 'stage', 'frames_drawn', 'vbl_count', 'bosses_beaten', 'serpents_broken', 'boss_kind', 'wing_left', 'wing_right') if n not in S]
if miss: print('GATE9 FAIL missing symbols: ' + ' '.join(miss)); sys.exit(1)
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
s1 = pb.screen.image.convert('RGB'); s1.resize((480, 432), 0).save(os.path.join(out, 'g9_stage1.png')); c1 = view_colours(s1)
pb.stop(save=False)

# stage 2 reference via SELECT+UP
pb = boot(); pb.button_press('select'); pb.button_press('up'); pb.tick(4, False); pb.button_release('select'); pb.button_release('up')
for t in range(240):
    pb.tick(1, False)
    if pb.memory[S['level']] == 2: break
pb.tick(200, True); s2ref = pb.screen.image.convert('RGB'); c2ref = view_colours(s2ref); pb.stop(save=False)
# H
pb = boot(); w0 = (pb.memory[S['wing_left']], pb.memory[S['wing_right']])
pb.button_press('select'); pb.button_press('down'); pb.tick(4, False); pb.button_release('select'); pb.button_release('down')
lv = 0
for t in range(240):
    pb.tick(1, False); lv = pb.memory[S['level']]
    if lv == 3: break
pb.tick(200, True)
w1 = (pb.memory[S['wing_left']], pb.memory[S['wing_right']])
s2 = pb.screen.image.convert('RGB'); s2.resize((480, 432), 0).save(os.path.join(out, 'g9_stage3.png')); c2 = view_colours(s2)
per = []
for sec in range(20):
    f0, v0 = r16(pb, 'frames_drawn'), r16(pb, 'vbl_count'); pb.tick(60, sec % 5 == 0)
    if sec % 5 == 0: pb.screen.image.convert('RGB').resize((480, 432), 0).save(os.path.join(out, 'g9_stage3_%02d.png' % sec))
    f1, v1 = r16(pb, 'frames_drawn'), r16(pb, 'vbl_count')
    per.append(((f1 - f0) & 0xFFFF) * 60.0 / max(1, (v1 - v0) & 0xFFFF))
lv_end = pb.memory[S['level']]
# V: serpent visibility, continue the same stage-3 flight for 30 s (full-resolution colour counts per frame)
vis = None
if 'serpent_links' in S:
    rows = []
    for t in range(1800):
        pb.tick(1, True)
        px = pb.screen.image.convert('RGB').load()
        rows.append((pb.memory[S['serpent_links']], Counter(px[x, y] for y in range(40, 113) for x in range(8, 152))))
    alive = [c for n, c in rows if n]; base = [c for n, c in rows if not n]
    if alive and base:
        best = max(set().union(*alive), key=lambda col: sum(1 for c in alive if c[col]) / len(alive) - sum(1 for c in base if c[col]) / len(base))
        fa = sum(1 for c in alive if c[best]) / len(alive); fb = sum(1 for c in base if c[best]) / len(base)
        vis = (best, fa, fb, len(alive))
    else:
        vis = (None, 0, 0, len(alive))
pb.stop(save=False)
print('H SELECT+DOWN: level %d (still %d after 20 s); fps min %.1f avg %.1f; wings %s' % (lv, lv_end, min(per), sum(per) / len(per), w1))
if lv != 3: fails.append('H SELECT+DOWN did not reach level 3')
if set(w1) != {4, 5}: fails.append('H SELECT+DOWN flew pair %s, want the default MOCHI+ROCK LOBSTER' % (w1,))
if min(per) < 24: fails.append('H stage 3 fps dipped to %.1f' % min(per))

if vis is None: fails.append('V no serpent_links symbol')
else:
    col, fa, fb, na = vis
    print('V serpent colour %s on screen in %.0f%% of %d frames with links alive, %.0f%% of frames without' % (col, fa * 100, na, fb * 100))
    if not na: fails.append('V no serpent in 30 s of stage 3')
    elif fa < 0.8 or fb > 0.1: fails.append('V serpent not reliably visible (%.0f%% alive / %.0f%% without)' % (fa * 100, fb * 100))
    elif luma(col) - luma(c2.most_common(1)[0][0]) < 60: fails.append('V serpent colour too close to the sky')
# C
k1, k2, k0 = set(c1), set(c2), set(c2ref)
overlap = max(len(k1 & k2), len(k0 & k2)) / max(1, len(k2))
sky = c2.most_common(1)[0][0]
brightest = max(k2, key=luma)
print('C colours: stage1 %d, stage3 %d, worst overlap %.0f%%; stage2 sky %s, brightest %s, luma gap %.0f' % (len(k1), len(k2), overlap * 100, sky, brightest, luma(brightest) - luma(sky)))
if overlap >= 0.5: fails.append('C stage 2 colours too close to stage 1 (%.0f%% shared)' % (overlap * 100))
if luma(brightest) - luma(sky) < 60: fails.append('C weak contrast on the stage 3 sky')

# F
pb = boot(skip=False); seq = [1]; stall = 0; lastf = r16(pb, 'frames_drawn'); launched = False
kinds = set()
for sec in range(420):
    pb.tick(60, False)
    lv = pb.memory[S['level']]; kinds.add(pb.memory[S['boss_kind']])
    if lv and lv != seq[-1]: seq.append(lv)
    f = r16(pb, 'frames_drawn')
    if f != lastf: launched = True
    elif launched and not any(n in S and pb.memory[S[n]] for n in ('on_ending', 'on_title', 'on_name_entry')): stall += 1
    lastf = f
    if seq[-4:] == [1, 2, 3, 1]: break
bb, sb = pb.memory[S['bosses_beaten']], pb.memory[S['serpents_broken']]
pb.stop(save=False)
print('F attract level sequence %s by %d s, stalls %d, bosses_beaten %d, serpents_broken %d, boss kinds %s' % (seq, sec, stall, bb, sb, sorted(kinds)))
if seq[:4] != [1, 2, 3, 1]: fails.append('F attract flow %s, want 1 -> 2 -> 3 -> 1' % seq)
if bb < 3: fails.append('F bosses_beaten %d < 3' % bb)
if sb < 1: fails.append('F no serpent head shot in attract')
if 2 not in kinds: fails.append('F Lantern Wheel never seen')
if stall > 3 * (len(seq) - 1): fails.append('F stalled %d s (title cards allow 3 s each)' % stall)
print('GATE9 FAIL ' + '; '.join(fails) if fails else 'GATE9 PASS stage3_fps_min=%.1f' % min(per))
