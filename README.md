# BlackHoleeee

A sandbox of 3D experiments. Most are single-file, browser-native Three.js projects with no build
step: an `index.html` you can open directly. One is an animated film rendered from Python.

## Projects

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

### 🍼 [Don't Wake the Baby](dont-wake-the-baby/)

A 60-second animated short made entirely by code: a secret toy-car championship around a sleeping
baby, and the miniature disaster when he wakes. Python generates every mesh, texture, animation,
collision and sound, and Blender renders it. Unlike the other projects, this one is a film with a build step.

**▶ [Watch it](dont-wake-the-baby/out/dont_wake_the_baby.mp4)** · [source & how to render](dont-wake-the-baby/)

## Hosting

`netlify.toml` publishes `bmw-m5-cs/` as the Netlify site root. GitHub Pages serves the whole
repository, so each project is reachable at `badboyvee.github.io/BlackHoleeee/<project>/`.
