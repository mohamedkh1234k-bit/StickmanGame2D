"""
algorithms.py — the 7 algorithms, nothing else
================================================
Every function returns a list of integer pixel coordinates
``[(x, y), ...]``.  OpenGL is NEVER used here: it only displays
these pixels later (as GL_POINTS in main.py).

1. DDA line
2. Bresenham line
3. Midpoint circle
4. Midpoint ellipse
5. Cubic Hermite curve
6. Convex polygon fill  (scanline)

No flood fill / boundary fill in this lite version.
"""

import math


# ----------------------------------------------------------------------
# 1) DDA line — Digital Differential Analyzer
#    steps = max(|dx|, |dy|);  x += dx/steps, y += dy/steps
#    Idea: walk from the start to the end in equal small steps.
# ----------------------------------------------------------------------
def dda_line(x0, y0, x1, y1):
    points = []
    dx, dy = x1 - x0, y1 - y0
    steps = int(max(abs(dx), abs(dy)))
    if steps == 0:
        return [(int(round(x0)), int(round(y0)))]
    x_inc, y_inc = dx / steps, dy / steps
    x, y = float(x0), float(y0)
    for _ in range(steps + 1):
        points.append((int(round(x)), int(round(y))))
        x += x_inc
        y += y_inc
    return points


# ----------------------------------------------------------------------
# 2) Bresenham line — integer arithmetic only, no floats, no division.
#    A decision variable (err) picks East or North-East at each step.
# ----------------------------------------------------------------------
def bresenham_line(x0, y0, x1, y1):
    points = []
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    x, y = int(x0), int(y0)
    while True:
        points.append((x, y))
        if x == int(x1) and y == int(y1):
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy
    return points


# ----------------------------------------------------------------------
# 3) Midpoint circle — 8-way symmetry, decision d = 1 - r
#    F(x, y) = x^2 + y^2 - r^2 ; the midpoint test decides
#    inside/outside.  One octant is computed, the other seven
#    come free from symmetry.
# ----------------------------------------------------------------------
def midpoint_circle(cx, cy, r):
    points = []
    r = int(r)
    x, y = 0, r
    d = 1 - r
    while x <= y:
        for px, py in [(x, y), (y, x), (-x, y), (-y, x),
                       (x, -y), (y, -x), (-x, -y), (-y, -x)]:
            points.append((cx + px, cy + py))
        if d < 0:                      # midpoint inside -> go East
            d += 2 * x + 3
        else:                          # midpoint outside -> go South-East
            d += 2 * (x - y) + 5
            y -= 1
        x += 1
    return points


# ----------------------------------------------------------------------
# 4) Midpoint ellipse — two regions.
#    Region 1: slope > -1 (step mostly in x), Region 2: slope < -1.
#    F(x, y) = ry^2 * x^2 + rx^2 * y^2 - rx^2 * ry^2
#    4-way symmetry: (+x,+y), (-x,+y), (+x,-y), (-x,-y).
# ----------------------------------------------------------------------
def midpoint_ellipse(cx, cy, rx, ry):
    points = []
    rx, ry = int(rx), int(ry)
    x, y = 0, ry
    rx2, ry2 = rx * rx, ry * ry

    def _sym(px, py):
        for sx, sy in [(px, py), (-px, py), (px, -py), (-px, -py)]:
            points.append((cx + sx, cy + sy))

    # Region 1
    d1 = ry2 - rx2 * ry + 0.25 * rx2
    dx, dy = 2 * ry2 * x, 2 * rx2 * y
    while dx < dy:
        _sym(x, y)
        if d1 < 0:
            x += 1
            dx += 2 * ry2
            d1 += dx + ry2
        else:
            x += 1
            y -= 1
            dx += 2 * ry2
            dy -= 2 * rx2
            d1 += dx - dy + ry2

    # Region 2
    d2 = ry2 * (x + 0.5) ** 2 + rx2 * (y - 1) ** 2 - rx2 * ry2
    while y >= 0:
        _sym(x, y)
        if d2 > 0:
            y -= 1
            dy -= 2 * rx2
            d2 += rx2 - dy
        else:
            y -= 1
            x += 1
            dx += 2 * ry2
            dy -= 2 * rx2
            d2 += dx - dy + rx2
    return points


# ----------------------------------------------------------------------
# 5) Cubic Hermite curve — a smooth curve through two endpoints.
#    P(t) = h00*P0 + h10*m0 + h01*P1 + h11*m1 ,  t in [0, 1]
#    P0, P1 = endpoints ;  m0, m1 = tangent vectors at the ends.
#    h00 = 2t^3 - 3t^2 + 1 ;  h10 = t^3 - 2t^2 + t
#    h01 = -2t^3 + 3t^2   ;  h11 = t^3 - t^2
#    The curve always passes through P0 and P1, and leaves them
#    in the direction of m0 / m1 — that is how we bend it.
# ----------------------------------------------------------------------
def hermite_curve(p0, p1, m0, m1, steps=40):
    points = []
    for i in range(steps + 1):
        t = i / steps
        t2, t3 = t * t, t * t * t
        h00 = 2 * t3 - 3 * t2 + 1
        h10 = t3 - 2 * t2 + t
        h01 = -2 * t3 + 3 * t2
        h11 = t3 - t2
        x = h00 * p0[0] + h10 * m0[0] + h01 * p1[0] + h11 * m1[0]
        y = h00 * p0[1] + h10 * m0[1] + h01 * p1[1] + h11 * m1[1]
        points.append((int(round(x)), int(round(y))))
    return points


# ----------------------------------------------------------------------
# 6) Convex polygon fill — scanline fill for CONVEX polygons only.
#    For each scanline y:
#      - find where the scanline crosses the polygon edges,
#      - a convex polygon gives exactly TWO crossings,
#      - fill every pixel between them.
# ----------------------------------------------------------------------
def convex_polygon_fill(vertices):
    filled = set()
    n = len(vertices)
    ys = [v[1] for v in vertices]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(n):
            x0, y0 = vertices[i]
            x1, y1 = vertices[(i + 1) % n]
            if y0 == y1:
                continue                      # horizontal edge: skip
            if min(y0, y1) <= y < max(y0, y1):
                x = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                xs.append(x)
        if len(xs) >= 2:
            xs.sort()
            for x in range(int(round(xs[0])), int(round(xs[-1])) + 1):
                filled.add((x, y))
    return filled


# ----------------------------------------------------------------------
# Small helpers: fill a disc / ellipse by grouping the boundary
# pixels of the midpoint circle / ellipse by scanline.
# (They reuse algorithms 3 and 4 — no new algorithm here.)
# ----------------------------------------------------------------------
def filled_circle(cx, cy, r):
    """Filled disc: for each scanline, fill between the leftmost
    and rightmost circle pixels on that line."""
    by_row = {}
    for x, y in midpoint_circle(cx, cy, r):
        by_row.setdefault(y, []).append(x)
    out = set()
    for y, xs in by_row.items():
        for x in range(min(xs), max(xs) + 1):
            out.add((x, y))
    return out


def filled_ellipse(cx, cy, rx, ry):
    """Filled ellipse: same scanline idea, from midpoint_ellipse."""
    by_row = {}
    for x, y in midpoint_ellipse(cx, cy, rx, ry):
        by_row.setdefault(y, []).append(x)
    out = set()
    for y, xs in by_row.items():
        for x in range(min(xs), max(xs) + 1):
            out.add((x, y))
    return out
