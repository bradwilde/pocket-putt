"""Exercise stroke play, nine holes and saved rankings in the actual ROM."""

from io import BytesIO
from math import dist
import os
import struct
import sys
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from pyboy import PyBoy

from front_nine_routes import PAR_BACK_FOUR, QUICK_ROUTES


def playtest(rom):
    # A real power cycle should keep completed rounds. Isolate the test save.
    with TemporaryDirectory() as tmp:
        cart = Path(tmp) / rom.name
        copyfile(rom, cart)
        run_rounds(cart)
        check_legacy_save(cart)
        check_record_recovery(cart)
        check_wide_scores(cart)


def run_rounds(cart):
    def boot():
        game = PyBoy(str(cart), window="null", sound_emulated=False)
        game.set_emulation_speed(0)
        game.tick(180)
        game.button("start")
        game.tick(80)
        return game

    game = boot()
    first_tee, second_tee = (69, 129), (93, 126)

    def tap(button, frames=2):
        game.button_press(button)
        game.tick(frames)
        game.button_release(button)
        game.tick(4)

    def aim(button, count):
        for _ in range(count):
            tap(button)

    def ball():
        sprite = game.get_sprite(0)
        return (sprite.x + 3, sprite.y + 8) if sprite.on_screen else None

    def putt(full=True):
        tap("a", 32 if full else 2)
        path = []
        for _ in range(190):
            game.tick()
            path.append(ball())
        return path

    def next_screen():
        tap("a")
        game.tick(120)

    def checkpoint():
        snapshot = BytesIO()
        game.save_state(snapshot)
        return snapshot

    def restore(snapshot):
        snapshot.seek(0)
        game.load_state(snapshot)

    def tile(x, y, bank=0):
        game.memory[0xff4f] = bank
        value = game.memory[0x9800 + y * 32 + x]
        game.memory[0xff4f] = 0
        return value

    def number(x, y, base):
        result = ""
        while tile(x, y, 1) & 8 and base <= tile(x, y) < base + 10:
            result = str(tile(x, y) - base) + result
            x -= 1
        return int(result)

    def capture(name):
        if directory := os.getenv("PARK_PLAYTEST_CAPTURES"):
            game.screen.image.save(Path(directory) / f"{name}.png")

    def stable():
        before = game.screen.image.tobytes()
        game.tick(180)
        assert game.screen.image.tobytes() == before, "Results must wait for a button"

    def check_hud_space():
        # BG tiles are shared across the whole map. A scenery tile that also
        # backs the HUD acquires changing letters whenever the player shoots.
        for y in range(2, 18):
            for x in range(20):
                assert not (tile(x, y, 1) & 8 and 128 <= tile(x, y) < 152), (x, y)

    def finish_new_holes(par_route=False):
        for n, tee, turn in [(3, (49,119), 14), (4, (93,119), 13), (5, (64,36), -36)]:
            next_screen()
            assert ball() == tee, (n, ball())
            check_hud_space()
            capture(f"hole-0{n}")
            if par_route:
                at_tee = checkpoint()
                assert putt()[-1] is not None, f"Hole {n} allows a straight shot"
                restore(at_tee)
                if n == 3:
                    # The guide disappears at the planter rim. A two-bank
                    # route uses the planter itself as its first contact.
                    assert sum(game.get_sprite(j).on_screen for j in range(1,7)) < 6
                    aim("right", 10)
                    path = putt()
                    assert path[-1] is None
                    for contact in [(69,99), (95,125)]:
                        assert min(dist(p, contact) for p in path if p) <= 3
                    restore(at_tee)
                    aim("right", 16)
                    assert putt()[-1] == (49,31)
                elif n == 4:
                    aim("right", 25)
                    assert putt(full=False)[-1] == (110,94)
                else:
                    aim("left", 27)
                    assert putt(full=False)[-1] == (90,50)
                    aim("right", 21)
                    assert putt(full=False)[-1] == (66,67)
            else:
                aim("right" if turn > 0 else "left", abs(turn))
            path = putt()
            assert path[-1] is None, n
            if n == 4:
                crossing = [x for p in path if p for x,y in [p] if 73 <= y <= 86]
                assert crossing and all(89 <= x <= 107 for x in crossing), crossing
            if n == 5 and not par_route:
                for corner in [(79,38), (85,74), (63,70)]:
                    assert min(dist(p,corner) for p in path if p) <= 4, corner
        routes = PAR_BACK_FOUR if par_route else QUICK_ROUTES[5:]
        for n, tee, shots in zip(range(6, 10), [(46,122), (77,124), (113,120), (48,123)], routes):
            next_screen()
            assert ball() == tee, (n, ball())
            check_hud_space()
            capture(f"hole-0{n}")
            track = [tee]
            for i, (clicks, held) in enumerate(shots):
                aim("right" if clicks >= 0 else "left", abs(clicks))
                if n == 9 and i == 0 and not par_route:
                    game.button_press("up")
                    game.tick(16)
                    projected = [(s.x+3, s.y+8) for j in range(1,7)
                                 if (s := game.get_sprite(j)).on_screen]
                    game.button_release("up")
                    game.tick(8)
                    assert any(x >= 108 and y <= 77 for x,y in projected), projected
                path = putt(full=held == 32)
                if n == 9 and i == 0 and not par_route:
                    assert all(min(dist(p,q) for q in path if q) <= 4 for p in projected)
                assert (path[-1] is None) == (i == len(shots)-1), (n, i, path[-1])
                track.extend(p for p in path if p)
            if n == 7 and not par_route:
                for cx, cy, radius in [(73,90,11), (99,66,9)]:
                    assert min(abs(x-cx) + abs(y-cy) for x, y in track) <= radius + 5
            if n == 8:
                lower = [x for x,y in track if 94 <= y <= 99]
                upper = [x for x,y in track if 68 <= y <= 74]
                assert lower and min(lower) >= 102 and upper and max(upper) <= 63
            if n == 9:
                jumps = [(a,b) for a,b in zip(track,track[1:]) if dist(a,b) > 30]
                assert len(jumps) == 1 and dist(jumps[0][0], (51,91)) < 8
                assert dist(jumps[0][1], (110,77)) < 4
        game.tick(130)
        return ([2,2,3] if par_route else [1,1,1]) + [len(shots) for shots in routes]

    def check_card(first, second, board, player, prefill="AAA", initials="GJW", par_route=False):
        scores = [first, second] + finish_new_holes(par_route)
        assert [number(17, y, 64) for y in (*range(5,14),15)] == scores + [sum(scores)]
        pars = [2, 3, 2, 2, 3, 2, 3, 3, 3]
        assert [number(12, y, 64) for y in (*range(5,14),15)] == pars + [sum(pars)]
        margin = sum(scores) - sum(pars)
        if margin:
            assert number(18, 3, 64) == abs(margin)
            sign_x = 18 - len(str(abs(margin)))
            assert tile(sign_x, 3) == 64 + (39 if margin > 0 else 36)
        else:
            assert tile(18, 3) == 64 + 10 + ord("E") - ord("A")
        stable()
        capture("summary")
        next_screen()
        if player is not None:
            assert tile(4, 8, 1) == 13, "First initial must be selected"
            # B returns to the previous slot and a held A only confirms one letter.
            tap("a", 24)
            assert tile(9, 8, 1) == 13
            tap("b")
            assert tile(4, 8, 1) == 13
            for index, (old, new) in enumerate(zip(prefill, initials)):
                distance = (ord(new) - ord(old)) % 26
                aim("up" if distance <= 13 else "down", min(distance, 26-distance))
                if index == 2:
                    capture("initials")
                tap("a")
            game.tick(40)
        for i in range(5):
            y = 7 + 2*i
            assert tile(2, y) - 104 == i+1
            if i == player:
                assert tile(1, y) == 104+37, "New entry needs a visible pointer"
            assert tile(2, y, 1) == (13 if i == player else 12)
            if i >= len(board):
                assert tile(6, y) == 104+36 and tile(17, y) == 104+36
                continue
            name, score = board[i]
            assert "".join(chr(tile(6+j, y)-104-10+65) for j in range(3)) == name
            assert number(17, y, 104) == score
        stable()
        if len(board) == 5 and player is not None:
            capture("records")

    def finish_second():
        assert ball() == second_tee
        aim("right", 7)
        assert putt()[-1] is None
        game.tick(100)

    try:
        assert ball() == first_tee
        tee_state = checkpoint()
        direct = putt()
        assert direct[-1] not in (None, first_tee)
        assert any(108 <= x <= 111 and 74 <= y <= 78 for x, y in direct)
        restore(tee_state)

        # Tap is short, hold fires only on release, and the next putt starts at rest.
        short_rest = putt(full=False)[-1]
        assert 25 < ((short_rest[0]-69)**2 + (short_rest[1]-129)**2)**0.5 < 33
        game.button_press("a")
        game.tick(90)
        assert ball() == short_rest
        game.button_release("a")
        game.tick(10)
        assert ball() not in (short_rest, first_tee)
        tap("b")
        assert ball() == first_tee
        restore(tee_state)

        # A close miss can be tapped in from its new lie. Play through to read the score.
        aim("left", 8)
        wide = putt()
        assert 9 < min((x-134)**2 + (y-44)**2 for x, y in wide) <= 64
        assert wide[-1] == (139, 40)
        assert putt(full=False)[-1] is None
        tap("b")
        assert ball() is None, "Re-tee must not reopen a completed hole"
        next_screen()

        hole_two = checkpoint()
        blocked = putt()
        assert blocked[-1] is not None
        assert any(82 <= x <= 85 and 109 <= y <= 113 for x, y in blocked)
        restore(hole_two)

        # The elbows also allow two short positional putts and a finish for par.
        aim("right", 16)
        assert putt(full=False)[-1] == (93, 96)
        setup = putt(full=False)[-1]
        assert 69 <= setup[0] <= 75 and 71 <= setup[1] <= 77
        assert putt()[-1] is None
        game.tick(100)
        check_card(2, 3, [("GJW", 23)], 0, par_route=True)
        restore(hole_two)

        # A slightly wide first putt still leaves a playable tap-in.
        aim("right", 8)
        near = putt()[-1]
        assert near is not None and 9 < (near[0]-41)**2 + (near[1]-42)**2 <= 160
        assert putt(full=False)[-1] is None
        restore(hole_two)

        # Sweep every angle; every ace must visit the aqueduct rail and the
        # opposite timber face in that order before arriving at the cup.
        wins = []
        for click in range(180):
            heading = checkpoint()
            path = putt()
            if path[-1] is None:
                visible = [p for p in path if p is not None]
                first = next(i for i, (x, y) in enumerate(visible) if 68 <= x <= 76 and 64 <= y <= 67)
                assert any(46 <= x <= 54 and 80 <= y <= 85 for x, y in visible[first + 1:])
                x, y = visible[-1]
                assert (x-41)**2 + (y-42)**2 <= 36
                wins.append(click)
            restore(heading)
            tap("right")
        assert wins == [6, 7], wins
        restore(hole_two)
        finish_second()
        check_card(2, 1, [("GJW", 11)], 0)
        game.stop(save=True)
        game = boot()

        # Beat the previous round after a cold boot. The lower total must rank first.
        aim("left", 6)
        path = putt()
        visible = [p for p in path if p is not None]
        hit = min(range(len(visible)), key=lambda i: visible[i][1])
        bank_x, bank_y = visible[hit]
        assert 114 <= bank_x <= 118 and 30 <= bank_y <= 32
        assert visible[hit-3][1] > bank_y and visible[hit+3][1] > bank_y
        assert path[-1] is None
        next_screen()
        finish_second()
        check_card(1, 1, [("ACE", 10), ("GJW", 11)], 0, "GJW", "ACE")

        # Re-tee while rolling. The shot still counts, and replay starts at zero.
        next_screen()
        assert ball() == first_tee
        aim("left", 6)
        tap("a", 32)
        game.tick(5)
        assert ball() != first_tee
        tap("b")
        assert ball() == first_tee
        assert putt()[-1] is None
        next_screen()
        finish_second()
        check_card(2, 1, [("ACE", 10), ("GJW", 11), ("PIP", 11)], 2, "ACE", "PIP")

        # Fill the board, miss the cutoff, then displace the worst round.
        expected = [("ACE", 10), ("GJW", 11), ("PIP", 11)]
        last = "PIP"
        for extra, initials in [(3, "KIT"), (4, "BOB"), (14, None), (4, None), (0, "GJW")]:
            next_screen()
            for _ in range(extra):
                putt(full=False)
                tap("b")
            aim("left", 6)
            assert putt()[-1] is None
            next_screen()
            finish_second()
            rank = sum(score <= extra+10 for _, score in expected)
            if initials:
                expected.insert(rank, (initials, extra+10))
                expected = expected[:5]
            check_card(extra + 1, 1, expected, rank if initials else None, last, initials)
            if initials:
                last = initials
        print(f"Passed all nine tees, planter rebounds, train passage, triple bank, tidal shelf, both bumpers, lock gates, portal transfer, nine-hole scorecards, short follow-up, full bank, re-tee scoring, replay, local records after power cycle, and {len(wins)} two-bank angles.")
    finally:
        game.stop(save=False)


def quick_round_to_card(game, extra=0):
    def tap(button, held=2):
        game.button_press(button)
        game.tick(held)
        game.button_release(button)
        game.tick(8)

    game.tick(180)
    tap("start")
    game.tick(100)
    for _ in range(extra):
        game.button("a", delay=2)
        game.tick(5)
        game.button("b", delay=2)
        game.tick(5)
    for hole, shots in enumerate(QUICK_ROUTES):
        for clicks, held in shots:
            for _ in range(abs(clicks)):
                tap("right" if clicks > 0 else "left")
            tap("a", held)
            game.tick(310)
        if hole + 1 < len(QUICK_ROUTES):
            tap("a")
            game.tick(120)
    return tap


def check_wide_scores(cart):
    game = PyBoy(str(cart), ram_file=BytesIO(bytes(32768)), window="null", sound_emulated=False)
    game.set_emulation_speed(0)
    try:
        quick_round_to_card(game, extra=9991)
        def row(y):
            start = 0x9800 + y * 32
            return game.memory[0, start:start + 20]

        assert row(5)[15:19] == [64 + int(c) for c in "9992"]
        assert row(15)[15:20] == [64 + int(c) for c in "10001"]
        assert row(5)[14] == row(6)[14], "The score erased the par divider"
        assert row(15)[13:15] == [row(15)[0]] * 2, "Round par and score need a gutter"
    finally:
        game.stop(save=False)
    print("Passed four- and five-digit scorecard columns.")


def check_record_recovery(cart):
    def slot(generation, initials, records, tag=0xc5):
        rows = b"".join(struct.pack("<H3s", total, name.encode()) for total, name in records)
        return bytes((tag, 4, generation)) + rows.ljust(25, b"\0") + initials.encode()

    base = 3 * 8192 + 384
    previous = [(11, "OLD"), (65535, "MAX")]
    latest = [(9, "ACE"), (10, "TIE"), (22, "NEW"), (65535, "MAX")]
    first = slot(255, "OLD", previous)
    second = slot(0, "NEW", latest)
    # The newest complete board wins across the generation wrap. If its
    # header or payload was damaged, the other committed copy must survive.
    cases = [
        (first, second, 0, 1, "NEW", latest),
        (first, slot(0, "NEW", latest, tag=0), 1, 0, "OLD", previous),
        (first, slot(0, "?EW", latest), 1, 0, "OLD", previous),
        (first, slot(0, "NEW", [(20, "N!W")]), 1, 0, "OLD", previous),
        (first, slot(0, "NEW", [(1, "NEW")]), 1, 0, "OLD", previous),
        (first, slot(0, "NEW", [(12, "NEW"), (11, "OLD")]), 1, 0, "OLD", previous),
        (first, slot(0, "NEW", [(0, ""), (20, "NEW")]), 1, 0, "OLD", previous),
        (slot(0, "?LD", previous), slot(1, "NEW", []), 0, 0, "AAA", []),
    ]
    for a, b, dest, generation, name, old in cases:
        ram = bytearray(32768)
        ram[base:base+62] = a + b
        handle = BytesIO(ram)
        game = PyBoy(str(cart), ram_file=handle, window="null", sound_emulated=False)
        game.set_emulation_speed(0)
        try:
            tap = quick_round_to_card(game)
            tap("a")
            for _ in range(3):
                tap("a")
            game.tick(50)
            expected = sorted(old + [(10, name)], key=lambda row: row[0])
            for i, (value, _) in enumerate(expected):
                y = 7 + 2 * i
                end = 0x9800 + y * 32 + 18
                digits = game.memory[end - len(str(value)):end]
                assert digits == [104 + int(c) for c in str(value)], (i, digits, value)
        finally:
            handle.seek(0)
            game.stop(save=True, ram_file=handle)
        saved = handle.getvalue()[base:base+62]
        assert saved[31*dest:31*dest+31] == slot(generation, name, expected), (name, old, saved)
        keep = 1 - dest
        assert saved[31*keep:31*keep+31] == (a, b)[keep]
    print("Passed current-slot rotation, interrupted and corrupted slot recovery, tied scores, and five-digit records.")


def check_legacy_save(cart):
    # Old totals never compete with the front nine. Both slot pairs retain
    # their original data, including their newest generation after 255 wraps.
    ram = bytearray(32768)
    bank = 3 * 8192
    ram[bank:bank+13] = struct.pack("<BBB5H", 0xc5, 1, 0, 3, 4, 6, 7, 9)
    save = Path(str(cart) + ".ram")
    for version, base, name in [(2,64,"TWO"), (3,256,"PIP")]:
        for slot, initials in enumerate(("OLD", name)):
            offset = bank + base + slot*31
            record = struct.pack("<H3s", 5 if version == 3 else 2, initials.encode())
            ram[offset:offset+31] = bytes((0xc5,version,(slot-1)%256)) + record*5 + initials.encode()
        save.write_bytes(ram)
        for finish in ((False, True) if version == 3 else (True,)):
            game = PyBoy(str(cart), window="null", sound_emulated=False)
            game.set_emulation_speed(0)
            try:
                tap = quick_round_to_card(game)
                tap("a")
                tap("down")
                if finish:
                    for _ in range(3):
                        tap("a")
                    game.tick(45)
                    start = 0x9800 + 32*7
                    new_name = chr(ord(name[0])-1) + name[1:]
                    assert list(game.memory[start+6:start+9]) == [104+10+ord(c)-65 for c in new_name]
                    assert list(game.memory[start+16:start+18]) == [105,104]
                    assert game.memory[start+64+17] == 104+36, "Legacy totals leaked into the board"
            finally:
                game.stop(save=True)
            data = save.read_bytes()
            assert data[bank:bank+384] == ram[bank:bank+384], "Overwrote legacy scores"
            expected = bytes((0xc5,4,0)) if finish else bytes(3)
            assert data[bank+384:bank+387] == expected, "Only fully confirmed initials may be saved"
    print("Passed two- and five-hole save isolation, generation wrap, interrupted entry and initials carry-over.")


if __name__ == "__main__":
    playtest(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "build" / "PocketPutt.gbc")
