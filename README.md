# Pocket Putt

<img src="design/previews/Pocket-Putt-Start-Screen.png" alt="Pocket Putt title screen with a golf ball on the green and the Press Start prompt" width="480">

The front nine opens beneath a wooden Pocket Putt sign, with the original ball animation and title music. Each hole has a hand-shaped putting green, an illustrated map, and a landmark that helps you read the shot. The Chromatic renders the game at its native 160 × 144 resolution.

## Play in your browser

Open the GB Studio web preview and press **Enter** to start. Use **← / →** to aim. Hold **Z** to build power and release to putt. The first notch is a short tap and the eighth is a full stroke. Hold **↑** to preview the first bank. Press **Select** at the tee to read that hole’s map, or open the book from the title for controls. In the standalone web export, add `?view=large` to the local player URL for a sharp, integer-scaled display. Its keyboard shortcut for Select is **Shift**.

## The course

Play nine holes for a total par of 23.

| Hole | Par | What to look for |
| --- | --- | --- |
| 01 | 2 | Look for the timber rail beside the millpond. A single bank can take the ball around the bend to the cup. |
| 02 | 3 | Two angled rails beside the stone aqueduct set up a double bank. Short putts give you another way through. |
| 03 | 2 | An apple tree splits the green. Its octagonal timber planter can take a bank from any side. |
| 04 | 2 | A train stands across the green. Line up both open carriage doors to reach the pin. |
| 05 | 3 | Follow the three bends past the bandstand. Short putts can set up the corners. |
| 06 · Tidepool | 2 | A stone lighthouse overlooks the inlet. Play to the narrow neck or bank along the shore to reach the hooked green in one. |
| 07 · Pinball | 3 | Beside the garden game pavilion, two diamond bumpers guard a fan-shaped green. Carom off their faces or take the outside lane. |
| 08 · Lockgate | 3 | Pass the lower gate on the right, then cross left by the lock keeper’s cottage. The pin sits on a shelf above the canal. |
| 09 · Eclipse | 3 | At the woodland observatory, the violet well sends the ball out of the gold ring on the same heading. Angle the entry to reach the scalloped green. |

![All nine tees, captured from the front-nine ROM](design/previews/Front-nine.png)

Every putt counts as one stroke. The scorecard shows each hole’s strokes and the round total against par. **Park Records saves the five lowest front-nine totals** and accepts three initials for a qualifying round. Earlier rounds keep their place on a tie. The nine-hole board uses its own save slots. Two- and five-hole saves retain their scores and supply your last initials when you first qualify.

## Controls

| Action | Chromatic | GB Studio web preview |
| --- | --- | --- |
| Start a round | Start | Enter |
| Aim in two-degree steps, or hold to sweep | Left / Right | ← / → |
| Short putt | Tap A | Tap Z |
| Choose one of eight strengths (one notch every 0.2 seconds, full at 1.4 seconds) | Hold A and release on the desired notch | Hold Z, then release |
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
