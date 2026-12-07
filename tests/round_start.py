"""Use the visible start menus to enter a round in a running emulator."""


POSTCARD_SKY = (32, 16, 80, 24)
SIGN_BOX = (31, 26, 129, 74)
FLAG_BOX = (112, 83, 120, 93)
BALL_BOX = (49, 98, 122, 133)
SKY_BOXES = ((0, 0, 160, 16), (0, 16, 24, 32), (136, 16, 160, 32))


def mask_sky(image):
    for box in SKY_BOXES:
        image.paste(0, box)


def static_title(game, *, menu=False):
    """Compare fixed scenery and menu text across different animation frames."""
    image = game.screen.image.convert("RGB")
    if menu:
        image.paste(0, POSTCARD_SKY)  # Tested separately against every sky pose.
        return image
    mask_sky(image)
    image.paste(0, SIGN_BOX)
    image.paste(0, FLAG_BOX)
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
