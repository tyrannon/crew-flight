#!/usr/bin/env python3
"""PIXEL step 8 gate (12-11): the TITLE SCREEN. Usage: <harness venv python> gate8.py build/flight.gbc [outdir]
Real ROM in PyBoy, sound on, buttons only.
 T  boot -> on_title == 1; title screenshot; theme playing (music_song 0, int8 rms >= 3).
 B  PRESS START blinks: the bottom third of the screen changes between samples 0.5 s apart while the logo area stays the same.
 S  START -> on_title 0 within 1 s, music_muted stays 0 (START confirms, it does not mute); then A launches a normal flight
    (frames_drawn rises).
 A  idle on the title -> attract flight starts within 15 s (on_title 0 and frames_drawn rising) with no input.
 X  art/title.png (if found next to the ROM's project) passes check_screen.py -> reported, not run here.
Last line: GATE8 PASS ... or GATE8 FAIL <why>."""
import os, sys
import numpy as np
os.environ.setdefault('PYSDL2_DLL_PATH', '')
from pyboy import PyBoy

rom = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(rom) or '.'
os.makedirs(out, exist_ok=True)
S = {}
for l in open(os.path.splitext(rom)[0] + '.noi'):
    p = l.split()
    if len(p) == 3 and p[0] == 'DEF' and p[1].startswith('_'): S[p[1][1:]] = int(p[2], 16)
miss = [n for n in ('on_title', 'music_song', 'music_muted', 'frames_drawn') if n not in S]
if miss: print('GATE8 FAIL missing symbols: ' + ' '.join(miss)); sys.exit(1)
fails = []
def boot():
    pb = PyBoy(rom, window='null', cgb=True, sound_emulated=True); pb.tick(100, False, True); return pb
def r16(pb, n): return pb.memory[S[n]] | (pb.memory[S[n] + 1] << 8)
def run(pb, n, rec=None):
    for _ in range(n):
        pb.tick(1, True, True)
        if rec is not None: rec.append(np.array(pb.sound.ndarray, dtype=np.int16).copy())

# T + B
pb = boot(); rec = []
run(pb, 120, rec)
ot = pb.memory[S['on_title']]; song = pb.memory[S['music_song']]
a = np.concatenate(rec).astype(np.float64); rms = float(np.sqrt((a ** 2).mean()))
im0 = pb.screen.image.convert('RGB'); im0.resize((480, 432), 0).save(os.path.join(out, 'g8_title.png'))
bottoms, tops = set(), set()
for k in range(6):
    run(pb, 30); im = pb.screen.image.convert('RGB')
    bottoms.add(im.crop((20, 118, 140, 130)).tobytes()); tops.add(im.crop((0, 8, 160, 64)).tobytes())
    if k == 1: im.resize((480, 432), 0).save(os.path.join(out, 'g8_title_b.png'))
print('T title: on_title=%d music_song=%d rms=%.1f; B blink: %d distinct bottom states, %d distinct logo states' % (ot, song, rms, len(bottoms), len(tops)))
if ot != 1: fails.append('T on_title is %d at boot' % ot)
if song != 0 or rms < 3: fails.append('T theme not playing on the title (song %d rms %.1f)' % (song, rms))
if len(bottoms) < 2: fails.append('B PRESS START does not blink')
# S
pb.button_press('start'); run(pb, 4); pb.button_release('start'); run(pb, 60)
ot2, mu = pb.memory[S['on_title']], pb.memory[S['music_muted']]
pb.screen.image.convert('RGB').resize((480, 432), 0).save(os.path.join(out, 'g8_after_start.png'))
pb.button_press('a'); run(pb, 4); pb.button_release('a'); run(pb, 60)
f0 = r16(pb, 'frames_drawn'); run(pb, 120); f1 = r16(pb, 'frames_drawn')
print('S START: on_title=%d music_muted=%d; A launch: frames +%d in 2 s' % (ot2, mu, (f1 - f0) & 0xFFFF))
if ot2 != 0: fails.append('S START did not leave the title')
if mu != 0: fails.append('S START on the title toggled mute')
if ((f1 - f0) & 0xFFFF) < 30: fails.append('S no flight after START then A')
pb.stop(save=False)
# A
pb = boot(); started = None; f_prev = r16(pb, 'frames_drawn')
for sec in range(20):
    run(pb, 60)
    f = r16(pb, 'frames_drawn')
    if not pb.memory[S['on_title']] and f != f_prev and started is None: started = sec
    f_prev = f
pb.stop(save=False)
print('A idle on title -> attract flight at %s s' % started)
if started is None or started > 15: fails.append('A idle did not start the attract flight within 15 s')
print('GATE8 FAIL ' + '; '.join(fails) if fails else 'GATE8 PASS attract_at=%ss' % started)
