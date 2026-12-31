# Performance

Measured with `node tools/measure.mjs`. Raw numbers: [performance.json](research/performance.json).

**Not measured: frame rate on a real graphics card.** The machine used for development has none, and draws in software. What follows is the processor cost, the workload handed to the GPU, and memory.

## JavaScript per frame

One Xeon core at 2.10 GHz, High quality, 1,500 frames of CPU-versus-CPU fighting per pairing. The time covers simulation, animation, cloth, effects and cameras. A 60 Hz frame has 16.7 ms.

| Pairing | Mean | 99th percentile | Worst | Draw calls | Triangles |
| --- | ---: | ---: | ---: | ---: | ---: |
| Outlaw v Ronin | 0.62 ms | 1.5 ms | 4.9 ms | 81 | 1.09 M |
| Outlaw v Hunter | 0.29 | 1.0 | 1.5 | 81 | 0.90 M |
| Outlaw v Tempest | 0.58 | 1.1 | 2.2 | 85 | 1.05 M |
| Ronin v Hunter | 0.56 | 1.1 | 3.0 | 118 | 1.03 M |
| Ronin v Tempest | 0.77 | 1.4 | 1.8 | 80 | 1.07 M |
| Hunter v Tempest | 0.57 | 1.1 | 1.6 | 88 | 0.98 M |

Draw calls and triangles are the highest of four samples, shadows included. The opening peaks at 0.74 M triangles, the fighter select at 0.79 M, the menu at 0.12 M.

## Memory and download

| | |
| --- | --- |
| Download | 53 MB for picture and code, plus 2.7 MB of sound. 35 MB of it is models |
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
