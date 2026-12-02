"""Verify course effects and the Park Records music in the ROM's stereo PCM."""
from io import BytesIO
from pathlib import Path

from pyboy import PyBoy


def playtest_audio(rom, full_board=False):
    ram = bytearray(32768)
    if full_board:
        # Five five-stroke rounds fill the board. An equally good round skips initials.
        bank = 3 * 8192
        ram[bank+256:bank+287] = bytes((0xc5, 3, 0)) + (bytes((5,0)) + b"ACE") * 5 + b"ACE"
    game = PyBoy(str(rom), ram_file=BytesIO(ram), window="null", sound_emulated=True, sound_volume=100)
    game.set_emulation_speed(0)

    def tap(button):
        game.button_press(button)
        game.tick(2)
        game.button_release(button)
        game.tick(2)

    def course_map():
        return b"".join(bytes(game.memory[0x9800 + 32*y:0x9800 + 32*y + 20]) for y in (2,5,9,14))

    def audible_runs(button, frames=200, held_frames=2, early_advance=None):
        """Count consecutive audible frames after an input, including its attack."""
        runs = []
        previous_active = False
        sunk_at = None
        chord_frames = 0
        starting_map = course_map()
        game.button_press(button)
        for frame in range(frames):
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
                if early_advance and active:
                    assert course_map() == starting_map, "Audio spilled onto the next screen"
            if active:
                if not previous_active:
                    runs.append(0)
                runs[-1] += 1
            previous_active = active
        if early_advance:
            assert sunk_at is not None and course_map() != starting_map, "Early A was lost"
        if early_advance is not None:
            assert chord_frames >= 30, "Expected the melody, harmony and bass to play together"
        return runs

    try:
        game.tick(180)
        game.button("start")
        game.tick(80)
        assert audible_runs("left", 8) == [], "Aiming should be quiet"
        tap("right")
        for _ in range(6):
            tap("left")
        tap_length, knock_length, cup_length, *celebration = audible_runs("a", frames=310, held_frames=32, early_advance=full_board)
        assert 0 < tap_length < knock_length < cup_length
        assert 95 <= sum(celebration) <= 120, "Expected a separate two-bar jingle after the cup"
        if not full_board:
            tap("a")
        game.tick(120)
        for _ in range(7):
            tap("right")
        tap2, knock1, knock2, cup2, *final_celebration = audible_runs("a", frames=310, held_frames=32, early_advance=full_board)
        assert abs(sum(final_celebration) - sum(celebration)) <= 2
        for actual, expected in zip(
            (tap2, knock1, knock2, cup2),
            (tap_length, knock_length, knock_length, cup_length),
        ):
            assert abs(actual - expected) <= 1, "Unexpected sound on Hole 02"
        if not full_board:
            tap("a")
        game.tick(120)
        for n, turn, count in [(3,"right",14), (4,"right",13), (5,"left",36)]:
            for _ in range(count):
                tap(turn)
            # Intermediate holes wait for A. The final jingle always finishes
            # before the scorecard takes over, including when A is buffered.
            runs = audible_runs("a", frames=310, held_frames=32, early_advance=full_board)
            assert sum(runs) >= sum(celebration) + cup_length, (n, runs)
            if n < 5:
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
            assert sum(audible_runs("b", window)) > window // 3, "Missing Park Records theme"
        tap("a")
        for _ in range(100):
            game.tick(1, True, True)
        assert game.get_sprite(0).on_screen
        assert audible_runs("left", 60) == [], "Music carried over to the first tee"
    finally:
        game.stop(save=False)


if __name__ == "__main__":
    rom = Path(__file__).resolve().parents[1] / "build" / "CrazyShot.gbc"
    for full_board in (False, True):
        playtest_audio(rom, full_board)
    print("Verified all five hole fanfares, buffered advance, Park Records music, quiet replay, putts, banks and cups.")
