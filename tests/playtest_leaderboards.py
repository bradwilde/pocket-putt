"""Browse the nine Classic pre-round leaderboards and verify that previewing never writes a score."""
from io import BytesIO
from pathlib import Path
import struct
import sys

from PIL import ImageChops
from pyboy import PyBoy

from round_start import static_title

ROOT = Path(__file__).resolve().parents[1]
SCORE_BANK = 3 * 8192
OFFSETS = (0x200, 0x280, 0x300, 0x380, 0x400, 0x480, 0x900, 0x980, 0xa00)
NAMES = ("OUT", "INN", "ALL", "TEE", "PIN", "CUP", "BAY", "SEA", "SUN")


def check_back_timing(rom, held):
    """Exercise the late B sample at frame 802 with both a tap and a hold."""
    game = PyBoy(str(rom), window="null", ram_file=BytesIO(bytes(32768)))
    game.set_emulation_speed(0)
    try:
        game.tick(125)
        for button in ("start", "a"):
            game.tick(144)
            game.button(button, delay=5)
            game.tick(50)
        game.tick(144)
        rounds = static_title(game, menu=True)
        game.button("a", delay=5)
        game.tick(145)
        assert static_title(game, menu=True) != rounds, "Leaderboard did not open"
        game.button("b", delay=held)
        game.tick(held + 40)
        assert static_title(game, menu=True) == rounds, (
            held, "B at frame 802 should go back exactly one menu")
    finally:
        game.stop(save=False)


def playtest(rom, populated):
    ram = bytearray(32768)
    if populated:
        for board, offset in enumerate(OFFSETS):
            entries = b"".join(struct.pack("<H3s", 25 + board + rank * 3, NAMES[board].encode())
                               for rank in range(5))
            slot = bytes((0xc5, 5 + board + (6 if board >= 6 else 0), 0)) + entries + NAMES[board].encode()
            start = SCORE_BANK + offset
            ram[start:start + len(slot)] = slot
    backing = BytesIO(ram)
    game = PyBoy(str(rom), window="null", ram_file=backing, sound_emulated=True, sound_volume=100)
    game.set_emulation_speed(0)

    def tap(button, held=3, settle=40):
        game.button(button, delay=held)
        game.tick(held + settle, True, True)

    def screen():
        return game.screen.image.convert("RGB")

    def check_standings(board):
        if populated:
            for rank in range(5):
                addr = 0x9800 + (7 + rank * 2) * 32
                name = bytes(65 + b - 114 for b in game.memory[0, addr+6:addr+9])
                total = [104 + int(d) for d in str(25 + board + rank * 3)]
                assert name.decode() == NAMES[board], (board, rank, name)
                assert game.memory[0, addr+16:addr+18] == total
                assert game.memory[1, addr+2] == 12, "Previews should not highlight a new rank"
        else:
            addr = 0x9800 + 9 * 32 + 3
            expected = [64 + (ord(c) - 65 + 10 if c != " " else 38) for c in "NO SCORES YET"]
            assert game.memory[0, addr:addr + len(expected)] == expected, board

    try:
        game.tick(180, True, True)
        title = static_title(game)
        tap("start")
        images = set()
        for course in range(3):
            if course:
                tap("down")
            tap("a")
            for mode in range(3):
                if mode:
                    tap("down")
                before = static_title(game, menu=True)
                # Holding the confirm button cannot skip the leaderboard and begin the hole.
                tap("start" if mode == 1 else "a", held=65)
                board = course * 3 + mode
                check_standings(board)
                images.add(screen().crop((0, 40, 160, 48)).tobytes())
                game.tick(100, True, True)
                check_standings(board)
                tap("b")
                assert not ImageChops.difference(static_title(game, menu=True), before).getbbox(), (
                    course, mode, "round selector changed when closing the board")
            tap("down")  # Return to Front Nine before choosing the other course.
            tap("b")
        assert len(images) == 9, "Course and round headers must identify every board"
        tap("b")
        assert not ImageChops.difference(title, static_title(game)).getbbox(), "Title background/palettes changed"
        peaks = []
        for _ in range(90):
            game.tick(1, True, True)
            pcm = game.sound.ndarray[:game.sound.raw_buffer_head // 2]
            peaks.append(int(pcm.max()) - int(pcm.min()))
        assert max(peaks) > 1, "The title music did not survive browsing the nine boards"
    finally:
        backing.seek(0)
        game.stop(save=True, ram_file=backing)
    assert backing.getvalue()[SCORE_BANK:] == ram[SCORE_BANK:], "Browsing modified saved records"


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/PocketPutt.gbc"
    for populated in (False, True):
        playtest(path, populated)
    for held in (1, 65):
        check_back_timing(path, held)
    print("Verified nine empty boards, forty-five saved rankings, quick and held inputs, menu return, title music and read-only SRAM.")
