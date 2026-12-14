# Pocket Putt · Early concepts for holes 03–05

These sketches, pars and shot angles document the original single-screen prototype. The [current Pocket Park course](../README.md#pocket-park) plays Orchard, Station and Bandstand as par 4, 4 and 5. See the [front-nine layouts](championship.py) for the current geometry.

Second concept pass for Windmill Hollow. Each screen uses the hole number in the HUD. The orchard splits the green around a tree, the railway sends the ball through a passenger carriage, and the bandstand overlooks a three-turn zigzag.

![Revised concepts showing the apple tree on the green, a train with open doors, and a zigzag with continuous parallel rails](reviews/Holes-03-05-art-study-v2.png)

## Hole 03 · Par 2

An apple tree grows in the middle of a broad green. Its low octagonal timber planter blocks the line from the lower-left tee to the upper-right cup. The whole planter rim is visible. Every face takes a bounce, so the player can use the tree itself.

The right-hand lane gives a clean one-bank ace off the orchard wall. A second ace catches the bottom face of the planter, then the bevel at the bottom of the course. A slightly wide outside bank leaves the ball above the tree with a clear second putt. Keep the canopy within the collision outline so the player can see the ball along either side. The picking ladder and fruit crates stay outside the right rail.

## Hole 04 · Par 2

A stationary miniature locomotive and one passenger carriage span the middle of the green. Both carriage doors stand open, with a strip of turf running through them. A slim overhead lintel joins the two windowed sides, and the cream station office and semaphore frame the crossing. The train occupies the crossing itself. No diagonal track runs under the course.

The tee-to-cup line clips the carriage. A short first putt to the right opens a straight second shot through both doors. The ace goes through the doorway from the tee and uses the far rail to bring the ball back to the flag. Bring the two solid sections to the course edges so every finish passes through the train. The threshold sits flush with the turf. Draw the ball in front of the lintel as it passes underneath.

## Hole 05 · Par 3

Two parallel timber rails turn right, left and right on the way downhill. Each sloping face is a single 45° run. The top and bottom caps are flat, the rail edges carry a continuous honey-coloured stripe, and the corners meet at mitres. The bandstand stays outside the left rail beside the middle turn.

For par, a short putt reaches the first elbow, a second short putt sets up the angle through the next, and a full putt finishes. There is also a three-bank ace. In the first playable build, roll a ball just inside every joint to check that the visible corner and the bounce agree.

## Native layout and shot checks

![Revised layouts drawn at 160 by 144 pixels per screen and enlarged three times](reviews/Holes-03-05-layout-v2.png)

The prototype used this sheet for collision geometry and the upper sheet for scenic detail. Its putting model used two-degree aiming steps, a two-pixel ball inset and a three-pixel cup capture radius. The aim guide and ball sampled the same collision faces. The original emulator playtests covered all three par routes, the planter rebound, the carriage passage and the three-bank ace.

![The three tees captured from the playable ROM](previews/Holes-03-05-playable.png)

<details>
<summary>Designer reference · dimensions and reproducible shots</summary>

Screen coordinates are native pixels from the upper left. Headings are in degrees clockwise from right. “Short” means tap A and “full” means hold and release A. The first two holes below have a clear tee-to-cup line if their interior obstacle is removed.

| Hole | Tee → cup | Ace | Par |
| --- | --- | --- | --- |
| 03 | (49,119) → (84,47) | Full 324° or 326° clears the tree and banks off the right rail. Full 316° uses the planter near (69,99) and the lower bevel near (95,125). | Full 328° finishes at (49,31). Full 24° sinks the second shot. |
| 04 | (93,119) → (76,46) | Full 282° or 284° passes through the open doors and banks from the upper-right face. | Short 306° ends at (110,94). Full 234° goes through both doors to the cup. |
| 05 | (64,36) → (75,123) | Full 10° or 12°. At 10° the three contacts are near (79,38), (85,74) and (63,70). | Short 28° to (90,50), short 144° to (66,67), full 80° to the cup. |

| Hole | Left inside rail, top to bottom | Right inside rail, top to bottom |
| --- | --- | --- |
| 03 | (37,28) (20,45) (20,70) (28,86) (19,105) (19,121) (32,134) | (100,28) (121,49) (121,108) (106,123) (84,134) |
| 04 | (55,29) (38,46) (39,61) (35,73) (35,87) (50,102) (54,111) (58,134) | (106,29) (126,49) (125,63) (138,75) (138,90) (144,105) (141,122) (129,134) |
| 05 | (37,27) (70,60) (39,91) (64,116) (44,136) | Translate the left rail 34 px right at each point. |

The eight planter corners are (60,67), (74,67), (82,75), (82,89), (74,97), (60,97), (52,89) and (52,75). The carriage footprint spans y=73–86. Its doorway jambs sit at x=87 and x=109 on both faces. The engine-side and tail-side solids meet the outer timber rails. Expand solid obstacles by the same two-pixel ball radius used at the perimeter.

</details>
