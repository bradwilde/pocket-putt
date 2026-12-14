"""Exercise the attract loop and interrupt it at different points in the actual ROM."""
from io import BytesIO
from pathlib import Path
import sys

from PIL import Image
from pyboy import PyBoy

from playtest_career import check_choice

from round_start import (
    BALL_BOX, FLAG_BOX, SIGN_BOX, SKY_BOXES, choose_round, mask_sky, static_title,
)


def check_clouds(rom):
    """Watch a complete trip across the screen, including the wrap at the edge."""
    game = PyBoy(str(rom), window="null", ram_file=BytesIO(bytes(32768)), sound_emulated=False)
    game.set_emulation_speed(0)
    try:
        game.tick(160)
        previous = None
        seen = set()
        for tick in range(3200):
            game.tick()
            sky = game.screen.image.crop((0, 0, 160, 32)).convert("RGB")
            key = b"".join(sky.crop(box).tobytes() for box in SKY_BOXES)
            if key == previous:
                continue
            if previous is None:
                first = key
                original = sky
            else:
                # Both open stretches of sky share the same palette. They
                # must move together, one pixel right between successive poses.
                for left, right in ((0, 32), (48, 70), (91, 160)):
                    assert sky.crop((left+1, 0, right, 8)) == last.crop((left, 0, right-1, 8)), tick
                assert sky.crop((0, 0, 1, 8)) == last.crop((159, 0, 160, 8)), tick
                for anchor in ((38, 4), (79, 8), (127, 14), (18, 28)):
                    assert sky.getpixel(anchor) == original.getpixel(anchor), (tick, anchor)
                if len(seen) > 1:
                    assert 17 <= tick - changed <= 20, (tick, "uneven cloud speed")
                if key == first:
                    assert len(seen) == 160, len(seen)
                    return
            assert key not in seen, (tick, "sky reversed or skipped")
            seen.add(key)
            previous, last, changed = key, sky, tick
        raise AssertionError("Clouds did not complete a full pass")
    finally:
        game.stop(save=False)


def check_sign_swing(rom):
    # This is the original, still title captured before adding the swing.
    reference = Path(__file__).resolve().parents[1] / "design/previews/Pocket-Putt-Start-Screen.png"
    with Image.open(reference) as art:
        original = art.convert("RGB").resize((160, 144), Image.Resampling.NEAREST)
    mask_sky(original)
    header = (0, 0, 160, 80)
    poses = {0: original.crop(header)}
    flag_red = original.getpixel((117, 87))
    # The two rows of letters share one CGB palette in this band.
    lettering = original.crop((42, 40, 118, 64))
    game = PyBoy(str(rom), window="null", ram_file=BytesIO(bytes(32768)), sound_emulated=False)
    game.set_emulation_speed(0)

    def tap(key):
        game.button(key, delay=3)
        game.tick(45)

    def check_loop(screen):
        stationary = original.copy()
        stationary.paste(0, SIGN_BOX)
        stationary.paste(0, FLAG_BOX)
        stationary.paste(0, BALL_BOX)
        offsets, changes = [], []
        flags, tip_rows = [], set()
        previous = None
        for frame in range(320):
            game.tick()
            assert static_title(game) == stationary, (screen, frame, "beam, scenery or menu moved")
            title = game.screen.image.convert("RGB")
            # The pole and attached edge are covered by the stationary check.
            tip = [y for y in range(82, 95) if title.getpixel((117, y)) == flag_red]
            assert len(tip) == 2 and tip[1] == tip[0] + 1, (screen, frame, "broken flag tip", tip)
            tip_rows.add(tip[0])
            flags.append(title.crop(FLAG_BOX))
            image = title.crop(header)
            mask_sky(image)
            if image == previous:
                continue
            previous = image
            matches = [x for x in range(-2, 3) if image.crop((42+x, 40, 118+x, 64)) == lettering]
            assert len(matches) == 1, (screen, frame, "torn or distorted sign")
            offset = matches[0]
            # Revisit every suspension, edge and letter pixel at the same pose
            # on each pass, including the first frame back from a modal screen.
            assert image == poses.setdefault(offset, image), (screen, frame, offset, "inconsistent pose")
            offsets.append(offset)
            changes.append(frame)
        assert tip_rows == {85, 86, 87, 88, 89}, (screen, "flag movement", tip_rows)
        assert flags[96:] == flags[:-96], (screen, "flag cycle did not repeat")
        assert set(offsets) == {-2, -1, 0, 1, 2}, (screen, "missing sign positions", offsets)
        first = offsets.index(2)
        sequence = (2, 1, 0, -1, -2, -1, 0, 1)
        assert all(x == sequence[(i - first) % len(sequence)] for i, x in enumerate(offsets)), (screen, offsets)
        # The first visible pose may already be partway through its hold.
        cycles = [end - start for start, end in zip(changes[1:], changes[9:])]
        assert cycles and all(135 <= ticks <= 155 for ticks in cycles), (
            screen, "expected a gentle 2.4-second cycle", changes)

    try:
        game.tick(160)
        check_loop("title")
        tap("start")
        park = static_title(game, menu=True)
        assert park.crop(header) != original.crop(header)
        tap("right")
        magnolia = static_title(game, menu=True)
        tap("right")
        bay = static_title(game, menu=True)
        cards = (park, magnolia, bay)
        panorama = (0, 16, 160, 80)
        assert len({card.crop(panorama).tobytes() for card in cards}) == 3
        tap("right")
        assert static_title(game, menu=True) == park, "Course card did not wrap"
        tap("select")
        assert static_title(game, menu=True) != park, "Players setup did not open"
        tap("b")
        assert static_title(game, menu=True) == park, "Setup changed without saving"
        tap("start")
        assert static_title(game, menu=True) != park, "Clubhouse did not open"
        tap("b")
        assert static_title(game, menu=True) == park, "Clubhouse did not close"
        # Check all 48 native sky frames against the authored cloud positions.
        # Every other pixel of the sky and postcard must remain unchanged.
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "design"))
        from build_postcard_sky import frames, PERIOD
        headings = set()
        for course, card in enumerate(cards):
            if course:
                tap("right")
            expected = {pose: n for n, pose in enumerate(frames(course))}

            def sky_pose():
                assert list(game.memory[0, 0x9844:0x984a]) == list(range(192,198))
                assert list(game.memory[1, 0x9844:0x984a]) == [2] * 6
                return expected[bytes(game.memory[0, 0x8c00:0x8c60])]

            current = sky_pose()
            moves = []
            for tick in range(940):
                game.tick()
                assert static_title(game, menu=True) == card, (course, tick, "scenery shifted")
                pose = sky_pose()
                if pose != current:
                    assert pose == (current + 1) % PERIOD, (course, tick, "cloud skipped or reversed")
                    if moves:
                        assert 17 <= tick - moves[-1] <= 20, (course, tick, "cloud speed")
                    moves.append(tick)
                    current = pose
                if len(moves) >= PERIOD:
                    break
            assert len(moves) == PERIOD, (course, "cloud pass")
            tap("a")
            assert 1 <= (sky_pose() - current) % PERIOD <= 3, (course, "sky reset on A")
            rounds = static_title(game, menu=True)
            assert rounds.crop(panorama) == card.crop(panorama)
            headings.add(rounds.crop((0, 0, 160, 16)).tobytes())
            for _ in range(3):
                before = static_title(game, menu=True)
                assert before.crop(header) == rounds.crop(header)
                phase = sky_pose()
                game.tick(320)
                assert 16 <= (sky_pose() - phase) % PERIOD <= 18, (course, "rounds sky stopped")
                assert static_title(game, menu=True) == before, "Round selection moved"
                tap("a")
                tap("b")
                assert static_title(game, menu=True) == before, "Leaderboard changed round selection"
                sky_pose()
                tap("down")
            tap("b")
            assert static_title(game, menu=True) == card, "Back changed the course card"
        assert len(headings) == 3
        tap("b")
        tap("select")
        tap("b")
        check_loop("title after book")
    finally:
        game.stop(save=False)


def check_clubhouse(rom):
    """Exercise temporary setup changes and persistent audio without a debug ROM."""
    def boot(ram):
        game = PyBoy(str(rom), window="null", ram_file=ram,
                     sound_emulated=True, sound_volume=100)
        game.set_emulation_speed(0)
        game.tick(180, True, True)
        return game

    def press(buttons):
        for key in buttons.split():
            game.button(key, delay=3)
            game.tick(30, True, True)

    def screen():
        return game.screen.image.convert("RGB")

    def volume():
        peaks = []
        for _ in range(160):
            game.tick(1, True, True)
            pcm = game.sound.ndarray[:game.sound.raw_buffer_head // 2]
            peaks.append(int(pcm.max()) - int(pcm.min()))
        return max(peaks)

    ram = BytesIO(bytes(32768))
    game = boot(ram)
    try:
        press("start")
        solo = screen()
        def field(x, y, expected):
            start = 0x9800 + y * 32 + x
            assert game.memory[0, start:start+len(expected)] == [
                84 + ord(c) - ord("A") for c in expected], (x, y, expected)

        def hold(key):
            game.button(key, delay=55)
            game.tick(65, True, True)

        # Holding a direction across the change of axes must not edit a value.
        press("select")
        top = screen()
        check_choice(game, 4, "PLAYERS", "1", active=True)
        check_choice(game, 6, "FORMAT", "SOLO", disabled=True)
        press("down")
        check_choice(game, 8, "RULES", "CLASSIC", active=True)
        press("down")
        color = screen()
        hold("down")
        first = screen()
        field(15, 11, "ACE")
        for x, other in [(8, 72), (72, 8)]:
            assert first.crop((x, 120, x+24, 128)) == top.crop((other, 120, other+24, 128))
        press("down")
        field(15, 11, "ZCE")
        press("up")
        assert screen() == first, "Z should wrap back to A"
        hold("left")
        assert screen() == color, "Left changed the ball color on exit"
        press("down right right")
        last = screen()
        hold("right")
        assert screen() == top, "Right changed the player count on exit"
        hold("up")
        assert screen() == last, "Up changed the last letter on entry"
        press("b")
        # Wrap to four players, pick match + challenge, swap colors and edit initials.
        press("select left down")
        check_choice(game, 4, "PLAYERS", "4")
        check_choice(game, 6, "FORMAT", "STROKE", active=True)
        press("right down right")
        check_choice(game, 6, "FORMAT", "MATCH")
        check_choice(game, 8, "RULES", "CHALLENGE", active=True)
        press("down right")
        press("down down down down up right down right up")
        press("right up")
        field(15, 12, "CEE")
        press("down left a")
        match = static_title(game, menu=True)
        status = (0, 104, 160, 112)
        footer = (0, 114, 160, 144)
        assert match.crop(status) != solo.crop(status), "Saved multiplayer setup was not shown"
        assert match.crop(footer) == solo.crop(footer), "Status changed the course controls"
        press("select")
        saved = screen()

        field(15, 11, "BBF")  # ACE with the first and third raised and second lowered.
        field(15, 12, "BEE")
        field(6, 11, "RED")
        field(6, 12, "WHITE")
        # Cancel a color trade and an edit to the last golfer's final letter.
        press("down down down left up up up up up")
        field(15, 14, "DOD")
        press("b select")
        assert screen() == saved, "B retained temporary colors or initials"
        # Both confirmation keys must work from every setting and every initial.
        press("b")
        for key in ("a", "start"):
            for n in range(19):
                press("select")
                for i in range(n):
                    game.button("down" if i < 7 else "right", delay=2)
                    game.tick(6)
                game.button(key, delay=24)
                game.tick(35)
                assert static_title(game, menu=True) == match, (key, n, "Confirm did not stop on Choose Course")
        press("select down right a")
        stroke = screen()
        assert stroke.crop(status) != match.crop(status)
        assert stroke.crop(footer) == solo.crop(footer)
        press("select down right start")
        assert static_title(game, menu=True) == match, "Switching back to match play left stale text"
        press("select right b")
        assert static_title(game, menu=True) == match, "B committed an unwanted setup change"
        press("start")
        stats = screen()
        press("right")
        trophies = screen()
        press("right")
        bests = screen()
        press("right")
        challenge_bests = screen()
        press("right")
        recent = screen()
        press("right")
        pages = (stats, trophies, bests, challenge_bests, recent)
        assert screen() == stats and len({im.tobytes() for im in pages}) == len(pages)
        press("a right b b b")
        assert volume() <= 1, "Title sound did not mute"
    finally:
        ram.seek(0)
        game.stop(save=True, ram_file=ram)

    game = boot(BytesIO(ram.getvalue()))
    try:
        assert volume() <= 1, "Saved mute was cleared by the title song on reboot"
        press("start start a right b b b")
        assert volume() > 1, "Turning sound back on did not restore the title song"
    finally:
        game.stop(save=False)


def playtest_title(rom):
    for skip_at in (98, 285, 310, 357, 835):
        game = PyBoy(str(rom), window="null", sound_emulated=True, sound_volume=100)
        game.set_emulation_speed(0)
        path = []
        audible = []
        try:
            for frame in range(skip_at):
                if frame == 90:
                    game.button("a")
                game.tick(1, True, True)
                # The first OAM entry is the right half of the 16px title sprite.
                sprite = game.get_sprite(0)
                path.append((sprite.x - 1, sprite.y + 8) if sprite.on_screen else None)
                # PyBoy's write head counts individual samples in the stereo buffer.
                pcm = game.sound.ndarray[:game.sound.raw_buffer_head // 2]
                audible.append(int(pcm.max()) - int(pcm.min()) > 1)
            assert (57, 115) in path, "A should leave the player on the title screen"
            assert any(audible[85:]), "Expected audible title music"
            if skip_at == 835:
                # Same four-bar phrase twice. The ball banks once and sinks each time.
                first = path.index((57, 115))
                for _ in range(2):
                    bank = path.index((78, 119), first)
                    cup = path.index((106, 110), bank)
                    hidden = path.index(None, cup)
                    assert all(a[0] <= b[0] and a[1] <= b[1]
                               for a, b in zip(path[first:bank], path[first+1:bank+1]))
                    assert all(a[0] <= b[0] and a[1] >= b[1]
                               for a, b in zip(path[bank:cup], path[bank+1:cup+1]))
                    assert any(audible[cup:hidden])
                    first = path.index((57, 115), hidden)
            game.button("start")
            game.tick(15)
            choose_round(game)
            game.tick(60)
            sprite = game.get_sprite(0)
            assert (sprite.x + 3, sprite.y + 8) == (69, 129), "Confirming Front Nine must reach the first tee"
            for _ in range(20):
                game.tick(1, True, True)
                pcm = game.sound.ndarray[:game.sound.raw_buffer_head // 2]
                assert int(pcm.max()) - int(pcm.min()) <= 1, "Intro audio leaked onto Hole 01"
        finally:
            game.stop(save=False)


if __name__ == "__main__":
    rom = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "build" / "PocketPutt.gbc"
    playtest_title(rom)
    check_clouds(rom)
    check_sign_swing(rom)
    check_clubhouse(rom)
    print("Passed title and three postcard cloud loops, flag and sign motion, menu restores, clubhouse, saved audio, two bank-and-drop loops and five Start timings.")
