# Performance

Measured with `node tools/measure.mjs`. Raw numbers: [performance.json](research/performance.json).

**Not measured: frame rate on a real graphics card.** The machine used for development has none, and draws in software. What follows is the processor cost, the workload handed to the GPU, and memory.

## JavaScript per frame

One Xeon core at 2.10 GHz, High quality, 1,500 frames of CPU-versus-CPU fighting per pairing. The time covers simulation, animation, cloth, effects and cameras. A 60 Hz frame has 16.7 ms.

| Pairing | Mean | 99th percentile | Worst | Draw calls | Triangles |
| --- | ---: | ---: | ---: | ---: | ---: |
| Outlaw v Ronin | 0.63 ms | 1.4 ms | 5.2 ms | 93 | 1.12 M |
| Outlaw v Hunter | 0.33 | 0.8 | 1.4 | 98 | 0.90 M |
| Outlaw v Tempest | 0.59 | 1.1 | 1.7 | 95 | 1.06 M |
| Ronin v Hunter | 0.49 | 1.1 | 3.1 | 129 | 1.03 M |
| Ronin v Tempest | 0.77 | 1.3 | 2.2 | 93 | 1.12 M |
| Hunter v Tempest | 0.54 | 1.0 | 8.1 | 77 | 0.96 M |

Draw calls and triangles are the highest of four samples, shadows included. The opening peaks at 0.74 M triangles, the fighter select at 0.79 M, the menu at 0.12 M.

## Memory and download

| | |
| --- | --- |
| Download | 53 MB for picture and code, plus 8.7 MB of sound. 35 MB of it is models. Each fight theme (about 1 MB) is only fetched when that opponent is |
| Music in memory | about 30 MB for each piece, unpacked. At most three are kept |
| Load time, local disk | 5 to 6 s, mostly decoding |
| JavaScript heap | 237 MB after loading, 242 MB after six more fights |
| Textures on High | 198 million texels, about 1 GB of video memory with mipmaps |
| Textures on Medium | 144 million texels |
| Textures on Low, and on phones | 47 million texels, about 250 MB |

## Built-in safeguards

- The simulation always runs at 60 steps a second. A slow machine drops drawn frames, not game speed.
- Auto quality watches frame time. After about 90 late frames it lowers resolution in steps to 62%, then moves down one quality level.
- Fights draw a reduced copy of the workshop: 149,000 triangles instead of 550,000.
- Forty round trips between menu, benches and stage leave the number of scene objects, geometries and textures unchanged (browser test).
