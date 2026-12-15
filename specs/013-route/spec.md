# 013 Ruta: what to learn, in order

Request (user, 2026-12-15): a roadmap to learn little by little, and what to look at next.
Written inline in one session, no designer/reviewer agents.

## What it does
- `app/path.py`: 31 steps in 6 stages (Situarte, Entender los acordes, Moverte por el mástil, Entender las tonalidades, Tocar con música, Más color y soltura). Stages mix lessons on purpose.
- A step = a lesson exercise with its settings, one sentence on why, and a goal. Opening it sets everything up; theory and chord-change steps link to their explanation page.
- Progress is **read from the stats the lessons already keep**, so earlier practice counts. Goals: 3 tries and 80 % right per item (`drills.known`), a clean scale box, a tempo, or a finished run.
- Nothing is locked. "Ya me lo sé" skips a step and can be undone; those ids are the only new stored data (`trainer.json` → `path.known`).
- Map: the next step with "Empezar" and "Ver la ruta". In a lesson opened from the route, a bar shows the count and offers "Siguiente paso" once done. The daily session replaces the bar.
- Keys in the list: up/down, Intro starts, Esc or Retroceso back to the map.

## Invariant (tested for every step)
Each step opens an exercise that really asks for the items it counts, and enough of them to finish it (`tests/test_path.py`).

## Pending with the guitar
- [ ] The goals feel right: not finished too early, not stuck for days.
- [ ] The order makes sense to the learner.
