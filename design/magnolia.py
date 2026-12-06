"""Magnolia National: eighteen miniature interpretations of Augusta's routing.

Each cross-section is (world Y, left inner rail X, right inner rail X). The
shapes keep the familiar turns, creek approaches and green complexes in play
with a putter at native resolution. Sand islands have bankable raised rims.
"""
from championship import ENGINE, Hole, write_rail_bank

SHORT_NAMES = (
    "TEA OLIVE", "P DOGWOOD", "PEACH", "CRABAPPLE", "MAGNOLIA", "JUNIPER",
    "PAMPAS", "JASMINE", "CHERRY", "CAMELLIA", "W DOGWOOD", "GOLD BELL",
    "AZALEA", "FIR", "FIRETHORN", "REDBUD", "NANDINA", "HOLLY",
)


def green(number, name, par, height, tee, cup, angle, sections, apron, islands, notes):
    def edge(column):
        points = []
        for y, left, right in sections:
            x = left if column == 1 else right
            if len(points) >= 2:
                (x0,y0),(x1,y1) = points[-2:]
                if (x-x1)*(y1-y0) == (x1-x0)*(y-y1):
                    points.pop()
            points.append((x,y))
        return points
    landing = [(cup[0]+x,cup[1]+y) for x,y in apron]
    return Hole(f'magnolia{number:02}', name, height, par, tee, cup, angle,
                edge(1), edge(2), landing, islands, notes)


HOLES = [
    # 1. The right fairway bunker sits at the elbow. The last bank runs along
    # the left-hand greenside bunker and presents the pin from the right.
    green(1,'TEA OLIVE',4,232,(39,208),(113,41),142,
        [(24,91,127),(34,75,143),(49,71,150),(65,79,142),(82,70,121),
         (99,44,117),(120,29,107),(144,30,93),(168,16,76),(193,18,63),(221,25,53)],
        [(-32,-2),(-20,-11),(0,-12),(15,-9),(28,-3),(25,8),(10,12),
         (1,9),(-17,15),(-29,10)],
        [('planter',82,117,12),('diamond',91,55,8)],
        ['STAY LEFT OF','THE FIRST','BUNKER. TURN','RIGHT FOR','THE PIN.']),

    # 2. A descending left dogleg from the player's perspective (southbound).
    # Two greenside lips embrace the entrance to the long putting shelf.
    green(2,'PINK DOGWOOD',5,248,(31,39),(120,221),25,
        [(24,18,47),(47,14,71),(65,33,110),(86,64,140),(105,83,147),
         (119,77,133),(140,42,114),(154,23,83),(166,23,69),(182,48,91),
         (196,73,129),(213,85,146),(228,91,147),(239,105,136)],
        [(-29,-10),(-12,-17),(5,-13),(20,-10),(24,0),(17,9),(4,12),
         (-13,8),(-25,10),(-32,2)],
        [('diamond',111,91,10),('planter',86,204,11),('planter',140,212,8)],
        ['FOLLOW THE','DOGLEG. USE','THE GAP IN','THE TWO SAND','ISLANDS.']),

    # 3. A short par four. A blow past the cluster is rewarded with an open
    # face into the small shelf, while its sharp side permits a precision bank.
    green(3,'FLOWERING PEACH',4,208,(44,181),(112,41),150,
        [(24,95,128),(35,78,142),(47,70,145),(60,74,131),(76,91,129),
         (89,80,143),(104,46,145),(119,20,128),(139,16,93),
         (157,19,81),(178,23,71),(197,30,60)],
        [(-35,-3),(-24,-11),(-8,-8),(1,-13),(17,-12),(25,-5),
         (21,3),(8,8),(-6,7),(-16,13),(-31,9)],
        [('planter',41,136,12),('diamond',62,118,8),('planter',37,115,7)],
        ['PLAY WIDE OF','THE SAND','CLUSTER. SET','UP THE SHORT','PLATEAU.']),

    # 4. The long, shallow diagonal green is guarded by a pair of bunkers.
    green(4,'FLOWERING CRAB APPLE',3,184,(40,153),(117,43),151,
        [(24,107,135),(37,72,146),(50,61,146),(63,65,123),(77,67,111),
         (97,47,106),(120,23,88),(144,17,70),(171,26,52)],
        [(-42,6),(-33,-2),(-15,-7),(-1,-13),(14,-13),(23,-6),
         (20,2),(4,8),(-17,11),(-37,15)],
        [('planter',113,63,10),('diamond',77,66,8)],
        ['THE LONG','GREEN LIES','ON A SLANT.','USE THE BANK','BETWEEN SAND.']),

    # 5. Two deep bunkers occupy the inside of the uphill left dogleg.
    green(5,'MAGNOLIA',4,240,(115,213),(44,41),123,
        [(24,30,61),(38,15,77),(53,16,87),(68,34,84),(85,41,95),
         (101,31,112),(117,41,139),(137,61,147),(159,87,143),
         (175,83,130),(196,92,142),(230,103,130)],
        [(-22,-6),(-8,-13),(9,-11),(25,-3),(33,6),(23,12),(8,11),
         (2,16),(-12,12),(-22,2)],
        [('planter',65,117,12),('diamond',88,140,11),('diamond',57,66,8)],
        ['THE TWO DEEP','BUNKERS MARK','THE TURN.','SWING WIDE','THEN LEFT.']),

    # 6. Descend from the high tee to the high right pocket of a big green.
    green(6,'JUNIPER',3,176,(43,39),(120,143),25,
        [(24,29,58),(43,20,76),(63,28,85),(80,51,101),(100,58,120),
         (118,41,139),(135,37,147),(151,49,146),(165,85,133)],
        [(-41,-4),(-19,-13),(-3,-8),(4,-14),(18,-13),(22,-4),
         (17,8),(1,12),(-15,9),(-30,13),(-43,6)],
        [('planter',63,124,12)],
        ['THE HIGH','RIGHT POCKET','IS OPEN FROM','ABOVE THE','FRONT TRAP.']),

    # 7. The tight pine chute opens into five greenside sand rims.
    green(7,'PAMPAS',4,232,(66,207),(88,42),140,
        [(24,62,105),(34,37,126),(48,30,135),(64,38,129),
         (78,62,103),(94,65,99),(117,49,88),(139,47,77),
         (160,59,94),(181,67,101),(200,53,88),(219,50,79)],
        [(-33,-3),(-22,-11),(-7,-13),(2,-10),(20,-12),(33,-5),
         (26,3),(15,7),(2,5),(-15,11),(-31,7)],
        [('diamond',62,64,8),('planter',82,66,8),('diamond',109,64,8),
         ('diamond',52,35,6),('diamond',119,36,6)],
        ['KEEP YOUR','FIRST PUTT','IN THE CHUTE.','ENTER RIGHT','OF CENTER.']),

    # 8. Jasmine's uphill lane is interrupted by the right-side fairway
    # bunker. The final bowl is sheltered by high earthen spectator mounds.
    green(8,'YELLOW JASMINE',5,248,(105,224),(53,39),122,
        [(24,38,70),(38,20,82),(53,21,99),(67,44,106),(81,83,136),
         (94,95,148),(105,84,144),(122,43,123),(138,17,84),
         (151,16,66),(167,42,93),(185,69,128),(204,82,146),(236,88,128)],
        [(-26,-3),(-18,-10),(1,-11),(13,-7),(20,-8),(27,0),(24,9),
         (9,12),(-2,8),(-12,14),(-23,11)],
        [('planter',124,192,13),('planter',87,60,9)],
        ['LAY UP LEFT','OF THE SAND.','THE OUTER','MOUNDS FEED','THE GREEN.']),

    # 9. A downhill drive across the low point ends on a terraced green,
    # sheltered on the left by a pair of bunkers.
    green(9,'CAROLINA CHERRY',4,232,(103,38),(54,206),62,
        [(24,86,118),(41,76,137),(59,63,140),(76,44,119),
         (93,26,93),(112,14,66),(125,18,63),(142,39,96),
         (156,53,117),(170,44,106),(183,20,83),(199,14,93),
         (215,23,95),(222,34,75)],
        [(-26,-5),(-17,-13),(-6,-9),(6,-14),(23,-10),(30,-2),
         (25,7),(10,8),(1,11),(-10,7),(-20,10)],
        [('planter',33,184,8),('diamond',25,199,7)],
        ['AIM THROUGH','THE VALLEY.','RETURN LEFT','ABOVE THE','TWIN LIPS.']),

    # 10. Downhill, turning left. An elongated central MacKenzie sand island
    # splits the approach; the wide outside can straighten the last bank.
    green(10,'CAMELLIA',4,248,(38,39),(118,220),24,
        [(23,24,56),(43,15,75),(65,18,98),(87,37,131),
         (105,68,144),(116,78,146),(129,66,131),(141,41,109),
         (154,23,78),(167,19,62),(178,28,71),(190,63,103),(205,86,139),(219,84,147),(238,104,132)],
        [(-28,-7),(-13,-14),(6,-12),(21,-7),(24,4),(12,11),
         (-4,12),(-8,7),(-20,8),(-30,1)],
        [('planter',103,128,11),('diamond',102,142,9),('diamond',137,208,8)],
        ['THE LONG','CENTRE TRAP','SPLITS THE','APPROACH.','STAY OUTSIDE.']),

    # 11. The putting shelf is cut away on the left at the pond. The
    # bankable safe side is longer and gives an oblique angle back to the pin.
    green(11,'WHITE DOGWOOD',4,248,(116,222),(53,43),124,
        [(25,34,72),(39,22,92),(54,38,104),(68,66,98),(85,75,118),
         (102,52,130),(121,27,108),(142,19,78),(158,29,79),
         (173,51,105),(192,70,135),(213,82,147),(236,101,137)],
        [(-20,-5),(-11,-13),(5,-14),(19,-7),(30,-6),(37,2),
         (32,10),(18,11),(4,6),(-9,6)],
        [('diamond',81,84,9)],
        ['KEEP RIGHT','OF THE POND.','TURN BACK','ONTO THE','NARROW PIN.']),

    # 12. A bridge-width crossing of Rae's Creek opens to a green laid
    # across the line of play, with a sandy near lip and flowers behind.
    green(12,'GOLDEN BELL',3,160,(39,133),(113,42),156,
        [(24,73,123),(36,40,146),(48,37,149),(59,43,135),
         (69,67,107),(80,67,88),(97,53,78),(113,29,68),
         (131,17,65),(149,26,53)],
        [(-55,4),(-44,-3),(-23,-8),(-10,-7),(1,-12),(16,-9),
         (24,-2),(18,4),(1,8),(-17,7),(-38,12),(-52,11)],
        [('planter',94,62,9),('diamond',60,34,7),('diamond',129,35,6)],
        ["CROSS RAE'S",'CREEK ON THE','STONE BRIDGE.','THE PIN IS','PAST THE LIP.']),

    # 13. Turn left beneath the trees, follow the tributary and line up the
    # second creek crossing for the green. A patient approach stays on land.
    green(13,'AZALEA',5,248,(115,224),(46,40),112,
        [(24,30,65),(35,16,80),(48,17,90),(58,32,82),(68,52,75),
         (79,69,91),(92,83,122),(106,83,145),(117,66,141),
         (133,31,114),(149,14,77),(161,16,65),(174,34,77),
         (192,66,109),(208,82,140),(237,98,134)],
        [(-22,-4),(-14,-10),(0,-12),(11,-8),(24,-8),(31,1),
         (25,7),(13,10),(0,6),(-10,11),(-22,6)],
        [('planter',130,206,10),('diamond',28,38,7),('diamond',69,33,6)],
        ['FOLLOW THE','LEFT ELBOW.','BANK AT THE','CREEK TURN','FOR THE PIN.']),

    # 14. A bunkerless hole: the twisting contours themselves form all
    # playable obstacles. The ridge above the swale faces the angled green.
    green(14,'CHINESE FIR',4,232,(42,207),(104,42),150,
        [(24,85,123),(38,69,141),(51,75,148),(63,95,136),
         (75,91,123),(86,64,114),(99,29,93),(111,18,63),
         (123,26,57),(136,58,87),(152,72,124),(166,59,130),
         (181,34,103),(198,18,75),(221,29,55)],
        [(-29,-4),(-17,-10),(-6,-9),(7,-14),(20,-10),(30,-2),
         (21,5),(6,7),(-6,13),(-19,10)],
        [],
        ['THE RIDGE','HAS NO SAND.','PLAY THE','SHOULDERS OF','THE SWALE.']),

    # 15. The approach to the long, shallow green runs to the pond. The
    # neck in its lip lets players attempt a direct shot or lay back.
    green(15,'FIRETHORN',5,248,(40,223),(111,43),160,
        [(24,93,126),(36,67,146),(50,61,148),(62,74,139),
         (73,96,126),(83,106,123),(92,78,104),(104,34,75),(113,22,62),
         (125,35,91),(137,71,141),(147,83,138),(160,67,117),
         (174,36,104),(187,18,78),(205,17,60),(237,27,57)],
        [(-39,-4),(-26,-10),(-11,-9),(2,-14),(16,-10),(28,-5),
         (25,3),(10,7),(-4,6),(-21,12),(-34,9)],
        [('planter',64,174,12),('diamond',133,57,9)],
        ['STAGE BELOW','THE POND.','A STRAIGHT','FINAL BANK','TAKES THE PIN.']),

    # 16. The shoreline puts the high right bank in play before the
    # finishing pocket on the left. Three raised sand islands guard it.
    green(16,'REDBUD',3,176,(115,149),(50,43),119,
        [(24,35,64),(36,18,88),(49,19,106),(62,35,117),(77,54,130),
         (94,79,141),(112,78,146),(132,85,143),(165,103,130)],
        [(-19,-4),(-9,-12),(4,-12),(17,-6),(22,-6),(35,3),
         (28,11),(10,12),(-1,5),(-12,7)],
        [('diamond',73,59,8),('planter',97,73,8),('diamond',41,30,5)],
        ['THE POND','FOLLOWS LEFT.','THE HIGH','RIGHT BANK','FEEDS THE PIN.']),

    # 17. The narrow stand of pines opens into a wide but guarded green.
    green(17,'NANDINA',4,232,(112,204),(75,41),127,
        [(24,63,95),(37,39,115),(54,34,125),(68,47,121),
         (80,67,111),(96,63,94),(111,42,84),(128,26,64),
         (144,29,65),(159,49,96),(175,72,118),(192,78,140),(220,98,129)],
        [(-31,-1),(-23,-9),(-11,-8),(3,-12),(18,-10),(32,-1),
         (29,8),(19,10),(8,7),(-6,13),(-23,9)],
        [('planter',66,65,10),('diamond',108,62,9)],
        ['WORK THROUGH','THE PINES.','THE BUNKERS','GUARD YOUR','LAST BANK.']),

    # 18. The tee shot climbs a tight chute before turning right between
    # the big left fairway bunkers and the clubhouse-side upper terrace.
    green(18,'HOLLY',4,248,(37,224),(118,40),133,
        [(24,100,132),(38,83,146),(51,80,147),(64,89,135),
         (76,84,128),(87,47,98),(99,19,65),(109,15,57),(119,23,72),
         (132,66,96),(145,99,138),(155,103,146),(167,69,118),
         (184,31,91),(200,23,67),(219,23,51),(238,28,48)],
        [(-27,-4),(-16,-10),(0,-13),(14,-10),(22,-3),(19,7),
         (7,12),(-4,7),(-14,13),(-26,7)],
        [('planter',33,119,7),('diamond',26,104,7),('diamond',101,57,7)],
        ['START IN THE','PINE CHUTE.','CLEAR THE','LEFT BUNKERS.','FINISH RIGHT.']),
]


def generate_geometry():
    write_rail_bank(HOLES[:9], 'magnolia_front')
    write_rail_bank(HOLES[9:], 'magnolia_back')
    banner = '// Generated by design/magnolia.py.\n'
    (ENGINE/'magnolia_rails.h').write_text(
        banner + '#pragma once\n#include "magnolia_front_rails.h"\n#include "magnolia_back_rails.h"\n')
    (ENGINE/'magnolia_info.inc').write_text(
        banner + '#include "magnolia_front_info.inc"\n#include "magnolia_back_info.inc"\n')
    # Compact ordered records share the existing fixed-point obstacle tests.
    # The span table avoids a twenty-way switch and fits beside the shot code.
    records = []
    starts = [0]
    for h in HOLES:
        for kind, x, y, radius in h.obstacles:
            records.append(f'    {{{x}, {y}, {radius}, {int(kind == "diamond")}, {y-radius-3}, {y+radius+3}}},')
        starts.append(len(records))
    source = [
        'typedef struct { uint8_t x, y, radius, diamond, top, bottom; } magnolia_island_t;',
        'static const magnolia_island_t magnolia_islands[] = {', *records, '};',
        'static const uint8_t magnolia_island_starts[] = {' + ', '.join(map(str, starts)) + '};', '',
        'static uint8_t magnolia_face(uint8_t index, int16_t x, int16_t y) {',
        '    uint8_t row = (uint16_t)y >> 7;',
        '    for (uint8_t i = magnolia_island_starts[index]; i < magnolia_island_starts[index + 1u]; ++i) {',
        '        const magnolia_island_t *island = &magnolia_islands[i];',
        '        if (row < island->top || row > island->bottom) continue;',
        '        uint8_t face = island->diamond',
        '            ? diamond_bumper(x, y, Q(island->x), Q(island->y), Q(island->radius))',
        '            : octagonal_planter(x, y, Q(island->x), Q(island->y), Q(island->radius));',
        '        if (face != NO_RAIL) return face;',
        '    }',
        '    return NO_RAIL;', '}',
    ]
    (ENGINE/'magnolia_obstacles.inc').write_text(banner+'\n'.join(source)+'\n')


if __name__ == '__main__':
    generate_geometry()
