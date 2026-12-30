# Tests

All 59 automated tests passed on the final code.

| Suite | Command | Tests |
| --- | --- | ---: |
| Simulation | `node --test test/sim.test.mjs` | 34 |
| CPU and replay | `node --test test/ai.test.mjs` | 8 |
| Shipped assets | `node --test test/assets.test.mjs` | 6 |
| Browser | `node --test test/ui.test.mjs` | 9 |
| Touch, emulated Pixel 7 | `node --test test/touch.test.mjs` | 2 |

The first three need only Node. The last two also need Playwright with Chromium.

## What the brief asked to be tested

| Asked for | How it is covered |
| --- | --- |
| 100 repeated attacks | One hundred attacks per fighter: no stuck state, no endless combo, no drift |
| Corners | Knockback over the open rim loses the round, the wall bounces, nobody leaves the ring by walking, dashing or attacking |
| Misses, blocks | Every grounded normal, in all six pairings and both directions: it connects up close, misses across the stage, and can be blocked |
| Parries | A late guard tap staggers the attacker, holding guard does not |
| Supers | The paired animation starts only on a clean hit, never on guard or a miss |
| Simultaneous hits | Both land and trade |
| Combos | All sixteen listed routes link on all three opponents |
| Controller reconnect | Unplugging mid-fight pauses, plugging back in resumes on the same side (simulated controllers) |
| Repeated menu transitions | Forty round trips leave scene objects, geometries and textures unchanged |
| All six pairings | Each plays a full match to the results, a rematch, and a replay that reaches the same ending |
| Performance | See [PERFORMANCE.md](PERFORMANCE.md) |

Also covered: throws and their escape, high and low guard, each fighter's own systems, exact replay from recorded inputs, twelve random-input matches, options, and training tools.

## Animation, counted

`assets.test.mjs` compares every clip with every earlier clip and its mirror image, at twelve moments, over all body joints. Clips that differ by more than 3° per joint on average count as distinct.

| | Clips | Distinct |
| --- | ---: | ---: |
| Outlaw | 44 | 44 |
| Ronin | 45 | 44 |
| Hunter | 45 | 44 |
| Tempest | 47 | 46 |

Of these, 24 to 27 per fighter were posed individually. The rest are four walk cycles, an idle, and ten reactions and jumps that share one performance, solved separately for each body, weight and guard.

## Balance

384 matches between CPU fighters, half at Normal and half at Hard, sides swapped every other match:

| | v Ronin | v Hunter | v Tempest | Overall |
| --- | ---: | ---: | ---: | ---: |
| Outlaw | 33 : 31 | 31 : 33 | 36 : 28 | 52% |
| Ronin | | 35 : 29 | 39 : 25 | 55% |
| Hunter | | | 34 : 30 | 50% |
| Tempest | | | | 43% |

Rounds last about 30 seconds. Roughly 40 to 45% end in a ring-out. This says how the CPU fares, not how people will.

## Blender files

`blender/pipeline/deliver_check.py` opens each delivered file and compares it with what the game plays.

| | Actions | Body joints, worst error | Cloth joints, worst error | Switching to IK moves joints |
| --- | ---: | ---: | ---: | ---: |
| Ronin | 45 | 0.76 mm | 4.2 mm | 0.0 mm |
| Outlaw | 44 | 0.79 mm | 0.3 mm | 0.0 mm |
| Hunter | 45 | 0.78 mm | 1.7 mm | 0.0 mm |
| Tempest | 47 | 0.82 mm | 5.5 mm | 0.0 mm |

`from_blend.py --check` makes the trip back: every clip returns within 0.01° per joint.

## Critique log

Each pass looked at frames from real matches, listed what was wrong, and fixed it.

**Pass 1, first playable.** Trouser legs left the shin. Lunges ran into the opponent. The ink outline swallowed the sword. Trails looked like flags. The picture was too dark, and airborne fighters went behind the health bars.

**Pass 2, presentation.** Bench shots were murky. Knockout and victory cameras cut heads off. Splashes looked like dandelions, and wet silk was streaky. The Dragon Stroke became ink on paper.

**Pass 3, supers, walls and ring-outs.** The camera looked through the scaffold. Fighters knocked off the stage never actually fell, because gravity stopped at stage level. The katana was modelled inside out, so it drew black. A match could hang if the winner was lying down at the end.

**Pass 4, anatomy and cloth.** The biggest one, found by measuring the clips rather than watching them.
- One sign error had turned every free hand 180° on the wrist, in every clip.
- Elbows, knees and wrists flipped for a single frame in 252 places across 68 clips. The solver now settles limb roll over a whole clip, and the count is zero.
- Walk cycles dropped the hips up to 36 cm once per step.
- A trouser hem shook 10 mm a frame while the Ronin stood still.
- Fighters stood nearly inside each other. They now keep 20 cm more between them.
- Super cameras now pick the side with room, and the opponent leaves the portrait.
- Replay shots change side when the set is in the way.

After pass 4 the tests gained checks for limb flips, walk height, model winding and missing sounds, so these faults cannot come back unnoticed.
