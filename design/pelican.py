"""Pelican Bay. Cross-sections run from the top of the map to the bottom.
The splits, breakwaters and jetties are raised, bankable islands.
"""
from dataclasses import replace

from championship import ENGINE, write_rail_bank
from magnolia import green

SHORT_NAMES = (
    'LIGHT', 'TWIN BUOY', 'PALM KEY', 'PIER', 'CONCH', 'CATAMARAN',
    'CRAB WALK', 'MANGROVES', 'MARINA', 'SURF', 'CORAL CUT', 'FORT',
    'SAND DLR', 'WRECK', 'SEA ARCH', 'MARSH', 'GULL PT', 'BAY CLUB',
)


def bay(number, name, par, height, tee, cup, angle, sections, apron, islands, notes):
    lines = notes.split('|')
    assert len(lines) <= 5 and all(len(line) <= 12 for line in lines), name
    hole = green(number, name, par, height, tee, cup, angle, sections, apron, islands, lines)
    return replace(hole, slug=f'pelican{number:02}')


HOLES = [
    # Sunrise. A wide open left lane curls towards the point.
    bay(1,'FIRST LIGHT',3,184,(40,160),(100,42),139,
        [(24,80,115),(35,65,131),(51,56,133),(69,31,122),(86,18,103),
         (104,15,85),(125,22,73),(148,19,65),(164,23,62),(174,30,53)],
        [(-32,0),(-17,-12),(9,-13),(24,-5),(25,6),(9,13),(-13,9),(-29,12)],
        [('diamond',79,85,10)],
        'AIM LEFT OF|THE MARKER.|BANK RIGHT|TOWARD THE|LIGHT.'),
    # Staggered channel markers leave a diagonal slot.
    bay(2,'TWIN BUOYS',4,224,(114,39),(51,193),51,
        [(24,96,131),(39,84,145),(62,81,145),(85,49,137),(104,28,124),
         (127,23,113),(148,31,98),(165,23,79),(186,15,86),(203,22,81),(214,38,65)],
        [(-27,-1),(-21,-11),(-5,-15),(14,-9),(26,-6),(28,6),(10,14),(-16,13)],
        [('gate',0,91,83,101),('gate',68,133,159,143)],
        'PASS RIGHT|OF BUOY ONE.|BANK LEFT|TO CLEAR THE|SECOND.'),
    # Two routes around a central key meet at a sheltered inlet.
    bay(3,'PALM KEY',4,232,(77,210),(44,43),129,
        [(24,29,61),(37,16,77),(58,19,86),(75,37,98),(93,26,127),
         (115,19,144),(135,22,141),(156,44,124),(175,51,107),(198,56,99),(222,63,91)],
        [(-20,-7),(-6,-13),(10,-10),(25,-5),(29,8),(12,15),(-6,10),(-17,12)],
        [('planter',81,124,16)],
        'TWO LANES|FLANK PALM|KEY. LEFT|LEADS TO THE|FLAG.'),
    # A long double dogleg with a tight pier head.
    bay(4,'FISHERMANS PIER',5,248,(34,224),(117,43),143,
        [(24,101,130),(38,87,145),(58,85,141),(79,57,125),(99,23,100),
         (112,16,78),(125,29,100),(147,62,138),(163,52,132),
         (182,29,100),(200,16,66),(224,15,55),(238,23,47)],
        [(-23,-4),(-11,-12),(8,-10),(21,-4),(16,9),(-1,14),(-26,11)],
        [('gate',0,178,60,186),('gate',99,151,159,158),('gate',0,108,53,115)],
        'BANK RIGHT|PAST PIER 1.|CUT LEFT OF|PIER 2, THEN|BACK RIGHT.'),
    bay(5,'CONCH COVE',3,184,(119,40),(88,148),61,
        [(24,104,132),(39,85,145),(56,59,141),(78,32,107),(97,20,88),
         (117,24,95),(130,40,119),(146,54,131),(163,60,123),(174,73,104)],
        [(-26,-4),(-11,-13),(12,-10),(29,-13),(34,0),(17,14),(-9,16),(-22,9)],
        [('planter',61,101,15)],
        'HUG THE LEFT|CURVE. BANK|AROUND THE|CONCH AND|BACK RIGHT.'),
    # Parallel hulls give an attacking line through the middle.
    bay(6,'CATAMARAN',4,224,(87,200),(110,42),131,
        [(24,93,127),(39,78,144),(57,62,142),(79,33,127),(98,19,136),
         (135,19,136),(153,34,129),(172,57,113),(197,63,109),(214,74,99)],
        [(-25,-2),(-10,-12),(10,-13),(25,-4),(23,10),(3,12),(-17,17),(-30,10)],
        [('gate',47,89,58,142),('gate',97,89,108,142)],
        'THREAD THE|TWIN HULLS.|TURN RIGHT|ONCE CLEAR|OF THE BOW.'),
    bay(7,'CRAB WALK',4,232,(118,209),(38,43),124,
        [(24,24,52),(40,13,67),(55,16,87),(77,43,117),(92,50,123),
         (111,26,101),(126,17,85),(143,37,98),(170,78,142),(190,93,146),(222,100,136)],
        [(-18,-5),(-7,-13),(14,-10),(23,1),(21,13),(4,9),(-11,12)],
        [('gate',0,81,72,93),('gate',96,81,159,93),('diamond',55,125,9)],
        'SLIDE LEFT|AT THE TURN.|AIM BETWEEN|THE CLAWS|THEN LEFT.'),
    bay(8,'MANGROVES',5,248,(40,39),(106,216),36,
        [(24,24,56),(41,16,66),(64,29,90),(84,53,123),(104,71,145),
         (121,52,136),(142,22,105),(158,15,81),(174,30,90),(196,62,121),
         (213,74,144),(227,78,138),(238,88,123)],
        [(-25,1),(-18,-14),(0,-10),(19,-10),(29,0),(22,12),(-3,15),(-22,10)],
        [('gate',0,100,96,109),('gate',79,142,159,151),('planter',49,164,9)],
        'PASS RIGHT|THEN LEFT.|WATCH THE|LAST ROOT ON|THE INSIDE.'),
    bay(9,'MARINA',4,240,(56,215),(104,44),137,
        [(24,84,124),(38,69,143),(61,71,146),(85,50,135),(104,40,120),
         (125,18,120),(158,18,130),(176,25,113),(196,33,80),(218,33,75),(230,42,66)],
        [(-27,-6),(-9,-14),(12,-14),(30,-5),(26,12),(9,15),(-9,10),(-25,13)],
        [('gate',47,118,56,163),('gate',89,95,98,149),('diamond',76,74,8)],
        'SLIP BETWEEN|THE DOCKS.|TURN RIGHT|BEYOND THE|LONG PIER.'),
    bay(10,'SURF BREAK',4,224,(115,201),(51,44),128,
        [(24,36,65),(39,19,82),(58,16,91),(80,34,117),(100,53,145),
         (116,35,135),(137,17,105),(149,27,111),(171,64,141),(190,88,145),(214,98,136)],
        [(-26,-6),(-11,-14),(8,-11),(22,-6),(28,9),(4,17),(-21,11)],
        [('gate',60,109,113,118),('diamond',60,148,9)],
        'TWO WAYS|AROUND THE|BREAKWATER.|LEFT IS THE|SHORT CUT.'),
    bay(11,'CORAL CUT',3,192,(32,39),(124,161),32,
        [(24,18,49),(41,13,61),(62,20,84),(81,37,121),(102,63,136),
         (123,85,143),(146,96,146),(163,93,149),(182,104,139)],
        [(-23,-5),(-12,-15),(6,-14),(16,-6),(17,8),(1,15),(-17,10)],
        [('diamond',91,95,16)],
        'CHOOSE A|SIDE OF THE|REEF. LEFT|GIVES A|SOFT BANK.'),
    # Bastions cut off the long diagonal into the fort.
    bay(12,'FORT PELICAN',5,248,(117,224),(39,43),126,
        [(24,22,55),(41,14,69),(59,18,94),(84,54,134),(103,67,145),
         (119,45,131),(143,15,96),(163,15,83),(177,33,106),(197,68,141),
         (218,91,145),(238,98,136)],
        [(-17,-6),(-3,-13),(10,-12),(21,0),(29,10),(12,14),(-14,10)],
        [('gate',0,150,40,162),('gate',64,150,159,162),('gate',0,95,95,106),('gate',120,95,159,106)],
        'ENTER BY THE|LEFT GATE.|CROSS RIGHT|TO CLEAR THE|SECOND WALL.'),
    bay(13,'SAND DOLLAR',4,232,(80,40),(76,201),51,
        [(24,65,96),(42,56,104),(65,50,110),(89,23,137),(111,14,146),
         (130,15,145),(153,31,129),(175,53,107),(193,43,114),(211,45,106),(222,58,93)],
        [(-26,-4),(-11,-14),(10,-11),(29,-4),(20,10),(3,15),(-21,12)],
        [('diamond',80,90,10),('planter',51,124,11),('planter',109,124,11),('diamond',80,156,10)],
        'SPLIT THE|TWO SIDES|OR SKIRT|THE OUTER|SAND RIM.'),
    bay(14,'THE WRECK',4,240,(38,217),(119,43),146,
        [(24,102,135),(40,88,146),(64,77,138),(88,58,127),(107,33,140),
         (129,20,137),(151,21,120),(172,14,91),(192,15,71),(213,16,61),(230,23,53)],
        [(-23,-4),(-11,-12),(11,-13),(20,-4),(14,9),(-4,15),(-26,9)],
        [('gate',40,130,111,141),('diamond',111,108,9)],
        'STAY LEFT OF|THE WRECK.|ANGLE RIGHT|ONCE PAST|THE STERN.'),
    bay(15,'SEA ARCH',3,184,(94,161),(56,43),130,
        [(24,39,73),(42,24,89),(61,29,107),(79,23,133),(103,23,133),
         (121,44,121),(142,66,126),(161,71,119),(174,81,109)],
        [(-23,-6),(-9,-13),(14,-10),(26,1),(24,14),(3,10),(-18,14)],
        [('gate',44,74,66,109),('gate',90,74,111,109)],
        'A CLEAN LINE|THROUGH THE|ARCH LEAVES|A SHORT PUTT|TO THE PIN.'),
    bay(16,'SALT MARSH',5,248,(115,40),(48,218),55,
        [(24,98,132),(41,88,143),(63,61,135),(84,24,98),(105,14,84),
         (124,35,116),(146,65,144),(162,57,139),(182,37,110),(199,22,77),
         (218,14,82),(238,29,66)],
        [(-25,-7),(-7,-14),(11,-12),(25,-3),(21,9),(0,14),(-19,9)],
        [('gate',64,72,72,104),('gate',90,132,98,163),('gate',0,184,55,192)],
        'BANK LEFT|THEN RIGHT.|KEEP CLEAR|OF THE LAST|REED BED.'),
    bay(17,'GULL POINT',4,232,(43,209),(113,44),142,
        [(24,96,129),(41,80,146),(59,68,141),(82,38,121),(101,17,96),
         (120,16,83),(144,34,111),(161,29,109),(185,15,83),(207,18,69),(222,28,59)],
        [(-25,-4),(-11,-14),(8,-13),(25,-5),(18,9),(-1,16),(-30,12)],
        [('diamond',74,155,12),('gate',59,121,159,129),('diamond',95,75,9)],
        'KEEP LEFT|OF THE SPIT.|BANK RIGHT|TOWARD THE|LAST NEST.'),
    bay(18,'BAY CLUB',4,240,(82,217),(80,45),128,
        [(24,57,103),(39,40,120),(56,38,122),(78,51,109),(98,32,128),
         (122,14,146),(147,21,139),(169,48,112),(192,54,106),(214,58,106),(230,68,96)],
        [(-32,-6),(-15,-14),(15,-14),(32,-6),(30,9),(12,16),(0,12),(-14,16),(-31,8)],
        [('planter',80,131,16),('gate',0,160,66,168),('gate',94,160,159,168),('diamond',80,71,8)],
        'USE THE GAP.|ROUND THE|TROPHY AND|BANK PAST|THE LAST V.'),
]


def generate_geometry():
    write_rail_bank(HOLES[:9], 'pelican_front')
    write_rail_bank(HOLES[9:], 'pelican_back')
    banner = '// Generated by design/pelican.py.\n'
    (ENGINE/'pelican_rails.h').write_text(
        banner + '#pragma once\n#include "pelican_front_rails.h"\n#include "pelican_back_rails.h"\n')
    (ENGINE/'pelican_info.inc').write_text(
        banner + '#include "pelican_front_info.inc"\n#include "pelican_back_info.inc"\n')
    # A gate uses the same six bytes as a bumper. The third byte is its
    # right edge. Its actual bottom is three pixels inside the scan bounds.
    records = []
    starts = [0]
    for h in HOLES:
        for kind, x, y, size, *end in h.obstacles:
            shape = ('planter', 'diamond', 'gate').index(kind)
            top, bottom = (y, end[0]) if kind == 'gate' else (y-size, y+size)
            assert 3 <= top < bottom <= h.height - 3
            records.append(f'    {{{x}, {y}, {size}, {shape}, {top-3}, {bottom+3}}},')
        starts.append(len(records))
    source = [
        'typedef struct { uint8_t x, y, size, shape, top, bottom; } pelican_island_t;',
        'static const pelican_island_t pelican_islands[] = {', *records, '};',
        'static const uint8_t pelican_island_starts[] = {' + ', '.join(map(str, starts)) + '};', '',
        'static uint8_t pelican_face(uint8_t index, int16_t x, int16_t y) {',
        '    uint8_t row = (uint16_t)y >> 7;',
        '    for (uint8_t i = pelican_island_starts[index]; i < pelican_island_starts[index + 1u]; ++i) {',
        '        const pelican_island_t *island = &pelican_islands[i];',
        '        if (row < island->top || row > island->bottom) continue;',
        '        uint8_t face;',
        '        if (island->shape == 2u)',
        '            face = rectangular_rail(x, y, Q(island->x), Q(island->y), Q(island->size), Q(island->bottom - 3u));',
        '        else if (island->shape)',
        '            face = diamond_bumper(x, y, Q(island->x), Q(island->y), Q(island->size));',
        '        else',
        '            face = octagonal_planter(x, y, Q(island->x), Q(island->y), Q(island->size));',
        '        if (face != NO_RAIL) return face;',
        '    }',
        '    return NO_RAIL;', '}',
    ]
    (ENGINE/'pelican_obstacles.inc').write_text(banner+'\n'.join(source)+'\n')


if __name__ == '__main__':
    generate_geometry()
