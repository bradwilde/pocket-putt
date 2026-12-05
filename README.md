# Pocket Putt

<img src="design/previews/Pocket-Putt-Start-Screen.png" alt="Pocket Putt title screen with a golf ball on the green and the Press Start prompt" width="480">

The front nine opens beneath a wooden Pocket Putt sign, with the original ball animation and title music. Each hole has a hand-shaped putting green, an illustrated map, and a landmark that helps you read the shot. The Chromatic renders the game at its native 160 × 144 resolution.

## Play in your browser

Open the GB Studio web preview and press **Enter** to start. Use **← / →** to aim. Hold **Z** to build power and release to putt. The first notch is a short tap and the eighth is a full stroke. Hold **↑** to preview the first bank. Hold **↓** to scout toward the cup on a scrolling hole, then release to return to the ball. Press **Select** at the tee to read that hole’s map, or open the book from the title for controls. In the standalone web export, add `?view=large` to the local player URL for a sharp, integer-scaled display. Its keyboard shortcut for Select is **Shift**.

## The course

Play nine holes for **par 36**. Millpond opens with a chance at an ace. The other eight greens scroll, giving each tee shot a landing area and an approach to plan.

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

![All nine tees, captured from the front-nine ROM](design/previews/Front-nine.png)

Every putt counts as one stroke. The scorecard shows each hole’s strokes and the round total against par. **Park Records saves the five lowest front-nine totals** and accepts three initials for a qualifying round. Earlier rounds keep their place on a tie. The par-36 course keeps a separate board. It carries forward the last initials from the earlier course and preserves its records in their original save slots.

## Controls

| Action | Chromatic | GB Studio web preview |
| --- | --- | --- |
| Start a round | Start | Enter |
| Aim in two-degree steps, or hold to sweep | Left / Right | ← / → |
| Short putt | Tap A | Tap Z |
| Choose one of eight strengths (one notch every 0.2 seconds, full at 1.4 seconds) | Hold A and release on the desired notch | Hold Z, then release |
| Look ahead on a scrolling hole | Hold Down | Hold ↓ |
| Preview the first bank | Hold Up | Hold ↑ |
| Open the course book from the title or while aiming | Select | Select button in player |
| Turn pages / close the book | Left or Right / A or B | ← or → / Z or X |
| Return to the tee, keeping the strokes already taken | B | X |
| Advance after a hole, continue from the scorecard, or play again | A | Z |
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
python tests/playtest_power.py
python tests/playtest_book.py
python tests/playtest_audio.py
```

The tests drive the ROM with joypad input. They check every tee and course-book page, the planter and diamond rebounds, both lock openings and the Eclipse transfer. They also finish full rounds, read the nine scorecard rows, power-cycle the leaderboard and check that older saves retain their data.

## Licence

Based on [Crazy Shot v0.2.0 by Gareth Wham](https://github.com/garethjw/crazy-shot/tree/v0.2.0). Pocket Putt and the original game are released under the [MIT licence](LICENSE). The [third-party notices](licenses) cover the starter assets and runtime components.
