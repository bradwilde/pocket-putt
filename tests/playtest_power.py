"""Exercise the power ladder, both sights and cushion joints on the cartridge."""
from io import BytesIO
from math import dist
from pathlib import Path
import sys

from pyboy import PyBoy

from round_start import choose_round

from front_nine_routes import FULL_POWER_FRAMES, QUICK_ROUTES
from magnolia_routes import QUICK_ROUTES as MAGNOLIA_ROUTES
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "design"))
from championship import HOLES


def check_corner_lies(game, point):
    def tap(button, held=2):
        game.button(button, delay=held)
        game.tick(held + 6)

    def turn(clicks):
        for _ in range(abs(clicks)):
            tap("right" if clicks > 0 else "left")

    def shoot(held):
        game.button_press("a")
        game.tick(held)
        game.button_release("a")
        path = []
        for _ in range(160):
            game.tick()
            if (p := point(0)) is not None:
                path.append(p)
        return path

    # Start from the completed Millpond. Reach a tight joint through two
    # legal putts, then shoot out of the corner with a full stroke.
    for hole in range(1, 5):
        tap("a")
        # A buffered advance can still be finishing the fanfare and fade.
        for _ in range(260):
            game.tick()
            if point(0) == HOLES[hole].tee:
                break
        else:
            raise AssertionError(f"{HOLES[hole].name} did not reach its tee")
        game.tick(10)
        if hole in (3, 4):
            tee = BytesIO()
            game.save_state(tee)
            if hole == 3:
                setup, lie, followup, rest = [(-4,2),(1,2)], (79,218), 14, (104,173)
            else:
                setup, lie, followup, rest = [(2,2),(1,FULL_POWER_FRAMES)], (119,110), 30, (44,38)
            for clicks, held in setup:
                turn(clicks)
                path = shoot(held)
            assert path[-1] == lie, (hole, path[-1])
            turn(followup)
            path = shoot(FULL_POWER_FRAMES)
            assert max(dist(lie, p) for p in path) > 45 and path[-1] == rest, (hole, lie, path[-1])
            if hole == 4:
                return
            tee.seek(0)
            game.load_state(tee)
        for clicks, held in QUICK_ROUTES[hole]:
            turn(clicks)
            shoot(held)
        assert point(0) is None

def check_putting(rom):
    game = PyBoy(str(rom), window="null", sound_emulated=False)
    game.set_emulation_speed(0)

    def point(slot):
        sprite = game.get_sprite(slot)
        return (sprite.x + 3, sprite.y + 8 + game.memory[0xff42]) if sprite.on_screen else None

    def guide():
        return [p for i in range(1, 7) if (p := point(i)) is not None]

    try:
        game.tick(180)
        game.button("start")
        game.tick(30)
        choose_round(game)
        game.tick(90)
        tee = point(0)
        assert tee == (69, 129)
        normal = guide()
        game.button_press("down")
        game.tick(18)  # Six pixels per frame, plus display latency for the last marker.
        extended = guide()
        assert point(0) == tee
        assert len(extended) == 6
        assert max(dist(tee, p) for p in extended) > max(dist(tee, p) for p in normal) + 25
        game.button_release("down")
        game.tick(8)
        assert guide() == normal, "Releasing Down must restore the near-field sight"
        snapshot = BytesIO()
        game.save_state(snapshot)

        game.button_press("right")
        game.tick(4)
        first_click = guide()
        game.tick(6)
        assert guide() == first_click
        game.tick(90)
        game.button_release("right")
        game.tick(3)  # Allow the last submitted sprite positions to reach OAM.
        swept = guide()
        game.tick(10)
        assert swept != first_click and guide() == swept and point(0) == tee
        # From the mill tee this crosses horizontal and points back toward
        # the near rail. The slow repeated tap cadence never reaches it here.
        assert swept and all(y >= tee[1] for _, y in swept), swept

        def meter():
            # Read the bottom row of all eight bars on the rendered screen.
            screen = game.screen.image
            return [screen.getpixel((99 + 8 * i, 14)) for i in range(8)]

        def putt(frames, expected_meter=None, bank=False, switch_before=None):
            snapshot.seek(0)
            game.load_state(snapshot)
            if bank:
                game.button_press("down")
                if switch_before is not None:
                    game.tick(20)
            game.button_press("a")
            if switch_before is None:
                game.tick(frames, True)
            else:
                game.tick(frames - switch_before)
                if bank:
                    game.button_release("down")
                else:
                    game.button_press("down")
                game.tick(switch_before, True)
            assert point(0) == tee, "Holding A must keep the ball at its lie"
            if expected_meter is not None:
                assert meter() == expected_meter, f"Wrong power display after {frames} frames"
            game.button_release("a")
            if bank or switch_before is not None:
                game.button_release("down")
            path = []
            for _ in range(190):
                game.tick()
                path.append(point(0))
            assert None not in path and len(set(path[-15:])) == 1
            return path

        # These are the eight original shot endpoints from the Millpond tee.
        # Check both sides of each twelve-frame selection window, allowing
        # two frames for the input poll and the LCD to show the new segment.
        rests = [(87, 105), (97, 92), (108, 78), (98, 85),
                 (83, 98), (68, 111), (52, 124), (37, 133)]
        # A brief putt can start while the previous frame's Down press is
        # still drawing the bank guide. Its charge starts on the actual press.
        for held in (2, 4, 13):
            snapshot.seek(0)
            game.load_state(snapshot)
            game.button_press("down")
            game.tick()
            game.button("a", delay=held)
            game.tick(held + 12)
            game.button_release("down")
            game.tick(150)
            assert point(0) == rests[(held - 1) // 12], ("A just after Down", held, point(0))
        snapshot.seek(0)
        game.load_state(snapshot)
        game.button_press("a")
        game.tick(6, True)
        lit, unlit = meter()[:2]
        assert lit != unlit
        assert putt(2)[-1] == rests[0], "A quick tap must still take a short putt"
        for index, rest in enumerate(rests):
            bars = [lit] * (index + 1) + [unlit] * (7 - index)
            for held in (12 * index + 4, 12 * (index + 1) - 1):
                assert putt(held, bars)[-1] == rest, (held, rest)
            # Press the bank sight and A together, then release at the first
            # LCD frame that selects this power on the original short sight.
            assert putt(12 * index + 1, bank=True)[-1] == rest, ("Down+A", index + 1)
        # A guide refresh can outlast the physical A press. Switching it in
        # either direction near a cutoff must retain the same shot strength.
        for cutoff in (13, 49, 85):
            for held in (cutoff - 1, cutoff):
                for bank in (False, True):
                    for lead in (1, 3):
                        rest = putt(held, bank=bank, switch_before=lead)[-1]
                        assert rest == rests[(held - 1) // 12], (held, bank, lead, rest)
        snapshot.seek(0)
        game.load_state(snapshot)
        game.button_press("a")
        game.tick(3)
        game.button_press("down")
        game.tick(24)
        assert guide() == extended, "Charging bank sight did not reach its six projected markers"
        game.button_release("down")
        game.tick(12)
        assert guide() == normal, "Charging near-field sight did not restore its markers"
        game.button_release("a")
        game.tick(200)
        full = putt(FULL_POWER_FRAMES)
        assert putt(300, [lit] * 8)[-1] == full[-1], "Full power must latch across a timer wrap"
        # Every projected marker, including those past the initial angled
        # timber face, must fall on the actual shot. A fast shot can advance
        # three pixels between samples.
        assert all(min(dist(p, actual) for actual in full) <= 3 for p in extended)
        assert max(x for x, _ in extended) < tee[0] + 55, "The sight continued through the rail"

        assert 27 < dist(tee, rests[0]) < 32 and rests[-1] == full[-1]
        # The different releases must stop progressively farther along the
        # same banked path, even after it changes direction.
        rest_frames = [min(range(len(full)), key=lambda i: dist(rest, full[i])) for rest in rests]
        assert all(a < b for a, b in zip(rest_frames, rest_frames[1:])), rest_frames

        # Leave a six-pixel tap-in. The cup catches the ball before the
        # first marker in either sight, so neither may point through the pin.
        snapshot.seek(0)
        game.load_state(snapshot)
        for _ in range(8):
            game.button("left", delay=2)
            game.tick(6)
        game.button("a", delay=FULL_POWER_FRAMES)
        game.tick(FULL_POWER_FRAMES + 168)
        assert point(0) == (139, 40)
        assert not guide(), "Near-field sight continued past the cup"
        game.button_press("down")
        game.tick(12)
        assert not guide(), "Bank sight continued past the cup"
        game.button_release("down")
        game.tick(4)
        game.button("a", delay=2)
        game.tick(32)
        assert point(0) is None, "The predicted tap-in did not sink"
        game.tick(120)
        check_corner_lies(game, point)
    finally:
        game.stop(save=False)


def check_magnolia_joint(rom):
    game = PyBoy(str(rom), ram_file=BytesIO(bytes(32768)), window="null", sound_emulated=False)
    game.set_emulation_speed(0)

    def turn(clicks):
        for _ in range(abs(clicks)):
            game.button("right" if clicks > 0 else "left", delay=2)
            game.tick(7)

    def ball():
        sprite = game.get_sprite(0)
        if sprite.on_screen:
            return sprite.x + 3, sprite.y + 8 + game.memory[0xff42]

    try:
        game.tick(180)
        game.button("start")
        game.tick(45)
        choose_round(game, magnolia=True)
        game.tick(130)
        # Check each stage of the long Tea Olive guide at the first cutoff.
        tee = BytesIO()
        game.save_state(tee)
        for delay in range(1, 17):
            game.button_press("down")
            game.tick(delay)
            game.button("a", delay=13)
            game.tick(16)
            game.button_release("down")
            game.tick(170)
            assert ball() == (50, 163), ("Tea Olive bank timing", delay, ball())
            tee.seek(0)
            game.load_state(tee)

        for route in MAGNOLIA_ROUTES[:3]:
            for clicks, held in route:
                turn(clicks)
                game.button("a", delay=held)
                game.tick(held + 210)
            assert ball() is None
            game.button("a", delay=2)
            game.tick(145)

        # This long bank read previously delayed the level-two release by
        # one LCD frame. Turn it on with six frames left in a 13-frame hold.
        tee = BytesIO()
        game.save_state(tee)
        turn(7)
        game.button_press("a")
        game.tick(7)
        game.button_press("down")
        game.tick(6)
        game.button_release("a")
        game.button_release("down")
        game.tick(200)
        assert ball() == (73, 121), ("Flowering Crab Apple bank timing", ball())
        tee.seek(0)
        game.load_state(tee)

        # Two ordinary putts on Flowering Crab Apple reach the junction at
        # (65,81). The third used to oscillate one pixel for the whole stroke.
        for clicks, held, rest in ((-8, 2, (48, 124)), (-9, 18, (65, 81)),
                                   (-5, FULL_POWER_FRAMES, (46, 114))):
            turn(clicks)
            game.button("a", delay=held)
            game.tick(held + 200)
            assert ball() == rest, ("Flowering Crab Apple", rest, ball())
    finally:
        game.stop(save=False)


if __name__ == "__main__":
    rom = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "build/PocketPutt.gbc"
    check_putting(rom)
    check_magnolia_joint(rom)
    print("Passed the eight-step meter, original shot distances, full-power latch, held aim, cup and bank sights, and corner recovery on both courses.")
