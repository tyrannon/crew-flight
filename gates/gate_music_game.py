#!/usr/bin/env python3
"""PIXEL in-game music gate (12-11). Usage: <harness venv python> gate_music_game.py build/flight.gbc [outdir]
Real game ROM in PyBoy (CGB), sound on, buttons only. Song ids: 0 theme, 1 launch, 2 arrival, 3 victory, 255 off.
 L  A at pilot select -> music_song becomes 1 (launch jingle), then 0 (theme) within 6 s; audio present in flight.
 S  START in flight -> music_muted=1 and silence (int8 rms <= 0.5); START again -> sound back. Flight keeps drawing.
 B  SELECT+B -> arrival sting (2) seen, then victory sting (3) when bosses_beaten rises, then the theme again.
 F  fps in flight with music: frames_drawn/vbl_count*60 >= 20 over 10 s.
Writes flight_music.wav. Last line: GAMEMUSIC PASS ... or GAMEMUSIC FAIL <why>."""
import os, sys, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from title import skip_title
import numpy as np
os.environ.setdefault('PYSDL2_DLL_PATH', '')
from pyboy import PyBoy

rom = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(rom) or '.'
os.makedirs(out, exist_ok=True)
S = {}
for l in open(os.path.splitext(rom)[0] + '.noi'):
    p = l.split()
    if len(p) == 3 and p[0] == 'DEF' and p[1].startswith('_'): S[p[1][1:]] = int(p[2], 16)
need = ['music_song', 'music_muted', 'music_ticks', 'frames_drawn', 'vbl_count', 'stage', 'bosses_beaten']
miss = [n for n in need if n not in S]
if miss: print('GAMEMUSIC FAIL missing symbols: ' + ' '.join(miss)); sys.exit(1)
fails = []

def boot():
    pb = PyBoy(rom, window='null', cgb=True, sound_emulated=True); pb.tick(100, False, True); skip_title(pb, S, True); return pb
def r8(pb, n): return pb.memory[S[n]]
def r16(pb, n): return pb.memory[S[n]] | (pb.memory[S[n] + 1] << 8)
def run(pb, n, rec=None, watch=None):
    for _ in range(n):
        pb.tick(1, False, True)
        if rec is not None: rec.append(np.array(pb.sound.ndarray, dtype=np.int16).copy())
        if watch is not None: watch.append(r8(pb, 'music_song'))
def rms(chunks):
    a = np.concatenate(chunks).astype(np.float64) if chunks else np.zeros(1); return float(np.sqrt((a ** 2).mean()))
def press(pb, *b, rec=None, watch=None):
    for x in b: pb.button_press(x)
    run(pb, 4, rec, watch)
    for x in b: pb.button_release(x)
    run(pb, 2, rec, watch)

# L + F + S
pb = boot(); w = []; rec = []
press(pb, 'a', watch=w)
run(pb, 360, rec, w)
seen = []
for s in w:
    if not seen or seen[-1] != s: seen.append(s)
print('L launch: song sequence %s' % seen)
if 1 not in seen: fails.append('L no launch jingle')
elif 0 not in seen[seen.index(1):]: fails.append('L jingle did not hand to the theme in 6 s')
f0, v0 = r16(pb, 'frames_drawn'), r16(pb, 'vbl_count'); fl = []
run(pb, 600, fl)
f1, v1 = r16(pb, 'frames_drawn'), r16(pb, 'vbl_count')
fps = ((f1 - f0) & 0xFFFF) * 60.0 / max(1, (v1 - v0) & 0xFFFF); r_fl = rms(fl)
a = np.concatenate(fl)
with wave.open(os.path.join(out, 'flight_music.wav'), 'wb') as wv:
    wv.setnchannels(2); wv.setsampwidth(2); wv.setframerate(pb.sound.sample_rate); wv.writeframes((a.astype(np.int16) * 256).astype('<i2').tobytes())
print('F flight: fps=%.1f audio rms=%.1f' % (fps, r_fl))
if fps < 20: fails.append('F fps %.1f < 20 with music' % fps)
if r_fl < 3: fails.append('F flight too quiet (rms %.1f)' % r_fl)
press(pb, 'start'); run(pb, 20); m = []; fm0 = r16(pb, 'frames_drawn')
run(pb, 180, m); muted = r8(pb, 'music_muted'); fm1 = r16(pb, 'frames_drawn')
press(pb, 'start'); run(pb, 20); bk = []
run(pb, 180, bk)
print('S mute: flag=%d rms=%.1f frames=%d; unmute: flag=%d rms=%.1f' % (muted, rms(m), (fm1 - fm0) & 0xFFFF, r8(pb, 'music_muted'), rms(bk)))
if muted != 1 or rms(m) > 0.5: fails.append('S START did not mute to silence')
if r8(pb, 'music_muted') != 0 or rms(bk) < 3: fails.append('S START did not unmute')
if ((fm1 - fm0) & 0xFFFF) < 40: fails.append('S flight stalled while muted')
pb.stop(save=False)

# B: boss stings
pb = boot(); w = []
press(pb, 'select', 'b', watch=w)
beaten_at = None
for t in range(60 * 40):
    run(pb, 1, watch=w)
    if r8(pb, 'bosses_beaten') and beaten_at is None: beaten_at = t
    if beaten_at is not None and t > beaten_at + 60 * 8: break
seen = []
for s in w:
    if not seen or seen[-1] != s: seen.append(s)
print('B boss: song sequence %s, beaten at %s frames' % (seen, beaten_at))
if 2 not in seen: fails.append('B no arrival sting')
if 3 not in seen: fails.append('B no victory sting')
elif 0 not in seen[seen.index(3):]: fails.append('B victory sting did not hand back to the theme')
pb.stop(save=False)
print('GAMEMUSIC FAIL ' + '; '.join(fails) if fails else 'GAMEMUSIC PASS fps=%.1f flight_rms=%.1f' % (fps, r_fl))
