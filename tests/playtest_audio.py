"""Check course arrangements, shot priority, fanfares and records in stereo PCM."""
from io import BytesIO
from pathlib import Path
import sys

from pyboy import PyBoy

from round_start import choose_round

from front_nine_routes import FULL_POWER_FRAMES, QUICK_ROUTES
from pelican_routes import QUICK_ROUTES as BAY_ROUTES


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
        previous_active = previous_contact = False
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
                visible = game.get_sprite(0).on_screen
                if sunk_at is None and not visible:
                    sunk_at = frame
                # Shot effects have a stronger pulse-2 envelope than the
                # quiet responses or birds. Include their last partial PCM
                # frame, even if the hardware counter has just stopped.
                envelope = game.memory[0xff17]
                channels = game.memory[0xff26] & 15
                contact = envelope >= 0x60 and bool(channels & 2)
                if visible:
                    if sunk_at is not None:
                        assert not (contact and envelope == 0xa3), "Jingle spilled onto the next tee"
                    active &= contact or previous_contact
                elif active and (channels & 7) == 7 and envelope == 0xa3:
                    chord_frames += 1
                previous_contact = contact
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
        game.tick(60)
        assert audible_runs("left", 8) == [], "The opening tee should start with a rest"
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
            if n == 8:
                # Looking toward Lockgate's spillway brings up running water.
                game.button_press("up")
                game.tick(100, True, True)
                assert game.memory[0xff26] & 8 and game.memory[0xff21] == 0x25
                game.button_release("up")
                game.tick(100)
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
        assert sum(audible_runs("left", 160)) > 20, "No course music on replay"
        assert game.memory[0xff12] == 0x44, "Records music carried onto the tee"
    finally:
        game.stop(save=False)


def check_course_music(rom, course):
    """Listen through a whole arrangement and its repeat, then test Sound."""
    game = PyBoy(str(rom), ram_file=BytesIO(bytes(32768)), window="null",
                 sound_emulated=True, sound_volume=100)
    game.set_emulation_speed(0)

    def tap(key):
        game.button(key, delay=3)
        game.tick(25)

    def audible():
        game.tick(1, True, True)
        pcm = game.sound.ndarray[:game.sound.raw_buffer_head // 2]
        return int(pcm.max()) - int(pcm.min()) > 1

    try:
        game.tick(180)
        tap("start")
        for _ in range(course):
            tap("down")
        choose_round(game)
        game.tick(130)
        assert game.get_sprite(0).on_screen
        heard = [0] * 5
        bass = calls = surf = 0
        for frame in range(2600):
            active = audible()
            channels = game.memory[0xff26] & 15
            heard[frame // 520] += active
            bass += bool(channels & 4)
            calls += bool(channels & 2 and game.memory[0xff17] in (0x11, 0x21, 0x31))
            surf += bool(channels & 8)
        assert min(heard) > 100 and bass > 450, (course, heard, bass)
        assert game.memory[0xff12] == (0x44, 0x47, 0x53)[course], "Wrong arrangement"
        assert calls > 4 and (surf > 250 if course == 2 else surf == 0), (course, calls, surf)
        for muted in (True, False):
            for key in ("start", "down", "down", "a", "right", "b", "b"):
                tap(key)
            assert game.get_sprite(0).on_screen
            frames = sum(audible() for _ in range(220))
            assert (frames == 0 if muted else frames > 40), (course, muted, frames)
        if course == 2:
            # Native Bay fanfare must replace the mix and end cleanly,
            # including when a tee shot lands during a gull call or surf.
            for turn, power in BAY_ROUTES[0]:
                for _ in range(abs(turn)):
                    tap("right" if turn > 0 else "left")
                game.button("a", delay=power)
                game.tick(power)
            chords = 0
            for _ in range(310):
                if audible() and game.memory[0xff17] == 0xa3 and game.memory[0xff26] & 7 == 7:
                    chords += 1
            assert not game.get_sprite(0).on_screen and chords >= 30, ("Bay jingle", chords)
            assert not any(audible() for _ in range(60)), "Bay music continued after the cup"
    finally:
        game.stop(save=False)


if __name__ == "__main__":
    rom = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "build" / "PocketPutt.gbc"
    for course in range(3):
        check_course_music(rom, course)
    for full_board in (False, True):
        playtest_audio(rom, full_board)
    print("Verified three looping course scores, calls, surf, mute, replay, nine fanfares, buffered advance, records and shot effects.")
