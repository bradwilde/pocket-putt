"""Check actual animation during a sustained charge in each lighting mode."""
from io import BytesIO
from pathlib import Path
import sys
from PIL import Image
from pyboy import PyBoy

from course_view import check_view
from round_start import choose_round


def play(rom, course, lighting):
    game = PyBoy(str(rom), window="null", ram_file=BytesIO(bytes(32768)))
    game.set_emulation_speed(0)
    def tap(key):
        game.button(key, delay=3)
        game.tick(35)
    try:
        game.tick(180)
        tap("start")
        if lighting:
            for button in ["start","a","down","down", "right" if lighting == 1 else "left", "b", "b"]:
                tap(button)
        if course:
            tap("right" if course == 1 else "left")
        choose_round(game)
        game.tick(150)
        slug = ("sideboard","magnolia01","pelican01")[course]
        check_view(game, slug, lighting == 2)
        sprite = game.get_sprite(0)
        start = (sprite.x, sprite.y)
        baseline = game.screen.image.copy()
        game.button_press("a")
        samples = set()
        for f in range(55):
            game.tick(9)
            sprite = game.get_sprite(0)
            assert (sprite.x, sprite.y) == start, (slug, lighting, "charged ball moved")
            # Away from power meter, ball, projected sight and scrolling HUD.
            offset = game.memory[0xff42]
            box = ((0,16,48,64),(112,184-offset,128,192-offset),
                   (80,136-offset,96,144-offset))[course]
            samples.add(game.screen.image.crop(box).tobytes())
        assert len(samples) > 1, (slug, lighting, "animation frozen during charge")
        game.button("b", delay=3)
        game.tick(12)
        game.button_release("a")
        game.tick(35)
        check_view(game, slug, lighting == 2)
        tap("select")
        tap("b")
        game.tick(80)
        check_view(game, slug, lighting == 2)
        return baseline
    finally:
        game.stop(save=False)


if __name__ == "__main__":
    rom = Path(sys.argv[1]) if len(sys.argv)>1 else Path("build/PocketPutt.gbc")
    frames = Image.new("RGB", (480,432))
    for course in range(3):
        colors = set()
        for light in range(3):
            frame = play(rom, course, light)
            frames.paste(frame, (course*160,light*144))
            colors.add(tuple(sorted(frame.crop((0,16,160,144)).getcolors(256),reverse=True)[0][1]))
        assert len(colors)==3, (course,"lighting modes")
    if len(sys.argv)>2:
        frames.resize((960,864),Image.Resampling.NEAREST).save(sys.argv[2])
    print("Verified 3 lighting modes on each course, live animation during charge and guide return.")
