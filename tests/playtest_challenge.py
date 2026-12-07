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


# Clockwise aim clicks, charge frames and wait frames before aiming.
CHALLENGE_ROUTES = (
    (  # Park front
        ((-10, 90, 0),),
        ((3, 90, 0), (-15, 90, 0), (51, 90, 0)),
        ((4, 90, 0), (1, 90, 0)),
        ((3, 42, 0), (-3, 54, 0)),
        ((3, 42, 0), (0, 78, 0), (-3, 78, 0), (3, 54, 0), (0, 2, 0)),
        ((15, 90, 0),),
        ((11, 18, 0), (0, 90, 0), (0, 30, 0)),
        ((0, 78, 0), (-15, 90, 0), (0, 54, 0)),
        ((-2, 90, 0), (0, 18, 0)),
    ),
    (  # Park back
        ((-1, 90, 0), (9, 78, 0)),
        ((9, 90, 0),),
        ((66, 78, 0), (0, 54, 0)),
        ((0, 90, 0), (5, 90, 0), (20, 90, 0), (0, 90, 0)),
        ((-9, 90, 0), (12, 66, 0), (0, 90, 0)),
        ((-30, 90, 0),),
        ((-1, 90, 0), (19, 90, 0), (0, 30, 0)),
        ((-4, 66, 0), (2, 90, 0), (-2, 90, 0), (0, 90, 0)),
        ((-6, 90, 0), (6, 90, 0), (2, 66, 0), (-4, 54, 0)),
    ),
    (  # Magnolia front
        ((0, 90, 0), (0, 30, 0)),
        ((0, 54, 0), (12, 66, 0), (20, 90, 0)),
        ((0, 2, 0), (0, 18, 0), (-1, 90, 0)),
        ((0, 90, 0), (0, 2, 0)),
        ((0, 18, 27), (0, 66, 0), (0, 42, 0), (1, 30, 0)),
        ((-28, 90, 0),),
        ((26, 42, 0), (6, 78, 0)),
        ((0, 78, 0), (20, 90, 0), (-12, 66, 0), (0, 90, 0)),
        ((-1, 90, 0), (0, 54, 0)),
    ),
    (  # Magnolia back
        ((5, 90, 0), (0, 54, 0)),
        ((-16, 90, 0), (0, 90, 0), (0, 90, 0)),
        ((4, 30, 0), (14, 90, 0)),
        ((-4, 90, 0), (5, 90, 0), (-20, 90, 0)),
        ((0, 18, 0), (4, 90, 0), (0, 90, 0)),
        ((14, 78, 0), (11, 90, 0), (-10, 78, 0)),
        ((1, 90, 0), (0, 2, 0)),
        ((0, 30, 0), (-2, 42, 0), (0, 42, 0), (0, 18, 0)),
        ((-2, 42, 0), (7, 66, 0), (-3, 66, 0), (-1, 78, 0)),
    ),
)


def play_round(cart, course, mode):
    """Play from a clean boot through score submission using just the joypad."""
    sys.path.insert(0, str(ROOT / "design"))
    from championship import HOLES as front
    from back_nine import HOLES as back
    from magnolia import HOLES as magnolia
    from pelican import HOLES as pelican
    from pelican_routes import CHALLENGE_ROUTES as bay_routes
    holes = (front + back, magnolia, pelican)[course]
    routes = bay_routes if course == 2 else CHALLENGE_ROUTES[2*course] + CHALLENGE_ROUTES[2*course+1]
    assert len(holes) == len(routes) == 18
    if mode != 2:
        holes = holes[mode*9:mode*9+9]
        routes = routes[mode*9:mode*9+9]
    total = sum(map(len, routes))
    board = (9 if course == 2 else course*3) + mode
    ram = BytesIO(bytes(32768))
    game = PyBoy(str(cart), window="null", ram_file=ram)
    game.set_emulation_speed(0)

    def tap(key, held=3, settle=24):
        game.button(key, delay=held)
        game.tick(held+settle)

    try:
        game.tick(180)
        keys = "start select down right start".split()
        keys += ["down"] * course
        for key in keys + ["a"] + ["down"]*mode + ["a", "a"]:
            tap(key)
        game.tick(130)
        for h, shots in enumerate(routes):
            sp = game.get_sprite(0)
            assert (sp.x+3,sp.y+8+game.memory[0xff42]) == holes[h].tee, (h, sp)
            for clicks, held, delay in shots:
                if delay:
                    game.tick(delay)
                for _ in range(abs(clicks)):
                    tap("right" if clicks>0 else "left", 2, 4)
                tap("a", held, 190)
            if h < len(holes)-1:
                assert any(64 <= game.get_sprite(i).tile_identifier <= 82 and
                           game.get_sprite(i).on_screen for i in range(18)), h
                tap("a", 3, 150)
        game.tick(180)
        end = 0x9800 + 32*15 + 16
        assert game.memory[0,end:end+2] == [64+int(d) for d in str(total)], (board, total)
        for _ in range(5 if mode == 2 else 4):
            tap("a")
    finally:
        ram.seek(0)
        game.stop(save=True, ram_file=ram)
    data = ram.getvalue()[3*8192:]
    slot = 0x600 + board*128
    assert data[slot:slot+8] == bytes((0xc5,11+board,0,total,0)) + b"AAA"
    assert data[0x900:0xa80] == bytes(0x180), "Challenge changed Pelican Classic scores"
    print(("Park", "Magnolia", "Pelican Bay")[course], "Challenge", ("Front", "Back", "All 18")[mode], total, "strokes")
    assert data[0x200:0x500] == bytes(0x300), "Challenge changed Classic scores"


if __name__ == "__main__":
    cart = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/PocketPutt.gbc"
    playtest(cart)
    for course in range(3):
        for mode in range(3):
            play_round(cart, course, mode)
    print("Passed moving mill, slope, sand, water, sliding bridge, tunnel, rough and rotor.")
