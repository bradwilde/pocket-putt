"""Check the two-row score window across pause, restart and early exits."""
from io import BytesIO
from pathlib import Path
import sys

from pyboy import PyBoy

from round_start import static_title

ROOT = Path(__file__).resolve().parents[1]


def playtest(rom, course, mode, multiplayer):
    game = PyBoy(str(rom), window="null", ram_file=BytesIO(bytes(32768)))
    game.set_emulation_speed(0)
    case = (course, mode, multiplayer)

    def press(keys, settle=0):
        for key in keys.split():
            game.button(key, delay=3)
            game.tick(30)
        if settle:
            game.tick(settle)

    def check_menu(name):
        # The title's animated sky is normally masked in image comparisons.
        # Verify the actual window is off or below the display, even there.
        assert not game.memory[0xff40] & 0x20 or game.memory[0xff4a] >= 144, (
            case, name, "score window still visible")

    def hud():
        assert game.memory[0xff40] & 0x20 and game.memory[0xff4a] == 0, case
        assert game.get_sprite(0).on_screen, (case, "ball missing")
        return game.screen.image.crop((0, 0, 160, 16)).tobytes()

    try:
        game.tick(180)
        title = static_title(game)
        press("start")
        if course:
            press("right" if course == 1 else "left")
        if multiplayer:
            press("select right down down right a")  # Two golfers, Challenge.
        card = static_title(game, menu=True).tobytes()
        press("a " + "down " * mode)
        rounds = static_title(game, menu=True).tobytes()
        press("a a", 170)
        tee = hud()
        press("a", 160)
        played = hud()
        assert played != tee, (case, "shot did not change the score or player")
        press("start up a b b", 60)  # Cancel Quit, then resume.
        assert hud() == played, (case, "resume")
        press("start down a right a", 170)
        assert hud() == tee, (case, "restart")
        press("start up a right a", 170)
        check_menu("rounds")
        assert static_title(game, menu=True).tobytes() == rounds, (case, "round choice changed after quitting")
        press("b")
        check_menu("courses")
        assert static_title(game, menu=True).tobytes() == card, (case, "course card changed")
        press("b")
        check_menu("title")
        assert static_title(game) == title, (case, "title changed")
        press("start a a a", 170)
        assert hud() == tee, (case, "new round")
    finally:
        game.stop(save=False)


if __name__ == "__main__":
    cart = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/PocketPutt.gbc"
    for course in range(3):
        for mode in range(3):
            for multiplayer in (False, True):
                playtest(cart, course, mode, multiplayer)
    print("Passed cancel, resume, restart, quit and re-entry in 18 round configurations.")
