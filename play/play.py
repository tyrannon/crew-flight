#!/usr/bin/env python3
"""Play a Crew Flight ROM in a PyBoy window (4x). Keys: arrows = D-pad, A = a, B = s, Start = Enter, Select = Backspace.
Close the window (or Esc) to quit. Usage: <harness venv python> play.py <rom.gbc>"""
import sys
from pyboy import PyBoy
pb = PyBoy(sys.argv[1], window='SDL2', scale=4, cgb=True, sound_emulated=False)
pb.set_emulation_speed(1)
while pb.tick():
    pass
pb.stop(save=False)
