"""TEMPEST performance: circles. Every stop is the start of the next curve; the water arrives a beat behind the hand."""
import math

import numpy as np

from anim.dsl import Book, add, mix
from anim.outlaw import crouched

POINTS = {'palm_l': ('hand_l', 0, .10, .04), 'palm_r': ('hand_r', 0, .10, .04)}

STANCE = dict(                                               # cat stance: weight on the back leg, lead palm offering
    hip=(-.07, -.120, 0), pelvis=(-28, 0, 0), chest=(-22, 2, 0), head=(-2, 2, 0),
    lh=(.36, -.06, .10), rh=(.12, -.24, -.18), le=2, re=10, lw=(-24, -34, 0), rw=(-60, -10, 0),
    lf=(.24, .07, 0, -2, 18), rf=(-.22, -.12, 0, -52, 0), lk=2, rk=8, gl='cup', gr='cup', face={'brow_down': .15, 'press': .2})
SERENE = {'press': .2}
BREATH = {'blow': .5, 'brow_down': .4}
KIAI = {'shout': .7, 'brow_down': .9}
RAPT = {'brow_down': .5, 'squint': .3, 'press': .3}


def clips(rig):
    b = Book(rig, STANCE,
             block=dict(lh=(.30, .08, .04), rh=(.22, -.04, -.06), lw=(10, -40, 0), rw=(10, -40, 0), le=16, re=10, chest=(-16, 4, 0)),
             block_low=dict(lh=(.32, -.32, .06), rh=(.24, -.24, -.06), lw=(60, -30, 0), rw=(40, -30, 0)))
    S, A = b.stance, b.add

    def flow(a, B):                                           # hands trade places on a slow figure of eight
        return {'lh': tuple(np.add(B['lh'], (.020 * math.sin(a), .028 * math.cos(a), .030 * math.sin(a)))), 'rh': tuple(np.add(B['rh'], (.024 * math.sin(a + 2.2), .026 * math.cos(a + 2.2), .024 * math.sin(a + 2.2)))),
                'lw': (B['lw'][0] + 8 * math.sin(a), B['lw'][1] + 6 * math.cos(a), 0), 'rw': (B['rw'][0] + 8 * math.sin(a + 2), B['rw'][1], 0)}
    b.breathe('idle', 120, 1.3, extra=flow)
    b.gait('walk_f', 34, (.70, 0), lift=.045, duty=.57, bob=.010, twist=6, heel=24, toe=-14, arm=.026, cross=.03)
    b.gait('walk_b', 36, (-.62, 0), order=('r', 'l'), lift=.040, duty=.59, bob=.010, twist=-5, arm=.022)
    b.gait('side_l', 30, (0, .62), order=('l', 'r'), lift=.045, duty=.55, bob=.010, twist=0, arm=.02)
    b.gait('side_r', 30, (0, -.62), order=('r', 'l'), lift=.045, duty=.55, bob=.010, twist=0, arm=.02)
    A('dash_f', 22, [
        (3, dict(hip=(-.04, -.22, 0), chest=(-40, 10, 0), rh=(.02, -.20, -.30))),
        (9, dict(root=(.70, 0), hip=(.12, -.20, 0), chest=(-46, 30, 6), pelvis=(-36, 18, 0), lh=(.52, .0, .08), rh=(-.34, -.06, -.34), lw=(-10, -30, 0), rw=(-10, -40, 0), lf=(.44, .07, .05, 0, -10), rf=(-.54, -.10, .02, -20, 58), gl='open', gr='open', face=BREATH), '!'),
        (15, dict(root=(1.24, 0), lf=(.36, .08, 0, -2, 0), rf=(-.38, -.11, .07, -36, 34), hip=(.04, -.18, 0), chest=(-30, 14, 0)))], end=mix(S, root=(1.36, 0)), blend=2, marks={'step': 2, 'water': 4})
    A('dash_b', 24, [                                          # a turning step away, sleeves trailing
        (4, dict(hip=(.02, -.18, 0), chest=(-50, 6, 0))),
        (12, dict(root=(-.66, 0), hip=(-.05, -.08, 0), pelvis=(-150, 0, 0), chest=(-170, -4, 0), head=(-110, 0, 0), lh=(.16, .10, .44), rh=(.10, .06, -.44), lf=(.10, .10, .04, -150, 26), rf=(-.10, -.10, .02, -170, 30), gl='open', gr='open'), ''),
        (19, dict(root=(-1.06, 0), pelvis=(-330, 2, 0), chest=(-316, 4, 0), head=(-352, 2, 0), lf=(.20, .08, .03, -330, 10), rf=(-.22, -.12, 0, -400, 0), hip=(-.06, -.18, 0)))],
      end=mix(S, root=(-1.12, 0), pelvis=(-388, 0, 0), chest=(-382, 2, 0), head=(-362, 2, 0), lf=(.24, .07, 0, -362, 18), rf=(-.22, -.12, 0, -412, 0)), blend=2, marks={'water': 4}, lead=0)
    A('dodge', 28, [
        (4, dict(hip=(-.04, -.24, .04), chest=(-50, 8, 10), root=(.02, .12), lh=(.30, .06, .30)), '!'),
        (12, dict(root=(.06, .52), hip=(.0, -.20, 0), pelvis=(60, 4, 0), chest=(90, 6, 0), head=(20, 4, 0), lh=(.10, .16, .42), rh=(.20, .10, -.36), lf=(.12, .10, .04, 70, 24), rf=(-.16, -.06, 0, 30, 24), gl='open', gr='open')),
        (20, dict(root=(.03, .74), hip=(-.05, -.18, 0), pelvis=(10, 2, 0), chest=(14, 4, 0), lf=(.24, .06, .02, 10, 10), rf=(-.22, -.14, 0, -30, 6)))], end=mix(S, root=(0, .80)), blend=2, marks={'water': 3})

    # --- light chain ------------------------------------------------------------
    A('light_1', 22, [                                         # lead palm: rises from the hip line, wrist breaks at contact
        (3, dict(lh=(.20, -.16, .14), lw=(-30, 20, 0), chest=(-12, 2, 0), hip=(-.08, -.14, 0))),
        (6, dict(lh=(.60, .03, .03), lw=(-6, -62, 0), le=6, chest=(-52, 8, 0), pelvis=(-40, 4, 0), hip=(.05, -.13, 0), lf=(.34, .07, 0, -2, 0), root=(.08, 0), gl='open', face=BREATH), '!'),
        (10, dict(lh=(.58, .05, .05), lw=(-10, -58, 0), root=(.10, 0))), (16, dict(lh=(.42, -.02, .12), lw=(-24, -36, 0), chest=(-28, 3, 0)))], end=mix(S, root=(.10, 0)), marks={'water': 4}, blend=2)
    A('light_2', 28, [                                         # rear hand whips a flat ribbon across
        (4, dict(rh=(-.02, .0, -.42), rw=(60, 30, 0), re=40, chest=(-56, 4, 0), pelvis=(-42, 2, 0), lh=(.30, -.10, .22))),
        (8, dict(rh=(.44, .05, -.22), rw=(80, 20, 0), re=50, chest=(-4, 6, 0), pelvis=(-6, 4, 0), hip=(.06, -.13, 0), root=(.08, 0), rf=(-.26, -.12, 0, -20, 36), gr='blade'), ''),
        (10, dict(rh=(.50, .06, .16), rw=(90, -30, 0), re=46, chest=(36, 6, 4), pelvis=(22, 4, 0), root=(.14, 0), rf=(-.28, -.11, 0, 0, 46), face=KIAI), 'l'),
        (15, dict(rh=(.24, .04, .40), chest=(56, 6, 6), pelvis=(32, 4, 0)), '!'), (22, dict(rh=(.18, -.14, .06), re=20, rw=(-10, -10, 0), chest=(4, 3, 0), pelvis=(-10, 0, 0), rf=(-.24, -.12, .015, -36, 14)))], start=mix(S, lh=(.42, -.02, .12), chest=(-34, 3, 0)), end=mix(S, root=(.16, 0)), marks={'water': 6, 'whoosh': 7}, blend=3)
    A('light_3', 48, [                                         # water whip: full turn, arm unrolls shoulder-elbow-wrist
        (6, dict(rh=(.10, .20, .34), chest=(60, 2, 0), pelvis=(46, 0, 0), hip=(-.02, -.18, 0), lh=(.06, -.10, .30), lf=(.24, .08, 0, 20, 10), face=RAPT)),
        (13, dict(pelvis=(200, 2, 0), chest=(190, 2, 0), head=(120, 0, 0), rh=(.30, .34, -.20), lh=(.20, -.10, .30), lf=(.10, .10, 0, 190, 24), rf=(-.10, -.06, .04, 210, 20), hip=(-.02, -.12, 0), gr='open'), ''),
        (18, dict(pelvis=(320, 4, 0), chest=(300, 0, 0), head=(350, 2, 0), rh=(-.10, .44, -.30), rw=(20, 40, 0), hip=(.04, -.12, 0), root=(.16, 0), lf=(.36, .08, 0, 352, 0), rf=(-.24, -.10, .02, 320, 30)), ''),
        (22, dict(pelvis=(376, 10, 0), chest=(392, 22, 0), rh=(.54, .10, .0), rw=(70, -40, 0), re=10, hip=(.14, -.20, 0), root=(.24, 0), rf=(-.34, -.10, 0, 350, 48), lh=(-.10, -.20, .36), face=KIAI), 'l'),
        (26, dict(rh=(.50, -.22, .12), chest=(404, 30, 0)), '!'), (36, dict(rh=(.44, -.20, .10), hip=(.10, -.18, 0))),
        (43, dict(rh=(.22, -.20, -.10), rw=(-20, -10, 0), chest=(350, 6, 0), pelvis=(346, 2, 0), hip=(-.02, -.14, 0), rf=(-.26, -.12, .02, 316, 16)))],
      start=mix(S, rh=(.20, .02, .26), chest=(30, 4, 0), pelvis=(14, 2, 0)), end=mix(S, root=(.26, 0), pelvis=(332, 0, 0), chest=(338, 2, 0), head=(358, 2, 0), lf=(.24, .07, 0, 358, 18), rf=(-.22, -.12, 0, 308, 0)), marks={'water': 8, 'whoosh': 19}, blend=4, lead=0)
    A('low', 26, [                                             # ankle hook with the lead foot
        (4, dict(hip=(-.10, -.40, 0), chest=(-10, 14, -8), lf=(.20, .16, .04, 20, 10))),
        (9, dict(lf=(.66, -.06, .03, -50, -10), hip=(-.04, -.40, 0), chest=(-34, 4, -12), pelvis=(-50, 0, 0), lh=(.10, .0, .34), rh=(.06, -.10, -.34), root=(.06, 0), face=BREATH), '!'),
        (12, dict(lf=(.54, -.16, .05, -70, -10))), (19, dict(lf=(.30, .08, .02, -10, 10)))], start=None, end=None, marks={'water': 6}, blend=2)

    # --- heavies ---------------------------------------------------------------
    A('heavy', 50, [                                           # rolling wave: gathers low, both palms push the tide
        (7, dict(lh=(.10, -.36, .16), rh=(.04, -.36, -.18), lw=(-70, 10, 0), rw=(-70, 10, 0), chest=(-20, 26, 0), pelvis=(-28, 12, 0), hip=(-.14, -.30, 0), lk=8, rk=14, face=RAPT)),
        (13, dict(lh=(-.02, -.06, .22), rh=(-.06, -.06, -.24), lw=(0, -20, 0), rw=(0, -20, 0), chest=(-20, -8, 0), pelvis=(-26, -2, 0), hip=(-.16, -.20, 0), lf=(.30, .08, .06, 0, -8))),
        (17, dict(lh=(.54, .0, .10), rh=(.52, .0, -.11), lw=(20, -70, 0), rw=(20, -70, 0), le=14, re=14, chest=(-10, 18, 0), pelvis=(-14, 12, 0), hip=(.14, -.22, 0), root=(.28, 0), lf=(.48, .09, 0, 2, 0), rf=(-.40, -.12, 0, -26, 44), gl='open', gr='open', face=KIAI), 'l'),
        (22, dict(lh=(.56, .02, .13), rh=(.54, .02, -.14), root=(.32, 0))), (32, dict(hip=(.12, -.21, 0), face=BREATH)),
        (42, dict(lh=(.38, -.06, .12), rh=(.20, -.18, -.16), lw=(-10, -40, 0), rw=(-40, -20, 0), chest=(-20, 6, 0), pelvis=(-24, 4, 0), hip=(-.02, -.15, 0), rf=(-.28, -.12, .02, -44, 14)))], end=mix(S, root=(.36, 0)), marks={'water': 5, 'step': 16, 'whoosh': 15}, blend=3)
    A('launcher', 48, [                                        # rising crescent: the leg draws the geyser out of the floor
        (6, dict(hip=(-.02, -.32, 0), chest=(-50, 16, 0), pelvis=(-44, 8, 0), lh=(.20, -.30, .16), rh=(.06, -.34, -.22), lk=10, rk=12, face=RAPT)),
        (12, dict(hip=(.06, -.18, 0), pelvis=(10, -6, 0), chest=(-10, 0, 0), lf=(.28, .06, 0, 20, 0), rf=(.10, -.14, .20, 0, 40), root=(.10, 0))),
        (16, dict(hip=(.10, -.02, 0), pelvis=(40, -26, 6), chest=(10, -26, 8), head=(0, -4, 0), rf=(.72, -.04, 1.06, 10, -10), lf=(.28, .06, 0, 40, 22), lh=(.10, -.10, .40), rh=(-.20, -.06, -.36), root=(.18, 0), gl='open', gr='open', face=KIAI), 'l'),
        (19, dict(rf=(.46, .16, 1.50, 20, 10), pelvis=(56, -34, 8), chest=(22, -34, 10), hip=(.10, .03, 0), lf=(.28, .06, .01, 50, 40)), 'l'),
        (25, dict(rf=(.20, .10, .90, 30, 30), hip=(.08, .0, 0), chest=(20, -14, 6))),
        (33, dict(rf=(.14, -.14, .04, -10, 20), hip=(.04, -.14, 0), pelvis=(10, 2, 0), chest=(0, 6, 0), lf=(.24, .08, 0, 10, 6))),
        (41, dict(rf=(-.18, -.12, 0, -46, 6), hip=(-.04, -.14, 0), pelvis=(-20, 0, 0)))], end=mix(S, root=(.20, 0)), marks={'water': 8, 'whoosh': 13, 'burst': 15}, blend=3, lead=.5)
    A('sweep', 50, [                                           # whirlpool: floor-level spin, both arms ring the water
        (6, dict(hip=(-.04, -.42, 0), chest=(-60, 24, 0), pelvis=(-50, 12, 0), lh=(.10, -.30, .30), rh=(-.10, -.26, -.30), lk=16, rk=18, face=RAPT)),
        (13, dict(hip=(.0, -.56, 0), pelvis=(80, 14, 0), chest=(60, 22, 0), head=(20, 8, 0), lf=(.08, .08, 0, 60, 30), rf=(.20, -.60, .05, 40, 0), lh=(.10, -.20, .44), rh=(.10, -.20, -.44), gl='open', gr='open'), ''),
        (17, dict(pelvis=(170, 14, 0), chest=(150, 22, 0), rf=(.84, .02, .05, 130, 0), lf=(.04, .04, 0, 150, 34), root=(.10, 0), face=KIAI), 'l'),
        (21, dict(pelvis=(262, 12, 0), chest=(240, 18, 0), rf=(.10, .60, .06, 230, 10), lf=(.04, .0, 0, 240, 34)), 'l'),
        (30, dict(hip=(-.02, -.34, 0), pelvis=(330, 6, 0), chest=(324, 10, 0), head=(350, 4, 0), rf=(-.24, -.08, .04, 310, 16), lf=(.20, .06, 0, 350, 10), lh=(.34, -.10, .24), rh=(.0, -.16, -.32)))],
      end=mix(S, root=(.14, 0), pelvis=(332, 0, 0), chest=(338, 2, 0), head=(358, 2, 0), lf=(.24, .07, 0, 358, 18), rf=(-.22, -.12, 0, 308, 0)), marks={'water': 5, 'whoosh': 14}, blend=3, lead=0, low=True)
    A('vortex', 72, [                                          # vortex throw: catches the arm, spins the opponent round her own axis
        (8, dict(lh=(.58, .02, .04), lw=(40, -20, 0), rh=(.48, -.14, -.08), rw=(-40, -20, 0), chest=(-30, 12, 0), hip=(.08, -.16, 0), lf=(.40, .08, 0, 0, 0), root=(.10, 0), gl='claw', gr='claw', face=BREATH), '!'),
        (18, dict(lh=(.30, .06, .30), rh=(.34, -.12, .14), chest=(40, 8, 6), pelvis=(36, 6, 0), hip=(-.02, -.24, 0), lf=(.20, .10, 0, 60, 0), rf=(-.16, -.14, 0, 10, 20))),
        (30, dict(lh=(.34, .18, .20), rh=(.36, .04, -.10), chest=(200, 0, 0), pelvis=(190, 0, 0), head=(180, 0, 0), lf=(.12, .10, 0, 200, 16), rf=(-.12, -.10, .02, 190, 16), hip=(.0, -.12, 0)), ''),
        (40, dict(lh=(.52, .10, .16), rh=(.50, .06, -.14), lw=(20, -66, 0), rw=(20, -66, 0), chest=(346, 16, 0), pelvis=(344, 10, 0), head=(360, 2, 0), lf=(.40, .08, 0, 360, 0), rf=(-.36, -.12, 0, 330, 44), hip=(.12, -.20, 0), root=(.20, 0), gl='open', gr='open', face=KIAI), 'l'),
        (54, dict(hip=(.10, -.19, 0)))], end=mix(S, root=(.26, 0), pelvis=(332, 0, 0), chest=(338, 2, 0), head=(358, 2, 0), lf=(.24, .07, 0, 358, 18), rf=(-.22, -.12, 0, 308, 0)), marks={'grab': 8, 'water': 12, 'slam': 40}, blend=3, lead=0)

    # --- air ---------------------------------------------------------------------
    b.jumps(rise=dict(lh=(.20, .20, .34), rh=(.0, .06, -.38), gl='open', gr='open', lf=(.16, .08, .34, 0, 50), rf=(-.22, -.10, .10, -20, 66)), fall=dict(lh=(.18, .34, .38), rh=(.06, .32, -.40), gl='open', gr='open'))
    R = b.rise
    A('air_light', 24, [(3, dict(rh=(-.04, .26, -.32), chest=(-40, -6, 0))), (7, dict(rh=(.54, -.10, -.04), rw=(60, -30, 0), chest=(16, 24, 0), pelvis=(0, 12, 0), face=BREATH), 'l'), (11, dict(rh=(.34, -.30, .24), chest=(30, 28, 0)), '!'), (18, dict(rh=(.10, .0, -.30), chest=(-10, 10, 0)))], start=R, end=b.fallp, marks={'water': 4}, blend=2, lead=0)
    A('air_heavy', 42, [                                       # axe kick that carries a falling sheet
        (8, dict(lf=(.46, .06, 1.40, 0, 10), pelvis=(-20, -30, 0), chest=(-14, -30, 0), head=(0, 10, 0), rf=(-.14, -.10, .16, -20, 50), lh=(-.10, .10, .44), rh=(-.10, .10, -.44), face=RAPT)),
        (13, dict(lf=(.70, .05, .14, 0, 24), pelvis=(-16, 14, 0), chest=(-10, 20, 0), rf=(-.34, -.10, .40, -20, 70), lh=(-.24, .20, .36), rh=(-.24, .20, -.36), face=KIAI), 'l'),
        (28, dict(lf=(.66, .05, .08, 0, 26)))], start=R, end=b.fallp, marks={'water': 8, 'whoosh': 11}, blend=3, lead=0)
    A('air_special', 50, [                                     # droplet dive: curls into a bead, bursts on landing
        (7, dict(hip=(0, .10, 0), pelvis=(0, 60, 0), chest=(0, 100, 0), head=(0, 120, 0), lf=(.06, .07, .62, 0, 60), rf=(.02, -.07, .66, 0, 60), lh=(.16, -.30, .10), rh=(.16, -.30, -.10), gl='fist', gr='fist')),
        (14, dict(pelvis=(0, 300, 0), chest=(0, 338, 0), head=(0, 350, 0))), (20, dict(pelvis=(0, 384, 0), chest=(0, 410, 0), head=(0, 390, 0), hip=(0, .0, 0), lf=(.16, .10, .06, 0, 40), rf=(-.14, -.10, .10, 0, 50), lh=(.30, -.34, .16), rh=(.28, -.34, -.18), gl='open', gr='open', face=KIAI)),
        (38, dict(lf=(.16, .10, .05, 0, 38)))], start=R, end=mix(b.fallp, pelvis=(b.fallp['pelvis'][0], 362, 0), chest=(b.fallp['chest'][0], 372, 0), head=(0, 376, 0)), marks={'water': 5}, blend=3, lead=0)

    # --- specials --------------------------------------------------------------------
    A('special', 54, [                                         # lance: draws a line of water between the palms and lets it go
        (8, dict(rh=(-.10, -.02, -.34), rw=(30, -30, 0), lh=(.40, .0, .06), lw=(20, -50, 0), chest=(-64, 0, 0), pelvis=(-50, 0, 0), hip=(-.14, -.20, 0), gl='open', gr='open', face=RAPT)),
        (15, dict(rh=(-.18, .02, -.34), chest=(-70, -2, 0), hip=(-.15, -.21, 0))),
        (19, dict(rh=(.60, .02, .0), rw=(60, -60, 0), lh=(.06, -.12, .36), chest=(24, 14, 0), pelvis=(10, 8, 0), hip=(.12, -.20, 0), root=(.14, 0), lf=(.42, .08, 0, 0, 0), rf=(-.34, -.12, 0, -16, 44), face=KIAI), 'l'),
        (32, dict(rh=(.59, .03, .02), hip=(.10, -.19, 0))), (45, dict(rh=(.26, -.16, -.12), rw=(-30, -20, 0), chest=(-12, 4, 0), pelvis=(-18, 2, 0), hip=(-.03, -.14, 0), rf=(-.24, -.12, .02, -44, 12)))], end=mix(S, root=(.18, 0)), marks={'water': 4, 'cast': 19}, blend=3)
    A('phase', 46, [                                           # falls apart into water, slides, reforms open and off balance
        (5, dict(hip=(-.02, -.34, 0), chest=(-30, 30, 10), pelvis=(-30, 14, 4), lh=(.10, -.30, .30), rh=(.0, -.32, -.30), head=(0, 20, 8), face={'blink_l': 1, 'blink_r': 1})),
        (12, dict(root=(.60, 0), hip=(.0, -.50, 0), chest=(-40, 40, 0), pelvis=(-40, 20, 0))), (22, dict(root=(1.50, 0), hip=(.0, -.46, 0), chest=(-30, 34, 0))),
        (30, dict(root=(1.62, 0), hip=(-.02, -.06, 0), chest=(-20, -12, 0), pelvis=(-26, -6, 0), head=(0, -12, 0), lh=(.10, .20, .42), rh=(-.02, .14, -.44), lf=(.18, .10, .0, 0, 24), rf=(-.18, -.14, 0, -40, 20), gl='open', gr='open', face=BREATH)),
        (38, dict(hip=(-.05, -.16, 0), chest=(-22, 4, 0), pelvis=(-28, 0, 0)))], end=mix(S, root=(1.64, 0)), marks={'water': 3, 'reform': 26}, blend=2, lead=0)
    pool = mix(S, hip=(-.08, -.17, 0), chest=(-10, 0, 0), pelvis=(-18, 0, 0), lh=(.34, .02, .14), rh=(.32, -.10, -.12), lw=(20, -56, 0), rw=(-70, -30, 0), gl='open', gr='open', face=dict(SERENE, blink_l=.7, blink_r=.7))
    A('counter', 50, [(6, dict(lh=(.26, .20, .30), rh=(.20, -.30, -.20))), (12, {k: v for k, v in pool.items() if k != 'root'}), (36, dict(hip=(-.09, -.18, 0)))], marks={'water': 3}, blend=2)
    A('counter_hit', 50, [                                     # takes the force round and gives it back
        (6, dict(lh=(.20, .16, .30), rh=(.30, .04, .20), chest=(40, 4, 0), pelvis=(30, 2, 0), hip=(-.12, -.22, 0), face=RAPT)),
        (10, dict(lh=(.24, .14, .26), rh=(.32, .03, .16), chest=(32, 6, 0), pelvis=(22, 3, 0), hip=(-.07, -.23, 0))),            # gathers, then lets go
        (13, dict(lh=(.56, .04, .06), rh=(.54, -.08, -.06), lw=(0, -70, 0), rw=(-20, -70, 0), chest=(-24, 16, 0), pelvis=(-20, 10, 0), hip=(.14, -.22, 0), root=(.20, 0), lf=(.44, .08, 0, 0, 0), rf=(-.38, -.12, 0, -24, 46), face=KIAI), 'l'),
        (26, dict(hip=(.12, -.21, 0))), (40, dict(lh=(.38, -.05, .10), rh=(.16, -.20, -.16), chest=(-22, 4, 0), hip=(-.04, -.14, 0), rf=(-.24, -.12, .02, -46, 10)))], start=pool, end=mix(S, root=(.24, 0)), marks={'water': 2, 'whoosh': 11}, blend=2)
    A('parry', 24, [(3, dict(lh=(.46, .10, -.08), lw=(50, -10, 0), chest=(-44, 0, 0), hip=(-.03, -.13, 0), gl='open', face=RAPT), '!'), (10, dict(lh=(.34, .02, .30), lw=(-30, -20, 0), chest=(-6, 2, 0)))], marks={'water': 1}, blend=2)
    A('throw', 72, [                                           # redirects over the hip
        (6, dict(lh=(.56, .06, .10), rh=(.52, -.04, -.10), lw=(60, 10, 0), rw=(-30, 10, 0), chest=(-16, 14, 0), hip=(.08, -.16, 0), root=(.10, 0), lf=(.38, .10, 0, 0, 0), gl='claw', gr='claw'), '!'),
        (18, dict(lh=(.24, .14, .30), rh=(.36, .02, .10), chest=(60, -4, 6), pelvis=(56, 2, 0), hip=(.0, -.26, 0), lf=(.20, .14, 0, 70, 0), rf=(.10, -.20, .02, 50, 10))),
        (30, dict(lh=(.02, -.06, .46), rh=(.10, .10, .28), chest=(150, 30, 10), pelvis=(130, 24, 0), head=(140, 20, 0), hip=(-.04, -.14, 0), lf=(.14, .12, 0, 130, 0), rf=(-.10, -.12, 0, 120, 20)), ''),
        (38, dict(lh=(-.20, -.38, .40), rh=(-.16, -.30, .20), chest=(176, 52, 6), pelvis=(150, 30, 0), hip=(-.04, -.24, 0), face=KIAI), 'l'),
        (54, dict(chest=(220, 10, 0), pelvis=(210, 4, 0), head=(260, 4, 0), hip=(-.04, -.12, 0), lh=(.10, -.10, .36), rh=(.04, -.20, -.26), lf=(.14, .12, .02, 230, 6), rf=(-.14, -.12, 0, 200, 6), gl='open', gr='open'))],
      end=mix(S, root=(.20, 0), pelvis=(332, 0, 0), chest=(338, 2, 0), head=(358, 2, 0), lf=(.24, .07, 0, 358, 18), rf=(-.22, -.12, 0, 308, 0)), marks={'grab': 6, 'water': 16, 'slam': 39}, blend=3, lead=0)

    # --- super: Undertow -------------------------------------------------------------------
    A('super_start', 42, [
        (10, dict(lh=(.16, -.42, .26), rh=(.10, -.42, -.28), lw=(60, -20, 0), rw=(60, -20, 0), chest=(-10, 16, 0), pelvis=(-16, 8, 0), hip=(-.06, -.30, 0), head=(0, 16, 0), gl='open', gr='open', face={'blink_l': 1, 'blink_r': 1})),
        (21, dict(lh=(.14, .44, .28), rh=(.08, .44, -.30), lw=(-20, -40, 0), rw=(-20, -40, 0), chest=(-10, -18, 0), hip=(-.04, -.02, 0), pelvis=(-16, -6, 0), head=(0, -16, 0), lf=(.20, .08, 0, 0, 26), rf=(-.18, -.12, 0, -40, 26), face=RAPT)),
        (28, dict(lh=(.10, .06, .34), rh=(-.10, .0, -.36), hip=(-.12, -.22, 0), chest=(-40, 4, 0))),
        (33, dict(lh=(.60, .02, .08), rh=(.40, -.10, -.10), lw=(20, -66, 0), rw=(-10, -60, 0), chest=(-34, 16, 0), pelvis=(-26, 10, 0), hip=(.16, -.22, 0), root=(.50, 0), lf=(.48, .08, 0, 0, 0), rf=(-.42, -.12, 0, -24, 48), face=KIAI), 'l'), (38, dict(root=(.56, 0)))], end=None, marks={'water': 5, 'whoosh': 31}, blend=3)
    A('super', 150, [
        (12, dict(lh=(.30, -.40, .24), rh=(.26, -.40, -.26), lw=(-70, 0, 0), rw=(-70, 0, 0), chest=(-10, 30, 0), pelvis=(-14, 14, 0), hip=(-.02, -.34, 0), face=RAPT)),
        (28, dict(lh=(.28, .50, .22), rh=(.24, .50, -.24), lw=(-80, -10, 0), rw=(-80, -10, 0), chest=(-8, -20, 0), pelvis=(-12, -8, 0), hip=(.0, .0, 0), head=(0, -30, 0), lf=(.18, .10, 0, 0, 30), rf=(-.16, -.12, 0, -36, 30))),
        (44, dict(lh=(.10, .42, .40), rh=(.30, .52, -.10), chest=(30, -16, 0), pelvis=(16, -6, 0))), (58, dict(lh=(.30, .54, .10), rh=(.06, .42, -.42), chest=(-40, -16, 0), pelvis=(-30, -6, 0))),
        (72, dict(lh=(.20, .50, .30), rh=(.18, .50, -.32), chest=(-6, -20, 0), pelvis=(-12, -8, 0), face=RAPT)),
        (86, dict(lh=(.22, .30, .10), rh=(.20, .30, -.10), lw=(0, 20, 0), rw=(0, 20, 0), gl='fist', gr='fist', chest=(-6, 6, 0), hip=(-.04, -.14, 0), face={'brow_down': 1, 'grit': .5})),
        (94, dict(lh=(.18, .26, .56), rh=(.14, .26, -.58), lw=(40, -60, 0), rw=(40, -60, 0), gl='open', gr='open', chest=(-6, -14, 0), hip=(-.02, -.10, 0), face=KIAI), 'l'),
        (112, dict(lh=(.24, .10, .50), rh=(.20, .10, -.52), chest=(-8, -6, 0), head=(0, -10, 0))),
        (130, dict(lh=(.38, -.30, .14), rh=(.18, -.34, -.20), lw=(60, -10, 0), rw=(60, -10, 0), chest=(-20, 10, 0), pelvis=(-26, 2, 0), head=(-2, 6, 0), hip=(-.06, -.18, 0), lf=(.24, .07, 0, -2, 12), rf=(-.22, -.12, 0, -52, 0), face=BREATH))], start=None, end=mix(S, root=(.04, 0)), marks={'water': 6, 'burst': 93}, blend=4, lead=0)
    b.clips[-1].tracks['root'].insert(0, (0.0, np.array([0., 0.]), ''))

    b.reactions(w=1.15)
    F, H = b.flat, -rig.hip
    A('wakeup', 42, [                                          # spirals up: hip, hand, turn
        (8, dict(chest=(50, -40, 0), pelvis=(46, -60, 0), head=(20, -6, 0), hip=(-.24, H + .20, 0), lh=(-.16, -.30, .40), rh=(.30, .10, -.10), lf=(.30, .20, 0, 60, 0), rf=(.36, -.10, .06, 20, 10))),
        (18, dict(chest=(150, 16, 0), pelvis=(140, 6, 0), head=(130, 10, 0), hip=(-.06, -.50, 0), lh=(.20, -.30, .34), rh=(.20, -.10, -.36), lf=(.18, .14, 0, 150, 30), rf=(-.16, -.14, 0, 130, 20), lk=14, rk=14, gl='open', gr='open')),
        (28, dict(chest=(280, 4, 0), pelvis=(276, 2, 0), head=(300, 2, 0), hip=(-.04, -.22, 0), air=0, lh=(.30, .10, .30), rh=(.10, .06, -.36), lf=(.20, .10, .02, 300, 20), rf=(-.20, -.12, 0, 260, 10)))],
      start=F, end=mix(S, pelvis=(332, 0, 0), chest=(338, 2, 0), head=(358, 2, 0), lf=(.24, .07, 0, 358, 18), rf=(-.22, -.12, 0, 308, 0)), lead=0, blend=4, marks={'water': 10}, low=True)
    A('defeat', 100, [
        (8, dict(head=(-20, -30, 12), chest=(-30, -16, 6), hip=(-.12, -.12, 0), lh=(.10, -.10, .34), rh=(.0, -.20, -.32), face={'jaw': .4, 'wide': .6, 'brow_worry': 1}), '!'),
        (24, dict(hip=(-.04, -.30, .02), chest=(0, 20, 8), pelvis=(-10, 8, 0), head=(6, 26, 10), lh=(.16, -.40, .20), rh=(.06, -.42, -.22), face={'brow_worry': 1, 'squint': .6, 'jaw': .3})),
        (40, dict(hip=(-.10, -.60, .02), pelvis=(10, 2, 6), chest=(16, 26, 14), head=(20, 34, 16), lf=(.10, .14, .02, 20, 80), rf=(-.18, -.16, .03, 10, 84), air=.8, lh=(.14, -.44, .26), rh=(.10, -.40, -.20), lk=10, rk=10)),
        (62, dict(hip=(-.10, H + .26, .10), pelvis=(20, 4, 24), chest=(30, 34, 40), head=(36, 40, 44), lh=(.10, -.36, .40), air=1, lf=(.02, .0, .0, 40, 80), rf=(-.34, -.20, .02, 30, 84))),
        (78, dict(hip=(-.10, H + .16, .14), pelvis=(20, 0, 66), chest=(26, 20, 82), head=(30, 24, 90), lh=(.24, -.06, .34), rh=(.26, -.22, -.02), lf=(.26, -.06, .0, 30, 60), rf=(.16, -.10, .10, 30, 60), face={'blink_l': 1, 'blink_r': 1, 'brow_worry': .6})),],
      end=mix(S, air=1, hip=(-.10, H + .145, .15), pelvis=(20, -2, 76), chest=(24, 14, 88), head=(28, 20, 94), lh=(.28, -.02, .34), rh=(.28, -.20, -.02), lf=(.34, -.06, .0, 30, 60), rf=(.24, -.10, .11, 30, 60), gl='relax', gr='relax', face={'blink_l': 1, 'blink_r': 1}), marks={'knee': 40, 'slam': 74}, lead=0, low=True)
    A('victory', 160, [
        (16, dict(lh=(.40, -.10, .26), rh=(.30, -.10, -.28), lw=(-70, -10, 0), rw=(-70, -10, 0), hip=(-.03, -.06, 0), chest=(-10, 2, 0), pelvis=(-16, 0, 0), gl='open', gr='open', face=SERENE)),
        (40, dict(lh=(.16, .46, .20), rh=(.12, .46, -.22), lw=(-20, -30, 0), rw=(-20, -30, 0), chest=(-8, -14, 0), head=(0, -20, 0), hip=(-.01, .0, 0), lf=(.16, .08, 0, 0, 24), rf=(-.12, -.11, 0, -30, 24), face=dict(SERENE, blink_l=1, blink_r=1))),
        (70, dict(lh=(.30, .10, .10), rh=(.28, .08, -.10), lw=(60, 0, 0), rw=(60, 0, 0), chest=(-6, 0, 0), head=(0, 4, 0), hip=(-.01, -.03, 0), lf=(.12, .09, 0, 0, 0), rf=(-.10, -.11, 0, -28, 0))),
        (96, dict(lh=(.20, -.24, .05), rh=(.19, -.24, -.05), lw=(10, 0, 0), rw=(10, 0, 0), le=20, re=20, chest=(-4, 4, 0), head=(0, 12, 0))),
        (112, dict(chest=(-4, 26, 0), pelvis=(-10, 10, 0), head=(0, 30, 0), face=dict(SERENE, blink_l=1, blink_r=1))), (132, dict(chest=(-4, 0, 0), pelvis=(-10, 0, 0), head=(0, -2, 0), face={'smile': .7}))],
      end=mix(S, hip=(0, -.02, 0), pelvis=(-10, 0, 0), chest=(-4, 0, 0), head=(4, -2, -4), lh=(.20, -.26, .06), rh=(.19, -.26, -.06), lw=(10, 0, 0), rw=(10, 0, 0), le=20, re=20, lf=(.10, .09, 0, 4, 0), rf=(-.10, -.11, 0, -28, 0), face={'smile': .7}), marks={'water': 10}, lead=0)
    A('entrance', 130, [                                       # steps through a turning ring of water, drawing it into her hands
        (0, dict(root=(-.90, 0), hip=(-.02, -.04, 0), pelvis=(-14, 0, 0), chest=(-10, 0, 0), head=(0, 6, 0), lh=(.10, -.44, .24), rh=(.06, -.44, -.24), lw=(60, 0, 0), rw=(60, 0, 0), lf=(.12, .08, 0, 0, 0), rf=(-.12, -.10, 0, -24, 0), gl='relax', gr='relax', face=dict(SERENE, blink_l=1, blink_r=1))),
        (16, dict(root=(-.62, 0), lf=(-.16, .08, 0, 0, 20), rf=(.22, -.06, .05, -4, -10), lh=(.20, -.30, .30))), (24, dict(root=(-.46, 0), rf=(.26, -.06, 0, -4, 0), lf=(-.32, .08, .02, 0, 40), face=RAPT)),
        (40, dict(root=(-.10, 0), rf=(-.12, -.08, 0, -20, 20), lf=(.30, .06, .04, 0, -10), lh=(.34, .24, .30), rh=(.0, .10, -.40), chest=(-30, -6, 0), gl='open', gr='open')),
        (48, dict(root=(.0, 0), lf=(.24, .07, 0, -2, 0), rf=(-.26, -.12, 0, -40, 14))),
        (64, dict(lh=(.30, .30, -.10), rh=(.24, -.30, .10), chest=(-6, 4, 0), hip=(-.04, -.10, 0))), (80, dict(lh=(.44, -.10, .24), rh=(.02, .06, -.40), chest=(-50, 2, 0), hip=(-.08, -.16, 0), rf=(-.22, -.12, 0, -52, 0))),
        (96, dict(lh=(.36, .04, .06), rh=(.14, -.20, -.18), chest=(-24, 2, 0), face={'smile': .35, 'brow_down': .2}))], start=None, marks={'water': 8, 'water2': 60}, lead=0)
    A('select', 60, [
        (10, dict(lh=(.12, .20, .36), rh=(.10, -.36, -.16), chest=(10, -2, 0), gl='open', gr='open')), (22, dict(lh=(.44, -.02, .06), rh=(-.02, .14, -.36), lw=(10, -56, 0), rw=(10, -40, 0), chest=(-46, 4, 0), hip=(-.10, -.18, 0), face=RAPT)), (42, dict(lh=(.40, -.04, .08), rh=(.04, -.08, -.28)))], marks={'water': 6}, lead=0)
    crouched(next(c for c in b.clips if c.name == 'low'), b.C, 26, 9, .06)
    return b.clips
