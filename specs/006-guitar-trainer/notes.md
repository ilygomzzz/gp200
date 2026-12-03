# 006 notes

source: dry/wet: PENDING (main session with user). `trainer.WET_SOURCE = False` in `app/trainer.py`: set True to show the clean-preset hint (T6b shot is already rendered with it on).

## pw-record spike (task 1, 2026-11-26, no guitar)
Final argument list (in `audio.ARGS`): `pw-record --raw --target gp200_stereo_clean --format f32 --rate 48000 --channels 2 --latency 21ms -`
- Without `--raw`, stdout starts with a 24-byte big-endian `.snd` (AU) header and the payload is big-endian; `--raw` gives plain little-endian f32 interleaved stereo (verified: 48000 Hz x 8 B = ~383 kB/s, 2.5 s = 956 kB).
- Chunks arrive as 2048 B (256 frames, 5.3 ms) with `--latency 21ms`; the first read comes ~3 ms after start.
- Missing target (`--target nonexistent_xyz`): pw-record does NOT fail, exit 1 only after SIGTERM, and it streams the DEFAULT source (the mic). So `Listener.start()` first runs `pactl list short sources` and only launches pw-record if `gp200_stereo_clean` is listed; otherwise state "error" ("Sin audio"). The 2 s no-data watchdog stays as the second guard.
- `gp200_stereo_clean` is an `Audio/Source` node (PipeWire, f32le 2ch 48 kHz).
- Live check of `Listener` on the real source: frames flow, `stop()` leaves no process.

## Pending (needs the user and the guitar)
- Task 1 dry/wet comparison (record a note on a clean vs delay+reverb preset).
- Task 9 hardware acceptance: A string = La 2 within +-3 c vs a tuner, >= 10 updates/s, E2/E6 read right, each exercise once, `pgrep -f "pw-record --raw --target gp200_stereo_clean"` empty on the Presets tab / minimised / after quit, CPU <= 10 %.
- Behaviour checks of the spec "with the guitar into the pedal" (one pluck = one judged note, held note not judged for the next question, tracker thresholds on a real guitar: stable 3 hops +-40 c, onset 6 dB, floor 0.004 RMS).

## User feedback round (2026-12-01)
- Bug: a ringing string re-fired as a new (wrong) note when its detected pitch drifted. `NoteTracker` now fires only after
  an onset (new pluck); the "changed note without onset" path is gone (no legato detection, fine for the neck exercises).
  `Onset` history starts at silence so the very first pluck also counts. Test: `test_ringing_pitch_drift_does_not_refire`.
- Feature: "Cuerdas" picker (6ª..1ª toggles, at least one on, saved in `meta.strings`). All three exercises draw only from
  the selected strings; exercise 2 walks the selected strings low → high. Component `qml/StringPicker.qml`; compact row
  tightened to fit 880 px. Test: `test_string_selection`.
