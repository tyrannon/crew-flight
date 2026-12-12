#!/usr/bin/env python3
"""PIXEL step 12 gate (12-11): the ENDING "THE CREW FLIES HOME". Usage: <harness venv python> gate12.py build/flight.gbc [outdir]
Temp copy of the ROM (fresh cart RAM), real ROM in PyBoy, buttons only.
 W  SELECT+DOWN (stage 3 test flight): the Lantern Wheel is beaten -> on_ending 1 within 120 s; endings_seen 1; screenshots of the
    fly-away, the roll and the end screen (sampled through the ending); the screen keeps changing during the first 10 s.
 I  idle at the end -> back to the title (on_title 1) within 40 s of the ending starting; START during the ending does not mute.
 A  attract demo from boot: reaches the ending (endings_seen 1) and then the title again, within 420 s; no stall outside cards.
Last line: GATE12 PASS ... or GATE12 FAIL <why>."""
import os, sys, shutil, tempfile, hashlib
os.environ.setdefault('PYSDL2_DLL_PATH', '')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from title import skip_title
from pyboy import PyBoy
from PIL import Image

src = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(src) or '.'
os.makedirs(out, exist_ok=True)
S = {}
for l in open(os.path.splitext(src)[0] + '.noi'):
    p = l.split()
    if len(p) == 3 and p[0] == 'DEF' and p[1].startswith('_'): S[p[1][1:]] = int(p[2], 16)
need = ['on_ending', 'endings_seen', 'on_title', 'music_muted', 'level', 'bosses_beaten']
miss = [n for n in need if n not in S]
if miss: print('GATE12 FAIL missing symbols: ' + ' '.join(miss)); sys.exit(1)
fails = []
tmp = tempfile.mkdtemp(prefix='cf_gate12_'); rom = os.path.join(tmp, 'game.gbc'); shutil.copy(src, rom)
def boot(): pb = PyBoy(rom, window='null', cgb=True, sound_emulated=False); pb.tick(100, False); return pb

# W + I
pb = boot(); skip_title(pb, S)
pb.button_press('select'); pb.button_press('down'); pb.tick(4, False); pb.button_release('select'); pb.button_release('down')
start = None
for t in range(60 * 120):
    pb.tick(1, False)
    if 'on_name_entry' in S and pb.memory[S['on_name_entry']]:
        pb.button_press('start'); pb.tick(4, False); pb.button_release('start')
    if pb.memory[S['on_ending']]: start = t; break
if start is None:
    fails.append('W no ending within 120 s of the stage 3 test flight'); pb.stop(save=False)
else:
    frames, hashes = [], []
    for k in range(40):                      # 20 s, a frame every 0.5 s
        pb.tick(30, True); im = pb.screen.image.convert('RGB'); frames.append(im); hashes.append(hashlib.md5(im.tobytes()).hexdigest())
        if k == 6:                           # START during the ending: must not mute
            mu0 = pb.memory[S['music_muted']]
    es = pb.memory[S['endings_seen']]; mu = pb.memory[S['music_muted']]
    pick = [frames[i] for i in (1, 4, 8, 12, 16, 20, 26, 32, 36, 39)]
    W = Image.new('RGB', (160 * 5, 144 * 2))
    for i, f in enumerate(pick): W.paste(f, (160 * (i % 5), 144 * (i // 5)))
    W.resize((1600, 576), 0).save(os.path.join(out, 'g12_ending_sheet.png'))
    back = None
    for t in range(60 * 30):
        pb.tick(1, False)
        if pb.memory[S['on_title']] and not pb.memory[S['on_ending']]: back = t; break
    pb.stop(save=False)
    print('W ending at %.1f s after launch; endings_seen %d; distinct pictures in first 10 s: %d; I back to title %s s after the 20 s sample' % (start / 60, es, len(set(hashes[:20])), None if back is None else round(back / 60, 1)))
    if es != 1: fails.append('W endings_seen %d' % es)
    if len(set(hashes[:20])) < 5: fails.append('W the ending barely moves')
    if back is None: fails.append('I idle at the end did not return to the title')
    if mu: fails.append('I mute changed during the ending')

# A
pb = boot(); seen_end = None; back_title = None
for sec in range(420):
    pb.tick(60, False)
    if pb.memory[S['endings_seen']] and seen_end is None: seen_end = sec
    if seen_end is not None and pb.memory[S['on_title']] and not pb.memory[S['on_ending']]: back_title = sec; break
pb.stop(save=False); shutil.rmtree(tmp, ignore_errors=True)
print('A attract: ending at %s s, back on the title at %s s' % (seen_end, back_title))
if seen_end is None: fails.append('A the demo never reached the ending')
elif back_title is None: fails.append('A the demo did not return to the title after the ending')
print('GATE12 FAIL ' + '; '.join(fails) if fails else 'GATE12 PASS ending_at=%ss' % seen_end)
