# Research notes

What was studied before and during production, what it changed, and what could not be seen.

## Nightglass Kestrel, built and measured

[Nightglass Kestrel](https://github.com/kevintngo/nightglass-kestrel) (MIT, Kevin Ngo) was cloned, installed, built and tested here: `npm test` passed 21 of 21, and the GLB and Blender exports were both produced. Its source was not modified, and none of its models, clips or code are in this game.

What the package contains: two skins on one skeleton, five four-second clips at 60 fps, a weapon socket per clip, and fifteen contact marks (greatsword 49, 90, 110, 159; spear 50, 65, 148; daggers 43, 88, 126, 149; hammer 47, 138; bow 50, 146).

`tools/research/kestrel_study.py` opens the exported Blender file, samples all 241 frames of each clip, and draws the measured weapon path on twelve rendered frames.

![Twelve annotated frames](research/sheet.jpg)

| Strike | Contact | Tip speed peaks | Peak | At contact | Hips before, at contact | Tip slow after |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| Greatsword thrust | 49 | 45 | 13.1 m/s | 1.5 m/s | 0.86, 0.68 m | 0 frames |
| Greatsword rising cut | 90 | 89 | 45.6 | 43.8 | 0.89, 0.84 | flows on |
| Greatsword cleave | 159 | 158 | 61.5 | 43.1 | 1.21, 0.59 | 2 |
| Spear sweep | 148 | 147 | 27.4 | 24.9 | 0.99, 0.59 | 6 |
| Daggers low cross | 149 | 146 | 31.9 | 13.0 | 1.34, 0.54 | 4 |
| Hammer slam | 138 | 135 | 47.3 | 23.3 | 1.41, 0.59 | 1 |

All values are in [measurements.json](research/measurements.json).

**What it taught us**

1. A swing should connect at its fastest frame, or up to three frames after it. A thrust connects after the peak, at full reach.
2. The heaviest blows drop the hips 0.4 to 0.8 m, and the drop happens *through* the contact.
3. After a heavy contact the weapon stops within one to six frames. The stop, held, reads as weight before any hit-stop is added.
4. In turning cuts the pelvis leads the chest by one to five frames.

**Did we follow it?** `tools/research/own_clips.mjs` runs the same test on our clips. 28 of 30 strikes peak inside their active window or within three frames before it. The two that do not are the Ronin's shield thrust, whose blade swings into line before it extends, and the Hunter's spinning sweep, whose wind-up cut is faster than the one that hits. Heavy attacks drop the hips 0.1 to 0.2 m and sweeps 0.35 to 0.45 m, less than Kestrel's heaviest blows, because ours start low, in a fighting stance, and have to return to it. Per-move numbers are in [own_clips.json](research/own_clips.json).

The study paid off a second time late in production. Running its measurements on our own walk cycles showed the hips dropping 36 cm once per step, a fault that still frames had hidden.

## Read, and what it changed

- **[Hitstop Animation System](https://www.maoboulve.com/hitstop-system.html)** (project page). It separates a hard pause plus a decaying shake for the defender from a slow-down for the attacker, and lets the animation mark the frame to hold. Here both freeze in the simulation so results stay exact, and the view makes the struck body rattle while the striker keeps creeping through the pose.
- **[Motion Warping](https://dev.epicgames.com/documentation/unreal-engine/motion-warping-in-unreal-engine)** (Unreal documentation). A window inside a clip bends its own root motion toward a target. `planWarp` in `src/sim/world.js` does this: each move names a window and limits, and the strike point is placed on the opponent at the hit frame.
- **[Animation Montage](https://dev.epicgames.com/documentation/unreal-engine/animation-montage-in-unreal-engine)** (Unreal documentation). Sections, branch points and notifies. The equivalents here are cancel windows with a list of allowed follow-ups, and `marks` baked into every clip that trigger steps, whooshes, slams and steam.

### Guilty Gear Xrd

**[GuiltyGear Xrd's Art Style: The X Factor Between 2D and 3D](https://media.gdcvault.com/gdc2015/presentations/Motomura_Junya_GuiltyGearXrd.pdf)**, Junya C. Motomura, Arc System Works, GDC 2015. All 34 slides and their speaker notes were read. The trailer and the live demonstrations are not part of the file.

It became readable only at the end of production, and it still changed the game:

| What the talk says | What we did |
| --- | --- |
| Turn off interpolation: "every frame is a key frame". Hold a drawing, then replace it | The Ronin's frame-skip slash and Dragon Stroke now work this way. Each has a list of frames on which a new drawing appears, and nothing moves in between, cloth included. In the painting the opponent follows the same drawings. The lists are markers on the Actions in `ronin.blend`, because timing is the animator's decision |
| What makes it look drawn is the artist's intention, not a clever calculation | The drawings are not evenly spaced. They come quickly into a cut and are held long after it |
| Outlines are an inflated hull whose width is painted per vertex, down to nothing | The Ronin's ink outline was already built like this |
| Every character has a light of their own, set again for every shot | Close-ups here were already lit shot by shot |

Three things we chose not to follow. Everybody else keeps smooth motion, because the brief asks for interpolated rendering and because clay, steel and water are not drawings. Cloth stays simulated, which the talk avoids and the brief asks for. Limbs are not scaled up toward the camera.

The red ghost the frame-skip leaves behind is ours, not theirs. Animators see their previous drawing through the paper in red, and this game is set in an animation workshop.

## Not seen

Nothing below should be read as studied footage.

- The two YouTube videos, the Guilty Gear Strive movie page, and gameplay footage of the named reference characters were **not watched**. This environment has no way to view video.
- The official character pages for Nagoriyuki, Marisa, Genji and Nilah were **not opened**. The fighters were designed from the written brief.
- The immersive-menu post by @tinyponds returned only its caption ("immersive menu") and date. The clip was **not seen**; the in-world menu follows the brief's description.
