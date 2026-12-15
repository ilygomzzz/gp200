# 008 notes

Spec and code were written inline in one session (no designer/implementer/reviewer agents), so there is no review.md.

## Measured (synthetic strings only)
- `chord_check` at 0.25: 420/420 strums accepted (every shape, 3 timbres); same root with another quality wrongly accepted 7.5 % (mostly an added 7th).
- Real `pw-record` capture: 131 frames in 3 s with signal, no error. No lesson has been played on the real guitar, and no synthesized sound has been listened to.
- Shots in `shots/` (1440x900, and `c-` = 1000x700): offscreen, silent fake microphone.

## Pending with the guitar
- [ ] Acordes: 10 open chords strummed right give >= 9 "bien"; leaving out a string names the missing note. If right ones fail, lower 0.25 in `audio.chord_check`. Try clean and crunch.
- [ ] Acordes, one-minute changes: every change counted once, at 30+ a minute.
- [ ] Ritmo: 16ths at 80 BPM and ringing strums give one hit each (`audio.NoteTracker.hit`).
- [ ] Bends / Vibrato: a bend that sounds right is accepted; "corto/pasado" matches the ear.
- [ ] Velocidad: a clean pass at a comfortable tempo goes up.
- [ ] Oído: the app's own sound is not taken as an answer (headset, then speakers).
- [ ] Componer: backing and click stay together. The backing is a `QAudioSink`, the click a `QSoundEffect`; calibration measures only the click.
- [ ] Hoy: the four blocks change by themselves after 4 minutes of playing.

## After the first try with the guitar (2026-12-15)
User: the notes in Oído are hard to catch, some bends are unreasonable (tone and a half on string 1), and in Escalas "there is only one box".
- Oído starts at the easiest level (Do Mi Sol / 4th, 5th, octave / 2 notes) and has slower notes. "Encuentra la nota" always plays Do first. The possible answers are marked on the neck under one hand, a wrong answer is played next to the right one, and Pista (H) narrows the options (counts as a miss). New meta keys (`nset`, `iset`, `plen`), so an old choice does not land on another level.
- Bends: `BEND_SPOTS` by size. Tone and a half only on string 3, frets 9-12, and only when chosen; a whole tone on string 1 only at fret 12.
- Escalas: the card says how many boxes there are and where this one is; after a run, a button goes on with the next box; the daily session opens the least played box. The neck fits 1000x700.
- [ ] To check with the guitar: is the easiest Oído level comfortable, and are the synthesized notes clear?

## Decisions
- Cosine chroma ranking (006) was unreliable, replaced by note decomposition against synthesized note templates.
- A chord passes on the pitch classes of the voicing shown, so C7 `x32310` does not ask for its fifth. Octaves and which string is dead are not judged.
- Notes are spelled inside their chord or key (`drills.note_in`): the third of Mi is Sol#.
- After a strong hit, the onset baseline holds its peak for 80 ms, so one strum is one hit.
