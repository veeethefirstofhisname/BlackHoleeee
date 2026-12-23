"""Warm late-afternoon light: a low sun through the windows, sky fill and a soft room bounce."""
import bpy
import numpy as np
from mathutils import Vector

from . import layout as L


def _aim(o, d):
    o.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler()


def area(name, loc, target, w, h, power, col, c, spread=2.6):
    l = bpy.data.lights.new(name, 'AREA')
    l.shape = 'RECTANGLE'
    l.size, l.size_y = w, h
    l.energy = power
    l.color = col
    l.spread = spread
    o = bpy.data.objects.new(name, l)
    c.objects.link(o)
    o.location = loc
    _aim(o, np.asarray(target, float) - np.asarray(loc, float))
    o.visible_camera = False
    return o


def build(c, walls=()):
    sc = bpy.context.scene
    s = bpy.data.lights.new('sun', 'SUN')
    s.energy = 17.
    s.angle = .035
    s.color = (1., .70, .40)
    so = bpy.data.objects.new('sun', s)
    c.objects.link(so)
    _aim(so, -L.SUN_DIR)
    # architecture never blocks the sun; window bars, curtains and props still do
    for w in walls:
        w.visible_shadow = False
    a, b = L.WIN_BACK, L.WIN_LEFT
    sky = (1., .86, .70)
    area('sky_back', ((a[0] + a[1]) / 2, L.Y1 - 1.2, (a[2] + a[3]) / 2), (-2, 0, 0), a[1] - a[0], a[3] - a[2], 2300, sky, c)
    area('sky_left', (L.X0 + 1.2, (b[0] + b[1]) / 2, (b[2] + b[3]) / 2), (0, 0, 0), b[1] - b[0], b[3] - b[2], 2300, sky, c)
    area('bounce', (7, -19, 15), (0, 1, 0), 15, 12, 2800, (1., .76, .66), c)
    w = bpy.data.worlds.new('world')
    sc.world = w
    bg = w.node_tree.nodes['Background']
    bg.inputs[0].default_value = (.60, .44, .68, 1)
    bg.inputs[1].default_value = .42
    return so
