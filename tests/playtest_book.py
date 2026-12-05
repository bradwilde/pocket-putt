"""Check each book page against its art and resume a putt from its exact lie."""
from pathlib import Path
import sys

import numpy as np
from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'design'))
from build_clubhouse import book_page, PAGE_COUNT


def playtest(rom):
    game = PyBoy(str(rom), window='null', sound_emulated=False)
    game.set_emulation_speed(0)

    def tap(button, settle=36):
        game.button_press(button)
        game.tick(4)
        game.button_release(button)
        game.tick(settle)

    def assert_page(index):
        target = np.asarray(book_page(index))
        screen = np.array(game.screen.image.convert('RGB'))
        colors = []
        for ink in range(4):
            swatch = screen[target == ink]
            colors.append(tuple(swatch[0]))
            assert np.all(swatch == swatch[0]), f'Page {index} has incorrect tile pixels'
        assert len(set(colors)) == 4, f'Page {index} lost a palette color'

    try:
        game.tick(180)
        tap('select')
        assert_page(0)
        for page in range(1, PAGE_COUNT):
            tap('right')
            assert_page(page)
        tap('right')
        assert_page(0)
        tap('left')
        assert_page(PAGE_COUNT - 1)
        tap('start')
        # Closing with Start returns to the title and consumes the button.
        title_sprite = game.get_sprite(0)
        assert (title_sprite.x + 3, title_sprite.y + 8) != (69, 129)
        tap('start', 90)
        tap('a', 180)
        tap('left')
        saved = game.screen.image.tobytes()
        sprite = game.get_sprite(0)
        assert (sprite.x + 3, sprite.y + 8) != (69, 129)
        tap('select')
        assert_page(1)
        tap('a')
        assert game.screen.image.tobytes() == saved, 'Closing the book changed the lie, aim, strokes, or course art'
        print('Passed all ten pocket-book pages, both wrap directions, title return, and mid-hole resume.')
    finally:
        game.stop(save=False)


if __name__ == '__main__':
    playtest(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'build/PocketPutt.gbc')
