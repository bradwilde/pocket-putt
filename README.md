# Crazy Shot

<img src="design/previews/Crazy-Shot-Start-Screen.png" alt="Crazy Shot title screen with a golf ball on the green and the Press Start prompt" width="480">

This edition keeps Gareth Wham’s original animated title and five bank-shot holes, with a new eight-step putting meter, optional bank preview, illustrated course book, and repainted courses. The Chromatic renders the game at its native 160 × 144 resolution.

## Play in your browser

Open the GB Studio web preview and press **Enter** to start. Use **← / →** to aim. Hold **Z** to build power and release to putt. The first notch is a short tap and the eighth is a full stroke. Hold **↑** to see how the ball will take the first bank. Press **Select** for the course book, including five hole maps and a controls page. In the standalone web export, add `?view=large` to the local player URL for a sharp, integer-scaled display. Its keyboard shortcut for Select is **Shift**.

## The course

Play five holes for a total par of 12. Each hole has a landmark to help you read the shot.

| Hole | Par | What to look for |
| --- | --- | --- |
| 01 | 2 | Look for the timber rail beside the millpond. A single bank can take the ball around the bend to the cup. |
| 02 | 3 | Two angled rails beside the stone aqueduct set up a double bank. Short putts give you another way through. |
| 03 | 2 | An apple tree splits the green. Its octagonal timber planter can take a bank from any side. |
| 04 | 2 | A train stands across the green. Line up both open carriage doors to reach the pin. |
| 05 | 3 | Follow the three bends past the bandstand. Short putts can set up the corners. |

![Five upgraded courses and the pocket course book, captured from the cartridge](design/previews/Clubhouse-course.png)

Every putt counts as one stroke. Par gives you a target for each hole. **Park Records ranks the five lowest round totals** and saves them on the cartridge. A qualifying round earns three initials. Earlier rounds keep their place on a tie. Your last initials carry over to the next entry. The five-hole course starts a separate leaderboard. On an existing save, your last three initials carry over and your original two-hole scores stay on the cartridge.

## Controls

| Action | Chromatic | GB Studio web preview |
| --- | --- | --- |
| Start a round | Start | Enter |
| Aim in two-degree steps, or hold to sweep | Left / Right | ← / → |
| Short putt | Tap A | Tap Z |
| Choose one of eight strengths | Hold A and release on the desired notch | Hold Z, then release |
| Preview the first bank | Hold Up | Hold ↑ |
| Open the course book from the title or while aiming | Select | Select button in player |
| Turn pages / close the book | Left or Right / A or B | ← or → / Z or X |
| Return to the tee, keeping the strokes already taken | B | X |
| Advance after a hole, continue from the scorecard, or play again | A | Z |
| Change a letter when entering initials | Up / Down | ↑ / ↓ |
| Confirm a letter / go back one letter | A / B | Z / X |

## Play or build

With a copy of `CrazyShot.gbc`, open the file in a Game Boy Color emulator. On a Chromatic with a writable Codex demo cartridge, connect the handheld over USB in developer mode and choose **Homebrew** in MRUpdater to flash the ROM.

To build from source, open [project.gbsproj](project.gbsproj) in **GB Studio 4.3.2**. Choose **Play** to run it, or **Export → Export ROM** to create a cartridge image in the local `build/` folder. The putting physics, sound effects and score handling live in the [putting engine](plugins/putting/engine). The [course design guide](design/course-design.md) explains how the landmarks, artwork and collision rails fit together.

## Automated playtests

Place the exported ROM at `build/CrazyShot.gbc`. From the repository root, run these with the Python environment that has the Chromatic plugin’s PyBoy emulator installed.

```sh
python tests/playtest_title.py
python tests/playtest.py
python tests/playtest_power.py
python tests/playtest_book.py
python tests/playtest_audio.py
```

The tests play the ROM. They start rounds at different points in the title music, play all five holes, bank off the tree planter, shoot through the carriage, finish the zigzag in one or three putts, check the saved five-hole scores after a power cycle, and listen for the cup jingle and Park Records theme.

## Licence

Based on [Crazy Shot v0.2.0 by Gareth Wham](https://github.com/garethjw/crazy-shot/tree/v0.2.0). Crazy Shot is released under the [MIT licence](LICENSE). The [third-party notices](licenses) cover the starter assets and runtime components.
