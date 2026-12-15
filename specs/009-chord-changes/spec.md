# 009 Transformar and Teoría

Request (user, 2026-12-15): many more exercises; e.g. "you give me a chord and I must work out how to make it minor, or add a 7 or a 9", with an explanation tab for when they don't know.
Written inline in one session, no designer/reviewer agents.

## Transformar (`app/build.py`)
- 19 changes in 4 groups (basic, sevenths, ninths, altered). Invariant: each change brings **exactly one new note**, so one sentence explains it.
- Exercises: strum the changed chord (any shape) / play only the new note / build the chord note by note / name a shape.
- "No sé hacerlo (H)": rule, notes and shape of the answer in place; counts as a miss, so the change comes back.
- "Explicación": any change from any root: rule, what it is for, notes or degrees on the neck, listen to both chords.
- The natural 5th may be left out of chords of four notes or more.

## Teoría (`app/theory.py`)
- Play an interval, name an interval, play the notes of a key, name the chords of a key; explanation tab with 17 topics.

## Shared
- `Drill.READ` = the exercise that is an explanation page (last one): never runs, the daily session skips it. `Drill.body()` = text under the chips.
- The lesson map has eight stations, 4 x 2.

## Measured (synthetic strums only)
- Changed chord accepted 167/168; starting chord wrongly accepted as the changed one 0/168.

## Pending with the guitar
- [ ] Five-note chords (9, maj9, m9, 7#9) strummed right are accepted on real strings.
- [ ] A chord strummed without changing it says "de partida".
- [ ] The explanation texts are clear without knowing theory.
