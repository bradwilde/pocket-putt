"""Verify course effects and the Park Records music in the ROM's stereo PCM."""
from io import BytesIO
from pathlib import Path
import sys

from pyboy import PyBoy

from round_start import choose_round

from front_nine_routes import FULL_POWER_FRAMES, QUICK_ROUTES


def playtest_audio(rom, full_board=False):
    ram = bytearray(32768)
    if full_board:
        # Five tied rounds fill the board. An equally good round skips initials.
        bank = 3 * 8192
        ram[bank+512:bank+543] = bytes((0xc5, 5, 0)) + (bytes((sum(map(len, QUICK_ROUTES)),0)) + b"ACE") * 5 + b"ACE"
    game = PyBoy(str(rom), ram_file=BytesIO(ram), window="null", sound_emulated=True, sound_volume=100)
    game.set_emulation_speed(0)

    def tap(button):
        game.button_press(button)
        game.tick(2)
        game.button_release(button)
        game.tick(2)

    def course_map():
        return b"".join(bytes(game.memory[0x9800 + 32*y:0x9800 + 32*y + 20]) for y in (2,5,9,14))

    def audible_runs(button, after_release, held_frames=2, early_advance=None):
        """Listen from press until the specified number of frames after release."""
        runs = []
        previous_active = False
        sunk_at = None
        chord_frames = 0
        starting_map = course_map()
        game.button_press(button)
        for frame in range(held_frames + after_release):
            if frame == held_frames:
                game.button_release(button)
            if early_advance and sunk_at is not None:
                if frame == sunk_at + 1:
                    game.button_press("a")
                elif frame == sunk_at + 3:
                    game.button_release("a")
            game.tick(1, True, True)
            # raw_buffer_head counts interleaved samples, two per stereo pair.
            pcm = game.sound.ndarray[:game.sound.raw_buffer_head // 2]
            active = int(pcm.max()) - int(pcm.min()) > 1
            if early_advance is not None:
                if sunk_at is None and not game.get_sprite(0).on_screen:
                    sunk_at = frame
                if sunk_at is not None and active and (game.memory[0xff26] & 7) == 7:
                    chord_frames += 1
                if early_advance and active and sunk_at is not None:
                    assert not game.get_sprite(0).on_screen, "Fanfare spilled onto the next tee"
            if active:
                if not previous_active:
                    runs.append(0)
                runs[-1] += 1
            previous_active = active
        if early_advance:
            # Allow the full cup jingle and the native scene fade to finish.
            game.tick(120, True, True)
            assert sunk_at is not None and course_map() != starting_map, ("Early A", hole_num, sunk_at, game.get_sprite(0), game.memory[0xff42])
        if early_advance is not None:
            assert chord_frames >= 30, "Expected the melody, harmony and bass to play together"
        return runs

    hole_num = 1
    try:
        game.tick(180)
        game.button("start")
        game.tick(30)
        choose_round(game)
        game.tick(80)
        assert audible_runs("left", 8) == [], "Aiming should be quiet"
        tap("right")
        for _ in range(6):
            tap("left")
        tap_length, knock_length, cup_length, *celebration = audible_runs("a", 278, FULL_POWER_FRAMES, early_advance=full_board)
        assert 0 < tap_length < knock_length < cup_length
        assert 95 <= sum(celebration) <= 120, "Expected a separate two-bar jingle after the cup"
        if not full_board:
            tap("a")
        game.tick(120)
        for n, shots in enumerate(QUICK_ROUTES[1:], start=2):
            hole_num = n
            for i, (clicks, held) in enumerate(shots):
                for _ in range(abs(clicks)):
                    tap("right" if clicks > 0 else "left")
                if i+1 == len(shots):
                    # Every cup should play its fanfare, even with an early A.
                    runs = audible_runs("a", 278, held, early_advance=full_board)
                    assert sum(runs) >= sum(celebration) + cup_length, (n, runs)
                else:
                    audible_runs("a", 168, held)
                    assert game.get_sprite(0).on_screen, "Setup stroke unexpectedly sank"
            if n < len(QUICK_ROUTES):
                if not full_board:
                    tap("a")
                game.tick(120)
        assert not game.get_sprite(0).on_screen, "Cup jingle must resolve before the scorecard"
        game.tick(100)
        assert audible_runs("b", 30) == [], "The round summary should be quiet"
        tap("a")
        if not full_board:
            assert audible_runs("b", 30) == [], "Initials entry should be quiet"
            for _ in range(3):
                tap("a")
        # Check the opening, and keep listening through another full phrase.
        for window in (60, 480, 120):
            assert sum(audible_runs("right", window)) > window // 3, "Missing Park Records theme"
        tap("a")
        for _ in range(100):
            game.tick(1, True, True)
        assert game.get_sprite(0).on_screen
        assert audible_runs("left", 60) == [], "Music carried over to the first tee"
    finally:
        game.stop(save=False)


if __name__ == "__main__":
    rom = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "build" / "PocketPutt.gbc"
    for full_board in (False, True):
        playtest_audio(rom, full_board)
    print("Verified all nine hole fanfares, buffered advance, Park Records music, quiet replay, putts, banks and cups.")
