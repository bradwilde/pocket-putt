"""World-space yardage for the nine Pocket Putt greens (one unit = one LCD pixel).

Left and right chains trace the inner timber edge from north to south. A ball's
centre stays two pixels inside this outline. The same shapes feed the panorama,
the pocket book and the collision tables.
"""
from dataclasses import dataclass
from pathlib import Path

from back_four import rows_for
from build_mill_rails import LEFT_EDGE, RIGHT_EDGE
from front_greens import APRONS


@dataclass(frozen=True)
class Hole:
    slug: str
    name: str
    height: int
    par: int
    tee: tuple
    cup: tuple
    angle: int
    left: list
    right: list
    apron: list
    obstacles: list
    notes: list


HOLES = [
    Hole('sideboard', 'MILLPOND', 144, 3, (69,129), (134,44), 154,
         LEFT_EDGE, RIGHT_EDGE, APRONS[0], [],
         ['BANK OFF', 'THE FAR RAIL', 'TO REACH', 'THE PIN.']),
    # Two offset aqueduct arches: from the lower bowl, lay up on the right
    # tongue to bank across the left-hand terrace below the flag.
    Hole('switchback', 'AQUEDUCT', 240, 4, (44,218), (48,40), 161,
         [(34,26),(15,41),(22,54),(63,65),(97,80),(87,90),(35,104),
          (15,119),(24,131),(76,147),(96,158),(84,168),(32,184),(15,204),(23,230)],
         [(65,26),(82,40),(82,49),(112,60),(147,75),(144,91),(126,103),
          (74,117),(67,121),(109,133),(147,149),(147,165),(128,181),(83,198),(64,230)],
         [(22,44),(31,33),(48,30),(62,33),(72,42),(68,50),(55,53),
          (47,58),(32,57),(24,52)], [],
         ['PLAY RIGHT', 'ONTO THE', 'HIGH LEDGE.', 'BANK LEFT', 'FOR THE PIN.']),
    Hole('orchard', 'ORCHARD', 240, 4, (40,219), (100,39), 151,
         [(76,26),(53,40),(55,59),(43,78),(28,93),(31,114),(44,133),
          (23,151),(13,174),(17,199),(23,230)],
         [(111,26),(136,44),(138,67),(127,91),(109,111),(119,137),
          (145,153),(146,176),(122,194),(89,205),(66,230)],
         [(61,47),(70,36),(92,31),(111,32),(126,43),(127,51),(117,56),
          (100,54),(87,58),(72,56)], [('planter',61,169,13),('planter',85,90,16)],
         ['LAY UP WIDE', 'OF THE FIRST', 'TREE. BANK', 'THE SECOND', 'FOR A CUT.']),
    Hole('station', 'STATION', 240, 4, (50,220), (52,40), 151,
         [(36,26),(18,42),(20,63),(39,80),(62,99),(61,121),(39,134),
          (19,146),(21,158),(50,169),(90,180),(86,187),(43,201),(29,216),(29,231)],
         [(71,26),(100,41),(113,65),(141,87),(145,106),(143,124),
          (122,134),(75,148),(77,154),(118,165),(144,173),(141,188),(121,199),
          (84,212),(77,231)],
         [(24,45),(35,32),(58,31),(76,35),(86,43),(78,50),(62,52),
          (51,58),(34,55)], [('carriage',58,111,94,124),('carriage',114,111,146,124)],
         ['LAY UP BY', 'THE PLATFORM.', 'THROUGH THE', 'OPEN DOORS,', 'THEN LEFT.']),
    # The bandstand promenade winds uphill through four alternating terraces.
    Hole('bandstand', 'BANDSTAND', 248, 5, (47,37), (110,224), 19,
         [(33,25),(29,42),(65,63),(100,83),(95,90),(53,108),(19,127),
          (20,140),(52,158),(93,181),(87,190),(54,206),(66,225),(87,239)],
         [(65,25),(83,39),(113,53),(143,75),(144,94),(126,110),(89,128),
          (72,136),(91,145),(126,163),(141,179),(137,197),(113,209),(144,228),(131,239)],
         [(74,216),(84,206),(99,206),(110,213),(125,215),(135,224),(126,232),
          (105,234),(93,230),(81,228)], [],
         ['PLAY EACH', 'BEND SHORT.', 'A LONG BANK', 'CAN SKIP', 'A LANDING.']),
    Hole('tidepool', 'TIDEPOOL', 192, 3, (42,169), (120,41), 161,
         [(102,25),(79,40),(71,61),(75,80),(91,96),(88,105),(58,121),
          (25,133),(13,151),(17,181)],
         [(128,25),(150,39),(147,58),(128,75),(112,92),(109,104),
          (118,125),(100,149),(79,166),(65,181)],
         [(86,52),(97,36),(114,30),(132,32),(141,41),(136,51),
          (123,58),(112,56),(101,64),(89,64)], [],
         ['LAND ON', 'THE NARROW', 'SAND SPIT.', 'THE SHORE', 'BANKS LEFT.']),
    Hole('pinball', 'PINBALL', 240, 4, (82,221), (56,38), 133,
         [(48,25),(31,41),(32,54),(54,69),(47,81),(22,93),(13,109),
          (17,122),(58,136),(84,147),(72,157),(34,174),(25,188),(36,206),(58,231)],
         [(76,25),(98,43),(114,58),(125,70),(122,84),(83,98),(58,110),
          (65,116),(107,127),(143,141),(143,158),(122,174),(101,188),(115,202),(101,231)],
         [(38,43),(46,31),(63,30),(81,35),(89,43),(83,50),(67,50),
          (58,56),(45,53)], [('diamond',83,178,13),('diamond',39,112,9),('diamond',83,68,9)],
         ['BANK OFF', 'THE DIAMONDS', 'OR PLAY THE', 'OUTSIDE LANE', 'TO THE PIN.']),
    # The detached middle gate leaves a short narrow opening to the west and
    # a generous eastern passage. The upper arm requires a left approach.
    Hole('lockgate', 'LOCKGATE', 248, 5, (40,225), (112,40), 162,
         [(93,25),(67,40),(43,54),(22,74),(18,91),(21,108),(31,121),
          (39,136),(34,147),(19,161),(16,183),(20,209),(26,239)],
         [(126,25),(145,40),(143,58),(121,74),(109,89),(124,105),(142,116),
          (146,137),(139,154),(145,175),(140,194),(112,214),(69,239)],
         [(69,47),(84,35),(107,30),(125,31),(136,40),(133,48),(118,53),
          (103,52),(89,57),(77,55)],
         [('gate',0,181,96,187),('gate',59,131,104,137),('gate',56,87,159,93)],
         ['RIGHT GATE.', 'THEN CHOOSE', 'THE WIDE WAY', 'OR CUT LEFT', 'AT THE LOCK.']),
    Hole('eclipse', 'ECLIPSE', 240, 4, (108,220), (53,38), 117,
         [(38,25),(17,41),(19,65),(41,85),(49,102),(37,121),(16,145),
          (19,165),(36,180),(56,189),(65,208),(85,230)],
         [(73,25),(98,42),(99,61),(83,78),(88,96),(111,107),(123,130),
          (122,150),(138,174),(146,197),(136,220),(124,230)],
         [(25,46),(34,33),(47,30),(70,31),(84,40),(81,48),(68,53),
          (53,51),(40,56),(29,54)],
         [('inlet',52,159,4),('outlet',112,139,4)],
         ['THE VIOLET', 'WELL SKIPS', 'A BEND. THE', 'GOLD EXIT', 'KEEPS AIM.']),
]

ENGINE = Path(__file__).resolve().parents[1] / 'plugins/putting/engine/src/states'


def write_rail_bank(holes, stem):
    """Keep each flight of nine row profiles in one switchable 16 KiB bank."""
    banner = '// Generated by design/championship.py.\n'
    tables = []
    records = []
    declarations = []
    max_rows = 0
    total_rows = 0
    for h in holes:
        rows = rows_for(h)
        max_rows = max(max_rows, len(rows))
        total_rows += len(rows)
        top, bottom = h.left[0][1]+2, h.left[-1][1]-2
        assert len(rows) == bottom-top+1 and h.height % 8 == 0
        assert 0 < h.height <= 248 and top >= 0 and bottom < h.height
        for x,y in [h.tee, h.cup]:
            assert top <= y <= bottom and rows[y-top][0] <= 128*x <= rows[y-top][1]
        name = h.slug + '_rows'
        tables.append(f'const rail_row_t {name}[] = {{')
        tables.extend('    {' + ', '.join(map(str, row)) + '},' for row in rows)
        tables.extend(['};', ''])
        declarations.append(f'extern const rail_row_t {name}[];')
        values = (*h.tee, *h.cup, h.angle, h.par, top, bottom, name)
        records.append('    {' + ', '.join(map(str,values)) + '},')
    # Each row occupies eight bytes in the cartridge ABI.
    assert total_rows * 8 <= 16 * 1024
    header = ['#pragma once']
    if stem == 'championship':
        header += ['#include <gb/gb.h>', '#include <stdint.h>', '',
                   'typedef struct {', '    int16_t left, right;', '    int8_t left_slope, right_slope;',
                   '    uint8_t left_tangent, right_tangent;', '} rail_row_t;', '',
                   f'enum {{ CHAMP_MAX_ROWS = {max_rows} }};']
    else:
        header += ['#include "championship_rails.h"', '']
    header += [f'BANKREF_EXTERN({stem}_rails)', *declarations]
    source = ['#pragma bank 255', f'#include "{stem}_rails.h"',
              f'BANKREF({stem}_rails)', '', *tables]
    (ENGINE/f'{stem}_rails.h').write_text(banner+'\n'.join(header)+'\n')
    (ENGINE/f'{stem}_rails.c').write_text(banner+'\n'.join(source))
    (ENGINE/f'{stem}_info.inc').write_text(banner+'\n'.join(records)+'\n')


def generate_geometry():
    from back_nine import HOLES as back_nine

    write_rail_bank(HOLES, 'championship')
    write_rail_bank(back_nine, 'back_nine')
    cases = []
    portals = []
    for index, h in enumerate([*HOLES, *back_nine]):
        for kind, x, y, *dims in h.obstacles:
            if kind in ('inlet', 'outlet'):
                slug = 'CHAMP' if h.slug == 'eclipse' else h.slug.upper()
                portals.extend([f'#define {slug}_{kind.upper()}_X {x}',
                                f'#define {slug}_{kind.upper()}_Y {y}'])
        solid = [s for s in h.obstacles if s[0] not in ('inlet','outlet')]
        if solid:
            cases.append(f'    case {index}:')
            for i, (kind, *coordinates) in enumerate(solid):
                function = {'planter':'octagonal_planter', 'diamond':'diamond_bumper',
                            'gate':'rectangular_rail', 'carriage':'rectangular_rail'}[kind]
                # Pixel units for authoring; constants folded into signed Q7 by the compiler.
                args = ', '.join(f'Q({c})' for c in coordinates)
                prefix = 'face = ' if i+1 < len(solid) else 'return '
                cases.append(f'        {prefix}{function}(x, y, {args});')
                if i+1 < len(solid):
                    cases.append('        if (face != NO_RAIL) return face;')

    banner = '// Generated by design/championship.py.\n'
    obstacles = [*portals, '''
// Face normals are selected against the boundary inflated by the two-pixel ball.
static uint8_t octagonal_planter(int16_t x, int16_t y, int16_t cx, int16_t cy, int16_t radius) {
    int16_t dx = x - cx, dy = y - cy;
    int16_t ax = dx < 0 ? -dx : dx, ay = dy < 0 ? -dy : dy;
    if (ax >= radius + Q(2) || ay >= radius + Q(2)) return NO_RAIL;
    int16_t bevel = ax + ay - radius - Q(7);
    if (bevel >= 363) return NO_RAIL;
    int16_t square = (ax > ay ? ax : ay) - radius;
    if ((int32_t)bevel * 181 >= (int32_t)square * 256) return (dx < 0) == (dy < 0) ? 135 : 45;
    return ax >= ay ? 90 : 0;
}

static uint8_t diamond_bumper(int16_t x, int16_t y, int16_t cx, int16_t cy, int16_t radius) {
    int16_t dx = x - cx, dy = y - cy;
    int16_t ax = dx < 0 ? -dx : dx, ay = dy < 0 ? -dy : dy;
    if (ax > radius + Q(3) || ay > radius + Q(3)) return NO_RAIL;
    if (ax + ay >= radius + 362) return NO_RAIL;
    return (dx < 0) == (dy < 0) ? 135 : 45;
}

static uint8_t rectangular_rail(int16_t x, int16_t y, int16_t left, int16_t top, int16_t right, int16_t bottom) {
    if (x <= left-Q(2) || x >= right+Q(2) || y <= top-Q(2) || y >= bottom+Q(2)) return NO_RAIL;
    int16_t side = x < left + (right-left)/2 ? left - x : x - right;
    int16_t end = y < top + (bottom-top)/2 ? top - y : y - bottom;
    return side >= end ? 90 : 0;
}

static uint8_t championship_face(uint8_t index, int16_t x, int16_t y) {
    uint8_t face;
    switch (index) {''', *cases, '    default: return NO_RAIL;', '    }', '}']
    (ENGINE/'championship_obstacles.inc').write_text(banner+'\n'.join(obstacles)+'\n')


if __name__ == '__main__':
    generate_geometry()
