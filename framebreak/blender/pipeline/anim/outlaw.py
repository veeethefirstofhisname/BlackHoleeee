"""OUTLAW performance: a heavyweight who punches from the floor up. Weight sits low, the gauntlets lag, then arrive."""
import math

import numpy as np

from anim.dsl import Book, add, mix

LOCK_WRIST = .85
POINTS = {'fist_l': ('ram_l', 0, .05, 0), 'fist_r': ('ram_r', 0, .05, 0)}

STANCE = dict(
    hip=(-.01, -.085, 0), pelvis=(-34, 7, 0), chest=(-26, 15, 0), head=(-3, 8, 0),
    lh=(.30, -.03, .15), rh=(.19, -.05, -.17), le=-6, re=-8, lw=(22, 6, 0), rw=(22, 6, 0),
    lf=(.27, .13, 0, -8, 0), rf=(-.24, -.16, 0, -48, 12), lk=2, rk=4, gl='fist', gr='fist', face={'brow_down': .55, 'press': .3},
    ram_l=0, ram_r=0, coil_l=0, coil_r=0)
ROAR = {'shout': 1, 'brow_down': 1, 'sneer': .7, 'squint': .3}
EFFORT = {'grit': .9, 'brow_down': 1, 'squint': .4, 'sneer': .4}
SMIRK = {'smile': .8, 'brow_up': .25, 'squint': .3}


def crouched(clip, C, end, hit, travel):
    """Low strikes start and finish in the crouch, not the stance."""
    for ch, v in C.items():
        if ch in ('face', 'gl', 'gr', 'root'):
            continue
        tr = [q for q in clip.tracks.get(ch, []) if 0 < q[0] < end]
        a = np.atleast_1d(np.array(v, float))
        clip.tracks[ch] = [(0.0, a, '')] + tr + [(float(end), a, '')]
    clip.tracks['root'] = [(0.0, np.zeros(2), ''), (float(hit), np.array([travel, 0]), ''), (float(end), np.array([travel, 0]), '')]
    clip.grips = {h: [(0, C[h])] for h in ('gl', 'gr')}


def clips(rig):
    b = Book(rig, STANCE,
             block=dict(lh=(.215, .125, .095), rh=(.205, .115, -.095), chest=(-14, 22, 0), le=8, re=8, lw=(4, 8, 0), rw=(4, 8, 0)),
             block_low=dict(lh=(.25, -.20, .13), rh=(.23, -.17, -.12), le=4, re=4))
    S = b.stance
    A = b.add
    b.breathe('idle', 72, 1.0, bounce=.016)
    b.gait('walk_f', 30, (.62, 0), lift=.035, duty=.58, bob=.014, twist=5, heel=18, toe=-8, arm=.018)
    b.gait('walk_b', 32, (-.52, 0), order=('r', 'l'), lift=.032, duty=.60, bob=.012, twist=-4, arm=.014)
    b.gait('side_l', 28, (0, .56), order=('l', 'r'), lift=.035, duty=.55, bob=.012, twist=0, arm=.012)
    b.gait('side_r', 28, (0, -.56), order=('r', 'l'), lift=.035, duty=.55, bob=.012, twist=0, arm=.012)
    A('dash_f', 22, [
        (3, dict(hip=(-.05, -.18, 0), chest=(-34, 30, 0), pelvis=(-38, 14, 0), rf=(-.26, -.16, 0, -44, 26))),
        (8, dict(root=(.34, 0), hip=(.12, -.15, 0), chest=(-22, 38, 0), pelvis=(-26, 22, 0), lf=(.36, .12, .06, -6, -8), rf=(-.52, -.13, 0, -30, 48), lh=(.24, -.02, .16), rh=(.16, -.04, -.18), face=EFFORT), '!'),
        (13, dict(root=(.86, 0), lf=(.34, .12, 0, -8, 0), rf=(-.40, -.14, .07, -34, 34), hip=(.06, -.17, 0), chest=(-28, 28, 0)), ''),
        (18, dict(root=(1.12, 0), rf=(-.25, -.16, 0, -46, 14), hip=(.0, -.12, 0), chest=(-27, 19, 0)))], end=mix(S, root=(1.15, 0)), blend=2)
    A('dash_b', 22, [
        (3, dict(hip=(.05, -.17, 0), chest=(-20, 22, 0), lf=(.28, .13, 0, -8, 20))),
        (9, dict(root=(-.50, 0), hip=(-.08, -.10, 0), chest=(-20, 4, 0), pelvis=(-30, -4, 0), lf=(.50, .12, .05, -6, 20), rf=(-.36, -.16, .06, -44, 20)), '!'),
        (14, dict(root=(-.86, 0), rf=(-.28, -.16, 0, -48, 6), lf=(.36, .13, .03, -8, 0), hip=(-.10, -.18, 0), chest=(-28, 18, 0))),
        (18, dict(root=(-.98, 0), lf=(.28, .13, 0, -8, 0)))], end=mix(S, root=(-1.0, 0)), blend=2)
    # bob and weave under the punch, coming up on the other side
    A('dodge', 28, [
        (4, dict(hip=(.0, -.24, -.10), chest=(-40, 34, -12), pelvis=(-40, 14, -6), head=(-6, 12, -10), lh=(.24, .0, .13), rh=(.18, -.02, -.13)), '!'),
        (11, dict(hip=(.05, -.40, .02), chest=(-12, 46, 0), pelvis=(-26, 22, 0), head=(0, 18, 0), root=(.02, .22), lf=(.26, .06, .03, -4, 10), rf=(-.26, -.20, 0, -40, 26))),
        (18, dict(hip=(.0, -.22, .10), chest=(-2, 30, 14), pelvis=(-22, 12, 8), head=(-2, 10, 10), root=(.0, .46), lf=(.27, .15, 0, -8, 0), rf=(-.24, -.24, .03, -44, 20))),
        (24, dict(root=(.0, .56), rf=(-.24, -.16, 0, -48, 12)))], end=mix(S, root=(0, .58)), blend=2)

    # --- light chain ----------------------------------------------------
    A('light_1', 21, [                                       # jab: the shoulder does the work
        (3, dict(lh=(.24, -.03, .17), chest=(-16, 16, 0), hip=(-.03, -.09, 0), ram_l=-.012)),
        (6, dict(lh=(.74, .055, .03), le=14, lw=(86, 0, 0), chest=(-58, 14, -3), pelvis=(-46, 8, 0), hip=(.08, -.105, 0), head=(-2, 10, 0), lf=(.34, .13, 0, -10, 0), ram_l=.065, coil_l=.02, root=(.05, 0), face=EFFORT), '!'),
        (9, dict(lh=(.73, .05, .03), ram_l=.05, root=(.07, 0))),
        (14, dict(lh=(.36, .0, .13), lw=(40, 4, 0), le=0, chest=(-32, 15, 0), ram_l=0, coil_l=0))], end=mix(S, root=(.07, 0)), marks={'whoosh': 4}, blend=2)
    A('light_2', 27, [                                       # hook: elbow at shoulder height, heel turns out
        (3, dict(rh=(.02, .0, -.36), re=34, chest=(-52, 14, -4), pelvis=(-44, 8, 0), hip=(-.03, -.11, -.02), lh=(.26, .0, .13), ram_r=-.014)),
        (6, dict(rh=(.36, .035, -.42), re=80, rw=(74, 26, 0), chest=(-14, 15, -4), pelvis=(-16, 8, 0), hip=(.05, -.12, 0), rf=(-.22, -.16, 0, -30, 30)), ''),
        (8, dict(rh=(.59, .045, -.12), re=86, chest=(30, 14, 0), pelvis=(14, 8, 0), hip=(.11, -.12, .01), head=(0, 8, 0), ram_r=.07, coil_r=.02, root=(.08, 0), rf=(-.20, -.16, 0, -6, 38), face=EFFORT), 'l'),
        (12, dict(rh=(.40, .02, .24), re=78, chest=(52, 16, 5), pelvis=(26, 9, 2), hip=(.12, -.13, .03), ram_r=.03), '!'),
        (19, dict(rh=(.24, -.04, .02), re=30, rw=(34, 8, 0), chest=(8, 16, 0), pelvis=(-10, 8, 0), rf=(-.22, -.16, .015, -34, 18), ram_r=0, coil_r=0))], start=mix(S, lh=(.32, 0, .13), chest=(-34, 15, 0)), end=mix(S, root=(.12, 0)), marks={'whoosh': 5}, blend=3)
    upper = lambda t, dip, up: [
        (dip, dict(hip=(-.02, -.30, .04), pelvis=(-4, 20, 6), chest=(24, 34, 12), head=(-4, 4, 4), lh=(-.02, -.46, .26), le=-10, lw=(-50, 10, 0), rh=(.22, .02, -.12), lk=14, rk=8, lf=(.28, .15, 0, 4, 0), rf=(-.24, -.16, 0, -36, 30), ram_l=-.026, face=EFFORT), ''),
        (up - 2, dict(hip=(.08, -.18, .02), chest=(-2, 22, 4), lh=(.30, -.34, .16), lw=(-74, 24, 0), root=(.10, 0)), ''),
        (up, dict(hip=(.15, .0, .0), pelvis=(-34, -4, -2), chest=(-46, -8, -6), head=(0, -16, -4), lh=(.46, .16, .02), le=-4, lw=(-86, 30, 0), ram_l=.11, coil_l=.03, lf=(.30, .14, 0, -14, 22), rf=(-.18, -.15, .02, -40, 54), root=(.18, 0), face=ROAR), 'l'),
        (up + 4, dict(hip=(.14, .05, .0), chest=(-60, -20, -8), pelvis=(-44, -10, -4), lh=(.24, .52, -.02), head=(0, -26, -6), ram_l=.08, lf=(.30, .14, .02, -16, 40), rf=(-.12, -.15, .06, -40, 60)), '!'),
        (up + 12, dict(hip=(.04, -.07, .0), chest=(-40, 6, 0), pelvis=(-38, 4, 0), head=(-2, 2, 0), lh=(.26, .20, .10), lw=(-20, 8, 0), ram_l=0, coil_l=0, lf=(.27, .13, 0, -10, 0), rf=(-.20, -.16, 0, -46, 24)))]
    A('light_3', 44, upper(44, 7, 14), start=mix(S, chest=(10, 16, 0), pelvis=(-8, 8, 0)), end=mix(S, root=(.20, 0)), marks={'whoosh': 11, 'step': 13}, blend=4)
    A('launcher', 48, upper(48, 9, 17), end=mix(S, root=(.20, 0)), marks={'whoosh': 14, 'step': 16}, blend=3)
    A('low', 24, [                                           # liver shot from a squat
        (3, dict(hip=(-.02, -.33, 0), chest=(-54, 34, 0), rh=(.02, -.28, -.28), ram_r=-.014, pelvis=(-44, 16, 0), lk=12, rk=14, rf=(-.28, -.18, 0, -40, 34))),
        (8, dict(hip=(.13, -.36, .0), chest=(26, 38, 0), pelvis=(8, 20, 0), rh=(.66, -.27, -.02), rw=(60, 6, 0), re=10, ram_r=.07, head=(0, 0, 0), root=(.06, 0), rf=(-.28, -.18, 0, -14, 46), face=EFFORT), '!'),
        (11, dict(rh=(.64, -.27, .02), ram_r=.05)),
        (18, dict(hip=(.0, -.30, 0), chest=(-12, 30, 0), rh=(.24, -.12, -.15), ram_r=0, rf=(-.28, -.18, 0, -38, 30)))], start=None, end=None, blend=2, marks={'whoosh': 6})

    # --- heavies ---------------------------------------------------------
    A('heavy', 48, [                                         # ram straight: loads the spring, fires it through the target
        (5, dict(rh=(-.10, -.02, -.30), re=10, chest=(-66, 12, -6), pelvis=(-56, 6, -2), hip=(-.12, -.15, -.02), head=(-2, 8, 0), lh=(.36, .04, .08), lf=(.24, .13, .02, -10, -10), ram_r=-.02, face={'grit': .6, 'brow_down': 1}), ''),
        (10, dict(rh=(-.22, -.04, -.28), chest=(-78, 12, -8), hip=(-.14, -.17, -.02), ram_r=-.032, coil_r=-.012, lf=(.34, .13, .07, -8, -14)), ''),
        (13, dict(lf=(.50, .13, 0, -8, 0), hip=(.08, -.17, 0), pelvis=(-20, 10, 0), chest=(-30, 18, 0), rh=(.12, -.02, -.24), root=(.12, 0), rf=(-.34, -.15, 0, -24, 30)), ''),
        (15, dict(rh=(.74, .01, -.02), re=16, rw=(80, 0, 0), chest=(42, 16, 4), pelvis=(26, 12, 2), hip=(.24, -.19, .01), head=(0, 6, 0), ram_r=.17, coil_r=.05, lh=(.10, -.10, .26), root=(.22, 0), rf=(-.38, -.13, 0, 0, 48), face=ROAR), 'l'),
        (20, dict(rh=(.73, .0, .0), chest=(46, 19, 4), ram_r=.155, hip=(.25, -.20, .01), root=(.26, 0))),
        (30, dict(rh=(.44, -.05, -.06), chest=(18, 18, 0), pelvis=(4, 10, 0), ram_r=.05, coil_r=.02, hip=(.14, -.15, 0), rw=(50, 4, 0), lh=(.22, -.05, .18), rf=(-.36, -.14, .02, -20, 30), face=EFFORT)),
        (40, dict(rh=(.22, -.05, -.15), chest=(-14, 16, 0), pelvis=(-24, 8, 0), ram_r=0, coil_r=0, root=(.34, 0), lf=(.34, .13, .015, -8, 4), hip=(.05, -.11, 0), rf=(-.28, -.16, 0, -42, 16)))], end=mix(S, root=(.38, 0)), marks={'step': 13, 'whoosh': 13, 'charge': 5}, blend=3)
    # rolling slam: forward shoulder roll that ends with both rams driven into the floor
    A('sweep', 62, [
        (6, dict(tuck=0, hip=(.02, -.36, 0), chest=(-10, 56, 0), pelvis=(-20, 34, 0), head=(0, 44, 0), lh=(.26, -.30, .16), rh=(.26, -.32, -.16), lk=10, rk=10, rf=(-.24, -.16, 0, -30, 46), face=EFFORT), ''),
        (12, dict(root=(.34, 0), air=1, hip=(.06, -.30, 0), pelvis=(0, 108, 0), chest=(0, 176, 0), head=(0, 216, 0), lh=(.16, -.10, .20), rh=(.16, -.10, -.20), lf=(-.26, .12, .52, 0, 80), rf=(-.36, -.12, .66, 0, 90), lk=12, rk=12, tuck=.6), ''),
        (15, dict(hip=(.10, -.52, 0), pelvis=(0, 176, 0), chest=(0, 236, 0), head=(0, 272, 0), lf=(.12, .13, .98, 0, 60), rf=(.02, -.13, 1.08, 0, 60), tuck=1), ''),
        (19, dict(root=(.80, 0), hip=(.0, -.80, 0), pelvis=(0, 262, 0), chest=(0, 292, 0), head=(0, 330, 0), lf=(.34, .14, .24, 0, 20), rf=(.26, -.14, .32, 0, 20), lh=(.22, .10, .16), rh=(.22, .10, -.16), tuck=.9), ''),
        (25, dict(root=(1.12, 0), air=.0, tuck=0, hip=(-.02, -.34, 0), pelvis=(-10, 366, 0), chest=(-8, 352, 0), head=(0, 344, 0), lf=(.22, .15, 0, 0, 0), rf=(-.22, -.16, 0, -20, 26), lh=(.04, .52, .14), rh=(.04, .52, -.14), le=20, re=20, ram_l=-.03, ram_r=-.03, lw=(30, 0, 0), rw=(30, 0, 0), face=ROAR), ''),
        (29, dict(root=(1.24, 0), hip=(.10, -.46, 0), pelvis=(-6, 398, 0), chest=(-4, 432, 0), head=(0, 392, 0), lh=(.44, -.50, .11), rh=(.44, -.50, -.11), le=10, re=10, ram_l=.14, ram_r=.14, coil_l=.04, coil_r=.04, lk=16, rk=12, rf=(-.26, -.17, 0, -20, 40)), 'l'),
        (36, dict(root=(1.26, 0), hip=(.10, -.48, 0), chest=(-4, 436, 0), lh=(.43, -.50, .12), rh=(.43, -.50, -.12), ram_l=.12, ram_r=.12)),
        (48, dict(hip=(.02, -.26, 0), pelvis=(-24, 378, 0), chest=(-18, 392, 0), head=(-2, 374, 0), lh=(.34, -.22, .14), rh=(.26, -.22, -.15), ram_l=0, ram_r=0, coil_l=0, coil_r=0, lk=6, rk=6, root=(1.26, 0), face=EFFORT))],
      end=mix(S, root=(1.26, 0), pelvis=(-34, 367, 0), chest=(-26, 375, 0), head=(-3, 368, 0)), marks={'roll': 10, 'whoosh': 26, 'slam': 29}, blend=3, lead=0, low=True)

    # --- air --------------------------------------------------------------
    b.jumps(rise=dict(lh=(.24, .06, .22), rh=(.18, .02, -.24)), fall=dict(lh=(.26, .16, .26), rh=(.18, .12, -.28)))
    R = b.rise
    A('air_light', 24, [
        (3, dict(rh=(.0, .02, -.26), chest=(-44, 10, 0), ram_r=-.014)),
        (6, dict(rh=(.64, -.10, -.04), rw=(80, 0, 0), chest=(26, 24, 0), pelvis=(0, 12, 0), ram_r=.07, lf=(.10, .12, .20, 0, 40), rf=(-.22, -.12, .34, -10, 60), face=EFFORT), '!'),
        (10, dict(rh=(.62, -.12, -.02), ram_r=.05)), (17, dict(rh=(.24, .02, -.20), ram_r=0, chest=(-14, 14, 0)))], start=R, end=b.fallp, blend=2, marks={'whoosh': 4}, lead=0)
    A('air_heavy', 44, [                                     # body press: spread, then drop behind both rams
        (7, dict(lh=(-.04, .46, .22), rh=(-.04, .46, -.22), chest=(0, -24, 0), pelvis=(0, -10, 0), head=(0, 10, 0), lf=(.06, .16, .34, 0, 50), rf=(-.10, -.16, .42, 0, 60), ram_l=-.03, ram_r=-.03, lk=20, rk=20, face=ROAR), ''),
        (13, dict(lh=(.38, -.34, .13), rh=(.38, -.34, -.13), le=16, re=16, chest=(0, 74, 0), pelvis=(0, 62, 0), head=(0, 40, 0), hip=(.02, .06, 0), lf=(-.52, .15, .74, 0, 80), rf=(-.58, -.15, .82, 0, 84), ram_l=.13, ram_r=.13, coil_l=.03, coil_r=.03, lk=0, rk=0), '!'),
        (30, dict(lh=(.38, -.35, .13), rh=(.38, -.35, -.13), ram_l=.12, ram_r=.12)),
        (37, dict(ram_l=0, ram_r=0, coil_l=0, coil_r=0, chest=(-10, 40, 0), pelvis=(-14, 26, 0), lf=(.0, .14, .30, 0, 40), rf=(-.24, -.14, .34, 0, 50)))], start=R, end=b.fallp, blend=3, marks={'whoosh': 11}, lead=0)

    # --- specials ---------------------------------------------------------
    A('special', 56, [                                       # spring punch: both rams wind, one long lunge
        (8, dict(hip=(-.16, -.27, -.03), pelvis=(-62, 12, -3), chest=(-86, 24, -8), head=(-2, 6, 0), rh=(-.24, -.12, -.26), re=0, lh=(.30, .02, .10), ram_r=-.036, coil_r=-.016, lf=(.24, .14, 0, -8, 0), lk=8, rk=10, face={'grit': 1, 'brow_down': 1, 'squint': .5}), ''),
        (13, dict(hip=(-.18, -.29, -.03), rh=(-.27, -.13, -.25), chest=(-90, 25, -9))),
        (17, dict(root=(.44, 0), hip=(.10, -.24, 0), pelvis=(-6, 18, 0), chest=(-10, 26, 0), lf=(.50, .13, .02, -6, -6), rf=(-.56, -.13, 0, -14, 50), rh=(.06, -.08, -.25)), ''),
        (20, dict(root=(.86, 0), hip=(.27, -.24, 0), pelvis=(34, 18, 2), chest=(54, 22, 5), rh=(.76, -.02, .0), rw=(84, 0, 0), re=14, lh=(-.02, -.18, .28), ram_r=.20, coil_r=.062, lf=(.44, .13, 0, -8, 0), rf=(-.58, -.12, 0, 4, 58), face=ROAR), 'l'),
        (27, dict(root=(.96, 0), rh=(.75, -.03, .02), ram_r=.18, chest=(58, 25, 5))),
        (40, dict(root=(1.02, 0), rh=(.40, -.06, -.08), rw=(44, 4, 0), ram_r=.03, coil_r=.01, chest=(12, 20, 0), pelvis=(0, 12, 0), hip=(.12, -.18, 0), lh=(.22, -.06, .17), rf=(-.40, -.14, .03, -20, 30), lf=(.36, .13, 0, -8, 0))),
        (50, dict(ram_r=0, coil_r=0, rf=(-.26, -.16, 0, -46, 14)))], end=mix(S, root=(1.08, 0)), marks={'charge': 3, 'step': 18, 'whoosh': 17}, blend=3)
    brace = mix(S, hip=(-.05, -.20, 0), pelvis=(-10, 12, 0), chest=(0, 26, 0), head=(0, 12, 0), lh=(.24, -.03, .12), rh=(.24, -.03, -.12), le=30, re=30, lw=(70, 20, 0), rw=(70, 20, 0), lf=(.22, .20, 0, 10, 0), rf=(-.18, -.22, 0, -22, 0), lk=12, rk=14, ram_l=-.02, ram_r=-.02, face={'grit': .8, 'brow_down': 1, 'squint': .8})
    A('counter', 46, [                                       # absorb: gauntlets crossed, coils compressing
        (4, {k: v for k, v in brace.items() if k != 'root'}, '!'),
        (30, dict(hip=(-.06, -.23, 0), ram_l=-.034, ram_r=-.034, coil_l=-.014, coil_r=-.014))], marks={'charge': 4}, blend=2)
    A('counter_hit', 46, [                                   # release everything that was stored
        (4, dict(hip=(-.12, -.30, 0), chest=(0, 38, 0), lh=(.10, -.14, .18), rh=(.10, -.14, -.18), ram_l=-.036, ram_r=-.036)),
        (9, dict(hip=(.20, -.16, 0), pelvis=(0, 10, 0), chest=(0, 12, 0), head=(0, 2, 0), lh=(.70, .02, .115), rh=(.70, .02, -.115), le=20, re=20, lw=(84, 0, 0), rw=(84, 0, 0), ram_l=.20, ram_r=.20, coil_l=.062, coil_r=.062, root=(.20, 0), lf=(.36, .18, 0, 6, 0), rf=(-.34, -.20, 0, -18, 44), face=ROAR), 'l'),
        (16, dict(lh=(.68, .0, .12), rh=(.68, .0, -.12), ram_l=.17, ram_r=.17)),
        (30, dict(lh=(.36, -.04, .15), rh=(.30, -.05, -.16), ram_l=0, ram_r=0, coil_l=0, coil_r=0, chest=(-14, 18, 0), hip=(.05, -.12, 0)))], start=brace, end=mix(S, root=(.26, 0)), marks={'whoosh': 6}, blend=2)
    A('parry', 22, [
        (3, dict(lh=(.42, .10, -.10), le=20, lw=(60, 0, 0), chest=(-54, 10, -4), hip=(.02, -.10, 0), head=(-2, 4, 0), face=SMIRK), '!'),
        (8, dict(lh=(.36, .06, -.18), chest=(-60, 10, -5)))], blend=2, marks={'whoosh': 1})
    A('throw', 74, [                                         # clinch, headbutt, hip toss
        (6, dict(lh=(.58, .06, .16), rh=(.54, .06, -.14), le=10, re=10, chest=(-8, 18, 0), pelvis=(-14, 10, 0), hip=(.12, -.10, 0), lf=(.40, .16, 0, -4, 0), root=(.10, 0), gl='claw', gr='claw', face=EFFORT), '!'),
        (14, dict(lh=(.34, .06, .16), rh=(.32, .06, -.16), chest=(-6, -16, 0), head=(0, -26, 0), hip=(-.04, -.08, 0)), ''),
        (18, dict(chest=(0, 26, 0), head=(0, 34, 0), hip=(.10, -.10, 0), lh=(.30, -.02, .16), rh=(.28, -.02, -.16), face=ROAR), 'l'),
        (28, dict(hip=(.02, -.30, .0), pelvis=(-70, 24, 0), chest=(-104, 40, -8), head=(-70, 20, 0), lh=(.30, -.14, .22), rh=(.42, -.10, .02), lf=(.30, .06, 0, -60, 0), rf=(-.12, -.26, 0, -100, 10), root=(.24, 0))),
        (38, dict(hip=(-.02, -.12, 0), pelvis=(-120, 30, 0), chest=(-168, 54, -10), head=(-140, 40, 0), lh=(.06, -.26, .48), rh=(-.10, -.26, .42), lf=(.26, .02, 0, -110, 10), rf=(-.10, -.26, .02, -140, 24), face=ROAR), 'l'),
        (52, dict(chest=(-150, 40, -6), pelvis=(-110, 20, 0), head=(-160, 30, 0), hip=(-.02, -.14, 0), lh=(.10, -.20, .40), rh=(-.02, -.22, .30)))], end=mix(S, root=(.30, 0)), marks={'grab': 6, 'butt': 18, 'slam': 40}, blend=3, lead=0, gl='fist')

    # --- super: Clay Avalanche ---------------------------------------------
    A('super_start', 40, [
        (10, dict(hip=(-.06, -.26, 0), chest=(-10, 30, 0), pelvis=(-18, 14, 0), lh=(.16, -.26, .30), rh=(.12, -.26, -.30), head=(0, 18, 0), ram_l=-.036, ram_r=-.036, face={'grit': 1, 'brow_down': 1}), ''),
        (20, dict(lh=(.24, .02, .10), rh=(.24, .02, -.10), chest=(-6, 10, 0), head=(0, -4, 0), hip=(-.08, -.20, 0), le=24, re=24), '!'),
        (27, dict(chest=(-70, 14, -6), rh=(-.16, -.02, -.30), hip=(-.12, -.20, 0), lh=(.34, .02, .10))),
        (31, dict(chest=(40, 16, 4), pelvis=(20, 12, 0), rh=(.76, .0, .0), re=14, rw=(82, 0, 0), ram_r=.18, coil_r=.05, hip=(.24, -.20, 0), root=(.46, 0), lf=(.44, .13, 0, -8, 0), rf=(-.40, -.13, 0, 0, 50), face=ROAR), 'l'),
        (36, dict(root=(.52, 0), ram_r=.16))], end=None, marks={'charge': 6, 'clang': 20, 'whoosh': 29}, blend=3)
    jab = lambda t, s, h: (t, {('lh' if s else 'rh'): (.72, h, .04 if s else -.04), ('rh' if s else 'lh'): (.12, -.02, -.24 if s else .24), 'chest': (-46 if s else 40, 16, 0), 'pelvis': (-34 if s else 16, 10, 0), ('ram_l' if s else 'ram_r'): .13, ('ram_r' if s else 'ram_l'): -.03, ('lw' if s else 'rw'): (82, 0, 0)}, 'l')
    A('super', 128, [
        *[jab(6 + i * 6, i % 2 == 0, [.04, -.14, .02, -.18, .06, -.10, .03, -.2][i]) for i in range(8)],
        (50, dict(hip=(.12, -.18, 0), root=(.24, 0), lf=(.36, .13, 0, -8, 0), rf=(-.36, -.14, 0, -20, 34), face=ROAR)),
        (60, dict(hip=(-.04, -.34, .02), chest=(-70, 40, -6), pelvis=(-50, 20, 0), rh=(-.12, -.30, -.30), lh=(.28, -.02, .12), ram_r=-.036, ram_l=0, face={'grit': 1, 'brow_down': 1})),
        (66, dict(hip=(.18, -.36, 0), chest=(38, 40, 0), pelvis=(14, 22, 0), rh=(.64, -.30, -.02), ram_r=.18, root=(.34, 0), rf=(-.38, -.14, 0, -8, 50), face=ROAR), 'l'),
        (76, dict(rh=(.60, -.30, .0), ram_r=.14)),
        (86, dict(hip=(-.04, -.40, .04), pelvis=(10, 26, 6), chest=(44, 42, 14), lh=(-.10, -.52, .24), lw=(-50, 10, 0), rh=(.20, .02, -.12), ram_r=0, ram_l=-.036, lk=14, face={'grit': 1, 'brow_down': 1})),
        (93, dict(hip=(.18, .06, 0), pelvis=(-40, -8, -2), chest=(-62, -18, -8), head=(0, -26, -4), lh=(.40, .30, .0), lw=(-88, 30, 0), ram_l=.20, coil_l=.06, root=(.46, 0), lf=(.30, .14, .04, -16, 44), rf=(-.10, -.15, .10, -40, 60), air=.6, face=ROAR), 'l'),
        (100, dict(hip=(.16, .12, 0), lh=(.18, .60, -.04), chest=(-70, -26, -10), lf=(.28, .14, .10, -16, 50), rf=(-.08, -.15, .18, -40, 62)), '!'),
        (112, dict(hip=(.04, -.16, 0), air=0, chest=(-40, 12, 0), pelvis=(-36, 6, 0), head=(-2, 4, 0), lh=(.26, .12, .10), lw=(-10, 8, 0), ram_l=0, coil_l=0, lf=(.27, .13, 0, -10, 0), rf=(-.22, -.16, 0, -46, 20), face=EFFORT))], start=None, end=mix(S, root=(.50, 0)), marks={'slam': 93}, blend=4, lead=0)
    b.clips[-1].tracks['root'].insert(0, (0.0, np.array([0., 0.]), ''))

    # --- reactions, wake-up, theatre ------------------------------------------
    b.reactions(w=.82)
    F, H = b.flat, -rig.hip
    A('wakeup', 44, [                                        # rolls onto one gauntlet and pushes the world away
        (8, dict(chest=(-30, -58, -10), pelvis=(-24, -72, -8), head=(-10, -20, 0), hip=(-.26, H + .20, 0), rh=(-.20, -.34, -.34), lh=(.26, -.02, .20), lf=(.42, .16, 0, 10, -10), rf=(.18, -.20, .06, -20, 10), face=EFFORT)),
        (18, dict(chest=(-50, 10, -16), pelvis=(-44, -8, -10), head=(-6, 14, 0), hip=(-.10, -.56, -.04), rh=(-.04, -.50, -.34), lf=(.26, .16, 0, -4, 0), rf=(-.12, -.22, 0, -46, 44), lk=16, rk=20)),
        (28, dict(chest=(-34, 34, 0), pelvis=(-36, 20, 0), hip=(.0, -.30, 0), rh=(.14, -.20, -.22), lh=(.28, -.10, .16), air=0, rf=(-.22, -.17, 0, -48, 24))),
        (36, dict(chest=(-28, 22, 0), hip=(.0, -.13, 0)))], start=F, lead=0, blend=4, low=True)
    A('defeat', 90, [
        (8, dict(head=(-20, -34, 10), chest=(-30, -24, 4), hip=(-.10, -.10, 0), lh=(.10, -.20, .28), rh=(.02, -.24, -.30), rf=(-.36, -.16, 0, -48, 0), face={'jaw': .6, 'wide': .4, 'brow_worry': 1}), '!'),
        (20, dict(head=(-6, 26, 6), chest=(-20, 26, 6), hip=(-.04, -.22, .02), lh=(.12, -.44, .24), rh=(.06, -.46, -.26), rf=(-.24, -.17, 0, -44, 10), face={'jaw': .5, 'blink_l': .5, 'blink_r': .5, 'brow_worry': 1})),
        (32, dict(hip=(-.04, -.56, .02), pelvis=(-20, 8, 0), chest=(-10, 30, 4), lf=(.10, .16, 0, -4, 30), rf=(-.40, -.18, .04, -30, 86), lk=14, rk=10, air=.7)),
        (46, dict(hip=(.02, -.60, .03), chest=(-6, 48, 8), head=(-4, 50, 8))),
        (60, dict(hip=(.24, H + .24, .06), pelvis=(4, 74, 10), chest=(6, 86, 14), head=(30, 84, 20), lf=(-.58, .15, .02, 0, 84), rf=(-.68, -.16, .02, -10, 84), lh=(.30, -.16, .26), rh=(.20, -.24, -.30), air=1), '<'),
        (66, dict(hip=(.26, H + .175, .06), pelvis=(6, 88, 6), chest=(8, 92, 8), head=(48, 88, 16), lh=(.36, -.08, .30), rh=(.12, -.10, -.42))),
        (72, dict(hip=(.26, H + .20, .06)))], end=mix(S, air=1, hip=(.26, H + .172, .06), pelvis=(6, 90, 5), chest=(8, 93, 6), head=(52, 90, 14), lf=(-.64, .15, .01, 0, 86), rf=(-.68, -.17, .01, -14, 86), lh=(.36, -.08, .30), rh=(.12, -.10, -.42), gl='relax', gr='relax', face={'blink_l': 1, 'blink_r': 1, 'jaw': .25}), marks={'knee': 32, 'slam': 64}, lead=0, low=True)
    A('victory', 150, [
        (12, dict(hip=(0, -.05, 0), chest=(-8, 6, 0), pelvis=(-14, 4, 0), head=(0, 2, 0), lh=(.26, -.14, .26), rh=(.24, -.14, -.26), face={'brow_down': .4})),
        (26, dict(lh=(.34, .02, .30), rh=(.34, .02, -.30), chest=(-4, -2, 0), lw=(60, 0, 0), rw=(60, 0, 0), le=20, re=20, ram_l=-.03, ram_r=-.03)),
        (31, dict(lh=(.30, .0, .115), rh=(.30, .0, -.115), le=40, re=40, chest=(-2, 10, 0), hip=(.02, -.08, 0), ram_l=.05, ram_r=.05, face=ROAR), 'l'),
        (40, dict(lh=(.30, .02, .14), rh=(.30, .02, -.14), ram_l=0, ram_r=0, face=SMIRK)),
        (62, dict(rh=(.06, .62, -.18), re=-6, rw=(-10, 0, 0), lh=(.12, -.40, .30), lw=(10, 0, 0), le=0, chest=(-18, -10, -6), pelvis=(-20, 0, 0), head=(14, -20, 0), hip=(0, -.02, 0), ram_r=.14, face=ROAR), ''),
        (92, dict(rh=(.05, .64, -.17), chest=(-20, -11, -6), head=(18, -18, 0), face=ROAR)),
        (118, dict(rh=(.18, -.24, -.30), lh=(.18, -.26, .30), chest=(-6, 2, 0), head=(6, -4, -4), ram_r=0, face=SMIRK, le=16, re=16))],
      end=mix(S, hip=(0, -.02, 0), pelvis=(-14, 2, 0), chest=(-6, 2, 0), head=(8, -4, -6), lh=(.16, -.28, .31), rh=(.16, -.26, -.31), le=18, re=18, lf=(.12, .16, 0, 8, 0), rf=(-.12, -.17, 0, -34, 0), face=SMIRK), marks={'clang': 31}, lead=0)
    A('entrance', 130, [                                      # tightens the straps, tests the rams, hits the bag
        (0, dict(hip=(0, -.02, 0), pelvis=(-12, 2, 0), chest=(-10, 14, 0), head=(0, 22, 0), lh=(.26, -.22, .10), rh=(.20, -.16, -.04), lf=(.10, .16, 0, 8, 0), rf=(-.10, -.16, 0, -30, 0), lw=(10, 10, 0), rw=(60, 20, 0), face={'brow_down': .3}, gl='fist', gr='claw', root=(0, 0))),
        (14, dict(rh=(.24, -.12, .02), chest=(-14, 15, 0))), (22, dict(rh=(.16, -.20, -.06), chest=(-6, 14, 0), gr='fist')),
        (32, dict(rh=(.24, -.12, .02), chest=(-14, 15, 0), gr='claw')), (40, dict(rh=(.15, -.21, -.08), chest=(-6, 13, 0), gr='fist')),
        (54, dict(lh=(.30, -.02, .16), rh=(.20, -.04, -.18), head=(-2, 6, 0), chest=(-26, 14, 0), pelvis=(-34, 6, 0), hip=(-.01, -.085, 0), lf=(.27, .13, 0, -8, 0), rf=(-.24, -.16, 0, -48, 12), ram_l=-.02, ram_r=-.02, face={'brow_down': .8, 'grit': .3})),
        (62, dict(ram_l=.10, ram_r=.10), 'l'), (68, dict(ram_l=0, ram_r=0)),
        (78, dict(rh=(-.12, -.02, -.30), chest=(-66, 14, -6), pelvis=(-54, 8, 0), hip=(-.10, -.14, 0), ram_r=-.03)),
        (84, dict(rh=(.72, .02, -.02), rw=(82, 0, 0), re=14, chest=(38, 14, 4), pelvis=(20, 10, 0), hip=(.18, -.16, 0), ram_r=.17, coil_r=.05, rf=(-.34, -.14, 0, -6, 46), face=ROAR), 'l'),
        (91, dict(rh=(.71, .01, .0), ram_r=.15)), (104, dict(rh=(.26, -.04, -.14), rw=(26, 6, 0), chest=(-16, 15, 0), pelvis=(-24, 8, 0), ram_r=0, coil_r=0, hip=(.02, -.10, 0), rf=(-.26, -.16, 0, -46, 16), face=SMIRK))], start=None, marks={'strap': 22, 'strap2': 40, 'charge': 56, 'bag': 84}, lead=0)
    A('select', 60, [
        (10, dict(lh=(.36, .06, .26), rh=(.36, .06, -.26), chest=(-6, 0, 0), pelvis=(-16, 4, 0), le=24, re=24, ram_l=-.03, ram_r=-.03, head=(0, 6, 0))),
        (15, dict(lh=(.31, .03, .115), rh=(.31, .03, -.115), le=44, re=44, lw=(70, 0, 0), rw=(70, 0, 0), chest=(-4, 14, 0), hip=(.03, -.11, 0), ram_l=.06, ram_r=.06, face=ROAR), 'l'),
        (24, dict(ram_l=0, ram_r=0, lh=(.30, .03, .15), rh=(.30, .03, -.15), face=SMIRK)), (44, dict(chest=(-22, 10, 0), face=SMIRK))], marks={'clang': 15}, lead=0)
    crouched(next(c for c in b.clips if c.name == 'low'), b.C, 24, 8, .06)
    return b.clips
