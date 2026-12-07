"""Exercise all 18 boards together, switching rules, courses and save generations."""
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from struct import pack
import sys

from pyboy import PyBoy

from playtest_career import BANK, NEW, EMPTY, inspect, tap
from round_start import static_title

# Published addresses and leaderboard versions, grouped in the order a user
# sees them, with Classic before Challenge. Versions 5..16 predate Pelican Bay.
BOARDS = (
    ((0x200, 5), (0x280, 6), (0x300, 7), (0x380, 8), (0x400, 9), (0x480, 10),
     (0x900, 17), (0x980, 18), (0xA00, 19)),
    ((0x600, 11), (0x680, 12), (0x700, 13), (0x780, 14), (0x800, 15), (0x880, 16),
     (0xA80, 20), (0xB00, 21), (0xB80, 22)),
)


def slot(version, serial, records):
    rows = b"".join(pack("<H3s", value, name) for value, name in records)
    return bytes((0xC5, version, serial)) + rows + records[-1][1]


def fixture(corrupt):
    ram = bytearray(32768)
    expected = {}
    for group in BOARDS:
        for idx, (offset, version) in enumerate(group):
            low = 18 if idx % 3 == 2 else 9
            # Include the legal minimum, a tie and scores of every column width.
            scores = [low, low, 100 + version, 1000 + version, 65535]
            records = [(v, bytes((65+version-5, 65+i, 90-i))) for i, v in enumerate(scores)]
            old_records = [(v+1, name[::-1]) for v, name in records[:-1]] + [(65535, b"OLD")]
            old = slot(version, 255, old_records)
            latest = bytearray(slot(version, 0, records))
            if corrupt:
                # Interrupted commit, wrong course, illegal name, impossible
                # minimum, gap in ranks, and records out of order.
                issues = [(0, 0), (1, 99), (5, 0), (3, low - 1), (8, 0), (8, low + 120)]
                index, value = issues[(version - 5) % len(issues)]
                latest[index] = value
            expected[version] = old_records if corrupt else records
            start = BANK + offset
            ram[start:start+62] = old + latest if version & 1 else latest + old
    return ram, expected


def check_records(game, version, records):
    for i, (value, name) in enumerate(records):
        at = 0x9800 + 32 * (7 + 2*i)
        assert game.memory[0, at+6:at+9] == [114 + c - 65 for c in name], (version, i, name)
        end = at + 18
        digits = [104 + int(c) for c in str(value)]
        assert game.memory[0, end-len(digits):end] == digits, (version, i, value)
        assert game.memory[1, at+2] == 12, (version, i, "preview highlighted a score")


def browse(rom, corrupt):
    ram, expected = fixture(corrupt)
    game = PyBoy(str(rom), window="null", ram_file=BytesIO(ram))
    game.set_emulation_speed(0)
    saved = BytesIO()
    headers = {}
    try:
        game.tick(180)
        tap(game, "start")
        for rules, group in enumerate(BOARDS):
            if rules:
                for key in ("select", "down", "right", "start"):
                    tap(game, key)
            for course in range(3):
                tap(game, "a")
                for mode in range(3):
                    _, version = group[3*course + mode]
                    selector = static_title(game, menu=True)
                    tap(game, "a", settle=55)
                    check_records(game, version, expected[version])
                    header = game.screen.image.crop((0, 24, 160, 48)).tobytes()
                    assert header not in headers, (version, headers.get(header), "duplicate header")
                    headers[header] = version
                    tap(game, "b", held=2, settle=45)
                    assert static_title(game, menu=True) == selector, (version, "wrong round after B")
                    tap(game, "down")
                tap(game, "b")
                tap(game, "right")
        assert len(headers) == 18
    finally:
        game.stop(save=True, ram_file=saved)
    assert saved.getvalue()[BANK:] == ram[BANK:], "Viewing boards wrote to save bank"


def settings_matrix(rom):
    # Alternate B and Start to close the settings panel in both the clubhouse
    # and pause menu. Reread every combination on a new emulated cold boot.
    for sound in (0, 1):
        for intros in (0, 1):
            for lighting in range(3):
                before = replace(EMPTY, sound=1-sound, intros=1-intros, lighting=(lighting+1)%3)
                after = replace(EMPTY, sound=sound, intros=intros, lighting=lighting)
                ram, _ = fixture(False)
                ram[NEW:NEW+41] = before.record(2, 254)
                game = PyBoy(str(rom), window="null", ram_file=BytesIO(ram))
                game.set_emulation_speed(0)
                saved = BytesIO()
                try:
                    game.tick(180)
                    tap(game, "start")
                    if intros:
                        for key in ("left", "a", "a", "a"):
                            tap(game, key)
                        game.tick(150)
                        for key in ("start", "down", "down", "a"):
                            tap(game, key)
                    else:
                        tap(game, "start")
                        tap(game, "a")
                    for key in ("a", "down", "right", "down", "left", "start" if sound else "b", "b"):
                        tap(game, key)
                    game.tick(100)
                    if intros:
                        assert game.get_sprite(0).on_screen, (after, "resume after settings")
                finally:
                    game.stop(save=True, ram_file=saved)
                data = saved.getvalue()
                ram[NEW + 41:NEW + 82] = after.record(2, 255)
                assert data[BANK:] == ram[BANK:], (after, "unexpected save contents")
                inspect(rom, data, after)


def playtest(rom):
    for corrupt in (False, True):
        browse(rom, corrupt)
    print("Verified 18 distinct headers, 90 ranks, ties, rollover, fallback and read-only browsing.")
    settings_matrix(rom)
    print("Verified all 12 audio, intro and lighting combinations after a cold boot.")
    # 0 means no best. The maximum round score of 65,535 is still a real result.
    full = replace(EMPTY, counters=(65535,)*7, best=(65535,)*9, trophies=127, courses=7)
    ram = bytearray(32768)
    ram[NEW:NEW+41] = full.record(2, 255)
    data = inspect(rom, ram, full, edit=True)
    assert data[NEW:NEW+82] == full.record(2,255) + replace(full, sound=0).record(2,0)
    inspect(rom, data, replace(full, sound=0))
    print("Verified maximum career counters and bests before and after a settings save at serial rollover.")


if __name__ == "__main__":
    playtest(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1] / "build/PocketPutt.gbc")
