# Move list

Generated from the game's own move records by `node tools/movelist.mjs`. Frames are 60 per second. Startup is the first active frame; recovery runs from the last active frame to the end of the clip. Damage is before scaling, and the defender's toughness is applied afterwards.

Buttons: **L** light, **H** heavy, **S** special, **G** guard, **J** jump, **D** dodge. Arrows are relative to the opponent: → toward, ← away, ↓ crouch.

## The Outlaw

*Pneumatic heavyweight.* Weight 1.24, takes 87% damage, spring gauge 100.

| Move | Input | Startup | Active | Recovery | Damage | Height | Notes |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| light 1 | L | 6 | 3 | 13 | 34 | high |  |
| light 2 | light 1, then L | 8 | 4 | 16 | 46 | high |  |
| light 3 | light 2, then H | 14 | 5 | 26 | 74 | mid | launches |
| low | ↓ L | 8 | 3 | 14 | 40 | low |  |
| heavy | H | 15 | 5 | 29 | 108 | mid |  |
| launcher | → H | 17 | 5 | 27 | 82 | mid | launches |
| sweep | ↓ H | 14 | 20 | 29 | 116 | mid, over | knocks down, immune 9–18 |
| air light | air L | 6 | 5 | 14 | 44 | over |  |
| air heavy | air H | 13 | 24 | 8 | 92 | over | knocks down |
| special | S | 20 | 7 | 30 | 104 | mid | armour 8–19 |
| counter | G + S |  |  |  |  |  | absorbs 4–32 |
| counter hit | follow-up of the counter | 9 | 6 | 32 | 84 | mid | knocks down, armour 0–9 |
| throw | L + G | 6 | 4 | 65 | 120 | throw | escape with L + G |
| Clay Avalanche | H + S | 31 |  |  | 332 |  | full meter |

**Combos** (each is checked by the test suite on all three opponents)

- **Bell ringer**: `L  L  H`
- **Floor to rafters**: `→H  J  L  H`
- **Overtime**: `↓L  →H  J  L  H`
- **Clay Avalanche**: `L  L  H+S` with full meter

## The Ronin

*Ink and patience.* Weight 1, takes 94% damage, ink gauge 90.

| Move | Input | Startup | Active | Recovery | Damage | Height | Notes |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| light 1 | L | 6 | 5 | 14 | 36 | high |  |
| light 2 | light 1, then L | 7 | 6 | 15 | 40 | mid |  |
| Brush blade | light 2, then S | 14 | 6 | 27 | 66 | mid | stroke, 12 ink |
| low | ↓ L | 9 | 4 | 16 | 38 | low |  |
| heavy | H | 17 | 6 | 30 | 112 | over |  |
| launcher | → H | 15 | 6 | 30 | 78 | mid | launches |
| sweep | ↓ H | 13 | 8 | 30 | 70 | low | knocks down |
| air light | air L | 6 | 6 | 15 | 40 | over |  |
| air heavy | air H | 10 | 16 | 23 | 108 | over | knocks down |
| Ink crescent | S | 18 | 4 | 37 | 40 | mid | crescent, 30 ink |
| Frame-skip | → S | 18 | 7 | 36 | 88 | mid | knocks down, immune 14–21, 34 ink, passes through |
| Drawn shield | G + S |  |  |  |  |  | shield 14–50, 24 ink |
| Stretch attack | follow-up of the counter | 10 | 6 | 35 | 74 | mid | knocks down |
| throw | L + G | 6 | 4 | 65 | 116 | throw | escape with L + G |
| Dragon Stroke | H + S | 30 |  |  | 330 |  | full meter |

**Combos** (each is checked by the test suite on all three opponents)

- **Three strokes**: `L  L  S`
- **Signature**: `L  L  H  →S`
- **Falling leaves**: `→H  J  L  H`
- **Dragon Stroke**: `L  L  H  H+S` with full meter

## The Hunter

*Modular assassin.* Weight 0.98, takes 108% damage, armour gauge 100.

| Move | Input | Startup | Active | Recovery | Damage | Height | Notes |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| light 1 | L | 5 | 3 | 12 | 32 | high |  |
| light 2 | light 1, then L | 7 | 5 | 13 | 38 | high |  |
| light 3 | light 2, then L | 11 | 5 | 25 | 68 | mid | knocks down |
| low | ↓ L | 7 | 3 | 13 | 34 | low |  |
| heavy | H | 16 | 6 | 27 | 98 | mid |  |
| launcher | → H | 14 | 6 | 29 | 76 | mid | launches, immune 6–14 |
| sweep | ↓ H | 14 | 18 | 17 | 92 | low | knocks down, immune 8–26 |
| air light | air L | 5 | 5 | 13 | 38 | over |  |
| air heavy | air H | 11 | 28 | 8 | 84 | over | knocks down |
| Rocket fist | S | 14 |  |  |  |  | fist |
| Armour detach | ← S | 13 | 5 | 43 | 58 | mid | knocks down, armour 2–13, plates, 25 armour |
| counter | G + S |  |  |  |  |  | catches strikes 3–32 |
| Flash counter | follow-up of the counter | 7 | 7 | 35 | 86 | mid | knocks down, immune 0–14, passes through |
| throw | L + G | 6 | 4 | 63 | 114 | throw | escape with L + G |
| Overdrive | H + S | 30 |  |  | 335 |  | full meter |

**Combos** (each is checked by the test suite on all three opponents)

- **Launch code**: `L  H  S`
- **Shear**: `L  L  L`
- **Press fit**: `L  H  J  L  H`
- **Overdrive**: `L  L  H+S` with full meter

## The Tempest

*Water follows the hand.* Weight 0.92, takes 107% damage, water gauge 100.

| Move | Input | Startup | Active | Recovery | Damage | Height | Notes |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| light 1 | L | 6 | 4 | 13 | 32 | high |  |
| light 2 | light 1, then L | 8 | 6 | 15 | 38 | mid |  |
| Water whip | light 2, then S | 20 | 8 | 21 | 70 | over | 14 water |
| low | ↓ L | 8 | 5 | 14 | 36 | low |  |
| heavy | H | 16 | 7 | 28 | 88 | mid |  |
| launcher | ← H | 15 | 6 | 28 | 76 | mid | launches |
| Whirlpool | ↓ H | 14 | 8 | 29 | 64 | low | knocks down |
| Vortex throw | → H | 8 | 6 | 59 | 108 | throw | 25 water, cannot be escaped |
| air light | air L | 6 | 6 | 13 | 36 | over |  |
| air heavy | air H | 10 | 17 | 16 | 80 | over | knocks down |
| air special | air S | 16 | 33 | 2 | 86 | over | knocks down, 22 water |
| Water lance | S | 19 |  |  |  |  | lance, 26 water |
| Water phase | ↓ S |  |  |  |  |  | immune 5–26, 20 water, passes through |
| counter | G + S |  |  |  |  |  | catches strikes 10–38 |
| Still water | follow-up of the counter | 13 | 6 | 32 | 82 | mid | knocks down, immune 0–13 |
| throw | L + G | 6 | 4 | 63 | 112 | throw | escape with L + G |
| Undertow | H + S | 32 |  |  | 335 |  | full meter |

**Combos** (each is checked by the test suite on all three opponents)

- **High tide**: `L  L  S`
- **Cloudburst**: `←H  J  L  H`
- **Long way down**: `↓L  H  J  L  S`
- **Undertow**: `L  L  H  H+S` with full meter
