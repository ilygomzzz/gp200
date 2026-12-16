# 013 Ruta: what to learn, in order

Request (user, 2026-12-15): a roadmap to learn little by little, and what to look at next.
Written inline in one session, no designer/reviewer agents.

## What it does
- `app/path.py`: 37 steps in 6 stages, the last of each one a control (spec 014) (Situarte, Entender los acordes, Moverte por el mástil, Entender las tonalidades, Tocar con música, Más color y soltura). Stages mix lessons on purpose.
- A step = a lesson exercise with its settings, one sentence on why, and a goal. Opening it sets everything up; theory and chord-change steps link to their explanation page.
- Progress is **read from the stats the lessons already keep**, so earlier practice counts. Goals: 3 tries and 80 % right in the last 5 per item (`trainer.known`), a clean scale box, a tempo, or a finished run.
- Nothing is locked. "Ya me lo sé" skips a step and can be undone; those ids are the only new stored data (`trainer.json` → `path.known`).
- Map: the next step with "Empezar" and "Ver la ruta". In a lesson opened from the route, a bar shows the count and offers "Siguiente paso" once done. The daily session replaces the bar.
- Keys in the list: up/down, Intro starts, Esc or Retroceso back to the map.

## After first use (user, 2026-12-16)
- **Brushed strings counted as misses.** Anything over 0.004 RMS with a steady pitch was a note. Measured on the real signal: plucks peak at 0.08-0.2, handling noise between phrases at 0.02-0.055. `audio.NoteTracker` now wants an attack of at least 35 % of how hard the player usually plucks (learned from accepted notes, lowered 15 % by each rejected one, so a quieter preset is followed) that still rings at 30 % of its peak. Applies to every lesson that hears single notes.
- **Old misses never faded**: a note at 7 of 15 needed 25 right in a row. `known` now looks at the last 5 tries (`r` in each stat); stats from before use their totals until they have 3 new tries. The neck exercise asks the notes still to learn most.
- **Goal reached = next step, by itself**: `PathView._check` ends the run, the bar says what comes next for 4 s ("Quedarme aquí", "Ir ya") and the next step opens, not started. Starting again or leaving the lesson cancels it.

- **A step stopped after 10 questions** (chords step, same day): runs of the open step now go on until its goal (`Drill.more`, set by `PathView`); outside the route, or with other settings, a run is still `LEN` questions. Steps made of separate runs (scale boxes, pairs of chords) set up the next part by themselves.
- **The same chords came up again and again**: `Drill.draw` lowers a key each time the run asks it, unseen ones weigh as much as failed ones, and long lists (barre shapes) are learnt 8 at a time.
- **Brushes were judged as bad strums**: `NoteTracker.strum` applies the same loudness rule to chords. Rhythm hits (`struck`) are still every attack.

- **Rhythm heard nothing** (same day): `audio.Onset` wants the level to double, which never happens over ringing strings or with drive (1 of 20 synthetic strums heard), so the calibration never got its 6 hits. `audio.Attack` looks at how much of the spectrum is new instead (20 of 20; on the real signal attacks are 0.5-0.8, ringing 0-0.05) and feeds rhythm, calibration and chord looks. Single notes still use `Onset`. Calibration wants 5 hits that agree and forgives stray ones; the card counts the hits heard.
- **The chords step still had no end**: a string plucked while placing the fingers was a failed chord, and a chord that didn't come out kept asking for ever. Now a chord has 3 strums before it counts as a miss and is left for later, and a run of a step is at most 30 questions (`PathView.MAX`): then the route goes on ("este paso volverá a salir") and comes back to it afterwards. Reviewing a finished step also goes on after its run; it used to stop there.

## Invariant (tested for every step)
Each step opens an exercise that really asks for the items it counts, and enough of them to finish it (`tests/test_path.py`).

## Pending with the guitar
- [ ] The goals feel right: not finished too early, not stuck for days.
- [ ] Brushing the strings is ignored and soft but real notes still count (`NoteTracker.LOUD`), also on a clean preset.
- [ ] The order makes sense to the learner.
