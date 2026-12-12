#!/usr/bin/env python3
"""PIXEL step 13 gate (12-11): PAUSE (SELECT+START in flight) + full-name credits. Usage: <harness venv python> gate13.py build/flight.gbc [outdir]
Temp copy, real ROM in PyBoy with sound, buttons only.
 P  normal flight: hold SELECT, press START -> paused 1; for 3 s frames_drawn, flight_rings and the view stay frozen (the picture
    only differs from the pre-pause frame by the PAUSED text area), audio silent (int8 rms <= 0.5), music_muted unchanged.
 R  SELECT+START again -> paused 0, frames rise again, audio back, music_muted still unchanged.
 O  the other order: press START then SELECT within 2 frames -> also pauses, no mute flip.
 M  START alone in flight still toggles mute (and back).
 N  no pause on pilot select: SELECT+START there is still the recording test hook (a flight starts, paused 0).
 C  ending roll screenshots saved for a look at KITTY SCOUT / CHATTY in full (checked by eye).
Last line: GATE13 PASS ... or GATE13 FAIL <why>."""
import os, sys, shutil, tempfile
import numpy as np
os.environ.setdefault('PYSDL2_DLL_PATH', '')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from title import skip_title
from pyboy import PyBoy
from PIL import Image, ImageChops

src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(src) or '.'
os.makedirs(out, exist_ok=True)
S = {}
for l in open(os.path.splitext(src)[0] + '.noi'):
    p = l.split()
    if len(p) == 3 and p[0] == 'DEF' and p[1].startswith('_'): S[p[1][1:]] = int(p[2], 16)
need = ['paused', 'frames_drawn', 'flight_rings', 'music_muted', 'on_ending', 'on_title']
miss = [n for n in need if n not in S]
if miss: print('GATE13 FAIL missing symbols: ' + ' '.join(miss)); sys.exit(1)
fails = []
tmp = tempfile.mkdtemp(prefix='cf_gate13_'); rom = os.path.join(tmp, 'game.gbc'); shutil.copy(src, rom)
def boot():
    pb = PyBoy(rom, window='null', cgb=True, sound_emulated=True); pb.tick(100, False, True); skip_title(pb, S, True); return pb
def r16(pb, n): return pb.memory[S[n]] | (pb.memory[S[n] + 1] << 8)
def run(pb, n, rec=None):
    for _ in range(n):
        pb.tick(1, True, True)
        if rec is not None: rec.append(np.array(pb.sound.ndarray, dtype=np.int16).copy())
def rms(c): a = np.concatenate(c).astype(np.float64); return float(np.sqrt((a ** 2).mean()))
def chord(pb, first, second, gap=0):
    pb.button_press(first); run(pb, gap); pb.button_press(second); run(pb, 4); pb.button_release(second); pb.button_release(first); run(pb, 4)

pb = boot(); pb.button_press('a'); run(pb, 4); pb.button_release('a'); run(pb, 240)
mu0 = pb.memory[S['music_muted']]; before = pb.screen.image.convert('RGB')
chord(pb, 'select', 'start'); run(pb, 10)
p1 = pb.memory[S['paused']]; f0, r0 = r16(pb, 'frames_drawn'), r16(pb, 'flight_rings'); a = pb.screen.image.convert('RGB'); rec = []
run(pb, 180, rec)
f1, r1 = r16(pb, 'frames_drawn'), r16(pb, 'flight_rings'); b = pb.screen.image.convert('RGB'); mu1 = pb.memory[S['music_muted']]
b.resize((480, 432), 0).save(os.path.join(out, 'g13_paused.png'))
frozen = ImageChops.difference(a, b).getbbox() is None
r_p = rms(rec)
print('P pause: paused %d, frames %d->%d, rings %d->%d, picture frozen %s, audio rms %.1f, muted %d->%d' % (p1, f0, f1, r0, r1, frozen, r_p, mu0, mu1))
if p1 != 1: fails.append('P SELECT+START did not pause')
if f1 != f0 or r1 != r0: fails.append('P game kept running while paused')
if not frozen: fails.append('P picture changed while paused')
if r_p > 0.5: fails.append('P music not silent while paused')
if mu1 != mu0: fails.append('P pause flipped mute')
chord(pb, 'select', 'start'); rec = []
run(pb, 120, rec); p2 = pb.memory[S['paused']]; f2 = r16(pb, 'frames_drawn'); mu2 = pb.memory[S['music_muted']]
print('R resume: paused %d, frames +%d, audio rms %.1f, muted %d' % (p2, (f2 - f1) & 0xFFFF, rms(rec), mu2))
if p2 != 0 or ((f2 - f1) & 0xFFFF) < 30: fails.append('R did not resume')
if rms(rec) < 3: fails.append('R music did not come back')
if mu2 != mu0: fails.append('R resume flipped mute')
# O
chord(pb, 'start', 'select', gap=1); run(pb, 10); p3, mu3 = pb.memory[S['paused']], pb.memory[S['music_muted']]
print('O START-then-SELECT: paused %d, muted %d' % (p3, mu3))
if p3 != 1 or mu3 != mu0: fails.append('O reverse-order chord did not pause cleanly')
chord(pb, 'select', 'start'); run(pb, 30)
# M
pb.button_press('start'); run(pb, 4); pb.button_release('start'); run(pb, 30); m1 = pb.memory[S['music_muted']]
pb.button_press('start'); run(pb, 4); pb.button_release('start'); run(pb, 30); m2 = pb.memory[S['music_muted']]
print('M START alone: muted %d then %d (paused %d)' % (m1, m2, pb.memory[S['paused']]))
if m1 == mu0 or m2 != mu0: fails.append('M START alone no longer toggles mute')
if pb.memory[S['paused']]: fails.append('M START alone paused')
pb.stop(save=False)
# N
pb = boot(); chord(pb, 'select', 'start'); run(pb, 120)
pn, fn = pb.memory[S['paused']], r16(pb, 'frames_drawn'); pb.stop(save=False)
print('N SELECT+START on pilot select: paused %d, frames %d' % (pn, fn))
if pn or fn < 30: fails.append('N the pilot-select test hook broke')
# C
pb = boot(); pb.button_press('select'); pb.button_press('down'); pb.tick(4, False, True); pb.button_release('select'); pb.button_release('down')
for t in range(60 * 120):
    pb.tick(1, False, True)
    if 'on_name_entry' in S and pb.memory[S['on_name_entry']]: pb.button_press('start'); pb.tick(4, False, True); pb.button_release('start')
    if pb.memory[S['on_ending']]: break
fr = []
for k in range(50): pb.tick(24, True, True); fr.append(pb.screen.image.convert('RGB'))
pb.stop(save=False)
W = Image.new('RGB', (160 * 10, 144 * 5))
for i, f in enumerate(fr): W.paste(f, (160 * (i % 10), 144 * (i // 10)))
W.save(os.path.join(out, 'g13_ending_sheet.png'))
shutil.rmtree(tmp, ignore_errors=True)
print('GATE13 FAIL ' + '; '.join(fails) if fails else 'GATE13 PASS')
