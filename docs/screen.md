# Fitting a NES screen on a Game Boy Color: status bar, menus and camera

How Project Scroller shows a 256 × 240 game on a 160 × 144 screen without shrinking anything. For the project as a whole, see [the lessons](lessons.md).

## The problem

| | NES | Game Boy Color |
| --- | --- | --- |
| Pixels | 256 × 240 | 160 × 144 |
| Squares of 8 × 8 | 32 × 30 | 20 × 18 |

The Game Boy shows about 62% of the width and 60% of the height: three eighths of the picture at a time. Shrinking the art to fit would have made it unreadable. The user chose full-size graphics, with the status bar made smaller where needed.

**The rule behind everything else: the game never knows.** It still runs on a full NES screen, kept in memory, with the same positions, enemies and menus. Our code only chooses which part of that screen to show. That is why every update can still be compared with the original, and why no room, enemy or menu had to be changed.

Different kinds of screen need different answers:

| Screen | What is done |
| --- | --- |
| Side view | A camera follows Link, below a rebuilt status bar |
| Overworld | A fixed crop around the middle, because the game already keeps Link there |
| Menus | Laid out again, square by square, from tables |
| Conversations | The box alone is copied into the scene, which stands still |
| Title, Game Over, ending | A fixed crop for each, chosen by eye |

## The status bar

On the NES the bar takes the top 32 lines. At that height it would cover over a fifth of the Game Boy's screen. Ours takes 16 lines, two rows of 20 squares:

| Row | Left | Right |
| --- | --- | --- |
| 1 | Hearts, 8 squares | The three levels, 8 squares |
| 2 | Magic, 9 squares | Experience, 9 squares |

- **What went:** the words EXP and LEVEL, and the empty space. The icons and numbers explain themselves.
- **How it is built:** `hud_table` in [`runtime.py`](../runtime.py) lists 40 squares, each with its place on the NES screen. The squares are copied from there, so hearts and numbers are always what the game itself drew.
- **It has its own map.** The Game Boy has two background maps. The bar is drawn from one, at a fixed place, and the scene scrolls in the other.
- **The switch happens in the middle of a frame.** An interrupt at line 15 waits until that line is finished, then changes the map and the scroll. If interrupts are off too long the switch comes late and the bar blinks.
- **Copied in pieces.** After a change it takes eight steps of five squares, so that no frame has too much to do.
- **Some of the bar is made of sprites.** Sprites in the NES's top 32 lines are moved along with the bar. A boss's life, which the NES shows at the far left of the scene, is put at the left edge of our screen; before that it was outside the picture.

## The menus

NES menus are up to 28 squares wide and ours can be 20. Most of the difference is empty space inside the frames, so the menus are cut rather than redrawn.

[`layouts.py`](../layouts.py) holds one layout for each menu. A layout has 18 rows. Each row names a NES row and the 20 NES columns to show:

    FRAME = run(2, 20) + [29]                              # the frame: its left part, then its right corner
    DATA  = run(2, 14) + [16, 18, 20, 22, 24, 26, 29]      # name, then icon and number of each level
    KEYS  = [4] + none * 3 + list(range(6, 28, 2)) + none * 4 + [28]     # letters without the blank between each two

- **Only empty squares are left out,** and the small dash between a level's icon and its number. Print the NES screen as a grid, mark what is blank in every state of the menu, and cut there. Check with a full save as well as an empty one: the level numbers are blank until a game is saved.
- **The table works in both directions.** Cursors and icons are sprites, placed by pixel. The builder also writes the reverse list, from NES row and column to ours, and each sprite is moved by it. A cursor sits half a square above its line, so the row above a line has to lead to that line too.
- **Windows over a scene follow the scroll.** The level-up window can begin at any column, so its columns are counted from the scroll at that moment, rounded the way the game rounds it.
- **A layout stays until its menu has really closed.** Switching back as soon as the choice was made showed half a menu. The game also returns to some menus for a moment while it saves or loads.
- **The opening story was too wide to cut.** Its lines have 27 letters. They are drawn again 6 dots wide, made from the game's own font.

### When cutting was not enough

The pause menu was first shown as a cut-down window over the scene. It was cramped, and the user asked for one like other Game Boy Color games. It is now a full screen of our own ([`pause.py`](../pause.py)): the scene fades out and the menu fades in. The game's own window still opens and closes behind it, unseen, and our menu sends it the buttons. So pausing and choosing a spell are still done by the original code.

**Lesson:** cut a menu if only blanks have to go. If words have to go, build a new screen and let the old one run behind it.

### Conversations

The first version split the screen: the box at the top, the people below. The view jumped each time. The second was a black panel as wide as the screen, and the user did not want all of that covered. Now the box is 14 × 8 squares:

1. The scene stops scrolling.
2. What lies under the box is saved, and the box is prepared in memory that is not on screen.
3. The box is copied in at once, just after the screen has been drawn past that part.
4. When the talk ends, the saved squares go back. The columns there are then refreshed one a frame, in case a door opened in the meantime.

## The camera

### Side view

The camera is 160 × 128 pixels, the part below the bar. Once for each update it works out where it wants to be:

| | Rule | Limits |
| --- | --- | --- |
| Across | Link's place on the NES screen, minus 72. Minus 56 when he faces right, minus 88 when he faces left | 0 to 96 |
| Up and down | Link's height minus 64 | 32 to 104 |

- **It looks ahead.** Facing right, Link stands 56 pixels from the left edge, with 104 pixels in front of him. That matters because enemies still behave as if 256 pixels were in sight.
- **It never leaves the NES screen.** 96 is 256 minus 160. The lower limit of 32 keeps the NES's own bar out of the picture.
- **On ordinary ground it rests at 104.** The floor is then always in the same place, and the view does not bob with each small jump.
- **It moves at most 2 pixels a frame.** Turning round slides the view. The one exception is while the screen is black: then it jumps straight to its place, so a new room never opens with a slide.
- **It stops** while a window or conversation is open, and while Link dies.

The camera is added to the game's own scroll. The NES screen scrolls through the room as always, and the camera moves within that screen. Sprites are placed by taking the camera's position off theirs; whatever falls outside is left out.

New columns are copied as they come into sight, normally one at a time. If the view jumps by more than four columns, all 32 are copied again.

### Overworld and fixed screens

The game scrolls the map and keeps Link near the middle, so no camera is needed. The crop begins 48 pixels from the left, which is exactly the middle, and 56 from the top. Title, story, Game Over and the ending each have a crop of their own in the list `framing`. The title shows its upper and lower halves with separate crops, switched at line 99, because picture and text are too far apart.

## What went wrong

| What was seen | Cause | Fix |
| --- | --- | --- |
| The picture broke up for a frame at each change | Scroll, split, menu and sprites changed at different moments | `show` hands all of them over together at the end of an update |
| Enemies flashed on the wrong side | Sprites were rewritten while they were being shown | Two sprite lists: one is shown while the other is written |
| Half a menu after a level-up | The layout was dropped too early | Keep it until the game says that the window is closed |
| The save menu was too big, then the title appeared | One state of the menu had no layout | List every state a menu passes through |
| The level-up window was shifted | Its column was rounded in another way than the game does | Use the game's own rounding |
| The view slid when a talk began | The camera was moved to make room for the box | Leave the camera alone and bring the box to the scene |
| Link sank into the ground when he died | Dying is another mode of the game, and it got the title screen's crop | Keep the camera where it is in that mode |

Five of the seven have one cause: **the camera and layout are chosen by the game's mode, and modes change earlier, later or more often than the picture suggests.** Log the mode, frame by frame, through every change of scene before deciding what each one shows.

## Doing this again

1. Ask the player first: full size with a camera, or everything in sight but small?
2. Leave the game's own screen whole in memory, and only choose what to show.
3. Write down each kind of screen, and pick crop, camera or new layout for each.
4. For the bar, list what a player reads during play. Drop words before numbers.
5. For menus, make tables of rows and columns, with the way back for sprites.
6. Let the camera look ahead, limit its speed, and let it jump only while the screen is black.
7. Hand the whole picture over at one moment.
8. Check every frame of every change of scene, dying included, beside the original.

## Where things are

| What | Where |
| --- | --- |
| Menu layouts, conversation box | [`layouts.py`](../layouts.py) |
| Camera, crops, bar, the switch at line 15 | `camera`, `framing`, `hud_table` and `stat` in [`runtime.py`](../runtime.py) |
| Full-screen pause menu | [`pause.py`](../pause.py) |
| Narrow letters | [`narrow.py`](../narrow.py) |
