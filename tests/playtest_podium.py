"""Play tied and outright wins using only joypad input and isolated save RAM."""
from io import BytesIO
from pathlib import Path
import sys

from pyboy import PyBoy

from back_nine_routes import QUICK_ROUTES as BACK_ROUTES
from front_nine_routes import PAR_ROUTES, QUICK_ROUTES
from round_start import choose_round

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "design"))
from championship import HOLES
from back_nine import HOLES as BACK_HOLES


def playtest(cart, eighteen=False):
    routes = tuple(QUICK_ROUTES) + (tuple(BACK_ROUTES) if eighteen else ())
    holes = tuple(HOLES) + (tuple(BACK_HOLES) if eighteen else ())
    game = PyBoy(str(cart), window="null", sound_emulated=True, ram_file=BytesIO(bytes(32768)))
    game.set_emulation_speed(0)

    def tap(key, held=3, settle=25):
        game.button_press(key)
        game.tick(held)
        game.button_release(key)
        game.tick(settle)

    def ball():
        sprite = game.get_sprite(0)
        if sprite.on_screen:
            return sprite.x + 3, sprite.y + 8 + game.memory[0xff42]

    def lettering(x, y, expected):
        # Read the actual displayed map, including the tile offset. This also
        # catches corruption which might leave the scoring logic unaffected.
        alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-+ "
        start = 0x9800 + y * 32 + x
        ids = list(game.memory[start:start + len(expected)])
        assert ids == [alphabet.index(c) for c in expected], (x, y, expected, ids)

    def badge():
        return game.screen.image.crop((96, 0, 131, 8)).tobytes()

    def putt(turn, power, sink, confetti=True):
        for _ in range(abs(turn)):
            tap("right" if turn > 0 else "left", 2, 4)
        tap("a", power, 2)
        if not sink:
            game.tick(214)
            assert ball() is not None, "Setup shot unexpectedly sank"
            return
        for _ in range(210):
            if ball() is None:
                break
            game.tick()
        assert ball() is None, (turn, power, "Missed the cup")
        game.tick(18)
        ribbon = [game.get_sprite(i) for i in range(1, 11)]
        assert [obj.x for obj in ribbon] == list(range(40, 120, 8))
        assert all(16 <= obj.y <= 40 for obj in ribbon), "Ribbon intersects HUD"
        particles = game.screen.image.crop((0, 48, 160, 144)).tobytes()
        game.tick(12)
        if confetti:
            assert game.screen.image.crop((0, 48, 160, 144)).tobytes() != particles
        game.tick(170)

    try:
        game.tick(180)
        for key in ("start", "select", "right", "start"):
            tap(key)
        choose_round(game, round_index=2 if eighteen else 0)
        game.tick(150)
        first_badge = badge()
        for h, route in enumerate(routes):
            assert ball() == holes[h].tee, (h, "Wrong starting position", ball())
            assert badge() == first_badge, (h, "Wrong player at tee")
            if eighteen and h == 0:
                # BEE finishes early. ACE plays both remaining strokes
                # without passing back to a golfer already in the cup.
                putt(*PAR_ROUTES[0][0], False)
                assert badge() != first_badge and ball() == holes[0].tee
                putt(*route[0], True)
                tap("a", settle=100)
                for j in (1, 2):
                    assert badge() == first_badge
                    putt(*PAR_ROUTES[0][j], j == 2, confetti=False)
                tap("a", settle=150)
                continue
            for j, (turn, power) in enumerate(route):
                sink = j == len(route) - 1
                for golfer in range(2):
                    assert (badge() == first_badge) == (golfer == 0), (h, j, golfer, "Turn")
                    putt(turn, power, sink)
                    if sink and (h < len(routes) - 1 or not golfer):
                        tap("a", settle=150)
                    if not golfer and not j:
                        assert ball() == holes[h].tee, (h, "Second player's lie moved")
        scores = {"ACE": list(map(len, routes)), "BEE": list(map(len, routes))}
        if eighteen:
            scores["ACE"][0] = len(PAR_ROUTES[0])
        first, second = ("BEE", "ACE") if eighteen else ("ACE", "BEE")
        def check_winner():
            if eighteen:
                lettering(6, 6, "BEE")
                lettering(10, 6, "WINS")
            else:
                lettering(5, 6, "SHARED WIN")

        check_winner()
        for name, row in ((first, 9), (second, 13)):
            total = str(sum(scores[name]))
            lettering(1, row, "2" if eighteen and name == second else "1")
            lettering(5, row, name)
            lettering(11, row, "1" if eighteen and name == first else "0")
            lettering(19 - len(total), row, total)
        sky = game.screen.image.crop((0, 0, 160, 48)).tobytes()
        game.tick(13)
        assert sky != game.screen.image.crop((0, 0, 160, 48)).tobytes(), "Static fireworks"
        for name in (first, second, first):
            tap("right")
            lettering(3, 2, name)
            total = str(sum(scores[name]))
            for side in range(2 if eighteen else 1):
                if side:
                    tap("down")
                lettering(11, 2, "BACK 9" if side else "FRONT 9")
                nine = scores[name][side*9:side*9+9]
                for h, strokes in enumerate(nine):
                    lettering(10, 4+h, str(strokes))
                subtotal = str(sum(nine))
                lettering(11-len(subtotal), 14, subtotal)
                lettering(11-len(total), 15, total)
                if side:
                    tap("up")
        tap("left")
        lettering(3, 2, second)
        tap("b")
        check_winner()
        tap("a", settle=175)
        assert ball() == HOLES[0].tee and badge() == first_badge
        putt(*QUICK_ROUTES[0][0], True)
        tap("a", settle=80)
        assert ball() == HOLES[0].tee and badge() != first_badge, "Lost player two on replay"
    finally:
        game.stop(save=False)


if __name__ == "__main__":
    cart = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "PocketPutt.gbc"
    playtest(cart)
    playtest(cart, eighteen=True)
    print("Passed two-player turns, ribbons, tied and outright wins, both nines, cards and replay.")
