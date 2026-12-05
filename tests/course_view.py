"""Compare the visible terrain in native VRAM to the authored pixels and palettes."""
import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
GREYS = ((224,248,207), (134,192,108), (48,104,80), (7,24,33))


@lru_cache(maxsize=18)
def course_art(slug):
    path = ROOT / 'assets/backgrounds' / (slug + '.png')
    with Image.open(path) as image:
        rgb = np.asarray(image.convert('RGB'))
    matches = np.stack([np.all(rgb == color, axis=-1) for color in GREYS])
    assert np.all(matches.any(axis=0)), slug
    encoded = json.loads(path.with_suffix('.png.gbsres').read_text())['tileColors']
    attrs = []
    for value, count in re.findall(r'([0-9a-f]{2})(!|[0-9a-f]+\+)', encoded):
        attrs.extend([int(value,16)] * (1 if count == '!' else int(count[:-1],16)))
    return matches.argmax(axis=0), np.array(attrs).reshape(rgb.shape[0]//8,20)


def check_view(game, slug):
    expected, attrs = course_art(slug)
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
            assert np.array_equal(pixels, expected[y*8:y*8+8,x*8:x*8+8]), (slug,'pixels',x,y)
