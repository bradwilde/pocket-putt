"""The back nine. The inner timber edges describe both the painting and the ball's banks.

Coordinates are native world pixels, with north at the top. Each pair of chains
runs north to south even when the hole plays downhill.
"""
from championship import Hole


HOLES = [
    # A horseshoe under the viaduct: the straight road to the cup hits a pier.
    # Pass it on the broad eastern shelf, then feed the ball back to the pin.
    Hole('viaduct', 'VIADUCT', 232, 4, (49,208), (48,41), 159,
         [(37,25),(19,39),(17,58),(34,71),(74,86),(88,101),(76,119),
          (36,141),(22,163),(23,189),(34,221)],
         [(67,25),(86,41),(87,54),(114,67),(142,85),(145,109),(126,131),
          (87,151),(72,164),(77,186),(66,208),(61,221)],
         [(25,44),(33,34),(49,29),(65,31),(76,40),(74,50),(62,56),
          (48,53),(34,58),(24,53)],
         [('gate',100,94,109,110)],
         ['PLAY THE BEND', 'UNDER THE', 'OUTER ARCH.', 'BANK BACK', 'TO THE PIN.']),

    # The two hive faces frame a tempting but narrow diagonal through the glade.
    Hole('apiary', 'APIARY', 176, 3, (35,151), (119,45), 155,
         [(105,27),(80,39),(68,57),(60,73),(32,90),(16,110),(14,132),(19,161)],
         [(133,27),(146,41),(145,63),(122,81),(113,101),(87,121),(70,142),(52,161)],
         [(78,49),(92,37),(110,32),(130,33),(139,43),(137,54),(125,63),
          (111,58),(96,62),(82,59)],
         [('planter',54,102,10),('planter',95,88,9)],
         ['THREAD THE', 'HIVES FOR AN', 'ACE. A WIDE', 'LEFT BANK', 'IS SAFER.']),

    # Play downhill around the central casting bed and into the offset ladle.
    Hole('foundry', 'FOUNDRY', 240, 4, (115,41), (48,213), 59,
         [(99,23),(80,39),(79,60),(61,73),(32,84),(17,106),(16,131),
          (38,148),(78,161),(76,169),(38,182),(17,198),(20,217),(33,230)],
         [(131,23),(145,41),(142,61),(123,84),(129,108),(141,127),
          (139,147),(123,166),(128,182),(112,201),(84,212),(64,230)],
         [(24,203),(39,192),(54,191),(67,197),(71,210),(59,222),
          (47,224),(31,218)],
         [('gate',66,94,82,132),('gate',92,79,132,85),('gate',16,141,92,147),
          ('gate',80,180,139,185)],
         ['CHOOSE A SIDE', 'OF THE', 'CASTING BED.', 'SAVE A BANK', 'FOR THE CUP.']),

    # Three quarry benches. The lower mine shaft bypasses the first haul road;
    # its exit points at the switchback, so a poorly lined-up shortcut costs a putt.
    Hole('quarry', 'QUARRY', 248, 5, (120,225), (112,41), 119,
         [(96,25),(75,40),(49,48),(23,66),(22,82),(46,100),(74,111),
          (80,122),(52,136),(23,146),(14,165),(23,181),(54,193),(83,210),(94,238)],
         [(125,25),(143,42),(135,59),(99,70),(83,77),(103,89),(138,103),
          (146,123),(132,139),(85,156),(75,163),(104,176),(139,195),(146,214),(134,238)],
         [(75,49),(84,37),(99,30),(120,32),(135,41),(129,50),(113,54),
          (103,51),(89,57),(77,56)],
         [('inlet',53,164,4),('outlet',106,132,4),('gate',50,73,110,78),
          ('planter',104,113,10)],
         ['THE MINE CUT', 'SKIPS A TURN.', 'AIM THROUGH', 'THE EXIT OR', 'TAKE THE ROAD.']),

    # Following the big court to the left of the first planter opens the next
    # diagonal; squeezing to the right offers a quicker, less forgiving bank.
    Hole('conservatory', 'GLASSHOUSE', 232, 4, (114,209), (36,43), 120,
         [(27,25),(14,41),(20,61),(48,75),(62,91),(44,106),(18,122),
          (15,143),(33,163),(70,177),(77,194),(91,222)],
         [(55,25),(77,38),(92,57),(112,69),(141,86),(145,110),(126,130),
          (113,147),(135,165),(145,189),(136,213),(124,222)],
         [(19,43),(27,32),(43,30),(59,34),(69,45),(69,56),(55,60),
          (45,54),(32,58),(22,52)],
         [('planter',97,165,13),('planter',84,101,15)],
         ['CROSS BELOW', 'THE GLASS', 'BEDS. THEIR', 'BEVELS FEED', 'THE TOP PIN.']),

    # A run in the opposite direction. A shallow left cushion can turn a hard
    # downhill shot into the finishing pool across from the starting ledge.
    Hole('cascade', 'CASCADE', 184, 3, (43,39), (111,158), 29,
         [(29,24),(19,40),(21,59),(43,76),(55,90),(40,105),(42,119),
          (68,134),(80,151),(88,174)],
         [(60,24),(79,38),(87,55),(110,69),(124,85),(116,101),
          (100,114),(115,126),(140,139),(146,155),(132,174)],
         [(87,153),(99,143),(111,143),(122,147),(135,148),(138,158),
          (129,168),(111,170),(96,166)],
         [],
         ['BANK ACROSS', 'THE FALLS.', 'THE LAST', 'SHELF OPENS', 'ON THE RIGHT.']),

    # Longitudinal divider logs create three runs. Crossing lanes at the end of a
    # log can save the long trip around the timber pile.
    Hole('sawmill', 'SAWMILL', 240, 4, (38,217), (115,43), 145,
         [(99,25),(76,41),(68,63),(54,80),(34,97),(25,118),(31,135),
          (21,155),(13,179),(16,207),(24,231)],
         [(133,25),(146,44),(140,67),(126,83),(129,103),(145,126),
          (143,146),(124,167),(100,185),(92,205),(62,231)],
         [(82,49),(91,36),(106,30),(127,32),(137,42),(133,53),(119,58),
          (111,54),(96,61),(85,57)],
         [('gate',50,150,57,194),('gate',95,121,102,142),('gate',58,145,146,151),
          ('gate',20,108,105,115),('gate',65,80,146,86)],
         ['LONG LOGS', 'DIVIDE THE', 'CHUTES. SWAP', 'LANES AT THE', 'TIMBER ENDS.']),

    # A descending lantern walk. The point of each plinth gives two oblique
    # faces; choosing a plinth changes which side of the final dogleg is open.
    Hole('lantern', 'LANTERN', 240, 4, (47,41), (115,211), 24,
         [(33,25),(18,42),(24,57),(51,72),(96,88),(123,101),(112,110),(58,122),(22,133),
          (16,145),(25,154),(67,165),(111,178),(107,186),(89,200),(91,229)],
         [(65,25),(88,36),(109,54),(134,73),(148,92),(148,107),(135,118),(101,129),
          (56,140),(78,148),(119,158),(145,173),(146,188),(138,207),(129,229)],
         [(87,204),(97,193),(111,193),(121,199),(132,198),(138,208),
          (128,222),(112,225),(102,218),(92,219)],
         [('diamond',111,78,8),('diamond',47,146,7)],
         ['THE STONE', 'LANTERNS CAN', 'TURN A SHOT.', 'FIND A FACE', 'FOR THE BANK.']),

    # The home green climbs a flight of two verandas and through the trophy arch.
    # Leave the second lay-up in line with the opening for a clear run at the flag.
    Hole('clubhouse', 'CLUBHOUSE', 248, 5, (111,227), (79,42), 111,
         [(63,25),(40,38),(31,53),(54,67),(88,80),(101,90),(90,99),(48,110),(20,121),
          (16,133),(27,144),(70,152),(92,161),(78,168),(38,179),(24,188),(24,199),
          (63,216),(91,239)],
         [(95,25),(115,40),(113,51),(124,62),(145,77),(147,95),(135,106),(103,118),
          (65,128),(70,133),(108,140),(142,154),(145,168),(122,179),(81,190),(73,196),
          (113,206),(144,221),(127,239)],
         [(44,46),(55,33),(76,30),(94,32),(105,43),(103,53),(87,58),
          (74,54),(58,61),(47,56)],
         [('gate',47,62,69,68),('gate',93,62,127,68)],
         ['SKIRT BOTH', 'VERANDAS.', 'LINE UP THE', 'TROPHY ARCH', 'TO FINISH.']),
]
