# MetaHuman

Every realistic person in the games made here from now on starts from a [MetaHuman](https://www.metahuman.com/), Epic's system for lifelike digital people. This folder holds what is needed to use one outside Unreal Engine.

| | |
| --- | --- |
| `openriglogic/` | Epic's own library for reading MetaHuman files and working out their expressions. Version 5.8, unchanged except that its tests and examples are left out, under the MIT licence |
| `build.sh` | Compiles it, once per machine, in about a minute |
| `import_metahuman.py` | Turns an export into a Blender file and a model for a game |
| `test_import.py` | Checks the importer on a stand-in person it writes itself |
| `characters/` | Where people land. Nothing in it is ever committed |

## 1. Make the person (on a computer)

MetaHuman Creator is part of Unreal Engine, so it needs a real computer: a phone or a cloud container cannot run it. Epic recommends a graphics card like an RTX 3070 with 8 GB of its own memory, 32 GB of RAM and an internet connection.

1. Install the Epic Games Launcher, sign in with a free Epic account, and install Unreal Engine 5.8 with MetaHuman Core Data.
2. Open a project and turn on the **MetaHuman Creator** plugin.
3. Make the person. Rig them when asked: only a rigged character can be exported.
4. Choose **Export > DCC Export**. The result is one zip with the head, the body and the textures.

### On a rented GPU

A rented machine can do step 1 if it is a whole computer with a desktop to see and click, not only a place to run AI code.

| | |
| --- | --- |
| Graphics card | One made for drawing pictures, with 8 GB or more: an RTX 3070, 4090 or A6000, for example. Cards made only for AI work, such as the A100 and H100, are a poor fit |
| System | Windows with remote desktop is the simplest. Linux works too: MetaHuman Creator has run there since Unreal Engine 5.7 |
| Memory and disk | 32 GB of RAM. About 150 GB of free disk, as an estimate |
| Internet | Open, because Epic's servers do part of the rigging and the skin |

Copy the finished zips off before the rental ends: a rented machine is usually wiped.

## 2. Bring them into Blender and the game

```
pip install bpy
metahuman/build.sh
python3 metahuman/import_metahuman.py ronin.zip --name ronin
```

This writes `characters/ronin/ronin.blend`, `ronin.glb` and `report.json`.

- **Skeleton:** the joints a game animates. The hundreds of small face joints are folded into the head.
- **Face:** fifteen expressions, from a blink to a shout, worked out by Epic's rig logic and stored as shapes. They have the names FRAMEBREAK's faces already use.
- **Size:** `--head-lod` and `--body-lod` choose how fine it is. 0 is the finest. The defaults suit a phone: about 16,000 triangles for a head. Use 1 for a hero on a computer.
- **Not in Epic's export:** hair and clothes. Make those in Blender.
- `report.json` lists every texture that was used and every one that was not found.

In an Unreal Engine project none of this is needed: assemble the character with MetaHuman Creator and use it directly.

## What Epic allows

Checked on 31 December 2026 through search results from Epic's own pages, not in the licence text itself. Read [the licence](https://www.metahuman.com/license) before a paid release.

- MetaHumans may be used in any engine or creative software, web games included, without royalties.
- It is free for anyone making under $1 million a year.
- They may not be used to train or test AI, or to build a database. Using AI tools while working with them is allowed.
- Epic's pages do not say whether raw character files may be posted publicly. That is why none are kept here.

MetaHuman, OpenRigLogic and Unreal Engine are trademarks of Epic Games. This folder is not made or endorsed by Epic.

## What has been tested

- `test_import.py`: a stand-in written with Epic's library, with a body and a head in two different axis systems. It checks size, direction, skeleton, skin, one expression, textures and the finished GLB.
- Two real sample heads from Epic were converted on the machine this was written on. On the first, all fifteen expressions looked right in Blender. The second opened in three.js and smiled. Epic's terms do not let those samples be passed on, so neither they nor their pictures are here.
- **Not tested yet:** a complete export from MetaHuman Creator 5.8, with a real body and real textures. The names of its texture files are matched by the words in them, so check `report.json` the first time.
