"""
transformations.py — 2D transformations with 3x3 matrices
=========================================================
Pure Python, no numpy: every matrix is a plain list of lists,
so the maths is visible line by line.

A point (x, y) is written in homogeneous coordinates (x, y, 1):

    [x']   [a b tx] [x]
    [y'] = [c d ty] [y]
    [1 ]   [0 0  1] [1]

  translate : x' = x + tx ,  y' = y + ty
  rotate    : x' = x*cos a - y*sin a ,  y' = x*sin a + y*cos a
  scale     : x' = x*sx ,  y' = y*sy
  reflect   : across a vertical line x = cx :  x' = 2*cx - x

Rotation / scaling about a centre (cx, cy) are built as
  T(cx,cy) * R * T(-cx,-cy)   (move to origin, transform, move back)
"""

import math


def mat_mul(a, b):
    """Multiply two 3x3 matrices (plain lists)."""
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)]
            for i in range(3)]


def mat_translate(tx, ty):
    return [[1, 0, tx],
            [0, 1, ty],
            [0, 0, 1]]


def mat_rotate(angle_deg, cx=0.0, cy=0.0):
    """Rotation about (cx, cy)."""
    a = math.radians(angle_deg)
    c, s = math.cos(a), math.sin(a)
    rot = [[c, -s, 0],
           [s, c, 0],
           [0, 0, 1]]
    return mat_mul(mat_mul(mat_translate(cx, cy), rot),
                   mat_translate(-cx, -cy))


def mat_scale(sx, sy, cx=0.0, cy=0.0):
    """Scaling about (cx, cy)."""
    sc = [[sx, 0, 0],
          [0, sy, 0],
          [0, 0, 1]]
    return mat_mul(mat_mul(mat_translate(cx, cy), sc),
                   mat_translate(-cx, -cy))


def mat_reflect(cx=0.0):
    """Reflection across the vertical line x = cx:  (x, y) -> (2*cx - x, y).
    With cx = 0 this is the plain y-axis mirror (-x, y)."""
    return [[-1, 0, 2 * cx],
            [0, 1, 0],
            [0, 0, 1]]


def apply(points, matrix):
    """Apply a 3x3 matrix to [(x, y), ...] -> [(x, y), ...] (floats)."""
    out = []
    for x, y in points:
        nx = matrix[0][0] * x + matrix[0][1] * y + matrix[0][2]
        ny = matrix[1][0] * x + matrix[1][1] * y + matrix[1][2]
        out.append((nx, ny))
    return out


def to_pixels(points):
    """Round transformed (float) points to integer pixels."""
    return [(int(round(x)), int(round(y))) for x, y in points]


# Convenience wrappers ---------------------------------------------------
def translate_points(points, tx, ty):
    return to_pixels(apply(points, mat_translate(tx, ty)))


def rotate_points(points, angle_deg, cx=0.0, cy=0.0):
    return to_pixels(apply(points, mat_rotate(angle_deg, cx, cy)))


def scale_points(points, sx, sy, cx=0.0, cy=0.0):
    return to_pixels(apply(points, mat_scale(sx, sy, cx, cy)))


def reflect_points(points, cx=0.0):
    """Mirror points across the vertical line x = cx."""
    return to_pixels(apply(points, mat_reflect(cx)))
