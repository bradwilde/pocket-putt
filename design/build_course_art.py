"""Encode five editable 160 x 144 RGB paintings as native, four-color-per-tile course art."""
import json
import uuid
from itertools import groupby
from pathlib import Path

import numpy as np
from PIL import Image

from build_hud import paint_hole_id
from front_greens import paint_pin_green

ROOT = Path(__file__).resolve().parents[1]
DMG = np.array([[224, 248, 207], [134, 192, 108], [48, 104, 80], [7, 24, 33]], np.uint8)
COURSES = [
    ("sideboard", "start", "Mill", ["mill_1", "mill_2", "mill_3", "mill_4", "mill_5", "mill_6"], [
        "E7B977 AC714F 469C73 593F42", "A9D88E 60B588 469C73 31845F", "FFE7B5 EE845D A9D88E 255448",
        "F4DA8B 85B570 498664 23584F", "FFECC4 DA9563 AB5947 563F42", "A0DDD0 62BAB0 348D9A 29566B"]),
    ("switchback", "switchback", "Aqueduct", ["aqueduct_3","aqueduct_green","aqueduct_6","aqueduct_5","aqueduct_1","aqueduct_4"], [
        "E5C697 AB8268 499879 514651", "A2D9A0 68B59A 499879 317D68", "FFF1CA E9866C A2D9A0 224F54",
        "BCD18B 78A37F 48796F 2D5863", "E5CBA4 B2AC91 7F8F8B 4A6472", "B9EBDC 7AD3CD 3E9BB0 37637E"]),
    ("orchard","orchard","Orchard",["park_1","park_2","park_3","park_4","park_5","park_6"], [
        "EBC188 B77C52 75A056 624B3C", "C7D885 93B666 75A056 5D864C", "FFF0C3 D96953 C7D885 354F3E",
        "E1D575 A1B05B 678747 3F6546", "FFDB9A C89852 947646 624F40", "FFD494 D9664F 849D59 435A42"]),
    ("station","station","Railway",["station_rail","station_green","station_cup","station_trees","station_scenery","station_masonry","station_train"],[
        "EDC5A0 A87D67 4C9B8A 514656", "9FD6B4 6CB5A2 4C9B8A 378071", "FFEBBD E88066 9FD6B4 294E55",
        "C6D290 83A58B 567E7A 345865", "F3D1A1 C3A079 8A8477 4E5962", "E7D1A7 A87366 648D82 384E5C",
        "FFE0A6 CA785D 4C9B8A 374756"]),
    ("bandstand","bandstand","Bandstand",["bandstand_rail","bandstand_green","bandstand_cup","bandstand_trees","bandstand_scenery","bandstand_pavilion"],[
        "E9BD8F B28072 688F78 69495F", "B2CB92 85A98B 688F78 52765F", "FFECB9 F7957B B2CB92 3B4B57",
        "B4B68F 869888 606F80 414F69", "EDC68E BF9580 8C7E81 605D70", "FFDBA0 CA8B7B 8C6877 514F69"]),
]
HUD = ["FFEDB5", "F2C341", "376E39", "08464A"]
MATERIAL = ("Timber", "Fairway", "Pin", "Canopy", "Scenery", "Landmark", "Carriage")


def write_json(path, value):
    content = json.dumps(value, indent=2) + "\n"
    if not path.exists() or path.read_text() != content:
        path.write_text(content)


def encode(image, ramps, *, full_scene_palette=False, pin_location=None):
    pixels = np.array(image.convert("RGB"), dtype=np.int32)
    if image.width != 160 or image.height % 8:
        raise ValueError(f"Expected a 160-pixel-wide, tile-aligned master, found {image.size}")
    rgb = np.array([[tuple(bytes.fromhex(color)) for color in ramp] for ramp in ramps],
                   dtype=np.int32)
    indices = np.empty((image.height, image.width), np.uint8)
    attributes = []
    for y in range(0, image.height, 8):
        for x in range(0, 160, 8):
            tile = pixels[y:y + 8, x:x + 8]
            diff = tile[None, :, :, None, :] - rgb[:, None, None, :, :]
            errors = (diff ** 2 * [3, 5, 2]).sum(axis=-1)
            cost = errors.min(axis=-1).sum(axis=(1, 2))
            # Slot zero drives the live score display. The station's train
            # palette is available only on its carriage and locomotive.
            if len(ramps) == 8 and not full_scene_palette and not (32 <= x <= 136 and 64 <= y <= 88):
                cost[7] = np.iinfo(np.int64).max
            palette = 0 if y < 16 else int(cost.argmin())
            # A tiny flag can lose its enamel red to the surrounding green.
            # Preserve the pin palette on tiles carrying the flag at its cup.
            if pin_location is not None:
                cx, cy = pin_location
                if x-8 < cx < x+9 and y < cy <= y+18 and np.any(np.all(tile == rgb[3,1], axis=2)):
                    palette = 3
            indices[y:y + 8, x:x + 8] = errors[palette].argmin(axis=-1)
            attributes.append(palette)
    runs = []
    for palette, run in groupby(attributes):
        length = len(list(run))
        runs.append(f"{palette:02x}" + ("!" if length == 1 else f"{length:x}+"))
    return Image.fromarray(DMG[indices]), "".join(runs)


def check_tile_budget(image):
    pixels = np.asarray(image)
    patterns = set()
    for top in range(0, image.height, 8):
        for left in range(0, 160, 8):
            tile = pixels[top:top + 8, left:left + 8]
            patterns.add(min(tile[::v, ::h].tobytes() for v in (-1, 1) for h in (-1, 1)))
    # The 4.3.2 compiler puts the first 128 patterns in each bank below tile
    # 128. It packs all remaining patterns backwards from 191, alternating
    # banks. The live HUD uses bank 1 IDs 128 through 151 inclusive.
    high_bank_one_tiles = max(len(patterns) - 256, 0) // 2
    if 192 - high_bank_one_tiles <= 151:
        raise ValueError(f"{len(patterns)} unique course tiles overlap the live HUD")
    return len(patterns)


def main():
    for number, (asset, scene, label, filenames, colors) in enumerate(COURSES):
        ramps = [HUD] + [ramp.split() for ramp in colors]
        master = Image.open(ROOT / "design/course-art" / f"{asset}.png").convert("RGB")
        paint_pin_green(master, number, ramps)
        native, attributes = encode(master, ramps)
        paint_hole_id(native, number)
        tile_count = check_tile_budget(native)
        scene_path = ROOT / "project/scenes" / scene / "scene.gbsres"
        settings = json.loads(scene_path.read_text())
        for slot, filename in enumerate(filenames, 1):
            path = ROOT / "project/palettes" / (filename + ".gbsres")
            if path.exists():
                palette = json.loads(path.read_text())
            else:
                palette_id = uuid.uuid5(uuid.NAMESPACE_URL, f"crazy-shot/clubhouse/{filename}")
                palette = {"_resourceType": "palette", "id": str(palette_id)}
            palette.update(name=f"{label} / {MATERIAL[slot - 1]}", colors=ramps[slot])
            write_json(path, palette)
            settings["paletteIds"][slot] = palette["id"]
        write_json(scene_path, settings)
        target = ROOT / "assets/backgrounds" / f"{asset}.png"
        if not target.exists() or Image.open(target).convert("RGB").tobytes() != native.tobytes():
            native.save(target, optimize=True)
        sidecar = target.with_suffix(".png.gbsres")
        resource = json.loads(sidecar.read_text())
        resource["tileColors"] = attributes
        write_json(sidecar, resource)
        print(f"{label}: {tile_count} unique background tiles including the HUD plaque")


if __name__ == "__main__":
    main()
