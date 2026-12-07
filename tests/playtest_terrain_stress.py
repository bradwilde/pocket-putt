"""Check that the dots follow the mill while Down and A are held in the emulator."""
from io import BytesIO
from pathlib import Path
import sys

from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[1]


# Millpond at the default two-degree heading index of 154. On each of the
# eight fixed blade poses, take one-pixel steps and sample at 16px intervals
# until the second rebound or the fifth marker. Three poses share paths.
APPROACH = frozenset({(78, 116), (88, 103)})
PATHS = {APPROACH.union(tail) for tail in (
    ((80, 91),),
    ((90, 87), (92, 72), (93, 56)),
    ((82, 106), (69, 115), (56, 125)),
    ((79, 98), (63, 96)),
    ((100, 93), (113, 83)),
)}


def playtest(rom):
    game = PyBoy(str(rom), window="null", ram_file=BytesIO(bytes(32768)))
    game.set_emulation_speed(0)

    def tap(key):
        game.button(key, delay=3)
        game.tick(27)

    def sample():
        # Millpond uses a three-sprite obstacle, a ball and five sight dots.
        # Sprite draw order changes, so identify them by their pattern slots.
        sprites = [game.get_sprite(i) for i in range(9)]
        visible = [(s.tile_identifier, s.x + 3, s.y + 8) for s in sprites if s.on_screen]
        ball = [(x, y) for tile, x, y in visible if tile == 0]
        mill = [tile for tile, x, y in visible if 8 <= tile < 56]
        dots = frozenset((x, y) for tile, x, y in visible if tile == 2)
        assert ball == [(69, 129)], ("Ball moved while reading bank", ball)
        assert len(mill) == 3, ("Mill lost a blade", visible)
        return (min(mill) - 8) // 6, dots

    def check_bank(held):
        game.tick(30)
        phases, paths = set(), set()
        for _ in range(200):
            game.tick()
            phase, dots = sample()
            assert APPROACH <= dots, (held, "Approach dots flickered", dots)
            assert dots in PATHS, (held, "Mixed detours from two blade angles", dots)
            phases.add(phase)
            # The furthest dot moves to both sides of the initial line.
            paths.add(dots)
        assert len(phases) == 8, (held, "Mill stalled", phases)
        assert len(paths) >= 3, (held, "Bank dots froze as mill turned", paths)
        assert any(x < 69 for path in paths for x, _ in path), (held, "No left bank")
        assert any(x > 100 for path in paths for x, _ in path), (held, "No right bank")

    try:
        game.tick(180)
        for key in "start select down right start a a a".split():
            tap(key)
        game.tick(130)
        _, original = sample()
        assert len(original) == 5
        game.button_press("down")
        check_bank("Down")
        game.button_press("a")
        check_bank("Down+A")
        game.button_release("down")
        game.tick(35)
        assert sample()[1] == original, "Near sight did not return while charging"
        tap("b")
        game.button_release("a")
        game.tick(70)
        assert sample()[1] == original, "Cancel fired a stroke or changed the aim"
    finally:
        game.stop(save=False)


if __name__ == "__main__":
    playtest(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/PocketPutt.gbc")
    print("Verified moving bank preview with Down and Down+A, fixed approach dots and cancel.")
