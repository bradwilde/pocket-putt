"""Convert the editable indexed artwork into the results screen's GBC tiles."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "plugins/putting/engine/src/states/park_art.inc"
ART = Image.open(ROOT / "design/park-records.png")
assert ART.mode == "P" and ART.size == (160, 448)


def tile_at(x, y):
    return ART.crop((x * 8, y * 8, x * 8 + 8, y * 8 + 8)).tobytes()


def bitplane(pixels, bit):
    return sum(((value >> bit) & 1) << (7 - x) for x, value in enumerate(pixels))


def array(name, values, kind="uint8_t"):
    groups = [", ".join(map(str, values[i:i+16])) for i in range(0, len(values), 16)]
    return f"static const {kind} {name}[] = {{\n    " + ",\n    ".join(groups) + "\n};\n"


def main():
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
    assert 256 < len(tiles) <= 320, "Bank one reserves tiles 64 onwards for live lettering"
    rgb = ART.getpalette()
    palette = [sum(round(rgb[i+c]*31/255) << (5*c) for c in range(3)) for i in range(0, 96, 3)]
    glyphs = []
    for i in range(39):
        pixels = tile_at(i % 20, 54 + i // 20)
        glyphs.extend(bitplane(pixels[r:r+8], 0) for r in range(0, 64, 8))
    DEST.write_text("// Generated from design/park-records.png by design/build_park_records.py.\n" +
                    array("park_palette", palette, "uint16_t") +
                    array("park_tiles", [b for tile in tiles for b in tile]) +
                    array("park_map", tilemap) + array("park_attributes", attributes) +
                    array("park_glyphs", glyphs))


if __name__ == "__main__":
    main()
