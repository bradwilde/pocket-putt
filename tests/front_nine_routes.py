"""Joypad routes on the par-36 course. Turns are relative to the current lie."""

FULL_POWER_FRAMES = 90

# Each pair is clockwise two-degree clicks and LCD frames to hold A.
QUICK_ROUTES = (
    ((-6, 78),),  # Millpond
    ((3, FULL_POWER_FRAMES), (-15, FULL_POWER_FRAMES), (51, FULL_POWER_FRAMES)),  # Aqueduct
    ((4, FULL_POWER_FRAMES), (1, FULL_POWER_FRAMES)),  # Orchard
    ((3, 42), (-3, 54), (6, FULL_POWER_FRAMES)),  # Station
    ((1, 54), (0, 42), (8, FULL_POWER_FRAMES)),  # Bandstand
    ((15, FULL_POWER_FRAMES),),  # Tidepool
    ((7, 30), (-2, 54), (0, 42)),  # Pinball
    ((0, 78), (-15, FULL_POWER_FRAMES), (0, 54)),  # Lockgate
    ((-2, FULL_POWER_FRAMES), (0, 18)),  # Eclipse
)

PAR_ROUTES = (
    ((0, 2), (-11, 18), (7, 78)),  # Millpond
    ((-6, 42), (-15, FULL_POWER_FRAMES), (21, FULL_POWER_FRAMES), (0, 2)),  # Aqueduct
    ((7, 30), (-1, 42), (-1, 30), (0, 18)),  # Orchard
    ((18, FULL_POWER_FRAMES), (-27, FULL_POWER_FRAMES), (2, FULL_POWER_FRAMES), (1, 30)),  # Station
    ((3, 42), (0, 78), (-3, 78), (3, 54), (0, 2)),  # Bandstand
    ((-3, 18), (0, 18), (1, 30)),  # Tidepool
    ((7, 30), (1, 18), (-3, 66), (1, 18)),  # Pinball
    ((-1, 54), (6, 78), (0, 2), (-2, 78), (1, 42)),  # Lockgate
    ((0, 30), (4, 30), (0, 18), (0, 2)),  # Eclipse
)
