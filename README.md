# BlackHoleeee

A sandbox of browser-native 3D experiments built with Three.js. No build step in any of them.
Most are a single `index.html` you can open directly; FRAMEBREAK runs from its web page or a local web server.

## Projects

### 🎬 [FRAMEBREAK: Animation Fight Club](framebreak/)

A 3D fighting game set in an animation workshop after hours. A clay boxer, an ink swordsman, a
modular machine and a water stylist step off their benches onto a turntable stage. Versus, CPU,
training with frame data, and replays cut by the game's own cameras. Every model, rig and clip
was built from code in Blender and Python, and the editable `.blend` files are included. The sound,
voices and music were made with ElevenLabs.

**▶ [Play it](https://veeethefirstofhisname.github.io/BlackHoleeee/framebreak/)** · [source](framebreak/) · [Blender files](framebreak/blender/scenes/) · [move list](framebreak/docs/MOVES.md)

### 🌊 [Saltwind Cove](ocean/)

A WebGPU ocean you can walk, swim, sail and dive in. It has FFT waves, breakers that curl and
plunge on a sandbar, a boat with a real Kelvin wake, a fishing village, a reef and a humpback
whale, all built with three.js TSL, plus volumetric clouds, a physical sky and real recorded
sound.

**▶ [Open it](https://badboyvee.github.io/BlackHoleeee/ocean/)** · [source](ocean/) · [prompt](ocean/PROMPT.md)

### 🚋 [Skyline Tram](skyline-tram/)

Drive a retro aerial tram along a rail loop between two islands floating above a sea of clouds.
Warm low-poly Ghibli-seaside styling, a passenger comfort system that rewards smooth driving,
station stops with boarding passengers, and a workshop where you bolt new parts onto the tram.

**▶ [Play it](https://badboyvee.github.io/BlackHoleeee/skyline-tram/)** · [source & prompt](skyline-tram/)

### 🏛️ [Seven Wonders](seven-wonders/)

The Seven Wonders of the Ancient World gathered on one island. Travel through time and watch
them rise and fall, hunt for seven hidden relics, take the Oracle's quiz, and watch the island
turn from dawn to night. Synthesised music and sound, ships, gulls and fireworks, all in one file.

**▶ [Play it](https://badboyvee.github.io/BlackHoleeee/seven-wonders/)** · [source](seven-wonders/)

### 🚗 [BMW M5 CS](bmw-m5-cs/)

A procedural BMW M5 CS model rendered in a studio lighting setup.

**▶ [View it](https://badboyvee.github.io/BlackHoleeee/bmw-m5-cs/)** · [source](bmw-m5-cs/)

## People

Every realistic human character in new work here starts from a MetaHuman. The tools and the steps are in
[metahuman/](metahuman/), and the rule itself is in [CLAUDE.md](CLAUDE.md).

## Hosting

`netlify.toml` publishes `bmw-m5-cs/` as the Netlify site root. GitHub Pages serves the whole
repository, so each project is reachable at `badboyvee.github.io/BlackHoleeee/<project>/`.
