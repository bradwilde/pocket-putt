# Crazy Shot

Crazy Shot is a single-screen mini-golf puzzle game for ModRetro Chromatic and Game Boy Color. The planned course has 18 numbered holes. This prototype has two. Hole 01 (par 2) bends around a millpond and can be aced with a single bank. Hole 02 (par 3) winds past a twin-arch stone aqueduct. Two timber banks can reach the cup in one, or two short putts can open a direct finish.

Each released putt counts as one stroke. A miss leaves the ball where it stops and turns the sight towards the cup for the next putt. The scoreboard adds the strokes from both holes. Par is a difficulty guide. The round scorecard lists each hole and the total. A top-five finish earns a place on Park Records. Confirm three initials to save the entry on the cartridge. The last initials are remembered and earlier entries keep their places on ties. Scores carried over from the original unnamed leaderboard are labelled OLD.

| Action | Chromatic | Browser |
| --- | --- | --- |
| Start a round from the title screen | Start | Enter |
| Aim in two-degree clicks, or hold to sweep | Left / Right | ← / → |
| Short putt | Tap A | Tap Z |
| Full putt | Hold A until the full-shot prompt, then release | Hold and release Z |
| Return to the tee, keeping all strokes already taken | B | X |
| Next hole, continue from the scorecard, or play again from Park Records | A | Z |
| Change the selected initial | Up / Down | ↑ / ↓ |
| Confirm a letter or go back one letter | A / B | Z / X |

The [course design guide](design/course-design.md) records the art direction and how each hole gets its own landmark. Open `project.gbsproj` in GB Studio 4.3.2 to edit the game. The putting engine lives in `plugins/putting/engine`, with the course and sprites in `assets`.

Run `tests/playtest_title.py`, `tests/playtest.py` and `tests/playtest_audio.py` with the plugin's PyBoy Python environment against `build/CrazyShot.gbc`. They exercise the musical title loop, Start at five points in the intro, both shot strengths, continuation from a missed putt, bank geometry, scoring across holes, leaderboard persistence, replay and sound.
