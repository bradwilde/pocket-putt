"""Verify all eight terrain responses against one controlled putt in the ROM.

The fixture repositions a feature in isolated emulator WRAM. The actual setup,
charge, ball trajectory, penalty and handoffs use the native game throughout.
"""
import sys
from io import BytesIO
from math import dist
from pathlib import Path

from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[1]


def playtest(cart):
    game = PyBoy(str(cart), window="null", ram_file=BytesIO(bytes(32768)))
    game.set_emulation_speed(0)

    def tap(key, held=3, settle=24):
        game.button(key, delay=held)
        game.tick(settle + held)

    def ball():
        sp = game.get_sprite(0)
        if sp.on_screen:
            return sp.x + 3, sp.y + 8 + game.memory[0xff42]

    try:
        game.tick(180)
        for key in "start select down right start a a a".split():
            tap(key)
        game.tick(130)
        tee = (69, 129)
        assert ball() == tee
        ram = bytes(game.memory[0xc000:0xde00])
        # Millpond's authored feature. Discover its address again after linking.
        key = bytes([0, 91, 96, 0, 0])
        assert ram.count(key) == 1
        addr = 0xc000 + ram.index(key)
        checkpoint = BytesIO()
        game.save_state(checkpoint)

        def run(kind, delay=0, x=81):
            checkpoint.seek(0)
            game.load_state(checkpoint)
            game.tick(delay + 1)
            game.memory[addr:addr+5] = [kind, x, 113, 114, 48]
            tap("a", 2, 155)
            return ball()

        clear = run(3, x=121)
        assert clear == (87, 105)
        assert run(1)[0] > clear[0], "Slope did not curve right"
        assert dist(tee, run(2)) < dist(tee, run(6)) < dist(tee, clear)
        assert run(3) == tee, "Water failed to return to the pre-shot position"
        penalty_hud = game.screen.image.crop((145, 0, 160, 8)).tobytes()
        assert run(5)[1] < 48, "Tunnel failed to transfer the moving ball"
        assert penalty_hud != game.screen.image.crop((145, 0, 160, 8)).tobytes()
        for kind in (0, 4, 7):
            results = {run(kind, delay) for delay in range(0, 72, 9)}
            if kind == 4:
                assert results == {clear, tee}, ("Bridge", results)
            else:
                assert len(results) >= 3, (kind, results)
    finally:
        game.stop(save=False)


def front_nine(cart):
    """Replay a real round including moving gates without changing memory."""
    from front_nine_routes import PAR_ROUTES, QUICK_ROUTES
    sys.path.insert(0, str(ROOT / "design"))
    from championship import HOLES
    routes = list(QUICK_ROUTES)
    routes[0] = ((-9, 90),)
    routes[3] = routes[3][:2]  # Station tunnel
    routes[4] = PAR_ROUTES[4]
    routes[6] = ((16, 90), (-20, 90), (0, 90))
    ram = BytesIO(bytes(32768))
    game = PyBoy(str(cart), window="null", ram_file=ram)
    game.set_emulation_speed(0)

    def tap(key, held=3, settle=24):
        game.button(key, delay=held)
        game.tick(held+settle)

    try:
        game.tick(180)
        for key in "start select down right start a a a".split():
            tap(key)
        game.tick(130)
        for h, shots in enumerate(routes):
            sp = game.get_sprite(0)
            assert (sp.x+3,sp.y+8+game.memory[0xff42]) == HOLES[h].tee, (h, sp)
            for clicks, held in shots:
                for _ in range(abs(clicks)):
                    tap("right" if clicks>0 else "left", 2, 4)
                tap("a", held, 190)
            if h < 8:
                assert any(64 <= game.get_sprite(i).tile_identifier <= 82 and
                           game.get_sprite(i).on_screen for i in range(18)), h
                tap("a", 3, 150)
        game.tick(180)
        end = 0x9800 + 32*15 + 16
        assert game.memory[0,end:end+2] == [66,66], "Expected 22 on the Challenge card"
        for _ in range(4):
            tap("a")
    finally:
        ram.seek(0)
        game.stop(save=True, ram_file=ram)
    data = ram.getvalue()[3*8192:]
    assert data[0x600:0x608] == bytes((0xc5,11,0,22,0)) + b"AAA"
    assert data[0x200:0x500] == bytes(0x300), "Challenge changed Classic scores"


if __name__ == "__main__":
    cart = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/PocketPutt.gbc"
    playtest(cart)
    front_nine(cart)
    print("Passed moving mill, slope, sand, water, sliding bridge, tunnel, rough and rotor.")
