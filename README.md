# Project Scroller

A Python program that converts the user's own NES ROM of a side-scrolling adventure, with a fan patch
applied, into a Game Boy Color ROM. Early work: menus, sound, the first area, the
overworld, fights, levelling up, dying and saving run. Fights run at full speed, and new areas load
about as fast as on the NES. Towns, houses, conversations, caves and palace rooms match the NES in the stretches tested, the first
palace's boss from start to finish. Every palace room loads and runs for a while. A program has played a whole game from start
to finish, with every update the same as on the NES. The game also runs on a real Game Boy Color.

The patch's own optional patches become options in the game: OPTIONS on the screen that chooses a game opens them, and they are kept in the
battery memory. Two of them are repaired while building, as they overwrite code that the patch uses today.

One trap of the original is repaired too (`repair` in `options.py`): when Thunder struck the last blow at the boss before the last one, it left
no key and the player was shut in. And those who teach a spell no longer rise off the ground.

This repository holds code only: no ROMs, no game art, text or music, and no patch files.
This is an unofficial fan project, not connected with Nintendo.

## What is here

- `discover.py`: finds the code in the NES program by following it from its entry points
- `translate.py`, `compiler.py`: turn 6502 code into Game Boy code
- `runtime.py`: stands in for the NES's video, controller and interrupts, and handles calls between banks
- `layouts.py`: how menus and windows are laid out on the smaller screen
- `options.py`: reads the optional patches and keeps every version of what they change; `menu.py`: their screen
- `pause.py`: the full-screen pause menu with SAVE and QUIT, and OPTIONS on the screen that chooses a game
- `worldmap.py`: the maps of the world and the palaces, drawn from the game's data, and what the player has seen of them
- `schemes.py`: the colour schemes, with colours of their own for each kind of square on the map
- `flair.py`: moving water on the map, colours of their own for flames, fairies and items, the fade when a place appears, softer flashes
- `native.py`: hand-written versions of the busiest routines; `calls.json`: how often routines call each other, so that
  the linker can keep them in one bank (`tools/count_calls.py`, `tools/costs.py`, `tools/far_calls.py`)
- `narrow.py`: draws the opening story in narrower letters, made from the game's own font
- `sound.py`: plays the NES's sound commands on the Game Boy's channels
- `samples.py`: converts the NES's recorded sounds for the wave channel and plays them
- `link.py`: packs it all into a 2 MB ROM
- `webpage.py`, `page/`, `tools/make_page.py`: a page that builds the ROM in a browser, modelled on project-seasonal's
- `asm.py`, `nescolors.py`: from [project-seasonal](https://github.com/MrEveryDay98/project-seasonal)
- `tools/`: checks, and tools for finding faults; `tools/bot/` plays the whole game by itself and compares every update
- `docs/lessons.md`: what was learned, for the next project of this kind
- `docs/screen.md`: how the NES's screen is fitted: status bar, menus and camera

## Building and checking

    python3 link.py patched.nes build/scroller.gbc [folder with the optional .ips patches]
    WORK=build python3 tools/check_translate.py 0 5
    python3 tools/check_play.py patched.nes build/scroller.gbc
    WORK=build python3 tools/check_blocks.py patched.nes 0 1
    WORK=build python3 tools/check_blocks.py patched.nes 0 1 4 patches      # every setting of every option
    python3 tools/check_native.py patched.nes build/scroller.gbc build 1000
    python3 tools/check_rooms.py patched.nes build/scroller.gbc build C 0 0 8 10     # rooms 0 to 7 of the first palaces, 10 seconds each
    python3 tools/check_settings.py patched.nes patches build/scroller.gbc build 0 12
    python3 tools/settings.py patched.nes patches build/scroller.gbc build/mix "TITLE=OLD"   # then compare mix.nes and mix.gbc
    python3 tools/check_smooth.py build/scroller.gbc build 1                         # frames without movement on the map
    WORK=build python3 tools/bot/run.py                                              # needs build/patched.nes and a C compiler
    python3 tools/check_state.py patched.nes build/scroller.gbc "300 10:S 60 10:S 60 10:A 20 10:S 60 10:S 300" "60:R 6:B 30"

The builder needs Python and `py65`; the checks also need `pyboy` and `cynes`. `patched.nes` is the ROM with the fan
patch already applied. `check_play.py` plays the same buttons on the NES and on the build and compares every update.

## The page

    python3 tools/make_page.py          # writes build/project-scroller.html

One HTML file with the whole builder in it. Drop the unpatched ROM on it; the page downloads the Redux patch from the place where its
authors publish it, checks it, and builds the same file as `link.py`. The ROM stays on the computer.

## ROM needed

USA release. SHA-1 without the 16-byte file header: `11333adb723a5975e0ecca3aee8f4747aa8d2d26`
