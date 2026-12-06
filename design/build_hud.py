"""Draw the native hole plaques and compile the 24 reusable in-play HUD tiles."""
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
STATES = ROOT / "plugins/putting/engine/src/states"
DMG = [(224, 248, 207), (134, 192, 108), (48, 104, 80), (7, 24, 33)]
PAPER, GOLD, SHADE, INK = range(4)
# Six scanlines per letter. The four-bit nibbles describe a four-pixel face.
FONT = {
    " ": "000000", "!": "222202", "+": "022f20", "0": "699996", "1": "262227",
    "2": "69124f", "3": "e1611e", "4": "999f11", "5": "f8e11e",
    "6": "68e996", "7": "f12244", "8": "696996", "9": "699716",
    "A": "699f99", "B": "e9e99e", "C": "788887", "D": "e9999e",
    "E": "f8e88f", "F": "f8e888", "G": "788b97", "H": "999f99",
    "I": "722227", "J": "111196", "K": "9acaa9", "L": "88888f",
    "M": "9ff999", "N": "9ddbb9", "O": "699996", "P": "e99e88",
    "Q": "6999b7", "R": "e99ea9", "S": "78611e", "T": "f22222",
    "U": "999996", "V": "999966", "W": "999ff9", "X": "996699",
    "Y": "996222", "Z": "f1248f",
}


def word(draw, x, y, value, color=PAPER):
    for char in value:
        for row, bits in enumerate(FONT[char]):
            mask = int(bits, 16)
            for col in range(4):
                if mask & (8 >> col):
                    draw.point((x + col, y + row), fill=color)
        x += 5


def strip(width):
    return Image.new("L", (width, 8), INK)


# The large numbers use a compact slanted sports face on the brass plate.
NUMBERS = (
    ("01110", "11011", "11011", "11011", "11011", "11011", "01110"),
    ("00110", "01110", "00110", "00110", "00110", "00110", "01111"),
    ("01110", "11011", "00011", "00110", "01100", "11000", "11111"),
    ("11110", "00011", "00011", "01110", "00011", "00011", "11110"),
    ("00110", "01110", "11010", "11010", "11111", "00010", "00010"),
    ("11111", "11000", "11000", "11110", "00011", "00011", "11110"),
    ("01110", "11000", "11000", "11110", "11011", "11011", "01110"),
    ("11111", "00011", "00110", "00110", "01100", "01100", "01100"),
    ("01110", "11011", "11011", "01110", "11011", "11011", "01110"),
    ("01110", "11011", "11011", "01111", "00011", "00011", "01110"),
)


def paint_hole_id(image, hole_index, name=None):
    """Stamp the color-indexed source header into an RGB Game Boy background."""
    if name is None:
        from championship import HOLES as front
        from back_nine import HOLES as back
        name = (front if hole_index < 9 else back)[hole_index % 9].name
    plaque = Image.new("L", (160, 16), INK)
    draw = ImageDraw.Draw(plaque)
    draw.polygon([(0, 0), (18, 0), (15, 15), (0, 15)], fill=GOLD)
    draw.line([(0, 0), (18, 0)], fill=PAPER)
    draw.line([(0, 15), (15, 15)], fill=SHADE)
    for x, digit in zip((2, 9), divmod(hole_index + 1, 10)):
        for row, bits in enumerate(NUMBERS[digit]):
            # Stretch seven designed rows to ten, keeping the counters open.
            top = 3 + (row * 10 // 7)
            bottom = 3 + ((row + 1) * 10 // 7) - 1
            for col, bit in enumerate(bits):
                if bit == "1":
                    for y in range(top, bottom + 1):
                        draw.point((x + col + (12 - y) // 4, y), fill=INK)
    word(draw, 21, 1, "HOLE", GOLD)
    for i in range(9):
        x = 43 + i * 2
        draw.line((x, 2, x, 5), fill=PAPER if i == hole_index % 9 else
                  GOLD if i < hole_index % 9 else SHADE)
    if len(name) > 9:
        # A small clubhouse sign face keeps the full GLASSHOUSE name on its brass plaque.
        face = dict(zip("GLASHOUE", ("344753", "444447", "255755", "347216",
                                     "557555", "255552", "555552", "746447")))
        for i, letter in enumerate(name):
            for y, bits in enumerate(face[letter]):
                for x in range(3):
                    if int(bits, 16) & (4 >> x):
                        draw.point((20 + 4*i + x, 9+y), fill=PAPER)
    else:
        word(draw, 19, 9, name)
    draw.line((63, 1, 63, 14), fill=SHADE)
    plaque = plaque.convert("P")
    plaque.putpalette([v for rgb in DMG for v in rgb] + [0] * (768 - 12))
    image.paste(plaque.convert("RGB"), (0, 0))


def text_strip(width, value, color=PAPER, x=1):
    image = strip(width)
    word(ImageDraw.Draw(image), x, 1, value, color)
    return image


def key_label(width, key, value, accent=False):
    image = strip(width)
    draw = ImageDraw.Draw(image)
    draw.rectangle((1, 0, 8, 7), fill=GOLD if accent else PAPER)
    for point in ((1, 0), (1, 7), (8, 0), (8, 7)):
        draw.point(point, fill=INK)
    if key in ("up", "down"):
        tip, head = (1, 3) if key == "up" else (6, 4)
        draw.line((4, 2, 4, 5), fill=INK)
        draw.line((3, head, 5, head), fill=INK)
        draw.point((4, tip), fill=INK)
    else:
        word(draw, 3, 1, key, INK)
    word(draw, 12, 1, value, PAPER)
    return image


def tile_bytes(image):
    data = []
    for x0 in range(0, image.width, 8):
        for y in range(8):
            lo = hi = 0
            for x in range(x0, x0 + 8):
                color = image.getpixel((x, y))
                lo = (lo << 1) | (color & 1)
                hi = (hi << 1) | (color >> 1)
            data.extend((lo, hi))
    return data


def meter_tile(segment, lit):
    image = strip(8)
    draw = ImageDraw.Draw(image)
    top = 5 - (segment * 5 // 7)
    draw.rectangle((1, top + 1, 6, 6), fill=GOLD if lit else SHADE)
    draw.line((2, top, 6, top), fill=PAPER if lit else SHADE)
    return image


def build():
    tables = {}

    def add(name, image):
        tables[name] = tile_bytes(image)

    for par in (3, 4, 5):
        line = strip(96)
        draw = ImageDraw.Draw(line)
        word(draw, 2, 1, "PAR", GOLD)
        word(draw, 20, 1, str(par))
        draw.line((30, 1, 30, 6), fill=SHADE)
        word(draw, 35, 1, "STROKES", GOLD)
        add(f"hud_par_{par}", line)
    add("hud_aim_power", key_label(48, "A", "POWER", True))
    add("hud_read_key", key_label(48, "down", "BANK"))
    add("hud_bank_read", text_strip(48, "BANK LINE", GOLD))
    add("hud_putt", key_label(32, "A", "PUTT", True))
    for key, name, label in (("down", "bank", "BANK"), ("up", "look", "LOOK")):
        add(f"hud_{name}", key_label(32, key, label))
        add(f"hud_{name}_active", key_label(32, key, label, True))
    add("hud_next_key", key_label(48, "A", "NEXT", True))
    add("hud_card_key", key_label(48, "A", "CARD", True))
    # Condensed E/L faces fit the full instruction beside eight separate tiles.
    line = strip(32)
    release = ImageDraw.Draw(line)
    x = 0
    for letter in "RELEASE":
        word(release, x, 1, letter)
        if letter in "EL":
            release.line((x + 3, 1, x + 3, 6), fill=INK)
            x += 4
        else:
            x += 5
    add("hud_release", line)
    add("hud_rolling", text_strip(32, "ROLL", x=2))
    for result in ("ACE!", "ALBATROSS", "EAGLE", "BIRDIE", "PAR", "BOGEY", "DOUBLE", "HOLED"):
        add("hud_result_" + result.strip("!").lower(), text_strip(48, result, GOLD, 2))
    for name, lit in (("off", False), ("on", True)):
        tables[f"hud_meter_{name}"] = [
            v for segment in range(8) for v in tile_bytes(meter_tile(segment, lit))
        ]
    tables["hud_digits"] = [int(row, 16) for n in range(10) for row in FONT[str(n)]]
    tables["hud_letters"] = [int(row,16) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" for row in FONT[c]]
    for label in ("mill", "slope", "sand", "water", "bridge", "tunnel", "rough", "rotor", "water +1"):
        add("hud_" + label.replace(" +1","_penalty"), text_strip(48, label.upper(), GOLD, 2))
    lines = ["/* Generated by design/build_hud.py. Two bitplanes per tile row. */"]
    for name, values in tables.items():
        lines.append(f"static const uint8_t {name}[] = {{")
        for i in range(0, len(values), 16):
            lines.append("    " + ", ".join(f"0x{b:02x}" for b in values[i:i + 16]) + ",")
        lines.append("};")
    (STATES / "hud.inc").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    build()
