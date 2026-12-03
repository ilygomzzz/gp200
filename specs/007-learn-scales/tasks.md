# 007 — Learn: tasks

Waiting for the user's OK. No MIDI anywhere. Every task ends with `python3 -m unittest discover tests` green.
Shots: offscreen, fake listener (`Listener.feed`) with synthetic audio, into `specs/007-learn-scales/shots/`.

## Phase A — readout + restyle (Mástil)
- [x] A1 **ReadoutFilter** — `app/audio.py`, `tests/test_audio.py`. Pure class per design. Done: tests
  (a)–(e) of the spec pass; per-hop cost included in the existing < 5 ms timing test.
- [x] A2 **Onset time on events** — `app/audio.py` (`NoteTracker` returns onset t; `Listener.played` adds
  lag), `app/trainer.py` (`on_played` accepts and ignores it), `tests/test_audio.py`. Done: onset-time
  test ±25 ms; 006 trainer tests unchanged.
- [x] A3 **Wire the filter** — `app/bridge.py` (`TrainerView._frame` through the filter; `hold` on
  judged events), `tests/test_bridge.py`. Done: a fed flicker sequence produces no name flips in
  `readout`; hold visible for 500 ms.
- [x] A4 **Tokens** — `app/theme.py` (`font_jumbo`, `map_*`, `tuner_*`, `in_tune_c`, `on_time_ms`,
  `lane_ms`, `root`, `scale_dot`, `early`, `late`, new glyphs), `tests/test_app.py`. Done: tokens parse,
  no new hex literals.
- [x] A5 **Tuner dial** — `app/qml/Readout.qml` rewritten. Done: R1, R2, R3 shots match the spec;
  `GP200_MOTION=0` = no Behavior.
- [x] A6 **Lesson map** — `app/qml/LessonMap.qml`, `LessonNode.qml`; `app/bridge.py` (`lessons`,
  `lesson`, `openLesson`, `back`, `meta.lesson`); `app/trainer.py` (Mástil % helper + test). Done: L1,
  L2 shots; keyboard path navigation works; locked stations inert.
- [x] A7 **Mástil page restyle** — `TrainerPage.qml` (map ↔ page, strip on top, card + dial row),
  `TrainerRail.qml` (row only + back), `ExerciseCard.qml` (glyph counters, no feedback sentence; text
  into `Accessible.description`), `Neck.qml` (inputs as properties; pop/shake/rings per design). Done:
  N1–N3 shots; 006 shots T2–T9 equivalents still reachable (same exercises, same keys).
- [x] A8 **Listening scope** — `app/qml/Main.qml`. Done: on the map `pgrep -f "pw-record --raw --target
  gp200_stereo_clean"` is empty; on a page it runs; Ctrl+1 stops it within 1 s.
- [ ] A9 **Hardware check (user + guitar)** — notes in `specs/007-learn-scales/notes.md`. Done: steady
  note shows no flips, needle smooth, La 2 ±3 c vs a tuner, new pluck switches ≲ 100 ms.

## Phase B — Escalas
- [x] B1 **Scale logic** — `app/scales.py` (pure: `SCALES`, names, `spell`, `box`, `run_seq`,
  `connect_seq`, `judge_seq`, `timing`, `degree_pcs`, `span`, `shared`, `escalas_progress`; `spell` takes the
  picked spelling, D2), `tests/test_scales.py`. Done: all spec test tables pass (Am pentatonic boxes 1–5,
  C major box 1, spellings incl. Solb/Fa# mayor, shared notes of Am pentatonic boxes 2/3).
- [x] B2 **Store** — `app/trainer.py` `_valid` + `app/scales.py` validation of `scales`. Done: 006 fixture
  loads untouched, good fixture round-trips (incl. `flat`, `lat_ms` 0..600, `lat_dev`), malformed `scales` → `.bad`.
- [x] B3 **Tick sounds** — `tools/make_tick.py` (stdlib `wave`, ~15 ms decaying sine burst, 2 kHz tock
  accent / 1.5 kHz tick, 48 kHz mono 16-bit), commit `app/assets/tick.wav`, `tock.wav`. Done: files
  < 4 kB each, script reproduces them byte-identically.
- [x] B4 **Constitution** — `constitution.md` Audio rule output sentence (only after user OK of this spec).
  Done: wording as in spec "Constitution change".
- [x] B5 **Metronome** — `app/scales.py` `Metronome` (QSoundEffect, PreciseTimer on an absolute grid,
  count-in, accent on beat 1, `beat` signal, stop). The `beat` signal drives the click; the beat *light* is
  delayed by the calibrated `lat_ms` (a second single-shot timer per beat, `QTimer.singleShot(lat_ms)`; 0 while
  uncalibrated and in the calibration run, where the light is the plain grid) so it lines up with the click heard on the headset. Done: unit test with a fake clock: beat times drift
  < 1 ms over 200 beats; light events fire `lat_ms` after the click events (0 → together); stop() leaves no timer; load failure sets the "Sin sonido de metrónomo" error.
- [x] B6 **Scales model** — `app/scales.py` `Scales(QObject)`: four exercises, calibration (8 beats,
  median → `lat_ms` + `lat_dev`; required before the first metronome run and after a default-output change;
  `recalibrate()` slot; rejected if < 6 onsets or spread > 60 ms, D4), counters, store writes via the trainer's `data`/`_save`. Done: tests drive each
  exercise with `on_played(midi, cents, lag, now)` (order, repeat ignored, early/late, degree any
  octave, connect wrap) and check the stored `scales` block.
- [x] B7 **ScalesView** (`beat` property = the delayed light, not the click) — `app/bridge.py`, `app/gp200_app.py` (create + context `scalesView`, stop
  metronome on quit; route `played` by shown page). Done: `tests/test_bridge.py` marks/lane for a fixed
  state.
- [x] B8 **Scales page** — `app/qml/ScalesPage.qml`, `ScalesStrip.qml`, `TimingLane.qml`, `KeyPicker.qml` (12 rows, black keys
  split in two clickable spellings); `Neck.qml` mark kinds + box band/bracket/label, neighbour outline,
  shared double ring, small out-of-box dots, band slide on step; box `Seg` progress marks; `TrainerPage.qml` routes lesson "scales". Done: S1, S1b, S1c, S2–S10 shots; keys from the
  design work; Main.qml loads with no warnings.
- [ ] B9 **Hardware check (user + guitar)** — `notes.md`. Done: box run, beat light and audible click line up on the headset (no visible lead), metronome after calibration
  on the Astro A50 default sink (forced calibration on first run, "Recalibrar" works, ≥ 80 % a tiempo on
  honest playing, deliberate ±150 ms marked), degree, connect; tick jitter judged by
  ear acceptable (else open question 3 fallback).

## Phase C — rendered neck
- [ ] C1 **Neck geometry + materials** — `tools/render/models.py`, `materials.py`, `rig.py` job `neck`.
  Done: `blender -b -P tools/render/rig.py -- neck` writes `app/assets/render/neck.png` + manifest
  `neck` entry; palette read through `palette.py` (no hex in scripts).
- [ ] C2 **Manifest check** — `app/art.py` `manifest_errors` validates `neck` (25 frets ascending, 6
  strings, image exists). Done: test in `tests/test_bridge.py` or `tests/test_app.py`.
- [ ] C3 **Neck.qml on the render** — position math from `R.neck` when present, fallback otherwise. Done:
  C1, C2 shots; dots within 2 px of fret centres/strings at 1440 and 1100; fallback shot = N1.

## Docs (implementer, last)
- [ ] D1 `CLAUDE.md` layout/roadmap (007 line, `app/scales.py`, tick WAVs, neck render job), project
  `mapa/` note for the Escalas block and lesson map.
