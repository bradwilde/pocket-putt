"""Joypad routes for Pelican Bay. Aim clicks, frames holding A and (Challenge only) wait before aiming."""


QUICK_ROUTES = (
    ((2, 90),),  # First Light
    ((2, 90), (0, 42)),  # Twin Buoys
    ((0, 90), (0, 2)),  # Palm Key
    ((13, 90), (0, 42)),  # Fishermans Pier
    ((31, 78),),  # Conch Cove
    ((0, 90), (0, 2)),  # Catamaran
    ((0, 78), (0, 90)),  # Crab Walk
    ((-1, 66), (18, 90)),  # Mangroves
    ((-1, 2), (0, 90)),  # Marina
    ((4, 66), (4, 54)),  # Surf Break
    ((-1, 90), (0, 2)),  # Coral Cut
    ((-16, 90), (27, 90)),  # Fort Pelican
    ((-2, 66), (0, 54)),  # Sand Dollar
    ((-11, 90), (0, 42)),  # The Wreck
    ((-2, 90),),  # Sea Arch
    ((4, 90), (0, 54)),  # Salt Marsh
    ((0, 90), (0, 54)),  # Gull Point
    ((1, 90), (0, 30)),  # Bay Club
)

PAR_ROUTES = (
    ((0, 18), (-2, 18), (0, 18)),  # First Light
    ((-3, 78), (-1, 54), (0, 2), (0, 18)),  # Twin Buoys
    ((2, 18), (1, 2), (-3, 54), (0, 30)),  # Palm Key
    ((0, 90), (-5, 90), (2, 54), (0, 30), (0, 18)),  # Fishermans Pier
    ((-6, 42), (0, 2), (0, 18)),  # Conch Cove
    ((0, 18), (0, 2), (0, 18), (0, 18)),  # Catamaran
    ((0, 18), (-1, 54), (0, 54), (0, 30)),  # Crab Walk
    ((0, 30), (-5, 90), (-2, 54), (1, 30), (0, 30)),  # Mangroves
    ((0, 18), (0, 18), (1, 30), (0, 18)),  # Marina
    ((1, 66), (1, 18), (-4, 90), (0, 18)),  # Surf Break
    ((0, 42), (3, 90), (0, 18)),  # Coral Cut
    ((1, 30), (0, 66), (1, 66), (-2, 54), (0, 30)),  # Fort Pelican
    ((1, 18), (1, 90), (0, 2), (0, 18)),  # Sand Dollar
    ((0, 18), (1, 90), (3, 30), (0, 30)),  # The Wreck
    ((0, 18), (0, 2), (0, 18)),  # Sea Arch
    ((1, 42), (0, 54), (0, 66), (1, 90), (0, 18)),  # Salt Marsh
    ((0, 18), (-2, 30), (1, 78), (0, 30)),  # Gull Point
    ((-1, 18), (-1, 90), (0, 2), (1, 30)),  # Bay Club
)

# These paths avoid the moving rods and the full sweep of each bridge,
# so that a different animation phase does not invalidate a recorded stroke.
CHALLENGE_ROUTES = (
    ((0, 90, 0), (0, 18, 0)),  # First Light
    ((-5, 90, 0), (0, 42, 0)),  # Twin Buoys
    ((0, 2, 0), (0, 90, 0)),  # Palm Key
    ((0, 78, 0), (-4, 90, 0), (0, 42, 0)),  # Fishermans Pier
    ((0, 90, 0), (0, 2, 0)),  # Conch Cove
    ((0, 90, 0), (0, 2, 0)),  # Catamaran
    ((0, 78, 0), (0, 90, 0)),  # Crab Walk
    ((0, 42, 0), (0, 30, 0)),  # Mangroves
    ((12, 54, 0), (0, 78, 0)),  # Marina
    ((0, 42, 0), (0, 78, 0), (0, 54, 0)),  # Surf Break
    ((4, 18, 0), (-1, 66, 0)),  # Coral Cut
    ((0, 66, 0), (0, 78, 0), (0, 42, 0)),  # Fort Pelican
    ((-2, 66, 0), (0, 54, 0)),  # Sand Dollar
    ((0, 78, 0),),  # The Wreck
    ((-12, 54, 0), (0, 54, 0)),  # Sea Arch
    ((4, 90, 0), (0, 54, 0)),  # Salt Marsh
    ((-1, 2, 0), (-2, 54, 0), (-1, 66, 0)),  # Gull Point
    ((1, 90, 0), (0, 30, 0)),  # Bay Club
)
