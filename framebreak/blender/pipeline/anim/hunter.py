"""HUNTER performance: servo-precise. Coiled low, moves in straight snaps, stops dead, then drifts like a machine idling."""
import math

import numpy as np

from anim.dsl import Book, add, mix
from anim.outlaw import crouched

POINTS = {'tip_l': ('blade_tip_l', 0, .22, 0), 'tip_r': ('blade_tip_r', 0, .22, 0), 'mid_l': ('blade_l', 0, .10, 0), 'mid_r': ('blade_r', 0, .10, 0)}

OUT = dict(blade_l=.215, blade_r=.215, blade_tip_l=.185, blade_tip_r=.185)
IN = dict(blade_l=0., blade_r=0., blade_tip_l=0., blade_tip_r=0.)
STANCE = dict(
    hip=(-.02, -.175, 0), pelvis=(26, 14, 0), chest=(20, 26, 0), head=(2, -2, 0),
    rh=(.34, -.14, -.12), lh=(.02, -.24, .30), re=6, le=14, rw=(42, 4, -6), lw=(30, 0, 0),
    rf=(.30, -.12, 0, 6, 0), lf=(-.32, .15, 0, 50, 24), lk=6, rk=4, gl='claw', gr='claw', face={}, **OUT)
HOT = {'brow_down': 1, 'squint': .3}
LOCK = {'squint': .9}
FLARE = {'shout': 1}


def clips(rig):
    b = Book(rig, STANCE,
             block=dict(rh=(.25, .06, .05), lh=(.23, .05, -.05), re=26, le=26, rw=(4, 0, 0), lw=(4, 0, 0), chest=(8, 18, 0)),
             block_low=dict(rh=(.28, -.26, .04), lh=(.26, -.26, -.04), re=18, le=18, rw=(10, 0, 0), lw=(10, 0, 0)))
    S, A = b.stance, b.add
    b.breathe('idle', 96, .8, extra=lambda a, B: {'head': (2 + 5 * (math.sin(a) > .86), -2, 0)})
    b.gait('walk_f', 30, (.78, 0), order=('r', 'l'), lift=.05, duty=.54, bob=.008, twist=-6, heel=22, toe=-10, arm=.012)
    b.gait('walk_b', 32, (-.64, 0), order=('l', 'r'), lift=.045, duty=.56, bob=.008, twist=5, arm=.010)
    b.gait('side_l', 26, (0, .62), order=('l', 'r'), lift=.04, duty=.52, bob=.008, twist=0, arm=.008)
    b.gait('side_r', 26, (0, -.62), order=('r', 'l'), lift=.04, duty=.52, bob=.008, twist=0, arm=.008)
    A('near', 14, [], end=mix(S, rh=(.22, .05, -.10), re=2, rw=(16, 0, 0), lh=(.10, -.16, .22), le=4), lead=0, blend=0)        # close guard: the front blade stands up instead of reaching out
    A('dash_f', 20, [
        (3, dict(hip=(.02, -.30, 0), chest=(14, 46, 0), pelvis=(20, 26, 0), lf=(-.36, .14, 0, 36, 44))),
        (8, dict(root=(.86, 0), hip=(.10, -.34, 0), chest=(6, 66, 0), pelvis=(10, 44, 0), head=(0, 2, 0), rh=(-.22, -.16, -.34), lh=(-.26, -.16, .34), rf=(.40, -.10, .05, 0, -4), lf=(-.62, .10, .02, 14, 64), face=LOCK), '!'),
        (13, dict(root=(1.36, 0), rf=(.38, -.12, 0, 4, 0), lf=(-.44, .13, .08, 30, 40), hip=(.06, -.28, 0), chest=(14, 42, 0)))], end=mix(S, root=(1.5, 0)), blend=2, marks={'step': 2, 'servo': 1})
    A('dash_b', 24, [                                          # back handspring compressed into one flip
        (4, dict(hip=(-.04, -.30, 0), chest=(14, 10, 0), rh=(.16, .30, -.18), lh=(.10, .30, .20))),
        (9, dict(root=(-.42, 0), air=1, hip=(-.05, .06, 0), pelvis=(8, -82, 0), chest=(6, -118, 0), head=(0, -140, 0), rf=(.34, -.12, .74, 0, 30), lf=(.10, .13, .66, 10, 40), rh=(-.10, .46, -.18), lh=(-.10, .46, .18), tuck=.75), ''),
        (14, dict(root=(-.92, 0), hip=(.0, .10, 0), pelvis=(6, -236, 0), chest=(4, -262, 0), head=(0, -280, 0), rf=(.02, -.12, .92, 0, 40), lf=(-.18, .13, .96, 10, 40), rh=(-.06, .34, -.22), lh=(-.06, .34, .22), tuck=1), ''),
        (19, dict(root=(-1.34, 0), air=0, hip=(.02, -.32, 0), pelvis=(24, -334, 0), chest=(18, -318, 0), head=(2, -352, 0), tuck=0, rf=(.30, -.12, 0, 6, 0), lf=(-.32, .15, 0, 50, 24), rh=(.24, -.26, -.24), lh=(.02, -.30, .32)))],
      end=mix(S, root=(-1.42, 0), pelvis=(26, -346, 0), chest=(20, -334, 0), head=(2, -362, 0)), blend=2, marks={'servo': 1, 'step': 18}, lead=0)
    A('dodge', 26, [
        (4, dict(hip=(.0, -.34, -.08), chest=(34, 40, -14), pelvis=(34, 20, -8), root=(.02, .12)), '!'),
        (10, dict(root=(.04, .46), hip=(.0, -.42, .0), chest=(-10, 46, 10), pelvis=(-4, 24, 6), rf=(.24, -.02, .06, 0, 14), lf=(-.24, .22, 0, 40, 20))),
        (17, dict(root=(.02, .70), hip=(.0, -.30, .03), chest=(14, 34, 8), rf=(.30, -.10, 0, 6, 0), lf=(-.30, .20, .02, 50, 20)))], end=mix(S, root=(0, .74)), blend=2, marks={'servo': 1})

    A('light_1', 19, [                                         # piston jab, blade-first
        (2, dict(rh=(.20, -.12, -.20), chest=(4, 24, 0))),
        (5, dict(rh=(.62, -.05, -.12), re=8, rw=(80, 0, 0), chest=(44, 22, 0), pelvis=(34, 14, 0), hip=(.09, -.19, 0), rf=(.40, -.12, 0, 4, 0), root=(.08, 0), face=HOT), '!'),
        (8, dict(rh=(.61, -.05, -.12), root=(.10, 0))), (13, dict(rh=(.38, -.10, -.10), rw=(50, 4, -4), chest=(24, 25, 0)))], end=mix(S, root=(.10, 0)), marks={'whoosh': 3, 'servo': 1}, blend=2)
    A('light_2', 24, [                                         # left blade crosses the throat line
        (3, dict(lh=(-.02, .0, .42), le=60, lw=(86, 0, 0), chest=(46, 20, 0), pelvis=(36, 12, 0))),
        (7, dict(lh=(.56, -.07, .08), le=72, chest=(-14, 22, 0), pelvis=(2, 14, 0), hip=(.10, -.20, 0), root=(.08, 0), lf=(-.36, .14, 0, 24, 40), face=HOT), ''),
        (9, dict(lh=(.46, -.02, -.20), le=66, chest=(-44, 24, -3), pelvis=(-14, 14, 0), root=(.12, 0)), 'l'),
        (12, dict(lh=(.26, -.06, -.34), chest=(-54, 25, -4)), '!'), (18, dict(lh=(.10, -.20, .16), le=20, lw=(40, 0, 0), chest=(6, 26, 0), lf=(-.33, .15, .015, 44, 26)))], start=mix(S, rh=(.40, -.08, -.10), chest=(34, 24, 0)), end=mix(S, root=(.14, 0)), marks={'whoosh': 6}, blend=3)
    A('light_3', 40, [                                         # both blades: scissor and hold
        (6, dict(rh=(.06, .10, -.44), lh=(.06, .10, .44), re=60, le=60, rw=(80, 0, 0), lw=(80, 0, 0), chest=(14, 4, 0), pelvis=(18, 6, 0), hip=(-.05, -.16, 0), face=LOCK)),
        (11, dict(rh=(.54, -.02, -.06), lh=(.54, .06, .06), re=60, le=60, chest=(4, 30, 0), pelvis=(8, 20, 0), hip=(.16, -.24, 0), root=(.24, 0), rf=(.46, -.13, 0, 2, 0), lf=(-.44, .13, 0, 24, 48), face=FLARE), 'l'),
        (13, dict(rh=(.44, -.06, .24), lh=(.44, .08, -.24), chest=(2, 34, 0), root=(.28, 0)), 'l'),
        (24, dict(rh=(.42, -.07, .23), lh=(.42, .07, -.23), hip=(.15, -.24, 0))),
        (33, dict(rh=(.36, -.14, -.04), lh=(.14, -.18, .14), chest=(14, 28, 0), hip=(.05, -.20, 0), lf=(-.36, .15, .015, 40, 30)))], end=mix(S, root=(.32, 0)), marks={'whoosh': 9, 'servo': 2}, blend=3)
    A('low', 22, [
        (3, dict(rh=(.10, -.34, -.26), chest=(-2, 40, 0))),
        (7, dict(rh=(.58, -.50, .0), rw=(80, 0, 0), chest=(42, 46, 0), pelvis=(34, 26, 0), hip=(.12, -.44, 0), root=(.08, 0), face=HOT), '!'),
        (10, dict(rh=(.57, -.50, .02))), (16, dict(rh=(.36, -.26, -.10), chest=(22, 36, 0)))], start=None, end=None, marks={'whoosh': 5}, blend=2)

    A('heavy', 48, [                                           # cross lunge: tears an X through the guard
        (6, dict(rh=(-.06, .16, -.40), lh=(-.10, .14, .40), re=50, le=50, chest=(26, -2, 0), pelvis=(26, 2, 0), hip=(-.12, -.20, 0), rf=(.24, -.12, .02, 6, -8), face=LOCK)),
        (12, dict(rh=(-.12, .20, -.40), lh=(-.14, .18, .40), hip=(-.15, -.22, 0), chest=(28, -6, 0), rf=(.34, -.12, .08, 6, -10))),
        (15, dict(root=(.30, 0), rf=(.54, -.12, 0, 2, 0), hip=(.10, -.26, 0), rh=(.40, .20, -.22), lh=(.36, .16, .24), chest=(12, 20, 0), pelvis=(16, 14, 0), lf=(-.50, .13, 0, 24, 50), face=FLARE)),
        (17, dict(root=(.46, 0), hip=(.22, -.34, 0), rh=(.44, -.22, .28), lh=(.42, -.26, -.26), chest=(4, 50, 0), pelvis=(8, 30, 0)), 'l'),
        (21, dict(root=(.52, 0), rh=(.28, -.34, .40), lh=(.26, -.36, -.38), chest=(4, 58, 0)), '!'),
        (31, dict(rh=(.28, -.33, .38), lh=(.26, -.35, -.36), hip=(.20, -.33, 0))),
        (41, dict(rh=(.32, -.20, .0), lh=(.10, -.26, .16), chest=(16, 32, 0), hip=(.06, -.23, 0), lf=(-.38, .15, .015, 42, 28)))], end=mix(S, root=(.56, 0)), marks={'servo': 1, 'step': 15, 'whoosh': 14}, blend=3)
    A('launcher', 48, [                                        # hydraulic launch: both legs fire, knee then double upward cut
        (7, dict(hip=(.0, -.42, 0), pelvis=(20, 30, 0), chest=(14, 48, 0), head=(0, 10, 0), rh=(.18, -.52, -.16), lh=(.10, -.52, .20), rf=(.26, -.12, 0, 6, 0), lk=12, rk=12, face=LOCK)),
        (12, dict(hip=(.08, -.46, 0), chest=(10, 46, 0), rh=(.30, -.56, -.12), lh=(.26, -.56, .14), root=(.10, 0))),
        (15, dict(hip=(.18, -.04, 0), pelvis=(14, 0, 0), chest=(8, 4, 0), rh=(.56, .02, -.10), lh=(.54, .0, .12), rw=(0, 0, 0), lw=(0, 0, 0), lf=(.20, .10, .30, 10, 40), root=(.20, 0), rf=(.26, -.12, 0, 4, 30), air=.3, face=FLARE), 'l'),
        (18, dict(hip=(.18, .16, 0), pelvis=(14, -10, 0), chest=(8, -20, 0), head=(0, -20, 0), rh=(.24, .56, -.14), lh=(.20, .56, .16), lf=(.30, .10, .52, 6, 30), rf=(.20, -.12, .14, 4, 62), air=1)), 
        (25, dict(hip=(.14, .10, 0), rh=(.06, .60, -.18), lh=(.04, .60, .20), chest=(10, -22, 0), lf=(.12, .12, .24, 20, 40), rf=(.20, -.12, .06, 4, 50))),
        (32, dict(hip=(.04, -.30, 0), air=0, pelvis=(24, 16, 0), chest=(18, 32, 0), head=(0, 4, 0), rh=(.28, -.10, -.20), lh=(.06, -.10, .32), rf=(.28, -.12, 0, 6, 0), lf=(-.30, .15, 0, 46, 26)))], end=mix(S, root=(.24, 0)), marks={'servo': 5, 'whoosh': 13, 'burst': 14, 'step': 31}, blend=3)
    A('sweep', 48, [                                           # spinning sweep: drops to the hand, leg scythes, blade follows
        (6, dict(hip=(-.02, -.46, 0), chest=(60, 40, 0), pelvis=(54, 24, 0), rh=(.18, -.40, -.04), lh=(-.10, -.40, .36), lk=16, rk=16, face=LOCK)),
        (12, dict(hip=(.0, -.60, .04), pelvis=(-60, 30, 0), chest=(-40, 54, 10), head=(0, 10, 0), rf=(.10, -.10, 0, -40, 30), lf=(.10, .56, .06, -60, 0), lh=(.10, -.72, .30), rh=(-.20, -.10, -.34)), ''),
        (16, dict(hip=(.02, -.62, .02), pelvis=(-150, 30, 0), chest=(-130, 50, 8), lf=(.86, .02, .06, -170, 0), rf=(.06, -.02, 0, -130, 34), lh=(-.12, -.72, .20), rh=(.20, -.20, -.40), root=(.10, 0), face=FLARE), 'l'),
        (20, dict(pelvis=(-240, 28, 0), chest=(-220, 46, 6), lf=(.10, -.60, .08, -260, 10), rf=(.04, .02, 0, -220, 34)), 'l'),
        (26, dict(hip=(.0, -.50, 0), pelvis=(-318, 22, 0), chest=(-300, 36, 0), head=(-330, 4, 0), lf=(-.34, .10, .04, -300, 20), rf=(.20, -.10, 0, -330, 10), lh=(-.04, -.30, .34), rh=(.42, -.38, -.04), root=(.14, 0))),
        (30, dict(rh=(.50, -.40, .16), chest=(-316, 38, 0)))],
      start=True, end=mix(S, root=(.16, 0), pelvis=(-334, 14, 0), chest=(-340, 26, 0), head=(-358, -2, 0), rf=(.30, -.12, 0, -354, 0), lf=(-.32, .15, 0, -310, 24)), marks={'servo': 1, 'whoosh': 13, 'whoosh2': 25}, blend=3, lead=0, low=True)

    b.jumps(rise=dict(rh=(.18, -.04, -.30), lh=(-.06, .0, .34), lf=(-.10, .12, .34, 10, 60), rf=(.14, -.10, .16, 0, 50)), fall=dict(rh=(.10, .24, -.36), lh=(-.02, .26, .36)))
    R = b.rise
    A('air_light', 22, [
        (2, dict(rh=(.10, .26, -.26), chest=(0, 4, 0))), (5, dict(rh=(.56, -.14, -.04), rw=(60, 0, 0), chest=(40, 34, 0), pelvis=(24, 18, 0), face=HOT), 'l'),
        (9, dict(rh=(.34, -.40, .20), chest=(50, 42, 0)), '!'), (16, dict(rh=(.14, -.06, -.26), chest=(20, 24, 0)))], start=R, end=b.fallp, marks={'whoosh': 4}, blend=2, lead=0)
    A('air_heavy', 46, [                                       # piston dive: folds, then the heel comes down like a press
        (7, dict(hip=(0, .06, 0), pelvis=(10, -24, 0), chest=(8, 24, 0), head=(0, 26, 0), rf=(.34, -.10, .62, 0, 0), lf=(-.06, .12, .50, 10, 50), rh=(-.16, .06, -.40), lh=(-.18, .06, .42), face=LOCK)),
        (12, dict(pelvis=(14, -46, 0), chest=(10, -34, 0), head=(0, 6, 0), rf=(.58, -.08, -.02, 0, 34), lf=(-.02, .12, .54, 10, 60), rh=(-.30, .20, -.36), lh=(-.32, .22, .38), face=FLARE), '!'),
        (30, dict(rf=(.58, -.08, -.03, 0, 34))), (38, dict(pelvis=(20, 6, 0), chest=(16, 26, 0), rf=(.20, -.12, .12, 0, 30), lf=(-.18, .13, .26, 20, 50)))], start=R, end=b.fallp, marks={'servo': 2, 'whoosh': 10, 'burst': 11}, blend=3, lead=0)

    A('special', 64, [                                         # rocket fist: brace, fire, recoil, catch
        (7, dict(lh=(.10, -.02, .26), le=20, lw=(90, 0, 0), chest=(38, 22, 0), pelvis=(34, 12, 0), hip=(-.08, -.24, 0), rh=(.10, -.10, -.24), rw=(20, 0, 0), blade_l=0, blade_tip_l=0, gl='fist', face=LOCK)),
        (12, dict(lh=(.30, .02, .18), chest=(14, 20, 0), rh=(.28, -.06, .12), re=30)),
        (15, dict(lh=(.52, .04, .10), chest=(-12, 14, 0), pelvis=(6, 8, 0), hip=(-.02, -.20, 0), face=FLARE), 'l'),
        (18, dict(lh=(.34, .10, .16), chest=(6, 2, 0), hip=(-.12, -.18, 0), pelvis=(14, 0, 0), lf=(-.40, .16, 0, 50, 10)), '!'),
        (40, dict(lh=(.40, .08, .14), chest=(2, 8, 0), hip=(-.08, -.19, 0), face=HOT)),
        (46, dict(lh=(.16, .04, .24), chest=(30, 10, 0), hip=(-.12, -.22, 0)), '!'),
        (54, dict(lh=(.04, -.16, .30), blade_l=.0, blade_tip_l=.0, chest=(24, 22, 0), gl='claw')), (60, dict(blade_l=.215, blade_tip_l=.185), '!')], marks={'charge': 3, 'fire': 14, 'catch': 44, 'servo': 58}, blend=3)
    A('detach', 60, [                                          # sheds its armour outward, then calls it home
        (8, dict(hip=(-.02, -.38, 0), chest=(4, 58, 0), pelvis=(10, 30, 0), head=(0, 40, 0), rh=(.16, -.30, .16), lh=(.14, -.30, -.16), re=30, le=30, rw=(10, 20, 0), lw=(10, 20, 0), face={'blink_l': 1, 'blink_r': 1}, **IN)),
        (14, dict(hip=(.0, -.08, 0), chest=(4, -26, 0), pelvis=(10, -8, 0), head=(0, -22, 0), rh=(-.06, .06, -.56), lh=(-.06, .06, .56), rw=(60, -20, 0), lw=(60, -20, 0), gl='open', gr='open', face=FLARE), '!'),
        (30, dict(hip=(.0, -.10, 0), chest=(4, -20, 0), rh=(-.02, .02, -.55), lh=(-.02, .02, .55), face=HOT)),
        (42, dict(hip=(-.04, -.24, 0), chest=(8, 26, 0), head=(0, 8, 0), rh=(.24, -.12, .02), lh=(.22, -.12, -.02), gl='fist', gr='fist', re=36, le=36, face=LOCK)),
        (52, dict(blade_r=.215, blade_tip_r=.185, blade_l=.215, blade_tip_l=.185, rh=(.34, -.12, -.12)), '!')], marks={'servo': 3, 'burst': 13, 'catch': 42}, blend=3)
    guard = mix(S, rh=(.30, .10, .10), lh=(.28, .02, -.10), re=44, le=44, rw=(0, 0, 0), lw=(0, 0, 0), chest=(4, 12, 0), pelvis=(14, 8, 0), hip=(-.05, -.24, 0), head=(0, 8, 0), face=LOCK)
    A('counter', 44, [(4, {k: v for k, v in guard.items() if k != 'root'}, '!'), (30, dict(hip=(-.06, -.25, 0)))], marks={'servo': 1}, blend=2)
    A('counter_hit', 48, [                                     # flash step past the attacker, cut on exit
        (4, dict(hip=(.0, -.38, 0), chest=(-30, 50, 0), rh=(-.10, -.10, -.30), lh=(.10, -.20, -.10), face=LOCK)),
        (9, dict(root=(1.10, 0), hip=(.16, -.34, 0), chest=(56, 36, 0), pelvis=(30, 22, 0), rh=(.50, -.04, .10), rw=(80, 0, 0), re=40, rf=(.50, -.12, 0, 2, 0), lf=(-.54, .12, 0, 20, 58), face=FLARE), 'l'),
        (13, dict(root=(1.56, 0), rh=(.10, .0, .42), chest=(90, 30, 0)), '!'), (30, dict(rh=(.12, .0, .40), root=(1.60, 0))),
        (40, dict(rh=(.30, -.12, -.08), chest=(26, 26, 0), hip=(.02, -.20, 0), lf=(-.36, .15, .015, 44, 28)))], start=guard, end=mix(S, root=(1.62, 0)), marks={'burst': 6, 'whoosh': 8}, blend=2)
    A('parry', 20, [(3, dict(rh=(.42, .10, .14), re=30, rw=(20, 0, 0), chest=(42, 16, 0), hip=(.02, -.18, 0), face=HOT), '!'), (8, dict(rh=(.36, .08, .22), chest=(50, 15, 0)))], marks={'whoosh': 1}, blend=2)
    A('throw', 72, [                                           # clamps, vaults over the shoulder, drives them down from behind
        (6, dict(rh=(.56, .06, -.08), lh=(.52, .06, .12), rw=(80, 0, 0), lw=(80, 0, 0), chest=(10, 24, 0), hip=(.10, -.20, 0), root=(.10, 0), rf=(.42, -.13, 0, 4, 0), gl='claw', gr='claw', face=HOT, **IN), '!'),
        (14, dict(hip=(.10, -.34, 0), chest=(8, 34, 0), tuck=0, rf=(.42, -.13, 0, 4, 20), lf=(-.24, .16, 0, 40, 40))),
        (22, dict(root=(.50, 0), air=1, tuck=1, hip=(.0, .66, 0), pelvis=(10, 120, 0), chest=(8, 150, 0), head=(0, 150, 0), rh=(.44, -.10, -.10), lh=(.44, -.10, .12), rf=(-.10, -.12, 1.30, 0, 70), lf=(-.24, .12, 1.20, 0, 70)), ''),
        (31, dict(root=(1.16, 0), hip=(.0, .30, 0), pelvis=(6, 300, 0), chest=(4, 310, 0), head=(0, 320, 0), rh=(-.10, .44, -.12), lh=(-.10, .44, .14), rf=(.20, -.12, .30, 0, 20), lf=(-.10, .13, .34, 0, 30), tuck=.8), ''),
        (37, dict(root=(1.30, 0), air=0, tuck=0, hip=(.0, -.42, 0), pelvis=(4, 372, 0), chest=(4, 402, 0), head=(0, 380, 0), rh=(.34, -.46, -.10), lh=(.32, -.46, .12), rf=(.28, -.14, 0, 6, 0), lf=(-.26, .15, 0, 40, 34), face=FLARE), 'l'),
        (52, dict(hip=(.0, -.40, 0), chest=(4, 400, 0)))],
      end=mix(S, root=(1.34, 0), pelvis=(26, 374, 0), chest=(20, 386, 0), head=(2, 358, 0)), marks={'grab': 6, 'servo': 13, 'slam': 37}, blend=3, lead=0)

    A('super_start', 40, [                                     # Overdrive: plates unfold, vents open
        (8, dict(hip=(-.04, -.36, 0), chest=(4, 50, 0), pelvis=(10, 26, 0), head=(0, 40, 0), rh=(.10, -.38, -.30), lh=(.06, -.38, .32), face={'blink_l': 1, 'blink_r': 1}, **IN)),
        (18, dict(hip=(.0, -.14, 0), chest=(4, -10, 0), pelvis=(10, 0, 0), head=(0, -12, 0), rh=(-.10, -.12, -.48), lh=(-.12, -.12, .50), face=FLARE, **OUT), '!'),
        (26, dict(hip=(-.10, -.30, 0), chest=(30, 34, 0), rh=(-.20, -.10, -.36), lh=(-.10, -.20, .40), face=LOCK)),
        (31, dict(root=(.90, 0), hip=(.20, -.34, 0), chest=(46, 34, 0), pelvis=(30, 22, 0), rh=(.62, .0, .0), rw=(80, 0, 0), rf=(.52, -.12, 0, 2, 0), lf=(-.54, .12, 0, 20, 58), face=FLARE), 'l'),
        (36, dict(root=(1.0, 0)))], end=None, marks={'servo': 4, 'burst': 17, 'whoosh': 29}, blend=3)
    A('super', 126, [
        (8, dict(lh=(-.04, .10, .44), le=60, chest=(50, 14, 0), root=(.02, 0))),
        (13, dict(lh=(.54, .0, -.06), lw=(80, 0, 0), chest=(-34, 26, 0), pelvis=(-8, 14, 0), hip=(.16, -.24, 0), root=(.14, 0), face=FLARE), 'l'),
        (17, dict(lh=(.24, -.06, -.38), chest=(-54, 28, 0)), '!'),
        (30, dict(rh=(-.10, -.30, -.34), chest=(-16, 40, 0), hip=(.02, -.40, 0), face=LOCK)),
        (36, dict(rh=(.50, .24, -.04), rw=(0, 0, 0), chest=(30, -4, 0), pelvis=(20, 0, 0), hip=(.18, -.08, 0), root=(.22, 0), rf=(.34, -.12, 0, 4, 24), face=FLARE), 'l'),
        (41, dict(rh=(.14, .60, -.10), chest=(36, -20, 0), hip=(.16, .06, 0), rf=(.32, -.12, .06, 4, 44)), '!'),
        (54, dict(hip=(.0, -.40, 0), pelvis=(120, 24, 0), chest=(140, 40, 0), head=(60, 10, 0), rh=(.10, -.10, -.40), lh=(-.10, -.10, .40), rf=(.24, -.10, 0, 60, 10), lf=(-.24, .14, 0, 120, 24), face=LOCK)),
        (62, dict(pelvis=(300, 20, 0), chest=(330, 30, 0), head=(300, 6, 0), rh=(.40, .0, -.30), lh=(-.30, .0, .40), re=60, le=60, rw=(80, 0, 0), lw=(80, 0, 0), root=(.30, 0), rf=(.30, -.12, 0, 300, 20), lf=(-.30, .14, .02, 340, 30)), ''),
        (68, dict(pelvis=(392, 16, 0), chest=(410, 26, 0), head=(362, 0, 0), rh=(.58, -.04, .02), lh=(-.20, -.06, .44), hip=(.16, -.28, 0), root=(.40, 0), rf=(.46, -.12, 0, 364, 0), lf=(-.46, .13, 0, 390, 50), face=FLARE), 'l'),
        (78, dict(hip=(-.06, -.30, 0), pelvis=(386, 10, 0), chest=(378, -6, 0), rh=(-.10, .20, -.42), lh=(-.12, .18, .42), re=50, le=50, rf=(.36, -.12, .06, 366, -10), face=LOCK)),
        (88, dict(root=(.72, 0), hip=(.24, -.36, 0), pelvis=(370, 32, 0), chest=(364, 54, 0), rh=(.42, -.24, .28), lh=(.42, -.28, -.26), rf=(.54, -.12, 0, 362, 0), lf=(-.52, .13, 0, 384, 56), face=FLARE), 'l'),
        (93, dict(rh=(.26, -.36, .40), lh=(.24, -.38, -.38), root=(.76, 0)), '!'),
        (106, dict(hip=(.06, -.26, 0), chest=(376, -8, 0), pelvis=(384, 0, 0), head=(362, -16, 0), rh=(.0, -.20, -.48), lh=(-.02, -.20, .50), face={'blink_l': .7, 'blink_r': .7}))],
      start=None, end=mix(S, root=(.80, 0), pelvis=(386, 14, 0), chest=(380, 26, 0), head=(362, -2, 0), rf=(.30, -.12, 0, 366, 0), lf=(-.32, .15, 0, 410, 24)), marks={'whoosh': 11, 'whoosh2': 34, 'whoosh3': 66, 'slam': 88, 'vent': 104}, blend=4, lead=0)
    b.clips[-1].tracks['root'].insert(0, (0.0, np.array([0., 0.]), ''))

    b.reactions(w=1.12)
    F, H = b.flat, -rig.hip
    A('wakeup', 36, [                                          # kip-up
        (6, dict(pelvis=(0, -140, 0), chest=(0, -104, 0), hip=(-.34, H + .42, 0), lf=(-.10, .12, 1.10, 0, 40), rf=(-.10, -.12, 1.14, 0, 40), lh=(.10, .20, .24), rh=(.10, .20, -.24), face=LOCK)),
        (13, dict(pelvis=(8, -52, 0), chest=(6, -70, 0), head=(0, -40, 0), hip=(-.16, -.36, 0), lf=(.30, .14, .20, 0, 30), rf=(.34, -.14, .20, 0, 30), lh=(-.20, .0, .40), rh=(-.20, .0, -.40)), ''),
        (19, dict(pelvis=(22, 24, 0), chest=(18, 40, 0), head=(2, 6, 0), hip=(.0, -.42, 0), air=0, rf=(.30, -.12, 0, 6, 0), lf=(-.24, .15, 0, 40, 20), lh=(.04, -.30, .34), rh=(.26, -.30, -.18)))], start=F, lead=0, blend=3, marks={'servo': 2, 'step': 17}, low=True)
    A('defeat', 100, [                                         # systems fail one joint at a time
        (6, dict(head=(20, -26, 12), chest=(30, -10, 6), face={'wide': 1}), '!'), (14, dict(head=(-10, 20, -10), chest=(6, 34, -6), rh=(.20, -.44, -.18), face={'blink_l': 1, 'squint': 1})),
        (22, dict(lh=(.10, -.48, .22), chest=(16, 24, 4), hip=(-.02, -.30, 0), face={'blink_r': 1, 'squint': .4})),
        (34, dict(hip=(-.06, -.55, 0), pelvis=(20, 10, 0), chest=(14, 36, 0), head=(6, 30, 0), rf=(.18, -.14, 0, 6, 10), lf=(-.38, .16, .03, 30, 84), air=.7, rh=(.20, -.46, -.20), lh=(.12, -.50, .22), face={'blink_l': 1, 'blink_r': .3}), 'l'),
        (50, dict(chest=(14, 60, 0), head=(4, 66, 0))), (56, dict(chest=(14, 56, 0), head=(4, 58, 0), face={'blink_l': 1, 'blink_r': 1})),
        (72, dict(hip=(-.08, -.60, 0), chest=(12, 70, 0), head=(2, 80, 0)))], end=mix(S, air=.7, hip=(-.08, -.605, 0), pelvis=(18, 12, 0), chest=(12, 72, 0), head=(2, 84, 0), rf=(.18, -.14, 0, 6, 10), lf=(-.38, .16, .03, 30, 84), rh=(.18, -.46, -.20), lh=(.10, -.50, .22), gl='relax', gr='relax', face={'blink_l': 1, 'blink_r': 1}, **IN), marks={'servo': 5, 'servo2': 20, 'knee': 34}, lead=0, low=True)
    A('victory', 150, [
        (12, dict(hip=(0, -.08, 0), chest=(10, 8, 0), rh=(.30, -.06, -.20), lh=(.12, -.24, .30))),
        (24, dict(rh=(.34, .10, .04), rw=(0, 0, 0), re=30, chest=(26, 6, 0), head=(-6, 6, 0), face=LOCK)), (44, dict(rh=(.34, .10, .04), head=(-8, 8, 6))),
        (52, dict(rh=(.42, -.20, -.36), chest=(6, 10, 0)), '!'), (62, dict(blade_r=0, blade_tip_r=0, blade_l=0, blade_tip_l=0), 'l'),
        (84, dict(hip=(0, -.02, 0), pelvis=(10, 0, 0), chest=(6, 0, 0), head=(0, -4, 0), rh=(.08, -.46, -.24), lh=(.06, -.46, .24), re=8, le=8, rf=(.10, -.12, 0, -4, 0), lf=(-.10, .13, 0, 24, 0), face={})), (110, dict(head=(24, -4, 6))), (128, dict(head=(24, -4, 6), face=HOT))],
      end=mix(S, hip=(0, -.02, 0), pelvis=(10, 0, 0), chest=(6, 0, 0), head=(10, -2, 0), rh=(.08, -.47, -.24), lh=(.06, -.47, .24), re=8, le=8, rf=(.10, -.12, 0, -4, 0), lf=(-.10, .13, 0, 24, 0), gl='relax', gr='relax', **IN), marks={'servo': 22, 'whoosh': 50, 'servo2': 60}, lead=0)
    A('entrance', 130, [                                       # drops from the gantry: the landing does the talking
        (0, dict(air=1, hip=(0, .10, 0), pelvis=(8, 4, 0), chest=(6, 10, 0), head=(0, 30, 0), rh=(.04, .30, -.30), lh=(-.02, .30, .32), rf=(.10, -.12, .16, 0, 50), lf=(-.12, .13, .26, 10, 60), face={'blink_l': 1, 'blink_r': 1}, root=(0, 0), **IN)),
        (18, dict(air=1, hip=(0, .04, 0), rf=(.16, -.13, .02, 0, 34), lf=(-.18, .14, .06, 20, 40))),
        (22, dict(air=0, hip=(.02, -.56, 0), pelvis=(20, 26, 0), chest=(14, 60, 0), head=(0, 40, 0), rh=(.24, -.58, -.10), lh=(-.20, -.10, .44), rf=(.26, -.14, 0, 6, 0), lf=(-.30, .18, 0, 40, 40), lk=20, rk=20), 'l'),
        (46, dict(hip=(.02, -.53, 0), chest=(14, 56, 0), head=(0, 34, 0))),
        (56, dict(head=(0, -14, 0), face=FLARE), '!'), (64, dict(face=HOT)),
        (80, dict(hip=(-.02, -.20, 0), chest=(16, 20, 0), pelvis=(24, 12, 0), rh=(.10, -.16, -.46), lh=(-.04, -.18, .48), lk=6, rk=4)),
        (86, dict(blade_l=.215, blade_r=.215, blade_tip_l=.185, blade_tip_r=.185, rh=(.14, -.20, -.48), lh=(.0, -.22, .50)), 'l'), (100, dict(rh=(.26, -.14, -.20), lh=(.02, -.22, .34)))], start=None, marks={'slam': 22, 'optics': 56, 'servo': 84}, lead=0)
    A('select', 60, [
        (8, dict(rh=(.10, -.10, -.44), lh=(-.02, -.12, .46), chest=(16, 14, 0), **IN)), (13, dict(**OUT), 'l'), (16, dict(rh=(.44, .02, .10), lh=(.40, .0, -.10), re=50, le=50, chest=(8, 24, 0), face=FLARE), 'l'), (34, dict(rh=(.42, .02, .08), lh=(.36, .0, -.06), face=HOT))], marks={'servo': 10, 'whoosh': 14}, lead=0)
    crouched(next(c for c in b.clips if c.name == 'low'), b.C, 22, 7, .08)
    return b.clips
