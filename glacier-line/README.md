# Glacier Line

A miniature Swiss Alpine railway in 3D, built with Three.js and drawn entirely in code. A red
locomotive pulls seven panorama coaches over a curved stone viaduct and straight into a tunnel
in the cliff. Far below lies a turquoise glacier lake, with dense forest, winding roads, a small
village and snow peaks around it.

The bridge takes after the Landwasser Viaduct, the water and the mountains after Lake Brienz.
There are no image, model or sound files. It's one `index.html`, with no build step.

## Play

**https://badboyvee.github.io/BlackHoleeee/glacier-line/**

Or download [`index.html`](index.html) and open it in any modern browser. Three.js loads from a
CDN, so nothing else is needed.

## Controls

| Input | Action |
| --- | --- |
| Drag, or arrow keys | Look round |
| Scroll, pinch, or `+` / `-` | Come closer, step back |
| `Shift` + drag, right drag, or two fingers | Move sideways |
| `1` to `0`, or the stops in the strip | Viaduct, follow, cab, window seat, village, steamer, cable car, gorge, model, tour |
| Clock slider | Time of day, from sunrise to a moonlit night |
| Click the train, steamer, cable car or church | Sound the horn, take a seat, go aboard, ride up, ring the bell |
| `H` / `S` | Horn, sound on or off |
| `C` / `F` / `Esc` | Hide the controls, full screen, back to the view |
| More | Map of the line, train speed, miniature effect, picture quality, let the day pass |

## What's in it

- **The viaduct.** Six arches, 142 m long on a curve of 100 m radius, with the rails 65 m up. It
  has coursed masonry, cut arch stones, parapets and railings, and it ends at a portal in the
  cliff face.
- **The line.** A closed loop of 1,425 m with three tunnels and a station. Two trains run on it
  and stop at the village. The coaches are furnished and full of people, and the speedometer in
  the cab follows the train.
- **The land.** Summits and spurs are placed by hand, then a river erosion model carves them. The
  great cliff is a solid volume with beds, joints and overhangs, and the waterfall finds its own
  way down it. About 46,000 trees and shrubs stand on the slopes at top quality.
- **The lake.** Rock flour gives it the colour, milkier near the shore. It has gusts, glitter and
  a true mirror image.
- **Seefluh.** 44 buildings with a church, a hotel and a landing stage. Around them move a paddle
  steamer, sailing boats, a cable car, cars, yellow buses, cows, swans, birds and gliders.
- **Light.** The colours of the sky come from sunlight scattered in air and haze, and the clouds
  are marched as volumes. After dusk the windows, street lamps and train lights come on.
- **The model.** Step far enough back and the world beyond the edges is gone. What stays is a
  1:220 model with its rock layers cut open, on a walnut stand in a gallery.
- **Sound.** Wind, water, wheels over rail joints, horn and bells are all synthesised. It is
  silent until you ask for it.

## Notes if you want to hack on it

Everything lives in `index.html`: markup and CSS at the top, then one ES module in numbered
sections, from the noise and layout helpers to the terrain, bridge, train, village and camera.

- One unit is one metre. North is `-Z` and east is `+X`.
- The page measures its own frame time and lowers or raises the picture quality to match. Add
  `?q=low`, `?q=mid` or `?q=high` to choose how much gets built in the first place.
- A view can be linked directly, for example `#village`, `#cab` or `#model`.
- The bridge is described by `VIA`, the railway by `RAIL` and the roads by `ROADS`. Terrain,
  masonry, track, tunnels and trees all follow from them.
- The names and numbers on the train are drawn in section 14, THE TRAIN, so changing them to
  another railway is a small job.
