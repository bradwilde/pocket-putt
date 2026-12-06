"""Exercise the attract loop and interrupt it at different points in the actual ROM."""
from pathlib import Path
import sys

from pyboy import PyBoy

from round_start import choose_round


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
    playtest_title(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "build" / "PocketPutt.gbc")
    print("Passed title music, two complete bank-and-drop loops and five Start timings.")
