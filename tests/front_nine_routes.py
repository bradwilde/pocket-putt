"""Joypad routes from each tee; aim clicks are relative to the current lie."""

# Each pair is clockwise two-degree clicks and frames to hold A.
QUICK_ROUTES = (
    ((-6, 32),), ((7, 32),), ((14, 32),), ((13, 32),), ((-36, 32),),
    ((1, 32),), ((6, 32),), ((4, 32), (0, 32)), ((4, 32),),
)
PAR_BACK_FOUR = (
    ((0, 2), (0, 32)),
    ((6, 2), (0, 2), (0, 32)),
    ((0, 2), (0, 2), (-1, 32)),
    ((0, 2), (0, 2), (0, 32)),
)
