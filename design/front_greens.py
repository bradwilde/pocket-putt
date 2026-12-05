"""Native-pixel pin greens used by the course paintings and the yardage book."""
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import build_mill_rails as rails


APRONS = (
    ((89, 52), (93, 48), (104, 44), (109, 40), (116, 39), (122, 41),
     (128, 37), (134, 33), (142, 33), (148, 36), (149, 42), (146, 47),
     (139, 49), (130, 49), (120, 47), (112, 48), (106, 52), (99, 56), (92, 56)),
    ((16, 46), (20, 39), (27, 35), (45, 34), (54, 36), (57, 41), (54, 46),
     (50, 49), (50, 54), (56, 59), (58, 64), (55, 69), (49, 70), (43, 67),
     (39, 60), (34, 56), (27, 54), (20, 54), (16, 51)),
    ((36, 46), (40, 39), (47, 35), (57, 34), (66, 37), (72, 36), (79, 33),
     (88, 33), (97, 36), (103, 41), (105, 46), (103, 51), (96, 55), (85, 55),
     (78, 53), (73, 53), (68, 57), (60, 61), (50, 61), (43, 59), (38, 54)),
    ((51, 48), (62, 37), (70, 37), (75, 33), (95, 33), (103, 39), (103, 42),
     (94, 50), (79, 50), (71, 56), (55, 56), (51, 53)),
    ((74, 109), (80, 110), (88, 115), (89, 119), (82, 126), (78, 131),
     (63, 132), (56, 130), (61, 126), (70, 124), (74, 120), (73, 116), (69, 113)),
)
CUPS = ((134, 44), (41, 42), (84, 47), (76, 46), (75, 123))
RAILS = (
    (rails.LEFT_EDGE, rails.RIGHT_EDGE),
    (rails.AQUEDUCT_LEFT, rails.AQUEDUCT_RIGHT),
    (rails.ORCHARD_LEFT, rails.ORCHARD_RIGHT),
    (rails.STATION_LEFT, rails.STATION_RIGHT),
    (rails.BANDSTAND_LEFT, rails.BANDSTAND_RIGHT),
)
MOWING_LINES = (
    (((93, 52), (98, 49), (104, 47)), ((138, 35), (143, 36), (146, 38))),
    (((18, 48), (21, 42), (25, 40)), ((44, 61), (47, 65), (52, 67))),
    (((39, 47), (43, 41), (48, 38), (53, 37)), ((86, 52), (94, 52), (98, 50))),
    (((55, 51), (61, 45), (66, 41)), ((89, 36), (94, 36), (98, 39))),
    (((75, 112), (79, 113), (84, 116)), ((62, 129), (71, 128))),
)


def paint_pin_green(master, hole, ramps):
    """Paint the collar, mowing strokes and pin on the editable course underlay."""
    left, right = RAILS[hole]
    paint_apron(master, APRONS[hole], left + right[::-1], MOWING_LINES[hole],
                CUPS[hole], (11, 8, 12, 9, 11)[hole], 6 if hole == 1 else 9, ramps)


def paint_apron(master, outline, perimeter, strokes, cup, flag_height, tip, ramps):
    fairway = [tuple(bytes.fromhex(color)) for color in ramps[2]]
    pin = [tuple(bytes.fromhex(color)) for color in ramps[3]]
    core = Image.new("L", master.size)
    ImageDraw.Draw(core).polygon(outline, fill=255)
    margin = core.filter(ImageFilter.MaxFilter(5))
    fringe = core.filter(ImageFilter.MaxFilter(3))
    shadow = Image.new("L", master.size)
    shadow.paste(margin, (0, 1))

    playable = Image.new("L", master.size)
    ImageDraw.Draw(playable).polygon(perimeter, fill=255)
    # The outer rail keeps its two-pixel contact shadow beside the grass.
    inside = playable.filter(ImageFilter.MinFilter(5))
    for layer, color in zip((shadow, margin, fringe, core), reversed(fairway)):
        master.paste(color, (0, 0, *master.size), ImageChops.darker(layer, inside))

    draw = ImageDraw.Draw(master)
    for stroke in strokes:
        draw.line(stroke, fill=fairway[1])
    x, y = cup
    top = y - flag_height
    draw.line((x + 2, y, x + 7, y - 1), fill=fairway[1])
    draw.ellipse((x - 3, y - 2, x + 2, y + 1), fill=pin[3])
    draw.line((x - 2, y + 1, x, y + 1), fill=pin[0])
    draw.line((x, top, x, y - 1), fill=pin[3])
    draw.line((x - 1, top, x - 1, y - 2), fill=pin[0])
    draw.polygon(((x, top), (x + 4, top), (x + 5, top + 1), (x + tip, top + 1),
                  (x + tip - 3, top + 4), (x + 2, top + 4), (x, top + 5)), fill=pin[1])
    draw.line((x + 1, top, x + 4, top), fill=pin[0])
    draw.point((x + tip - 2, top + 1), fill=pin[0])
    draw.point((x + 3, top + 2), fill=pin[0])
