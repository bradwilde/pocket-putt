# Pocket Putt

<img src="design/previews/Pocket-Putt-Start-Screen.png" alt="Pocket Putt title screen with a golf ball on the green and the Press Start prompt" width="480">

Pocket Putt opens beneath a wooden Pocket Putt sign, with the original ball animation and title music. Each hole has a hand-shaped putting green, an illustrated map, and a landmark that helps you read the shot. The Chromatic renders the game at its native 160 × 144 resolution.

## Play in your browser

Press **Enter** at the title to choose **Pocket Park** or **Magnolia National**. Pick **Front Nine**, **Back Nine**, or **All 18** to see that round’s five best scores. Press **Z** or **Enter** on the leaderboard to tee off, or **X** to pick another round.

Use **← / →** to aim. Hold **Z** to build power and release to putt. The first notch is a short tap and the eighth is a full stroke. Hold **↓** to preview the first bank. Hold **↑** to scout toward the cup on a scrolling hole, then release to return to the ball. Press **Select** at the tee to read that hole’s map, or open the book from the title for controls. In the standalone web export, add `?view=large` to the local player URL for a sharp, integer-scaled display. Its keyboard shortcut for Select is **Shift**.

## Pocket Park

Both nines play to **par 36**, for **par 72** across all 18. Back Nine starts at Hole 10. All 18 carries the same score across the turn. Millpond opens with a chance at an ace, and the scrolling greens give you room to play for a landing spot.

| Hole | Par | What to look for |
| --- | --- | --- |
| 01 · Millpond | 3 | Bank off the far timber beside the windmill for a chance at an ace. |
| 02 · Aqueduct | 4 | Play across two offset terraces. The right-hand ledge sets up the return left. |
| 03 · Orchard | 4 | Two octagonal tree planters split the fairway. Go wide of the first or bank off the second. |
| 04 · Station | 4 | Choose a landing spot that lines up with the open carriage doors. The pin is left of the platform. |
| 05 · Bandstand | 5 | Follow the promenade through a series of switchbacks. A precise bank can skip a landing. |
| 06 · Tidepool | 3 | Land on the spit below the lighthouse, then take the shore bank onto the green. |
| 07 · Pinball | 4 | Three diamond bumpers offer caroms through the middle and a longer lane around the outside. |
| 08 · Lockgate | 5 | Cross the first gate on the right. At the middle gate, choose the narrow left cut or wider right passage before approaching the upper lock. |
| 09 · Eclipse | 4 | The violet well sends the ball out of the gold ring on the same heading. A well-placed entry skips a bend. |
| 10 · Viaduct | 4 | Play around the bridge pier and bank back onto the pin terrace. |
| 11 · Apiary | 3 | Thread the gap between two hives for a chance at an ace. |
| 12 · Foundry | 4 | Pick a side of the casting bed on the downhill approach. |
| 13 · Quarry | 5 | Take the haul road around the benches or send a putt through the mine shaft. |
| 14 · Glasshouse | 4 | Choose a path around the raised beds to set up the flag. |
| 15 · Cascade | 3 | Read the first bank from above the falls to reach the lower shelf. |
| 16 · Sawmill | 4 | Use the ends of the timber rails to switch lanes. |
| 17 · Lantern | 4 | The pointed stone lanterns can turn the ball toward the last dogleg. |
| 18 · Clubhouse | 5 | Cross the terraces and line up the trophy arch in front of the home green. |

![All nine tees, captured from the front-nine ROM](design/previews/Front-nine.png)

Every putt counts as one stroke. The scorecard shows each hole against par. **Park Records** keeps five scores for each round type. Front Nine continues using the par-36 records from the previous edition. Earlier rounds keep their place on a tie.

![Back nine tees captured from the 18-hole ROM](design/previews/Back-nine.png)

## Magnolia National

This second par-72 course follows Augusta National’s botanical hole names, order, and par values. The miniature greens translate its doglegs, creek crossings, and bunker placements into putts. Raised bunker lips can bank the ball back into play. The in-game course book shows each hole’s layout and a suggested line. [Official Masters course map](https://www.masters.com/pdf/2026%20Masters%20Course%20Map.pdf)

At **Golden Bell (12)**, line up the bridge over Rae’s Creek to reach a shallow green. **Azalea (13)** bends around the creek and rewards a well-placed second shot. At **Redbud (16)**, a bank on the high side gives you a route back toward the pond-side flag. **Holly (18)** finishes through a pine chute and around the left-side bunkers.

![Magnolia National tees and approaches captured from the ROM](design/previews/Magnolia-National.png)

## Controls

| Action | Chromatic | GB Studio web preview |
| --- | --- | --- |
| Open course menu | Start | Enter |
| Choose a course or round | Up or Down, then A or Start | ↑ or ↓, then Z or Enter |
| Tee off / return from the pre-round leaderboard | A or Start / B | Z or Enter / X |
| Aim in two-degree steps, or hold to sweep | Left / Right | ← / → |
| Short putt | Tap A | Tap Z |
| Choose one of eight strengths (one notch every 0.2 seconds, full at 1.4 seconds) | Hold A and release on the desired notch | Hold Z, then release |
| Look ahead on a scrolling hole | Hold Up | Hold ↑ |
| Preview the first bank | Hold Down | Hold ↓ |
| Open the course book from the title or while aiming | Select | Select button in player |
| Turn pages / close the book | Left or Right / A or B | ← or → / Z or X |
| Return to the tee, keeping the strokes already taken | B | X |
| Advance after a hole, continue from the scorecard, or play again | A | Z |
| Return to the round menu from Park Records | B | X |
| Change a letter when entering initials | Up / Down | ↑ / ↓ |
| Confirm a letter / go back one letter | A / B | Z / X |

## Play or build

With a copy of `PocketPutt.gbc`, open the file in a Game Boy Color emulator. On a Chromatic with a writable Codex demo cartridge, connect the handheld over USB in developer mode and choose **Homebrew** in MRUpdater to flash the ROM.

To build from source, open [project.gbsproj](project.gbsproj) in **GB Studio 4.3.2**. Choose **Play** to run it, or **Export → Export ROM** to create a cartridge image in the local `build/` folder. The putting physics, sound effects and score handling live in the [putting engine](plugins/putting/engine). The [course design guide](design/course-design.md) explains how the landmarks, artwork and collision rails fit together.

## Automated playtests

Place the exported ROM at `build/PocketPutt.gbc`. From the repository root, run these with the Python environment that has the Chromatic plugin’s PyBoy emulator installed.

```sh
python tests/playtest_title.py
python tests/playtest.py
python tests/playtest_modes.py
python tests/playtest_leaderboards.py
python tests/playtest_magnolia.py
python tests/playtest_course_controls.py
python tests/playtest_power.py
python tests/playtest_book.py
python tests/playtest_audio.py
```

The tests drive the ROM with joypad input. They exercise the six course and round combinations, the boards shown at the tee and after play, the individual course-book maps, the planter and diamond rebounds, both lock openings and the portal physics. The tests also check scorecard totals, replay, record ordering and earlier saves after a power cycle.

## Licence

Based on [Crazy Shot v0.2.0 by Gareth Wham](https://github.com/garethjw/crazy-shot/tree/v0.2.0). Pocket Putt and the original game are released under the [MIT licence](LICENSE). The [third-party notices](licenses) cover the starter assets and runtime components.
