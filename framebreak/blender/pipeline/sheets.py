"""Presentation renders made from the delivered .blend files, so they also prove those files work.

usage: sheets.py <fighter> <turn|face|cloth|weapon|poses> ...    -> framebreak/docs/sheets/<fighter>_<kind>.jpg
"""
import math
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
    outlaw=[('light_1', 6), ('light_3', 15), ('heavy', 16), ('sweep', 18), ('special', 21), ('air_heavy', 20), ('counter', 14), ('launched', 10)], ronin=[('light_1', 7), ('light_2', 9), ('heavy', 17), ('launcher', 17), ('sweep', 15), ('dash_slash', 19), ('counter', 22), ('victory', 24)],
    hunter=[('light_2', 8), ('light_3', 12), ('heavy', 17), ('launcher', 15), ('sweep', 16), ('special', 15), ('air_heavy', 20), ('entrance', 24)], tempest=[('light_2', 9), ('light_3', 21), ('heavy', 17), ('launcher', 16), ('sweep', 16), ('special', 20), ('counter', 14), ('super_start', 32)])
CLOSE = dict(                                                # (label, bone, offset x y z, distance, bearing, height)
    outlaw=[('Thumbprints pressed in the skin', 'head', (0, 0, .07), .62, 28, .02), ('Cracked leather, sewn patch', 'chest', (0, .05, .02), .85, 160, .1), ('Spring ram and cooling fins', 'lowerarm_l', (0, 0, 0), .75, 60, .05), ('Denim, knee guard, strapped boot', 'calf_l', (0, 0, -.12), .85, 30, .05)],
    ronin=[('Locs, beard, prayer beads', 'head', (0, 0, .02), .68, 25, .02), ('Torn wrap over linen binding', 'spine_2', (0, 0, .05), .85, -28, .05), ('Forearm binding and hilt', 'hand_r', (0, 0, 0), .60, -30, .10), ('Hakama pleats, straw sandals', 'calf_l', (0, 0, -.1), .95, 24, .05)],
    hunter=[('Worn enamel over steel, visor', 'head', (0, 0, .07), .62, 28, .02), ('Chest plates and vents', 'chest', (0, 0, 0), .80, -22, .04), ('Finger joints and blade rail', 'hand_l', (0, 0, .02), .55, 60, .06), ('Knee disc and shin plate', 'calf_l', (0, 0, -.05), .70, 55, .04)],
    tempest=[('Braided crown, dyed strands', 'head', (0, 0, .07), .62, 28, .02), ('Crossed collar and sash', 'spine_2', (0, 0, .02), .80, 12, .04), ('Bandaged wrist, layered sleeve', 'hand_l', (0, 0, 0), .62, 40, .08), ('Gradient skirt over silk trousers', 'calf_l', (0, 0, .05), 1.05, 18, .05)])
WEAPON = dict(outlaw=[('Closed', 'light_1', 0, 'lowerarm_l'), ('Ram fired', 'special', 21, 'lowerarm_r'), ('Knuckle block', 'heavy', 17, 'hand_r')], ronin=[('Full length', 'heavy', 8, 'weapon_r'), ('Guard and wrap', 'idle', 0, 'hand_r'), ('Scabbard', 'idle', 0, 'saya')],
              hunter=[('Retracted', 'special', 10, 'lowerarm_r'), ('Deployed', 'light_1', 6, 'lowerarm_r'), ('Twin blades', 'entrance', 100, 'chest')], tempest=[('Open palm', 'light_1', 7, 'hand_l'), ('Ribbon hand', 'light_2', 9, 'hand_r'), ('Gourd and sash', 'idle', 0, 'pelvis')])


class Set:
    def __init__(self, name):
        bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'blender' / 'scenes' / f'{name}.blend'))
        self.name = name
        self.rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
        self.rig.hide_render = True
        for o in list(bpy.data.objects):
            if o.type in ('LIGHT', 'CAMERA'):
                bpy.data.objects.remove(o)
        bl.studio(backdrop='#4a443d')
        self.sc = bpy.context.scene
        for o in bpy.data.objects:                            # the studio stands still, the fighter turns
            if o.type == 'ARMATURE':
                self.home = o.location.copy()

    def pose(self, clip, f, turn=0, face=None):
        a = bpy.data.actions[clip]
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

    def shot(self, tag, pos, target, lens, res, spp=40, dof=None):
        bl.cycles(res, spp, .25)
        c = bl.camera(tuple(pos), tuple(target), lens)
        if dof:
            c.data.dof.use_dof, c.data.dof.focus_distance, c.data.dof.aperture_fstop = True, (Vector(pos) - Vector(target)).length, dof
        p = TMP / f'{self.name}_{tag}.png'
        bl.render(str(p))
        return Image.open(p).convert('RGB')


def board(name, title, cells, cols, size, note=''):
    w, h = size
    rows = -(-len(cells) // cols)
    m, top = 26, 118
    o = Image.new('RGB', (cols * w + (cols + 1) * m, top + rows * (h + 46) + m), '#1a1614')
    d = ImageDraw.Draw(o)
    d.text((m, 20), NAMES[name], font=FONT(64, 'Anton.ttf'), fill='#efe4cb')
    d.text((o.width - m, 58), title, font=FONT(30), fill='#c9bba0', anchor='ra')
    for i, (lab, im) in enumerate(cells):
        x, y = m + (i % cols) * (w + m), top + (i // cols) * (h + 46)
        o.paste(im.resize((w, h), Image.LANCZOS), (x, y))
        d.text((x + 2, y + h + 6), lab, font=FONT(25), fill='#efe4cb')
    return o


def make(name, kinds):
    S = Set(name)
    for k in kinds:
        t0 = time.time()
        if k == 'turn':
            S.pose('idle', 12)
            C = []
            for lab, a in (('Front', 0), ('Three-quarter', -38), ('Side', -90), ('Back', 180)):
                S.pose('idle', 12, a)
                C.append((lab, S.shot(f'turn_{lab}', (0, -5.4, 1.12), (0, 0, .97), 62, (620, 1100), 48)))
            b = board(name, 'Turnaround, game model, fighting stance', C, 4, (620, 1100))
        elif k == 'face':
            C = []
            for lab, f in (FACE.items() if name != 'hunter' else (('visor lit', {}), ('visor, three-quarter', {}), ('visor, profile', {}), ('back of the helmet', {}))):
                turn = -16 if name != 'hunter' else {'visor lit': 0, 'visor, three-quarter': -40, 'visor, profile': -90, 'back of the helmet': 180}[lab]
                S.pose('idle', 0, turn, f if name != 'hunter' else None)
                h = S.at('head', (0, 0, .075))
                C.append((lab.capitalize(), S.shot(f'face_{lab}', h + Vector((0, -1.35, .02)), h, 105, (520, 560), 40)))
            b = board(name, 'Fifteen face shapes, mixed' if name != 'hunter' else 'Masked: expression lives in the visor and the head', C, 4, (520, 560))
        elif k == 'cloth':
            C = []
            S.pose('idle', 12)
            for lab, bone, off, dist, ang, up in CLOSE[name]:
                q = S.at(bone, off)
                a = math.radians(ang)
                C.append((lab, S.shot('cloth_' + bone, q + Vector((math.sin(a) * dist * 1.5, -math.cos(a) * dist * 1.5, up)), q, 72, (760, 620), 56, 5.6)))
            b = board(name, 'Costume and material close-ups', C, 2, (760, 620))
        elif k == 'weapon':
            C = []
            for lab, clip, f, bone in WEAPON[name]:
                S.pose(clip, f, -60 if bone != 'saya' else -118)
                q = S.at(bone) if bone != 'weapon_r' else S.rig.matrix_world @ (S.rig.pose.bones[bone].head + (S.rig.pose.bones[bone].tail - S.rig.pose.bones[bone].head).normalized() * .42)
                C.append((lab, S.shot(f'weapon_{lab}', q + Vector((.3, -2.3 if bone in ('weapon_r', 'chest') else -1.35, .22)), q, 58 if bone in ('weapon_r', 'chest') else 70, (760, 620), 56, 8)))
            b = board(name, 'Weapon', C, 3, (760, 620))
        elif k == 'poses':
            C = []
            for clip, f in POSES[name]:
                S.pose(clip, f, 62)
                p = (S.at('pelvis') + S.at('head')) / 2
                C.append((f'{clip}  frame {f}', S.shot(f'pose_{clip}', (p.x + .2, p.y - 6.4, max(.8, p.z)), (p.x + .2, p.y, max(.80, p.z - .12)), 58, (560, 560), 28)))
            b = board(name, 'Combat pose tests, straight from the Actions', C, 4, (560, 560))
        b.save(DST / f'{name}_{k}.jpg', quality=90)
        print(f'{name} {k} {b.size} {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    make(sys.argv[1], sys.argv[2:] or ['turn', 'face', 'cloth', 'weapon', 'poses'])
