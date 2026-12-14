"""Migrate 2.0 careers, play Pelican Bay and cold-boot the expanded save."""
from dataclasses import dataclass, replace
from io import BytesIO
from pathlib import Path
from struct import pack
import sys

from PIL import Image, ImageDraw
from pyboy import PyBoy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "design"))
from build_clubhouse import label

from pelican_routes import QUICK_ROUTES
from round_start import choose_round

BANK = 3 * 8192
OLD = BANK + 0x500
NEW = BANK + 0xc00
GLYPHS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-./<>:*"


@dataclass(frozen=True)
class Career:
    counters: tuple
    best: tuple
    trophies: int
    sound: int
    intros: int
    lighting: int
    courses: int

    def record(self, version, serial):
        # Both versions have seven 16-bit counters and a five-byte tail.
        fields = self.counters + self.best[:6 if version == 1 else 9]
        body = pack(f"<{len(fields)}H5B", *fields, self.trophies, self.sound,
                    self.intros, self.lighting, self.courses)
        check = serial ^ 0x63
        for byte in body:
            check = ((check * 2 + (check >> 7)) & 255) ^ byte
        return bytes((0x9a, version, serial)) + body + bytes((check,))


EMPTY = Career((0,) * 7, (0,) * 9, 0, 1, 1, 0, 0)
PRIOR = Career((22, 270, 1085, 33, 11, 2, 1), (37, 38, 71, 39, 43, 80, 0, 0, 0),
               0x37, 1, 0, 1, 3)
LATEST = Career((23, 288, 1154, 37, 12, 3, 1), (34, 35, 69, 36, 38, 70, 0, 0, 0),
                0x3f, 0, 0, 2, 3)


def fixture(first, second):
    assert len(first) == len(second) == 35
    ram = bytearray(32768)
    # Distinct sentinels in all twelve original leaderboard regions.
    for offset in (0x200, 0x600):
        for i in range(6):
            start = BANK + offset + i * 128
            ram[start:start + 128] = bytes([offset // 256 + i]) * 128
    ram[OLD:OLD + 70] = first + second
    return ram


def tap(game, key, held=3, settle=24):
    game.button(key, delay=held)
    game.tick(held + settle)


def check_choice(game, y, key, value, active=False, disabled=False):
    # Compare the complete visible strip, including the spaces and arrows.
    dark, gold, paper, mint = (8, 56, 56), (248, 200, 72), (248, 232, 192), (160, 216, 144)
    ink = dark if active else mint if disabled else paper
    row = Image.new("RGB", (144, 8), gold if active else dark)
    draw = ImageDraw.Draw(row)
    label(draw, (3, 0), key, ink, False, 7 if key == "LIGHTING" else 8)
    pitch = 6 if value == "CHALLENGE" else 7
    label(draw, (103 - (len(value)*pitch-1)//2, 0), value, ink, False, pitch)
    if not disabled:
        label(draw, (66, 0), "<", ink, False)
        label(draw, (136, 0), ">", ink, False)
    assert game.screen.image.convert("RGB").crop((8, y*8, 152, y*8+8)) == row, (y, key, value)


def inspect(rom, ram, expected, *, edit=False, play=False):
    """Read visible clubhouse tiles through the controls, with no RAM pokes."""
    game = PyBoy(str(rom), window="null", ram_file=BytesIO(ram))
    game.set_emulation_speed(0)

    def press(sequence):
        for key in sequence.split():
            tap(game, key)

    def check(x, y, text):
        addr = 0x9800 + 32 * y + x
        tiles = game.memory[0, addr:addr + len(text)]
        wanted = [128 - len(GLYPHS) + GLYPHS.index(c) for c in text]
        assert tiles == wanted, (x, y, text, tiles, wanted)

    def number(y, value):
        text = str(value)
        check(18 - len(text), y, text)

    result = BytesIO()
    try:
        game.tick(180)
        press("start start")
        names = ("ROUNDS", "HOLES", "STROKES", "BIRDIES", "EAGLES", "ACES", "GAME WINS")
        for y, key, n in zip((5, 6, 7, 10, 11, 12, 14), names, expected.counters, strict=True):
            check(2, y, key)
            number(y, n)
        stats = game.screen.image.convert("RGB")
        dark = stats.getpixel((8, 32))
        gold = stats.getpixel((8, 26))
        press("right")
        trophies = game.screen.image.convert("RGB")
        assert stats.crop((0, 24, 160, 32)) == trophies.crop((0, 24, 160, 32)), "Border overwritten"
        medals = ("FINISH A ROUND", "BREAK PAR", "HOLE IN ONE", "MAGNOLIA 18 <PAR",
                  "PARK + MAGNOLIA", "WIN MULTIPLAYER", "ALL THREE 18S")
        for i, name in enumerate(medals):
            y = 40 + 12 * i
            won = bool(expected.trophies & (1 << i))
            assert (trophies.getpixel((12, y)) == gold) == won, (name, won)
            # Include both halves of the rows that straddle tile boundaries.
            row = Image.new("RGB", (128, 12), dark)
            label(ImageDraw.Draw(row), (1, 0), name, gold if won else (248, 232, 192), False, 8)
            assert trophies.crop((24, y, 152, y+12)) == row, (name, won)
        press("right")
        bests = game.screen.image.convert("RGB")
        bands = set()
        for i, name in enumerate(("POCKET PARK", "MAGNOLIA NATIONAL", "PELICAN BAY")):
            y = 32 + 32 * i
            color = bests.getpixel((8, y))
            bands.add(color)
            band = Image.new("RGB", (144, 8), dark)
            draw = ImageDraw.Draw(band)
            draw.rectangle((0, 0, 143, 6), color)
            label(draw, (72 - (len(name)*7-1)//2, 0), name, dark, True, 7)
            assert bests.crop((8, y, 152, y+8)) == band, name
        assert len(bands) == 3 and dark not in bands, "Missing course color"
        for i, value in enumerate(expected.best):
            number(5 + i + i // 3, value or "--")
        press("a")
        check_choice(game, 6, "SOUND", "ON" if expected.sound else "OFF", active=True)
        check_choice(game, 8, "INTROS", "ON" if expected.intros else "OFF")
        check_choice(game, 10, "LIGHTING", ("DAY", "SUNSET", "NIGHT")[expected.lighting])
        if edit:
            press("right")
        press("b b")
        if play:
            press("down down")
            choose_round(game, round_index=2)
            game.tick(140)
            for i, route in enumerate(QUICK_ROUTES):
                for j, (clicks, power) in enumerate(route):
                    for _ in range(abs(clicks)):
                        tap(game, "right" if clicks > 0 else "left", 2, 4)
                    tap(game, "a", power, 210)
                    assert game.get_sprite(0).on_screen == (j + 1 < len(route)), (i, j)
                if i < 17:
                    tap(game, "a", settle=160)
            game.tick(155)
    finally:
        game.stop(save=True, ram_file=result)
    saved = result.getvalue()
    expected_bank = bytearray(ram[BANK:NEW])
    if play:
        # This run ends at the scorecard, before any initials input.
        expected_bank[0xa00:0xa00+31] = (bytes((0xc5, 19, 0)) +
            pack("<H3s", sum(map(len, QUICK_ROUTES)), b"ACE") + bytes(20) + b"ACE")
    assert saved[BANK + 0x200:NEW] == expected_bank[0x200:], "Changed unrelated scores or career"
    return saved


def playtest(rom):
    older = PRIOR.record(1, 254)
    newest = LATEST.record(1, 255)
    bad = newest[:-1] + bytes((newest[-1] ^ 1,))
    # Check both slot orders, serial rollover, damaged writes, impossible
    # settings with an otherwise valid checksum and an empty recovery.
    for a, b, expected in (
        (newest, older, LATEST),
        (PRIOR.record(1, 255), LATEST.record(1, 0), LATEST),
        (older, bad, PRIOR),
        (bad, older, PRIOR),
        (older, replace(LATEST, lighting=3).record(1, 255), PRIOR),
        (bad, bytes(35), EMPTY),
    ):
        raw = fixture(a, b)
        data = inspect(rom, raw, expected)
        assert data[NEW:NEW + 82] == bytes(82), "Read-only browsing wrote a save"

    # Saving a setting wraps serial 255 to 0 and leaves the 2.0 data intact.
    raw = fixture(older, newest)
    first = inspect(rom, raw, LATEST, edit=True)
    changed = replace(LATEST, sound=1)
    previous = changed.record(2, 0)
    assert first[NEW:NEW + 82] == bytes(41) + previous
    second = inspect(rom, first, changed, play=True)
    # The actual 18-hole card must earn the all-three medal and only fill
    # Pelican's All 18 personal best. Confirm exact category counts too.
    scores = list(map(len, QUICK_ROUTES))
    pars = (3, 4, 4, 5, 3, 4, 4, 5, 4, 4, 3, 5, 4, 4, 3, 5, 4, 4)
    under = [par - score for par, score in zip(pars, scores, strict=True) if score != 1]
    increases = (1, 18, sum(scores), under.count(1), under.count(2), scores.count(1), 0)
    final = replace(changed, counters=tuple(a + b for a, b in zip(changed.counters, increases)),
                    best=changed.best[:8] + (sum(scores),), courses=7, trophies=0x7f)
    assert second[NEW:NEW + 82] == final.record(2, 1) + previous
    inspect(rom, second, final)
    # Simulate losing the last commit tag, then losing both modern copies.
    interrupted = bytearray(second)
    interrupted[NEW] = 0
    inspect(rom, interrupted, changed)
    interrupted[NEW + 81] ^= 1
    inspect(rom, interrupted, LATEST)


if __name__ == "__main__":
    playtest(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "build/PocketPutt.gbc")
    print("Verified 2.0 career import, redundant saves, rollback, settings, stats, medals and Pelican Bay best on reboot.")
