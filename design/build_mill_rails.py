"""Rebuild the ball-centre collision tables from the visible inner edges of the timber rails."""

from math import atan2, degrees, hypot, inf
from pathlib import Path


LEFT_EDGE = [(129, 27), (62, 40), (49, 57), (70, 79), (70, 84), (25, 109), (14, 137)]
RIGHT_EDGE = [
    (146, 27), (152, 32), (152, 46), (147, 51), (106, 58),
    (104, 65), (134, 94), (134, 98), (119, 137),
]
RADIUS = 2
ENGINE = Path(__file__).resolve().parents[1] / "plugins/putting/engine/src/states"
AQUEDUCT_LEFT = [(19, 30), (10, 39), (10, 60), (34, 80), (70, 93), (83, 109), (59, 123), (59, 135)]
AQUEDUCT_RIGHT = [
    (62, 30), (74, 42), (67, 56), (68, 62), (118, 76), (147, 96), (148, 117), (136, 135),
]


ORCHARD_LEFT = [(37, 28), (20, 45), (20, 70), (28, 86), (19, 105), (19, 121), (32, 134)]
ORCHARD_RIGHT = [(100, 28), (121, 49), (121, 108), (106, 123), (84, 134)]
STATION_LEFT = [(55, 29), (38, 46), (39, 61), (35, 73), (35, 87), (50, 102), (54, 111), (58, 134)]
STATION_RIGHT = [(106, 29), (126, 49), (125, 63), (138, 75), (138, 90), (144, 105), (141, 122), (129, 134)]
BANDSTAND_LEFT = [(37, 27), (70, 60), (39, 91), (64, 116), (44, 136)]
BANDSTAND_RIGHT = [(x + 34, y) for x, y in BANDSTAND_LEFT]


def inset_faces(edge, side):
    """Offset each face by one ball radius, joining adjacent lines at their intersection."""
    faces = []
    for (x1, y1), (x2, y2) in zip(edge, edge[1:]):
        slope = (x2 - x1) / (y2 - y1)
        intercept = x1 - slope * y1 + side * RADIUS * hypot(1, slope)
        angle = round(degrees(atan2(y2 - y1, x2 - x1))) % 180
        start = -inf
        if faces:
            _, last_slope, last_intercept, _ = faces[-1]
            start = (last_intercept - intercept) / (slope - last_slope)
        faces.append((start, slope, intercept, angle))
    return faces


def sample(faces, y):
    for start, slope, intercept, angle in reversed(faces):
        if y >= start:
            return slope * y + intercept, angle


def write_rails(name, left_edge, right_edge):
    left = inset_faces(left_edge, 1)
    right = inset_faces(right_edge, -1)
    lines = [
        f"// Ball-centre limits at each pixel row of the {name} green, inset by two pixels.",
        "// Columns: left and right X (Q7), slopes (Q4), and tangent angles (degrees).",
        f"static const rail_row_t {name}_rows[] = {{",
    ]
    for y in range(left_edge[0][1] + RADIUS, left_edge[-1][1] - RADIUS + 1):
        lx, left_angle = sample(left, y)
        rx, right_angle = sample(right, y)
        left_step = round((sample(left, y + 1)[0] - lx) * 16)
        right_step = round((sample(right, y + 1)[0] - rx) * 16)
        assert -128 <= left_step <= 127 and -128 <= right_step <= 127
        values = round(lx * 128), round(rx * 128), left_step, right_step, left_angle, right_angle
        lines.append("    {" + ", ".join(map(str, values)) + "},")
    (ENGINE / f"{name}_rails.inc").write_text("\n".join(lines + ["};", ""]))


if __name__ == "__main__":
    write_rails("mill", LEFT_EDGE, RIGHT_EDGE)
    write_rails("aqueduct", AQUEDUCT_LEFT, AQUEDUCT_RIGHT)
    write_rails("orchard", ORCHARD_LEFT, ORCHARD_RIGHT)
    write_rails("station", STATION_LEFT, STATION_RIGHT)
    write_rails("bandstand", BANDSTAND_LEFT, BANDSTAND_RIGHT)
