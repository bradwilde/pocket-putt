"""Build cartridge tile pages for both pocket course books."""
from pathlib import Path
from PIL import Image, ImageDraw

from championship import HOLES as FRONT_NINE
from back_nine import HOLES as BACK_NINE

HOLES = [*FRONT_NINE, *BACK_NINE]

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


SMALL["'"] = "220000"
SMALL[","] = "000024"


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
        elif ch != " ":
            raise ValueError(f"Missing course-book glyph {ch!r} in {word!r}")
        x += pitch


BOOK_COLORS=[INK,TEAL,MINT,CREAM]
PAGE_COUNT = len(HOLES) + 1


def book_page(page, course=0):
    im=Image.new('L',(160,144),3)
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,159,17),fill=0)
    label(d,(7,5),('COURSE BOOK','MAGNOLIA NATIONAL','PELICAN BAY')[course if page else 0],3,small=False)
    counter = f'{page+1}/{PAGE_COUNT}'
    label(d,(155 - len(counter)*5,6),counter,2)
    d.rectangle((0,128,159,143),fill=0)
    label(d,(5,133),'< >  PAGE',2)
    label(d,(94,133),'A / B  CLOSE',3)
    if page==0:
        label(d,(8,25),'PUTTING CONTROLS',0,small=False)
        for y,key,instruction in [(40,'L R','AIM THE PUTTER'),(53,'A','HOLD FOR POWER'),
                (66,'','RELEASE TO PUTT'),(79,'UP','LOOK TOWARD THE CUP'),
                (92,'DOWN','READ THE FIRST BANK'),(105,'B','RETURN TO TEE')]:
            if key:
                d.rounded_rectangle((8,y-3,32,y+8),radius=2,fill=0)
                label(d,(20-len(key)*5//2,y),key,2)
            label(d,(40,y),instruction,0)
        label(d,(8,118),'SELECT OPENS THIS BOOK',1)
        return im
    if course:
        from magnolia import HOLES as magnolia_holes
        from pelican import HOLES as bay_holes
        hole = (magnolia_holes if course == 1 else bay_holes)[page-1]
        label(d,(6,23),f'{page:02}',0,small=False)
        d.line((20,21,20,31),fill=1)
        label(d,(24,23),hole.name,0,small=len(hole.name) > 16)
    else:
        hole = HOLES[page-1]
        label(d,(7,23),f'{page:02} / {hole.name}',0,small=False)
    label(d,(127,24),f'PAR {hole.par}',1)
    d.rectangle((6,37,82,118),fill=0)
    for x in range(10,82,9):
        for y in range(41,116,9):
            d.point((x,y),fill=1)
    outline = hole.left + hole.right[::-1]
    xs, ys = zip(*outline)
    mx, my = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
    sx = min(.58, 68/(max(xs)-min(xs)))
    sy = min(.69, 66/(max(ys)-min(ys)))

    def point(p):
        return round(44+(p[0]-mx)*sx), round(79+(p[1]-my)*sy)

    edge = [point(p) for p in outline]
    d.polygon(edge,fill=1,outline=2)
    d.polygon([point(p) for p in hole.apron],fill=2)
    features = im.copy()
    marks = ImageDraw.Draw(features)
    for kind, x, y, *dims in hole.obstacles:
        if kind in ('carriage','gate'):
            marks.rectangle([point((x,y)),point(dims)],fill=0,outline=3)
        elif kind in ('planter','diamond'):
            r = dims[0]
            if kind == 'diamond':
                corners = [(0,-r),(r,0),(0,r),(-r,0)]
            else:
                k = round(r * .45)
                corners = [(-k,-r),(k,-r),(r,-k),(r,k),(k,r),(-k,r),(-r,k),(-r,-k)]
            marks.polygon([point((x+dx,y+dy)) for dx,dy in corners],fill=0,outline=3)
        elif kind in ('inlet','outlet'):
            cx, cy = point((x,y))
            marks.ellipse((cx-2,cy-2,cx+2,cy+2),fill=2 if kind=='outlet' else 0,outline=2)
    surface = Image.new('1',im.size)
    ImageDraw.Draw(surface).polygon(edge,fill=1)
    im.paste(features,mask=surface)
    tx,ty=point(hole.tee)
    d.ellipse((tx-2,ty-2,tx+2,ty+2),fill=3)
    cx,cy=point(hole.cup)
    d.line((cx,cy-7,cx,cy),fill=0)
    d.line((cx-1,cy-7,cx-1,cy),fill=3)
    d.polygon([(cx+1,cy-7),(cx+6,cy-5),(cx+1,cy-4)],fill=3)
    label(d,(89,41),'CADDIE NOTE',1)
    d.line((89,51,152,51),fill=1)
    for j,line in enumerate(hole.notes):
        label(d,(89,58+9*j),line,0)
    for n in range(9):
        d.rectangle((89+n*7,115,93+n*7,117),fill=1 if n==(page-1)%9 else 2)
    return im


def encode_page(index, course=0):
    """Keep each page in the 128 background-only slots of each VRAM bank."""
    artwork = book_page(index, course)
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
    # All courses share one controls page.
    for index in range(1 + 3 * len(HOLES)):
        course = (index-1)//len(HOLES) if index else 0
        page = index - course * len(HOLES)
        data, count = encode_page(page, course)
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
