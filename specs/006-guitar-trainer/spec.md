# 006 — Guitar trainer (phase 1: neck notes)

Status: **draft, waiting for the user's OK**. Plan: `~/.claude/plans/vale-en-este-proyecto-replicated-tower-of-081c9476-b55d-49d3-9119-8eb0e2219d9c.md`.

## Problem
The user is an intermediate player (knows chords and some scales) who does not master the neck: finding
a given note on a given string, or all places where a note lives, is slow. The app already hears the
guitar (the pedal's USB audio is the PipeWire source `gp200_stereo_clean`) but does nothing with it.
Learning needs a loop of *ask → play → app hears it → right/wrong → next*, weighted towards what the user
gets wrong.

## Goal (phase 1)
1. **`app/audio.py`**: the app's one audio layer. Reads `gp200_stereo_clean` through `pw-record` in a
   `QProcess`; pure numpy DSP: YIN pitch → note + octave + cents, onset detection, 12-bin chroma and
   `chord_match(chroma, root, quality)` (built and tested now, used by the chords phase); a note tracker
   that turns frames into one "played" event per plucked note. 004 phase 3 (meter/tuner) reuses it later.
2. **"Aprender" tab** (third tab in the top bar): a fretboard of the user's guitar (6 strings, standard
   tuning, 24 frets: Ibanez AZ24S1F), an exercise card and a live readout ("Suena: La 2 +4 c").
3. **Three neck-note exercises**:
   - **Nota en cuerda**: "Toca Sol en la 3ª cuerda". Any Sol on that string inside the zone is right; the
     octave heard tells which fret, and that fret lights up.
   - **Todas las notas**: "Encuentra todas las Sol", string by string (6ª → 1ª); on each string every
     Sol in the zone must be played (any order). The string is known, so pitch → exact fret.
   - **Punto en el mástil**: a dot lights at (string, fret); play it. Checked by exact pitch (the same
     pitch on another string also counts; the app cannot hear which string — said in the help line).
   Each question has a running timer, right/wrong feedback, "Saltar" and "Parar". Questions are drawn
   with a weight so weak and unseen positions come up more often; the same position never twice in a row.
4. **Progress** in `~/.local/share/gp200/trainer.json` (per position: hits, misses, time of hits, last
   seen; best streak; last settings), shown as a heat map on the same fretboard plus the three weakest
   positions in words.

## Later phases (named only, not built here)
- **6B Oído**: the app plays a note or interval with `pw-play`, you find it on the neck.
- **6C Acordes**: "Toca Lam" — verified with `chord_match` against the asked chord (not free recognition).
- **6D Técnicas**: bend to target (cents curve), vibrato width/rate, timing against a metronome, scales at BPM.

## Out of scope
- Writing anything to the pedal (the trainer never talks MIDI; `Pedal` is untouched).
- Free chord/polyphonic recognition; string identification by timbre; alternate tunings; left-handed view;
  bass; 7 strings.
- Audio output of any kind (that is 6B), recording to disk, the 004 meter/tuner UI.
- Rendered (Blender) neck art: the fretboard is QML-drawn from tokens in phase 1.
- Sync of progress anywhere other than the local JSON file.

## Acceptance criteria

### Screenshots (`specs/006-guitar-trainer/shots/`, offscreen with a fake listener fed synthetic audio)
- **T1-idle.png** (1440×900, empty `trainer.json`): "Aprender" tab active; left rail with the three
  exercises, zone and notes switches, the later phases listed dim and disabled ("Pronto"); fretboard
  6×(0..24) with inlays at 3 5 7 9 12(double) 15 17 19 21 24(double); frets 13–24 dimmed (zone "Hasta
  el 12"); card shows "Elige un ejercicio" and "Empezar" disabled until one is chosen; readout "Toca una
  nota" dim.
- **T2-string.png**: exercise 1 running (no accidental asked): card "Toca **Sol** en la **3ª** cuerda", timer "1,8 s", string 3
  highlighted on the neck, readout "Suena: Sol 3  +2 c" with the cents strip; counters Aciertos 4, Fallos 1,
  Racha 3 shown as three separate labelled numbers.
- **T3-every.png**: exercise 2 half done: strings 6–4 done (their Sol dots filled with a check), string 3
  active (outlined), counter "Cuerda 3ª: 1 de 2".
- **T3b-flat.png**: exercise 1 asking "Toca **Solb** en la **4ª** cuerda" (letter "Gb" underneath); playing F# is judged right; readout "Suena: Fa# / Solb 3".
- **T4-dot.png**: exercise 3: one pulsing accent dot at (5ª, 7), no name shown until answered.
- **T5-wrong.png**: after a wrong note: card shows "Has tocado La 3, era Sol 3" in `danger` with the
  error glyph; the asked position stays highlighted; the question is still open.
- **T6-noaudio.png**: `pw-record` missing/failing: readout "Sin audio" in `dim` + "Reintentar"; "Empezar"
  disabled with tooltip "Sin audio: no se puede comprobar lo que tocas"; progress still browsable.
- **T7-progress.png**: progress view with a filled `trainer.json`: positions tinted `ok`→`danger` by
  accuracy, opacity by attempts, unseen ones as empty outlines; side list "Más flojas" with 3 entries
  ("Fa en la 2ª, traste 6: 1 de 4").
- **T8-compact.png** (880×600): rail collapses to a row of controls above the card; fretboard scrolls
  horizontally if needed; nothing overlaps.
- **T9-done.png**: exercise 2 finished: "Todas las Sol en 48 s" with best-streak line.

### Behaviour (with the guitar into the pedal)
- Open A string: readout "La 2" (A2, 110 Hz) within ±3 cents of a reference tuner; it updates ≥ 10×/s.
  Low E reads Mi 2 (E2), 24th fret high e reads Mi 6 (E6); nothing reads below 70 Hz or above 1400 Hz.
- One pluck = one judged note: a sustained note is not judged again; a new pluck of the same note is.
  A note held from the previous question is not judged for the new one.
- Notes with an accidental are asked as sharp or flat at random (each spelling ≥ 30 % over 100 draws, unit test); enharmonics are judged equal.
- If task 1 found the source wet, the readout shows the clean-preset hint (T6b-wethint.png); if dry, the hint never shows.
- Exercise 1/3: the right note marks a hit and moves on after 600 ms; a wrong note shows the T5 message,
  counts one miss for that question (only the first wrong one), and waits. "Saltar" (Espacio) = miss.
- Exercise 2: each string accepts only its own Sol positions in the zone; a Sol on the wrong octave for
  that string or another note shows the wrong message; the string finishes when all its positions are hit.
- After 20 answers in exercise 3 with half of them deliberately missed on one position, that position is
  drawn at least twice as often as an untouched seen one (checked by the unit test of the draw, and
  observed by hand).
- `trainer.json` is written after every answer (atomic, same pattern as `chats.json`); a corrupt file is
  moved to `trainer.json.bad` and the trainer starts empty.
- `pw-record` runs only while the window is visible, not minimised **and** the "Aprender" tab is shown:
  switching to "Presets" or minimising stops it within 1 s (`pgrep -f "pw-record --target
  gp200_stereo_clean"` empty); returning restarts it; no orphan after quitting.
- With audio on and an exercise running: ≤ 10 % of one core (`top`), UI never stalls (DSP per hop < 5 ms,
  measured by `tests/test_audio.py`).
- Writing a preset from the "Presets" tab while the trainer was open does not affect the trainer and vice versa.

### Tests
- `tests/test_audio.py`: synthetic tones with 5 harmonics + noise, E2..E6 (every semitone), YIN within
  ±3 cents; onset of a pluck found within ±25 ms; held tone = one event; `chroma` + `chord_match` on
  synthesized Am, C, E, G7: the asked chord scores highest and beats the closest wrong chord (C vs Am,
  E vs Em) by ≥ 0.15; silence → no pitch.
- `tests/test_trainer.py`: `note_at`, positions per zone/notes filter, exercise 1/2/3 judging tables,
  weighted draw (statistical, fixed seed), store round-trip + corrupt file.
- `tests/test_app.py`: Main.qml still loads with no warnings; the new tokens parse.
- All existing tests stay green: `python3 -m unittest discover tests`.

### Must not change
- `bin/gp200`, `app/model.py` (`Pedal`, `Workbench`), `app/chat.py` behaviour and signals; the Presets and
  Chat general tabs (look and behaviour); Ctrl+1/Ctrl+2/Ctrl+S/Ctrl+B/Ctrl+J.
- No MIDI traffic from anything in this spec. The CLI stays stdlib only.

## Constitution change
One wording change, no new rule: the Audio line says "(from phase 3)" (of 004); it becomes "(from spec
006)", and gains "only while a view that uses audio is shown" (trainer now, tuner/meter later). Everything
else in that rule (fixed argument list, visible window only, never to disk, "Sin audio" inline, numpy as
app dependency) is already as needed.

## Roadmap / docs (implementer)
`CLAUDE.md` roadmap: 006 is built before 004 phase 3 and 005; 006 creates `app/audio.py`, which 004 phase
3 reuses. `specs/004-pedalboard/spec.md` line "006 … reuses this spec's `app/audio.py`" flipped. Project
`mapa/Mapa gp200.md`: "Aprender" tab line.

## Decisions (user answers, 2026-11-26)
- D1 Names: solfège big ("Sol") with the letter small underneath ("G"); octaves in scientific numbering
  (low E = Mi 2, open A = La 2).
- D2 Accidentals: both spellings. Asked notes with an accidental use a random spelling ("Fa#" or "Solb")
  so both are learned; judging is by pitch, so enharmonics are equal. The readout shows both
  ("Fa# / Solb"); the letter line too ("F# / Gb").
- D3 Whether `gp200_stereo_clean` carries the preset's effects is checked in task 1 (short recording,
  dry vs wet preset; result in `notes.md`). If it is wet, the trainer shows the hint
  "Para practicar, usa un preset limpio (sin delay ni reverb)." under the readout.
- D4 Listening starts automatically when the "Aprender" tab is shown (no "Escuchar" button).
- D5 24 frets confirmed.
