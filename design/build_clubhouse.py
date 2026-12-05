"""Build cartridge tile pages for the front-nine pocket course book."""
from pathlib import Path
from PIL import Image, ImageDraw

from back_four import BOOK_HOLES, LAYOUTS, book_obstacles
from front_greens import APRONS
from build_mill_rails import (
    LEFT_EDGE, RIGHT_EDGE, AQUEDUCT_LEFT, AQUEDUCT_RIGHT, ORCHARD_LEFT,
    ORCHARD_RIGHT, STATION_LEFT, STATION_RIGHT, BANDSTAND_LEFT, BANDSTAND_RIGHT,
)

ROOT = Path(__file__).resolve().parents[1]
STATES = ROOT / "plugins/putting/engine/src/states"
INK, TEAL, MINT, CREAM = "#0D302F", "#367664", "#C6EF82", "#FFF3D5"
# Compact square-sided lettering for headings and numerals.
FONT = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-./<>:",
    ("0e1b1b1f1b1b1b 1e1b1b1e1b1b1e 0f18181818180f 1e1b1b1b1b1b1e "
     "1f18181e18181f 1f18181e181818 0f18181b1b1b0f 1b1b1b1f1b1b1b "
     "0e04040404040e 07030303031b0e 1b1b1e1c1e1b1b 1818181818181f "
     "111b1f1f1b1b1b 11191d1f171311 0e1b1b1b1b1b0e 1e1b1b1e181818 "
     "0e1b1b1b1f0e03 1e1b1b1e1c1e1b 0f18180e03031e 1f040404040404 "
     "1b1b1b1b1b1b0e 1b1b1b1b0e0e04 111111151f1b11 1b1b0e040e1b1b "
     "11111b0e040404 1f03060c18181f 0e1b1b1b1b1b0e 040c040404040e "
     "0e1b03060c181f 1e03030e03031e 03070f1b1f0303 1f18181e03031e "
     "0e18181e1b1b0e 1f030306060c0c 0e1b1b0e1b1b0e 0e1b1b0f03030e "
     "0000041f040000 0000001f000000 00000000000606 01020304081010 "
     "02040810080402 08040201020408 00060000000600").split()))
# Thin four-pixel book lettering keeps long controls and hole notes comfortably readable.
SMALL = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/-<>+.",
    ("699f99 e9e99e 788887 e9999e f8e88f f8e888 788b97 99f999 "
     "722227 111196 9acaa9 88888f 9ff999 9ddbb9 699996 e99e88 "
     "6999b7 e99ea9 78611e f22222 999996 999962 999ff9 996699 "
     "996222 f1248f 699996 262227 69124f e1611e 359f11 f8e11e "
     "688e96 f11244 696996 699716 112488 000f00 124421 842248 002720 "
     "000002").split()))


def label(d, xy, word, color, small=True, space=None):
    glyphs, bits, height = (SMALL,4,6) if small else (FONT,5,7)
    x,y = xy
    pitch = space or bits+1
    for ch in word:
        if ch in glyphs:
            val = glyphs[ch]
            rows = [int(a,16) for a in val] if small else list(bytes.fromhex(val))
            for iy, row in enumerate(rows):
                for ix in range(bits):
                    if row & (1 << (bits - ix - 1)):
                        d.point((x+ix,y+iy), fill=color)
        x += pitch


BOOK_COLORS=[INK,TEAL,MINT,CREAM]
HOLES=[
    ('MILLPOND',2,LEFT_EDGE,RIGHT_EDGE,(69,129),(134,44),['BANK OFF','THE FAR RAIL','TO REACH','THE PIN.']),
    ('AQUEDUCT',3,AQUEDUCT_LEFT,AQUEDUCT_RIGHT,(93,126),(41,42),['READ BOTH','ELBOWS. THE','INSIDE RAIL','SETS UP THE','SECOND BANK.']),
    ('ORCHARD',2,ORCHARD_LEFT,ORCHARD_RIGHT,(49,119),(84,47),['THE PLANTER','HAS EIGHT','FACES. USE','THE RIM OR','GO WIDE.']),
    ('STATION',2,STATION_LEFT,STATION_RIGHT,(93,119),(76,46),['LINE UP','BOTH DOORS','BEFORE THE','BALL MEETS','THE TRAIN.']),
    ('BANDSTAND',3,BANDSTAND_LEFT,BANDSTAND_RIGHT,(64,36),(75,123),['THREE BENDS.','PLAY EACH','ELBOW SHORT','OR TAKE THE','TRIPLE BANK.']),
] + BOOK_HOLES


PAGE_COUNT = len(HOLES) + 1


def book_page(page):
    im=Image.new('L',(160,144),3)
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,159,17),fill=0)
    label(d,(7,5),'COURSE BOOK',3,small=False)
    counter = f'{page+1}/{PAGE_COUNT}'
    label(d,(155 - len(counter)*5,6),counter,2)
    d.rectangle((0,128,159,143),fill=0)
    label(d,(5,133),'< >  PAGE',2)
    label(d,(94,133),'A / B  CLOSE',3)
    if page==0:
        label(d,(8,25),'PUTTING CONTROLS',0,small=False)
        for y,key,instruction in [(42,'L R','AIM THE PUTTER'),(57,'A','HOLD FOR POWER'),
                (72,'','RELEASE TO PUTT'),(87,'UP','HOLD TO READ BANK'),
                (102,'B','RETURN TO TEE')]:
            if key:
                d.rounded_rectangle((8,y-3,32,y+8),radius=2,fill=0)
                label(d,(20-len(key)*5//2,y),key,2)
            label(d,(40,y),instruction,0)
        label(d,(8,118),'SELECT OPENS THIS BOOK',1)
        return im
    name,par,left,right,tee,cup,notes=HOLES[page-1]
    label(d,(7,23),f'0{page} / {name}',0,small=False)
    label(d,(127,24),f'PAR {par}',1)
    d.rectangle((6,37,82,118),fill=0)
    for x in range(10,82,9):
        for y in range(41,116,9):
            d.point((x,y),fill=1)
    xs=[p[0] for p in left+right]
    mx=(min(xs)+max(xs))/2
    def point(p):
        return (round(44+(p[0]-mx)*.49),round(42+(p[1]-24)*.62))
    outline=list(map(point,left+right[::-1]))
    d.polygon(outline,fill=1,outline=2)
    apron = APRONS[page-1] if page <= len(APRONS) else LAYOUTS[page-6].apron
    d.polygon([point(p) for p in apron], fill=2)
    if page >= 6:
        book_obstacles(d, page, point)
    if page==3:
        d.polygon([point(p) for p in [(60,67),(74,67),(82,75),(82,89),(74,97),(60,97),(52,89),(52,75)]],fill=0,outline=3)
    if page==4:
        for a,b in [(36,87),(109,138)]:
            d.rectangle([point((a,73)),point((b,85))],fill=0,outline=3)
    tx,ty=point(tee)
    d.ellipse((tx-2,ty-2,tx+2,ty+2),fill=3)
    cx,cy=point(cup)
    d.line((cx,cy-7,cx,cy),fill=0)
    d.line((cx-1,cy-7,cx-1,cy),fill=3)
    d.polygon([(cx+1,cy-7),(cx+6,cy-5),(cx+1,cy-4)],fill=3)
    label(d,(89,41),'CADDIE NOTE',1)
    d.line((89,51,152,51),fill=1)
    for j,line in enumerate(notes):
        label(d,(89,58+9*j),line,0)
    for n in range(len(HOLES)):
        d.rectangle((89+n*7,115,93+n*7,117),fill=1 if n==page-1 else 2)
    return im


def encode_page(index):
    """Keep each page in the 128 background-only slots of each VRAM bank."""
    artwork = book_page(index)
    tile_ids = {}
    tilemap = []
    for y in range(0, 144, 8):
        for x in range(0, 160, 8):
            pixels = artwork.crop((x, y, x + 8, y + 8)).tobytes()
            pattern = bytes(
                sum(((pixels[row * 8 + col] >> plane) & 1) << (7 - col) for col in range(8))
                for row in range(8) for plane in (0, 1)
            )
            tilemap.append(tile_ids.setdefault(pattern, len(tile_ids)))
    if len(tile_ids) > 256:
        raise ValueError(f"Page {index} needs {len(tile_ids)} background tiles")
    patterns = b"".join(tile_ids)
    attributes = bytes(8 if n >= 128 else 0 for n in tilemap)
    return patterns + bytes(n & 127 for n in tilemap) + attributes, len(tile_ids)


def encode_book():
    # Store complete pages in switchable ROM banks. Page turns transfer tiles
    # directly from ROM to VRAM and leave the ball, HUD and sprite memory alone.
    banks = [bytearray()]
    pages = []
    for index in range(PAGE_COUNT):
        data, count = encode_page(index)
        if len(banks[-1]) + len(data) > 16 * 1024:
            banks.append(bytearray())
        pages.append((len(banks) - 1, len(banks[-1]), count))
        banks[-1].extend(data)

    declarations = []
    for index, data in enumerate(banks):
        name = f"book_bank_{index}"
        declarations.extend((f"BANKREF_EXTERN({name})", f"extern const uint8_t {name}[];"))
        rows = [", ".join(map(str, data[i:i+20])) for i in range(0, len(data), 20)]
        source = ("// Generated by design/build_clubhouse.py.\n#pragma bank 255\n"
                  f"#include <gb/gb.h>\nBANKREF({name})\nconst uint8_t {name}[] = {{\n    "
                  + ",\n    ".join(rows) + "\n};\n")
        (STATES / f"clubhouse_{name}.c").write_text(source)

    palette = [
        sum(round(c * 31 / 255) << (5 * channel)
            for channel, c in enumerate(bytes.fromhex(color[1:])))
        for color in BOOK_COLORS
    ]
    records = [f"    {{book_bank_{bank} + {offset}, BANK(book_bank_{bank}), {count}}},"
               for bank, offset, count in pages]
    (STATES / "clubhouse_pages.inc").write_text(
        "// Generated by design/build_clubhouse.py.\n" + "\n".join(declarations)
        + "\nstatic const book_page_t book_pages[] = {\n" + "\n".join(records)
        + "\n};\nstatic const uint16_t book_palette[] = {" + ", ".join(map(str, palette)) + "};\n"
    )
    print(f"{len(pages)} book pages across {len(banks)} ROM banks. "
          f"Tile counts: {[count for _, _, count in pages]}")


if __name__ == "__main__":
    encode_book()
