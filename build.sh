#!/bin/bash
set -eu
# GBDK-2020: set GBDK=/path/to/gbdk, or put a gbdk/ folder (or symlink) next to this script.
GBDK="${GBDK:-./gbdk}"
mkdir -p build
export TMPDIR="$PWD/build"
python3 -B assets.py > build/art.h
"$GBDK/bin/lcc" -Wm-yC -Wm-yt0x1B -Wm-ya1 -Wm-yo8 -Wl-j -o build/flight.gbc src/*.c
