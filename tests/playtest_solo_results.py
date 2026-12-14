"""Read the solo results lettering from the emulator and verify all five saved positions."""
from io import BytesIO
from pathlib import Path
from struct import pack
import sys

from pyboy import PyBoy

from back_nine_routes import QUICK_ROUTES as BACK
from front_nine_routes import QUICK_ROUTES as FRONT

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "design"))
from build_hud import FONT


def playtest(rom, rank):
    # Play 18 holes on a blank board. For ranks 2–5 the 21-stroke front
    # nine ties an existing score, which must keep its earlier position.
    all_18 = rank == 1
    ram = bytearray(32768)
    if not all_18:
        names = (b"ACE", b"MAX", b"BAY", b"TEE", b"PAR")
        scores = [(21 + (i + 2 - rank) * 2, name) for i, name in enumerate(names)]
        slot = bytes((0xc5, 5, 0)) + b"".join(pack("<H3s", *row) for row in scores) + b"AAA"
        start = 3 * 8192 + 0x200
        ram[start:start + len(slot)] = slot
    game = PyBoy(str(rom), window="null", ram_file=BytesIO(ram))
    game.set_emulation_speed(0)

    def tap(button, held=3, settle=24):
        game.button(button, delay=held)
        game.tick(held + settle)

    def lettering(x, y, label):
        # Sample the rendered compact face, including the blank columns between letters.
        image = game.screen.image
        background = image.getpixel((x - 1, y))
        for i, char in enumerate(label):
            for row, mask in enumerate(FONT[char]):
                ink = sum(8 >> dx for dx in range(4)
                          if image.getpixel((x + i * 5 + dx, y + row)) != background)
                assert ink == int(mask, 16), (label, i, row, ink)

    def check_card(side):
        lettering(7, 17, "POCKET PARK")
        lettering(154 - len(side) * 5, 17, side)
        lettering(69, 25, "TO PAR")

    def check_controls(cursor):
        lettering(7, 137, "A  SAVE" if cursor == 2 else "A  NEXT")
        lettering(99, 137, "B  PREVIOUS" if cursor else " " * 11)

    try:
        game.tick(180)
        tap("start")
        tap("a")
        if all_18:
            tap("down")
            tap("down")
        tap("a")
        tap("a", settle=154)
        routes = FRONT + BACK if all_18 else FRONT
        for hole, shots in enumerate(routes):
            for clicks, power in shots:
                for _ in range(abs(clicks)):
                    tap("right" if clicks > 0 else "left", 2, 4)
                tap("a", power, 190)
            if hole + 1 < len(routes):
                tap("a", settle=150)
        game.tick(180)
        if all_18:
            check_card("18  FRONT 9")
            tap("a")
            check_card("18  BACK 9")
            tap("b")
            check_card("18  FRONT 9")
            tap("right")
        else:
            check_card("FRONT NINE")
        tap("a")
        label = "NEW RECORD" if all_18 else f"RANK {rank}"
        lettering(121 - len(label) * 5 // 2, 37, label)
        check_controls(0)
        tap("a")
        check_controls(1)
        tap("b")
        check_controls(0)
        tap("up")
        tap("a")
        tap("a")
        check_controls(2)
        tap("a", settle=55)
        row = 0x9800 + (7 + 2 * (rank - 1)) * 32
        expected = b"BCE" if all_18 else b"BAA"
        assert game.memory[0, row + 6:row + 9] == [114 + c - 65 for c in expected], "Lost initials"
        assert game.memory[1, row + 2] == 13, "Wrong rank highlighted"
        assert game.memory[0, row + 2] == 104 + rank
    finally:
        game.stop(save=False)


if __name__ == "__main__":
    rom = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/PocketPutt.gbc"
    for rank in range(1, 6):
        playtest(rom, rank)
    print("Verified solo scorecard sides, record and tie labels, initials controls and highlighted ranks.")
