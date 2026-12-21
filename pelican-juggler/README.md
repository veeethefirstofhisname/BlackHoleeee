# Pelican Juggler — Four Seasons Ride

A brown pelican in a waistcoat, silk scarf and bowler hat rides a cream-and-teal bicycle and
juggles glossy bowling balls while spring, summer, autumn and winter scroll past. It is rendered
in real time with Three.js (WebGL 2). Everything, from the feathers to the sky, is generated in
code: no image, model or sound files, and no network requests.

`index.html` is a single self-contained file. Open it straight from disk.

## Controls

| Control | Key | Action |
| --- | --- | --- |
| All 4 Seasons | `0` | Four seasons side by side |
| Spring / Summer / Autumn / Winter, or click a band | `1`–`4` | Wipe that season to full screen |
| Speed slider | | 0.5× to 3× |
| + Ball / − Ball | `+` / `-` | Juggle up to 5 balls |
| Trick | `T` | Behind-the-back or under-the-wing throw |
| Ring Bell | `B` | Sound-wave arcs and a chime |
| Toss Fish, or click the pelican | `F` | A fish arcs into the pouch |
| Pause | space | |
| Save Photo | | Download the current frame as a PNG |

Add `?season=spring` (or `summer`, `autumn`, `winter`) to the address to start in one season.

The four-season view draws the scene once for each band, so it is the heaviest mode. The render
resolution drops automatically on slower machines.

## The pelican

Plumage and bare parts follow an adult brown pelican rather than a storybook palette: cream head,
chestnut nape, silver-grey back, dark slate legs with all four toes webbed, a horn-to-orange bill
with a red hooked tip and a dusky pouch.

## Building

The sources are in `src/`. After changing them, rebuild `index.html`:

```bash
npm install
npm run build
```
