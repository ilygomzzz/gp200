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
