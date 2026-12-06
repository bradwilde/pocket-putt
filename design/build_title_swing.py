"""Build the swinging sign and rippling flag from the original title."""
import json
from pathlib import Path
import re

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/backgrounds/park-entrance.png"
DEST = ROOT / "plugins/putting/engine/src/states/title_swing.inc"
# The existing 8x8 cells have fixed palettes. Preserve wood, gold and dark
# outlines when an edge crosses a cell with a different ramp.
REMAP = {
    (0, 2): (0, 1, 2, 3), (0, 5): (1, 0, 1, 3),
    (2, 0): (0, 0, 2, 3), (2, 5): (1, 1, 1, 3),
    (5, 0): (1, 2, 3, 3), (5, 2): (1, 2, 3, 3),
}


def spans(y, offset):
    # The straps shear between the fixed pins on the crossbeam and their
    # brass loops on the board. All spans use inclusive pixel coordinates.
    if y < 31:
        pull = round(offset * (y - 25) / 7)
        left, right = (54, 57) if y < 29 else (53, 58)
        yield left, right, pull
        yield 160 - right, 160 - left, pull
        if y >= 27:
            left, right = ((68, 91), (65, 94), (64, 96), (62, 97))[y - 27]
            yield left, right, offset
    elif y < 40:
        left, right = ((53, 107), (48, 111), (48, 111), (48, 113),
                       (45, 116), (42, 119), (35, 124), (35, 124), (34, 125))[y - 31]
        yield left, right, offset
    elif y <= 70:
        left = 33 if y <= 45 else 35 if y == 70 else 34
        right = 159 - left
        if y in (64, 66):
            left = 33  # Two worn edges extend one pixel over the left post.
        yield left, right, offset
    else:
        left, right = ((35, 70), (39, 64), (41, 59))[y - 71]
        yield left, right, offset
        yield 159 - right, 159 - left, offset


def pose(pixels, palettes, offset):
    frame = pixels.copy()

    def copy_pixel(x, y, source_x):
        src = palettes[(y // 8) * 20 + source_x // 8]
        dst = palettes[(y // 8) * 20 + x // 8]
        ink = pixels.getpixel((source_x, y))
        if dst != src:
            ink = REMAP[src, dst][ink]
        frame.putpixel((x, y), ink)

    for y in range(26, 74):
        parts = list(spans(y, offset))
        # First uncover the sky/posts, then draw the board in front of them.
        for left, right, motion in parts:
            for x in range(left, left + motion):
                copy_pixel(x, y, left - 1)
            for x in range(right + motion + 1, right + 1):
                copy_pixel(x, y, right + 1)
        for left, right, motion in parts:
            for x in range(left, right + 1):
                copy_pixel(x + motion, y, x)
    return frame


def flag_poses(pixels):
    # Move the cloth in columns, letting the tip follow the inner fold.
    # Each run includes its dark outline. The pole and distant rail stay put.
    runs = ((112, 114, 84, 92), (114, 116, 85, 91), (116, 119, 86, 90), (119, 120, 87, 89))
    half_cycle = (
        (0, 0, 0), (1, 1, 0), (1, 1, 1),
        (1, 1, 2), (0, 1, 2), (0, 0, 1),
    )
    for direction in (-1, 1):
        for inner, middle, tip in half_cycle:
            frame = pixels.copy()
            # Lift the two extra shadow pixels with the lower hem.
            if direction < 0 and middle:
                frame.putpixel((114, 91), 2)
            if direction < 0 and tip:
                frame.putpixel((116, 90), 2)
            for (left, right, top, bottom), shift in zip(runs, (inner, middle, tip, tip)):
                if shift:
                    cloth = pixels.crop((left, top, right, bottom))
                    frame.paste(2, (left, top, right, bottom))
                    frame.paste(cloth, (left, top + direction * shift))
            # Keep a continuous outline where the fold steps by two pixels.
            for y in range(83, 93):
                for x in range(112, 120):
                    if frame.getpixel((x, y)) == 2 and frame.getpixel((x - 1, y)) == 1:
                        frame.putpixel((x, y), 3)
            yield frame


def tile_data(frame, bounds):
    x0, y0, x1, y1 = bounds
    for top in range(y0, y1, 8):
        for left in range(x0, x1, 8):
            for y in range(top, top + 8):
                for bit in range(2):
                    yield sum(((frame.getpixel((left + x, y)) >> bit) & 1) << (7 - x)
                              for x in range(8))


def tile_array(name, frames, bounds):
    poses = [list(tile_data(frame, bounds)) for frame in frames]
    lines = [f"static const uint8_t {name}[{len(poses)}][{len(poses[0])}] = {{"]
    for data in poses:
        lines.append("    {")
        for i in range(0, len(data), 16):
            lines.append("        " + ", ".join(map(str, data[i:i+16])) + ",")
        lines.append("    },")
    return lines + ["};"]


def main():
    image = Image.open(SOURCE).convert("RGB")
    shades = sorted((rgb for _, rgb in image.getcolors()), reverse=True)
    assert len(shades) == 4 and image.size == (160, 144)
    pixels = Image.new("L", image.size)
    pixels.putdata([shades.index(image.getpixel((x, y)))
                    for y in range(image.height) for x in range(image.width)])
    palettes = []
    attrs = json.loads(SOURCE.with_suffix(".png.gbsres").read_text())["tileColors"]
    for value, count in re.findall(r"([0-9a-f]{2})(!|[0-9a-f]+\+)", attrs):
        palettes.extend([int(value, 16)] * (1 if count == "!" else int(count[:-1], 16)))
    assert len(palettes) == 360
    lines = ["// Generated by design/build_title_swing.py."]
    signs = (pose(pixels, palettes, step) for step in range(-2, 3))
    lines += tile_array("sign_tiles", signs, (24, 24, 136, 80))
    lines += tile_array("flag_tiles", flag_poses(pixels), (112, 80, 120, 96))
    DEST.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
