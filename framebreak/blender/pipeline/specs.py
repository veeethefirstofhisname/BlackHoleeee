"""Body and face specifications for the four fighters (original designs)."""
from paths import MH
SYS = MH / 'makehuman_system_assets_cc0'
S1, S2 = MH / 'skins01_cc0' / 'skins', MH / 'skins02_cc0' / 'skins'
BROW = MH / 'eyebrows01_cc0' / 'eyebrows'

SPECS = {
    'ronin': dict(
        gender=1, age=.66, muscle=.80, weight=.42, race={'african': 1.0}, stature=1.84, sole=.016, proportions=.72, height=.62,
        skin=S2 / 'mindfront_skin_male_african_middleage' / 'skin_male_african_middleage.png',
        skin_nrm=S2 / 'mindfront_skin_male_african_middleage' / 'skin_male_african_middleage_NRM.png',
        eye='brown',
        targets={'cheek/$-cheek-bones-incr': .75, 'cheek/$-cheek-volume-decr': .55, 'chin/chin-width-incr': .35, 'chin/chin-prominent-incr': .4,
                 'chin/chin-bones-incr': .5, 'eyebrows/eyebrows-trans-forward': .45, 'eyebrows/eyebrows-trans-down': .3,
                 'nose/nose-hump-incr': .35, 'nose/nose-scale-vert-incr': .25, 'nose/nose-width3-decr': .25,
                 'eyes/$-eye-bag-incr': .5, 'head/head-fat-decr': .45, 'head/head-rectangular': .3,
                 'mouth/mouth-scale-vert-decr': .25, 'mouth/mouth-angles-down': .25, 'torso/torso-vshape-incr': .35, 'neck/neck-scale-horiz-incr': .2,
                 'arms/measure-upperarm-length-incr': .55, 'arms/measure-lowerarm-length-incr': .3},
    ),
    'outlaw': dict(
        gender=1, age=.5, muscle=1.0, weight=.68, race={'caucasian': .8, 'african': .2}, stature=1.90, sole=.034, proportions=.6, height=.6,
        skin=S2 / 'mindfront_aksel_skin' / 'Aksel_Skin_diffuse.png', skin_nrm=S2 / 'mindfront_aksel_skin' / 'Aksel_Skin_NRM.png',
        eye='lightblue',
        targets={'chin/chin-width-incr': .85, 'chin/chin-bones-incr': .7, 'chin/chin-height-incr': .3, 'chin/chin-cleft-incr': .4, 'head/head-square': .55,
                 'eyebrows/eyebrows-trans-forward': .7, 'eyebrows/eyebrows-trans-down': .5, 'nose/nose-width1-incr': .5, 'nose/nose-width2-incr': .45,
                 'nose/nose-hump-incr': .55, 'nose/nose-trans-in': .22, 'nose/nose-compression-compress': .2, 'cheek/$-cheek-bones-incr': .4,
                 'torso/measure-shoulder-dist-incr': .45, 'neck/neck-scale-horiz-incr': .8, 'neck/neck-scale-depth-incr': .5, 'torso/torso-vshape-incr': .55,
                 'torso/torso-muscle-pectoral-incr': .5, 'torso/torso-muscle-dorsi-incr': .5, 'arms/$-upperarm-shoulder-muscle-incr': .6,
                 'arms/$-upperarm-muscle-incr': .4, 'arms/$-lowerarm-muscle-incr': .5, 'head/head-scale-horiz-decr': .1,
                 'arms/measure-upperarm-length-incr': .5, 'arms/measure-lowerarm-length-incr': .35},
    ),
    'hunter': dict(
        gender=.72, age=.45, muscle=.76, weight=.34, race={'caucasian': .5, 'asian': .5}, stature=1.83, sole=.013, proportions=.9, height=.6, cup=.2,
        skin=SYS / 'skins/young_asian_male/young_lightskinned_male_diffuse3.png', eye='ice',
        targets={'cheek/$-cheek-bones-incr': .6, 'head/head-fat-decr': .4, 'chin/chin-width-decr': .15, 'torso/torso-vshape-incr': .3},
    ),
    'tempest': dict(
        gender=0, age=.48, muscle=.66, weight=.44, race={'asian': .45, 'caucasian': .25, 'african': .3}, stature=1.74, sole=.011, proportions=.9, height=.6, cup=.38, firmness=.7,
        skin=S1 / 'callharvey3d_midtoned_female' / 'harvey_midtoned_female_diffuse.png', eye='bluegreen',
        targets={'cheek/$-cheek-bones-incr': .45, 'eyes/$-eye-scale-incr': .22, 'chin/chin-width-decr': .2, 'nose/nose-width3-decr': .25, 'nose/nose-scale-vert-decr': .1,
                 'mouth/mouth-lowerlip-volume-incr': .25, 'mouth/mouth-upperlip-volume-incr': .25, 'eyes/$-eye-corner2-up': .3, 'head/head-oval': .3},
    ),
}
