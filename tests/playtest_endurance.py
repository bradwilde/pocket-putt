"""Repeated screen and audio transitions on one running cartridge."""
from io import BytesIO
from pathlib import Path
import sys

from pyboy import PyBoy
from course_view import check_view
from round_start import static_title
from championship import HOLES as FRONT
from back_nine import HOLES as BACK
from magnolia import HOLES as MAGNOLIA
from pelican import HOLES as BAY

COURSES = (FRONT + BACK, MAGNOLIA, BAY)


def exercise(rom, cycles=72):
    game = PyBoy(str(rom), window="null", ram_file=BytesIO(bytes(32768)),
                 sound_emulated=True, sound_volume=100)
    game.set_emulation_speed(0)

    def press(sequence, delay=3, settle=32):
        for key in sequence.split():
            game.button(key, delay=delay)
            game.tick(delay + settle, True, True)

    def no_window():
        assert not game.memory[0xff40] & 32 or game.memory[0xff4a] >= 144, (i, "score window")

    def hud():
        assert game.memory[0xff40] & 32 and not game.memory[0xff4a], (i, "missing HUD")
        sp = game.get_sprite(0)
        assert sp.on_screen, (i, "missing ball")
        return sp.x+3, sp.y+8+game.memory[0xff42]

    try:
        game.tick(180)
        title = static_title(game)
        mode = light = 0
        sound = True
        for i in range(cycles):
            course = i % 3
            press("start")
            if i: press("right")
            if i and i % 9 == 0:
                press("select down right start")
            card = static_title(game, menu=True)
            press("a")
            if i and i % 3 == 0:
                press("down")
                mode = (mode+1)%3
            chooser = static_title(game, menu=True)
            assert card.crop((0,16,160,80)) == chooser.crop((0,16,160,80)), i
            press("a b")
            assert static_title(game, menu=True) == chooser, (i,"standings")
            press("a a")
            game.tick(170)
            hole = COURSES[course][9 if mode == 1 else 0]
            assert hud() == hole.tee, (i, "wrong tee", hud())
            check_view(game, hole.slug, light == 2)
            press("a", delay=2, settle=170)
            lie = hud()
            assert lie != hole.tee, (i,"shot lost")
            # Visit the book during a scroll, then change the time of day in play.
            game.button_press("up")
            game.tick(5+i%19)
            press("select right left")
            game.button_release("up")
            press(("a","b","start","select")[i%4], delay=21, settle=110)
            assert hud() == lie, (i,"book exit",lie,hud())
            check_view(game, hole.slug, light == 2)
            press("start down down a")
            if i%2 == 0:
                press("right")
                sound = not sound
            press("down right down right b b")
            light = (light + 1) % 3
            game.tick(105, True, True)
            assert hud() == lie, (i,"pause exit")
            assert bool(game.memory[0xff26] & 128) == sound, (i,"sound setting")
            check_view(game, hole.slug, light == 2)
            # Cancel a restart, then abandon the round via explicit confirmation.
            press("start down a right b b")
            game.tick(65)
            assert hud() == lie, (i,"cancelled restart")
            press("start up a right a")
            game.tick(160)
            no_window()
            assert static_title(game, menu=True) == chooser, (i,"rounds after quit")
            press("b")
            no_window()
            assert static_title(game, menu=True) == card, (i,"course after quit")
            press("b")
            game.tick(95)
            no_window()
            assert static_title(game) == title, (i,"title after quit")
            if (i+1)%9 == 0:
                print(i+1, "round exits passed,", game.frame_count, "frames", flush=True)
    finally:
        game.stop(save=False)


if __name__ == "__main__":
    exercise(Path(sys.argv[1]) if len(sys.argv)>1 else Path("build/PocketPutt.gbc"))
