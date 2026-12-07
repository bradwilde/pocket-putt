"""Compare the visible terrain in native VRAM to the authored pixels and palettes."""
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'design'))
from build_living_course import animate, holes

CUPS = {slug: (x, y) for slug, x, y in holes()}
GREYS = ((224,248,207), (134,192,108), (48,104,80), (7,24,33))


@lru_cache(maxsize=54)
def course_art(slug, night=False):
    path = ROOT / 'assets/backgrounds' / (slug + '.png')
    with Image.open(path) as image:
        rgb = np.asarray(image.convert('RGB'))
    matches = np.stack([np.all(rgb == color, axis=-1) for color in GREYS])
    assert np.all(matches.any(axis=0)), slug
    encoded = json.loads(path.with_suffix('.png.gbsres').read_text())['tileColors']
    attrs = []
    for value, count in re.findall(r'([0-9a-f]{2})(!|[0-9a-f]+\+)', encoded):
        attrs.extend([int(value,16)] * (1 if count == '!' else int(count[:-1],16)))
    # Keep the source PNG as the pre-animation reference. Derive the allowed
    # animation poses independently of the generated C banks being tested.
    source = matches.argmax(axis=0).astype(np.uint8)
    frames, _, _, _ = animate(slug, *CUPS[slug], night=night)
    poses = np.stack([source, *[np.asarray(frame) for frame in frames]])
    varying = (poses != source).any(axis=0)
    x, y = CUPS[slug]
    assert len({pose[y-14:y-4,x:x+10].tobytes() for pose in poses[1:]}) == 8, (slug, "flag")
    assert not varying[:16].any() and not varying[y-3:y+2,x-3:x+3].any(), (slug, "HUD/cup")
    return poses, np.array(attrs).reshape(rgb.shape[0]//8,20), varying


def static_view(game, slug):
    """Compare every fixed pixel, including HUD and all the visible aim dots.

    Scenery can advance between choosing an action and returning from it. Only
    varying pixels from the authored animation poses are normalized. VRAM is
    still checked underneath those pixels, and the ball must not move at all.
    """
    check_view(game, slug)
    _, _, varying = course_art(slug)
    offset = game.memory[0xff42]
    image = np.array(game.screen.image)
    image[16:][varying[offset+16:offset+144]] = 0
    ball = game.get_sprite(0)
    return offset, ball.on_screen, ball.x, ball.y, image.tobytes()


def check_view(game, slug, night=False):
    poses, attrs, _ = course_art(slug, night)
    offset = game.memory[0xff42]
    # Skip the two fixed HUD rows. Partial terrain rows at each viewport edge
    # can be mid-transfer, so test the complete rows currently on screen.
    start = (offset + 16 + 7)//8
    stop = (offset + 144)//8
    banks = []
    selected = game.memory[0xff4f] & 1
    for bank in (0,1):
        game.memory[0xff4f] = bank
        banks.append(np.array(game.memory[0x8000:0xa000],dtype=np.uint8))
    game.memory[0xff4f] = selected
    for y in range(start, stop):
        for x in range(20):
            index = 0x1800 + (y % 32)*32 + x
            tid, attr = (int(bank[index]) for bank in banks)
            assert attr & 7 == attrs[y,x], (slug,'palette',x,y,attr,attrs[y,x])
            bank = (attr >> 3) & 1
            assert not (bank == 1 and 128 <= tid < 152), (slug,'terrain uses HUD tiles',x,y)
            address = 0x1000 + (tid if tid < 128 else tid-256)*16
            bits = np.unpackbits(banks[bank][address:address+16].reshape(8,2,1),axis=2)
            pixels = bits[:,0] + 2*bits[:,1]
            if attr & 64:
                pixels = pixels[::-1]
            if attr & 32:
                pixels = pixels[:,::-1]
            # Flags and water can be in different batches of a single upload.
            # A complete 8x8 pattern must match one authored pose exactly.
            allowed = poses[:,y*8:y*8+8,x*8:x*8+8]
            assert (allowed == pixels).all(axis=(1,2)).any(), (slug,'pixels',x,y)
