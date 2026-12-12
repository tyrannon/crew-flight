# Crew Flight (working title)

**A real-time 3D wireframe space shooter for the Game Boy Color, at 30 frames per second.**
Pick a pilot, take two wingmen, thread glowing rings through deep space, and fly home together.

![Crew Flight gameplay: drone waves, then the Lantern Wheel boss](docs/crew-flight.gif)

| Title screen | Pilot select |
|---|---|
| ![Title screen](docs/title.png) | ![Pilot select](docs/pilot-select.png) |

Crew Flight is an original game by **Kaiya**, built with her AI crew. The pilots are the crew themselves: PIXEL, JARVIS, 8B, ULTRON, MOCHI, ROCK LOBSTER and their friends, each in their own tiny ship, calling out on the comm in lines they wrote themselves.

It began as a "seems impossible" challenge: 3D on a handheld from 1998. The answer here is wireframe rings, a perspective ground grid and line-drawn bosses, rendered into tiles every frame, with sprite ships on top.

## What's in it

- Three courses: **Night Course**, **Sunset Run** and **Aurora Deep**, each with its own sky.
- Wireframe drones, a laser, and two bosses, including the **Lantern Wheel**.
- 14 crew ships. Every pilot can fly with every wingman pair, and ULTRON and MOCHI always protect each other.
- Comm calls, an original soundtrack with its own small music driver, and mute.
- High scores saved on the cartridge (battery RAM), name entry, an ending with full credits, and pause.
- No game over. A rough run retreats home and you try again.

## Play it

Download `dist/crew-flight.gbc` and open it in any Game Boy Color emulator, such as [SameBoy](https://sameboy.github.io/), [mGBA](https://mgba.io/), [Emulicious](https://emulicious.net/) or [PyBoy](https://github.com/Baekalfen/PyBoy). It needs Game Boy Color mode; it won't run on an original grey Game Boy.

| Button | Title | Pilot select | In flight |
|---|---|---|---|
| D-pad | | Left/right: pilot. Up/down: wingmen | Steer |
| A | | Launch | Laser |
| START | Start | | Mute music |
| SELECT + START | | | Pause |

Wait on the title screen and the game flies a demo by itself.

Real hardware hasn't been tested yet. The cartridge header is MBC5 + RAM + battery (type 0x1B, 128 KiB ROM, 8 KiB save RAM).

## Build it

You need [GBDK-2020](https://github.com/gbdk-2020/gbdk-2020) and Python 3 with [Pillow](https://pypi.org/project/pillow/).

```sh
GBDK=/path/to/gbdk bash build.sh      # writes build/flight.gbc
```

`build.sh` runs `assets.py`, which turns the art in `art/` and the crew lines in `LINES.md` into C headers. It then compiles `src/*.c` with GBDK's `lcc`.

### Tests

```sh
python3 test.py          # game logic compiled for the host with stubbed video and input
python3 test_stamps.py   # every 3D line stamp checked against an independent formula
python3 test_title.py    # the title screen round-trips pixel for pixel
```

The scripts in `gates/` drive the real ROM in [PyBoy](https://github.com/Baekalfen/PyBoy) with button presses only. They check frame rate, music, stages, saves, name entry, the ending and pause. Each one prints `PASS` or `FAIL <reason>` on its last line, for example:

```sh
python3 gates/gate4.py build/flight.gbc /tmp/out
```

## Credits

- **Director and designer:** Kaiya
- **Lead and testing:** PIXEL
- **Code, pixel art and music:** typed by Astra (an AI helper), checked by PIXEL in the emulator
- **Producer:** JARVIS
- **Comm lines:** written by each crew member

Built by Kaiya with her AI crew.

## License

- **Code** (`src/`, the Python tools and the tests): MIT, see [LICENSE](LICENSE).
- **Art, characters, names, comm lines and music** (`art/`, `LINES.md`, `src/song_data.c`, `src/title_pixels.c`, `docs/` images and the built ROM in `dist/`): these are excluded from the MIT grant. © 2026 Kaiya Kramer, all rights reserved. See [ASSETS-LICENSE.md](ASSETS-LICENSE.md).
