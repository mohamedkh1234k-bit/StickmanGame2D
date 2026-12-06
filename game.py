"""
game.py — game state and rules (no OpenGL in here)
==================================================
The Game owns the player, the coins and the rocks, and advances
everything by delta time (dt) each frame:

    update(dt, keys):
        1. walk left/right (arrows)
        2. gravity: the jump rises, then falls back to the ground
        3. collect coins by touching them (circle-circle collision)
        4. rocks hurt: -1 life + 2 seconds of invincibility
        5. win check: all 8 coins -> "won" ; 0 lives -> "lost"

Physics, in one line each (easy to explain):
    vy -= GRAVITY * dt      # gravity pulls the jump speed down
    feet_y += vy * dt       # the height follows the speed

Jump over a rock, in numbers: the jump lasts 2*70/100 = 1.4 s,
so walking (10 units/s) it carries you 14 units — wider than a
rock's danger zone (about 9.7 units), so a jump started a few
units before a rock lands safely past it.  (Before this fix the
jump only carried 10 units while the danger zone was 12.8 wide,
so NO jump could ever clear a rock — every jump failed.)

Collision is circle-circle: two circles touch when the distance
between their centres is less than the sum of their radii.
The player is one circle: centre (x, ground + feet + 10), radius 6.
A coin is a circle of radius 2, a rock a circle of radius 2.5
(a little smaller than the drawn boulder, so the hit is forgiving).

States: 'menu' | 'playing' | 'paused' | 'won' | 'lost'.  The game
opens on the menu; SPACE (or Enter) starts it.  R restarts from
any state (straight back into play).  P pauses.  Space / Up arrow
jumps (only while playing).
"""

import math

GROUND_Y = 12            # the ground line, same as in shapes.py
WALK_SPEED = 10.0        # world units per second
GRAVITY = 100.0          # pull-down, units per second squared
JUMP_V = 70.0            # starting jump speed -> height ~24.5, air ~1.4 s
PLAYER_R = 6.0           # player collision circle radius
COIN_R = 2.0             # coin collision circle radius
ROCK_R = 2.5             # rock collision circle radius (was 3.5: too wide)
COLLECT_DIST = PLAYER_R + COIN_R    # 8.0
HIT_DIST = PLAYER_R + ROCK_R        # 9.5
INVINCIBLE_TIME = 2.0    # seconds of flashing safety after a hit

START_X = 56.0
MIN_X, MAX_X = 5.0, 95.0

# 8 coins: 4 on the ground (walk into them), 4 up in the air
# (you must jump — on the ground they are out of reach).
COIN_POSITIONS = [
    (18, 19), (30, 19), (46, 19), (66, 19),     # ground coins
    (38, 31), (50, 31), (76, 31), (90, 31),     # air coins (jump!)
]
ROCK_POSITIONS = [24, 48, 70]        # x of each rock, on the ground
ROCK_CENTER_Y = 15.0                # centre of the rock circle
MAX_LIVES = 3


def _dist2(ax, ay, bx, by):
    """Squared distance — no square root needed for a comparison."""
    return (ax - bx) ** 2 + (ay - by) ** 2


class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.player_x = START_X
        self.feet_y = 0.0        # height of the feet above the ground
        self.vy = 0.0            # vertical speed (0 = standing still)
        self.on_ground = True
        self.phase = 0.0         # walking phase -> limb swing = sin(phase)
        self.score = 0
        self.coins_collected = 0
        self.taken = set()       # indices of collected coins
        self.lives = MAX_LIVES
        self.invincible = 0.0    # seconds of flashing safety left
        self.state = "menu"      # menu | playing | paused | won | lost

    def start(self):
        """SPACE / Enter on the menu: start playing."""
        if self.state == "menu":
            self.state = "playing"

    @property
    def player_center(self):
        """Centre of the player collision circle (mid-body)."""
        return (self.player_x, GROUND_Y + self.feet_y + 10.0)

    def jump(self):
        """Space / Up arrow: jump, but only while standing on the ground."""
        if self.state == "playing" and self.on_ground:
            self.vy = JUMP_V
            self.on_ground = False

    def toggle_pause(self):
        if self.state == "playing":
            self.state = "paused"
        elif self.state == "paused":
            self.state = "playing"

    def update(self, dt, keys):
        """One frame.  keys is a set with 'left' / 'right' if held."""
        if self.state != "playing":
            return

        # --- walk (translation): arrows set the speed ----------------
        vx = 0.0
        if "left" in keys:
            vx -= WALK_SPEED
        if "right" in keys:
            vx += WALK_SPEED
        self.player_x += vx * dt
        self.player_x = max(MIN_X, min(MAX_X, self.player_x))
        if vx != 0.0:
            self.phase += dt * 8.0     # legs swing only while walking

        # --- jump physics: gravity pulls vy down, feet follow vy -----
        if not self.on_ground:
            self.vy -= GRAVITY * dt
            self.feet_y += self.vy * dt
            if self.feet_y <= 0.0:     # landed back on the ground
                self.feet_y = 0.0
                self.vy = 0.0
                self.on_ground = True

        # --- invincibility timer --------------------------------------
        if self.invincible > 0.0:
            self.invincible -= dt

        cx, cy = self.player_center

        # --- coins: circle-circle collision, +10 points each ----------
        for i, (x, y) in enumerate(COIN_POSITIONS):
            if i in self.taken:
                continue
            if _dist2(cx, cy, x, y) < COLLECT_DIST ** 2:
                self.taken.add(i)
                self.coins_collected += 1
                self.score += 10
        if self.coins_collected >= len(COIN_POSITIONS):
            self.state = "won"
            return

        # --- rocks: circle-circle collision, -1 life ------------------
        if self.invincible <= 0.0:
            for x in ROCK_POSITIONS:
                if _dist2(cx, cy, x, ROCK_CENTER_Y) < HIT_DIST ** 2:
                    self.lives -= 1
                    self.invincible = INVINCIBLE_TIME
                    # push the player away from the rock, so the next
                    # hit cannot happen in the same step
                    if cx >= x:
                        self.player_x = min(MAX_X, self.player_x + 6.0)
                    else:
                        self.player_x = max(MIN_X, self.player_x - 6.0)
                    if self.lives <= 0:
                        self.state = "lost"
                    break

    def debug_win(self):
        """For screenshots: start with every coin already collected."""
        self.taken = set(range(len(COIN_POSITIONS)))
        self.coins_collected = len(COIN_POSITIONS)
        self.score = 10 * len(COIN_POSITIONS)
        self.state = "won"
