"""Joypad routes on holes 10–18. Each pair is aim clicks and frames holding A."""

QUICK_ROUTES = (
    ((-1, 90), (9, 78)),  # Viaduct
    ((9, 90),),  # Apiary
    ((66, 78), (0, 54)),  # Foundry
    ((5, 90), (-7, 78), (0, 42)),  # Quarry tunnel
    ((-8, 30), (6, 90)),  # Glasshouse
    ((1, 78),),  # Cascade
    ((-1, 90), (19, 90), (0, 30)),  # Sawmill
    ((-4, 66), (2, 90), (-2, 90)),  # Lantern
    ((-6, 90), (6, 90), (2, 66), (-4, 54)),  # Clubhouse
)

PAR_ROUTES = (
    ((1, 30), (10, 66), (0, 18), (0, 18)),  # Viaduct
    ((0, 2), (-1, 30), (0, 30)),  # Apiary
    ((4, 18), (0, 30), (-5, 18), (0, 30)),  # Foundry
    ((-3, 54), (-4, 90), (0, 78), (2, 78), (0, 18)),  # Quarry haul road
    ((2, 90), (0, 90), (-1, 90), (0, 54)),  # Glasshouse
    ((-1, 30), (0, 2), (0, 18)),  # Cascade
    ((2, 66), (8, 90), (6, 90), (0, 30)),  # Sawmill
    ((0, 18), (-5, 78), (2, 90), (-2, 78)),  # Lantern
    ((3, 90), (13, 90), (4, 90), (-1, 18), (0, 18)),  # Clubhouse
)
