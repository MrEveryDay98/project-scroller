# Project Scroller

A Python program that converts the user's own NES ROM of a side-scrolling adventure, with a fan patch
applied, into a Game Boy Color ROM. Early work: the menus, the first area, the
overworld and a first fight run. There is no sound yet, fights are slower than on the NES, and the menus do not fit
the screen.

This repository holds code only: no ROMs, no game art, text or music, and no patch files.
This is an unofficial fan project, not connected with Nintendo.

## What is here

- `discover.py`: finds the code in the NES program by following it from its entry points
- `translate.py`, `compiler.py`: turn 6502 code into Game Boy code
- `runtime.py`: stands in for the NES's video, controller and interrupts, and handles calls between banks
- `link.py`: packs it all into a 2 MB ROM
- `asm.py`, `nescolors.py`: from [project-seasonal](https://github.com/MrEveryDay98/project-seasonal)
- `tools/`: checks, and tools for finding faults

## Building and checking

    python3 link.py patched.nes build/scroller.gbc
    WORK=build python3 tools/check_translate.py 0 5
    python3 tools/check_play.py patched.nes build/scroller.gbc

The builder needs Python and `py65`; the checks also need `pyboy` and `cynes`. `patched.nes` is the ROM with the fan
patch already applied. `check_play.py` plays the same buttons on the NES and on the build and compares every update.

## ROM needed

USA release. SHA-1 without the 16-byte file header: `11333adb723a5975e0ecca3aee8f4747aa8d2d26`
