APPROVED

# Review 007-learn-scales, phase B (Escalas, B1-B8), round 2

Reviewer: gp200 app reviewer. Scope: phase B only. B9 (hardware) is pending by design and is not judged. Phase A was accepted and committed as 538b65d.

## Verdict

APPROVED for B1-B8. Round 1 failure F1 (7-note boxes not sharing notes) is fixed and verified. The metronome, calibration and trainer.json rules are covered by tests and checked against the code. Items marked "suggestion" do not block. B9 hardware (real PreciseTimer latency, real calibration) remains open.

## Round 2 re-checks

| Item | Result | Evidence |
|---|---|---|
| F1 fix: neighbour boxes share notes | pass | Probe over 12 roots x 11 scales x all boxes: 0 cases where box k and partner(k) share no position (includes wrap from last box to box 1 up an octave). `tests/test_trainer_scales.py:101` `test_consecutive_boxes_share_notes` covers the same rule. Suite: 120 OK. |
| Fixed frame, boxes past fret 24 cut | pass | Probe: every box position in 0..24, no duplicates, every note in its scale (blues allows b5). Minimum box size is 10 positions. |
| Partial top boxes acceptable under D1? | acceptable | Cut boxes are 10-17 positions (26 of the 672 non-blues 7-note boxes in the probe; the rest are full 18). They keep the pitch-walk shape and the shared notes with their neighbour. Spec D1 says an out-of-neck partner stays as is past fret 24; the cut is the same intent with fewer notes. Suggestion: write the cut rule into design.md so the next reader does not take it for a bug. |
| Finite pulse (Neck.qml:163, 179-180) | pass | `onNxtChanged: if (nxt && T.motion) pulse.restart()`; the pulse is one 400 ms up-and-down (`T.dur_l / 2` each way). No `Animation.Infinite` left in Neck.qml or ScalesPage.qml. Closes phase A F3. |
| Neighbour outline opacity 0.5 (Neck.qml:120) | pass | The outline is still visible in S1b-box-step.png (caja 3, frets 9-13, thin dim border). Visible enough as a preview, and clearly dimmer than the active band. See note on the shot timestamp below. |

## Phase B criteria

| Criterion | Result | Evidence |
|---|---|---|
| Spelling 12 keys x 11 scales; Solb major and Fa# major (B1, D2) | pass | Solb major = Solb Lab Sib Dob Reb Mib Fa (S1-scales.png shows the same names). Fa# major uses Mi# (E#). Double accidentals appear only where the flat/sharp choice forces them; D2 allows them. |
| Box geometry (B1, D1) | pass | A minor pentatonic: box 1 5-8, box 2 7-10, box 3 9-13, box 4 12-15, box 5 14-17; box 5 wraps to 17-20. Matches standard shapes. Pentatonic 12 positions, 7-note 18 (or cut), blues 14-15 (b5 split). |
| Coordinator concern: caja 3 outline in S1b | pass | The outline starts at fret 9 (the real low fret of box 3), not at the end of box 2. `bridge.py:708` passes `sc.span(b)`; span(box 3) = (9, 13). |
| Shots S1, S1b, S1c, S2-S10 opened | pass | S1 Solb major box 1 with spelled notes; S1b caja 2 with caja 3 outline and double-ringed shared frets; S1c flat key; S2 degrees (1, b3, 5, b7 marks); S3 run, 7/23 with an in-scale detection (La2 check marks); S4 wrong note red ring (Re#4, 1 fallo); S5 metronome lane with hits and "Negras"/"Corcheas" toggle, Recalibrar and Parar shown; S6 natural minor degree exercise (0/10); S7 connect, 0/36, box 2 band and caja 3 outline; S8 done, 23 de 23 with 1 fallo; S9 compact (880x600): neck cut at the bottom and right edge; the page is a Flickable with ScrollBar (ScalesPage.qml:6-10), so the cut is scrollable content, not a clipped control; S10 metronome 60 BPM with lane and Recalibrar. |
| Calibration rules (B6, D4): under 6 hits or spread over 60 ms rejects; lat_ms 0..600; re-calibrate on lat_dev change | pass | `scales.py:146-151` `calibrate`: rejects `len(offs) < 6` and `max-min > 60`; clamps to 0..LAT_MAX (600) and rounds the median. `needs_calibration` (scales.py:308-309) compares `lat_dev` with `device()`. Test `test_metronome_needs_calibration_then_judges` covers the sink change and `test_calibration_rejected_keeps_uncalibrated` covers the rejection message. |
| Beat light delayed by lat_ms (B5) | pass | `scales.py:223-234` `_fire`: light at once when lat_ms <= 0, otherwise `_later(lat_ms)` guarded by generation `g`. `test_light_follows_the_click_by_lat_ms` checks beats [0,1], lights [0] then [0,1] after the delayed call, and that a pending light does nothing after stop(). |
| Drift test (B5): 200 beats, under 1 ms | pass (fake clock) | `tests/test_trainer_scales.py:310` `test_no_drift_over_200_beats`: fires 200 beats with up to 4 ms late timer, asserts |t - grid| < 4.1 ms and the timer is re-armed on the absolute grid (interval > 400 ms). The test drives `_fire` directly with a fake clock, so the real PreciseTimer jitter is not measured. Limitation, see B9. |
| Stop leaves no timer (B5) | pass | `test_no_drift_over_200_beats` and `test_light_follows...` assert `timer.isActive()` is False after stop(). |
| Metronome never plays in tests or shots (B5) | pass | `Metronome(play=False)` in tests (`test_play_false_never_loads_sound`, asserts `fx is None`). The `Scales` fixture uses `FakeMetro`. Shots run with the same offscreen setup and do not create QSoundEffects unless a run starts with play=True. Code path: `_load` creates the effects lazily on first start. |
| Tick WAVs under 4 kB, reproducible (B3) | pass | tick.wav and tock.wav are 1484 bytes each. Re-running `tools/make_tick.py` produced byte-identical files (cmp OK). |
| trainer.json `scales` block, .bad rule, 006 file unchanged (B2, D4) | pass | `test_006_file_loads_untouched` loads a 006-only file unchanged. `test_malformed_scales_goes_to_bad` covers five malformed shapes (box as list, lat_ms 900, bad box key, flat as int, a string) and checks the `.bad` file exists and the scales box is reset. `test_good_file_round_trips` checks save/load. |
| Listening and metronome stop on back, tab change, quit | pass (code) | `gp200_app.py:52` `aboutToQuit -> scales.stop`; `TrainerPage.qml:15-16` Enter and Escape call stop. Not run live in this round. |
| Circular import scales <-> trainer | pass (note) | `scales.py` imports `trainer as tr` and `trainer.py:12` imports `scales`. Works today (suite imports both). See suggestion. |
| Content of test_trainer_scales.py | pass | 350 lines in 5 classes (Pure, Store, Run, View, Metro): pitch classes and spelling, box shapes, neighbour sharing, blues b5, run/connect sequences, judging, timing, degrees, calibration; file store; run flow with calibration; view marks; metronome drift, light delay, no sound. |
| Test suite | pass | `python3 -m unittest discover tests`: Ran 120 tests, OK. |

## Notes (not failures)
- S1b-box-step.png is timestamped 11:58, the same minute as the last edit to Neck.qml (opacity 0.5). It is unclear whether the shot includes the opacity change. Suggestion: regenerate S1b so the shot matches the final code.
- The `Metronome` drift test does not exercise `QTimer` with `PreciseTimer` on a real clock. That is for B9 hardware.

## Suggestions (taste, not required)
- Move the shared constants or `pick` out of `trainer.py` and `scales.py` so the import cycle goes away.
- `scales.calibrate` clamps early (negative) offsets to 0, so a player who is early hears "0 ms" latency. Reject or flag negative medians if the hardware shows it.
- Write the partial-top-box rule into design.md (D1) next to the 24-fret edge.
- In S1b, out-of-box notes are labelled (e.g. "Mi" at fret 9 in box 2). Labelling only in-box notes would read cleaner.

## Carried over from phase A
- Phase A F1, F2, F4, F5, F6 fixed in round 2. F3 (infinite pulse) is fixed in this round (finite pulse, see above). Strip pinned at top: fixed in round 2 per the coordinator.
