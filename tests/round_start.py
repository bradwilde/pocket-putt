"""Use the visible start menus to enter a round in a running emulator."""


SIGN_BOX = (31, 26, 129, 74)
BALL_BOX = (49, 98, 122, 133)


def static_title(game, *, menu=False):
    """Compare fixed scenery and menu text across different animation frames."""
    image = game.screen.image.convert("RGB")
    image.paste(0, SIGN_BOX)
    if not menu:
        image.paste(0, BALL_BOX)
    return image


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
