# Moving a NES game to the Game Boy Color: lessons from Project Scroller

Written in December 2026. When a later project teaches something new, or shows that something here is wrong, change this file.

Project Scroller turns the user's own copy of *Zelda II* (NES), with the fan patch Redux applied, into a Game Boy Color ROM. It keeps the original program and translates it. [Project Seasonal](https://github.com/MrEveryDay98/project-seasonal/blob/main/docs/lessons.md) went the other way and rebuilt the first *Zelda* inside another game's engine. Read its lessons too: reading NES data, patching a Game Boy game, art, rights and publishing are covered there and not repeated here.

## Ten rules to start with

1. **If you keep the game's program, compare every update with it.** One update is one run of the NES's frame interrupt. Give both sides the same buttons and compare the game's memory byte for byte. This found nearly every fault in the game's logic.
2. **Matching memory says nothing about the picture, the sound or the smoothness.** Nearly everything the user reported was one of those three. Each needs a check of its own.
3. **Measure every frame, never only the average.** The map ran at 99.6 percent and still stuttered at every step.
4. **A flag from a check is a fault until you have proved otherwise.** One was explained away, shipped in five test builds, and then found by the user.
5. **Tables describe the program, not what the player sees.** Maps drawn from the table of room links were correct and made no sense. Load the real rooms and walk through them.
6. **Test with a dirty cartridge.** Emulators often start with battery memory full of zeros. Real ones hold leftovers and saves from older builds.
7. **Prepare a new picture out of sight, then show it in one frame.** Colours, tiles, scroll, sprites and the split of the screen must change together.
8. **Use more than one emulator, one of them strict.** The usual scripted one (PyBoy) forgives writes that SameBoy and the console ignore.
9. **Confirm that the build succeeded before you judge its picture.** Compare checksums. An old ROM looks perfectly fine.
10. **Say exactly how far a test got.** Name the build, the place it reached and what was compared. A run that had stalled was once reported as still going.

## Which method to choose

| | Translate the program (Scroller) | Rebuild in another engine (Seasonal) |
| --- | --- | --- |
| Behaviour | The original's, faults included, and it can be proved | Close, and every difference must be found by hand |
| Look and feel | The NES game on a smaller screen | A Game Boy Color game |
| Most early work | Speed, video timing and calls between banks | Reading data, art and leftover rules of the host engine |
| ROMs the user needs | One | Two |
| Adding features | Around the game: menus, maps, colour schemes, saving | Anywhere, with the engine's own parts |
| Choose it when | "The same game, on this machine" | "This game, as if made for this machine" |

Running a NES emulator on the Game Boy is not a third way: its processor is too slow for that. Code translated ahead of time reached full speed, but only after the busiest parts were improved.

## What was built

About 13,000 lines of Python, checks included. The builder makes a 2 MB ROM (108 of 128 banks used) and needs only `py65`.

| Part | What it does |
| --- | --- |
| Game | The whole program, start to credits. A bot played test build 31 to the ending: 716,712 updates, about 206 minutes of game time, 0 different. Test build 24 did the same before it |
| Screen | Full size with a camera that follows, a smaller status bar, menus laid out again for 20 columns, conversations in a box |
| Options | 24 options made from Redux's optional patches, kept in battery memory |
| Added | Pause menu with SAVE and QUIT, maps that fill in, five colour schemes, moving water, fades, softer music |
| Page | One HTML file that builds the same ROM in the browser. The ROM stays on the user's computer, and the page fetches the patch from its authors |

The user has played it in SameBoy and on a real Game Boy Color.

## The order of work that held up

1. **Translate single instructions** and test each with random registers and memory against a 6502 emulator.
2. **Find the code** by following it from its entry points, then translate it block by block.
3. **Write the runtime:** what stands in for the NES's video, controller, interrupts and cartridge chip.
4. **Get one room running, then compare it with the NES at once.** Build the comparison before adding a second scene.
5. **Measure speed in the worst scenes** and improve only what the measurements name.
6. **Lay out menus and windows** for the small screen, then sound.
7. **Enter every room and place by script.** Unread jump tables show up here as crashes.
8. **Play the whole game by bot.** Do this earlier than we did. It would have found several faults before the user.
9. **Add features last, outside the game's own code,** so that the comparison with the NES still holds.

## Translating 6502 code

- **Fixed homes for registers.** A stays in `a`, X in `c` and Y in `e`, with `b` and `d` always 0. Then `hl` is free for addresses. Flags live in high memory and are written only when later code reads them. Without that, every instruction pays for flags that nobody reads.
- **Give memory a fixed shift.** NES `$0000` lies at `$C000` and save memory `$6000` at `$A000`, so addresses can be converted by eye, in code and in tests.
- **Jump tables are the hard part.** Code reached through tables or a pushed return address is invisible to a code follower. Each missed table was a crash in one rare place: talking to a townsperson, the fourth palace's boss, six places on the map. Search for every dispatch routine and list its tables. Make an unknown target stop with a crash screen that shows the address.
- **Don't be too strict about what counts as code.** The test for "is this a routine?" refused real ones twice because of an unusual first instruction.
- **Watch the carry.** `ADC` without `CLC` depends on what ran before. One enemy was a pixel off because the runtime's dispatcher left the carry set.
- **Keep callers and callees in one bank.** Count calls in busy scenes, then let the linker place blocks by those counts. A call into another bank costs many times a plain one.
- **Rewrite by hand only the busiest routines.** There are about twenty. Each is checked against the original with hundreds of random runs, and used only if the ROM has exactly the instructions expected.
- **Apply your own fixes to the NES image before translating** (`repair` in [`options.py`](../options.py)). The comparison then runs against the repaired program and still expects zero differences.
- **Optional patches collide.** Two of Redux's overwrote code that Redux itself uses today, and freeze a NES as well. Translate every version of a changed block and choose while running.

## Living with the Game Boy Color

### Video

- **Palette and video writes in the drawing phase are lost** on the console and in SameBoy. Wait for the right phase before every write, with interrupts off, for each byte.
- **Latch everything shown together** (scroll, split, menu, sprites page) and hand it over once per frame. Keep two sprite pages. Before that, enemies flashed on the wrong side and the map broke up for a frame.
- **Hide a change until the new picture is complete.** Go black at once, build unseen, then show it. Drawing nothing while the screen is black also made loading as fast as on the NES.
- **Write only what changed.** The stutter on the map came from one colour byte that repainted over 1,000 squares instead of 16.
- **For a window over the scene, freeze the scene, draw the box off-screen and copy it at once behind the beam.** But look for writes that you hold back meanwhile. Doors that opened during a conversation were not drawn at first.
- **Never keep interrupts off for long.** The split under the status bar comes late, and the bar blinks.
- **Turning the display off gives a white flash.** Leave it on and fade instead.

### Interrupts and banks

- An interrupt that needs a ROM bank must restore the bank that is really mapped. It must also save the scratch bytes of the call routine it interrupts.
- A short routine that swaps banks can be interrupted between two writes. Decide which write comes first, and test by interrupting at every instruction.
- Stay at 2 MB with a plain MBC5 if you can. Seasonal found that flash cartridges can fail beyond 4 MB.

### Sound

- Let the game's own sound program run and translate the chip registers it writes. Compare pitch and volume as numbers, for each channel.
- **Harsh music had one main cause.** On the Game Boy a new volume is heard only when the note starts again, and that clicks. Start each note with a hardware fade at the speed the game is using, and start it again only when the two drift apart.
- Balance the channels like the NES's mixer. Silence a channel with volume 0 and leave it on, or it pops.
- Recorded sounds can play on the wave channel, refilled by a timer.
- When updates are skipped, sound orders can get lost. Run the sound program whenever an order is waiting.

### Saving

- **Give each block of added data a mark and a checksum, and check both.** Unmarked leftovers showed the user a map that was fully explored.
- **Prove that space in battery memory is free,** the third save file included. Settings first lay inside it and had to be moved.
- **Carry old settings and saves over,** and test with a file from each older layout.
- After loading, look at what the game normally sets on the way in. A lift was out of reach, and hidden places were missing from the map.

## Reading the game's data

These come on top of Seasonal's notes.

- **The palace maps went wrong twice before they were right.** The link table lists a doorway that is really a wall, links that nobody can use, and one-way "up" links that are falls. What worked was to load each real room, find its walls and holes, and check the plan against 198 room changes that the bot had made: 0 wrong.
- **Squares that look alike can differ in kind.** Brown ground was taken for lava and coloured red. Before recolouring a kind of square, see every place that uses it.
- **Colours carry information.** Sprite colours show an enemy's strength, a hit or a flash. List those uses before you add a colour scheme.
- **Unreachable parts of a map are filler.** Drawn plainly they look like a mistake, so crop or cover them.
- **Some rooms are in the data but not in the game,** and hang on the NES too. Check there before you hunt the fault.
- **The original has traps of its own.** If the Thunder spell strikes the last blow at the Thunderbird, no key appears and the player is shut in. The bot found it. Ask the user before you change what the original does, and list each change.

### Zelda II facts to keep

| Topic | Fact |
| --- | --- |
| Mode | `$0736`: 5 on the map, `$0B` in side view, 9 while loading |
| Place | `$0706` region, `$0707` kind of place, `$0561` room, `$0073`/`$0074` row and column on the map |
| Room exits | From `$6AFC`, four for each room: left, down, up, right. The value is the room × 4 + the page. Room 63 leads outside, and 0,0 means none |
| Level map | `$6000`, `$D0` bytes for each page of a room |
| Buttons | `$F7`: right 1, left 2, down 4, up 8, Start `$10`, Select `$20`, B `$40`, A `$80` |
| Chance | The random numbers move on with every update, so one extra update while loading changes all that follows |

## Testing

### Layers, each finding what the others miss

| Layer | Finds | Tool |
| --- | --- | --- |
| Single instructions, random values | Wrong translation | [`check_translate.py`](../tools/check_translate.py) |
| Every block, random memory | Wrong combinations, missed flags | [`check_blocks.py`](../tools/check_blocks.py), [`check_native.py`](../tools/check_native.py) |
| A scene against the 6502 program | Runtime faults, carry left over | [`check_state.py`](../tools/check_state.py), [`check_play.py`](../tools/check_play.py) |
| Every room, played at random | Missing tables, crashes, freezes | [`check_rooms.py`](../tools/check_rooms.py) |
| The whole game by bot | Rare states, dead ends | [`bot/`](../tools/bot) |
| Every frame timed | Stutter | [`check_smooth.py`](../tools/check_smooth.py) |
| Every frame of a change of scene, as pictures | Scrambled frames, colours late | [`run.py`](../tools/run.py) and your eyes |
| Squares and colours on screen against the NES's | Leftovers of menus, doors not drawn | Written new for each case, not kept |
| Pitch and volume of each channel | Wrong or lost notes | [`check_pitch.py`](../tools/check_pitch.py) |
| Random buttons in menus | Menus that hang | Written new, not kept |
| Battery memory full of `$FF` or noise, and old saves | Leftovers taken for data | Written new, not kept |

### The bot

Most scripted play-throughs are lists of buttons, and those break on the next build. This one searches.

- **How it works.** The 6502 program is rewritten as a small C simulator, about 149,000 updates a second. For each step ("get to room 7", "pick up the key") it starts from the build's own memory and tries thousands of short runs of buttons, going on from the most promising. The buttons it finds are then pressed on the build, and every update is compared.
- **Check the simulator first,** against a second 6502 emulator. A hidden limit on instructions in ours made some exits look impossible.
- **Life and magic are kept full.** The bot therefore tests whether the game can be finished, not how hard it is.
- **Save after each stage.** The next run goes on from there.
- **Recorded buttons fit one build only.** One extra update while loading changes the random numbers.
- **What cost the most time:** doorways taken for walls, falls that last over 80 updates, bosses with a second half, and a last boss that ends without the usual sign.

To run it on a new build:

    mkdir work; cp patched.nes work/; python3 link.py work/patched.nes work/scroller.gbc
    WORK=work python3 tools/bot/run.py            # start again to go on after the last finished stage
    python3 tools/check_smooth.py work/scroller.gbc work 1

It needs `pyboy` and a C compiler. It has finished the game on test builds 24 and 31. "No way found" at a locked door is normal; it fetches a key and comes back.

**When it stops, suspect the bot first.** On test build 31 it stopped twice, both times by its own mistake: it missed that a mini-boss had woken one update late, and it took a blow struck while falling into lava for a win, though Link lost a life and the boss started again. Look at the place in a picture, compare with the log of an earlier run, and check life counts after each fight. Limit how long it may search from one spot; ours spent two hours on a spot that had no way out.

`search.c` holds the way to run 6502 code quickly and the search itself. Those carry over to another NES game. `quest.py` and `run.py` know this game only.

### Traps in the tests

- **Waiting for a program by its name can wait forever:** the search finds the waiting command itself. Wait for its process number.
- **A hook can fire twice** when an interrupt lands on it. Count an update only if the game's own counter moved.
- **PyBoy cannot hook an address again** after the hook was removed. Leave it in.
- **PyBoy writes a battery file beside the ROM.** Delete it before each test, or give each test its own copy.
- **Setting a value by hand can set off something else.** Extra experience opened the level-up window in the middle of a test.
- **A fault may be in the original.** Do the same on the NES before you fix it.
- **Compare the right two programs.** With a repaired or patched game, the other side needs the same patch.
- **Differences you expect must be named, byte by byte.** Our own menu changes a few. Anything beyond that list is a fault.

## Bugs worth remembering

The user found most of them.

| Symptom | Cause | Lesson |
| --- | --- | --- |
| The map and its music stuttered at each step | One colour byte repainted four whole rows, and the game caught up afterwards | Time each frame. 36 freezes in 834 frames became 0 in 1,700 |
| Talking shifted the scene and drew the box in strips | The window was drawn into a scene that was still being shown | Freeze, prepare unseen, copy at once |
| Parts of a menu stayed after learning a spell | Columns were being refreshed while the spell window opened. A check had flagged those very rooms | Never explain a flag away |
| The map was fully explored on an old save | Leftover bytes in battery memory | Mark and checksum, and tests with dirty memory |
| Palace maps made no sense | Drawn from links, not from rooms | Draw what the player walks through |
| No music in a new game until the first cave | The order to start it fell into an update that skipped the sound program | Never drop orders, only drawing |
| The palace was missing from the map, colours were wrong | Writes in the drawing phase, which PyBoy allows | Check in a strict emulator |
| Saving led back to the title | The original's save menu was kept without asking what a player expects | Ask how a feature should feel before fitting the old one in |
| The page failed for the user and not for us | One of 35 downloads failed, and the page gave no reason | Retry, use a second source, show the reason, let the user add the file |
| Playing the flute opened the pause menu | Both use the same state byte | List every use of a byte before hooking it |
| Talking crashed the game | A table of routines had not been read | Check that every table is found |
| Now and then a crash in long runs | An interrupt between the two halves of a bank change | Think through each instruction of such code |
| Rarely, the screen stayed black while a place loaded | While the screen is black, updates run back to back. An interrupt just before the game's main program began its part of the loading made that go on for ever. An unrelated change moved code and turned it from never seen into 25 of 81 loads; after the fix, 0 of 104 | Load the same place at many different moments, in a strict emulator, after every change. Only repeat an update that has work to do |
| Link sank into the ground when he died | The view changed to the one of the title screen while he was still in sight | Look at every frame of dying too, beside the original |
| The Thunderbird left no key | A fault of the original | A search finds what no script would try |

## Working with the user

- **"Very slightly" is a real report.** Every remark about a slight stutter or glitch had a cause that could be measured.
- **Ask for a screenshot and the emulator's name.** Both shorten the search.
- **Say what you will change in size and shape.** "Black background for text boxes" was first built as a box over the whole screen.
- **Offer extras as a list and let them pick.** Of the ideas for more flair the user took four by number and later dropped one. Two others were built and removed again, so keep each in a file of its own.
- **Send test builds often, with a number,** and say in a few lines what to look at.
- **Publish only on their word,** and say which build is online.

## Publishing the page

- An agent could create only a private repository. The user had to make it public and switch Pages on.
- The page's address could not be opened from the agent's machine. The state of the Pages run and its commit showed that it was live.
- Test the page in a browser by script: drop the ROM, build, and compare the checksum with the command line's.
- Test it again with downloads that fail.
- Never include the patch. Check the checksum of the result instead of the input, because ROM headers differ.

## Not tested yet

- [ ] The whole game by bot on builds after test 31
- [ ] Every option through a whole game
- [ ] The page in Firefox and Safari
- [ ] mGBA and Gambatte since test build 23
- [ ] How hard the game is on the smaller screen
- [ ] Side view still loses single frames, about 20 in 620 in busy places

## Checklist for the next project

Use this with Seasonal's list.

- [ ] Method chosen with the user: translate the program, or rebuild in an engine
- [ ] Single instructions and blocks checked with random values
- [ ] Every dispatch routine and its tables listed; unknown targets stop with an address
- [ ] Comparison with the original running before the second scene
- [ ] Known differences listed byte by byte; all others count as faults
- [ ] Freezes counted frame by frame on the map, in rooms and in fights
- [ ] Each change of scene looked at frame by frame
- [ ] Checked in a strict emulator, and on the console by the user
- [ ] Tested with dirty battery memory and with saves from older builds
- [ ] Bot or script from start to credits on the build that is handed over
- [ ] Reusable test scripts moved into `tools/` before the session ends

The last point is there because most of our test scripts lived in a temporary folder and were never tidied up. Only the ones linked above were kept.

## Where things are

| What | Where |
| --- | --- |
| Each file and how to run the checks | [README](../README.md) |
| Memory in use by the runtime | The notes at the top of [`runtime.py`](../runtime.py), [`pause.py`](../pause.py), [`flair.py`](../flair.py) and [`menu.py`](../menu.py) |
| Status bar, menus and camera | [docs/screen.md](screen.md) |
| Bot | [`tools/bot/`](../tools/bot) |
| Builder page | [Live page](https://mreveryday98.github.io/project-scroller-builder/) and [its repository](https://github.com/MrEveryDay98/project-scroller-builder) |
| The sister project's lessons | [Project Seasonal](https://github.com/MrEveryDay98/project-seasonal/blob/main/docs/lessons.md) |
