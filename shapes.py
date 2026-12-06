"""
shapes.py — the scene, built ONLY from the 7 algorithms
=======================================================
World: 100 x 75, ground at y = 12.  Every object below is made
of pixels returned by algorithms.py, moved around with the
matrices of transformations.py.  OpenGL only draws the pixels.

The scene is a small island in the sea (like Treasure Island):
light-blue sky, the green island with sandy ends sitting in blue
water, palm trees at the edges, and the stickman walking on the
grass.  The sun still travels day -> sunset -> night.

Where each algorithm is used (so you can point at it):
  DDA line            stickman arms/legs/body, sun rays, house door,
                      flower stems, coin sparkles, wave dashes
  Bresenham line      tree trunks (incl. palm trunks),
                      house walls
  Midpoint circle     sun, stickman head + eyes, clouds, coins,
                      palm coconuts, round tree canopies
  Midpoint ellipse    stickman ears, clouds, pond, ground shadow,
                      rocks
  Hermite curve       stickman smile, curved grass top of the island
  Convex polygon fill island body, sand ends,
                      house roof, palm leaves
  Transformations     walking (translate), limb swing + sun arc (rotate),
                      S-key size (scale), T-key mirror (reflect),
                      coin pulse (scale)
Coins: gold disc (midpoint circle) + lighter inner disc + darker
ring + 4 sparkle lines — the game's collectables.
Rocks: round boulders — filled ellipse (midpoint ellipse)
+ dark outline + light spot — the game's hazards.
"""

import math

from algorithms import (
    bresenham_line, convex_polygon_fill, dda_line, filled_circle,
    filled_ellipse, hermite_curve, midpoint_circle, midpoint_ellipse,
)
from transformations import (
    reflect_points, rotate_points, scale_points, translate_points,
)

GROUND_Y = 12

# colours (r, g, b) — the island palette, like Treasure Island --------
C_SKY_DAY = (0.53, 0.81, 0.98)       # light sky blue (in main.py)
C_OCEAN = (0.10, 0.35, 0.75)         # blue sea around the island
C_WAVE = (0.85, 0.92, 1.00)          # white wave dashes on the water
C_GRASS = (0.25, 0.62, 0.25)         # bright green grass top
C_ISLAND = (0.16, 0.45, 0.18)        # darker green island body
C_SAND = (0.85, 0.75, 0.45)          # sandy beach at the island ends
C_HOUSE = (0.85, 0.65, 0.40)
C_ROOF = (0.70, 0.25, 0.20)
C_DOOR = (0.45, 0.28, 0.12)
C_TRUNK = (0.45, 0.28, 0.12)
C_TREE = (0.15, 0.55, 0.20)
C_TREE_LIGHT = (0.35, 0.75, 0.30)    # leaf highlight on the canopy
C_PALM = (0.20, 0.68, 0.28)
C_POND = (0.30, 0.60, 0.90)
C_SUN = (1.00, 0.85, 0.20)
C_CLOUD = (1.00, 1.00, 1.00)
C_MAN = (0.08, 0.08, 0.08)
C_COIN = (1.00, 0.80, 0.10)          # gold
C_COIN_LIGHT = (1.00, 0.92, 0.45)    # lighter gold, inner disc
C_COIN_EDGE = (0.70, 0.50, 0.05)
C_SPARKLE = (1.00, 0.95, 0.60)
C_ROCK = (0.45, 0.45, 0.48)          # grey
C_ROCK_EDGE = (0.25, 0.25, 0.28)
C_ROCK_TOP = (0.72, 0.72, 0.75)      # light edge where the sun hits
C_FLOWER = (1.00, 0.45, 0.65)        # pink petals
C_FLOWER_CENTRE = (1.00, 0.85, 0.20)
C_STEM = (0.15, 0.50, 0.15)
C_SHADOW = (0.10, 0.20, 0.10)        # dark green ground shadow


# ----------------------------------------------------------------------
# The island in the sea
# ----------------------------------------------------------------------
def ocean_points():
    """The sea: a blue rectangle (convex-polygon fill) with a few
    short white wave dashes (DDA lines) on its surface."""
    out = [(C_OCEAN,
            sorted(convex_polygon_fill([(0, 0), (100, 0),
                                        (100, 6), (0, 6)])))]
    waves = []
    for x0 in (12, 38, 62, 86):
        waves += dda_line(x0, 4, x0 + 6, 4)
    out.append((C_WAVE, waves))
    return out


def island_points():
    """The island: darker-green body (convex trapezoid), sandy
    quads at the two ends, and a bright grass top whose edge
    is ONE Hermite curve, filled down to the body."""
    out = []
    # body: a wide trapezoid, wider at the water line
    body = [(0, 12), (8, 5), (92, 5), (100, 12)]
    out.append((C_ISLAND, sorted(convex_polygon_fill(body))))
    # sand at the left and right ends, where the island meets the sea
    out.append((C_SAND, sorted(convex_polygon_fill(
        [(0, 12), (10, 12), (9, 5), (0, 5)]))))
    out.append((C_SAND, sorted(convex_polygon_fill(
        [(100, 12), (90, 12), (91, 5), (100, 5)]))))
    # grass top: a gentle Hermite bump, filled down to y = 10
    pts = hermite_curve((0, 12), (100, 12), (30, 5), (30, -5), steps=80)
    filled = set(pts)
    for x, y in pts:
        for yy in range(10, y + 1):
            filled.add((x, yy))
    out.append((C_GRASS, sorted(filled)))
    return out


def house_points():
    """Small house: Bresenham walls, convex-fill triangle roof, DDA door."""
    out = []
    x0, y0, x1, y1 = 78, 12, 90, 22
    walls = set()
    for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)),
                ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        walls.update(bresenham_line(*a, *b))
    out.append((C_HOUSE, sorted(walls)))
    # roof = filled triangle
    roof = [(76, 22), (84, 29), (92, 22)]
    out.append((C_ROOF, sorted(convex_polygon_fill(roof))))
    # door = DDA vertical lines
    door = dda_line(83, 12, 83, 17) + dda_line(84, 12, 84, 17)
    out.append((C_DOOR, door))
    return out


def tree_points(x, y, s=1.0):
    """A tree: Bresenham trunk + a ROUND leafy canopy made of
    three overlapping filled circles (midpoint circle), with a
    lighter leaf highlight — no triangle anywhere, so it clearly
    reads as a tree."""
    trunk = bresenham_line(x, y, x, y + int(6 * s))
    cx, cy = x, y + int(9 * s)
    canopy = set()
    canopy.update(filled_circle(cx, cy, int(4 * s)))
    canopy.update(filled_circle(cx - int(3 * s), cy - int(2 * s),
                                int(3 * s)))
    canopy.update(filled_circle(cx + int(3 * s), cy - int(2 * s),
                                int(3 * s)))
    highlight = filled_circle(cx - int(2 * s), cy + int(1 * s), 1)
    return [(C_TRUNK, trunk),
            (C_TREE, sorted(canopy)),
            (C_TREE_LIGHT, sorted(highlight))]


def palm_points(x, y, lean):
    """A palm at the island edge: a curved trunk made of short
    Bresenham segments, a fan of convex-fill leaves, and two
    coconuts (midpoint circles).  lean = -1 (leans left) or +1."""
    out = []
    # trunk: three short segments, curving outwards
    trunk = set()
    pts = [(x, y), (x + lean, y + 4), (x + 2 * lean, y + 8),
           (x + 3 * lean, y + 11)]
    for a, b in zip(pts, pts[1:]):
        trunk.update(bresenham_line(*a, *b))
    out.append((C_TRUNK, sorted(trunk)))
    # leaves: three filled triangles fanning from the crown
    cx, cy = x + 3 * lean, y + 11
    for tri in [[(cx, cy), (cx + 6 * lean, cy + 2), (cx + 4 * lean, cy + 5)],
                [(cx, cy), (cx - 1 * lean, cy + 5), (cx + 3 * lean, cy + 5)],
                [(cx, cy), (cx - 6 * lean, cy + 2), (cx - 4 * lean, cy + 5)]]:
        out.append((C_PALM, sorted(convex_polygon_fill(tri))))
    # coconuts: two small midpoint circles under the crown
    out.append((C_TRUNK, sorted(midpoint_circle(cx - lean, cy - 1, 1)
                                + midpoint_circle(cx + lean, cy - 1, 1))))
    return out


def flower_points(x, y):
    """A small flower on the grass: DDA stem, 4 pink petals
    (midpoint circles) and a yellow centre."""
    out = [(C_STEM, dda_line(x, y, x, y + 2))]
    petals = set()
    for px, py in [(x - 1, y + 3), (x + 1, y + 3),
                   (x, y + 4), (x, y + 2)]:
        petals.update(filled_circle(px, py, 1))
    out.append((C_FLOWER, sorted(petals)))
    out.append((C_FLOWER_CENTRE, sorted(filled_circle(x, y + 3, 1))))
    return out


def pond_points():
    """Pond: filled ellipse (midpoint ellipse), a small puddle
    sitting on the grass."""
    return [(C_POND, sorted(filled_ellipse(22, 12, 7, 2)))]


# ----------------------------------------------------------------------
# Sky
# ----------------------------------------------------------------------
def sun_points(cx, cy, r=5):
    """Sun: filled disc (midpoint circle) + 8 short DDA rays."""
    out = [(C_SUN, sorted(filled_circle(cx, cy, r)))]
    rays = []
    for k in range(8):
        a = math.radians(k * 45)
        x0 = cx + int(round(math.cos(a) * (r + 1)))
        y0 = cy + int(round(math.sin(a) * (r + 1)))
        x1 = cx + int(round(math.cos(a) * (r + 3)))
        y1 = cy + int(round(math.sin(a) * (r + 3)))
        rays += dda_line(x0, y0, x1, y1)
    out.append((C_SUN, rays))
    return out


def cloud_points(cx, cy):
    """A bigger, softer cloud: overlapping midpoint ellipses and
    circles, all white."""
    pts = set()
    pts.update(filled_ellipse(cx, cy, 8, 3))
    pts.update(filled_ellipse(cx + 6, cy + 1, 6, 2))
    pts.update(filled_ellipse(cx - 6, cy + 1, 5, 2))
    pts.update(midpoint_circle(cx, cy + 1, 3))
    pts.update(midpoint_circle(cx + 5, cy + 2, 3))
    return [(C_CLOUD, sorted(pts))]


# ----------------------------------------------------------------------
# Game objects: coins (collect) and rocks (hurt)
# ----------------------------------------------------------------------
def coin_points(x, y, scale=1.0):
    """A coin that looks like a coin: gold disc (midpoint circle),
    lighter inner disc, darker ring, and 4 sparkle lines (DDA)
    at the corners.  scale > 1 makes it pulse (transformation)."""
    disc = filled_circle(x, y, 2)
    inner = filled_circle(x, y, 1)
    ring = midpoint_circle(x, y, 2)
    sparkle = []
    for sx, sy in [(1, 1), (1, -1), (-1, 1), (-1, -1)]:
        sparkle += dda_line(x + 3 * sx, y + 3 * sy,
                            x + 4 * sx, y + 4 * sy)
    out = []
    for colour, pts in [(C_COIN, disc), (C_COIN_LIGHT, inner),
                        (C_COIN_EDGE, ring), (C_SPARKLE, sparkle)]:
        if scale != 1.0:
            pts = scale_points(pts, scale, scale, x, y)
        out.append((colour, pts))
    return out


def rock_points(x):
    """A rock that reads as a rock, not a hill: a small round
    boulder — a filled ellipse (midpoint ellipse) with a dark
    outline and a light spot where the sun hits it. It sits ON
    the grass (bottom at y = 12), so it is clearly a hazard in
    the player's way, not part of the background.
    Collision (game.py) uses a circle of radius 2.5 centred
    at y = 15 — a little smaller than the boulder, so the hit
    is forgiving and a jump can clear it."""
    cx, cy, rx, ry = x, 14, 3, 2
    return [(C_ROCK, sorted(filled_ellipse(cx, cy, rx, ry))),
            (C_ROCK_EDGE, sorted(midpoint_ellipse(cx, cy, rx, ry))),
            (C_ROCK_TOP, sorted(filled_circle(cx - 1, cy + 1, 1)))]


def shadow_points(x, feet_y):
    """The ground shadow: a flat dark ellipse that stays on the
    grass under the player (midpoint ellipse).  It shrinks as he
    rises, so the jump reads clearly — high jump, small shadow."""
    rx = max(2, int(round(6 - feet_y * 0.25)))
    return [(C_SHADOW, sorted(filled_ellipse(int(round(x)), GROUND_Y,
                                            rx, 1)))]


# ----------------------------------------------------------------------
# Stickman — built in LOCAL coordinates (feet at (0, 0), head ~ (0, 20)),
# then transformed: scale -> reflect (T key) -> translate to the ground.
# The limbs are drawn twice, offset by 1 pixel, so they read as
# thick lines (OpenGL points ignore glLineWidth, so the thickness
# is done here, in the pixels themselves).
# ----------------------------------------------------------------------
def _thick(pts):
    """Draw a line twice, offset by 1 pixel: a thick line."""
    return pts + [(x + 1, y) for x, y in pts]


def stickman_points(x, ground_y, swing_deg, scale=1.0, mirrored=False):
    """swing_deg: how far the arms/legs are swung (walking).
    Returns a list of (colour, points)."""
    parts = []  # (colour, local points, thick?)

    # head: midpoint circle
    parts.append((C_MAN, midpoint_circle(0, 20, 4), False))
    # eyes: two tiny midpoint circles
    parts.append((C_MAN, midpoint_circle(-2, 21, 1), False))
    parts.append((C_MAN, midpoint_circle(2, 21, 1), False))
    # ears: two midpoint ellipses
    parts.append((C_MAN, midpoint_ellipse(-4, 20, 1, 2), False))
    parts.append((C_MAN, midpoint_ellipse(4, 20, 1, 2), False))
    # smile: Hermite curve (dips down in the middle)
    parts.append((C_MAN,
                  hermite_curve((-2, 18), (2, 18), (2, -2), (2, 2)), False))
    # body: DDA line, thick
    parts.append((C_MAN, dda_line(0, 16, 0, 8), True))
    # arms: DDA lines, rotated about the shoulder (0, 14) by +/- swing
    arm_l = rotate_points(dda_line(0, 14, -6, 10), swing_deg, 0, 14)
    arm_r = rotate_points(dda_line(0, 14, 6, 10), -swing_deg, 0, 14)
    parts.append((C_MAN, arm_l, True))
    parts.append((C_MAN, arm_r, True))
    # legs: DDA lines, rotated about the hip (0, 8) by -/+ swing
    leg_l = rotate_points(dda_line(0, 8, -4, 0), -swing_deg, 0, 8)
    leg_r = rotate_points(dda_line(0, 8, 4, 0), swing_deg, 0, 8)
    parts.append((C_MAN, leg_l, True))
    parts.append((C_MAN, leg_r, True))

    out = []
    for colour, pts, thick in parts:
        if thick:
            pts = _thick(pts)
        # 1) scale about the body centre (0, 10)
        pts = scale_points(pts, scale, scale, 0, 10)
        # 2) mirror across the vertical line x = 0 (T key)
        if mirrored:
            pts = reflect_points(pts, 0)
        # 3) walk to the ground position
        pts = translate_points(pts, x, ground_y)
        out.append((colour, pts))
    return out


# ----------------------------------------------------------------------
# Whole scene — one call per frame from main.py
# ----------------------------------------------------------------------
def build_scene(state):
    """state: dict with stick_x, stick_y, swing, scale, mirrored,
    sun_x, sun_y, clouds (list of (x, y)), coins (list of
    (x, y, scale)), rocks (list of x), show_stickman (False while
    flashing after a rock hit).  Returns [(colour, points)]."""
    scene = []
    scene += ocean_points()
    scene += island_points()
    scene += pond_points()
    scene += house_points()
    scene += tree_points(34, 12)
    scene += palm_points(6, 12, -1)      # palm at the left island edge
    scene += palm_points(94, 12, 1)      # palm at the right island edge
    for fx in (12, 40, 58, 76):
        scene += flower_points(fx, 12)
    for rx in state["rocks"]:
        scene += rock_points(rx)
    for cx, cy, cs in state["coins"]:
        scene += coin_points(cx, cy, cs)
    scene += sun_points(state["sun_x"], state["sun_y"])
    for cx, cy in state["clouds"]:
        scene += cloud_points(cx, cy)
    if state["show_stickman"]:
        scene += shadow_points(state["stick_x"], state["stick_y"])
        scene += stickman_points(state["stick_x"],
                                 GROUND_Y + state["stick_y"],
                                 state["swing"], state["scale"],
                                 state["mirrored"])
    return scene
