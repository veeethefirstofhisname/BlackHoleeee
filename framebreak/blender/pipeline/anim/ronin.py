"""RONIN performance: economy. Long stillness, one decisive line, then the blade is already finishing its arc."""
import math

import numpy as np

from anim.dsl import Book, add, mix

POINTS = {'tip': ('weapon_r', 0, .80, 0), 'mid': ('weapon_r', 0, .50, 0), 'guard': ('weapon_r', 0, .16, 0)}

# chudan: hands a forearm's length ahead of the belt, right under the guard, left at the pommel, point at the opponent's throat
STANCE = dict(
    hip=(-.02, -.115, 0), pelvis=(-26, 3, 0), chest=(-18, 5, 0), head=(-2, 4, 0),
    lh=(.28, -.30, .10), rh=(.34, -.22, -.08), sword=(.44, -.25, -.03, 3, 30, 4), two=1, sheath=0, inline=0, drawn=0, koi=0, swing=0, le=6, re=10, lw=(0, 0, 0), rw=(0, 0, 0),
    lf=(.30, .11, 0, -4, 0), rf=(-.26, -.13, 0, -58, 6), lk=4, rk=6, gl='grip', gr='grip', face={'brow_down': .45, 'press': .35, 'squint': .25})
CALM = {'brow_down': .3, 'press': .3}
KIAI = {'shout': .9, 'brow_down': 1, 'squint': .2}
FOCUS = {'brow_down': .9, 'squint': .5, 'press': .5}


def clips(rig):
    b = Book(rig, STANCE,
             block=dict(sword=(.38, -.04, -.13, -20, 62, -10), two=1, chest=(-22, 2, 0)),
             block_low=dict(sword=(.40, -.30, -.03, 10, -30, 10), two=1),
             crouch=dict(sword=(.42, -.22, -.03, 4, 34, 4)))
    S, A = b.stance, b.add
    b.breathe('idle', 132, .9)
    # suriashi: the feet never quite leave the floor
    b.gait('walk_f', 36, (.66, 0), lift=.016, duty=.60, bob=.005, twist=3, heel=12, toe=-3, arm=.008)
    b.gait('walk_b', 38, (-.58, 0), order=('r', 'l'), lift=.016, duty=.62, bob=.005, twist=-2, arm=.006)
    b.gait('side_l', 32, (0, .58), order=('l', 'r'), lift=.02, duty=.57, bob=.005, twist=0, arm=.004)
    b.gait('side_r', 32, (0, -.58), order=('r', 'l'), lift=.02, duty=.57, bob=.005, twist=0, arm=.004)
    # close guard (hasso): hilt drawn in by the right shoulder, blade upright. The view folds the guard toward this as the opponent comes inside sword length
    A('near', 14, [], end=mix(S, sword=(.27, -.02, -.13, -10, 80, 4), chest=(-24, 3, 0), head=(-2, 3, 0)), lead=0, blend=0)
    A('dash_f', 22, [
        (3, dict(hip=(.0, -.20, 0), chest=(-30, 26, 0), sword=(.12, -.26, -.16, -20, 6, 20), rf=(-.28, -.13, 0, -50, 28))),
        (9, dict(root=(.62, 0), hip=(.12, -.23, 0), chest=(-34, 42, 0), pelvis=(-34, 26, 0), head=(0, 2, 0), sword=(-.02, -.28, -.26, -148, -8, 30), two=0, lh=(.10, -.18, .26), lf=(.40, .10, .04, 0, -6), rf=(-.58, -.10, 0, -20, 52), face=FOCUS), '!'),
        (15, dict(root=(1.18, 0), lf=(.36, .11, 0, -2, 0), rf=(-.36, -.12, .05, -40, 34), hip=(.05, -.20, 0), chest=(-30, 26, 0), sword=(.10, -.24, -.18, -70, 10, 20)))], end=mix(S, root=(1.34, 0)), blend=2, marks={'step': 2})
    A('dash_b', 22, [
        (3, dict(hip=(.03, -.19, 0), lf=(.32, .11, 0, -4, 18))),
        (9, dict(root=(-.60, 0), hip=(-.10, -.13, 0), chest=(-30, -2, 0), pelvis=(-34, -6, 0), lf=(.52, .10, .04, -2, 14), rf=(-.40, -.13, .03, -56, 12), sword=(.34, -.16, -.02, 4, 26, 4)), '!'),
        (15, dict(root=(-1.02, 0), rf=(-.30, -.13, 0, -58, 2), lf=(.38, .11, .02, -4, 0), hip=(-.10, -.20, 0)))], end=mix(S, root=(-1.12, 0)), blend=2, marks={'step': 2})
    # pivots off the line, blade drawn past the hip
    A('dodge', 28, [
        (4, dict(hip=(.0, -.22, .06), chest=(-54, 14, 8), pelvis=(-52, 8, 4), root=(.02, .10), sword=(.10, -.22, -.20, -60, 10, 20), two=0, lh=(.20, -.14, .24)), '!'),
        (11, dict(hip=(.02, -.24, .0), chest=(-88, 12, 4), pelvis=(-80, 8, 2), root=(.05, .40), lf=(.18, .06, .04, -30, 10), rf=(-.22, -.18, 0, -90, 10), sword=(-.04, -.22, -.24, -120, 14, 20))),
        (19, dict(hip=(.0, -.16, 0), chest=(-40, 12, 0), pelvis=(-42, 6, 0), root=(.02, .60), lf=(.28, .10, 0, -8, 0), rf=(-.24, -.10, .03, -66, 12), sword=(.18, -.22, -.12, -20, 26, 10), two=.6))], end=mix(S, root=(0, .64)), blend=2, marks={'step': 3})

    # --- light chain -------------------------------------------------------
    A('light_1', 24, [                                        # kesa: short diagonal, right shoulder to left hip
        (3, dict(sword=(.12, .16, -.14, -14, 86, 10), chest=(-40, 2, -4), hip=(-.04, -.12, 0), pelvis=(-36, 2, 0))),
        (6, dict(sword=(.44, .06, -.05, 6, 30, 16), chest=(-20, 14, 0), hip=(.06, -.14, 0), root=(.10, 0), lf=(.40, .11, 0, -4, 0), face=FOCUS), 'l'),
        (8, dict(sword=(.42, -.22, .08, 30, -26, 28), chest=(0, 22, 4), pelvis=(-14, 10, 0), hip=(.10, -.17, 0), root=(.16, 0), rf=(-.32, -.13, 0, -46, 26)), 'l'),
        (12, dict(sword=(.30, -.34, .20, 58, -44, 34), chest=(8, 24, 5), root=(.18, 0)), '!'),
        (18, dict(sword=(.28, -.26, .08, 26, 6, 14), chest=(-14, 14, 0)))], end=mix(S, root=(.20, 0)), marks={'whoosh': 5}, blend=2)
    A('light_2', 27, [                                        # gyaku: one hand, rising back along the same line; the left goes to the scabbard
        (3, dict(sword=(.18, -.36, .20, 122, -26, 184), two=0, koi=.55, chest=(12, 22, 6), hip=(.02, -.18, 0), pelvis=(-8, 10, 0))),
        (7, dict(sword=(.46, -.10, .06, 26, 6, 204), koi=1, chest=(-8, 12, 0), hip=(.09, -.15, 0), root=(.08, 0), face=FOCUS), ''),
        (9, dict(sword=(.44, .16, -.14, -22, 42, 212), chest=(-38, 0, -4), pelvis=(-34, 2, 0), hip=(.10, -.10, 0), root=(.12, 0), rf=(-.26, -.13, 0, -60, 22)), 'l'),
        (13, dict(sword=(.24, .28, -.32, -62, 66, 218), two=0, koi=.9, chest=(-48, -6, -6), pelvis=(-44, 2, 0), root=(.14, 0)), '!'),
        (20, dict(sword=(.38, -.06, -.12, -8, 44, 330), two=1, koi=0, chest=(-32, 5, 0)))], start=mix(S, sword=(.30, -.32, .16, 58, -30, 40), chest=(4, 22, 4)), end=mix(S, root=(.16, 0)), marks={'whoosh': 7}, blend=3)
    A('light_3', 46, [                                        # brush blade: one full-body horizontal stroke that leaves ink standing in the air
        (6, dict(sword=(.02, .02, -.26, -128, 8, 80), chest=(-74, 6, -6), pelvis=(-62, 4, -2), hip=(-.08, -.19, -.02), head=(-2, 4, 0), le=20, lf=(.28, .11, 0, -8, 0), face=FOCUS)),
        (11, dict(sword=(-.04, .03, -.27, -146, 8, 84), chest=(-84, 6, -7), hip=(-.10, -.22, -.02))),
        (14, dict(sword=(.42, -.02, -.10, -40, 0, 88), chest=(-20, 12, 0), pelvis=(-14, 8, 0), hip=(.10, -.23, 0), root=(.24, 0), lf=(.48, .12, 0, 0, 0), rf=(-.40, -.12, 0, -30, 40), face=KIAI), ''),
        (16, dict(sword=(.46, -.04, .10, 34, -2, 90), chest=(34, 14, 3), pelvis=(18, 10, 0), hip=(.16, -.25, .01), root=(.32, 0), rf=(-.42, -.11, 0, -4, 50)), 'l'),
        (20, dict(sword=(.18, -.04, .30, 112, 2, 92), chest=(66, 14, 5), pelvis=(36, 10, 2), root=(.34, 0)), '!'),
        (31, dict(sword=(.16, -.06, .28, 106, 2, 88), chest=(60, 14, 4), hip=(.14, -.23, 0), face=FOCUS)),
        (40, dict(sword=(.26, -.18, .06, 34, 28, 24), chest=(-8, 11, 0), pelvis=(-18, 5, 0), hip=(.04, -.15, 0), rf=(-.30, -.13, .015, -50, 16)))], end=mix(S, root=(.36, 0)), marks={'whoosh': 13, 'step': 14}, blend=4)
    A('low', 28, [                                            # shin cut from a deep crouch
        (4, dict(sword=(.12, -.30, -.26, -100, -10, 70), chest=(-58, 26, -4), hip=(-.02, -.38, 0), lk=16, rk=18)),
        (9, dict(sword=(.42, -.54, -.04, -4, -20, 84), chest=(-2, 34, 0), hip=(.10, -.42, 0), root=(.10, 0), face=FOCUS), ''),
        (11, dict(sword=(.34, -.54, .16, 52, -18, 88), chest=(26, 32, 4), root=(.12, 0)), 'l'),
        (20, dict(sword=(.24, -.24, .04, 26, 10, 30), chest=(-10, 22, 0), hip=(.0, -.38, 0)))], start=None, end=None, marks={'whoosh': 8}, blend=2)

    # --- heavies -------------------------------------------------------------
    A('heavy', 52, [                                          # shomen: the whole body falls with the sword
        (7, dict(sword=(-.02, .34, -.02, -4, 128, 0), chest=(-20, -14, 0), pelvis=(-26, -4, 0), hip=(-.08, -.06, 0), head=(-2, 6, 0), le=34, re=34, lf=(.26, .11, .02, -4, -8), face=FOCUS)),
        (13, dict(sword=(-.06, .37, -.02, -4, 146, 0), chest=(-20, -20, 0), hip=(-.10, -.05, 0), lf=(.34, .11, .06, -4, -12))),
        (16, dict(sword=(.30, .30, -.02, 0, 74, 0), chest=(-10, 10, 0), hip=(.10, -.16, 0), root=(.20, 0), lf=(.50, .11, 0, -2, 0), rf=(-.38, -.12, 0, -34, 40), face=KIAI), ''),
        (18, dict(sword=(.48, -.06, -.01, 2, 0, 0), chest=(-4, 34, 0), pelvis=(-14, 20, 0), hip=(.20, -.24, 0), root=(.30, 0), rf=(-.42, -.12, 0, -20, 50)), 'l'),
        (21, dict(sword=(.40, -.40, .0, 2, -34, 0), chest=(-2, 48, 0), pelvis=(-12, 26, 0), hip=(.20, -.32, 0), head=(0, 14, 0), root=(.34, 0)), '!'),
        (33, dict(sword=(.38, -.39, .0, 4, -30, 2), chest=(-4, 44, 0), hip=(.18, -.29, 0))),
        (43, dict(sword=(.28, -.26, -.02, 6, 14, 4), chest=(-18, 18, 0), pelvis=(-26, 8, 0), hip=(.06, -.18, 0), root=(.38, 0), rf=(-.32, -.13, .015, -50, 18)))], end=mix(S, root=(.42, 0)), marks={'step': 16, 'whoosh': 16, 'slam': 21}, blend=3)
    A('launcher', 50, [                                       # from behind the right hip to the sky: pulls them off the floor
        (9, dict(sword=(.08, -.42, -.22, -150, -34, 112), chest=(-54, 32, -6), pelvis=(-44, 16, 0), hip=(-.03, -.32, 0), lk=12, rk=12, rf=(-.28, -.14, 0, -52, 26), face=FOCUS)),
        (13, dict(sword=(.24, -.49, -.13, -78, -46, 120), chest=(-38, 30, -2), hip=(.06, -.32, 0), root=(.10, 0), lf=(.40, .11, 0, -4, 0))),
        (16, dict(sword=(.50, -.06, .02, 4, 12, 154), chest=(-12, 6, 2), pelvis=(-18, 0, 0), hip=(.15, -.12, 0), root=(.18, 0), rf=(-.30, -.13, 0, -46, 44), face=KIAI), 'l'),
        (18, dict(sword=(.38, .30, .08, 14, 68, 162), chest=(4, -14, 4), pelvis=(-12, -8, 0), hip=(.16, .0, 0), head=(0, -20, 0), lf=(.40, .11, 0, -4, 24), rf=(-.22, -.13, .02, -50, 56)), 'l'),
        (23, dict(sword=(.18, .46, .12, 28, 100, 160), chest=(10, -22, 5), hip=(.15, .03, 0), rf=(-.18, -.13, .05, -50, 60)), '!'),
        (33, dict(sword=(.22, .36, .06, 24, 92, 110), chest=(-4, -12, 2), hip=(.08, -.04, 0), rf=(-.26, -.13, 0, -56, 20))),
        (42, dict(sword=(.36, -.02, -.02, 8, 52, 34), chest=(-16, 4, 0)))], end=mix(S, root=(.22, 0)), marks={'whoosh': 14, 'step': 13}, blend=3)
    A('sweep', 50, [                                          # kneeling full-circle reap
        (6, dict(sword=(.0, -.22, -.28, -140, -6, 80), chest=(-78, 20, 0), pelvis=(-70, 10, 0), hip=(-.04, -.40, 0), lf=(.28, .12, 0, -20, 0), rf=(-.24, -.18, 0, -84, 44), lk=20, rk=20, face=FOCUS)),
        (13, dict(sword=(.36, -.52, -.18, -50, -22, 88), chest=(-10, 34, 0), pelvis=(-14, 16, 0), hip=(.06, -.54, 0), root=(.12, 0), face=KIAI), ''),
        (17, dict(sword=(.42, -.52, .16, 30, -20, 90), chest=(46, 32, 0), pelvis=(26, 14, 0), hip=(.08, -.55, 0), root=(.16, 0), rf=(-.30, -.16, 0, -20, 62)), 'l'),
        (22, dict(sword=(.06, -.46, .36, 130, -12, 92), chest=(80, 26, 4), pelvis=(46, 12, 0)), '!'),
        (32, dict(sword=(.08, -.40, .32, 118, -6, 86), chest=(70, 24, 2), hip=(.06, -.48, 0))),
        (42, dict(sword=(.24, -.24, .06, 30, 20, 26), chest=(-6, 16, 0), pelvis=(-18, 8, 0), hip=(.0, -.24, 0), rf=(-.28, -.14, 0, -50, 24), lk=8, rk=8))], end=mix(S, root=(.18, 0)), marks={'whoosh': 13}, blend=3)

    # --- air -----------------------------------------------------------------
    b.jumps(rise=dict(sword=(.20, -.26, -.34, -52, 22, 24), two=.0, lh=(.34, -.02, .24)), fall=dict(sword=(.32, .10, -.22, -16, 66, 4), two=0, lh=(.36, -.10, .24)))
    R = b.rise
    A('air_light', 26, [
        (3, dict(sword=(.18, .24, -.18, -30, 92, 8), two=.6, chest=(-44, -4, 0))),
        (7, dict(sword=(.44, -.10, .02, 14, -14, 20), two=1, chest=(-4, 26, 0), pelvis=(-10, 12, 0), lf=(.16, .11, .22, 0, 40), rf=(-.22, -.11, .36, -20, 60), face=FOCUS), 'l'),
        (11, dict(sword=(.26, -.38, .20, 56, -50, 30), chest=(10, 34, 0)), '!'), (18, dict(sword=(.32, -.16, -.08, 0, 34, 10), chest=(-14, 18, 0), two=.4))], start=R, end=b.fallp, marks={'whoosh': 5}, blend=2, lead=0)
    A('air_heavy', 48, [                                       # crosscut: two diagonals drawn as one X
        (6, dict(sword=(.12, .30, -.22, -46, 106, 14), two=1, chest=(-54, -10, -6), pelvis=(-30, -2, 0), hip=(0, .04, 0), lf=(.12, .11, .30, 0, 50), rf=(-.24, -.11, .40, -20, 64), face=FOCUS)),
        (11, dict(sword=(.46, -.04, .06, 26, -10, 34), chest=(0, 24, 4), pelvis=(-6, 12, 0), face=KIAI), 'l'),
        (13, dict(sword=(.24, -.34, .26, 74, -44, 40), chest=(24, 34, 6)), '!'),
        (17, dict(sword=(.10, .28, .20, 60, 116, -20), chest=(30, -6, 6), pelvis=(6, 0, 0))),
        (21, dict(sword=(.46, -.06, -.06, -26, -12, -34), chest=(-14, 26, -4), pelvis=(-22, 14, 0)), 'l'),
        (24, dict(sword=(.22, -.38, -.28, -78, -46, -40), chest=(-44, 38, -8)), '!'),
        (38, dict(sword=(.30, -.14, -.20, -28, 30, -6), chest=(-26, 20, 0), two=.4))], start=R, end=b.fallp, marks={'whoosh': 10, 'whoosh2': 20}, blend=3, lead=0)

    # --- specials ---------------------------------------------------------------
    A('special', 58, [                                         # ink crescent: one long brush stroke from the right hip that flies off the point
        (8, dict(sword=(.08, -.30, -.26, -142, -16, 92), chest=(-62, 20, -6), pelvis=(-50, 10, 0), hip=(-.08, -.24, 0), face=FOCUS)),
        (15, dict(sword=(.05, -.32, -.27, -150, -18, 94), chest=(-68, 22, -6), hip=(-.09, -.26, 0))),
        (19, dict(sword=(.48, .02, .02, 4, 16, 112), chest=(-4, 6, 0), pelvis=(-10, 2, 0), hip=(.12, -.18, 0), root=(.16, 0), lf=(.42, .11, 0, -4, 0), rf=(-.34, -.12, 0, -40, 40), face=KIAI), 'l'),
        (23, dict(sword=(.28, .24, .24, 72, 52, 122), chest=(30, -8, 4), pelvis=(10, -4, 0), hip=(.12, -.12, 0), root=(.20, 0)), '!'),
        (38, dict(sword=(.27, .21, .22, 66, 50, 118), chest=(24, -6, 3), face=FOCUS)),
        (49, dict(sword=(.36, -.10, .06, 20, 42, 40), chest=(-10, 6, 0)))], end=mix(S, root=(.22, 0)), marks={'whoosh': 17, 'cast': 20}, blend=3)
    A('dash_slash', 60, [                                      # frame-skip: vanishes between two drawings
        (8, dict(sword=(-.02, -.24, -.24, -164, 0, 70), chest=(-66, 34, -4), pelvis=(-56, 18, 0), hip=(-.08, -.30, 0), head=(0, 0, 0), lf=(.32, .11, 0, -10, 0), rf=(-.34, -.13, 0, -60, 34), lk=10, rk=10, face=FOCUS)),
        (14, dict(sword=(-.05, -.24, -.25, -170, 0, 72), hip=(-.10, -.32, 0), chest=(-70, 36, -4))),
        (18, dict(root=(1.0, 0), sword=(.44, -.10, -.06, -30, 0, 86), chest=(-10, 32, 0), pelvis=(-10, 20, 0), hip=(.16, -.32, 0), lf=(.52, .11, 0, 0, 0), rf=(-.50, -.11, 0, -20, 56), face=KIAI), ''),
        (21, dict(root=(2.05, 0), sword=(.26, -.10, .30, 100, 2, 92), chest=(56, 26, 4), pelvis=(30, 16, 0), hip=(.16, -.34, 0)), 'l'),
        (25, dict(root=(2.30, 0), sword=(.0, -.10, .36, 146, 6, 94), chest=(72, 24, 5), rf=(-.46, -.11, 0, 0, 58)), '!'),
        (40, dict(root=(2.34, 0), sword=(.02, -.10, .34, 140, 6, 90), hip=(.12, -.30, 0), face=CALM)),
        (47, dict(sword=(.30, -.22, .22, 84, 6, 62), chest=(30, 18, 2))),
        (52, dict(sword=(.24, -.20, .06, 40, 26, 24), chest=(-8, 12, 0), pelvis=(-20, 6, 0), hip=(.02, -.18, 0), rf=(-.30, -.13, .015, -50, 20)))], end=mix(S, root=(2.36, 0)), marks={'charge': 2, 'skip': 15, 'whoosh': 17}, blend=3,
      drawn=[9, 18, 21, 25, 40], gone=[15, 18])          # shown as held drawings: a new one on each of these frames, nobody in between 15 and 18, free again after the last
    shield = mix(S, hip=(-.05, -.19, 0), chest=(-10, 6, 0), pelvis=(-20, 4, 0), sword=(.34, .06, .02, 80, 10, 60), two=0, lh=(.44, .02, .10), lw=(0, -60, 0), gl='open', face=FOCUS)
    A('counter', 62, [                                         # drawn shield: circles the brush once, then holds it with an open palm
        (5, dict(sword=(.34, .30, -.18, 0, 90, 60), two=0, chest=(-24, 0, 0), lh=(.26, -.12, .20))),
        (9, dict(sword=(.42, .02, -.34, -40, 20, 60), chest=(-34, 8, 0)), 'l'), (12, dict(sword=(.42, -.24, -.10, 0, -30, 60), chest=(-14, 14, 0)), 'l'),
        (16, {k: v for k, v in shield.items() if k != 'root'}, 'l'),
        (48, {**{k: v for k, v in shield.items() if k != 'root'}, 'hip': (-.06, -.20, 0)})], marks={'whoosh': 6, 'cast': 14}, blend=2)
    A('counter_hit', 50, [                                     # stretch attack: the shield becomes a spear of ink behind the thrust
        (5, dict(sword=(.04, -.16, -.27, 2, 2, 60), chest=(-60, 10, -4), hip=(-.12, -.24, 0), le=10, lh=(.42, -.06, .16), gl='open')),
        (10, dict(sword=(.60, -.05, -.04, 0, 0, 70), chest=(16, 18, 0), pelvis=(0, 12, 0), hip=(.20, -.24, 0), root=(.24, 0), lh=(-.04, -.26, .30), gl='relax', lf=(.50, .11, 0, -2, 0), rf=(-.40, -.12, 0, -20, 50), face=KIAI), 'l'),
        (22, dict(sword=(.58, -.06, -.04, 0, 0, 70), lh=(-.02, -.28, .29))),
        (38, dict(sword=(.42, -.24, -.04, 3, 28, 8), two=1, gl='grip', chest=(-18, 8, 0), hip=(.04, -.16, 0)))], start=shield, end=mix(S, root=(.30, 0)), marks={'whoosh': 8}, blend=2)
    A('parry', 24, [
        (3, dict(sword=(.36, .10, .06, 40, 60, 70), chest=(-6, 4, 0), hip=(.02, -.12, 0), face=FOCUS), '!'),
        (9, dict(sword=(.32, .06, .16, 66, 66, 80), chest=(4, 4, 0)))], marks={'whoosh': 1}, blend=2)
    A('throw', 74, [                                           # hilt to the gut, hip turn, draws through
        (6, dict(lh=(.56, .04, .06), lw=(20, 0, 0), gl='claw', two=0, chest=(-50, 16, 0), hip=(.12, -.14, 0), root=(.12, 0), lf=(.42, .12, 0, -4, 0), sword=(.02, -.20, -.26, -160, 10, 60)), '!'),
        (14, dict(sword=(.30, -.18, -.04, 176, 0, 90), chest=(14, 22, 0), pelvis=(0, 12, 0), lh=(.34, .06, .12), hip=(.10, -.18, 0), face=KIAI), 'l'),
        (28, dict(lh=(.30, -.02, .30), chest=(60, 26, 6), pelvis=(50, 14, 0), hip=(.0, -.26, .0), lf=(.24, .16, 0, 50, 0), rf=(-.10, -.20, 0, 40, 20), sword=(.10, -.10, .10, 200, 10, 60))),
        (40, dict(lh=(-.10, -.30, .46), chest=(130, 44, 8), pelvis=(104, 20, 0), head=(120, 30, 0), hip=(.0, -.16, 0), lf=(.20, .14, 0, 100, 0), rf=(-.12, -.14, 0, 90, 20), sword=(.0, .10, -.10, 260, 60, 40)), 'l'),
        (54, dict(lh=(.0, -.24, .40), chest=(150, 20, 0), pelvis=(130, 8, 0), head=(160, 14, 0), sword=(.20, -.10, -.10, 330, 40, 10))),
        (64, dict(two=0, lh=(.20, -.24, .24), chest=(240, 10, 0), pelvis=(240, 5, 0), head=(300, 8, 0), lf=(.24, .12, .02, 260, 0), rf=(-.20, -.12, .02, 230, 10)))],
      end=mix(S, root=(.24, 0), pelvis=(330, 4, 0), chest=(336, 9, 0), head=(358, 6, 0), sword=(.27, -.22, -.03, 366, 34, 6), lf=(.30, .11, 0, 356, 0), rf=(-.26, -.13, 0, 302, 6)), marks={'grab': 6, 'butt': 14, 'slam': 41, 'whoosh': 38}, blend=3, lead=0)

    # --- super: Dragon Stroke -------------------------------------------------------
    A('super_start', 40, [
        (8, dict(sword=(.18, -.20, .08, 70, 60, 20), two=0, lh=(.24, -.18, .16), chest=(-10, 4, 0), hip=(-.04, -.10, 0), head=(0, 12, 0), gl='blade', face={'blink_l': .9, 'blink_r': .9, 'press': .4})),
        (18, dict(sword=(.14, -.16, .10, 80, 70, 20), lh=(.26, -.06, .10), hip=(-.06, -.13, 0), face={'blink_l': 1, 'blink_r': 1})),
        (24, dict(sword=(-.04, -.10, -.28, -150, 6, 80), two=1, chest=(-76, 14, -6), pelvis=(-60, 8, 0), hip=(-.12, -.26, 0), face={'brow_down': 1, 'wide': .3, 'press': .4}), '!'),
        (31, dict(sword=(.52, -.04, .02, 6, 0, 88), chest=(20, 18, 0), pelvis=(8, 12, 0), hip=(.22, -.28, 0), root=(.60, 0), lf=(.52, .11, 0, -2, 0), rf=(-.46, -.11, 0, -10, 54), face=KIAI), 'l'),
        (36, dict(sword=(.30, -.06, .28, 90, 0, 92), chest=(50, 18, 4), root=(.70, 0)), '!')], end=None, marks={'charge': 4, 'whoosh': 28}, blend=3)
    A('super', 150, [
        (10, dict(sword=(.08, .32, .16, 48, 116, -16), two=1, koi=0, chest=(34, -14, 6), pelvis=(16, -4, 0), hip=(.0, -.08, 0), root=(.05, 0), face=FOCUS)),
        (15, dict(sword=(.50, -.06, -.02, -14, -10, -30), chest=(-24, 28, -4), pelvis=(-24, 14, 0), hip=(.18, -.24, 0), root=(.18, 0), rf=(-.40, -.12, 0, -30, 48), face=KIAI), 'l'),
        (20, dict(sword=(.16, -.40, -.32, -100, -40, -40), chest=(-62, 40, -8)), '!'),
        (34, dict(sword=(.02, -.10, -.30, -156, 4, 84), chest=(-82, 14, -6), pelvis=(-66, 8, 0), hip=(-.02, -.26, 0), face=FOCUS)),
        (40, dict(sword=(.50, -.06, .06, 10, 0, 90), chest=(30, 18, 2), pelvis=(16, 10, 0), hip=(.20, -.28, 0), root=(.30, 0), face=KIAI), 'l'),
        (45, dict(sword=(.08, -.06, .36, 130, 4, 94), two=1, koi=0, chest=(74, 18, 5)), '!'),
        (60, dict(sword=(.16, -.38, .22, 126, -26, 186), two=0, koi=1, chest=(44, 32, 8), pelvis=(30, 18, 0), hip=(.04, -.36, 0), face=FOCUS)),
        (67, dict(sword=(.48, .06, .0, 6, 24, 206), chest=(-14, 2, 0), pelvis=(-14, 0, 0), hip=(.18, -.14, 0), root=(.40, 0), face=KIAI), 'l'),
        (72, dict(sword=(.22, .44, -.24, -44, 88, 214), koi=.9, chest=(-44, -20, -4), hip=(.14, .02, 0), rf=(-.24, -.13, .04, -50, 58)), '!'),
        (81, dict(koi=0, two=0, lh=(.38, -.02, .24))),
        (92, dict(sword=(-.02, .40, -.04, -6, 138, 360), two=1, koi=0, chest=(-22, -20, 0), pelvis=(-26, -6, 0), hip=(-.08, -.02, 0), rf=(-.26, -.13, 0, -58, 10), lf=(.30, .11, .05, -4, -12), le=34, re=34, face={'blink_l': .8, 'blink_r': .8, 'press': .5})),
        (102, dict(face={'wide': .4, 'brow_down': 1, 'press': .5})),
        (107, dict(sword=(.50, -.08, .0, 0, -4, 0), chest=(-4, 38, 0), pelvis=(-14, 22, 0), hip=(.24, -.28, 0), root=(.62, 0), lf=(.54, .11, 0, -2, 0), rf=(-.46, -.12, 0, -18, 54), face=KIAI), 'l'),
        (111, dict(sword=(.38, -.44, .0, 2, -38, 0), chest=(-2, 52, 0), hip=(.22, -.38, 0), root=(.66, 0)), '!'),
        (132, dict(sword=(.37, -.42, .0, 4, -34, 2), hip=(.20, -.35, 0), face=CALM))], start=None, end=mix(S, root=(.70, 0)), marks={'whoosh': 13, 'whoosh2': 38, 'whoosh3': 65, 'slam': 107}, blend=4, lead=0,
      drawn=[0, 4, 8, 12, 14, 17, 20, 26, 30, 34, 37, 39, 42, 45, 51, 56, 60, 64, 66, 69, 72, 78, 84, 90, 102, 105, 106, 109, 112, 120, 126, 132])          # quick drawings into each cut, long holds after it
    b.clips[-1].tracks['root'].insert(0, (0.0, np.array([0., 0.]), ''))

    # --- reactions, theatre ---------------------------------------------------------
    b.reactions(w=1.0)
    F, H = b.flat, -rig.hip
    A('wakeup', 46, [                                          # rises on the planted sword
        (9, dict(chest=(-20, -50, 6), pelvis=(-16, -70, 4), head=(-4, -14, 0), hip=(-.26, H + .19, 0), lh=(-.12, -.40, .32), sword=(.10, -.26, -.38, -34, 12, 30), two=0, lf=(.40, .14, 0, 6, -8), rf=(.20, -.18, .04, -20, 10), face={'grit': .7, 'brow_down': .8})),
        (19, dict(chest=(-24, 18, 0), pelvis=(-24, 4, 0), head=(-2, 10, 0), hip=(-.08, -.55, 0), sword=(.24, -.36, -.30, -16, -8, 20), lh=(.30, -.44, .16), lf=(.30, .13, 0, -4, 0), rf=(-.28, -.15, .0, -40, 62), lk=12, rk=8)),
        (30, dict(chest=(-24, 20, 0), pelvis=(-28, 8, 0), hip=(.02, -.28, 0), sword=(.36, -.32, -.16, -4, 6, 10), air=0, rf=(-.26, -.13, 0, -56, 26))),
        (38, dict(sword=(.42, -.26, -.06, 2, 24, 5), two=1, chest=(-20, 9, 0), hip=(-.01, -.15, 0)))], start=F, lead=0, blend=4, low=True)
    A('defeat', 100, [
        (8, dict(head=(-14, -26, 8), chest=(-34, -18, 4), hip=(-.08, -.12, 0), sword=(.20, -.14, -.34, -34, 12, 34), two=0, lh=(.14, -.16, .30), face={'jaw': .5, 'wide': .5, 'brow_worry': 1}), '!'),
        (22, dict(hip=(-.02, -.22, 0), chest=(-20, 24, 2), head=(-4, 24, 0), sword=(.26, -.44, -.26, -14, -34, 18), lh=(.26, -.36, .12), face={'jaw': .4, 'brow_worry': 1, 'squint': .6})),
        (38, dict(hip=(-.06, -.60, 0), pelvis=(-14, 6, 0), chest=(-10, 24, 0), head=(-2, 26, 0), sword=(.24, -.46, -.26, -14, -14, 18), lh=(.24, -.46, .15), lf=(.16, .13, 0, -4, 20), rf=(-.36, -.15, .03, -30, 84), lk=14, rk=10, air=.7)),
        (64, dict(hip=(-.06, -.62, 0), chest=(-6, 34, 2), head=(0, 44, 4), sword=(.23, -.47, -.26, -14, -12, 18), face={'blink_l': .8, 'blink_r': .8, 'press': .3})),
        (82, dict(chest=(-4, 40, 3), head=(2, 54, 8), hip=(-.08, -.64, 0), sword=(.22, -.47, -.26, -14, -11, 18)))], end=mix(S, air=.7, hip=(-.08, -.645, 0), pelvis=(-12, 8, 0), chest=(-4, 42, 3), head=(2, 56, 9), sword=(.22, -.47, -.26, -14, -11, 18), two=0, lh=(.23, -.47, .15), lf=(.16, .13, 0, -4, 20), rf=(-.36, -.15, .03, -30, 84), lk=14, rk=10, gl='relax', face={'blink_l': 1, 'blink_r': 1, 'press': .2}), marks={'knee': 38}, lead=0, low=True)
    # flicks the ink from the blade, sheathes without looking
    A('victory', 170, [
        (14, dict(sword=(.36, -.10, -.18, -30, 6, 20), two=0, koi=0, lh=(.12, -.34, .20), chest=(-20, 2, 0), hip=(-.01, -.05, 0), pelvis=(-24, 2, 0), head=(0, 2, 0), face=CALM)),
        (22, dict(sword=(.26, -.36, -.40, -76, -44, 40), chest=(-34, 8, -4), koi=.2), '!'), (36, dict(sword=(.26, -.36, -.39, -74, -42, 40), koi=.7, sheath=0)),
        (47, dict(sword=(.42, -.24, -.14, 4, 4, -40), chest=(-14, 7, 0), koi=1, sheath=0)),
        (60, dict(sword=(.34, -.24, .02, 106, 16, -130), chest=(0, 6, 0), pelvis=(-14, 3, 0), sheath=1, inline=0, drawn=.10, swing=16, head=(8, 14, 0))),
        (72, dict(chest=(18, 11, 3), pelvis=(-6, 4, 0), drawn=.43, inline=.45, swing=34, head=(10, 16, 0))),
        (80, dict(chest=(24, 14, 4), pelvis=(-3, 5, 0), hip=(.01, -.05, 0), drawn=.49, inline=1, swing=38, head=(9, 16, 0))),
        (85, dict(drawn=.45)),
        (104, dict(chest=(4, 5, 2), pelvis=(-10, 2, 0), hip=(0, -.03, 0), drawn=0, sheath=1, inline=1, swing=0, face={'blink_l': .9, 'blink_r': .9}), '<'),
        (128, dict(chest=(-6, 0, 0), head=(-10, -4, 0), face=CALM, hip=(0, -.02, 0)))],
      end=mix(S, hip=(0, -.015, 0), pelvis=(-14, 1, 0), chest=(-6, 0, 0), head=(-12, -6, 0), two=0, koi=1, sheath=1, inline=1, drawn=0, lf=(.10, .12, 0, 4, 0), rf=(-.12, -.13, 0, -40, 0), face=CALM), marks={'whoosh': 18, 'sheath': 104}, lead=0)
    A('entrance', 130, [                                       # iai: draws, cuts the hanging paper, settles
        (0, dict(two=0, koi=1, sheath=1, inline=1, drawn=0, swing=0, chest=(-4, 2, 0), pelvis=(-10, 1, 0), head=(0, 10, 0), hip=(0, -.03, 0), lf=(.12, .11, 0, 2, 0), rf=(-.12, -.13, 0, -40, 0), face={'blink_l': 1, 'blink_r': 1, 'press': .3}, root=(0, 0))),
        (30, dict(hip=(-.02, -.12, 0), chest=(6, 14, 0), head=(0, 6, 0), lf=(.26, .11, 0, -2, 0), rf=(-.24, -.13, 0, -48, 8), face={'brow_down': .8, 'press': .5})),
        (43, dict(chest=(14, 18, 2), hip=(-.03, -.18, 0), pelvis=(-2, 7, 0), sheath=1, inline=1, drawn=.03, koi=1, swing=0)),
        (47, dict(chest=(24, 17, 0), pelvis=(0, 8, 0), hip=(.05, -.20, 0), sheath=1, inline=1, drawn=.68, koi=1, swing=30), 'l'),
        (50, dict(sword=(.50, .02, -.04, -6, 8, -88), sheath=0, inline=0, drawn=.72, koi=.8, chest=(-34, 8, -2), pelvis=(-26, 6, 0), hip=(.14, -.20, 0), lf=(.42, .11, 0, -4, 0), rf=(-.34, -.12, 0, -40, 36), face=KIAI), 'l'),
        (55, dict(koi=.4, swing=0, sword=(.24, .10, -.38, -84, 16, -84), chest=(-62, 4, -5)), '!'), (80, dict(koi=0, sword=(.24, .09, -.37, -80, 15, -84), face=FOCUS)),
        (104, dict(sword=(.36, -.16, -.12, -14, 34, -24), two=.5, chest=(-32, 8, 0), hip=(.02, -.14, 0), rf=(-.28, -.13, .015, -54, 14)))], start=None, marks={'draw': 45, 'whoosh': 47, 'bag': 51}, lead=0)
    A('select', 60, [
        (10, dict(sword=(.10, .14, -.22, -50, 110, 20), chest=(-46, -2, 0))), (17, dict(sword=(.42, -.12, -.02, 4, -4, 10), chest=(-14, 16, 0), hip=(.06, -.15, 0), face=KIAI), 'l'),
        (24, dict(sword=(.38, -.18, -.03, 4, 6, 8), face=FOCUS)), (42, dict(sword=(.29, -.21, -.03, 5, 30, 6)))], marks={'whoosh': 14}, lead=0)
    low = next(c for c in b.clips if c.name == 'low')
    from anim.outlaw import crouched
    crouched(low, b.C, 28, 9, .12)
    return b.clips
