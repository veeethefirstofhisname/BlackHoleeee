# Tests

All 69 automated tests passed on the final code.

| Suite | Command | Tests |
| --- | --- | ---: |
| Simulation | `node --test test/sim.test.mjs` | 34 |
| CPU and replay | `node --test test/ai.test.mjs` | 8 |
| Shipped assets | `node --test test/assets.test.mjs` | 8 |
| Browser | `node --test test/ui.test.mjs` | 14 |
| Touch, emulated Pixel 7 | `node --test test/touch.test.mjs` | 5 |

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

Also covered: held drawings, bodies staying out of each other in throws, throws and their escape, high and low guard, each fighter's own systems, exact replay from recorded inputs, twelve random-input matches, options, and training tools.

## Animation, counted

`assets.test.mjs` compares every clip with every earlier clip and its mirror image, at twelve moments, over all body joints. Clips that differ by more than 3° per joint on average count as distinct.

| | Clips | Distinct |
| --- | ---: | ---: |
| Outlaw | 44 | 39 |
| Ronin | 46 | 43 |
| Hunter | 46 | 43 |
| Tempest | 47 | 45 |

Of these, 24 to 27 per fighter were posed individually. The rest are four walk cycles, an idle, and ten reactions and jumps that share one performance, solved separately for each body, weight and guard.

## Arms and hands

`blender/pipeline/anim/audit.py` reads the shipped clips, not the solver that made them, and checks both arms in every frame against what a person can do. Share of arm poses outside each limit, before and after the rebuild:

| | Elbow over 148° | Wrist bent over 70° | Wrist tilted over 38° | Forearm rolled over 100° | Arm inside the body |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ronin | 3.6 → 0.0% | 48.1 → 0.0% | 78.0 → 0.2% | 12.5 → 0.6% | 38.4 → 0.1% |
| Outlaw | 6.4 → 0.3% | 0.0 → 0.0% | 0.0 → 0.0% | 4.7 → 0.1% | 2.3 → 0.2% |
| Hunter | 1.9 → 0.2% | 0.0 → 0.0% | 0.0 → 0.0% | 6.8 → 0.0% | 3.1 → 0.1% |
| Tempest | 0.2 → 0.0% | 0.0 → 0.0% | 0.0 → 0.0% | 8.9 → 0.0% | 4.7 → 0.0% |

It also follows the Ronin's blade. As each cut lands, the sharp edge points where the blade is going, within 31° in the worst case and under 20° in most. `assets.test.mjs` repeats the elbow and wrist part on every run.

## Balance

384 matches between CPU fighters, half at Normal and half at Hard, sides swapped every other match:

| | v Ronin | v Hunter | v Tempest | Overall |
| --- | ---: | ---: | ---: | ---: |
| Outlaw | 35 : 29 | 33 : 31 | 32 : 32 | 52% |
| Ronin | | 31 : 33 | 41 : 23 | 53% |
| Hunter | | | 26 : 38 | 47% |
| Tempest | | | | 48% |

Ronin against Tempest is the lopsided pairing. Changing how much damage either takes did not even it out, so it comes from reach and timing. Rounds last about 30 seconds. Roughly 40 to 50% end in a ring-out. This says how the CPU fares, not how people will.

## Blender files

`blender/pipeline/deliver_check.py` opens each delivered file and compares it with what the game plays.

| | Actions | Body joints, worst error | Cloth joints, worst error | Switching to IK moves joints |
| --- | ---: | ---: | ---: | ---: |
| Ronin | 46 | 0.75 mm | 3.3 mm | 0.0 mm |
| Outlaw | 44 | 0.82 mm | 0.2 mm | 0.0 mm |
| Hunter | 46 | 0.79 mm | 1.7 mm | 0.0 mm |
| Tempest | 47 | 0.81 mm | 4.9 mm | 0.0 mm |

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

**Pass 5, arms and hands.** The first person to look at the cast sheet said the Ronin looked crippled, and the measurements agreed. His wrists were folded past what a wrist can do in half of all frames, his left forearm ran through his belly, and both thumbs stuck out. The robe had hidden it.
- The arm solver now scores every way of holding the sword, with the best elbow for each, against the body, the elbow, the wrist and the forearm. Then it takes the best path through the whole clip.
- Fingers and thumbs are solved against the real handle, for each fighter's own hands.
- The Ronin has a proper two-handed guard, with a close guard he folds into when someone steps inside the sword. The second light cut, the launcher, the ink crescent, the counter thrust, the opening draw and the sheathing were staged again.
- His blade had been curving the wrong way, like a sickle. Its edge is now on the outside of the curve, and the scabbard fits it.
- The sword got no soft light, because it had been inside out when its shadows were baked, and thin edges carried broken surface directions. Both are repaired (`occlusion.py`, `tools/retex.mjs`).
- His ponytail no longer flips over the top of his head.
- The other three went through the same solver.

**Pass 6, costumes.** A dark patch on the Tempest's ribs led to a much bigger fault. On all four fighters the costume texture sheets were almost empty. A few slivers of cloth with no width had been scaled up to several metres, which squeezed everything visible into 0 to 2% of the sheet. The game had been showing average colours instead of cloth.
- Every piece is now placed at its true size, and the costume sheets are 59 to 64% filled. Pieces that crossed over themselves when laid flat are cut apart. A new test fails if a sheet is nearly empty or two patches share texels, and it does fail on the old models (`tools/sheetuse.mjs`).
- Sharp cloth showed tailoring faults that the blur had hidden. Belts had a step at each hip, where a missed measurement fell back to 10 cm. Robe and collars bulged through the sash, the Ronin's coat was crumpled down the back, and linings came through tight pleats. Belts now follow a taut outline, cloth that belongs under a belt goes under it, and folds lying on top of themselves are eased flat.
- Loose cloth is baked without whatever it only hangs over, so a skirt no longer leaves its shadow printed on the trousers.
- The game draws layers in dressing order, from trousers out to ribbons, so they stay in order in deep stances.
- Blender has no such drawing order, so there the cloth itself had to be right: sleeves lie over bracers, the sash holds the collar, and in the Ronin's file Shrinkwrap modifiers keep the fallen sleeve outside the coat. The READ ME in each file had promised such modifiers before any existed; now it says what is there.
- The Hunter's belly and rib plates were 1 mm apart and cut into each other when she bent. They now slide over one another.

**Pass 7, every move side by side.** The Guilty Gear talk named in the brief could finally be read, and the frame-skip slash did not survive the comparison. It was a black cut-out gliding past round blobs. Finding a fault that size in a signature move led to `dev/moves.html`, which plays every move of a fighter from real inputs and lays out six moments of each.
- The frame-skip slash is staged again: a held coil, three frames with nobody there, the old drawing left behind in red pencil, one dry brush stroke across the gap, and the Ronin back in full colour with the blade already touching. Dragon Stroke is held drawings too.

![The frame-skip: coil, nobody, cut, past](media/frame_skip.jpg)

- His drawn shield was a circle seen edge-on, like a safety pin. It now turns toward the picture.
- Long ink strokes had a gap wherever the brush scan repeated.
- Close-ups of all 57 moves showed three costume faults. The Ronin's leg wraps came through his trousers in the deepest lunge, which is now the pose held on screen. Under the Outlaw's arm the jacket folds through itself, and his vest showed in the gap; the same leather now lies behind it. The muscles of his back printed through the jacket as ruled lines of light; it now bridges them in one curve.
- Bodies sank into each other where the simulation lets them come close. The picture now moves the struck body aside, and cuts that go through somebody go past them on the camera's side. The simulation is unchanged, so replays still match.

| Deepest overlap of trunk, head and thighs | Before | After |
| --- | ---: | ---: |
| The Hunter's throw | 25 cm, 28 frames over 9 cm | 14 cm, 1 frame |
| The Outlaw's rolling slam | 16 cm, 19 frames | 6 cm, none |
| The Ronin's throw | 15 cm, 10 frames | 5 cm, none |
| The Tempest's throw | 14 cm, 10 frames | 5 cm, none |
| The Outlaw's throw | 14 cm, 4 frames | 5 cm, none |
| The Hunter's super, at its first contact | 10 cm, 5 frames | 5 cm, none |
| The other three supers | none | none |

**Pass 8, on a phone.** The buttons said L, H, S, G, J and D, and nobody could tell what they did. Looking at every screen on an emulated phone, lying down and upright, showed more than that.

- Nine buttons now say Punch, Smash, Special, Block, Jump, Duck, Dodge, Grab and Super. Grab and Super used to need two buttons at once, and Duck had no button.
- One thumb can do the two-button moves by sliding from Duck or Block onto an attack. A tap shorter than one frame used to be lost and no longer is.
- Prompts showed keyboard letters on phones, or nothing. Skipping, choosing a fighter and running a replay now have buttons with words, and a replay can be left before it ends.
- Held upright, the main menu was cut off at the left. It now fits, in letters twice the size.
- Volumes could be turned up by tapping but never down.
- Phones only allow sound after a finger is lifted, and the game asked while it was still down. It now asks at the right moment.
- Grab did nothing while Block was held, on any device, so a grabbed fighter who was blocking could not break out.
- New tests press every button, check that each word fits its button, and check that nothing overlaps on five screen sizes from 320 pixels wide.

**Pass 9, sound.** The sound was synthesised from noise and tones, and the verdict was "too bad". It was replaced from the ground up.

- 520 takes were made with ElevenLabs from descriptions of real sounds, and 181 are in the game. Each was measured for a clean start, a single hit, hum and depth. A listening model was then asked, without hints, what it heard, and after that to rank takes for the same job. It threw out a sword that rang like a bell, a whoosh with a cartoon whistle and a room that hummed.
- Repeated sounds have two to five takes, and the same one is never played twice running.
- A director calls the takes. The opening and the win have music of their own, and each opponent has their own theme.
- A blow is heard on the frame it lands: a test fails if anything over 30 ms comes before the hit.
- Loudness is weighted towards what a phone speaker can play. Deep blows get overtones, so they are not lost on a small screen.

**Pass 10, no more moaning.** The first person to play it with sound asked why the woman was moaning while she threw water. Three things were wrong.

- Her effort and pain sounds were breathy. All voice sounds of both women are gone, and a test keeps them out. The men lost their screams, groans, laughs and one-liners too: every take was judged again, and twelve short grunts were kept.
- Her water could not be heard. It was about 5 dB below the music, so her voice carried every move. It has new takes, and now sits well above the music. Every swing also has the crack of a sleeve, as in films.
- Three fight themes had a choir, vocal shouts or handclaps in them. They were replaced by pieces played by instruments only, and checked for voices from start to end.

| Measured over a minute of fighting, on a phone speaker's range | Above the music |
| --- | --- |
| Heavy blows and water hits | 13 to 18 dB |
| Water thrown through the air | about 15 dB |
| Sleeves | about 14 dB |
| Whole mix | -17 LUFS, loudest peak -0.5 dBFS |
