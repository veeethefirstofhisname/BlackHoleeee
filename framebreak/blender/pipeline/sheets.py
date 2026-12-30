"""Presentation renders made from the delivered .blend files, so they also prove those files work.

usage: sheets.py <fighter> <turn|face|cloth|weapon|poses> ...    -> framebreak/docs/sheets/<fighter>_<kind>.jpg
       sheets.py cast                                         -> framebreak/docs/sheets/cast.jpg
"""
import math
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

import bl
from paths import ASSETS, WORK

ROOT = ASSETS.parent
DST = ROOT / 'docs' / 'sheets'
DST.mkdir(parents=True, exist_ok=True)
TMP = WORK / 'sheets'
TMP.mkdir(exist_ok=True)
FONT = lambda s, f='BarlowC.ttf': ImageFont.truetype(str(next(p for p in (WORK / 'fonts' / f, WORK / 'fonts' / 'Anton.ttf') if p.exists())), s)
NAMES = dict(outlaw='THE OUTLAW', ronin='THE RONIN', hunter='THE HUNTER', tempest='THE TEMPEST')
FACE = dict(
    neutral={}, focus=dict(brow_down=.7, squint=.5, press=.35), rage=dict(brow_down=1, squint=.35, shout=.9, sneer=.55), pain=dict(grit=1, squint=.9, brow_worry=.8), shock=dict(wide=1, brow_up=.9, jaw=.55),
    smirk=dict(smile=.55, sneer=.25, brow_up=.2, squint=.2), worn=dict(brow_worry=.7, jaw=.2, blink_l=.45, blink_r=.45, frown=.4), out=dict(blink_l=1, blink_r=1, jaw=.22))
POSES = dict(
    outlaw=[('light_1', 6), ('light_3', 15), ('heavy', 16), ('sweep', 18), ('special', 21), ('air_heavy', 20), ('counter', 14), ('launched', 10)], ronin=[('light_1', 7), ('light_2', 9), ('heavy', 17), ('launcher', 17), ('sweep', 15), ('dash_slash', 19), ('counter', 22), ('victory', 78)],
    hunter=[('light_2', 8), ('light_3', 12), ('heavy', 17), ('launcher', 15), ('sweep', 16), ('special', 15), ('air_heavy', 20), ('entrance', 24)], tempest=[('light_2', 9), ('light_3', 21), ('heavy', 17), ('launcher', 16), ('sweep', 16), ('special', 20), ('counter', 14), ('super_start', 32)])
CLOSE = dict(                                                # (label, bone, offset x y z, distance, bearing, height[, clip, frame])
    outlaw=[('Thumbprints pressed in the skin', 'head', (0, 0, .045), .62, 28, .02), ('Cracked leather, sewn patch', 'chest', (0, .05, -.02), 1.25, 160, .1), ('Spring ram and cooling fins', 'lowerarm_twist_l', (0, 0, .06), .86, 64, .05), ('Denim, knee guard, strapped boot', 'calf_l', (0, 0, -.12), .85, 30, .05)],
    ronin=[('Locs, beard, prayer beads', 'head', (0, 0, .0), .70, 25, .02), ('Torn wrap over linen binding', 'spine_2', (0, 0, .05), .85, -28, .05), ('Forearm binding and hilt', 'hand_r', (0, 0, 0), .60, -30, .10), ('Hakama pleats, straw sandals', 'calf_l', (0, 0, -.1), .95, 24, .05)],
    hunter=[('Worn enamel over steel, visor', 'head', (0, 0, .07), .62, 28, .02), ('Chest plates and vents', 'chest', (0, 0, 0), .80, -22, .04), ('Finger joints and blade rail', 'hand_l', (0, 0, .02), .55, 60, .06), ('Knee disc and shin plate', 'calf_l', (0, 0, -.05), .70, 55, .04)],
    tempest=[('Braided crown, dyed strands', 'head', (0, 0, .055), .64, 28, .02), ('Crossed collar and sash', 'spine_2', (0, 0, .02), .92, 14, .04, 'super_start', 20), ('Bandaged wrist, layered sleeve', 'hand_l', (0, 0, 0), .62, 40, .08), ('Gradient skirt over silk trousers', 'calf_l', (0, 0, .05), 1.05, 18, .05)])
WEAPON = dict(                                               # (label, clip, frame, bone, turn, distance, lens)
    outlaw=[('Ram seated', 'idle', 0, 'lowerarm_l', -62, 1.7, 62), ('Ram fired', 'special', 21, 'hand_r', -100, 2.1, 62), ('Knuckle block', 'idle', 0, 'hand_l', 8, 1.5, 75)],
    ronin=[('Full length', 'idle', 0, 'weapon_r', -90, 2.6, 62), ('Guard, collar and wrapped grip', 'idle', 0, 'weapon_r', -62, 1.15, 72), ('Scabbard and cords', 'idle', 0, 'saya', -104, 1.6, 66)],
    hunter=[('Blade retracted', 'super_start', 8, 'lowerarm_r', 40, 1.6, 66), ('Blade deployed', 'light_1', 6, 'hand_r', 80, 2.0, 58), ('Twin blades', 'super_start', 20, 'chest', 0, 3.6, 58)],
    tempest=[('Lead palm', 'idle', 0, 'hand_l', -50, 1.35, 72), ('Open strike', 'light_1', 7, 'hand_l', -90, 1.5, 72), ('Clasp and sash', 'super_start', 20, 'pelvis', -4, 1.6, 72)])


TONE = dict(ronin='#b3a68e', outlaw='#a58d78', hunter='#949a9e', tempest='#8ea5aa', cast='#a39a8c')          # seamless paper, one tone each


def sun(name, frm, power, soft, color):
    """A distant soft light: every figure on a strip is lit exactly alike."""
    d = bpy.data.lights.new(name, 'SUN')
    d.energy, d.angle, d.color = power, math.radians(soft), color
    o = bl.link(bpy.data.objects.new(name, d))
    o.rotation_euler = (-Vector(frm)).to_track_quat('-Z', 'Y').to_euler()
    return o


def stage(tone):
    """Seamless paper sweep, soft key from camera left, cool fill, two rims."""
    prof = [(-16, 0), (1.5, 0)] + [(1.5 + 2.6 * math.sin(t), 2.6 - 2.6 * math.cos(t)) for t in np.linspace(.08, math.pi / 2, 18)] + [(4.1, 14)]
    pts = [(x, y, z) for y, z in prof for x in (-16, 16)]
    m = bl.material('Paper sweep')
    p = bl.principled(m)
    p.inputs['Base Color'].default_value = (*bl.srgb(tone), 1)
    p.inputs['Roughness'].default_value = .92
    o = bl.mesh('Paper sweep', pts, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)], mats=[m])
    o.visible_shadow = False                                  # the rims shine through the paper from behind
    sun('Key', (-.62, -.80, .98), 2.9, 16, (1, .93, .84)), sun('Fill', (.95, -.75, .35), .75, 70, (.80, .89, 1))
    sun('Rim L', (-.95, .85, .75), 2.4, 9, (.86, .93, 1)), sun('Rim R', (.95, .80, .62), 2.0, 9, (1, .90, .78))
    w = bpy.data.worlds.new('Sheets')
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.62, .68, .76, 1), .34


class Set:
    """One delivered fighter, appended with its rig, drivers and Actions into the current scene."""
    def __init__(self, name):
        self.name = name
        with bpy.data.libraries.load(str(ROOT / 'blender' / 'scenes' / f'{name}.blend'), link=False) as (src, dst):
            dst.objects = [n for n in src.objects if not n.startswith(('Backdrop', 'Key', 'Fill', 'Rim', 'Kick', 'Camera'))]
            names = list(src.actions)
            dst.actions = list(names)
        self.clip = dict(zip(names, dst.actions))
        self.meshes = []
        for o in dst.objects:
            if o.type in ('MESH', 'ARMATURE'):
                bl.link(o)
            if o.type == 'ARMATURE':
                self.rig = o
                o.hide_render = True
            elif o.type == 'MESH' and not o.hide_render:
                self.meshes.append(o)
        self.sc = bpy.context.scene

    def pose(self, clip, f, turn=0, face=None):
        a = self.clip[clip]
        ad = self.rig.animation_data
        ad.action, ad.action_slot = a, a.slots[0]
        self.rig.rotation_euler[2] = math.radians(turn)
        self.sc.frame_set(f)
        if face is not None:
            ad.action = None
            for k in list(self.rig.keys()):
                if k.startswith('face_'):
                    self.rig[k] = float(face.get(k[5:], 0))
            self.rig.update_tag()
        bpy.context.view_layer.update()

    def at(self, bone, off=(0, 0, 0)):
        return self.rig.matrix_world @ self.rig.pose.bones[bone].head + Vector(off)

    def show(self, on=True):
        for o in self.meshes:
            o.hide_render = not on

    def freeze(self):
        """The current pose as plain meshes, with its extents."""
        dg = bpy.context.evaluated_depsgraph_get()
        out, lo, hi = [], np.full(3, 1e9), np.full(3, -1e9)
        for o in self.meshes:
            e = o.evaluated_get(dg)
            me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg)
            me.transform(e.matrix_world)
            n = bl.link(bpy.data.objects.new(o.name + ' still', me))
            c = bl.coords(n)
            lo, hi = np.minimum(lo, c.min(0)), np.maximum(hi, c.max(0))
            out.append(n)
        return out, lo, hi


def render(tag, res, spp, exposure=.1):
    q = float(os.environ.get('QUICK', 1))                     # QUICK=.4 for framing checks
    bl.cycles((round(res[0] * min(1, q * 1.4)), round(res[1] * min(1, q * 1.4))), max(6, round(spp * q)), exposure)
    p = TMP / f'{tag}.png'
    bl.render(str(p))
    im = Image.open(p).convert('RGB')
    return im if im.size == tuple(res) else im.resize(res, Image.LANCZOS)


def shot(tag, pos, target, lens, res, spp=44, dof=None):
    c = bl.camera(tuple(pos), tuple(target), lens)
    if dof:
        c.data.dof.use_dof, c.data.dof.focus_distance, c.data.dof.aperture_fstop = True, (Vector(pos) - Vector(target)).length, dof
    return render(tag, res, spp)


def strip(tag, figs, width=2600, gap=.22, tall=None, spp=32, tilt=7.0):
    """Figures side by side on one sweep, orthographic, one scale, one floor line. figs: [(label, freeze())] -> image, [(label, x)]"""
    x, place = gap, []
    for lab, (objs, lo, hi) in figs:
        dx = x - lo[0]
        for o in objs:
            o.location.x += dx
        place.append((lab, x + (hi[0] - lo[0]) / 2))
        x += hi[0] - lo[0] + gap
    top = tall or max(hi[2] for _, (_, _, hi) in figs)
    low = min(0, min(lo[2] for _, (_, lo, _) in figs))
    h = top - low + .42
    ppm = width / x
    c = bpy.data.cameras.new('Strip')
    c.type, c.ortho_scale = 'ORTHO', max(x, h)
    c.clip_end = 80
    o = bl.link(bpy.data.objects.new('Strip', c))
    mid = Vector((x / 2, 0, low - .22 + h / 2))
    a = math.radians(tilt)
    o.location = mid + Vector((0, -math.cos(a) * 14, math.sin(a) * 14))
    bl.look_at(o, tuple(mid))
    bpy.context.scene.camera = o
    im = render(tag, (width, round(h * ppm)), spp)
    for _, (objs, _, _) in figs:
        for q in objs:
            m = q.data
            bpy.data.objects.remove(q)
            bpy.data.meshes.remove(m)
    return im, [(lab, px * ppm) for lab, px in place]


def sheet(title, note, rows, width=2600):
    """rows: [(image, [(label, x)])]"""
    m, top = 26, 118
    o = Image.new('RGB', (width + 2 * m, top + sum(im.height + 50 for im, _ in rows) + m), '#1a1614')
    d = ImageDraw.Draw(o)
    d.text((m, 20), title, font=FONT(64, 'Anton.ttf'), fill='#efe4cb')
    d.text((o.width - m, 58), note, font=FONT(30), fill='#c9bba0', anchor='ra')
    y = top
    for im, labs in rows:
        o.paste(im, (m, y))
        for lab, x in labs:
            d.text((m + x, y + im.height + 7), lab, font=FONT(25), fill='#efe4cb', anchor='ma')
        y += im.height + 50
    return o


def cells(tag, items, cols):
    """Same-size images joined into rows for sheet()."""
    rows = []
    for i in range(0, len(items), cols):
        part = items[i:i + cols]
        w, h = part[0][1].size
        g = 14
        im = Image.new('RGB', (len(part) * w + (len(part) - 1) * g, h), '#1a1614')
        for k, (_, c) in enumerate(part):
            im.paste(c, (k * (w + g), 0))
        rows.append((im, [(lab, k * (w + g) + w / 2) for k, (lab, _) in enumerate(part)]))
    return rows


def make(name, kinds):
    bl.reset()
    stage(TONE[name])
    S = Set(name)
    for k in kinds:
        t0 = time.time()
        S.show(k in ('face', 'cloth', 'weapon'))
        if k == 'face' and name == 'outlaw':                  # his guard would hide the chin
            for o in S.meshes:
                o.hide_render = 'gear' in o.name
        if k == 'turn':
            F = []
            for lab, a in (('Front', 0), ('Three-quarter', -38), ('Side', -90), ('Back', 180)):
                S.pose('idle', 12, a)
                F.append((lab, S.freeze()))
            b = sheet(NAMES[name], 'Turnaround of the game model, orthographic, one scale', [strip(f'{name}_turn', F, spp=36)])
        elif k == 'poses':
            rows = []
            for i in (0, 4):
                F = []
                for clip, f in POSES[name][i:i + 4]:
                    S.pose(clip, f, 58)
                    F.append((f'{clip}  frame {f}', S.freeze()))
                rows.append(strip(f'{name}_poses{i}', F))
            b = sheet(NAMES[name], 'Combat pose tests, straight from the Actions', rows)
        elif k == 'face':
            C = []
            looks = FACE.items() if name != 'hunter' else (('visor', 0), ('three-quarter', -40), ('profile', -90), ('back', 180))
            for lab, f in looks:
                S.pose('idle', 0, -18 if name != 'hunter' else f, f if name != 'hunter' else None)
                h = S.at('head', (0, 0, .032 if name != 'hunter' else .050))
                C.append((lab.capitalize(), shot(f'{name}_face_{lab}', h + Vector((0, -1.55, .03)), h, 118 if name != 'hunter' else 100, (640, 720), 32)))
            b = sheet(NAMES[name], 'Expressions mixed from fifteen face shapes' if name != 'hunter' else 'Masked: expression lives in the visor and the head', cells(name, C, 4), 4 * 640 + 3 * 14)
        elif k == 'cloth':
            C = []
            S.pose('idle', 12)
            for lab, bone, off, dist, ang, up, *when in CLOSE[name]:
                S.pose(*(when or ('idle', 12)))
                q = S.at(bone, off)
                a = math.radians(ang)
                C.append((lab, shot(f'{name}_cloth_{bone}', q + Vector((math.sin(a) * dist * 1.5, -math.cos(a) * dist * 1.5, up)), q, 72, (1060, 800), 40, 7)))
            b = sheet(NAMES[name], 'Costume and material close-ups', cells(name, C, 2), 2 * 1060 + 14)
        elif k == 'weapon':
            C = []
            for lab, clip, f, bone, turn, dist, lens in WEAPON[name]:
                S.pose(clip, f, turn)
                pb = S.rig.pose.bones[bone]
                q = S.at(bone) if bone != 'weapon_r' or lab != 'Full length' else S.rig.matrix_world @ (pb.head + (pb.tail - pb.head).normalized() * .36)
                C.append((lab, shot(f'{name}_weapon_{len(C)}', q + Vector((.12, -dist, dist * .16)), q, lens, (840, 700), 40, 9)))
            b = sheet(NAMES[name], 'Weapon', cells(name, C, 3), 3 * 840 + 28)
        b.save((DST if float(os.environ.get('QUICK', 1)) >= 1 else TMP) / f'{name}_{k}.jpg', quality=90)
        print(f'{name} {k} {b.size} {time.time() - t0:.0f}s', flush=True)


def cast():
    bl.reset()
    stage(TONE['cast'])
    F = []
    for n, turn in (('outlaw', -30), ('ronin', 34), ('hunter', 24), ('tempest', 30)):
        S = Set(n)
        S.pose('idle', 12, turn)
        F.append((NAMES[n].title(), S.freeze()))
        S.show(False)
    b = sheet('FRAMEBREAK', 'The cast at one scale', [strip('cast', F, spp=48, gap=.16)])
    b.save((DST if float(os.environ.get('QUICK', 1)) >= 1 else TMP) / 'cast.jpg', quality=92)
    print('cast', b.size, flush=True)


if __name__ == '__main__':
    cast() if sys.argv[1] == 'cast' else make(sys.argv[1], sys.argv[2:] or ['turn', 'face', 'cloth', 'weapon', 'poses'])
