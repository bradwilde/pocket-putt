"""Check each book page against its art and resume a putt from its exact lie."""
from pathlib import Path
import sys

import numpy as np
from pyboy import PyBoy

from round_start import choose_round

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'design'))
from build_clubhouse import book_page, PAGE_COUNT


def assert_book_page(game, index, magnolia=False):
    target = np.asarray(book_page(index, magnolia))
    screen = np.array(game.screen.image.convert('RGB'))
    colors = []
    for ink in range(4):
        swatch = screen[target == ink]
        colors.append(tuple(swatch[0]))
        assert np.all(swatch == swatch[0]), f'Page {index} has incorrect tile pixels'
    assert len(set(colors)) == 4, f'Page {index} lost a palette color'


def check_title_resume(rom):
    game = PyBoy(str(rom), window='null', sound_emulated=True, sound_volume=100)
    game.set_emulation_speed(0)

    def ball():
        sprite = game.get_sprite(0)
        return (sprite.x - 1, sprite.y + 8) if sprite.on_screen else None

    def audio_active():
        pcm = game.sound.ndarray[:game.sound.raw_buffer_head // 2]
        return int(pcm.max()) - int(pcm.min()) > 1

    try:
        game.tick(295, True, True)
        assert 57 < ball()[0] < 78  # Midway from the tee to the first rail.
        game.button('select')
        game.tick(430, True, True)
        assert len(game.screen.image.getcolors(256)) == 4, 'Opening the title guide did not draw its four-color page'
        book = game.screen.image.tobytes()
        assert not audio_active(), 'Attract music continued while its ball animation was suspended'
        game.button_press('up')
        game.tick(3)
        game.button_press('a')
        game.tick(4, True, True)
        game.button_release('a')
        path, heard = [], False
        for _ in range(145):
            game.tick(1, True, True)
            path.append(ball())
            heard |= audio_active()
        assert game.screen.image.tobytes() != book, 'Holding Up trapped the book after A was released'
        rail = path.index((78, 119))
        cup = path.index((106, 110), rail)
        assert None in path[cup:], 'Resumed title ball missed its sink animation'
        assert heard, 'Title music did not resume'
        game.button_release('up')
        # Start on the first visible frame after closing a second read.
        game.button('select')
        game.tick(30, True, True)
        book = game.screen.image.tobytes()
        game.button('b')
        for _ in range(45):
            game.tick(1, True, True)
            if game.screen.image.tobytes() != book:
                break
        else:
            raise AssertionError('Title guide did not close')
        game.button_press('start')
        game.tick(6, True, True)
        game.button_release('start')
        game.tick(30)
        choose_round(game)
        game.tick(65, True, True)
        sprite = game.get_sprite(0)
        assert (sprite.x + 3, sprite.y + 8) == (69, 129)
        assert not audio_active(), 'Title audio leaked onto the green'
        game.tick(25, True, True)
        assert audio_active() and game.memory[0xff12] == 0x44, 'Park theme did not start on the tee'
    finally:
        game.stop(save=False)


def playtest(rom):
    check_title_resume(rom)
    game = PyBoy(str(rom), window='null', sound_emulated=False)
    game.set_emulation_speed(0)

    def tap(button, settle=36):
        game.button_press(button)
        game.tick(4)
        game.button_release(button)
        game.tick(settle)

    try:
        game.tick(180)
        tap('select')
        assert_book_page(game, 0)
        for page in range(1, PAGE_COUNT):
            tap('right')
            assert_book_page(game, page)
        tap('right')
        assert_book_page(game, 0)
        tap('left')
        assert_book_page(game, PAGE_COUNT - 1)
        tap('start')
        # Closing with Start returns to the title and consumes the button.
        title_sprite = game.get_sprite(0)
        assert (title_sprite.x + 3, title_sprite.y + 8) != (69, 129)
        tap('start')
        choose_round(game)
        game.tick(90)
        tap('a', 180)
        tap('left')
        from course_view import static_view
        saved = static_view(game, 'sideboard')
        sprite = game.get_sprite(0)
        assert (sprite.x + 3, sprite.y + 8) != (69, 129)
        tap('select')
        assert_book_page(game, 1)
        tap('a')
        assert static_view(game, 'sideboard') == saved, 'Closing the book changed the lie, aim, strokes, or course art'
        print(f'Passed all {PAGE_COUNT} course-book pages, both wrap directions, title return, and mid-hole resume.')
    finally:
        game.stop(save=False)


if __name__ == '__main__':
    playtest(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'build/PocketPutt.gbc')
