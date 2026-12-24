# Project Scroller

A Python program that converts the user's own NES ROM of a side-scrolling adventure, with a fan patch
applied, into a Game Boy Color ROM. Early work: only the instruction translator exists so far.

This repository holds code only: no ROMs, no game art, text or music, and no patch files.
This is an unofficial fan project, not connected with Nintendo.

## What is here

- `translate.py`: turns single 6502 instructions into Game Boy code
- `asm.py`: a small Game Boy assembler, from [project-seasonal](https://github.com/MrEveryDay98/project-seasonal)
- `tools/check_translate.py`: runs random instructions in a 6502 emulator and their translations in a
  Game Boy emulator, and compares registers, flags and memory

## Checking

    pip install py65 pyboy
    mkdir -p build
    WORK=build python3 tools/check_translate.py 0 5

## ROM needed

USA release. SHA-1 without the 16-byte file header: `11333adb723a5975e0ecca3aee8f4747aa8d2d26`
