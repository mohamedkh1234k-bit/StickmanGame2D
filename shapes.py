"""
shapes.py — the scene, built ONLY from the 7 algorithms
=======================================================
World: 100 x 75, ground at y = 12.  Every object below is made
of pixels returned by algorithms.py, moved around with the
matrices of transformations.py.  OpenGL only draws the pixels.

Where each algorithm is used (so you can point at it):
  DDA line            ground lines, stickman arms/legs/body, sun rays, house door
  Bresenham line      mountain edges, tree trunks, house walls
  Midpoint circle     sun, stickman head + eyes, clouds
  Midpoint ellipse    stickman ears, clouds, pond
  Hermite curve       stickman smile, curved hill silhouette
  Convex polygon fill mountain triangles, house roof, tree canopies
  Transformations     walking (translate), limb swing + sun arc (rotate),
                      S-key size (scale), T-key mirror (reflect)
Coins: midpoint circle (gold disc) — the game's collectables.
Rocks: convex-polygon fill (grey pentagon) + Bresenham outline —
the game's hazards.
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

# colours (r, g, b) ------------------------------------------------------
C_GROUND = (0.25, 0.60, 0.25)
C_HILL = (0.30, 0.55, 0.30)
C_MTN1 = (0.35, 0.45, 0.60)
C_MTN2 = (0.45, 0.55, 0.70)
C_MTN_EDGE = (0.20, 0.28, 0.40)
C_HOUSE = (0.85, 0.65, 0.40)
C_ROOF = (0.70, 0.25, 0.20)
C_DOOR = (0.45, 0.28, 0.12)
C_TRUNK = (0.45, 0.30, 0.15)
C_TREE = (0.15, 0.55, 0.20)
C_POND = (0.30, 0.60, 0.90)
C_SUN = (1.00, 0.85, 0.20)
C_CLOUD = (1.00, 1.00, 1.00)
C_MAN = (0.08, 0.08, 0.08)
C_COIN = (1.00, 0.80, 0.10)          # gold
C_COIN_EDGE = (0.70, 0.50, 0.05)
C_ROCK = (0.45, 0.45, 0.48)          # grey
C_ROCK_EDGE = (0.25, 0.25, 0.28)


# ----------------------------------------------------------------------
# Background
# ----------------------------------------------------------------------
def ground_points():
    """Ground: a few horizontal DDA lines (the grass)."""
    pts = []
    for y in (GROUND_Y, GROUND_Y - 1, GROUND_Y - 3):
        pts += dda_line(0, y, 100, y)
    return [(C_GROUND, pts)]


def hill_points():
    """Curved hill silhouette: ONE Hermite curve.
    P0=(0,16) -> P1=(100,16), tangents lift it into a gentle bump."""
    pts = hermite_curve((0, 16), (100, 16), (40, 14), (40, -6), steps=80)
    # fill under the curve down to the ground
    filled = set(pts)
    for x, y in pts:
        for yy in range(GROUND_Y, y + 1):
            filled.add((x, yy))
    return [(C_HILL, sorted(filled))]


def mountain_points():
    """Two mountains: Bresenham edges + convex-polygon fill (triangles)."""
    out = []
    for verts, colour in [([(8, 12), (24, 42), (40, 12)], C_MTN1),
                          ([(55, 12), (72, 36), (88, 12)], C_MTN2)]:
        # edges with Bresenham (visible outline)
        edge = set()
        n = len(verts)
        for i in range(n):
            edge.update(bresenham_line(*verts[i], *verts[(i + 1) % n]))
        out.append((C_MTN_EDGE, sorted(edge)))
        # inside with scanline fill
        out.append((colour, sorted(convex_polygon_fill(verts))))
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
    """A tree: Bresenham trunk + convex-fill triangle canopy."""
    w = max(1, int(2 * s))
    trunk = bresenham_line(x, y, x, y + int(6 * s))
    top = [(x - int(5 * s), y + int(6 * s)),
           (x, y + int(13 * s)),
           (x + int(5 * s), y + int(6 * s))]
    return [(C_TRUNK, trunk),
            (C_TREE, sorted(convex_polygon_fill(top)))]


def pond_points():
    """Pond: filled ellipse (midpoint ellipse)."""
    return [(C_POND, sorted(filled_ellipse(58, 10, 10, 3)))]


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
    """A cloud: midpoint circles + a midpoint ellipse, white."""
    pts = set(midpoint_circle(cx, cy, 3))
    pts.update(midpoint_circle(cx + 4, cy + 1, 3))
    pts.update(midpoint_ellipse(cx + 2, cy, 6, 2))
    return [(C_CLOUD, sorted(pts))]


# ----------------------------------------------------------------------
# Game objects: coins (collect) and rocks (hurt)
# ----------------------------------------------------------------------
def coin_points(x, y):
    """A coin: filled disc (midpoint circle) + a darker outline ring.
    Coins are the game's collectables: +10 points each."""
    out = [(C_COIN, sorted(filled_circle(x, y, 2)))]
    out.append((C_COIN_EDGE, sorted(midpoint_circle(x, y, 2))))
    return out


def rock_points(x):
    """A rock: a convex pentagon, filled by the scanline fill and
    outlined with Bresenham — the game's hazard (-1 life on touch).
    The pentagon is convex: every turn goes the same way, so the
    scanline fill always finds exactly two crossings per row."""
    verts = [(x - 4, 12), (x - 3, 17), (x, 19), (x + 4, 16), (x + 3, 12)]
    edge = set()
    n = len(verts)
    for i in range(n):
        edge.update(bresenham_line(*verts[i], *verts[(i + 1) % n]))
    return [(C_ROCK_EDGE, sorted(edge)),
            (C_ROCK, sorted(convex_polygon_fill(verts)))]


# ----------------------------------------------------------------------
# Stickman — built in LOCAL coordinates (feet at (0, 0), head ~ (0, 20)),
# then transformed: scale -> reflect (T key) -> translate to the ground.
# ----------------------------------------------------------------------
def stickman_points(x, ground_y, swing_deg, scale=1.0, mirrored=False):
    """swing_deg: how far the arms/legs are swung (walking).
    Returns a list of (colour, points)."""
    parts = []  # (colour, local points, pivot) — pivot for rotation

    # head: midpoint circle
    parts.append((C_MAN, midpoint_circle(0, 20, 4), None))
    # eyes: two tiny midpoint circles
    parts.append((C_MAN, midpoint_circle(-2, 21, 1), None))
    parts.append((C_MAN, midpoint_circle(2, 21, 1), None))
    # ears: two midpoint ellipses
    parts.append((C_MAN, midpoint_ellipse(-4, 20, 1, 2), None))
    parts.append((C_MAN, midpoint_ellipse(4, 20, 1, 2), None))
    # smile: Hermite curve (dips down in the middle)
    parts.append((C_MAN,
                  hermite_curve((-2, 18), (2, 18), (2, -2), (2, 2)), None))
    # body: DDA line
    parts.append((C_MAN, dda_line(0, 16, 0, 8), None))
    # arms: DDA lines, rotated about the shoulder (0, 14) by +/- swing
    arm_l = rotate_points(dda_line(0, 14, -6, 10), swing_deg, 0, 14)
    arm_r = rotate_points(dda_line(0, 14, 6, 10), -swing_deg, 0, 14)
    parts.append((C_MAN, arm_l, None))
    parts.append((C_MAN, arm_r, None))
    # legs: DDA lines, rotated about the hip (0, 8) by -/+ swing
    leg_l = rotate_points(dda_line(0, 8, -4, 0), -swing_deg, 0, 8)
    leg_r = rotate_points(dda_line(0, 8, 4, 0), swing_deg, 0, 8)
    parts.append((C_MAN, leg_l, None))
    parts.append((C_MAN, leg_r, None))

    out = []
    for colour, pts, _ in parts:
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
    sun_x, sun_y, clouds (list of (x, y)), coins (list of (x, y)),
    rocks (list of x), show_stickman (False while flashing after a
    rock hit).  Returns [(colour, points)]."""
    scene = []
    scene += hill_points()
    scene += mountain_points()
    scene += ground_points()
    scene += house_points()
    for tx, ty in [(20, 12), (34, 12), (95, 12)]:
        scene += tree_points(tx, ty)
    scene += pond_points()
    for rx in state["rocks"]:
        scene += rock_points(rx)
    for cx, cy in state["coins"]:
        scene += coin_points(cx, cy)
    scene += sun_points(state["sun_x"], state["sun_y"])
    for cx, cy in state["clouds"]:
        scene += cloud_points(cx, cy)
    if state["show_stickman"]:
        scene += stickman_points(state["stick_x"],
                                 GROUND_Y + state["stick_y"],
                                 state["swing"], state["scale"],
                                 state["mirrored"])
    return scene
