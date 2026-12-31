# Known limitations

## Not tested

- **Real graphics hardware.** Everything was drawn in software during development. Frame rate, and how well Auto quality adapts, are unknown. See [PERFORMANCE.md](PERFORMANCE.md).
- **Browsers other than Chromium.** The game needs WebGL 2 and import maps, which current Firefox and Safari support, but neither was run.
- **Real controllers and phones.** Controllers were simulated at the browser's gamepad interface. Touch was tested on an emulated Pixel 7.
- **Sound by ear.** The takes were chosen by measuring them and by asking a listening AI model what it heard. The mix was balanced by measuring. No person had listened to it when this was written, so expect to want changes. Volumes for effects, voices and music are separate in Options.

## In the game

- Local play only. There is no online mode.
- Fighters do not mirror their stance. The Outlaw, Ronin and Tempest lead with the left foot, so on the right-hand side they show more back than chest. The camera leans to keep both readable.
- Four or five rounds in ten between CPU fighters end in a ring-out. The CPU does not respect the open edge as much as a careful player would.
- Cloth is solved with joint chains and capsules. It has no contact between cloth and cloth, so in fast turns a wide sleeve or a skirt panel can still pass through the body or another panel. The game hides most of this by drawing layers in dressing order; in Blender, the Tempest's thighs can show through her skirt in deep stances.
- In the fastest changes of direction, a few frames long, a forearm can still turn further than a real one would. The numbers are in [TESTS.md](TESTS.md).
- The Ronin's held drawings are switched off while training shows hit volumes, so that the picture and the volumes always agree. There he moves smoothly.
- The two men grunt, the two women make no voice sound at all, and nobody speaks but the director.
- One arena.

## In the Blender files

- The game plays baked clip data. Clips edited in Blender reach it through `blender/pipeline/from_blend.py`, not automatically.
- The Ronin's ink outline and the Tempest's water are drawn by the game's shaders and are not in the files.
- The Blender materials are the baked textures on a standard surface, so skin and cloth look plainer than in the game.

## Research

Several references in the brief could not be opened or watched. They are listed under *Not seen* in [RESEARCH.md](RESEARCH.md).
