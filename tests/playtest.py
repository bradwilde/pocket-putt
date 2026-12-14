"""Exercise stroke play, nine holes and saved rankings in the actual ROM."""

from io import BytesIO
import os
import struct
import sys
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from pyboy import PyBoy

from round_start import choose_round

from course_view import check_view, static_view
from front_nine_routes import FULL_POWER_FRAMES, PAR_ROUTES, QUICK_ROUTES

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "design"))
from championship import HOLES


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
        game.tick(30)
        choose_round(game)
        game.tick(80)
        return game

    game = boot()
    first_tee = HOLES[0].tee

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
        return (sprite.x + 3, sprite.y + 8 + game.memory[0xff42]) if sprite.on_screen else None

    def putt(held=FULL_POWER_FRAMES):
        tap("a", held)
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

    def stable(fireworks=False):
        def page():
            # Only under-par summaries have sky bursts. The entire underlying
            # map, including the artwork behind both bursts, must stay put.
            image = game.screen.image.copy()
            if fireworks:
                image.paste(0, (3, 0, 55, 16))
                image.paste(0, (106, 0, 158, 16))
            bg = tuple(bytes(game.memory[b, 0x9800:0x9c00]) for b in (0, 1))
            return image.tobytes(), bg
        before = page()
        game.tick(180)
        assert page() == before, "Results must wait for a button"

    def play_hole(index, route, scout=False):
        hole = HOLES[index]
        assert ball() == hole.tee, (hole.name, ball(), hole.tee)
        capture(f"hole-{index+1:02}")
        if scout:
            check_view(game, hole.slug)
        if scout and hole.height > 144:
            start = game.memory[0xff42]
            view = static_view(game, hole.slug)
            plaque = game.screen.image.crop((0,0,64,16)).tobytes()
            game.button_press("up")
            game.tick(120)
            assert game.memory[0xff42] != start, (hole.name, "scouting never panned")
            assert game.screen.image.crop((0,0,64,16)).tobytes() == plaque, hole.name
            capture(f"scout-{index+1:02}")
            check_view(game, hole.slug)
            # Pressing A while looking at the pin must not charge a blind shot.
            game.button("a", delay=30)
            game.tick(65)
            game.button_release("up")
            game.tick(120)
            assert static_view(game, hole.slug) == view, (hole.name, "scouting changed the lie")
            tap("select")
            game.tick(40)
            assert len(game.screen.image.getcolors(256)) == 4
            tap("b")
            game.tick(80)
            assert static_view(game, hole.slug) == view, (hole.name, "book return")

        track = [hole.tee]
        for shot, (clicks, held) in enumerate(route, 1):
            aim("right" if clicks > 0 else "left", abs(clicks))
            path = putt(held)
            assert (path[-1] is None) == (shot == len(route)), (hole.name, shot, path[-1], route)
            track.extend(p for p in path if p)
        if hole.slug == "station":
            doorway = [x for x,y in track if 111 <= y <= 124]
            assert doorway and all(96 <= x <= 112 for x in doorway), doorway
        if hole.slug == "lockgate":
            lower = [x for x,y in track if 181 <= y <= 187]
            middle = [x for x,y in track if 131 <= y <= 137]
            upper = [x for x,y in track if 87 <= y <= 93]
            assert lower and min(lower) >= 98 and upper and max(upper) <= 54
            wide = route == PAR_ROUTES[index]
            assert middle and all(x >= 106 if wide else x <= 57 for x in middle), middle
        if hole.slug == "eclipse":
            jumps = [(a,b) for a,b in zip(track,track[1:]) if abs(b[0]-a[0]) > 25]
            assert len(jumps) == int(route == QUICK_ROUTES[index]), jumps
            if jumps:
                inlet,outlet = (mark[1:3] for mark in hole.obstacles)
                before,after = jumps[0]
                assert max(abs(a-b) for a,b in zip(before,inlet)) <= 7
                assert max(abs(a-b) for a,b in zip(after,outlet)) <= 4
        game.tick(150)

    def complete_round(routes, extra=0, scout=False):
        for _ in range(extra):
            putt(held=2)
            tap("b")
        scores = [len(route) for route in routes]
        scores[0] += extra
        for index, route in enumerate(routes):
            play_hole(index, route, scout)
            if index < len(routes)-1:
                next_screen()
        return scores

    def check_card(scores, board, player, prefill="ACE", initials="GJW"):
        assert [number(17, y, 64) for y in (*range(5,14),15)] == scores + [sum(scores)]
        pars = [3, 4, 4, 4, 5, 3, 4, 5, 4]
        assert sum(pars) == 36
        assert [number(12, y, 64) for y in (*range(5,14),15)] == pars + [sum(pars)]
        margin = sum(scores) - sum(pars)
        if margin:
            assert number(18, 3, 64) == abs(margin)
            sign_x = 18 - len(str(abs(margin)))
            assert tile(sign_x, 3) == 64 + (39 if margin > 0 else 36)
        else:
            assert tile(18, 3) == 64 + 10 + ord("E") - ord("A")
        stable(fireworks=margin < 0)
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

    try:
        assert ball() == first_tee
        tee = checkpoint()
        game.button_press("a")
        game.tick(FULL_POWER_FRAMES)
        assert ball() == first_tee
        game.button_release("a")
        game.tick(10)
        assert ball() not in (first_tee, None)
        tap("b")
        assert ball() == first_tee
        restore(tee)
        scores = complete_round(PAR_ROUTES, scout=True)
        assert scores == [h.par for h in HOLES]
        check_card(scores, [("GJW",36)], 0)
        game.stop(save=True)
        game = boot()

        # Replay, power-cycle, enter initials, keep tied ranks stable and replace
        # the worst qualifying round. Add real strokes at the tee for each score.
        board = [("GJW",36)]
        last = "GJW"
        for i,(extra,name) in enumerate([(0,"ACE"), (1,"PIP"), (3,"KIT"),
                                        (4,"BOB"), (40,None), (1,"GJW")]):
            if i:
                next_screen()
            scores = complete_round(QUICK_ROUTES, extra)
            total = sum(scores)
            rank = sum(score <= total for _,score in board)
            assert (rank < 5) == (name is not None)
            if name:
                board.insert(rank, (name, total))
                board = board[:5]
            check_card(scores, board, rank if name else None, last, name)
            if name:
                last = name
        print("Passed both complete nine-hole routes, par 36, scouting, course-book return, scoring, replay and saved ranks.")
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
    choose_round(game)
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
        extra = 10001 - sum(map(len, QUICK_ROUTES))
        quick_round_to_card(game, extra=extra)
        def row(y):
            start = 0x9800 + y * 32
            return game.memory[0, start:start + 20]

        assert row(5)[15:19] == [64 + int(c) for c in str(extra + len(QUICK_ROUTES[0]))]
        assert row(15)[15:20] == [64 + int(c) for c in "10001"]
        assert row(5)[14] == row(6)[14], "The score erased the par divider"
        assert row(15)[13:15] == [row(15)[0]] * 2, "Round par and score need a gutter"
    finally:
        game.stop(save=False)
    print("Passed four- and five-digit scorecard columns.")


def check_record_recovery(cart):
    def slot(generation, initials, records, tag=0xc5):
        rows = b"".join(struct.pack("<H3s", total, name.encode()) for total, name in records)
        return bytes((tag, 5, generation)) + rows.ljust(25, b"\0") + initials.encode()

    base = 3 * 8192 + 512
    round_score = sum(map(len, QUICK_ROUTES))
    previous = [(round_score+1, "OLD"), (65535, "MAX")]
    latest = [(9, "ACE"), (round_score, "TIE"), (round_score+2, "NEW"), (65535, "MAX")]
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
        (slot(0, "?LD", previous), slot(1, "NEW", []), 0, 0, "ACE", []),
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
            expected = sorted(old + [(round_score, name)], key=lambda row: row[0])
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
    # Old totals never compete on the par-36 course. Older slot pairs retain
    # their original data, including their newest generation after 255 wraps.
    ram = bytearray(32768)
    bank = 3 * 8192
    ram[bank:bank+13] = struct.pack("<BBB5H", 0xc5, 1, 0, 3, 4, 6, 7, 9)
    save = Path(str(cart) + ".ram")
    for version, base, name in [(2,64,"TWO"), (3,256,"PIP"), (4,384,"OLD")]:
        for slot, initials in enumerate(("OLD", name)):
            offset = bank + base + slot*31
            historical_score = {2: 2, 3: 5, 4: 17}[version]
            record = struct.pack("<H3s", historical_score, initials.encode())
            ram[offset:offset+31] = bytes((0xc5,version,(slot-1)%256)) + record*5 + initials.encode()
        for finish in ((False, True) if version >= 3 else (True,)):
            save.write_bytes(ram)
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
                    assert list(game.memory[start+16:start+18]) == [104+int(c) for c in str(sum(map(len, QUICK_ROUTES)))]
                    assert game.memory[start+64+17] == 104+36, "Legacy totals leaked into the board"
            finally:
                game.stop(save=True)
            data = save.read_bytes()
            assert data[bank:bank+512] == ram[bank:bank+512], "Overwrote legacy scores"
            auto = bank + 512
            assert data[auto:auto+3] == bytes((0xc5,5,0))
            assert data[auto+5:auto+8] == name.encode(), "Unconfirmed edits changed the automatic score"
            edited = auto + 31
            if finish:
                assert data[edited:edited+3] == bytes((0xc5,5,1))
                assert data[edited+5:edited+8] == new_name.encode()
                assert not any(data[edited+8:edited+28]), "Editing duplicated a score"
            else:
                assert data[edited:edited+31] == bytes(31)
    print("Passed two-hole, five-hole and original front-nine save isolation, generation wrap, interrupted entry and initials carry-over.")


if __name__ == "__main__":
    playtest(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "build" / "PocketPutt.gbc")
