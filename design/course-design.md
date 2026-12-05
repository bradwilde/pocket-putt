# Pocket Putt course design

## The front nine

The playable front nine totals par 23. *Windmill Hollow* is the project's art-direction shorthand. The windmill belongs to Hole 01. Each subsequent hole has its own landmark and a putting surface shaped around the approach to the cup.

Reuse timber, foliage, stone and water tiles throughout the park. What changes from hole to hole is the silhouette of the lane, the landmark and its position. A player should be able to recall “the hole by the bridge” from the picture alone.

## The visual system

| Element | Treatment |
| --- | --- |
| Tee | A cooler green patch with two red markers and a single bright ball. |
| Cup | Give each pin a dark opening and a pale mown green with a visible collar. The surrounding grass can change hue with the landscape. |
| Bankable rails | Terracotta timber with a continuous honey-coloured inner edge. Place the collision surface on that edge, including diagonal faces. |
| Surrounds | Put the landmark beyond the rail. Keep the playable turf quiet enough to track the ball and its short aim line at 160 × 144. |
| HUD | Deep teal with cream pixel lettering and a two-digit hole number. Keep par and the current hole’s stroke count visible beside the golfer portrait. On the scorecard, rank completed rounds by total strokes, lowest first. |

## Give the player a clue

Compose each hole so one feature draws the eye towards a useful stretch of rail. On Hole 01 the bright rail beside the millpond can stand out against the dark water. On Hole 02, the abutment of a twin-arch stone aqueduct meets the first angled rail. A waterfall sits outside the opposite rail. Leave the precise contact point and angle for the player to discover.

When reviewing a new layout, look at the native-size screen first. Can the player find the tee, cup and bankable edge at a glance? Then play the putt and check that the rebound matches the visible rail.

The [Hole 01 study](previews/Crazy-Shot-Hole-01.png) shows the approved direction at native size and enlarged. The [playable Hole 01](previews/Hole-01-playable.png) shows the tee as rendered by the ROM. The [playable Hole 02](previews/Hole-02-playable.png) shows the second tee beside the aqueduct. When revising either timber outline, update its two edge traces in `design/build_mill_rails.py` and run the script to regenerate the collision table.

## Native greens and course maps

The [nine tee views](previews/Front-nine.png) show the difference in landing areas. Millpond has a long peninsula, Aqueduct a hooked shelf, Orchard two joined lobes, Station a stepped edge and Bandstand a compact green bent around the pin. Their shared outlines live in [front_greens.py](front_greens.py). Run `python design/build_course_art.py` to paint them onto the editable underlays.

Tidepool pinches at the inlet before opening into a shoreline green. Pinball has two diamond bumpers below a fan-shaped target. Lockgate sends the ball right and then left around staggered arms. Eclipse has a violet inlet and gold outlet that preserve the ball’s heading and remaining roll. The [four layouts](back_four.py) supply the course paintings, collision rails and pocket-book maps. Run `python design/build_back_four.py` after changing a layout and `python design/build_clubhouse.py` to update the in-game maps.

The four [surrounding landscape paintings](course-art/surrounds) share the opening holes’ tree scale, fieldstone and timber. Each 160 × 144 painting extends behind the course. The builder places the playable green over it, using the inner timber edge to align the painting with the ball collision. To revise a landmark, edit the landscape and run `python design/build_back_four.py`.
