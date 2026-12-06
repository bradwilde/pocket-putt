"""Use the visible start menus to enter a round in a running emulator."""


def choose_round(game, magnolia=False, round_index=0):
    """Continue from the course selector. A fresh boot highlights Pocket Park."""
    def tap(button):
        game.button(button, delay=3)
        game.tick(25)

    if magnolia:
        tap("down")
    tap("a")
    for _ in range(round_index):
        tap("down")
    tap("a")  # Open this round's records.
    tap("a")  # Tee off.
