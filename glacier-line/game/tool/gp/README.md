# How the people of the game are built

Copies of the scripts that make a person in Blender. They run from the working folder `B/py`, beside the scripts of the film (`glacier-line/blender/`: cast, people, lib, face, drape, placket, complexion ...), and need the add-on MPFB (body kit of MakeHuman) with its CC0 clothes packs.

| script | what it does |
|---|---|
| `gp_cast.py` | who the people are: age, height, build, skin, eyes, hair |
| `gp_face.py`, `gp_faceskin.py`, `gp_skin.py` | shape of the head, lids, ears; skin, freckles, veins, iris |
| `gp_hair.py` | hair in locks, brows, lashes, beard (with `locks.py`, `brows.py` of the film) |
| `gp_wear.py` | who wears what |
| `gp_tailor.py`, `gp_sew.py` | cutting, cloth simulation, seams, collars, pockets, buttons; knitwear, shoes, hats, belt, braces, apron |
| `gp_things.py` | bags, cameras, watches, rope |
| `gp.py` | puts it together step by step: body, clothes, skin, head |
| `gp_look.py`, `gp_cover.py` | pictures; proof that no skin comes through the clothes |
| `rebuild.sh`, `again.sh` | person, figure and sheet of pictures in one go; only the second half again |
| `worker.sh` | works through a list of people one after the other |
| `try.py`, `now.sh` | one garment on a grey head, in a few minutes |
| `holdtest.py`, `stretch.py`, `armtest.py` | does everything stay whole in motion: cuffs, hems, raised arms |
| `skintest.py`, `scalp.py`, `seams.py` | only the picture of the skin; the colours of the head, and the jumps at the seams of the picture, in numbers |
| `sides.py`, `strays.py`, `jumps.py` | weights in numbers: points on the wrong side of the body, pieces that drift apart, sudden changes |
| `bust.py`, `headtest.py` | heads alone, before and after a change |
| `nf.sh` | the second half of a figure into a private folder, to compare two ways |

Then `../figure.sh` turns the person into the figure for Unreal. See `../PEOPLE.md`.
