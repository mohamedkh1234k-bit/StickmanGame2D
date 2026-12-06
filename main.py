"""
main.py — "From Primitives to Motion: Algorithmic Stickman GAME"
=======================================================================
Run:  python main.py            (a window opens, ~30 frames/second)
      python main.py --screenshot shot_game.png --frames 30
      python main.py --start --screenshot shot_game.png --frames 30
      python main.py --start --jump --screenshot shot_jump.png --frames 12
      python main.py --labels --screenshot shot_labels.png --frames 30
      python main.py --win --screenshot shot_win.png --frames 30

The game: a start screen tells you the goal in one line — collect
all 8 coins, avoid the rocks.  Walk the stickman with the arrow
keys, jump over the rocks, collect every coin, and win.  A rock
costs 1 life (3 lives).

Keyboard:
  Space / Enter  start the game (on the menu) / jump (while playing)
  Left / Right   walk            Up / Space   jump
  H / F1         show the algorithms: a label next to one example
                 of each of the 7 algorithms (does not change the game)
  P              pause / resume  R            restart (from any state)
  S              scale cycle (1.0 / 1.4 / 0.7)
  T              mirror the stickman (reflection)   ESC  exit

Every pixel on screen comes from algorithms.py; every movement
comes from the matrices in transformations.py; the rules
(score, lives, win/lose) live in game.py.  OpenGL only draws
the pixels (glBegin(GL_POINTS)) — plus the HUD text.
"""

import argparse
import math
import sys
import time

from OpenGL.GL import (
    GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT, GL_DEPTH_TEST, GL_MODELVIEW,
    GL_POINTS, GL_PROJECTION, glBegin, glClear, glClearColor, glColor3f,
    glDisable, glEnable, glEnd, glLoadIdentity, glMatrixMode, glOrtho,
    glPointSize, glRasterPos2f, glVertex2f, glViewport,
)
from OpenGL.GLUT import (
    GLUT_BITMAP_HELVETICA_18, GLUT_BITMAP_TIMES_ROMAN_24, GLUT_DEPTH,
    GLUT_DOUBLE, GLUT_KEY_DOWN, GLUT_KEY_F1, GLUT_KEY_LEFT, GLUT_KEY_RIGHT,
    GLUT_KEY_UP, GLUT_RGB, glutBitmapCharacter, glutCreateWindow,
    glutDisplayFunc, glutIgnoreKeyRepeat, glutInit, glutInitDisplayMode,
    glutInitWindowPosition, glutInitWindowSize, glutKeyboardFunc,
    glutLeaveMainLoop, glutMainLoop, glutPostRedisplay, glutReshapeFunc,
    glutSpecialFunc, glutSpecialUpFunc, glutSwapBuffers, glutTimerFunc,
)

from game import COIN_POSITIONS, GROUND_Y, ROCK_POSITIONS, Game
from shapes import build_scene
from transformations import rotate_points

WIN_W, WIN_H = 800, 600          # window size in screen pixels
WORLD_W, WORLD_H = 100, 75       # world size (the scene is 100 x 75)

game = Game()

# --- animation state (everything the keyboard can change) -------------
state = {
    "sun_angle": 60.0,    # sun position on its arc, in degrees (day sky)
    "sun_speed": 6.0,     # degrees per second
    "clouds": [(15.0, 62.0), (45.0, 66.0), (75.0, 60.0)],
    "scale_idx": 0,       # index into SCALES
    "mirrored": False,    # T key: reflection across a vertical line
    "labels": False,      # H / F1: show the algorithm labels
    "time": 0.0,          # seconds, for the coin pulse
}
SCALES = [1.0, 1.4, 0.7]         # S key cycles through these sizes
FRAMES = 0
LAST_TIME = None
ARGS = None
keys_held = set()        # 'left' / 'right' while the arrow key is down


def toggle_labels():
    """H / F1: show or hide the algorithm labels.  Display only —
    it never touches the game state."""
    state["labels"] = not state["labels"]


# ----------------------------------------------------------------------
# Sky colour: day -> sunset -> night, from the height of the sun.
# The day sky is Treasure Island's light blue; the change is kept
# subtle so the island colours still read at sunset and at night.
# ----------------------------------------------------------------------
def sky_colour(sun_y):
    """Three keyframes, blended: night (y=10), sunset (y=22), day (y=38)."""
    night = (0.10, 0.15, 0.35)
    sunset = (1.00, 0.65, 0.35)
    day = (0.53, 0.81, 0.98)     # Treasure Island sky blue

    def lerp(a, b, k):
        return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))

    if sun_y < 22:
        k = max(0.0, min(1.0, (sun_y - 10) / 12.0))
        return lerp(night, sunset, k)
    k = max(0.0, min(1.0, (sun_y - 22) / 16.0))
    return lerp(sunset, day, k)


def sun_position(angle_deg):
    """Sun on an arc: ROTATE the point (88, 6) about the centre
    (50, 6) by angle_deg — this is the rotation matrix at work."""
    return rotate_points([(88.0, 6.0)], angle_deg, 50.0, 6.0)[0]


# ----------------------------------------------------------------------
# One animation step (called every 33 ms by the timer)
# ----------------------------------------------------------------------
def update(dt):
    if game.state == "paused":
        return                     # frozen: nothing moves while paused
    state["time"] += dt            # the coin pulse keeps beating
    # --- sun: travel along its arc, bounce back at the ends ----------
    state["sun_angle"] += state["sun_speed"] * dt
    if state["sun_angle"] > 165:
        state["sun_angle"] = 165
        state["sun_speed"] = -abs(state["sun_speed"])
    if state["sun_angle"] < 15:
        state["sun_angle"] = 15
        state["sun_speed"] = abs(state["sun_speed"])
    # --- clouds: drift right (translation), wrap around --------------
    state["clouds"] = [((x + 2.0 * dt) % 110 - 5, y)
                       for x, y in state["clouds"]]
    # --- the game itself: walk, jump, coins, rocks, win/lose --------
    # (in the menu the game is frozen — the island still lives)
    game.update(dt, keys_held)


def current_scene():
    """Collect the full pixel scene for this frame."""
    sun_x, sun_y = sun_position(state["sun_angle"])
    swing = 25.0 * math.sin(game.phase)   # limb swing while walking
    # flashing invincibility: hide the stickman every other frame
    show = not (game.invincible > 0 and FRAMES % 2 == 0)
    # the coins pulse: a gentle scale, 1.0 -> 1.18 and back
    coins = []
    for i, (x, y) in enumerate(COIN_POSITIONS):
        if i in game.taken:
            continue
        pulse = 1.0 + 0.18 * math.sin(state["time"] * 4.0 + i * 0.7)
        coins.append((x, y, pulse))
    scene = build_scene({
        "stick_x": game.player_x,
        "stick_y": game.feet_y,
        "swing": swing,
        "scale": SCALES[state["scale_idx"]],
        "mirrored": state["mirrored"],
        "sun_x": int(round(sun_x)),
        "sun_y": int(round(sun_y)),
        "clouds": [(int(round(x)), int(round(y)))
                   for x, y in state["clouds"]],
        "coins": coins,
        "rocks": ROCK_POSITIONS,
        "show_stickman": show,
    })
    return scene, sun_x, sun_y


# ----------------------------------------------------------------------
# Text — GLUT bitmap font.  draw_text works in whatever projection
# is active (world coordinates in the scene, screen pixels in the HUD).
# ----------------------------------------------------------------------
def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    glRasterPos2f(float(x), float(y))
    for ch in text:
        glutBitmapCharacter(font, ord(ch))


def draw_label(x, y, text):
    """One algorithm label, in world coordinates: white shadow
    under dark text, so it reads on sky and on grass alike."""
    glColor3f(1.0, 1.0, 1.0)
    draw_text(x + 0.5, y - 0.5, text)
    glColor3f(0.05, 0.05, 0.05)
    draw_text(x, y, text)


def draw_labels(sun_x, sun_y):
    """The algorithms view (H / F1): one short label next to one
    example of each algorithm.  Display only — no gameplay."""
    px = game.player_x
    py = GROUND_Y + game.feet_y
    draw_label(px - 16, py + 17, "DDA line")            # a stickman arm
    draw_label(px - 24, py + 22, "Hermite curve")       # the smile
    draw_label(px + 8, py + 4, "Transformation")        # the stickman
    draw_label(26, 21, "Bresenham line")                # the tree trunk
    draw_label(sun_x - 9, sun_y + 7, "Midpoint circle")  # the sun
    draw_label(13, 17, "Midpoint ellipse")              # the pond
    draw_label(70, 32, "Convex polygon fill")            # the house roof


def draw_menu():
    """Start screen: the goal in one line, the keys, press SPACE."""
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(0, WIN_W, 0, WIN_H, -1, 1)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glDisable(GL_DEPTH_TEST)
    glColor3f(0.05, 0.05, 0.05)
    draw_text(WIN_W // 2 - 105, 480, "STICKMAN GAME",
              GLUT_BITMAP_TIMES_ROMAN_24)
    draw_text(WIN_W // 2 - 175, 432,
              "Collect all 8 coins. Avoid the rocks!")
    draw_text(WIN_W // 2 - 160, 382,
              "Arrows = walk     Up / Space = jump")
    draw_text(WIN_W // 2 - 185, 352,
              "P = pause     R = restart     H = show algorithms")
    draw_text(WIN_W // 2 - 125, 300, "Press SPACE to start",
              GLUT_BITMAP_TIMES_ROMAN_24)


def draw_hud(sun_y):
    """HUD in screen pixels (origin bottom-left).  Dark text on a
    bright sky, white text at night."""
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(0, WIN_W, 0, WIN_H, -1, 1)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glDisable(GL_DEPTH_TEST)
    if sun_y < 16:                   # night sky -> white text
        glColor3f(1.0, 1.0, 1.0)
    else:
        glColor3f(0.05, 0.05, 0.05)
    if game.state == "menu":
        draw_menu()
        return
    draw_text(12, WIN_H - 28,
              f"Score: {game.score}    Coins: {game.coins_collected}/8"
              f"    Lives: {game.lives}")
    if game.state == "playing":
        # the hint line: the goal, always visible just under the score
        draw_text(12, WIN_H - 52,
                  "Goal: collect 8 coins - jump with Up/Space,"
                  " avoid the rocks - H: show algorithms")
    elif game.state == "paused":
        draw_text(WIN_W // 2 - 130, WIN_H // 2 + 40,
                  "PAUSED - press P to continue",
                  GLUT_BITMAP_TIMES_ROMAN_24)
    elif game.state == "won":
        draw_text(WIN_W // 2 - 90, WIN_H // 2 + 40, "YOU WIN!",
                  GLUT_BITMAP_TIMES_ROMAN_24)
        draw_text(WIN_W // 2 - 150, WIN_H // 2,
                  f"Final score: {game.score}   -   press R to play again")
    elif game.state == "lost":
        draw_text(WIN_W // 2 - 110, WIN_H // 2 + 40, "GAME OVER",
                  GLUT_BITMAP_TIMES_ROMAN_24)
        draw_text(WIN_W // 2 - 130, WIN_H // 2,
                  "Out of lives - press R to try again")


# ----------------------------------------------------------------------
# GLUT callbacks
# ----------------------------------------------------------------------
def display():
    global FRAMES
    scene, sun_x, sun_y = current_scene()
    glClearColor(*sky_colour(sun_y), 1.0)     # sky: day/sunset/night
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    # world projection (the HUD changes it to screen pixels below,
    # so reset it every frame before drawing the scene)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(0, WORLD_W, 0, WORLD_H, -1, 1)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glPointSize(7.0)
    for colour, points in scene:
        glColor3f(*colour)
        glBegin(GL_POINTS)
        for x, y in points:
            glVertex2f(float(x), float(y))
        glEnd()
    if state["labels"] and game.state != "menu":
        draw_labels(sun_x, sun_y)   # labels only while playing:
    # on the menu they would sit on top of the start-screen text
    draw_hud(sun_y)
    glutSwapBuffers()
    FRAMES += 1
    if ARGS and ARGS.screenshot and FRAMES >= ARGS.frames:
        save_screenshot(ARGS.screenshot)
        print(f"saved {ARGS.screenshot} after {FRAMES} frames", flush=True)
        try:
            glutLeaveMainLoop()
        except Exception:
            pass


def save_screenshot(path):
    from PIL import Image
    from OpenGL.GL import glReadPixels, GL_RGB, GL_UNSIGNED_BYTE
    from OpenGL.GLUT import glutGet, GLUT_WINDOW_WIDTH, GLUT_WINDOW_HEIGHT
    w, h = glutGet(GLUT_WINDOW_WIDTH), glutGet(GLUT_WINDOW_HEIGHT)
    data = glReadPixels(0, 0, w, h, GL_RGB, GL_UNSIGNED_BYTE)
    img = Image.frombytes("RGB", (w, h), data)
    img = img.transpose(Image.FLIP_TOP_BOTTOM)
    img.save(path)


def timer(_value):
    global LAST_TIME
    now = time.time()
    dt = 0.033 if LAST_TIME is None else min(0.05, now - LAST_TIME)
    LAST_TIME = now
    update(dt)
    glutPostRedisplay()
    glutTimerFunc(33, timer, 0)               # ~30 frames per second


def keyboard(key, _x, _y):
    k = key.decode("utf-8", errors="ignore").lower() \
        if isinstance(key, bytes) else str(key).lower()
    if k == " ":                              # Space: start / jump
        if game.state == "menu":
            game.start()
        else:
            game.jump()
    elif k in ("\r", "\n"):                   # Enter: start from the menu
        game.start()
    elif k == "h":
        toggle_labels()
    elif k == "p":
        game.toggle_pause()
    elif k == "r":
        reset()
    elif k == "s":
        state["scale_idx"] = (state["scale_idx"] + 1) % len(SCALES)
    elif k == "t":
        state["mirrored"] = not state["mirrored"]
    elif k == "\x1b":                         # ESC
        try:
            glutLeaveMainLoop()
        except Exception:
            pass
        sys.exit(0)
    glutPostRedisplay()


def special(key, _x, _y):
    """Arrow keys: Left/Right walk (held), Up jumps; F1 = labels."""
    if key == GLUT_KEY_LEFT:
        keys_held.add("left")
    elif key == GLUT_KEY_RIGHT:
        keys_held.add("right")
    elif key == GLUT_KEY_UP:
        game.jump()
    elif key == GLUT_KEY_F1:
        toggle_labels()
    glutPostRedisplay()


def special_up(key, _x, _y):
    """Arrow released: stop walking that way."""
    if key == GLUT_KEY_LEFT:
        keys_held.discard("left")
    elif key == GLUT_KEY_RIGHT:
        keys_held.discard("right")
    glutPostRedisplay()


def reshape(w, h):
    glViewport(0, 0, w, h)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(0, WORLD_W, 0, WORLD_H, -1, 1)   # world 100 x 75
    glMatrixMode(GL_MODELVIEW)


def reset():
    """R: back to a fresh game, straight into play."""
    game.reset()
    game.start()
    keys_held.clear()
    state.update({
        "sun_angle": 60.0,
        "sun_speed": 6.0,
        "clouds": [(15.0, 62.0), (45.0, 66.0), (75.0, 60.0)],
        "scale_idx": 0, "mirrored": False,
    })


# ----------------------------------------------------------------------
def main():
    global ARGS
    ap = argparse.ArgumentParser(
        description="From Primitives to Motion: Algorithmic Stickman Game")
    ap.add_argument("--screenshot", help="save a PNG after --frames frames")
    ap.add_argument("--frames", type=int, default=30)
    ap.add_argument("--win", action="store_true",
                    help="start with all coins collected (win screen)")
    ap.add_argument("--start", action="store_true",
                    help="skip the menu and start playing at once")
    ap.add_argument("--jump", action="store_true",
                    help="start playing and jump at once (for screenshots "
                    "of the jump — the shadow shrinks as he rises)")
    ap.add_argument("--labels", action="store_true",
                    help="show the algorithm labels (H / F1 view)")
    ARGS = ap.parse_args()
    if ARGS.win:
        game.debug_win()
    if ARGS.start:
        game.start()
    if ARGS.jump:
        game.start()
        game.jump()
    if ARGS.labels:
        state["labels"] = True

    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(WIN_W, WIN_H)
    glutInitWindowPosition(100, 50)
    glutCreateWindow(b"Stickman Game - From Primitives to Motion")
    glDisable(GL_DEPTH_TEST)                  # 2D scene: no depth needed
    glutIgnoreKeyRepeat(1)    # holding a key must not re-trigger jumps

    glutDisplayFunc(display)
    glutReshapeFunc(reshape)
    glutKeyboardFunc(keyboard)
    glutSpecialFunc(special)
    glutSpecialUpFunc(special_up)
    glutTimerFunc(33, timer, 0)
    glutMainLoop()
    if ARGS and ARGS.screenshot:
        sys.exit(0)


if __name__ == "__main__":
    main()
