# Glacier Line in Unreal Engine 5.9: how the parts fit together

**The rules decide, Unreal shows.** Everything that happens (walking, train, cars, boats, story, several players)
lives in `../core/`: plain C++17 without an engine, tested by `../core/test/run.sh`. The Unreal project is a thin layer:
it draws models, light, sky and water, plays sounds, reads keys, carries bytes between the players and writes words on
the screen. No Unreal physics, no Unreal collision, no Unreal character movement, no Blueprints.

Nobody has opened this project in Unreal before the first build on the rented PC. So: use only parts of the engine whose
names you are sure of, prefer the simple old way over the new clever one, and never hide an error: write it to the log.

## 1. Folders

```
glacier-line/game/
  core/       the rules, gl_*.h, and core/test/ (test_*.cpp, run.sh)
  data/       rail.line, road_*.line, path_*.line, lane_*.line, hull_*.bin, posts.bin, cover.txt, masks.bin, waters.bin, stands.txt, world.bin (section 4)
  story/      story.txt, c1..c7.talk, village.talk (small talk), moods.txt (the face of every line), places.txt, letters.txt
  models/     one .glm file for every model (section 3), folders as in its name: models/land/<tile>.glm, models/loco.glm
  looks/      materials.json, pictures.json (section 5), own pictures as png
  sounds/     *.wav and sounds.json (section 6)
  tool/       Python tools that make data, models, looks and sounds (they run on Linux, not in Unreal)
  unreal/     the project: GlacierLine.uproject, Config/, Source/, Content/Python/, test/
```

Made on the PC and never committed: `Content/World/` (imported models, pictures, materials), `Content/Data/` (copy of
data, story and sounds.json for the finished game), Binaries, Intermediate, Saved, DerivedDataCache.

## 2. Axes and units

Rules and files: metres, x east, y north, z up, right handed. Unreal: centimetres, `(x, y, z)` becomes `(100x, -100y, 100z)`.
Models look along **+y**, right is **+x**, up is **+z**. `gl::Pose` has forward, left, up: the matrix of a model has the columns
`x = -left, y = forward, z = up`. A 3x4 matrix `M` (rows, column 4 = place in metres) becomes in Unreal `D R D` for the turning part
(`D = diag(1,-1,1)`, scale stays) and `(100x, -100y, 100z)` for the place. Mirrored matrices (negative determinant) exist: keep them.
Triangles: a corner order that is counter clockwise in the file is counter clockwise seen from outside in a right handed world. Mirroring y
turns that round, and Unreal wants the front side clockwise in its left handed world: so the order of the corners **stays as it is**
(check the reasoning once more in the importer, and make it one single flag).

## 3. Models: `.glm`

`"GLM1"`, uint32 length of the header, header (JSON, utf-8), then four xz streams one after the other (lengths in `size`):

- header: `nv` points, `nt` triangles, `lo` [3] and `step`: place = lo + step * whole number (metres, seen from `at`), `m`: normal = whole number / m,
  `cl`, `cs`: lowest value and step of every channel (0 to 8 channels), `parts`: [[slot, first triangle, triangles], ...], `size` [4], `bytes` [4]: bytes per number in
  every stream, `name`, `lib`, `kind` ("solid", "glass", "water", "spray"), `at` [3]: where the model stands when it has a place of its own (missing = 0,0,0).
- all numbers are stored column by column and in every column byte plane by byte plane (lowest byte of all rows first).
- stream 0, one column, 3*nt rows: corner codes. `new = (code == 0)`, `highest = number of new corners before this one`, `corner = highest - code`.
- streams 1, 2, 3 (3, 2 and `len(cs)` columns, nv rows): differences to the row before (first row: to zero), zigzag coded: `v = (u >> 1) ^ -(u & 1)`.
  1 = place, 2 = octahedral normal (`tool/glm.py: unocta`), 3 = channels. An empty stream (size 0) means: no such data.
- `tool/glm.py` is the reference, `core/gl_model.h` reads the same file in C++:

```cpp
namespace gl {
bool unxz(const std::uint8_t* d, std::size_t n, std::vector<std::uint8_t>& out);              // gl_xz.h: whole .xz stream, LZMA2, any number of blocks, any check
struct ModelPart { std::string slot; std::uint32_t first = 0, count = 0; };                       // triangles
struct Model {                                                                                    // gl_model.h
    std::string name, lib, kind; V3 at; double step = 0; std::uint32_t nv = 0, nt = 0; int channels = 0; std::vector<double> channel_step;
    std::vector<float> point, normal, channel; std::vector<std::uint32_t> corner; std::vector<ModelPart> parts;      // point, normal: 3 per point; channel: `channels` per point
};
bool read_model(const std::uint8_t* d, std::size_t n, Model& out, std::string& error, bool only_header = false);
}
```

Channels become texture coordinates in Unreal: set k (0 to 3) = (channel 2k, channel 2k+1). **Set 0 is stored as (u, 1 - v)**, sets 1 to 3 as they are.
Number of sets = max(1, (channels + 1) / 2).

**Names.** `clean(s)`: every character outside `A-Za-z0-9_` becomes `_`, but `-` becomes `m`.
Model `land/3_-2` becomes the asset `/Game/World/Models/land/SM_land_3_m2`; a model without a folder, `loco`, becomes `/Game/World/Models/one/SM_loco`
(asset name = `SM_` + clean(name with `/` as `_`)). The material of slot `wood_dark` of a model of library `houses` is `/Game/World/Looks/MI_houses__wood_dark`;
a slot with a colour, `paint#aabbcc`, is `MI_houses__paint__aabbcc`. Pictures: `/Game/World/Pictures/T_<clean(id)>`.
Sounds: `/Game/World/Sounds/S_<clean(name)>`.

Meshes: solid = Nanite on; glass, water and spray = Nanite off. Normals from the file, tangents computed by Unreal (they only matter for the few materials with picture
coordinates). No collision, no lightmap coordinates, no distance fields (hardware ray tracing is used). `lerp UVs` off when `channel_step[3] == 1` (stone numbers live there).
Position precision of Nanite: the smallest n with 2^-n cm <= step.

## 4. What stands where: `data/world.bin`

The file is one xz stream (`gl::unxz`). Inside, little endian:

```
"GLW1"
uint32 number of models, each: uint16 length + name, uint8 kind (0 solid, 1 glass, 2 water, 3 spray), uint8 what, uint8 shadow (0/1), uint8 0,
                               float radius (metres, around at), float far (metres; not drawn beyond; 0 = always), double at[3]
uint32 number of groups, each: uint32 model, uint32 count, count * 12 float: matrix 3x4 by rows, metres.
                               The points of a model are relative to at, so the full matrix is M * translate(at).
                               A model with a place of its own has one group with one unit matrix.
uint32 number of lamps, each: 16 float: at x y z, to x y z, r g b (0 to 1, linear), lumen, reach, inner, outer (radians, half angle; outer 0 = all around), size, when (0 always, 1 only in the dark), 0
```

`what`: 0 land, 1 rock (crag), 2 far land, 3 road, 4 bridge, 5 track, 6 wall, 7 tunnel, 8 stone, 9 house, 10 thing, 11 tree, 12 bush, 13 wood (pieces of forest), 14 far wood,
15 stream, 16 lake, 17 fall, 18 spray. `core/gl_world.h` reads it:

```cpp
namespace gl {
enum class What : std::uint8_t { Land, Rock, FarLand, Road, Bridge, Track, Wall, Tunnel, Stone, House, Thing, Tree, Bush, Wood, FarWood, Stream, Lake, Fall, Spray };
struct WorldModel { std::string name; std::uint8_t kind = 0; What what = What::Land; bool shadow = true; float radius = 0, far = 0; V3 at; };
struct WorldGroup { std::uint32_t model = 0, count = 0; std::vector<float> m; };                 // 12 numbers for every copy
struct WorldLamp { V3 at, to; float r, g, b, lumen, reach, inner, outer, size; bool dark_only; };
struct WorldList { std::vector<WorldModel> models; std::vector<WorldGroup> groups; std::vector<WorldLamp> lamps; bool read(const std::vector<std::uint8_t>& packed); };
}
```

Moving things (loco, coach, cars, boats that sail, people) are models but have no group: the rules place them.

## 5. Looks: `looks/materials.json` and `looks/pictures.json`

Every surface is a piece of HLSL (translated from the Blender material) inside one **Custom node**. Materials with the same text share one parent; every slot is an instance.

```json
{ "masters": [ { "name": "M_ashlar_1a2b", "kind": "opaque", "two_sided": false, "nanite": true,
                 "inputs": ["WP", "WN", "Side", "WR", "PixelAngle", "UV0"],
                 "params": [["p3_Scale", "F", [0.5]], ["p7_Color", "C", [0.1, 0.2, 0.3]]],
                 "textures": [["T0", "rock_face_03_diff", "color"]],
                 "outputs": [["Metallic", 1], ["Roughness", 1], ["Specular", 1], ["NormalWS", 3]],
                 "code": "...", "lift": "" } ],
  "instances": [ { "name": "MI_via__stone", "master": "M_ashlar_1a2b", "params": { "p3_Scale": [0.7] }, "textures": { "T0": "rock_wall_08_diff" } } ] }
```

`F` = float (ScalarParameter), `C`, `V` = float3 (VectorParameter, rgb used). `Tint` is a `C` parameter for slots with a colour. Order of the arguments of the text: inputs, params, textures
(each `T0` brings its `T0Sampler`), then the additional outputs. The text returns the base colour.

| kind | blend | shading model | two sided | extra |
| --- | --- | --- | --- | --- |
| opaque | Opaque | Default Lit | as given | Emissive if there is one |
| masked | Masked | Two Sided Foliage | yes | Opacity goes to Opacity Mask (clip .5), Through to Subsurface Color |
| foliage | Opaque | Two Sided Foliage | yes | Through to Subsurface Color |
| coat | Opaque | Clear Coat | as given | Coat, CoatRoughness |
| glass | Translucent | Default Lit, surface per pixel lighting | yes | Opacity |
| water | Opaque | Single Layer Water | no | Scatter, Absorb (per metre, the node wants per cm: x 0.01), Lift = World Position Offset (cm), Time |
| fall | Masked, dithered | Two Sided Foliage | yes | Time |
| spray | Translucent | Default Lit, volumetric non directional | yes | cards turned to the eye by `lift` |
| sky | Opaque | Unlit, Is Sky | yes | the only colour is Emissive, cd/m2 |
| cloud | Additive, domain Volume, Used With Volumetric Cloud | Default Lit | no | the colour is the albedo, Through the extinction per metre (Subsurface Color), Emissive per metre; one Volumetric Advanced Material Output says how the light goes through |

An output `Cut` makes any of them Masked (clip 0.5, 0 = left out); rays see it whole (Ray Tracing Quality Switch). The lake uses it twice: `M_lake_game` (coarse, whole lake) leaves out the square around the eye,
`M_lake_near` (fine, model `lake/near`, moved by its material, shown by AGlSky) leaves out the inside of the ten nearest boats. `M_sky_dome`, `M_sky_rain` and `M_sky_cloud` belong to no model: AGlSky loads them by name.
The wake: `core/gl_wake.h` reckons waves and foam behind boats and swimmers on a square of 128 m (512 x 512 cells) around the eye, as real waves of deep water. `AGlSky::Trail` lets it run on other threads (one step for every picture, nothing at all
while nobody moves on the water) and hands it to `M_lake_near` as the picture `T_wake` (how steep to the east and to the north, height in metres, foam), with `WakeAt` (middle of the square in metres, 1 / half width of the living part; 0 = no wake)
and `WakeSide` (metres). The square closes like a ring: cell = place modulo side. Every computer reckons its own, nothing travels. Look at it without Unreal: `core/test/test_wake FILE KMH SECONDS TURN`, then `tool/wake_see.py`.
The wind: `lift` of a material moves the points (World Position Offset, never more than 100 cm). `tool/looks.py` has the texts (`WIND`) and says which slots get which (`SWAY`): stalks and flowers of the meadow, trunks, stems, needles and leaves of trees and bushes,
washing on its line, the little flags of the station. All take the same gusts out of `Wind`, `WindHeading` and the place, so a gust runs through grass and trees alike. Parts of one plant share one text, so nothing tears. Look at it without Unreal: `tool/wind_see.py OUT.jpg trees_sp0 wind=1`.
The clouds: `Cover` 0..1 = how much of the sky they cover, `Drift` = (what the wind has done in x and y, centimetres modulo 48 km; storm 0..1), `Layer` = (their lower side above the lake, their height, both km), `Flash` = light of a lightning inside them. Pictures `sky_cloud` (volume, 6 km) and `sky_weather` (48 km), made by `tool/cloud_tex.py`.

Normal always comes in world space: "Tangent Space Normal" off. Raw inputs (Unreal axes and centimetres; the text converts them itself):

| input | node |
| --- | --- |
| WP | Absolute World Position, excluding offsets |
| WA | the same including offsets |
| WR | the same minus the camera (Camera Relative World Position, excluding offsets) |
| LP | Local Position, instance space, excluding offsets |
| WN, TW | Vertex Normal WS, Vertex Tangent WS |
| BW | minus cross(WN, TW) * sign: direction in which Blender's v grows (= direction of falling Unreal v) |
| LN | WN turned into local space (Transform Vector, World to Instance / Local) |
| MX, MY, MZ | the world axes (1,0,0), (0,1,0), (0,0,1) turned into local space |
| OP | foot of the instance: Object Position WS / instance pivot |
| Side | Two Sided Sign |
| PixelAngle | Custom node: `2.0*View.ViewSizeAndInvSize.z/View.ViewToClip[0][0]` |
| UV0..UV3 | Texture Coordinate 0..3 |
| Time | scalar `Time` of the Material Parameter Collection `/Game/World/Looks/MPC_Valley` (clock of the host in seconds, wrapped at 4096) |
| Beat | Time (the clock of the engine; only for the wind: it knows the time of the picture before, so what moves stays sharp) |
| Near, CR, CU, MXs | see `tool/water_hl.py` |
| Air, DiskA | Sky Atmosphere View Luminance, Sky Atmosphere Light Disk Luminance of light 0 |

`MPC_Valley`: scalars `Time`, `Wet` (0 to 1), `Wind` (0 to 1), `WindHeading`, `Snow`, `Dark`; vectors `Wave0`..`Wave7` = (height m, phase, 2 pi / length, heading) of the lake; `LakeEye` = (x, y of the middle of the fine water in cm, 0, half its width in cm or 0 when there is none); `HullA0`..`HullA9` = (place of a boat in cm, number of its model
in the table of the text: 0 boat_a, 1 boat_b, 2 sail_0, 3 sail_1, -1 none), `HullB0`..`HullB9` = (where the +y of the boat looks, x and y in world axes, how much it rises along and across).

`pictures.json`: `{ "pictures": [ { "id": "rock_face_03_diff", "srgb": true, "from": "polyhaven", "asset": "rock_face_03", "map": "Diffuse", "size": "4k", "format": "jpg", "url": "...", "md5": "..." }
or { "id": "water_foam", "srgb": false, "from": "own", "file": "water_foam.png" }, or with "volume": [256, 256, 96] for a volume picture stored as an atlas, or with "exact": true for a table that must arrive as it is (no compression, no mips, never streamed) ] }`.
In Unreal: BC7, wrap, sRGB as given, no virtual texture streaming. Normal pictures are **not** marked as normal maps: the text reads the plain numbers.

## 6. Sounds: `sounds/sounds.json`

`{ "sounds": [ { "name": "rail_roll", "file": "rail_roll.wav", "loop": true, "gain": 0.8, "about": "wheels on the rail at 40 km/h" } ] }`, wav, 48 kHz, 16 bit, mono (stereo only for sounds in the head).

**Voices:** every line and every answer of the story is spoken: `sounds/voices/voice_<conversation>_<number>.wav` (24 kHz, mono, made by `tool/voices.py`), listed in the same table with `"loop": false`. A line with the player's name in it exists twice, without the name and with `Jonas` (`..._jonas`).
`story/voices.txt` holds one row for each of them: number of the line, seconds, and what the mouth does (`Speech::play` in `core/gl_body.h`: a letter for the shape, a number for the frames of 25 ms). The rules read it: a line stands as long as its voice, and the lips follow the sounds.
The twenty four old letters are read aloud by the ones who wrote them (`voice_letter_l07_001`, in the ears of whoever reads the page), and answered by the ones who get them today (`voice_letter_l07_002`, at their heads).

## 7. The rules seen from Unreal (`core/gl_game.h`, `core/gl_play.h`, `core/gl_show.h`)

```cpp
namespace gl {
using Files = std::function<bool(const std::string& name, std::vector<std::uint8_t>& out)>;      // "rail.line", "hull_0.bin", "story.txt", "world.bin" ...
struct Valley;                                                                                    // everything that never changes: lines, solid world, story, plants
std::shared_ptr<const Valley> read_valley(const Files&, std::vector<std::string>& errors, const std::function<void(double)>& progress);      // about 2 seconds: on a worker thread
struct Settings { std::string name = "Player"; bool host = true; std::string chapter; std::string saved; };                                       // chapter "" = the open valley, "c1" to "c7"; saved: text of Session::save()
class Session {                                                                                   // the game on one computer
public:
    struct Parcel { int to = 0; bool safe = false; std::vector<std::uint8_t> bytes; };            // to: number of the guest, 0 = the host. safe: must arrive, in order
    Session(std::shared_ptr<const Valley>, const Settings&);
    void hands(const Hands&);                                                                     // newest state of the hands of the own player
    void step(double seconds);                                                                    // real seconds since the last call
    void show(Show&) const;                                                                       // what to draw, to play and to write now
    std::vector<Parcel> take();                                                                   // after every step: what has to go out
    void receive(int from, const std::uint8_t* d, std::size_t n);                                 // guest: from is always 0
    void came(int guest); void gone(int guest);                                                   // host: a guest has connected, has left. Numbers 1 to 7
    bool ready() const;                                                                           // guest: the host has let us in
    std::string save() const;
};
}
```

- One computer is the host (`Settings::host`), it decides. A guest sends everything to number 0 and gets everything from number 0. A lone player is a host without guests.
- Parcels that are not safe have at most 900 bytes. Safe ones can be some kilobytes: the engine cuts them into pieces of at most 900 bytes and joins them again (reliable calls arrive in order).
- `Show.saves` grows when `Session::save()` should be written to the disk, on a guest as well: he gets a copy of the host's game (next section).
- `Drawn::on` != 0: the thing is fixed to the thing with that key. Then `at` is a place in the model of that thing and never changes: attach once, do not move every frame. The thing it hangs on can come later in the list.
- `Drawn::model` is the name of a model file: `coach`, `people/p05`. A person has a movement in `act` ("stand", "walk", "run", "crouch", "swim", "fall", "sit", "drive") and its clock `act_time`
  (seconds; for walking and running: metres that were walked). See `GlTheatre` in section 8 for the order in which models are looked for.
- `View.roll` grows when the head leans to the right, `yaw` grows to the right (0 looks to +y, north), `pitch` up. `View.fov` is the angle across.
- `Heard`: a key that appears for the first time starts the sound; `loop` ones play until they are missing in the list, the others play once to their end. Volume in the end: `gain` of sounds.json x `volume`.
- Music: `core/gl_music.h` (`Score`) says which piece is heard when; every computer decides that for itself. In the list it is a `Heard` with a name that begins with `music_` and `head = true`: AGlTheatre plays it with the
  slider for the music, never muffled, a loop from the second `from` on (road and chase run in the same bars). `music_band` is a sound in the world. In the menu UGlPlay plays `music_title` itself and takes the music of the open valley behind it away.
  `stops`: a voice. It ends (fades quickly) when its key leaves the list, because somebody has skipped the line, and waits while the clock of the rules stands still. `from`: seconds of it that are over already, for whoever joins or comes near in the middle of a line.
- `Life.sounds` is what the mouth of a speaker does (a row of `voices.txt`); without it the mouth goes by the letters of `Life.says`.
- `Life.hold`: what the two hands hold (an old letter, the hand lamp). The thing itself is drawn by the rules at its own place (keys from 60900 on, `story/letter_07`, `story/hand_lamp` with its glowing lens), and the hands go to it, never the other way round.
  What villagers hold (`core/gl_hands.h`: telephone, book, newspaper, cup, ball, rod, stick; models `story/hand_*`) has the keys 62000 + 4 x number of the person + 0 to 3 and stands in the list behind its person.
  Boats (`core/gl_boats.h`, models `story/boat_*` of `tool/st_boat.py`): motor, screw, oars, loose things and the water in the bilge hang on the boat and have the keys 66000 + 32 x number of the vehicle, 67200 + 32 x number
  of the mooring, 69000 for the boat that follows; the can of whoever bails 69100 + number of the player; who sails a sailing boat 32910 + number of the mooring. `Life::beat` (0 to 1) sets the clock of the movement that somebody
  makes: the rower keeps time with his oars, and the oars go by the clock of the host. The sheets of water are cut for seven heights and five angles: another height or angle is another model with the same key. Their material is `lake_still`, the lake without its
  waves: `lake_game` is cut out around the eye and `lake_near` inside the boats, so both would leave the bilge dry.
  The brass band (`core/gl_band.h`, notes in `core/gl_march.h`, made by `tool/march.py` from the notes of the recording; models `story/band_*`, `tool/st_band.py`): seven people `band_1` to `band_7` and Ueli stand on the quay beside the landing stage and at the end of the great bridge. What they do follows from the second of the march that is heard (`Score::band_age`). Their instruments have the keys 64000 + 8 x number of the person + 0 to 7 and stand behind the person in the list too; one that is played rides on the middle of the lips (`Follow.bone` 3). A `Grip.along` that is twice as long as a direction says for certain which way round the hand is; the person does not bend after such a thing, and with three times the length stands still like a statue.
  `Grip::with` and `Drawn::with` say that a place rides on the head or the chest of the person `Drawn::whose`: `hands::hold` and `hands::place` bring it to the real bones. Without them a telephone may miss the ear by some centimetres, nothing else is wrong.
- Macros: windows.h defines `near`, `far`, `small`, `interface`, `min`, `max`, `IN`, `OUT`; the engine defines `check`, `verify`, `PI`, `TEXT`. The headers in `core/` use some of these as names.
  Only `GlCore.h` includes them, with all these macros pushed away before and brought back afterwards. Everybody else includes `GlCore.h`, never a file of `core/` directly.
- `core/` is C++17 without exceptions of its own; `std::vector` and `std::string` stay on the side of the rules.

### Saved games, friends who keep the game, who is away, which edition (`core/gl_saved.h`, `core/gl_away.h`, `core/gl_edition.h`)

- **When.** In the story at every cue `save`. In the open valley `Keeper` (gl_saved.h) raises `saves` after every delivered letter, when its talk is over, and every five minutes (`kEvery`) when nobody falls, swims or goes faster than 20 km/h; after ten minutes (`kLongest`) the speed does not matter.
- **What the menu reads.** `read_saved(text, &story)` says what a file is about (chapter, title, paper bands, letters, hour, with whom, which edition) without starting it. New lines in the head of a file: `game` (a number that all files of one game share), `made` (sign and date of the edition), `with NAME` (the copy of a friend's game).
- **Copies.** When `saves` grows (or `Session::share()` is called) the host sends the text to every guest, one after the other (`kKeep`). `Session::save()` of a guest gives it back with the line `with`; GlPlay writes it to `friend_<game>.txt`, always the same file for one game. Whoever loads such a file is the host of a new game with a number and a file of its own, so nobody overwrites the game of the other.
- **The host is gone.** `UGlPlay::Lost()` keeps his name, our copy and the code; the first page then shows "Go on as the host" and "Try to go back to ...".
- **Where.** `GlSaves`: `AppData/Local/GlacierLine/Saved` of the Windows user for every kind of build: `Games/*.txt` and `choices.txt` (settings, chapters that are open, last code). Games that an older build has left in the `Saved` folder of the project are copied once; `taken_over.log` there says that it is done. Only the sharpness that the engine has chosen for this screen stays in GameUserSettings.ini.
- **Away.** `gl::Away` is asked once for every picture. Alone: another window for half a second (can be switched off), the gamepad in use is gone, or the computer slept: the pause comes with one sentence, and going on is a press of the player. With friends: `Session::away(true)`, then `away::stop` drives instead of the hands (soft brake, nothing else), and the others read "(away)" behind the name (`kAway`, also for whoever sits in the pause menu for longer than 1.5 s).
- **Edition.** `read_valley` reckons a sign from all files that it reads. `version.txt` (step `data` of gl_setup.py, only in Content/Data) brings the date and the sign of the program text. `Hello` carries both; with another sign nobody comes in, and both read who has the older one. The first page shows them small in the corner.
- Tests: `core/test/run.sh saved`, `unreal/test/run_game saves` (and `code friend saves`: the host goes away).

### People answer

Whoever stands within 2.2 m of somebody of the village and looks at him (30 degrees) can say hello: the usual key, "Say hello", or "Talk to Gina" as soon as one knows the name. The player says a short line, the person stops, turns, answers in one to three sentences, sometimes with a question that has two answers, and goes on.
**Unreal has nothing to do for it**: the hint, the subtitles, the answers to choose, the voices and the lips come through the same fields of `Show` as those of the story.

- The words: `story/village.talk` (its first lines explain it), faces in `moods.txt`, voices in `voices.txt`. A new answer: write `== hello_<who>_<n>` with its condition, give it a mood, `tool/voices.py say hello` (records only what is new or has changed), `check who:<who>`, `table`. Numbers go up to 9 for each person, and an old number keeps its text, because its voice hangs on it.
- The rules: `Plot::hello` (who can be spoken to now), `Plot::greet` (which answer: the first one that fits and is new, then the short one, then the old ones again), `Aside` (the running small talk; no step waits for it). Memory: flags `said_ turn_ last_ met_` in the story's state, so it is saved and goes along into the open valley.
- **The story is always first.** `Play::by_use` asks for a hello only when there is no step, letter, door or vehicle for the key (an empty seat in a coach is the one exception: there the person one looks at counts more). When a conversation of the story begins for this player or needs this person, the small talk ends at once. Ruedi at his house, the driver of the bus and the crowd at the end of chapter 7 do not make small talk.
- Not spoken to: whoever drives, sits in a car or a boat, runs out of the way, is on the road, is just sitting down, or walks through the rain to the next roof (`Company::idle`, `village::idle`).
- Several players: a guest asks the host (`Wish::Use` with the place `hello:gina`), everybody near reads and hears it, and the others can talk to other people meanwhile. Mira, Tomas and Aylin say hello with their own voices (`voice_hello_you_1_001_mira`); strangers who play along borrow one of the three.
- Test: `core/test/run.sh hello`.

### What the ear finds (`core/gl_ears.h`, `core/gl_room.h`, `core/gl_crowd.h`, `core/gl_tread.h`)

- Nothing of all this goes over the net: every computer finds it from what it draws anyway. `Stage::around` moves it, `Stage::sounds` puts the loops into the list.
- `ears::Tick`: the watch (`watch_tick`) ticks at the chest of whoever carries the item `watch`; from 12 m (`kFrom`) to 1.5 m (`kFull`) before an open extra that does `add traces 1` it grows from `kBase` to 1. A new paper band in a `.story` file needs no line of code.
- `ears::Feet`: steps, splash and car door of everybody else, 25 m far, the six nearest. `ears::Motors`: starter, running motor, gear change, hand brake. The table of the grounds is `tread::ground`, also for the own feet.
- `rooms::Rooms`: 24 rays twice a second say how closed the place is. `closed` near 1 needs a roof and walls. All numbers of the reverberation stand in `rooms::echoes()`; `Show.room.kind` chooses one, `Room.wet` says how much; `FStage::Ring` hands them to the engine.
- `rooms::Walls`: `Heard.behind` 1 = a wall is between the sound and the ear. The volume is already lowered in the rules, AGlTheatre only takes the high notes away.
- `Crowd`: the village at the bridge, a machine that follows the steps of chapter 7 and the metre of the train; its table `ones()` says who claps when and how fast, `Life.beat` lets the hands meet when `clap_*` is heard. Whoever loads a saved game does not hear it again.
- Loops of places: `data/things.txt`, block `sound` (from `place/st_sound.things`). `Stage::hours` makes the cafe quiet at night.

### Friends in one car, and friends beside the driver (`core/gl_mates.h`)

- **Seats.** Every car and boat has real seats for all its places (`gl_rides.h`): coupe 4, jeep 5, boats 4. Friends of the computer use the same ones (`berths` in `gl_company.h`) and move, or get out, when a player wants their place. `Seat::feet_from/feet_to` tells the body where the ankles have room; it goes through `Life` and `body::Ask` (`GlPerson.cpp` copies it).
- **Kept seats** (`kept_seats`): while Ruedi (c3) or Sepp (c5) rides along, one back seat is his. `Play::taken` and `Play::grant` say no, the key says for whom it is.
- **A second car** (`spares`, from four players on): the white car waits behind the blue one (with eight players the red one as well, because Ruedi needs a seat), the small boat at the jetty, the farm car beside the green one. It is only moved while nobody looks; the white car goes back into the traffic later. The flag `many` lets Klara say so (`c2.talk`).
- **Ropes.** A boat at a jetty, a quay or a slip stays tied up while people get in, also with somebody at the tiller, and rocks on the waves meanwhile (`mates::tied_up`, `Machine::moored`). The first gas of the helmsman unties it (`mates::casts_off`), whether he is the host or a guest. Out on the lake and at a beach there is nothing to tie it to. The saved game has a line `tied NAME`; without it the boat of whoever saved is free. A parked car holds in the same way until its driver gives gas or brakes (`Machine::parked`).
- **Chases and arrivals** ask only the people in the vehicle that carries the person of the story (`Plot::carrier`, `Plot::delivered`), not somebody who stayed behind.
- **Hands beside the driver** (`MateHands`): engine seat 1 has sand and horn, seat 2 the emergency brake, in a boat everybody but the helmsman bails with Space. A guest sends one byte in the third form of `Kind::Mine`, only while he sits there; every message without it ends the work. The host adds it to the hands of the driver; the state carries the byte for everybody, because a guest at the tiller reckons his boat himself (`BoatHands::bail` counts people).

### Conversations and chapter ends belong to all (`core/gl_together.h`)

- **A line** ends when everybody who takes part has pressed (`Chat::ready`) or when the voice is over. `Words::together` is the small line below it ("Ready: Mira, you").
- **An answer** belongs to whoever began; the others read it in `Words::sees` and may answer after `kOthers` (15 s). A talk with the mark `all` (line `all` below its name in a `.talk` file, now only `c7_decide`) is a vote: `kVote` 40 s, the majority; even: whoever carries the watch.
- **The end of a chapter** (a step on `enter` that leads to `chapter`) waits while somebody is further away than `kNear` (30 m), at most `kLeave` (60 s). It is waited only once: the time runs on when everybody gets out for a moment; whoever gets in again after more than `kBack` (20 s) finds what is left of it, but at least 20 s, then 10, 7, 5: so nobody can hang here, however often he gets out. Whoever is far away holds E and is fetched (`Wish::Fetch`, `cast::fetch`). When a paper band of the chapter is still open somebody asks once (`call_seen_<chapter>` in `village.talk`, flag `asked_<chapter>`), alone as well.
- Everything is in the text of the plot (`ready`, `vote`, `leave`), so guests and saved games know it. Older games skip the lines.

### Who is who, and the meeting in the train (`core/gl_cast.h`)

- `Person::part` 0 to 7 (the grandson, Mira, Tomas, Aylin, four guests) decides body, voice, role and items; the number of a player only says who the host is. Never ask `i == 0` for the grandson, ask `part == 0`.
- `Settings::friends` (GlPlay.cpp: a game with a code or a listening host): a new story stands still (`Plot::meeting`) until the host holds E. The train rolls meanwhile and is put back in the dark before the bridge signal (`cast::roll`). `Words::cast`, `cast_mark` and `code` are what the screen shows; `Hands::pick` moves the mark.
- A game keeps the names (`cast PART NAME` in the saved game): the same friend is the same person the next evening. An item of somebody who has left goes to another one and back again when his part is back (`lent`).

### Signs (`core/gl_sign.h`)

One byte in `Stand` (3 bits which sign, 5 bits its age). `signs::keys` reads T, `signs::step` finds the spot that is pointed at and plays `hello_sign_*` on every computer by itself, `signs::show` fills `Life::doing` and `Life::look`. Poses `come_here`, `wait_there`, `thumb_up` are made by formula in `gl_body.h`; a clip with that name in `data/moves.bin` would go before them. `Words::signs` is the row.

### Talks on the rides (`core/gl_ramble.h`)
`ride <id>` in `story/story.txt`: `need`, `on pass <place> | brake loco | skid blue_car | still loco 75`, `do say <id>`. No goal, no step waits for it, no key is taken. `Ramble::step` starts it on the host when everybody who has a line sits in the vehicle and nobody speaks; any other conversation breaks it off; no chat while an `escape` step is open. A guest gets it in the text of the plot (line `along`, unknown to older games, which skip it). It comes out of `Plot::voices()` like every other voice, so faces, lips and subtitles need nothing new. `core/test/test_along.cpp` drives every ride at three speeds: whoever adds or lengthens a talk runs it.

### The other boat (`core/gl_lantern.h`)
`Lantern` (in `Stage`): a boat with a lamp 260 m behind the motor boat, 60 m from the slip as soon as the telephone rings, then without its lamp and away to the river. Models `boat_b`, `story/hand_lamp` with its glow (twice its size), `people/kobel`.

**The last pull** (`core/gl_pull.h`, `Railway::mountain`, `Play::shouts`): the mail carriage never has brakes (`compose`). Behind metre 281 of the siding the collector is down and the motors live on the battery
(`Train::kBattery`, 1.3 times the weight on the slope). `Train::slime` makes the rails slippery, `spin` is how far the wheels have broken loose: they only catch again when the lever comes back or sand falls. The hook holds up to
4.4 km/h (`kGentle`), above it the engine bounces off. Beat holds the brake after the hook has closed until the motors carry her (`firm`), pulls the emergency brake after 15 m the wrong way (`caught`), and if she reaches the end of the siding all stand
coupled at the start again (`crashed`). What Beat and Tomas call out are conversations `call_...` of village.talk, begun by `Plot::call`: subtitles and voices like small talk, but no key belongs to them.

**Swaying and knocking** (`core/gl_sway.h`): `sway()` moves the bodies out of metre and speed only, so it never travels over the net; bogies and wheels stay on the rails. `Stage::rails` plays `joint_1..5` (points and bridge ends: `joint_hard_1..2`)
for every axle of the four bogies nearest to the ear; from 60 to 80 km/h the old loop `rail_joints` takes over. `Nod` is the head of whoever rides. All of it times `Railway::shaking`, the setting "Shaking" of this computer (set in GlPlay.cpp before every step).

## 8. The project

```
unreal/GlacierLine.uproject, Config/DefaultEngine.ini DefaultGame.ini DefaultInput.ini DefaultEditor.ini
unreal/Source/GlacierLine.Target.cs GlacierLineEditor.Target.cs
unreal/Source/GlacierLine/        (runtime)
    GlacierLine.Build.cs  GlacierLine.h .cpp      module, log category LogGlacierLine
    GlCore.h .cpp       the rules, axes, texts, reading files, names of assets
    GlPlay.h .cpp       UGlPlay: reads the valley, holds the session, leads the actors, saves; FGlChoices: what the player has set
    GlPlayer.h .cpp     AGlPlayerController, AGlPawn, AGlGameMode
    GlFriends.h .cpp    FGlFriends: bytes over the internet, friends meet with a short code
    GlWorld.h .cpp      AGlWorld: everything of world.bin, also as a preview in the editor
    GlTheatre.h .cpp    AGlTheatre: Show.things, Show.lights, Show.sounds
    GlSky.h .cpp        AGlSky: sun, moon, stars, atmosphere, clouds, fog, rain, lightning, light of the sky, exposure, MPC_Valley
    GlMeadow.h .cpp     AGlMeadow: grass, flowers and stones around the eye (finished)
    GlHud.h .cpp        words, instruments, menu, in plain Slate
unreal/Source/GlacierLineEditor/  (editor): GlImport.h .cpp  UGlImport, a function library: models from .glm (called from Python)
unreal/Content/Python/gl_setup.py  (and helpers gl_*.py)   does everything on the PC: data, pictures, looks, models, people, sounds, level, check
unreal/test/                       small stand-ins for the parts of Unreal that are used, to compile and run the sources here (never part of the game)
```

Build settings of both modules: `CppStandard = Cpp20`, `bUseUnity = false`, `PCHUsage = UseExplicitOrSharedPCHs`, `bEnableExceptions = false`, include path `../../../core` seen from the module folder.
Config: DirectX 12, Shader Model 6, Lumen with hardware ray tracing, MegaLights, virtual shadow maps, Nanite, Substrate off, no static light, no distance fields,
TSR, motion blur weak, automatic exposure in a narrow range, `r.Streaming.FullyLoadUsedTextures=1`.

`UGlImport` for Python: `import_models(files: Array[str], names: Array[str]) -> int` (number of models made, builds many at once, saves them, writes errors to the log),
`model_is_new(name, stamp) -> bool`, `clean(text) -> str`.

The one map, `/Game/Maps/Valley`, holds only a PlayerStart, one `AGlSky` and one `AGlWorld`. Theatre and meadow are spawned while the game runs, on every computer for itself. No actor is
replicated except the player controllers, and these carry nothing but bytes.

### The order inside one picture

1. `AGlPlayerController::PlayerTick` (before physics) turns keys, mouse and gamepad into `gl::Hands` and gives them to `UGlPlay::Hands`.
2. `UGlPlay::Tick` (a tickable object of the game's world: after the actors, before the camera): `Session::hands`, `step`, sends `take()`, `Session::show(Now)`, then
   `AGlWorld::Follow`, `AGlTheatre::Show`, `AGlSky::Show`, `AGlMeadow::Follow`.
3. The camera manager asks `AGlPawn::CalcCamera`, which answers with `UGlPlay::Now().view`.
4. The widgets of `GlHud` read `UGlPlay::Now().words` when they are painted.

### Keys, lessons and the gamepad's motors (`core/gl_teach.h`, `core/gl_feel.h`)

- The rules write a key as the name of its action, `{sand}`; `GlHud` turns it into the key of the device in the hand (`gl::teach::plain`, `pieces`). **One table**, `gl::teach::actions()`, holds the names for
  keyboard and gamepad: hints, news, goals, lessons and the page Keys all read it. A new key: a line there, a field in `gl::Hands`, and `ReadHands`. The C++ table and `ReadHands` have to say the same.
- Lessons: `Words::lesson`, drawn below the hint. `gl::Teach` counts what was done; `FGlChoices::Learned` keeps it in the settings file. Each lesson goes after two uses, or after two long showings.
- `Session::likes` gives the rules what they need of the settings (view follows the road, shaking). `Show::feel` is what the motors do, `AGlPlayerController::Rumble` the only place that talks to the engine about it.
  A new blow: play its sound and write its name into `Shudder::blows()`.
- The own head when walking (`gl::Gait`) is part of `Show::view`, so nothing of it is done in Unreal. Others never see it.

### Interfaces between the files (the owner may add more, these stay as they are)

```cpp
// GlCore.h: includes gl_game.h, gl_world.h, gl_cover.h, gl_meadow.h, gl_json.h, gl_model.h
namespace GlCore {
    inline FVector Place(const gl::V3& P) { return FVector(100 * P.x, -100 * P.y, 100 * P.z); }              // metres to centimetres
    inline FVector Way(const gl::V3& D) { return FVector(D.x, -D.y, D.z); }                                      // a direction
    inline gl::V3 Metres(const FVector& P) { return gl::V3(P.X / 100, -P.Y / 100, P.Z / 100); }
    FTransform Transform(const gl::Pose& At, double Size = 1);                                                    // place of a model (section 2)
    FMatrix Matrix(const float* M, const gl::V3& At);                                                            // one copy of world.bin: M (3x4, rows) x translate(At), as Unreal wants it, mirrored ones stay mirrored
    FRotator Look(double Yaw, double Pitch, double Roll);                                                         // View of the rules
    FString Text(const std::string& Utf8); std::string Text(const FString& T);
    bool Read(const std::string& Name, std::vector<std::uint8_t>& Out);                                           // a file of the game: Content/Data, in the editor also ../data, ../story, ../sounds, ../looks, ../models. Any thread
    gl::Files Files();                                                                                          // the same for the rules
    FString Clean(const std::string& Name);
    FString Model(const std::string& Name);                                                                      // "/Game/World/Models/one/SM_coach.SM_coach"
    FString Look(const std::string& Lib, const std::string& Slot); FString Picture(const std::string& Id); FString Sound(const std::string& Name);      // full object paths
}

// GlPlay.h (forward declarations of the rules only, no file of core/ in here)
enum class EGlState : uint8 { Reading, Menu, Joining, Playing };                   // Reading: the valley is being read; Menu: the valley lives behind the menu; Joining: waiting for the host
struct FGlStart { FString Chapter; FString Slot; bool bFriends = false; FString Address; };                    // Slot: a saved game; bFriends: others may join; Address: join somebody ("" = play here)
struct FGlSaved { FString Slot, Title; FDateTime When; };
/// what the player has chosen in the settings, kept in choices.txt (GlSaves.h)
struct FGlChoices { FString Name; double Mouse = 1, Volume = 1, Music = .7, Fov = 78, Shake = 1; bool bInvert = false, bSubtitles = true, bInstruments = true; int32 Quality = 3; double Vibration = 1; bool bFollow = true; FString Learned; static FGlChoices& Get(); void Save(); void Apply(); };
class UGlPlay : public UGameInstanceSubsystem, public FTickableGameObject {
public:
    static UGlPlay* Get(const UObject* Near);                                       // null in the editor when no game runs
    EGlState State() const; double Progress() const;                                // 0 to 1, reading and building together
    const FString& Trouble() const;                                                 // a sentence for the player when something went wrong, otherwise empty
    const gl::Show& Now() const;                                                    // always valid, empty before the valley has been read
    std::shared_ptr<const gl::Valley> Valley() const;
    void Begin(const FGlStart& How); void ToMenu(); void Continue();                // the menu calls these. Continue: closes the pause
    bool IsPaused() const; void Pause(bool bOn);                                    // the pause menu is open. A lone player stops the world, with friends it goes on
    TArray<FGlSaved> Saves() const; void SaveNow(); TArray<FString> Friends() const;
    void Hands(const gl::Hands& H);
    void Came(int32 Guest); void Gone(int32 Guest); void Arrived(int32 From, const TArray<uint8>& Bytes);      // from GlPlayer.cpp
};

// GlPlayer.h
class AGlPlayerController : public APlayerController { public: int32 Number = 0; void Send(const uint8* Bytes, int32 Size, bool bSafe); /* cuts safe parcels */ };
class AGlPawn : public APawn;  class AGlGameMode : public AGameModeBase;

// GlWorld.h
class AGlWorld : public AActor { public: void Follow(const gl::Show& Now, float Seconds); bool IsReady() const; double Progress() const; void Clear(); };

// GlTheatre.h
class AGlTheatre : public AActor { public: void Show(const gl::Show& Now, float Seconds); void Clear(); };

// GlSky.h
class AGlSky : public AActor { public: void Show(const gl::Show& Now, float Seconds); /* once per picture; without it (editor) a beautiful morning at Hour */ };

// GlHud.h
namespace GlHud { TSharedRef<SWidget> Make(UGlPlay* Play); bool WantsMouse(); bool Escape(); /* key Esc or the menu button of the gamepad: true if the menu used it */ }
```

Models of people (`GlTheatre`), first one that exists: `/Game/World/People/SK_<who>`, a skeletal mesh whose bones `FGlPerson` (`GlPerson.h`) sets every picture out of `data/moves.bin` and `data/people.json`
(`core/gl_body.h` reckons them; there are no animations of Unreal; `gl.People 0` in the console shows the standing figures instead; one's own body is seen without its head, `gl.Body 0` hides it),
then `/Game/World/Models/people/SM_people_<who>_<act>`, then `SM_people_<who>`. If there is none, nothing is drawn and the log says so once.
A model that has a second model `<name>_glass` (or `_glass` beside it in the world list) gets it as a second part in the same place.

### Friends with a code (`GlFriends.h`)

The second way for the bytes of `gl::Session`. The first one (an address, `ClientTravel`, calls between the player controllers) stays as it is.

- **Which one is used.** `FGlFriends::IsSetUp()`: `GL_FRIENDS` is 1 and the five numbers stand in `Content/Data/friends.json`. Then "with friends" means a code, no `?listen`, and a guest may still type the
  address of somebody whose game has none. `GlacierLine.Build.cs` sets `GL_FRIENDS` to 1 only if the file and the folder `Engine/Source/ThirdParty/EOSSDK` are there: without the file nothing of the service is
  compiled, so it can never stop a build. Only `GlFriends.cpp` knows the names of the library.
- **The contract.** One object without a UObject, game thread, `Tick(Seconds)` once per picture. `Host()`, `Join(Code)`, `Close()`, `State()`, `Code()`, `Trouble()`, `Send(To, Bytes, Size, bSafe)`; it answers with
  `Came`, `Gone`, `Arrived`, always at the very end of its `Tick`, so whoever is called may close it or begin something new. It knows numbers of guests (1 to 7, 0 = the host) and bytes, nothing of the game.
- **Both computers stay in their own standalone world.** `UGlPlay::FInside::bByCode` says that the object carries the bytes; `HangUp()` ends it wherever a game ends (`Enter`, `Go`, `Back`, `Begin`).
  A host who cannot reach the service plays on and it is tried again every 15 s; a guest goes back to the menu with a sentence.
- **The way in.** Device id, sign in, (new user), then the host opens a lobby whose number is `GlacierLine` and the code; the guest looks for it, goes in, asks for its owner and says Hello until Welcome comes. The host only
  takes lines from members of his lobby. The lobby carries nothing of the game; if the service forgets it, it is made again with the same code and nobody notices.
- **The packets.** Channel 0, reliable and ordered: the first byte is 0 or 1 (a piece of `FGlPieces`) or a word: 2 Hello and 3 Welcome with the number of the visit, 4 Bye with a reason, 5 Pulse. Channel 1, unreliable: the last
  byte of the number of the visit, then the parcel (at most 900 bytes). So nothing of an old visit reaches a new one.
- **Time.** 30 s for each step, 90 s of silence and somebody is gone (the first loading of the valley holds the game thread for long), a pulse after 3 s without anything else, 1 s for the good-bye before the line is cut. A new game waits for the end of the old one by itself.
- **Calls of the library** only write a note, found by a number and never by a pointer. A call that comes after the end finds nobody.
- **Tests:** `./build.sh run friends` (the class alone: eight players, a ninth, breaks of every kind) and `./build.sh run code chapter=c1 sec=20` (two games), with the small service in `test/fake/fake_eos.cpp`.

### The village lives (`core/gl_village.h`)

A line of `stations()` with the place `walk:ROUND` or `walk:ROUND:side` (two who go together) sends somebody on a closed round of 720 s or a whole part of it. One word, because the second word of a line is always a place or a vehicle.

- **Where somebody is follows from `Play::clock` alone**, so every computer shows the same without a word over the line. Only near the player each computer adds something of its own (`Extra::rove`): a curve round him, a wait, a look, a nod.
  Both fade away again, so he comes back to the place that the clock says.
- **The way of the day is planned beforehand.** Points, stops and times in the tables were searched so that nobody comes nearer than about .6 m to anybody and nobody nearer than 1.2 m to a place of the story. Who changes one stop must run
  `run.sh village`, which walks every round and compares all who are out in the same chapter.
- **Cars do not see these people**: they wait at the kerb themselves (`car_comes`).
- **Rain, storm and night:** a round without a roof is not gone; people come and go only where nobody looks.
- `kThingsInHands` (gl_village.h) is on: photographs, telephones, books and newspapers are held for real. Off, the villagers only look around.

## 9. Style

Short, dense, readable C++ and Python as in the files that exist: long lines are fine, plain words for names, a comment says why and not what, no empty phrases.
Text that a player or the user reads: simple English without dashes inside sentences.
