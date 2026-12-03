CHANGES

# 006 guitar trainer: review (round 2)

Reviewer: gp200-reviewer. Scope: working tree vs `spec.md`, `design.md`, `notes.md`, `constitution.md`. Pending items (dry/wet, task 9 on-guitar acceptance, threshold tuning, docs) are not counted.
No MIDI was sent and the pedal was not touched. Nothing was edited; this file is the only artifact written.

## Round 2 summary
All seven round-1 failures are fixed. One new should-fix found while checking F4: an unguarded slot in `audio.py` (R1, one line). Verdict stays CHANGES until R1 is in.

## Checks run (round 2)
- `python3 -m unittest discover tests`: 81 tests, OK (round 1: 79 tests, 1 failure).
- Stop during the pactl pre-check, and stop while pw-record runs (`Listener` with real `pactl` and `pw-record`, offscreen): state `off`, no traceback, no `pw-record` left afterwards (`pgrep -x pw-record` empty).
- Screenshots viewed: T1, T2, T3, T3b, T4, T5, T6, T6b, T7, T8, T9. All shots were re-rendered by the implementer; I did not re-render them.

## Round-1 failures: status

| ID | Fix | Result | Evidence |
|---|---|---|---|
| F1 full suite fails | QGuiApplication moved into `setUpModule` | pass | Full discover: 81 tests OK. |
| F2 G7 margin and highest check | `chord_match` out-of-chord weight 1.0; G7 compared against G (`tests/test_audio.py:86`) | pass | `test_asked_chord_wins` (lines 88-95) now asserts margin >0.15 and "asked is highest" for all four chords, including G7 (no threshold exception). Test passes, so Am, C and E are not regressed: the same test covers them with the same assertions. |
| F3 valid JSON, wrong shape, crash | `Trainer._valid` (`app/trainer.py:111-117`) checks key format and types; invalid moves to `.bad` (`trainer.py:92-97`) | pass with note | Code path present. Existing tests cover unreadable and malformed JSON (`tests/test_trainer.py:143-155`), but no test uses valid JSON with a bad key. See R2. |
| F4 UI thread blocked up to 1 s | `_kill` no longer waits: SIGKILL, `deleteLater` on `finished` (`audio.py:203-213`) | pass with R1 | No `waitForFinished` left. `blockSignals` was removed, so `finished` now fires after kill. `_checked` guards with `if not self.pre` (`audio.py:185`). `_read` does not (R1). |
| F5 pactl pre-check without watchdog | `self.dog.start()` after the pactl start (`audio.py:180`) | pass | Code read. |
| F6 done state lacks found positions | `done_found` set in `_finish_every` (`trainer.py:315`), shown via `bridge.py:432` | pass | `shots/T9-done.png`: all seven Sol positions in zone are filled with check marks. |
| F7 exercise 2 wrong-note attribution | one miss per question, on the first position still to find, at the wrong note (`trainer.py:274-282`) | pass | Code read. `next()` cannot raise: `on_played` returns early after the last find because `running` is false. |

## New findings (round 2)

**R1. Unguarded slot in the stop path (should fix, one line).**
`app/audio.py:220-222`: `_read` calls `self.proc.readAllStandardOutput()` with no `if not self.proc` guard. Since F4 the `readyRead` connection is no longer blocked before the kill, so a queued `readyRead` delivered after `_kill` would raise `AttributeError` in a slot. My runs did not reproduce it (timing-dependent), but it sits on the exact path F4 changed (tab switch, minimise, quit). Expected: `if not self.proc: return` at the top of `_read`, as `_checked` already does.

**R2. Missing test for valid-JSON bad shape (minor).**
The F3 path (`trainer.py:92-97`) has no test. Expected: one test in `tests/test_trainer.py` that writes `{"pos": {"x": {"hit": 1, "miss": 1}}, "meta": {}}` and asserts the file moves to `.bad` and the trainer starts empty.

## Screenshots (round 2)

| Shot | Result | Evidence |
|---|---|---|
| T2-string | pass | Card "Toca Sol en la 3ª cuerda", timer 1,8 s, 3ª string highlighted, readout "Sol 3 +2 c" with cents strip, counters 4 / 1 / 3 as separate labelled numbers. |
| T3-every | pass | Strings 6, 5 and 4 done (their Sol positions carry check marks: (6,3), (5,10), (4,5)). String 3 is the active line. "Cuerda 3ª: 1 de 2" matches the two Sol positions on that string in zone (frets 0 and 12). |
| T6-noaudio | pass, check token | Readout shows "Sin audio" with Reintentar, Empezar disabled, progress still browsable, no "Escuchando" in the top bar. The "Sin audio" text looks as bright as the "Suena" label rather than `dim`; confirm the colour token is `dim`. Not a failure on its own. |
| T7-progress | pass | Heat map with accuracy % in the dots, opacity by attempts, unseen positions as empty outlines. "Más flojas" lists three entries in the spec format ("Mi en la 5ª, traste 7: 0 de 3"). "Borrar progreso" present. |
| T9-done | pass | Summary "Todas las Sol en 48 s. 11 de 12 a la primera. Mejor racha 9"; found positions shown `ok` (F6). |

Earlier shots (round 1 review, still valid after re-render): T1, T3b, T4, T5, T6b pass; T8 pass with the neck clipped at the bottom edge until scrolled (suggestion S2).

## Constitution rules (round 2)
- Constitution rules checked in round 1 still hold. The only new code in the stop path is R1.
- Blocking calls: none left on the UI thread from `audio.py` (F4 fixed).
- Subprocess argument lists: unchanged, fixed lists only.
- Tokens: unchanged, no loose hex in QML.

## Suggestions (taste, not blocking)
- S2. Compact layout (T8): the neck is clipped at the window bottom, so the 6ª string shows only after scrolling. A smaller neck height at 600 px would show all six strings.
- S3. `Trainer.changed` fires at 10 Hz while an exercise runs; emit only on state changes if that is enough.
- S4. Exercise 2 picks a new pitch class each round; if one note per run was intended (T9 "Todas las Sol"), pick the note once per run.

## Pending (not counted)
Dry/wet check (task 1), task 9 on-guitar acceptance, threshold tuning, docs (CLAUDE.md, mapa, 004 spec line).

## Verdict
CHANGES. Blocking: R1 (one-line guard in `app/audio.py:_read`). R2 is a test gap and should go in the same round. Once R1 is in and the suite stays green, this can be APPROVED without another full review.
