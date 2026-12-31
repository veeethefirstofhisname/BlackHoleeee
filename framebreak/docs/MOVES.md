# Move list

Generated from the game's own move records by `node tools/movelist.mjs`. Frames are 60 per second. Startup is the first active frame; recovery runs from the last active frame to the end of the clip. Damage is before scaling, and the defender's toughness is applied afterwards.

Every button goes by the word the game shows: **Punch** (**Slash** for the Ronin and the Hunter, who carry blades), **Smash**, **Special**, **Block**, **Jump**, **Duck**, **Dodge**, **Grab**, **Super**. **Forward** is toward the opponent, **Back** is away. A + means both at once. Which key is which is in the [control guide](CONTROLS.md).

## The Outlaw

*Pneumatic heavyweight.* Weight 1.24, takes 87% damage, spring gauge 100.

| Move | Input | Startup | Active | Recovery | Damage | Height | Notes |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| Punch | Punch | 6 | 3 | 13 | 34 | high |  |
| Punch 2 | after Punch, Punch | 8 | 4 | 16 | 46 | high |  |
| Punch 3 | after Punch 2, Smash | 14 | 5 | 26 | 74 | mid | launches |
| Low punch | Duck + Punch | 8 | 3 | 14 | 40 | low |  |
| Smash | Smash | 15 | 5 | 29 | 108 | mid |  |
| Launcher | Forward + Smash | 17 | 5 | 27 | 82 | mid | launches |
| Sweep | Duck + Smash | 14 | 20 | 29 | 116 | mid, over | knocks down, immune 9–18 |
| Jumping punch | in the air, Punch | 6 | 5 | 14 | 44 | over |  |
| Jumping smash | in the air, Smash | 13 | 24 | 8 | 92 | over | knocks down |
| Special | Special | 20 | 7 | 30 | 104 | mid | armour 8–19 |
| Counter | Block + Special |  |  |  |  |  | absorbs 4–32 |
| Counter hit | follow-up of the counter | 9 | 6 | 32 | 84 | mid | knocks down, armour 0–9 |
| Grab | Grab | 6 | 4 | 65 | 120 | throw | press Grab to break out |
| Clay Avalanche | Super | 31 |  |  | 332 |  | full meter |

**Combos** (each is checked by the test suite on all three opponents)

- **Bell ringer**: Punch, Punch, Smash
- **Floor to rafters**: Forward + Smash, Jump, Punch, Smash
- **Overtime**: Duck + Punch, Smash, Jump, Punch, Smash
- **Clay Avalanche**: Punch, Punch, Super with full meter

## The Ronin

*Ink and patience.* Weight 1, takes 97% damage, ink gauge 90.

| Move | Input | Startup | Active | Recovery | Damage | Height | Notes |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| Slash | Slash | 6 | 5 | 14 | 36 | high |  |
| Slash 2 | after Slash, Slash | 7 | 6 | 15 | 40 | mid |  |
| Brush blade | after Slash 2, Special | 14 | 6 | 27 | 66 | mid | stroke, 12 ink |
| Low slash | Duck + Slash | 9 | 4 | 16 | 38 | low |  |
| Smash | Smash | 17 | 6 | 30 | 112 | over |  |
| Launcher | Forward + Smash | 15 | 6 | 30 | 78 | mid | launches |
| Sweep | Duck + Smash | 13 | 8 | 30 | 70 | low | knocks down |
| Jumping slash | in the air, Slash | 6 | 6 | 15 | 40 | over |  |
| Jumping smash | in the air, Smash | 10 | 16 | 23 | 108 | over | knocks down |
| Ink crescent | Special | 18 | 4 | 37 | 40 | mid | crescent, 30 ink |
| Frame-skip | Forward + Special | 18 | 7 | 36 | 88 | mid | knocks down, immune 14–21, 34 ink, passes through |
| Drawn shield | Block + Special |  |  |  |  |  | shield 14–50, 24 ink |
| Stretch attack | follow-up of the counter | 10 | 6 | 35 | 74 | mid | knocks down |
| Grab | Grab | 6 | 4 | 65 | 116 | throw | press Grab to break out |
| Dragon Stroke | Super | 30 |  |  | 330 |  | full meter |

**Combos** (each is checked by the test suite on all three opponents)

- **Three strokes**: Slash, Slash, Special
- **Signature**: Slash, Slash, Smash, Forward + Special
- **Falling leaves**: Forward + Smash, Jump, Slash, Smash
- **Dragon Stroke**: Slash, Slash, Smash, Super with full meter

## The Hunter

*Modular assassin.* Weight 0.98, takes 106% damage, armour gauge 100.

| Move | Input | Startup | Active | Recovery | Damage | Height | Notes |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| Slash | Slash | 5 | 3 | 12 | 32 | high |  |
| Slash 2 | after Slash, Slash | 7 | 5 | 13 | 38 | high |  |
| Slash 3 | after Slash 2, Slash | 11 | 5 | 25 | 68 | mid | knocks down |
| Low slash | Duck + Slash | 7 | 3 | 13 | 34 | low |  |
| Smash | Smash | 16 | 6 | 27 | 98 | mid |  |
| Launcher | Forward + Smash | 14 | 6 | 29 | 76 | mid | launches, immune 6–14 |
| Sweep | Duck + Smash | 14 | 18 | 17 | 92 | low | knocks down, immune 8–26 |
| Jumping slash | in the air, Slash | 5 | 5 | 13 | 38 | over |  |
| Jumping smash | in the air, Smash | 11 | 28 | 8 | 84 | over | knocks down |
| Rocket fist | Special | 14 |  |  |  |  | fist |
| Armour detach | Back + Special | 13 | 5 | 43 | 58 | mid | knocks down, armour 2–13, plates, 25 armour |
| Counter | Block + Special |  |  |  |  |  | catches strikes 3–32 |
| Flash counter | follow-up of the counter | 7 | 7 | 35 | 86 | mid | knocks down, immune 0–14, passes through |
| Grab | Grab | 6 | 4 | 63 | 114 | throw | press Grab to break out |
| Overdrive | Super | 30 |  |  | 335 |  | full meter |

**Combos** (each is checked by the test suite on all three opponents)

- **Launch code**: Slash, Smash, Special
- **Shear**: Slash, Slash, Slash
- **Press fit**: Slash, Smash, Jump, Slash, Smash
- **Overdrive**: Slash, Slash, Super with full meter

## The Tempest

*Water follows the hand.* Weight 0.92, takes 100% damage, water gauge 100.

| Move | Input | Startup | Active | Recovery | Damage | Height | Notes |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| Punch | Punch | 6 | 4 | 13 | 32 | high |  |
| Punch 2 | after Punch, Punch | 8 | 6 | 15 | 38 | mid |  |
| Water whip | after Punch 2, Special | 20 | 8 | 21 | 70 | over | 14 water |
| Low punch | Duck + Punch | 8 | 5 | 14 | 36 | low |  |
| Smash | Smash | 16 | 7 | 28 | 88 | mid |  |
| Launcher | Back + Smash | 15 | 6 | 28 | 76 | mid | launches |
| Whirlpool | Duck + Smash | 14 | 8 | 29 | 64 | low | knocks down |
| Vortex throw | Forward + Smash | 8 | 6 | 59 | 108 | throw | 25 water, cannot be escaped |
| Jumping punch | in the air, Punch | 6 | 6 | 13 | 36 | over |  |
| Jumping smash | in the air, Smash | 10 | 17 | 16 | 80 | over | knocks down |
| Air special | in the air, Special | 16 | 33 | 2 | 86 | over | knocks down, 22 water |
| Water lance | Special | 19 |  |  |  |  | lance, 26 water |
| Water phase | Duck + Special |  |  |  |  |  | immune 5–26, 20 water, passes through |
| Counter | Block + Special |  |  |  |  |  | catches strikes 10–38 |
| Still water | follow-up of the counter | 13 | 6 | 32 | 82 | mid | knocks down, immune 0–13 |
| Grab | Grab | 6 | 4 | 63 | 112 | throw | press Grab to break out |
| Undertow | Super | 32 |  |  | 335 |  | full meter |

**Combos** (each is checked by the test suite on all three opponents)

- **High tide**: Punch, Punch, Special
- **Cloudburst**: Back + Smash, Jump, Punch, Smash
- **Long way down**: Duck + Punch, Smash, Jump, Punch, Special
- **Undertow**: Punch, Punch, Smash, Super with full meter
