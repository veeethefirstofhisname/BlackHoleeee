# The rounds of the villagers

`core/gl_village.h` holds who walks where in the village. Its tables are not written by hand: they come from here.

1. `. env.sh` (folders), compile `grid.cpp` with the headers of `core/` and run it: it asks the solid world of the game, every 20 cm, how high the ground is and how much room there is, and writes `grid.bin`.
2. `village.in` is the plan in words: rounds, stops, seconds, movements, hours. Change people's days here.
3. `python plan.py` finds the ways over the grid, keeps them on streets and quay, away from the places of the story, lets people meet, and writes the tables of `gl_village.h`; `people.py` checks who comes too near to whom; `pic.py` draws the map.
4. `core/test/run.sh village company` afterwards.
