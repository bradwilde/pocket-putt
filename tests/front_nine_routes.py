"""Joypad routes from each tee; aim clicks are relative to the current lie."""

FULL_POWER_FRAMES = 90

# Each pair is clockwise two-degree clicks and frames to hold A.
QUICK_ROUTES = (
    ((-6, FULL_POWER_FRAMES),),
    ((7, FULL_POWER_FRAMES),),
    ((14, FULL_POWER_FRAMES),),
    ((13, FULL_POWER_FRAMES),),
    ((-36, FULL_POWER_FRAMES),),
    ((1, FULL_POWER_FRAMES),),
    ((6, FULL_POWER_FRAMES),),
    ((4, FULL_POWER_FRAMES), (0, FULL_POWER_FRAMES)),
    ((4, FULL_POWER_FRAMES),),
)
PAR_BACK_FOUR = (
    ((0, 2), (0, FULL_POWER_FRAMES)),
    ((6, 2), (0, 2), (0, FULL_POWER_FRAMES)),
    ((0, 2), (0, 2), (-1, FULL_POWER_FRAMES)),
    ((0, 2), (0, 2), (0, FULL_POWER_FRAMES)),
)
