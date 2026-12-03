# 006 — Guitar trainer: tasks (phase 1)

Waiting for the user's OK. Never write to the pedal (this spec has no MIDI). Each task ends with
`python3 -m unittest discover tests` green.

- [x] 1 **Spike: pw-record args** (scratch, not committed) — run the design's fixed argument list for 2 s,
  read stdout in Python: confirm raw f32 interleaved stereo at 48 kHz on stdout, chunk size/latency with
  `--latency 21ms`, and what happens when the target is missing (exit code / silence). Also record ~3 s of the
  same plucked note on a clean preset and on a preset with delay+reverb (read-only: select the slots on
  the pedal by hand, the app/CLI writes nothing; capture to the scratch dir, not the repo) and compare
  decay tails/spectra: is the source dry or wet? Done: exact argument list, failure signature and
  "source: dry|wet" written at the top of `specs/006-guitar-trainer/notes.md`; the wet result sets the
  `WET_SOURCE` flag used by task 6.
- [x] 2 **DSP core** — `app/audio.py` pure part: `yin`, `note_of`, `Onset`, `NoteTracker`, `chroma`,
  `chord_match`. Done: `tests/test_audio.py` passes the spec's audio tests (±3 c E2..E6, onset ±25 ms,
  held tone = 1 event, chords margin ≥ 0.15, silence → none, per-hop time < 5 ms).
- [x] 3 **Listener** — `app/audio.py` `Listener(QObject)`: QProcess with the fixed args, L+R mix, hop
  buffer, `frame`/`played`/`stateChanged`, `feed()`, 2 s no-data → error, `stop()` kills and waits.
  Done: test with `feed()` emits frames/played; test that `start()` with a non-existent program →
  state `"error"`.
- [x] 4 **Trainer logic** — `app/trainer.py` pure functions + `Trainer(QObject)` + store via
  `ChatStore(TRAINER)`. Done: `tests/test_trainer.py` (note_at, positions per zone/notes, judge tables
  for the 3 exercises incl. "wrong octave for this string", held-note-from-previous-question ignored,
  `note_name` sharp/flat spellings, random spelling ≥ 30 % each over 100 draws, enharmonic judged equal,
  `pick` weighting with fixed seed: a 50 %-miss position drawn ≥ 2× an untouched seen one, never the
  same twice in a row; store round-trip; corrupt file → `.bad`).
- [x] 5 **Tokens** — `app/theme.py` new tokens (design table) added to `qml_tokens()`. Done:
  `tests/test_app.py` colour/new-token checks cover them.
- [x] 6 **View-model + shell** — `app/bridge.py` `TrainerView`; `app/gp200_app.py` creates
  Listener/Trainer/TrainerView, context property `trainer`, stop on quit. Done: `tests/test_bridge.py`
  with a fed Listener: readout properties follow frames; `start` → `question`; right note → counters and
  next question; `setListening(False)` → listener state `"off"`.
- [x] 7 **Neck** — `app/qml/Neck.qml`: wood, nut, 24 equal frets (≥ `fret_min`), inlays, 6 strings,
  positions Repeater with focus/keys/click/context menu, targets, heat map, zone dimming, horizontal
  Flickable when narrow. Done: T1 and T7 shots match design.
- [x] 8 **Card, readout, rail, page** — `ExerciseCard.qml`, `Readout.qml`, `TrainerRail.qml`,
  `TrainerPage.qml`; `TopBar.qml` third tab + "Escuchando"; `Main.qml` Ctrl+3, listening binding
  (visible, not minimised, tab 2), keys 1/2/3, Intro, Esc, Espacio, P. Done: Main.qml smoke test loads
  with no warnings; shots T2–T6 (+T3b flat question, +T6b wet hint if wet), T8, T9 taken offscreen with `feed()` audio.
- [ ] 9 (PENDING, main session with the user) **Hardware check** (guitar into the pedal) — open A = La 2 ±3 c vs a reference tuner, ≥ 10
  updates/s, E2 and E6 read right, each exercise run once, `pgrep -f "pw-record --target
  gp200_stereo_clean"` empty on Presets tab / minimised / after quit, CPU ≤ 10 % (`top`). Done: results
  in `notes.md`.
- [ ] 10 (constitution done; CLAUDE.md/004 spec/mapa left to the main session) **Docs** — `constitution.md` audio wording (spec "Constitution change"), `CLAUDE.md` layout
  (`audio.py`, `trainer.py`, `trainer.json`) + roadmap order (006 before 004 phase 3 and 005),
  `specs/004-pedalboard/spec.md` roadmap line flipped, `mapa/Mapa gp200.md` "Aprender" line.
  Done: diffs match the spec wording.
