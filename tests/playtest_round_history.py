"""Cold-boot real rounds before initials entry and browse the saved Clubhouse cards."""
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from struct import pack
import sys

from pyboy import PyBoy

from front_nine_routes import QUICK_ROUTES
from playtest import quick_round_to_card
from playtest_all_boards import slot
from playtest_career import BANK, GLYPHS, tap
from playtest_challenge import CHALLENGE_ROUTES

HISTORY = BANK + 0xD00
FRONT = BANK + 0x200
CLASSIC_SCORE = sum(map(len, QUICK_ROUTES))
CHALLENGE_SCORE = sum(map(len, CHALLENGE_ROUTES[0]))


@contextmanager
def session(rom, data, *, browsing=False):
    game = PyBoy(str(rom), window="null", ram_file=BytesIO(data))
    game.set_emulation_speed(0)
    saved = BytesIO()
    try:
        if browsing:
            game.tick(180)
        yield game, saved
    finally:
        game.stop(save=True, ram_file=saved)
    if browsing:
        assert saved.getvalue()[BANK:] == data[BANK:], "Browsing wrote to the save bank"


def press(game, keys):
    for key in keys.split():
        tap(game, key, settle=40)


def label(game, x, y, text):
    address = 0x9800 + y*32 + x
    actual = game.memory[0, address:address + len(text)]
    assert actual == [128 - len(GLYPHS) + GLYPHS.index(c) for c in text], (x, y, text, actual)


def solo_card(game, name, strokes, rules, position="1/1"):
    label(game, 4, 4, "POCKET PARK")
    label(game, 1, 6, "FRONT 9")
    label(game, 19 - len(rules), 6, rules)
    label(game, 1, 7, "SOLO")
    label(game, 13, 7, "PAR 36")
    label(game, 2, 10, name)
    label(game, 19 - len(str(strokes)), 10, str(strokes))
    label(game, 18 - len(position), 15, position)


def only_score(game, name, strokes):
    row = 0x9800 + 7*32
    assert game.memory[0, row+6:row+9] == [114 + ord(c) - ord("A") for c in name]
    assert game.memory[0, row+16:row+18] == [104 + int(c) for c in str(strokes)]
    assert game.memory[0, row+64+6] == 104+36, "Editing initials duplicated the score"


def challenge_autosave(rom, *, at_ribbon=False):
    with session(rom, bytes(32768)) as (game, saved):
        game.tick(180)
        for key in "start select down right start a a a".split():
            tap(game, key)
        game.tick(130)
        for hole, shots in enumerate(CHALLENGE_ROUTES[0]):
            for shot, (clicks, held, delay) in enumerate(shots):
                if delay:
                    game.tick(delay)
                for _ in range(abs(clicks)):
                    tap(game, "right" if clicks > 0 else "left", 2, 4)
                if at_ribbon and hole == 8 and shot == len(shots) - 1:
                    game.button("a", delay=held)
                    for _ in range(held + 190):
                        game.tick()
                        if any(s.on_screen and 64 <= s.tile_identifier <= 82
                               for s in (game.get_sprite(i) for i in range(16))):
                            break
                    else:
                        raise AssertionError("Final ribbon never appeared")
                else:
                    tap(game, "a", held, 190)
            if hole < 8:
                tap(game, "a", settle=150)
        if not at_ribbon:
            game.tick(180)
            end = 0x9800 + 15*32 + 18
            assert game.memory[0, end-2:end] == [64 + int(c) for c in str(CHALLENGE_SCORE)]
        # Power off during the ribbon or on the scorecard, with no further input.
    with session(rom, saved.getvalue(), browsing=True) as (game, _):
        press(game, "start a a")
        only_score(game, "ACE", CHALLENGE_SCORE)
        press(game, "b b start left")
        solo_card(game, "ACE", CHALLENGE_SCORE, "CHALLENGE")
        press(game, "left")
        label(game, 16, 5, str(CHALLENGE_SCORE))
        press(game, "left")
        label(game, 16, 5, "--")


def edit_or_skip(rom):
    for keys, name in (("a up a a a", "BCE"), ("start", "ACE")):
        with session(rom, bytes(32768)) as (game, saved):
            quick_round_to_card(game)
            press(game, keys)
            only_score(game, name, CLASSIC_SCORE)
        with session(rom, saved.getvalue(), browsing=True) as (game, _):
            press(game, "start start left")
            solo_card(game, name, CLASSIC_SCORE, "CLASSIC")
            press(game, "up down")
            solo_card(game, name, CLASSIC_SCORE, "CLASSIC")
            press(game, "b a a")
            only_score(game, name, CLASSIC_SCORE)


def tenth_place(rom):
    # Four Classic and five Challenge rounds already beat this card.
    # Setup initials take precedence over the previous high scorer.
    ram = bytearray(32768)
    for offset, version, size in ((FRONT, 5, 4), (BANK + 0x600, 11, 5)):
        rows = [(value, b"OLD") for value in range(10, 10 + size)]
        rows += [(0, b"\0\0\0")] * (5 - size)
        ram[offset:offset+31] = slot(version, 0, rows)[:-3] + b"OLD"
    with session(rom, ram) as (game, saved):
        game.tick(180)
        press(game, "start select down down down up start b")
        quick_round_to_card(game)
        press(game, "start")
        last = 0x9800 + 15*32
        assert game.memory[0, last:last+3] == [141, 105, 104], "Expected highlighted tenth place"
        assert game.memory[0, last+6:last+9] == [115, 116, 118], "Setup name BCE lost"
        assert game.memory[1, last+2] == 13
        press(game, "right")
        assert game.memory[0, last+2] == 109 and game.memory[1, last+2] == 13
        press(game, "right")
        assert game.memory[1, last+2] == 12, "Wrong mode highlighted"
        press(game, "right down")
        assert game.memory[1, last+2] == 13
    with session(rom, saved.getvalue(), browsing=True) as (game, _):
        press(game, "start start left")
        solo_card(game, "BCE", CLASSIC_SCORE, "CLASSIC")


def full_history():
    # Last generation before rollover. Include an older four-player match
    # whose winning golfer took more strokes and a best that outlives its card.
    data = bytearray((0xD7, 1, 255, 10))
    data.extend(pack("<9H", 0, 0, 0, 0, 0, 64, 0, 29, 0))
    data.extend(pack("<5B16s4H4B", 1, 2, 1, 4, 1, b"PIP\0BAY\0ACE\0FOX\0",
                     64, 70, 75, 66, 2, 8, 3, 4))
    for score in range(31, 40):
        data.extend(pack("<5B16s4H4B", 2, 1, 0, 1, 0, b"BAY", score, 0, 0, 0, 0, 0, 0, 0))
    total = weighted = 0
    for byte in data[2:]:
        total = (total + byte) & 255
        weighted = (weighted + total) & 255
    return data + bytes((total, weighted))


def check_history(rom):
    ram = bytearray(32768)
    top = slot(5, 9, [(score, b"PIP") for score in range(9, 14)])
    ram[FRONT:FRONT+len(top)] = top
    # A pre-history Pelican Bay Challenge board beats the newer history best.
    legacy = slot(21, 1, [(score, b"BAY") for score in range(18, 23)])
    bay = BANK + 0xB00
    ram[bay:bay+len(legacy)] = legacy
    with session(rom, ram, browsing=True) as (game, _):
        press(game, "start start left up down")
        label(game, 3, 6, "NO ROUNDS YET")
        press(game, "left")
        label(game, 16, 14, "18")
    old = full_history()
    ram[HISTORY:HISTORY+len(old)] = old
    with session(rom, ram) as (game, saved):
        quick_round_to_card(game)
        press(game, "a")
        assert game.memory[0, 0x9800 + 7*32 + 17] == 104+9, "Expected the existing top five"
    data = saved.getvalue()
    assert data[FRONT:BANK+0xC00] == ram[FRONT:BANK+0xC00], "Nonqualifier changed rankings"
    assert data[HISTORY:HISTORY+len(old)] == old
    newest = HISTORY + len(old)
    assert data[newest:newest+4] == bytes((0xD7, 1, 0, 10))
    with session(rom, data, browsing=True) as (game, _):
        press(game, "start start left")
        solo_card(game, "PIP", CLASSIC_SCORE, "CLASSIC", "1/10")
        press(game, "up")
        label(game, 13, 15, "10/10")
        label(game, 17, 10, "38")  # 39 was the oldest, now evicted.
        press(game, "down down")
        label(game, 1, 4, "MAGNOLIA NATIONAL")
        label(game, 1, 6, "ALL 18")
        label(game, 10, 6, "CHALLENGE")
        label(game, 1, 7, "MATCH PLAY")
        label(game, 13, 7, "PAR 72")
        label(game, 14, 15, "2/10")
        for y, (name, shots, wins) in enumerate(
                (("PIP", "64", "2"), ("BAY", "70", "8"), ("ACE", "75", "3"), ("FOX", "66", "4")), 10):
            label(game, 2, y, name)
            label(game, 12, y, shots)
            label(game, 18, y, wins)
        press(game, "left")
        label(game, 16, 11, "64")
        label(game, 16, 14, "18")
    for damaged in (newest, newest + len(old) - 1):
        interrupted = bytearray(data)
        interrupted[damaged] ^= 1
        with session(rom, interrupted, browsing=True) as (game, _):
            press(game, "start start left")
            label(game, 1, 7, "MATCH PLAY")
            press(game, "up")
            label(game, 17, 10, "39")

    with session(rom, ram) as (game, saved):
        quick_round_to_card(game)
        press(game, "select up a a a")
    edited = saved.getvalue()
    assert edited[FRONT:BANK+0xC00] == ram[FRONT:BANK+0xC00]
    with session(rom, edited, browsing=True) as (game, _):
        press(game, "start start left")
        solo_card(game, "QIP", CLASSIC_SCORE, "CLASSIC", "1/10")
        press(game, "down")
        label(game, 1, 7, "MATCH PLAY")


if __name__ == "__main__":
    rom = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "build/PocketPutt.gbc"
    challenge_autosave(rom)
    challenge_autosave(rom, at_ribbon=True)
    edit_or_skip(rom)
    tenth_place(rom)
    check_history(rom)
    print("Verified autosaves, initials edits, nonqualifiers, both bests, recent rounds and save recovery.")
