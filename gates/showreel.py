#!/usr/bin/env python3
"""PIXEL 12-12: clean play capture for DIRECTOR (camera moment). Real ROM in PyBoy, real sound, buttons only, no terminal.
Usage: <harness venv python> gates/showreel.py rom/crew-flight-step13.gbc outdir
Writes outdir/crew-flight-showreel.mp4 (640x576, 4x nearest, 60 fps)
and outdir/SEGMENTS.txt (cut times). Segments: title, demo drones, demo boss, pilot select + wingmen, Aurora Deep (stage 3), Lantern Wheel boss."""
import os, sys, shutil, tempfile, subprocess, wave
import numpy as np
os.environ.setdefault('PYSDL2_DLL_PATH', '')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from title import skip_title
from pyboy import PyBoy

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
S = {}
for l in open(os.path.splitext(src)[0] + '.noi'):
    p = l.split()
    if len(p) == 3 and p[0] == 'DEF' and p[1].startswith('_'): S[p[1][1:]] = int(p[2], 16)
tmp = tempfile.mkdtemp(prefix='cf_reel_'); rom = os.path.join(tmp, 'game.gbc'); shutil.copy(src, rom)
segs = []          # (name, frames list of bytes, audio int16 array)

def boot():
    pb = PyBoy(rom, window='null', cgb=True, sound_emulated=True); return pb
def skip(pb, n):
    for _ in range(n): pb.tick(1, False, True)
def rec(pb, name, n, press=None):
    """record n frames; press(i) may press/release buttons before frame i"""
    fr, au = [], []
    for i in range(n):
        if press: press(i)
        pb.tick(1, True, True)
        fr.append(np.asarray(pb.screen.image.convert('RGB')).tobytes())
        au.append(np.array(pb.sound.ndarray, dtype=np.int16) * 256)
    segs.append((name, fr, np.concatenate(au)))
    print('segment %-16s %5.1f s' % (name, n / 60))

m = lambda pb, k: pb.memory[S[k]]

# --- A: attract demo (the game plays itself) -------------------------------------------------------------------------
pb = boot(); t = 0
while not m(pb, 'on_title') and t < 600: pb.tick(1, False, True); t += 1
skip(pb, 30)
rec(pb, 'title', 240)
t = 0
while m(pb, 'on_title') and t < 60 * 20: pb.tick(1, False, True); t += 1
skip(pb, 60)                                              # top pilots / launch card pass by
ds = m(pb, 'drones_shot'); t = 0
while m(pb, 'drones_shot') == ds and t < 60 * 30: pb.tick(1, False, True); t += 1
skip(pb, 60)                                              # next wave is on its way
rec(pb, 'demo_drones', 420)
t = 0
while m(pb, 'stage') != 1 and t < 60 * 120: pb.tick(1, False, True); t += 1
skip(pb, 120)
rec(pb, 'demo_boss', 420)
pb.stop(save=False)

# --- B: a player at pilot select, picks wingmen, flies Aurora Deep ---------------------------------------------------
pb = boot(); pb.tick(100, False, True); skip_title(pb, S, True); skip(pb, 20)
def pick(i):
    if i in (60, 130): pb.button_press('down')
    if i in (64, 134): pb.button_release('down')
    if i == 200: pb.button_press('select'); pb.button_press('down')
    if i == 204: pb.button_release('select'); pb.button_release('down')
rec(pb, 'pilot_select', 230, pick)
def fire(i):
    if i % 20 == 0: pb.button_press('a')
    if i % 20 == 4: pb.button_release('a')
rec(pb, 'aurora_deep', 360, fire)
t = 0
while not (m(pb, 'stage') == 1 and m(pb, 'boss_kind') == 2) and t < 60 * 240:
    fire(t); pb.tick(1, False, True); t += 1
skip(pb, 90)
rec(pb, 'lantern_wheel', 600, fire)
pb.stop(save=False)

# --- encode ---------------------------------------------------------------------------------------------------------
cut, lines, allf, alla = 0.0, [], [], []
for name, fr, au in segs:
    lines.append('%6.2f-%6.2f  %s' % (cut, cut + len(fr) / 60, name)); cut += len(fr) / 60
    allf += fr; alla.append(au)
wav = os.path.join(tmp, 'a.wav'); a = np.concatenate(alla).astype('<i2')
with wave.open(wav, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes(a.tobytes())
mp4 = os.path.join(out, 'crew-flight-showreel.mp4')
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '160x144', '-r', '60', '-i', '-',
                       '-i', wav, '-vf', 'scale=640:576:flags=neighbor', '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p',
                       '-c:a', 'aac', '-b:a', '192k', '-shortest', mp4], stdin=subprocess.PIPE)
for f in allf: ff.stdin.write(f)
ff.stdin.close(); ff.wait()
open(os.path.join(out, 'SEGMENTS.txt'), 'w').write('\n'.join(lines) + '\n')
shutil.rmtree(tmp, ignore_errors=True)
print('\n'.join(lines)); print('REEL %s %.1f s rc=%d' % (mp4, cut, ff.returncode))
