# Credits

## Made for this game

The four fighters, their costumes, hair, weapons, rigs, face shapes and all 183 animation clips; the workshop, its turntable stage, the sign and the four benches; the effects and the ink dragon. All of it was built from code, in Blender 5.3 and Python. No motion capture, no bought or downloaded characters.

The Outlaw, the Ronin, the Hunter and the Tempest are original characters.

## Sound, voices and music

Made with [ElevenLabs](https://elevenlabs.io) on a paid plan, then chosen, cut, levelled and mixed for this game by `tools/sound/build.py`. They are AI-generated.

| What | Model |
| --- | --- |
| Sound effects, grunts and shouts | Sound Effects v3 |
| Four fighter themes, menu, opening and victory music | Music v2.5 |
| Spoken lines | Eleven v4, with these library voices: Ryan (the director), Harry (the Outlaw), Kaelen (the Ronin), Emma (the Hunter), Nadine (the Tempest) |

The chosen takes and their generation numbers are in `tools/sound/takes/` and `tools/sound/takes.json`. The one exception is the pip on the film leader, a plain 1 kHz tone, as on real ones.

## Building blocks

| What | Used for | Licence |
| --- | --- | --- |
| [MakeHuman](https://static.makehumancommunity.org/) base mesh, body and face targets | starting point for the fighters' bodies | CC0 |
| [Poly Haven](https://polyhaven.com) models, textures and one light environment | benches, tools, furniture, surfaces, reflections | CC0 |
| [three.js](https://threejs.org) 0.188 | rendering | MIT |
| [meshoptimizer](https://github.com/zeux/meshoptimizer) | compressing models | MIT |
| [Anton](https://fonts.google.com/specimen/Anton), [Barlow Condensed](https://fonts.google.com/specimen/Barlow+Condensed) | titles, interface | SIL Open Font License 1.1 |
| [Special Elite](https://fonts.google.com/specimen/Special+Elite) | slate and typewritten labels | Apache 2.0 |
| [Intel Open Image Denoise](https://www.openimagedenoise.org) | cleaning the baked lighting | Apache 2.0 |

Every Poly Haven asset with its author is listed in [docs/ASSETS.md](docs/ASSETS.md). Font licence texts are in `assets/fonts/licenses/`.

## Studied, not used

[Nightglass Kestrel](https://github.com/kevintngo/nightglass-kestrel) by Kevin Ngo (MIT) was built and measured to learn how its clips carry weight. None of its models, clips or code are in this game. The notes are in [docs/RESEARCH.md](docs/RESEARCH.md).

The brief named published games and characters as inspiration for tone. Nothing was copied from any of them.
