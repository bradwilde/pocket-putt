"""Run all six Pelican Bay rounds, checking tees, greens, guides and saved records."""
from io import BytesIO
import os
from pathlib import Path
import sys

from pyboy import PyBoy

from course_view import check_view, static_view
from pelican_routes import PAR_ROUTES, QUICK_ROUTES
from playtest_book import assert_book_page
from pelican import HOLES
from playtest_challenge import play_round

ROOT = Path(__file__).resolve().parents[1]


def playtest(rom):
    assert len(HOLES) == len(QUICK_ROUTES) == len(PAR_ROUTES) == 18
    assert [sum(h.par for h in HOLES[n:n+9]) for n in (0, 9)] == [36, 36]
    ram = BytesIO(bytes(32768))
    saved = {}
    for mode, (first, end) in enumerate(((0, 9), (9, 18), (0, 18))):
        ram.seek(0)
        game = PyBoy(str(rom), ram_file=ram, window="null", sound_emulated=False)
        game.set_emulation_speed(0)

        def tap(key, held=3, settle=24):
            game.button(key, delay=held)
            game.tick(held + settle)

        def ball():
            sprite = game.get_sprite(0)
            if sprite.on_screen:
                return sprite.x + 3, sprite.y + 8 + game.memory[0xff42]

        def capture(name):
            if directory := os.getenv("PELICAN_CAPTURES"):
                game.screen.image.save(Path(directory) / (name + ".png"))

        def check_card(offset):
            for row, hole in enumerate(HOLES[offset:offset + 9], 5):
                i = offset + row - 5
                address = 0x9800 + row * 32
                assert game.memory[0, address+2:address+4] == [64 + int(d) for d in f"{i+1:02d}"]
                assert game.memory[0, address+12] == 64 + hole.par
                assert game.memory[0, address+17] == 64 + len(routes[i]), (hole.name, "strokes")
            for value, right in ((sum(h.par for h in HOLES[first:end]), 12), (total, 17)):
                digits = [64 + int(d) for d in str(value)]
                stop = 0x9800 + 15 * 32 + right + 1
                assert game.memory[0, stop-len(digits):stop] == digits

        try:
            game.tick(180)
            tap("start")
            tap("down")
            tap("down")
            tap("a")
            for _ in range(mode):
                tap("down")
            tap("a", settle=45)
            capture(f"records-empty-{mode}")
            tap("a", settle=140)

            routes = QUICK_ROUTES if mode == 2 else PAR_ROUTES
            total = sum(map(len, routes[first:end]))
            for i in range(first, end):
                hole = HOLES[i]
                assert ball() == hole.tee, (hole.name, ball(), hole.tee)
                if mode == 2:
                    check_view(game, hole.slug)
                    capture(f"tee-{i+1:02}")
                    tee_picture = static_view(game, hole.slug)
                    game.button_press("up")
                    game.tick(130)
                    check_view(game, hole.slug)
                    capture(f"green-{i+1:02}")
                    game.button_release("up")
                    game.tick(130)
                    tap("select", settle=45)
                    assert_book_page(game, i + 1, 2)
                    capture(f"guide-{i+1:02}")
                    tap("b", settle=85)
                    assert static_view(game, hole.slug) == tee_picture, (hole.name, "return to tee")
                for stroke, (clicks, held) in enumerate(routes[i], 1):
                    for _ in range(abs(clicks)):
                        tap("right" if clicks > 0 else "left", held=2, settle=4)
                    tap("a", held, settle=200)
                    assert (ball() is None) == (stroke == len(routes[i])), (hole.name, stroke, ball())
                if i + 1 < end:
                    tap("a", settle=145)
            game.tick(150)
            check_card(first)
            if mode == 2:
                tap("right")
                check_card(9)
            capture(f"card-{mode}")
            tap("a", settle=35)
            for _ in range(3):
                tap("a", settle=30)
            capture(f"saved-{mode}")
            tap("b", settle=150)  # Return to the same course and round.
            tap("a", settle=50)
            stop = 0x9800 + 7 * 32 + 18
            digits = [104 + int(d) for d in str(total)]
            assert game.memory[0, stop-len(digits):stop] == digits, (mode, total, "pre-round record")
            capture(f"records-saved-{mode}")
        finally:
            ram.seek(0)
            game.stop(save=True, ram_file=ram)
        # Each boot reuses the previous round's SRAM. All three Classic
        # records must survive independently, with the other courses untouched.
        data = ram.getvalue()[3 * 8192:]
        saved[mode] = bytes((0xc5, 17 + mode, 0, total, 0)) + b"AAA"
        for index, record in saved.items():
            slot = 0x900 + 128 * index
            assert data[slot:slot+8] == record, ("Pelican Classic board", index)
        assert not any(data[0x200:0x500] + data[0x600:0x900] + data[0xa80:0xc00])
        print(f"Pelican Bay Classic {first+1:02}–{end:02}: {total} strokes, card and records verified.")

    for mode in range(3):
        play_round(rom, 2, mode)


if __name__ == "__main__":
    playtest(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/PocketPutt.gbc")
