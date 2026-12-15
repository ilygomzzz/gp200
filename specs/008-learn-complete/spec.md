# 008 — Learn: chords, ear, technique, harmony, daily session

Status: **go-ahead given by the user 2026-12-15** ("ponte a desarrollar todo"), so there was no per-phase design OK.
Context: `../ROADMAP.md`. Builds on 006 (audio, trainer) and 007 (map, scales, metronome, calibration).

## Design
- **One drill contract, one page.** `drills.Drill` (settings, weighted draw, stats, run state, calibration, summary) with one
  subclass per lesson; `bridge.DrillView` adapts the open one; `qml/DrillPage.qml` draws any of them (strip of options,
  exercise picker, card, dial, neck, timing lane). Mástil and Escalas keep their pages.
- Store: `trainer.json` gains one block per lesson, `{"meta": {...}, "stat": {key: {hit, miss, ms, last, best}}}`; wrong shape =
  the whole file goes to `.bad`, as today.
- Audio in: `Listener` adds `struck(lag)` per pluck/strum and `chord(strength[12], lag)` 250 ms after it.
- Audio out: `synth.Player` (QAudioSink from memory). Never plays while the window or the page is hidden.

## A. Acordes
1. **Toca el acorde**: name asked, shape shown or hidden; right = every note of the shape rings and no foreign one is stronger.
   Wrong says which note is missing or foreign.
2. **Nota a nota**: the shape string by string, exact pitch.
3. **Cambios en 1 minuto**: two chords alternating for 60 s; counts the right ones, keeps the best.
4. **Progresión**: one chord per bar with the click; right chord and on the beat.
Sets: abiertos, cejillas, séptimas, quintas, tríadas.

## B. Oído
1. **Nota**, 2. **Intervalo**, 3. **Frase** (3-5 notes of a pentatonic): heard, then played back on the guitar. 4. **Tipo de acorde**:
   answered with buttons. "Repetir" plays it again. The app ignores the guitar while it is sounding.

## C. Técnicas
1. **Bends**: half, whole, one and a half tones; 300 ms within +-20 c. 2. **Vibrato**: rate, width, evenness over 2 s.
3. **Ritmo**: figures against the click, any sound. 4. **Velocidad**: 1-2-3-4 pattern; +5 BPM when clean and on time, -5 when not.

## D. Componer
1. **Acordes del tono**: "el V de Sol" → play it. 2. **Improvisar**: looped backing, neck shows scale and current chord tones, score =
   share of notes in the scale / in the chord. 3. **Nota objetivo**: land on the third of each chord when it changes.
Progressions: common presets plus your own, built with degree buttons.

## E. Hoy
A session of 4 blocks on the map (weakest lesson first, never-tried ones included), 4 minutes each, days in a row and minutes.

## Acceptance
- Unit tests for every judge and for the store; chord check on synthetic strums: >= 95 % right ones accepted over several timbres.
- QML loads with no warnings on every lesson; shots of every lesson in `shots/`.
- Nothing here talks MIDI. No audio input is written to disk.

## Out of scope
String identification, legato, tabs, recording, sharing.
