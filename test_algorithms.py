"""
test_algorithms.py — quick checks for the 7 algorithms + matrices.
Run:  python test_algorithms.py
No window needed.
"""

import math

from algorithms import (
    bresenham_line, convex_polygon_fill, dda_line, hermite_curve,
    midpoint_circle, midpoint_ellipse,
)
from transformations import (
    apply, mat_reflect, mat_rotate, mat_scale, mat_translate,
)


def test_dda_line():
    pts = dda_line(0, 0, 5, 0)
    assert (0, 0) in pts and (5, 0) in pts, "DDA must include both endpoints"
    assert len(pts) == 6, "DDA horizontal line of length 5 has 6 pixels"
    pts = dda_line(0, 0, 3, 3)
    assert pts[0] == (0, 0) and pts[-1] == (3, 3)


def test_bresenham_line():
    pts = bresenham_line(0, 0, 5, 2)
    assert pts[0] == (0, 0) and pts[-1] == (5, 2)
    # integer-only algorithm: every point is an integer pair, no gaps
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        assert abs(x1 - x0) <= 1 and abs(y1 - y0) <= 1


def test_midpoint_circle():
    pts = midpoint_circle(10, 10, 5)
    # 8-way symmetry: for every (x, y) the mirror (y, x) is also there
    rel = {(x - 10, y - 10) for x, y in pts}
    for x, y in rel:
        assert (y, x) in rel and (-x, y) in rel and (x, -y) in rel
    # every point is (about) radius 5 from the centre
    for x, y in rel:
        assert abs(math.hypot(x, y) - 5) <= 1.0


def test_midpoint_ellipse():
    pts = midpoint_ellipse(10, 10, 6, 3)
    rel = {(x - 10, y - 10) for x, y in pts}
    for x, y in rel:
        assert (-x, y) in rel and (x, -y) in rel  # 4-way symmetry
    # top and bottom of the ellipse are present
    assert (0, 3) in rel and (0, -3) in rel
    assert (6, 0) in rel and (-6, 0) in rel


def test_hermite_curve():
    # a straight Hermite: tangents along the line -> stays on the line
    pts = hermite_curve((0, 0), (10, 0), (10, 0), (10, 0))
    assert pts[0] == (0, 0) and pts[-1] == (10, 0), "must pass endpoints"
    assert all(y == 0 for _, y in pts), "straight tangents = straight line"
    # a bent Hermite: tangents push the middle away from the line
    pts = hermite_curve((0, 0), (10, 0), (0, 10), (0, -10))
    assert pts[0] == (0, 0) and pts[-1] == (10, 0)
    assert max(y for _, y in pts) > 0, "middle must bend upward"


def test_convex_polygon_fill():
    # a 10x10 square: interior is filled, nothing leaks outside
    filled = convex_polygon_fill([(0, 0), (10, 0), (10, 10), (0, 10)])
    assert (5, 5) in filled, "centre of the square must be filled"
    assert (0, 5) in filled and (9, 5) in filled
    assert (11, 5) not in filled and (5, 11) not in filled
    # a triangle: the tip row is the narrowest, the base row the widest
    tri = convex_polygon_fill([(0, 0), (10, 0), (5, 5)])
    assert (5, 4) in tri
    assert len([p for p in tri if p[1] == 4]) <= len([p for p in tri if p[1] == 1])


def test_matrices():
    # translate: (1, 2) + (3, 4) = (4, 6)
    assert apply([(1, 2)], mat_translate(3, 4)) == [(4.0, 6.0)]
    # rotate 90 deg about origin: (1, 0) -> (0, 1)
    x, y = apply([(1, 0)], mat_rotate(90))[0]
    assert abs(x) < 1e-9 and abs(y - 1) < 1e-9
    # scale x2 about origin: (2, 3) -> (4, 6)
    assert apply([(2, 3)], mat_scale(2, 2)) == [(4.0, 6.0)]
    # reflect across x = 0: (3, 5) -> (-3, 5)
    assert apply([(3, 5)], mat_reflect(0)) == [(-3.0, 5.0)]
    # reflect across x = 10: (12, 5) -> (8, 5)
    assert apply([(12, 5)], mat_reflect(10)) == [(8.0, 5.0)]
    # translate then rotate composes: rotate(90) after translate(1,0)
    from transformations import mat_mul
    m = mat_mul(mat_rotate(90), mat_translate(1, 0))
    x, y = apply([(0, 0)], m)[0]
    assert abs(x) < 1e-9 and abs(y - 1) < 1e-9


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_")]
    for t in tests:
        t()
        print(f"PASS {t.__name__}")
    print(f"\nAll {len(tests)} tests passed.")
