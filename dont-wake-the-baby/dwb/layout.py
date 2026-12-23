"""Shared stage geometry. One unit is 10 cm; the mattress top is z = 0 and the headboard is at +Y."""
import numpy as np

BED_X = 7.2
BED_Y0, BED_Y1 = -12.4, 10.0
FLOOR = -5.6
X0, X1, Y0, Y1, CEIL = -21., 19., -28., 13.2, 19.5

DRESSER = (-13.6, -7.75, -6.6, 8.7, 1.10)      # x0, x1, y0, y1, top: left of the bed
STAND = (7.7, 12.9, 4.6, 10.4, .15)            # right nightstand
WIN_BACK = (-17.6, -8.2, 1.2, 15.2)            # x0, x1, z0, z1 on the back wall
WIN_LEFT = (-7.5, 5.5, 1.2, 15.2)              # y0, y1, z0, z1 on the left wall

SUN_DIR = np.array([-.80, -.10, .53])           # from the set towards the sun
SUN_DIR = SUN_DIR / np.linalg.norm(SUN_DIR)

BABY = (0., 1.95, .98)                         # pelvis when asleep
RECLINE = 21.                                  # torso angle above horizontal, degrees
PILLOW = (0., 5.75, 6.6, 4.5, 1.55)            # centre x, y, width, depth, crown height
QUILT = (-4.45, 4.45, -2.55, 3.42)             # x0, x1, y0, y1 before draping
