"""Compile the editable indexed results artwork; pass --redraw to lay out the cards."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw

from build_hud import FONT
from championship import HOLES as FRONT
from back_nine import HOLES as BACK
from magnolia import SHORT_NAMES
from pelican import SHORT_NAMES as BAY_NAMES

ROOT = Path(__file__).resolve().parents[1]
STATES = ROOT / "plugins/putting/engine/src/states"
DEST = STATES / "park_art.inc"
SOURCE = ROOT / "design/park-records.png"
ART = Image.open(SOURCE)
assert ART.mode == "P" and ART.size == (160, 448)
ROW, SELECTED, GREEN, PAPER = 4, 5, 6, 7
GOLD = 2


def tile_at(x, y):
    return ART.crop((x * 8, y * 8, x * 8 + 8, y * 8 + 8)).tobytes()


def bitplane(pixels, bit):
    return sum(((value >> bit) & 1) << (7 - x) for x, value in enumerate(pixels))


def array(name, values, kind="uint8_t"):
    groups = [", ".join(map(str, values[i:i+16])) for i in range(0, len(values), 16)]
    return f"static const {kind} {name}[] = {{\n    " + ",\n    ".join(groups) + "\n};\n"


def word(draw, x, y, value, color, headline=False):
    width = 6 if headline else 4
    height = 11 if headline else 6
    for char in value:
        for j, nibble in enumerate(FONT[char]):
            bits = int(nibble, 16)
            for i in range(4):
                if bits & (8 >> i):
                    shear = (5 - j) // 3 if headline else 0
                    draw.rectangle((x + i * width // 4 + shear, y + j * height // 6,
                                    x + (i + 1) * width // 4 + shear - 1,
                                    y + (j + 1) * height // 6 - 1), fill=color)
        x += width + 1


def star(draw, x, y, ink):
    for row, bits in enumerate((0x10, 0x10, 0x38, 0xfe, 0x7c, 0x38, 0x6c, 0x44)):
        for col in range(7):
            if bits & (128 >> col):
                draw.point((x + col, y + row), ink)


def redraw():
    # Keep the illustrated clubhouse and the original author’s live-letter artwork.
    skyline = ART.crop((0, 144, 160, 176))
    palette = ART.getpalette()
    tones = [
        ("14574C", "4EC6AB", "A96342", "CEBB73"),  # skyline pines and river
        ("254E41", "A86F42", "C4B971", "F8E4AB"),  # clubhouse roof and stone
        ("247066", "71C8B1", "CCBC70", "F7E8B7"),
        ("14574C", "61B6A1", "4F9A7F", "A8CB78"),
        ("164A45", "F5EBC9", "2E6558", "0C322E"),  # rank row
        ("DDB960", "173F36", "F4D887", "A98740"),  # selected row / initial
        ("0D3634", "FFF1CB", "DCC27C", "446C59"),  # green enamel
        ("F5E9C8", "184A41", "D4CBAA", "8F9078"),  # card stock
    ]
    for i, ramp in enumerate(tones):
        for j, rgb in enumerate(ramp):
            p = (i * 4 + j) * 3
            palette[p:p+3] = bytes.fromhex(rgb)
    ART.putpalette(palette)

    green, paper, row = GREEN * 4, PAPER * 4, ROW * 4
    for page in range(3):
        card = Image.new("P", (160, 144), green)
        sky = skyline.crop((0, 16, 160, 32)) if page == 0 else skyline
        if page == 2:
            sky = skyline.crop((0, 8, 160, 32))
        card.paste(sky, (0, 0))
        d = ImageDraw.Draw(card)
        title = ("SCORECARD", "INITIALS", "LEADERBOARD")[page]
        if page:
            word(d, 7, 35 if page == 1 else 26, title, green + 1, headline=True)

        if page == 0:
            # The course and side occupy row two. Leave six complete cells
            # for a signed five-digit margin on the line below.
            word(d, 7, 25, "SCORECARD", green + 1)
            word(d, 69, 25, "TO PAR", green + 2)
            d.rectangle((0, 32, 159, 135), fill=paper)
            for x, label in ((10, "HOLE"), (38, "LANDMARK"), (92, "PAR"), (116, "STROKES")):
                word(d, x, 33, label, paper + 1)
            for i, name in enumerate(hole.name for hole in FRONT):
                y = (5 + i) * 8
                word(d, 38, y + 1, name, paper + 1)
            for x in (34, 87, 112):
                d.line((x, 40, x, 111), fill=paper + 2)
            d.line((6, 115, 153, 115), fill=paper + 3)
            word(d, 12, 121, "ROUND TOTAL", paper + 1)
            d.line((6, 130, 153, 130), fill=paper + 2)
            word(d, 61, 137, "A  NEXT", green + 1)
        elif page == 1:
            for x in (24, 64, 104):
                d.rectangle((x, 56, x + 31, 87), fill=green + 3)
                d.rectangle((x + 1, 57, x + 30, 86), fill=green)
                d.line((x + 2, 85, x + 29, 85), fill=green + 2)
            for x, direction in ((33, -1), (44, 1)):
                point = 105 if direction == -1 else 110
                d.line((x + 2, 105, x + 2, 110), fill=green + 2)
                d.line((x, point - 2 * direction, x + 2, point), fill=green + 2)
                d.line((x + 2, point, x + 4, point - 2 * direction), fill=green + 2)
            word(d, 60, 105, "CHANGE LETTER", green + 1)
            d.line((8, 128, 151, 128), fill=green + 3)
        else:
            word(d, 7, 49, "RANK", green + 2)
            star(d, 44, 48, green + 2)
            word(d, 55, 49, "CHALLENGE", green + 2)
            word(d, 112, 49, "STROKES", green + 2)
            for i in range(5):
                y = 56 + i * 16
                d.rectangle((0, y, 159, y + 15), fill=row)
                d.line((0, y, 159, y), fill=row + 2)
                d.line((0, y + 15, 159, y + 15), fill=row + 3)
                for x in (37, 103):
                    d.line((x, y + 3, x, y + 12), fill=row + 2)
            word(d, 22, 137, "A  REPLAY", green + 1)
            word(d, 98, 137, "B  MENU", green + 1)
        ART.paste(card, (0, 144 * page))
    # The final glyph is the positive score sign. The original 39 remain at
    # their published indices, including the ranking pointer and empty entries.
    d = ImageDraw.Draw(ART)
    d.rectangle((152, 440, 159, 447), fill=0)
    d.line((153, 443, 157, 443), fill=1)
    d.line((155, 441, 155, 445), fill=1)
    ART.save(SOURCE, optimize=True)


def landmark_labels(names):
    # Seven tiles span the landmark column, including both printed rules.
    image = Image.new("L", (56, 72), 0)
    d = ImageDraw.Draw(image)
    for row, label in enumerate(names):
        assert len(label) <= 10
        word(d, 6, row * 8 + 1, label, 1)
    for x in (2, 55):
        d.line((x, 0, x, 71), fill=2)
    return image


def strip_data(image):
    data = []
    for y in range(image.height // 8):
        for x in range(image.width // 8):
            pixels = image.crop((8*x, 8*y, 8*x+8, 8*y+8)).tobytes()
            data.extend(bitplane(pixels[k:k+8], bit) for k in range(0,64,8) for bit in (0,1))
    return data


def score_labels():
    def compact_row(left, right):
        image = Image.new("L", (160, 8), 0)
        draw = ImageDraw.Draw(image)
        word(draw, 7, 1, left, 2)
        word(draw, 154 - 5 * len(right), 1, right, 1)
        return strip_data(image)

    def badge(label, arrows=False):
        image = Image.new("L", (64, 16), 0)
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((0 if arrows else 2, 2, 63, 13), radius=3, fill=2)
        word(draw, (32 if arrows else 33) - (len(label) * 5 // 2), 5, label, 0)
        if arrows:
            draw.line([(6, 5), (3, 8), (6, 11)], fill=0)
            draw.line([(57, 5), (60, 8), (57, 11)], fill=0)
        return strip_data(image)

    names = [tuple(hole.name for hole in BACK), SHORT_NAMES[:9], SHORT_NAMES[9:], BAY_NAMES[:9], BAY_NAMES[9:]]
    rows = [v for group in names for v in strip_data(landmark_labels(group))]
    courses = ("POCKET PARK", "MAGNOLIA NATIONAL", "PELICAN BAY")
    headers = [v for course in courses
               for mode in ("FRONT NINE", "BACK NINE", "ALL 18")
               for v in compact_row(course, mode)]
    headers.extend(v for course in courses for side in ("18  FRONT 9", "18  BACK 9")
                   for v in compact_row(course, side))
    badges = [v for name in ("NEW RECORD", "RANK 2", "RANK 3", "RANK 4", "RANK 5", "RECENT")
              for v in badge(name)]
    badges.extend(v for name in ("ALL", "CLASSIC", "CHALLENGE") for v in badge(name, arrows=True))
    entry_keys = [v for a, b in (("A  NEXT", ""), ("A  NEXT", "B  PREVIOUS"), ("A  SAVE", "B  PREVIOUS"))
                  for v in compact_row(a, b)]
    source = ('// Generated by design/build_park_records.py.\n#pragma bank 255\n'
              '#include <gb/gb.h>\nBANKREF(score_labels)\n')
    for name, contents in (("scorecard_names", rows), ("board_headers", headers),
                           ("result_badges", badges), ("entry_keys", entry_keys)):
        source += array(name, contents).removeprefix("static ")
    (STATES / "score_labels.c").write_text(source)


def record_controls():
    def strip(left, right, middle="", page=0):
        image = Image.new("L", (160, 8), 0)
        d = ImageDraw.Draw(image)
        word(d, 4, 1, left, 1)
        word(d, 156 - len(right) * 5, 1, right, 1)
        if middle:
            word(d, 80 - len(middle) * 5 // 2, 1, middle, 2)
        if page:
            d.line([(88, 4), (91, 1), (94, 4)], fill=2)
            word(d, 98, 1, str(page), 2)
            d.line((103, 6, 105, 1), fill=2)
            word(d, 107, 1, "2", 2)
            d.line([(114, 3), (117, 6), (120, 3)], fill=2)
        return strip_data(image)

    footers = [v for left, right in (("A PLAY CLASSIC", "B BACK"), ("A PLAY CHALLENGE", "B BACK"),
                                     ("A REPLAY", "B MENU"))
               for page in range(3) for v in strip(left, right, page=page)]
    status = []
    for rules in ("CLASSIC", "CHALLENGE"):
        for rank in range(1, 7):
            result = f"RANK {rank}" if rank <= 5 else "OUTSIDE TOP 5"
            caption = f"SAVED  {rules}  {result}"
            assert len(caption) <= 31
            status.extend(strip("", "", caption))
    actions = [v for args in (("", "A BACK NINE"), ("A EDIT NAME", "START NEXT"),
                              ("B FRONT", "START NEXT", "A EDIT"), ("SELECT EDIT", "A NEXT"),
                              ("B FRONT", "A NEXT", "SELECT EDIT"))
               for v in strip(*args)]
    icon = Image.new("L", (8, 16))
    d = ImageDraw.Draw(icon)
    d.line((0, 0, 7, 0), fill=2)
    d.line((0, 15, 7, 15), fill=3)
    star(d, 1, 4, 1)
    player = Image.new("L", (64, 8))
    word(ImageDraw.Draw(player), 9, 1, "PLAYER", 2)
    source = ('// Generated by design/build_park_records.py.\n#pragma bank 255\n'
              '#include <gb/gb.h>\nBANKREF(record_controls)\n')
    for name, contents in (("board_keys", footers), ("save_status", status),
                           ("card_keys", actions), ("challenge_star", strip_data(icon)),
                           ("board_columns", strip_data(player))):
        source += array(name, contents).removeprefix("static ")
    (STATES / "record_controls.c").write_text(source)


def main():
    if "--redraw" in sys.argv:
        redraw()
    tiles, tilemap, attributes = {}, [], []
    for y in range(54):
        for x in range(20):
            colors = tile_at(x, y)
            palettes = {color // 4 for color in colors}
            assert len(palettes) == 1, (x, y, palettes)
            key = tuple(bitplane(colors[r:r+8], bit) for r in range(0, 64, 8) for bit in (0, 1))
            index = tiles.setdefault(key, len(tiles))
            tilemap.append(index % 256)
            attributes.append(palettes.pop() | (8 if index >= 256 else 0))
    assert len(tiles) <= 320, "Bank one reserves tiles 64 onwards for live lettering"
    rgb = ART.getpalette()
    palette = [sum(round(rgb[i+c]*31/255) << (5*c) for c in range(3)) for i in range(0, 96, 3)]
    glyphs = []
    for i in range(40):
        pixels = tile_at(i % 20, 54 + i // 20)
        glyphs.extend(bitplane(pixels[r:r+8], 0) for r in range(0, 64, 8))
    DEST.write_text("// Generated from design/park-records.png by design/build_park_records.py.\n" +
                    array("park_palette", palette, "uint16_t") +
                    array("park_tiles", [b for tile in tiles for b in tile]) +
                    array("park_map", tilemap) + array("park_attributes", attributes) +
                    array("park_glyphs", glyphs))
    score_labels()
    record_controls()


if __name__ == "__main__":
    main()
