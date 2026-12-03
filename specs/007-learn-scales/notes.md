# 007 notes

## Phase A pending (needs the user and the guitar) — task A9
- [ ] Steady held note (A string): name never flips, needle moves smoothly (no jumps > 5 c between frames).
- [ ] Open A reads "La 2" within +-3 c of a reference tuner (smoothing must not bias it).
- [ ] Plucking a new note switches the name within ~100 ms; a ringing note that decays shows no flicker.
- [ ] After an exercise answer (right or wrong) the dial holds the judged note ~500 ms (ring round the note).
- [ ] Lesson map: no `pw-record` on the map (`pgrep -f "pw-record --raw --target gp200_stereo_clean"` empty), running on a Mástil page, Ctrl+1 stops it within 1 s.
- [ ] Mástil page: right = green dot + check (pop), wrong = red rings + error glyph on every position of the played pitch, underline + shake under the asked note.

## Phase A implementation notes
- Shots (offscreen, fake listener that never spawns pw-record): `shots/L1-map.png`, `L2-map-progress.png`, `N1-neck.png`, `N2-right.png`, `N3-wrong.png`, `R1-tuner.png`, `R2-held.png`, `R3-noaudio.png`.
- Escalas is drawn open on the map but has no page until phase B (`bridge.PAGES`), so clicking it does nothing yet.

## Phase B implementation notes
- Shots S1, S1b, S1c, S2-S10 in `shots/` (offscreen, `Metronome(play=False)`: nothing plays in tests or shots; the QSoundEffects load lazily on the first metronome run).
- Deviations: run length is 23 (pentatonic) / 35 (7-note) notes, not the design example 22; card = title "La pentatonica menor" + note chips instead of one "Solb mayor: ..." line; one beat light (not 8) in the calibrate step; the new tests live in `tests/test_trainer_scales.py` (sorts after `test_textures`, which breaks if a QGuiApplication already exists).
- `ScalesPage.qml` holds the strip/card/lane inline (no separate `ScalesStrip.qml`); `Neck.qml` got `marks`/`box`/`scalesMode` + notch dots.

## Phase B hardware checks (pending, user + guitar)
- [ ] Beat light vs click on the headset (Astro A50 default sink): light lands with the heard click after calibration; "Recalibrar" works; changing the default sink asks to calibrate again.
- [ ] Honest playing at 60-80 BPM gives at least 80 % "a tiempo"; deliberate +-150 ms playing is marked early/late.
- [ ] Degree exercise and "Unir cajas" with the real guitar; box run on all five boxes of La pentatonica menor.
- [ ] Tick jitter by ear; if QSoundEffect is uneven, decide the pw-play fallback.

## Phase C (rendered neck)
- Blender job `neck` (2800x432, ortho top view, procedural rosewood/nickel/bone). Fret taper K = 40, not the design's 18 (K = 18 left fret 24 about 20 px, below `fret_min`); `min_frac` is not stored in the manifest (rounding to 1 decimal zeroed it), Neck.qml derives it from `frets`.
- Neck.qml stretches the image non-uniformly over the wood rectangle; fret wires, inlays, plain strings come from the art, labels/active string/zone/band/dots stay QML. `R.neck` missing = old QML neck (shot N1-neck-fallback.png). Dots checked on fret centres and strings at 1440 and 1100 wide.
- Follow-ups: fret-24 cut rule in design D1; negative calibration median is now rejected ("Repite: tocaste antes del clic") with a test; `trainer` imports `scales` lazily in `_valid` (cycle gone).
