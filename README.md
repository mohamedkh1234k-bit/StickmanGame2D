# From Primitives to Motion: Algorithmic Stickman GAME

A **lite** 2D game in Python + PyOpenGL. The same stickman scene
as the animation version — sun, clouds, a house, trees
and a pond — but now **you play it**: walk the stickman, jump
over the rocks, collect all 8 coins, and win. Everything on
screen is drawn by **7 algorithms only**, implemented by hand.
OpenGL only shows the pixels; it draws nothing by itself.

## How to play

When the game opens you see the **start screen**: the goal in one
line, the keys, and "Press SPACE to start". Press **SPACE** (or
Enter) and you play. While you play, a short hint line under the
score always reminds you of the goal.

**Goal:** collect all **8 coins** (+10 points each). A rock costs
**1 life** — you have 3 lives. Collect every coin and you win;
lose all 3 lives and it is game over. Press **R** to play again.

- **4 coins** sit on the ground — just walk into them.
- **4 coins** float up in the air — you must **jump** to reach
  them (on the ground they are out of reach). The coins gently
  pulse (grow and shrink) so you can spot them.
- **3 rocks** sit on the ground. Touch one and you lose a life,
  get pushed back, and flash for 2 seconds (invincible while
  flashing). Jump **over** a rock and it cannot hurt you.

**The scene is a little island in the sea** (the Treasure Island
look): light-blue sky, green island with sandy ends, blue water
around it, palm trees at the edges, flowers on the grass — and the
sun still travels day → sunset → night.

## Controls

| Key | What it does |
| --- | --- |
| Space / Enter | Start the game (on the menu) |
| Left / Right arrows | Walk |
| Up arrow / Space | Jump |
| H or F1 | Show the algorithms: a label next to one example of each of the 7 algorithms (display only — it never changes the game) |
| P | Pause / resume |
| R | Restart (from any state, even win / game over) |
| S | Change the stickman size (1.0 / 1.4 / 0.7) |
| T | Mirror the stickman (reflection) |
| ESC | Exit |

## How to run

```bash
pip install -r requirements.txt   # only PyOpenGL
python test_algorithms.py         # unit tests, no window needed
python test_game.py               # game-rules tests, no window
python main.py                    # the game (opens on the start screen)
python main.py --start            # skip the menu, start playing
python main.py --start --jump     # start playing and jump at once
python main.py --labels           # start with the algorithm labels on
```

- **Windows:** `freeglut.dll` is already next to `main.py`. Just run
  `run.bat` (it makes a venv, installs, tests, then starts).
- **Linux:** `sudo apt install freeglut3-dev`, then `bash run.sh`.
- **macOS:** `brew install freeglut`, then `bash run.sh`.

## Try it in a GitHub Codespace (no install on your computer)

The repo has a `.devcontainer/` (same pattern as the Treasure
Island project): it uses Python 3.12, installs the system
FreeGLUT library + Xvfb, then installs `requirements.txt` (and
Pillow, only for taking screenshots) and runs both test files.

1. On GitHub, click **Code** > **Codespaces** > **Create codespace
   on main**, and wait for the setup to finish.
2. In the Codespace terminal, take a screenshot of the game
   (a Codespace has no desktop window, so the game is tested
   headless):

```bash
xvfb-run -a python main.py --screenshot shot.png --frames 30
```

3. To play interactively (keyboard + jumping), run it on your own
   computer instead — see above.

## The 7 algorithms — what they do, and how to explain each in 30 seconds

### 1. DDA line
**What it does:** draws a straight line between two points.
**The idea:** count how many steps the longer side needs
(`steps = max(|dx|, |dy|)`), then walk from the start to the end in
equal small steps (`x += dx/steps`, `y += dy/steps`), rounding each
step to a pixel. Simple, but it uses floats and a division per step.
**Used for:** the stickman's arms, legs and body (drawn twice, 1
pixel apart, so the lines read thick), the sun rays, the house
door, the flower stems, the coin sparkles, and the wave dashes
on the sea.
**Say in 30 seconds:** "DDA divides the line into equal steps and
walks along it — one step per pixel on the longest side."

### 2. Bresenham line
**What it does:** draws a straight line using **integers only**.
**The idea:** a decision variable (`err`) tells you at each pixel
whether to step East or North-East. No floats, no division — that is
why it is faster than DDA and the classic textbook algorithm.
**Used for:** the tree trunks (the palm
trunks are three short segments curving outwards) and the house
walls.
**Say in 30 seconds:** "Bresenham picks the next pixel with one
integer decision — no floats, no division, so it is fast."

### 3. Midpoint circle
**What it does:** draws a circle from its centre and radius.
**The idea:** test the midpoint between two candidate pixels with
`F(x, y) = x² + y² − r²`. If it is inside, go East, else go
South-East. Compute only **one octant** (1/8 of the circle) — the
other seven come free from 8-way symmetry.
**Used for:** the sun, the stickman's head and eyes, the clouds —
and every **coin** (a gold disc + a lighter inner disc + a darker
ring), the flower petals, the palm coconuts, and the round
tree canopies (three overlapping filled circles).
**Say in 30 seconds:** "We draw one eighth of the circle and mirror
it seven times — the midpoint test tells us which pixel is closer."

### 4. Midpoint ellipse
**What it does:** draws an ellipse from its centre and two radii.
**The idea:** same midpoint test as the circle, but the ellipse has
**two regions** — in region 1 the curve is flatter (step mostly in
x), in region 2 it is steeper (step mostly in y) — and 4-way
symmetry instead of 8-way.
**Used for:** the stickman's ears, the clouds, the pond, the
ground shadow under the player (a flat ellipse that
shrinks as he jumps higher), and every **rock** (a small
round boulder: a filled ellipse with a dark outline).
**Say in 30 seconds:** "Like the circle, but with two radii, two
regions, and four-way symmetry."

### 5. Cubic Hermite curve
**What it does:** draws a smooth curve through two endpoints.
**The idea:** `P(t) = h00·P0 + h10·m0 + h01·P1 + h11·m1`, for
`t` from 0 to 1. `P0` and `P1` are the endpoints; `m0` and `m1`
are the **tangent vectors** — the direction the curve leaves
`P0` and arrives at `P1`. Change a tangent, and the curve bends.
**Used for:** the stickman's smile, and the curved grass top of
the island (one Hermite curve, filled down to the island body).
**Say in 30 seconds:** "A Hermite curve is a smooth bend between
two points — the tangents at the ends decide how it bends."

### 6. Convex polygon fill (scanline)
**What it does:** fills a convex polygon (triangle, roof, …) solid.
**The idea:** go scanline by scanline (one row of pixels at a time).
A convex polygon crosses each scanline **exactly twice** — fill
every pixel between the two crossing points. That is the whole
algorithm.
**Used for:** the island body (a wide trapezoid) and its sandy
ends, the sea rectangle, the house roof, and the palm leaves.
(The tree canopies and the rocks are round now — circles and
ellipses — so they are no longer fill examples.)
**Say in 30 seconds:** "For each row, find the two edges the row
crosses and colour everything in between."

### 7. Transformations (3×3 matrices)
**What they do:** move, rotate, scale and mirror points — by hand,
with plain 3×3 matrices, no OpenGL transform calls.
**The idea:** a point is written as `(x, y, 1)` and multiplied by a
matrix. Translation adds `tx, ty`; rotation uses `cos`/`sin`;
scaling multiplies by `sx, sy`; reflection flips the sign of `x`.
Rotating about a point means: move to the origin, rotate, move back.
**Used for:** walking (translation), arm/leg swing and the sun arc
(rotation), the S key (scaling), the T key (reflection — the
stickman is mirrored across a vertical line), and the coin pulse
(scaling up and down, so the coins stand out).
**Say in 30 seconds:** "Every movement is one matrix times the
points — translate to walk, rotate to swing, scale to grow, reflect
to mirror."

## How the game works (the short version)

- **Walking:** the arrow keys set the speed (`±10` units/second);
  the position moves by translation, and the swing angle is
  `25° · sin(phase)` — the arms and legs rotate about the
  shoulder/hip by that angle, in opposite directions.
- **Jumping:** one line of physics, twice per frame:
  `vy -= GRAVITY * dt` (gravity pulls the speed down) and
  `feet_y += vy * dt` (the height follows the speed). Starting
  speed 70 with gravity 100 gives a jump about 24.5 units high
  (`70² / (2·100)`) and about 1.4 seconds in the air
  (`2·70 / 100`) — high and snappy, not floaty, so a standing
  jump under an air coin collects it, and a running jump carries
  14 units, wider than a rock's danger zone (about 9.7), so it
  can clear a rock. (With the old speed 50 the jump only carried
  10 units while the danger zone was 12.8 wide, so no jump could
  ever clear a rock.) A flat dark ellipse
  (midpoint ellipse) stays on the ground under the player as
  his shadow and shrinks as he rises, so the jump reads
  clearly. Landing sets the height back to 0.
- **Collision:** circle-circle. The player is one circle
  (centre: mid-body, radius 6). A coin is a circle of radius 2,
  a rock a circle of radius 2.5. Two circles touch when the
  distance between their centres is less than the sum of their
  radii. No square roots: the code compares **squared**
  distances.
- **Sun:** the sun's position is one point **rotated** about the
  centre of its arc; as it rises and sets, the sky colour blends
  day → sunset → night.
- **Clouds:** plain translation to the right, wrapping around.

## Project structure (7 files + the Codespace setup, that is all)

| File | What is inside |
| --- | --- |
| `algorithms.py` | The 7 algorithms — one short function each |
| `transformations.py` | 3×3 matrices: translate, rotate, scale, reflect |
| `shapes.py` | The scene + coins + rocks, built only from those algorithms |
| `game.py` | The rules: menu / playing / paused / won / lost, walk, jump, coins, rocks, score, lives, win/lose (no OpenGL) |
| `main.py` | The window, the start screen, the HUD + hint line, the H/F1 algorithm labels, the keyboard, the animation loop |
| `test_algorithms.py` | Unit tests for every algorithm and matrix |
| `test_game.py` | Tests for the game rules (collect, jump, hit, win, lose) |
| `.devcontainer/` | GitHub Codespaces setup: Python 3.12 + FreeGLUT + Xvfb, installs the game and runs the tests automatically |

## What was left out on purpose

This is the **lite** version: no flood fill / boundary fill (they
are not in the required list), no 3D, no lighting, no textures,
no platforms or enemies — just 7 algorithms, 7 files, and every
line is there to be explained.
