# Crazy Shot course design

## One park, 18 holes

Use **Hole 01** through **Hole 18** on screen. *Windmill Hollow* is the project's art-direction shorthand. The windmill belongs to Hole 01. Give each subsequent hole its own recognisable landmark and arrange the landscape around its particular rail layout.

Reuse timber, foliage, stone and water tiles throughout the park. What changes from hole to hole is the silhouette of the lane, the landmark and its position. A player should be able to recall “the hole by the bridge” from the picture alone.

## The visual system

| Element | Treatment |
| --- | --- |
| Tee | A cooler green patch with two red markers and a single bright ball. |
| Cup | A dark opening and a clear pin against a pale pear-green apron. |
| Bankable rails | Terracotta timber with a continuous honey-coloured inner edge. Place the collision surface on that edge, including diagonal faces. |
| Surrounds | Put the landmark beyond the rail. Keep the playable turf quiet enough to track the ball and its short aim line at 160 × 144. |
| HUD | Deep teal with cream pixel lettering and a two-digit hole number. Keep par and the current hole’s stroke count visible beside the golfer portrait. On the scorecard, rank completed rounds by total strokes, lowest first. |

## Give the player a clue

Compose each hole so one feature draws the eye towards a useful stretch of rail. On Hole 01 the bright rail beside the millpond can stand out against the dark water. On Hole 02, the abutment of a twin-arch stone aqueduct meets the first angled rail. A waterfall sits outside the opposite rail. Leave the precise contact point and angle for the player to discover.

When reviewing a new layout, look at the native-size screen first. Can the player find the tee, cup and bankable edge at a glance? Then play the putt and check that the rebound matches the visible rail.

The [Hole 01 study](previews/Crazy-Shot-Hole-01.png) shows the approved direction at native size and enlarged. The [playable Hole 01](previews/Hole-01-playable.png) shows the tee as rendered by the ROM. The [playable Hole 02](previews/Hole-02-playable.png) shows the second tee beside the aqueduct. When revising either timber outline, update its two edge traces in `design/build_mill_rails.py` and run the script to regenerate the collision table.
