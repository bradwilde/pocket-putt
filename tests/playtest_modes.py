"""Play the round chooser, both nines, the full scorecard and the separate save boards."""
from io import BytesIO
import os
from pathlib import Path
import struct
import sys

from PIL import ImageChops
from pyboy import PyBoy

from back_nine_routes import PAR_ROUTES as BACK_PAR, QUICK_ROUTES as BACK_QUICK
from front_nine_routes import QUICK_ROUTES as FRONT_QUICK

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "design"))
from championship import HOLES as FRONT
from back_nine import HOLES as BACK


def playtest(rom):
    ram = bytearray(32768)
    bank = 3 * 8192
    front = bank + 0x200
    original = bytes((0xc5, 5, 19)) + struct.pack("<H3s", 31, b"PIP") + bytes(20) + b"PIP"
    ram[front:front + len(original)] = original
    handle = BytesIO(ram)
    game = PyBoy(str(rom), ram_file=handle, window="null", sound_emulated=False)
    game.set_emulation_speed(0)

    def tap(key, held=2, settle=10):
        game.button_press(key)
        game.tick(held)
        game.button_release(key)
        game.tick(settle)

    def title_image():
        # The attract ball travels through this area while the music keeps playing.
        result = game.screen.image.convert("RGB")
        result.paste((0, 0, 0), (49, 98, 122, 133))
        return result

    def capture(name):
        if directory := os.getenv("PARK_PLAYTEST_CAPTURES"):
            game.screen.image.save(Path(directory) / f"{name}.png")

    def ball():
        sprite = game.get_sprite(0)
        return (sprite.x + 3, sprite.y + 8 + game.memory[0xff42]) if sprite.on_screen else None

    def play_holes(holes, routes):
        for index, (hole, route) in enumerate(zip(holes, routes, strict=True)):
            assert ball() == hole.tee, (hole.name, ball(), hole.tee)
            for n, (turn, power) in enumerate(route):
                for _ in range(abs(turn)):
                    tap("right" if turn > 0 else "left", settle=4)
                tap("a", power, settle=190)
                finished = n + 1 == len(route)
                assert (ball() is None) == finished, (hole.name, n, ball())
            if index + 1 < len(routes):
                tap("a", settle=130)
        game.tick(150)

    def digits(x, y, count):
        address = 0x9800 + y * 32 + x
        return ''.join(str(t - 64) for t in game.memory[0, address:address + count])

    def assert_card(holes, routes, first, strokes, par):
        for row, (hole, route) in enumerate(zip(holes, routes, strict=True), 5):
            assert digits(2, row, 2) == f"{first+row-5:02d}", (first, row, digits(2,row,2))
            assert digits(12, row, 1) == str(hole.par)
            assert digits(17, row, 1) == str(len(route))
        assert digits(16, 15, 2) == str(strokes)
        assert digits(11, 15, 2) == str(par)

    def submit(strokes):
        tap("a")
        for _ in range(3):
            tap("a")
        game.tick(60)
        address = 0x9800 + 7 * 32
        assert list(game.memory[0, address+6:address+9]) == [104 + 10 + ord(c)-65 for c in "PIP"]
        assert list(game.memory[0, address+16:address+18]) == [104 + int(c) for c in str(strokes)]
        assert game.memory[0, address + 64 + 6] == 104+36, "Ranks leaked between round types"

    def snapshot():
        state = BytesIO()
        game.save_state(state)
        state.seek(0)
        return state

    try:
        game.tick(180)
        title = title_image()
        tap("start", held=36)
        tap("a")
        header = (0, 0, 160, 88)
        chooser = game.screen.image.convert("RGB")
        capture("round-menu")
        assert not ImageChops.difference(title.crop(header), chooser.crop(header)).getbbox()
        assert ImageChops.difference(title.crop((0, 132, 160, 144)), chooser.crop((0, 132, 160, 144))).getbbox()
        tap("up")
        capture("round-menu-all")
        assert ImageChops.difference(chooser.crop((1, 89, 159, 103)), game.screen.image.convert("RGB").crop((1, 89, 159, 103))).getbbox()
        tap("down")
        assert not ImageChops.difference(chooser, game.screen.image.convert("RGB")).getbbox()
        tap("b")
        tap("b")
        assert not ImageChops.difference(title, title_image()).getbbox(), "Cancel changed the original title art"
        tap("select", settle=40)
        tap("b", settle=80)
        tap("start")
        tap("b")
        assert not ImageChops.difference(title, title_image()).getbbox(), "Title art did not survive guide and menu"

        tap("start")
        tap("a")
        tap("down")
        tap("a", settle=40)
        tap("a", settle=120)
        play_holes(BACK, BACK_PAR)
        back_score = sum(map(len, BACK_PAR))
        assert back_score == 36
        assert_card(BACK, BACK_PAR, 10, back_score, 36)
        capture("back-nine-scorecard")
        submit(back_score)
        capture("back-nine-board")
        board = snapshot()
        tap("a", settle=170)
        assert ball() == BACK[0].tee, ("Back Nine replay", ball())
        game.load_state(board)
        tap("b", settle=170)
        tap("down")
        tap("start", settle=40)
        tap("a", settle=140)
        holes = FRONT + BACK
        routes = FRONT_QUICK + BACK_QUICK
        total = sum(map(len, routes))
        play_holes(holes, routes)
        assert_card(FRONT, FRONT_QUICK, 1, total, 72)
        capture("all-18-front-card")
        tap("right")
        assert_card(BACK, BACK_QUICK, 10, total, 72)
        tap("b")
        assert_card(FRONT, FRONT_QUICK, 1, total, 72)
        tap("a")
        assert_card(BACK, BACK_QUICK, 10, total, 72)
        capture("all-18-back-card")
        submit(total)
        capture("all-18-board")
        tap("a", settle=170)
        assert ball() == FRONT[0].tee, ("All 18 replay", ball())
    finally:
        handle.seek(0)
        game.stop(save=True, ram_file=handle)

    saved = handle.getvalue()
    assert saved[front:front+0x80] == ram[front:front+0x80], "Changed the original front leaderboard"
    for offset, version, value in ((0x280,6,back_score), (0x300,7,total)):
        base = bank + offset
        assert saved[base:base+8] == bytes((0xc5,version,0)) + struct.pack("<H3s",value,b"PIP")
        assert saved[base+31:base+62] == bytes(31), "Wrote a second unconfirmed score slot"
    print(f"Passed Back Nine in {back_score} and All 18 in {total}, title restoration, scorecard paging, replay, menu return and isolated saved records.")


if __name__ == "__main__":
    playtest(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT / "build/PocketPutt.gbc")
