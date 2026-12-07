"""Exercise canceled charges, bank guides and buffered hole advances on all 54 holes."""
from io import BytesIO
from math import dist
from pathlib import Path
import sys

from pyboy import PyBoy

from back_nine_routes import QUICK_ROUTES as BACK_ROUTES
from front_nine_routes import QUICK_ROUTES as FRONT_ROUTES
from magnolia_routes import QUICK_ROUTES as MAGNOLIA_ROUTES
from pelican_routes import QUICK_ROUTES as BAY_ROUTES
from round_start import choose_round
from course_view import static_view

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "design"))
from back_nine import HOLES as BACK
from championship import HOLES as FRONT
from magnolia import HOLES as MAGNOLIA
from pelican import HOLES as BAY


def tap(game, key, held=3, settle=6):
    game.button(key, delay=held)
    game.tick(held + settle)


def point(game, slot):
    sprite = game.get_sprite(slot)
    if sprite.on_screen:
        return sprite.x + 3, sprite.y + 8 + game.memory[0xff42]


def check_controls(game, hole, scrolling):
    screen = static_view(game, hole.slug)
    if scrolling:
        game.button_press("up")
        game.tick(90)
        tap(game, "a", 36)
        game.button_release("up")
        game.tick(90)
        assert static_view(game, hole.slug) == screen, (hole.name, "putt during look-ahead")

    game.button_press("a")
    game.tick(40)
    tap(game, "b")
    game.button_release("a")
    game.tick(40)
    assert static_view(game, hole.slug) == screen, (hole.name, "cancel charge at tee")

    # Compare the actual path of a full-strength shot with every visible bank
    # marker. Restore the tee before playing the scored round.
    checkpoint = BytesIO()
    game.save_state(checkpoint)
    near = tuple(point(game, slot) for slot in range(1, 7))
    game.button_press("down")
    game.tick(20)
    bank = tuple(point(game, slot) for slot in range(1, 7))
    guide = [p for p in bank if p is not None]
    game.button_press("a")
    game.tick(8)
    game.button_release("down")
    game.tick(35)
    assert tuple(point(game, slot) for slot in range(1, 7)) == near, (hole.name, "charging near sight")
    game.button_press("down")
    game.tick(60)
    assert tuple(point(game, slot) for slot in range(1, 7)) == bank, (hole.name, "charging bank sight")
    game.button_release("down")
    game.button_release("a")
    path = [hole.tee]
    for _ in range(170):
        game.tick()
        if (ball := point(game, 0)) is None:
            break
        path.append(ball)
    assert all(min(dist(marker, p) for p in path) <= 4.25 for marker in guide), (
        hole.name, "bank preview missed the shot", guide, path[-1])
    checkpoint.seek(0)
    game.load_state(checkpoint)


def play_course(rom, holes, routes, course):
    game = PyBoy(str(rom), window="null", ram_file=BytesIO(bytes(32768)),
                 sound_emulated=True, sound_volume=100)
    game.set_emulation_speed(0)
    try:
        game.tick(180)
        tap(game, "start", settle=20)
        if course == 2:
            tap(game, "left", settle=25)
        choose_round(game, magnolia=course == 1, round_index=2)
        game.tick(145)
        for i, (hole, route) in enumerate(zip(holes, routes, strict=True)):
            game.tick(90)  # Let the incoming scene finish its palette fade.
            assert point(game, 0) == hole.tee, (hole.name, "wrong tee after buffered A")
            check_controls(game, hole, scrolling=course != 0 or i != 0)
            for j, (turn, power) in enumerate(route):
                for _ in range(abs(turn)):
                    tap(game, "right" if turn > 0 else "left")
                if j + 1 < len(route):
                    tap(game, "a", power, settle=170)
                    assert point(game, 0) is not None, (hole.name, "unexpected cup")
                    continue

                game.button_press("a")
                game.tick(power)
                game.button_release("a")
                sunk = None
                chord_frames = 0
                for frame in range(300):
                    game.tick(1, True, True)
                    if sunk is None and point(game, 0) is None:
                        sunk = frame
                    if sunk is None:
                        continue
                    if i + 1 < len(holes):
                        if frame == sunk + 1:
                            game.button_press("a")
                        elif frame == sunk + 4:
                            game.button_release("a")
                    pcm = game.sound.ndarray[:game.sound.raw_buffer_head // 2]
                    if (game.memory[0xff26] & 7) == 7 and game.memory[0xff17] == 0xa3 and int(pcm.max()) - int(pcm.min()) > 1:
                        chord_frames += 1
                        assert point(game, 0) is None, (hole.name, "fanfare crossed into next tee")
                assert sunk is not None and chord_frames >= 30, (hole.name, "cup audio", chord_frames)
        # Hole 18 advances to the summary on its own. The two page totals
        # must also agree after all the canceled and restored strokes.
        address = 0x9800 + 15 * 32 + 16
        total = [64 + int(d) for d in str(sum(map(len, routes)))]
        for _ in range(2):
            assert game.memory[0, address:address + 2] == total
            tap(game, "right")
    finally:
        game.stop(save=False)


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/PocketPutt.gbc"
    play_course(path, FRONT + BACK, FRONT_ROUTES + BACK_ROUTES, 0)
    play_course(path, MAGNOLIA, MAGNOLIA_ROUTES, 1)
    play_course(path, BAY, BAY_ROUTES, 2)
    print("Verified canceled charges, bank sight, audible cup celebrations and advance timing on all 54 holes.")
