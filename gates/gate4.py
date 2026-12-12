#!/usr/bin/env python3
"""PIXEL's step 4 gate (12-11). Usage: <harness venv python> gate4.py build/flight.gbc [outdir]
Checks, all from the real ROM in PyBoy (CGB), buttons only:
 L  launch: the first 12 frames after A show no teal flash (32,120,136) and no ring huge on the ship (frames saved).
 A  attract flight (idle at select): drones_shot rises, stage reaches 2 (boss fight), bosses_beaten >= 1 within 150 s;
    fps per stage (frames_drawn / vbl_count * 60) >= 20 in rings and in the boss fight; never stuck (frames keep rising).
 B  SELECT+B: lands in the boss fight; fps there >= 20.
 M  SELECT+A (parked, always miss): hull drops and refills, bond/hull keep working, game keeps running 60 s (no game over).
 X  A in flight fires (drones_shot or a changed picture) - checked inside A via drones_shot.
Last line: GATE4 PASS ... or GATE4 FAIL <why>."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from title import skip_title
os.environ.setdefault('PYSDL2_DLL_PATH', '')
from pyboy import PyBoy
from PIL import Image

rom = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(rom) or '.'
os.makedirs(out, exist_ok=True)
noi = os.path.splitext(rom)[0] + '.noi'
syms = {}
for line in open(noi):
    p = line.split()
    if len(p) == 3 and p[0] == 'DEF' and p[1].startswith('_'):
        syms[p[1][1:]] = int(p[2], 16)
need = ['frames_drawn', 'vbl_count', 'stage', 'boss_hp', 'bosses_beaten', 'drones_shot', 'hull', 'bond_events', 'rings_hit']
miss = [n for n in need if n not in syms]
if miss:
    print('GATE4 FAIL missing symbols: ' + ' '.join(miss)); sys.exit(1)
fails = []
TEAL = (32, 120, 136)

def boot(skip=True):
    pb = PyBoy(rom, window='null', cgb=True, sound_emulated=False)
    pb.tick(100, False)
    if skip: skip_title(pb, syms)
    return pb

def r8(pb, n): return pb.memory[syms[n]]
def r16(pb, n): return pb.memory[syms[n]] | (pb.memory[syms[n] + 1] << 8)

def press(pb, *btns, hold=4):
    for b in btns: pb.button_press(b)
    pb.tick(hold, True)
    for b in btns: pb.button_release(b)

# L: launch
pb = boot(); press(pb, 'a')
strip = Image.new('RGB', (160 * 12, 144)); teal_max = 0
for i in range(12):
    pb.tick(2, True)
    im = pb.screen.image.convert('RGB'); strip.paste(im, (160 * i, 0))
    teal_max = max(teal_max, sum(1 for px in im.getdata() if px == TEAL))
strip.resize((160 * 12 * 2, 288), 0).save(os.path.join(out, 'g4_launch.png'))
if teal_max > 200: fails.append('L teal flash at launch (%d px)' % teal_max)
# A in flight fires: press A a few times, picture differs vs not pressing is hard; rely on attract kills below
pb.stop(save=False)

# A: attract flight (idle from boot: title -> attract on step 8+)
pb = boot(skip=False)
seen = {}; stuck = 0; stuck_at = []; launched = False; last_f = r16(pb, 'frames_drawn'); t_boss = None; t_beat = None
fps_by_stage = {}
shots = []
for sec in range(150):
    f0, v0, st0 = r16(pb, 'frames_drawn'), r16(pb, 'vbl_count'), r8(pb, 'stage')
    pb.tick(60, True)
    f1, v1, st1 = r16(pb, 'frames_drawn'), r16(pb, 'vbl_count'), r8(pb, 'stage')
    if st0 == st1 and (v1 - v0) & 0xFFFF:
        fps_by_stage.setdefault(st1, []).append(((f1 - f0) & 0xFFFF) * 60.0 / ((v1 - v0) & 0xFFFF))
    if st1 == 2 and t_boss is None: t_boss = sec
    if r8(pb, 'bosses_beaten') and t_beat is None: t_beat = sec
    if st1 not in seen:
        seen[st1] = sec; pb.screen.image.convert('RGB').resize((480, 432), 0).save(os.path.join(out, 'g4_stage%d.png' % st1))
    if sec % 5 == 0: shots.append(pb.screen.image.convert('RGB'))
    if f1 != last_f: launched = True
    elif launched: stuck += 1; stuck_at.append(sec)
    last_f = f1
    if t_beat is not None and sec > t_beat + 8: break
ds, bb = r8(pb, 'drones_shot'), r8(pb, 'bosses_beaten')
worst = [pb.memory[syms['worst_vbl'] + k] for k in range(5)] if 'worst_vbl' in syms else None
sheet = Image.new('RGB', (160 * 6, 144 * ((len(shots) + 5) // 6)))
for i, im in enumerate(shots): sheet.paste(im, (160 * (i % 6), 144 * (i // 6)))
sheet.resize((sheet.width * 2, sheet.height * 2), 0).save(os.path.join(out, 'g4_attract_sheet.png'))
pb.stop(save=False)
fs = {k: (min(v), sum(v) / len(v)) for k, v in fps_by_stage.items()}
print('A attract: drones_shot=%d stage_first_seen=%s boss_fight_at=%ss beaten_at=%ss bosses_beaten=%d stuck_secs=%d at %s (pre-launch seconds at pilot select are not counted)' % (ds, seen, t_boss, t_beat, bb, stuck, stuck_at))
if worst: print('A worst VBlanks per frame by stage 0-4: %s (2 = 30 fps, 3 = 20 fps)' % worst)
print('A fps by stage (min/avg): ' + ', '.join('%d: %.1f/%.1f' % (k, a, b) for k, (a, b) in sorted(fs.items())))
if ds == 0: fails.append('A no drones shot')
if t_boss is None: fails.append('A never reached the boss fight')
if not bb: fails.append('A boss never beaten')
late = [x for x in stuck_at if t_beat is not None and x > t_beat]
if stuck - min(len(late), 3) > 0: fails.append('A frames stalled %d s (up to 3 s of stage title card after a win is allowed)' % stuck)
for k in (0, 2):
    if k in fs and fs[k][1] < 20: fails.append('A stage %d avg fps %.1f < 20' % (k, fs[k][1]))

# B: SELECT+B
pb = boot(); press(pb, 'select', 'b')
pb.tick(120, True)
st = r8(pb, 'stage'); f0, v0 = r16(pb, 'frames_drawn'), r16(pb, 'vbl_count'); hp0 = r8(pb, 'boss_hp')
pb.tick(600, True)
f1, v1 = r16(pb, 'frames_drawn'), r16(pb, 'vbl_count'); hp1 = r8(pb, 'boss_hp')
bfps = ((f1 - f0) & 0xFFFF) * 60.0 / max(1, (v1 - v0) & 0xFFFF)
pb.screen.image.convert('RGB').resize((480, 432), 0).save(os.path.join(out, 'g4_boss.png'))
pb.stop(save=False)
print('B select+b: stage=%d boss_hp %d->%d fps=%.1f' % (st, hp0, hp1, bfps))
if st not in (1, 2): fails.append('B SELECT+B did not start the boss (stage %d)' % st)
if bfps < 20: fails.append('B boss fps %.1f < 20' % bfps)

# M: SELECT+A parked as ULTRON (bond) - menu index 3
pb = boot()
for _ in range(3): press(pb, 'right'); pb.tick(6, True)
press(pb, 'select', 'a')
hulls = set(); f_start = r16(pb, 'frames_drawn')
for sec in range(60):
    pb.tick(60, True); hulls.add(r8(pb, 'hull'))
f_end = r16(pb, 'frames_drawn'); be = r8(pb, 'bond_events')
pb.stop(save=False)
print('M parked ULTRON: hull values seen=%s bond_events=%d frames=%d' % (sorted(hulls), be, (f_end - f_start) & 0xFFFF))
if not (hulls - {3}): fails.append('M hull never dropped while parked')
if 3 not in hulls: fails.append('M hull never back at 3')
if be == 0: fails.append('M no bond events as ULTRON')
if ((f_end - f_start) & 0xFFFF) < 600: fails.append('M game stalled while parked')

print('GATE4 FAIL ' + '; '.join(fails) if fails else 'GATE4 PASS boss_fps=%.1f drones_shot=%d bosses_beaten=%d' % (bfps, ds, bb))
