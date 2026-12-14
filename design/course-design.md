# Pocket Putt course design

Each course has two par-36 nines and plays to par 72. Follow the links below for all 18 layouts and a playing tip for each hole.

| Course | Layouts | Playing tips |
| --- | --- | --- |
| Pocket Park | [Map gallery](previews/Pocket-Park-18.png) | [Holes 1–18](../README.md#pocket-park) |
| Magnolia National | [Map gallery](previews/Magnolia-National-18.png) | [Holes 1–18](../README.md#magnolia-national) |
| Pelican Bay | [Map gallery](previews/Pelican-Bay-18.png) | [Holes 1–18](../README.md#pelican-bay) |

## Pocket Park

The windmill belongs to Hole 01. Each subsequent hole has its own landmark and a putting surface shaped around the approach to the cup.

Reuse timber, foliage, stone and water tiles throughout the park. What changes from hole to hole is the silhouette of the lane, the landmark and its position. A player should be able to recall “the hole by the bridge” from the picture alone.

### The visual system

| Element | Treatment |
| --- | --- |
| Tee | A cooler green patch with two red markers and a single bright ball. |
| Cup | Give each pin a dark opening and a pale mown green with a visible collar. The surrounding grass can change hue with the landscape. |
| Bankable rails | Terracotta timber with a continuous honey-coloured inner edge. Place the collision surface on that edge, including diagonal faces. |
| Surrounds | Put the landmark beyond the rail. Keep the playable turf quiet enough to track the ball and its short aim line at 160 × 144. |
| HUD | Deep teal with cream pixel lettering and a two-digit hole number. Keep par and the current hole’s stroke count visible beside the two-digit hole plaque. On the scorecard, rank completed rounds by total strokes, lowest first. |

### Give the player a clue

Compose each hole so one feature draws the eye towards a useful stretch of rail. On Hole 01 the bright rail beside the millpond can stand out against the dark water. On Hole 02, the abutment of a twin-arch stone aqueduct meets the first angled rail. A waterfall sits outside the opposite rail. Leave the precise contact point and angle for the player to discover.

When reviewing a new layout, look at the native-size screen first. Can the player find the tee, cup and bankable edge at a glance? Then play the putt and check that the rebound matches the visible rail.

The [Hole 01 study](previews/Crazy-Shot-Hole-01.png) shows the original bank shot and art direction. Millpond keeps that approach. The other seventeen greens extend beyond the screen. Hold Up to scout the route and release to return to the lie. The HUD stays on screen as the ball moves between landing areas.

### Native greens and course maps

The [front-nine layouts](championship.py) and [back-nine layouts](back_nine.py) hold all eighteen sets of inner rail edges, tee and cup positions, landing greens, obstacles and caddie notes. Art, rail collision and the pocket maps use these world coordinates. Preserve two pixels of ball clearance when changing a rail. A route should work with the same angle and power whether it is approached on screen or across the camera boundary.

The longer holes use landmarks to explain where to leave a putt. Orchard offers two planter faces. Station asks the player to line up a carriage doorway. Middle Lockgate offers a narrow cut and a wider passage between its basins. Eclipse keeps the shot heading after a well transfer, so the angle into the inlet matters.

The [front-nine tees](previews/Front-nine.png) and [back-nine tees](previews/Back-nine.png) show the starting lies from the cartridge. After changing a layout, run `python design/championship.py` for the collision tables, then `python design/build_championship_art.py` and `python design/build_back_nine_art.py` for the panoramas and scene links.

## Magnolia National

The second course has its own 18 holes. Its two nines use separate banks of collision data, with local hole numbers 1–18 for scoring, map pages, and replays. Each bunker island uses the same raised edge for its visible lip and its ball contact. Refer to the course definitions for the inner edges, apron, tee, cup and caddie notes. [Magnolia layouts](magnolia.py)

The botanical sequence and the shape of Amen Corner follow the Augusta course reference. The green on Golden Bell lies across Rae’s Creek. At Redbud the pond runs down the left. The layouts compress those features to the distance a ball can travel at each of the eight power settings. [Masters course map](https://www.masters.com/pdf/2026%20Masters%20Course%20Map.pdf)

After editing a Magnolia layout, run `python design/magnolia.py` to regenerate its collision tables, then `python design/build_magnolia_art.py` to rebuild the backgrounds and scenes.

## Pelican Bay

The [Pelican Bay layouts](pelican.py) use the coastline to show where to bank. At Twin Buoys, two staggered barriers leave a diagonal opening. Palm Key gives the player a choice of lanes around an island. At Catamaran, the two hulls form a straight channel with a right turn at the bow. Keep those openings visible from the tee or the scout view.

Run `python design/pelican.py` to rebuild the rail and obstacle tables. Then run `python design/build_pelican_art.py` to draw the backgrounds and save the [landmark positions](pelican_landmarks.json) used by the animations.

## Shared updates after a layout change

After rebuilding the course art, run `python design/build_clubhouse.py` for the in-game maps, `python design/build_challenge.py` for hazard placement and `python design/build_living_course.py` for the animated scenery. Export the ROM to `build/PocketPutt.gbc` and run the [playtests](../README.md#automated-playtests) against that file.
