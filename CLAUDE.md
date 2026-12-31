# Notes for coding agents

## People are MetaHumans

The owner's standing rule, given on 31 December 2026: **MetaHuman is part of every game built from now on.** Every realistic human character starts from a MetaHuman, whether the game is made in Blender or in Unreal Engine. Plan for it at the start of a new game, and say in the plan who makes the MetaHumans and when.

- **How:** [metahuman/README.md](metahuman/README.md). `metahuman/import_metahuman.py` turns a MetaHuman export into a Blender file and a game-ready GLB. In Unreal Engine, use the MetaHuman Creator plugin and assemble the character there.
- **No export yet?** MetaHuman Creator runs inside Unreal Engine on a computer with a strong graphics card and a signed-in Epic account, so it cannot be run in a cloud container. The owner has said they may have a rented GPU: [metahuman/README.md](metahuman/README.md#on-a-rented-gpu) says what it must be able to do. Ask the owner for the DCC Export and carry on with everything else. Do not quietly fall back to another base body. If a stand-in is needed to keep going, say that it is one.
- **Hair and clothes** are not in the export. Make them in Blender, on the MetaHuman's own body.
- **Never commit a person.** This repository is public. Exports, `.dna` files and their textures stay out of it (`metahuman/characters/` is ignored). A finished game may ship its characters.
- **Never use MetaHumans to train or test an AI model.** Epic's terms forbid it. Building with them with an AI's help is allowed.
- **Characters with nothing human to see**, such as creatures, full robots and cartoons, are not covered.
- **FRAMEBREAK** is older than this rule and stays as it is: its four fighters stand on a MakeHuman body, and the owner has not asked for them to be replaced.
