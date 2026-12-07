"""Check both sights against real putts, including second lies and sustained turns."""
from io import BytesIO
from math import dist
from pathlib import Path
import sys

from pyboy import PyBoy

from playtest_twilight import COURSES, ROUTES
from playtest_challenge import CHALLENGE_ROUTES
from pelican_routes import CHALLENGE_ROUTES as BAY

CHALLENGE = (CHALLENGE_ROUTES[0] + CHALLENGE_ROUTES[1],
             CHALLENGE_ROUTES[2] + CHALLENGE_ROUTES[3], BAY)


def play(cart, course, challenge):
    g = PyBoy(str(cart), window="null", ram_file=BytesIO(bytes(32768)))
    g.set_emulation_speed(0)
    probes = markers = turns = 0

    def tap(key, held=3, settle=24):
        g.button(key, delay=held)
        g.tick(held + settle)

    def turn(clicks):
        for _ in range(abs(clicks)):
            tap("right" if clicks > 0 else "left", 2, 4)

    def sprites(tile):
        sy = g.memory[0xff42]
        return [(s.x+3, s.y+8+sy) for s in (g.get_sprite(i) for i in range(12))
                if s.on_screen and s.tile_identifier == tile]

    def save():
        snapshot = BytesIO()
        g.save_state(snapshot)
        return snapshot.getvalue()

    def sweep(key):
        nonlocal turns
        g.button_press("down")
        g.tick(36)
        assert sprites(2), (case, "no bank at tee")
        g.button_press(key)
        seen = set()
        for i in range(110):
            g.tick()
            dots = tuple(sprites(2))
            assert dots, (case, "lost bank during sweep", key, i)
            if i >= 55:
                seen.add(dots)
        assert len(seen) >= 5, (case, "frozen bank during sweep", key)
        turns += 1
        g.button_release(key)
        g.button_release("down")
        g.tick(40)

    def compare(clicks):
        nonlocal probes, markers
        # The guide predicts the current pose. Keep it still only in this
        # replay branch, so a blade cannot rotate after the ball is hit.
        # The sweeps and the scored route use the normal moving features.
        def tick(frames):
            if not moving:
                g.tick(frames)
                return
            for _ in range(frames):
                g.memory[feature+6] = 0
                g.tick()

        turn(clicks)
        start = sprites(0)
        assert len(start) == 1, (case, start)
        tick(45)
        near = sprites(2)
        g.button_press("down")
        tick(40)
        bank = sprites(2)
        if start == [hole.tee]:
            assert near and bank, (case, clicks, "empty tee sight")
        if challenge and course == 1 and h == 2 and start == [(59, 154)] and clicks == 0:
            assert any(dist(start[0], p) <= 7 for p in bank), "No dot before tunnel"
        g.button_press("a")
        tick(37)
        assert sorted(sprites(2)) == sorted(bank), (case, "charging bank")
        g.button_release("down")
        tick(63)
        assert sorted(sprites(2)) == sorted(near), (case, "charging near")
        assert start == sprites(0)
        g.button_release("a")
        path = start[:]
        for i in range(145):
            tick(1)
            ball = sprites(0)
            if not ball:
                break
            path.extend(ball)
            if i == 6:
                assert not sprites(2), (case, "dots during roll")
        # Fast putts advance up to three steps between displayed frames.
        # A tunnel can jump straight past an intermediate sample.
        for dot in near + bank:
            assert min(dist(dot, p) for p in path) <= 4.25, (
                case, start, clicks, "missed marker", dot, path[-1])
        markers += len(near) + len(bank)
        probes += 1

    try:
        g.tick(180)
        tap("start")
        if challenge:
            for key in "select down right start".split():
                tap(key)
        # Discover the feature address from Millpond in this build. The
        # five-byte feature is followed by the obstacle phase and tick.
        if challenge:
            menu = save()
            for key in "a a a".split():
                tap(key)
            g.tick(130)
            ram = bytes(g.memory[0xc000:0xde00])
            mill = bytes([0, 91, 96, 0, 0])
            assert ram.count(mill) == 1
            feature = 0xc000 + ram.index(mill)
            assert g.memory[feature+5] < 8 and g.memory[feature+6] < 9
            g.load_state(BytesIO(menu))
        for _ in range(course):
            tap("down")
        for key in "a down down a a".split():
            tap(key)
        g.tick(130)
        routes = CHALLENGE[course] if challenge else ROUTES[course]
        for h, (hole, route) in enumerate(zip(COURSES[course], routes, strict=True)):
            case = (course, challenge, h+1)
            assert sprites(0) == [hole.tee], (case, "wrong tee", sprites(0))
            moving = challenge and g.memory[feature] in (0, 4, 7)
            tee = save()
            for key in ("left", "right"):
                sweep(key)
                g.load_state(BytesIO(tee))
            for clicks in (0, -19, 23):
                compare(clicks)
                g.load_state(BytesIO(tee))
            # Make a soft opening putt even on holes with a hole-in-one route.
            tap("a", 2, 190)
            assert sprites(0) and sprites(0) != [hole.tee], (case, "no second lie")
            lie = save()
            for clicks in (0, 13):
                compare(clicks)
                g.load_state(BytesIO(lie))
            g.load_state(BytesIO(tee))
            if course == 0 and h == 1:
                turn(3)
                tap("a", 90, 190)
                assert sprites(0) == [(103, 135)]
                assert sprites(2), "Near guide lost on an immediate rail rebound"
                compare(0)
                g.load_state(BytesIO(tee))
            if challenge and course == 0 and h == 11:
                turn(4)
                tap("a", 18, 190)
                assert sprites(0) == [(88, 78)]
                g.button_press("down")
                g.tick(40)
                # This blade clips the guide to one dot in just one pose.
                # A slow refresh that always skips that pose looks frozen.
                # The fifth projected dot at y=155 is below the viewport.
                paths = set()
                for _ in range(240):
                    g.tick()
                    paths.add(tuple(sorted(sprites(2))))
                assert paths == {((84, 93),), ((84, 93), (89, 109), (93, 124), (97, 139))}, (
                    "skipped or mixed rotor pose", paths)
                g.button_release("down")
                g.tick(30)
                g.load_state(BytesIO(tee))
            if challenge and course == 2 and h == 0:
                # A full stroke across this patch of deep sand stops at
                # step 74. Four bank dots are reachable, the fifth is not.
                turn(-9)
                tap("a", 18, 190)
                assert sprites(0) == [(32, 114)]
                turn(31)
                g.button_press("down")
                g.tick(60)
                assert len(sprites(2)) == 4 and (48, 116) in sprites(2)
                g.button_release("down")
                g.tick(40)
                compare(0)
                assert sprites(0) == [(38, 112)]
                g.load_state(BytesIO(tee))
            for clicks, held, *wait in route:
                if wait and wait[0]:
                    g.tick(wait[0])
                turn(clicks)
                tap("a", held, 190)
            assert not sprites(0), (case, "route failed")
            if h < 17:
                tap("a", 3, 150)
        print(("Park", "Magnolia", "Pelican Bay")[course],
              "Challenge" if challenge else "Classic", turns, "sweeps,",
              probes, "putts,", markers, "markers", flush=True)
    finally:
        g.stop(save=False)


if __name__ == "__main__":
    rom = Path(sys.argv[1]) if len(sys.argv)>1 else Path("build/PocketPutt.gbc")
    for mode in (False, True):
        for index in range(3):
            play(rom, index, mode)
