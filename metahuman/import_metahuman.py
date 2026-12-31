"""Bring a MetaHuman into Blender, and out again as a model a game can use.

    metahuman/build.sh                                               once: compiles Epic's library for this Python
    python3 metahuman/import_metahuman.py export.zip --name hero     needs Blender as a Python module: pip install bpy

export.zip is what MetaHuman Creator writes with Export > DCC Export: a DNA file for the head, one for the body, and the textures.
Out come characters/<name>/<name>.blend, <name>.glb and report.json: real skin weights, a skeleton a game can animate, and the
face as a dozen or so expressions, each worked out by Epic's own rig logic. Hair and clothes are not in Epic's export: add them in Blender."""
import argparse
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'lib'))
try:
    import dna
    import riglogic
except ImportError as e: sys.exit(f"Epic's library is not built for this Python yet: run metahuman/build.sh first ({e})")

# The joints a game animates. Every other joint (the face has hundreds) hands its skin to the nearest of these above it.
KEEP = re.compile(r'^(root|pelvis|spine_\d+|neck_\d+|head|(clavicle|upperarm|lowerarm|hand|thigh|calf|foot|ball)_[lr]|(upperarm|lowerarm|thigh|calf)_twist_\d+_[lr]|(thumb|index|middle|ring|pinky)_(metacarpal|\d+)_[lr]|FACIAL_[LR]_Eye)$')
both = lambda v=1, **k: {n + s: a * v for n, a in k.items() for s in 'LR'}                 # noqa: E731  the same on both sides
quad = lambda n, a: {n + s: a for s in ('UL', 'UR', 'DL', 'DR')}                            # noqa: E731  the same on all four corners of the mouth
# Expressions as amounts of MetaHuman's own face controls. Same names as the faces in framebreak, so a head can be swapped in.
FACE = {
    'blink_l': {'eyeBlinkL': 1}, 'blink_r': {'eyeBlinkR': 1}, 'wide': both(eyeWiden=1, eyeUpperLidUp=.5), 'squint': both(eyeSquintInner=1, eyeCheekRaise=.6),
    'brow_down': both(browDown=1, browLateral=.7), 'brow_up': both(browRaiseIn=1, browRaiseOuter=1), 'brow_worry': both(browRaiseIn=1, browLateral=.6),
    'jaw': {'jawOpen': 1}, 'shout': {'jawOpen': .85, **both(mouthUpperLipRaise=.6, mouthLowerLipDepress=.7, mouthStretch=.4, noseNasolabialDeepen=.5)},
    'grit': both(mouthUpperLipRaise=.55, mouthLowerLipDepress=.75, mouthStretch=.6, jawClench=1, noseWrinkle=.35), 'sneer': both(noseWrinkle=1, mouthUpperLipRaise=.7, noseNasolabialDeepen=.7),
    'smile': both(mouthCornerPull=.85, eyeCheekRaise=.35, mouthDimple=.3), 'frown': both(mouthCornerDepress=1, jawChinRaiseD=.5),
    'press': {**quad('mouthPress', .8), **both(mouthLipsPress=.8)}, 'blow': {**quad('mouthLipsPurse', .8), **both(mouthCheekBlow=.9)}}


def euler(r):
    """Rotation matrices from x, y, z angles in radians, x turned first."""
    (a, b, c), (d, e, f) = np.cos(r).T, np.sin(r).T
    return np.stack([np.stack([b * c, d * e * c - a * f, a * e * c + d * f], -1), np.stack([b * f, d * e * f + a * c, a * e * f - d * c], -1), np.stack([-e, d * b, a * b], -1)], -2)


def affine(t, r, s=None):
    m = np.tile(np.eye(4), (len(t), 1, 1)); m[:, :3, :3] = r if s is None else r * s[:, None, :]; m[:, :3, 3] = t; return m


class Part:
    """One DNA file, in Blender's axes and in metres, whatever axes and units it was written with."""

    def __init__(self, path):
        s = dna.FileStream(str(path), dna.FileStream.AccessMode_Read, dna.FileStream.OpenMode_Binary); r = self.r = dna.BinaryStreamReader(s, dna.DataLayer_All); r.read(); self.path = Path(path)
        if not dna.Status.isOk(): raise ValueError(f'{path}: {dna.Status.get().message}')
        way = {dna.Direction_left: (1, 0, 0), dna.Direction_right: (-1, 0, 0), dna.Direction_up: (0, 0, 1), dna.Direction_down: (0, 0, -1), dna.Direction_front: (0, -1, 0), dna.Direction_back: (0, 1, 0)}
        c = r.getCoordinateSystem(); self.axes = np.array([way[c.x], way[c.y], way[c.z]], float).T; self.size = .01 if r.getTranslationUnit() == dna.TranslationUnit_cm else 1.
        self.turn = np.pi / 180 if r.getRotationUnit() == dna.RotationUnit_degrees else 1.; self.flip = (np.linalg.det(self.axes) < 0) != (r.getFaceWindingOrder() == dna.FaceWindingOrder_cw)
        n = range(r.getJointCount()); self.joints = [r.getJointName(i) for i in n]; self.up = [r.getJointParentIndex(i) for i in n]
        xyz = lambda k: np.stack([np.array(getattr(r, f'getNeutralJoint{k}{a}s')(), float) for a in 'XYZ'], -1).reshape(-1, 3)      # noqa: E731
        self.t, self.q = xyz('Translation'), euler(xyz('Rotation') * self.turn); self.rest = self.world(affine(self.t, self.q)); self.meshes = [r.getMeshName(i) for i in range(r.getMeshCount())]
        self.controls = {r.getRawControlName(i).split('.')[-1]: i for i in range(r.getRawControlCount())}; self.logic = None

    @property
    def is_head(self): return any(m.startswith('head_') for m in self.meshes)

    def world(self, local):
        out = [None] * len(local)
        def at(i):                                                                            # parents may be listed after their children
            if out[i] is None: out[i] = local[i] if self.up[i] == i else at(self.up[i]) @ local[i]
            return out[i]
        return np.array([at(i) for i in range(len(local))]).reshape(-1, 4, 4)

    def place(self, p): return p @ self.axes.T * self.size
    def bone(self, m): b = np.eye(4); b[:3, :3] = self.axes @ m[:3, :3]; b[:3, 3] = self.place(m[:3, 3]); return b

    def mesh(self, i):
        r = self.r; col = lambda k, a: np.array(getattr(r, f'getVertex{k}{a}')(i), float)     # noqa: E731
        pos, uv = np.stack([col('Position', a) for a in ('Xs', 'Ys', 'Zs')], -1), np.stack([col('TextureCoordinate', a) for a in ('Us', 'Vs')], -1)
        lp, lt = np.array(r.getVertexLayoutPositionIndices(i)), np.array(r.getVertexLayoutTextureCoordinateIndices(i)); faces = [r.getFaceVertexLayoutIndices(i, f) for f in range(r.getFaceCount(i))]
        if self.flip: faces = [list(f)[::-1] for f in faces]
        w = np.zeros((len(pos), len(self.joints)), np.float32)
        for v in range(min(len(pos), r.getSkinWeightsCount(i))): w[v, list(r.getSkinWeightsJointIndices(i, v))] = r.getSkinWeightsValues(i, v)
        s = w.sum(1, keepdims=True); w = np.divide(w, s, out=np.zeros_like(w), where=s > 0); return dict(name=self.meshes[i], pos=pos, faces=[[int(lp[k]) for k in f] for f in faces], uv=[uv[lt[k]] for f in faces for k in f], w=w)

    def express(self, m, i, lod, amounts):
        """Where the skin goes when the face makes this expression: Epic's rig logic moves the joints, then the joints move the skin."""
        self.logic = self.logic or riglogic.RigLogic(self.r); g = riglogic.RigInstance(self.logic); g.setLOD(lod)
        for k, v in amounts.items():
            if k in self.controls: g.setRawControl(self.controls[k], float(v))
        self.logic.calculate(g); d = np.array(g.getJointOutputs(), float).reshape(-1, 9); now = self.world(affine(self.t + d[:, :3], self.q @ euler(d[:, 3:6] * self.turn), 1 + d[:, 6:]))
        p, r = m['pos'].copy(), self.r; on = np.array(g.getBlendShapeOutputs())
        for b in range(r.getBlendShapeTargetCount(i)):                                        # the finest head also has sculpted corrections
            v = on[r.getBlendShapeChannelIndex(i, b)] if len(on) else 0
            if abs(v) > 1e-4: p[list(r.getBlendShapeTargetVertexIndices(i, b))] += v * np.stack([np.array(getattr(r, f'getBlendShapeTargetDelta{a}s')(i, b)) for a in 'XYZ'], -1)
        k = now @ np.linalg.inv(self.rest); h = np.c_[p, np.ones(len(p))]; used = np.flatnonzero(m['w'].any(0)); out = np.zeros_like(p)
        for j in used: out += m['w'][:, j, None] * (h @ k[j, :3].T)
        still = m['w'].sum(1) == 0; out[still] = p[still]; return out


def gather(src, tmp):
    src = Path(src)
    if src.suffix.lower() == '.zip': zipfile.ZipFile(src).extractall(tmp); src = Path(tmp)
    root = src if src.is_dir() else src.parent; files = sorted(root.rglob('*.dna')) if src.is_dir() else [src]
    if not files: sys.exit(f'No .dna file in {src}. In MetaHuman Creator use Export > DCC Export.')
    return [Part(f) for f in files], sorted(p for p in root.rglob('*') if p.suffix.lower() in ('.png', '.jpg', '.jpeg', '.tga', '.exr'))


SEE = ('alpha', 'opacity', 'coverage', 'mask')


def picture(files, kind, *what):
    """The texture for one surface, by the words in its file name."""
    words = {'skin': ('head', 'face'), 'body': ('body',), 'eye': ('eye', 'iris'), 'teeth': ('teeth',), 'lash': ('lash',)}[kind]; hit = [f for f in files if any(w in f.stem.lower() for w in words) and any(w in f.stem.lower() for w in what)]
    if kind == 'eye': hit = [f for f in hit if 'lash' not in f.stem.lower()]
    return min(hit, key=lambda f: ('_cm' in f.stem.lower() or '_wm' in f.stem.lower(), len(f.stem)), default=None)          # plain maps before the wrinkle ones


def material(kind, files, size, used):
    import bpy
    m = bpy.data.materials.new(kind); t = m.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); col, rough, see = {'skin': ((.56, .36, .27, 1), .48, 1), 'body': ((.56, .36, .27, 1), .52, 1), 'eye': ((.75, .73, .70, 1), .12, 1), 'teeth': ((.78, .72, .60, 1), .25, 1), 'lash': ((.02, .015, .012, 1), .7, 1), 'wet': ((.9, .9, .9, 1), .05, .08)}[kind]
    b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value, b.inputs['Alpha'].default_value = col, rough, see
    if kind in ('skin', 'body'): b.inputs['Subsurface Weight'].default_value = .12; b.inputs['Subsurface Radius'].default_value = (.010, .004, .002)
    for sock, what in (('Base Color', ('basecolor', 'base_color', 'albedo', 'diffuse', 'color')), ('Normal', ('normal',)), ('Roughness', ('roughness', 'rough')), ('Alpha', SEE if kind == 'lash' else ())):
        f = picture(files, kind, *what) if kind != 'wet' and what else None
        if not f: continue
        i = bpy.data.images.load(str(f)); used[f'{kind} {sock.lower()}'] = f.name; w, h = i.size
        if max(w, h) > size: i.scale(max(1, w * size // max(w, h)), max(1, h * size // max(w, h)))
        i.pack(); n = t.nodes.new('ShaderNodeTexImage'); n.image = i
        if sock != 'Base Color': i.colorspace_settings.name = 'Non-Color'
        if sock == 'Normal': k = t.nodes.new('ShaderNodeNormalMap'); t.links.new(n.outputs[0], k.inputs['Color']); t.links.new(k.outputs[0], b.inputs[sock])
        else: t.links.new(n.outputs[0], b.inputs[sock])
    return m


def surface(name):
    n = name.lower(); return 'eye' if n.startswith(('eyeleft', 'eyeright')) else 'teeth' if n.startswith('teeth') else 'lash' if n.startswith('eyelashes') else 'wet' if n.startswith(('saliva', 'eyeshell', 'eyeedge', 'cartilage')) else 'skin' if n.startswith('head') else 'body'


def build(parts, files, name, head_lod, body_lod, tex, wet=False):
    import bpy
    from mathutils import Matrix
    bpy.ops.wm.read_factory_settings(use_empty=True); used, mats, stats, left = {}, {}, {}, []; body = next((p for p in parts if not p.is_head), None); order = ([body] if body else []) + [p for p in parts if p.is_head]
    arm = bpy.data.armatures.new(name); rig = bpy.data.objects.new(name, arm); bpy.context.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); to = {}
    for p in order:                                                                           # the body's skeleton first: the head file repeats a few of its joints
        for i, j in enumerate(p.joints):
            k = i
            while not KEEP.match(p.joints[k]) and p.up[k] != k: k = p.up[k]
            to[p, i] = p.joints[k]
        for i in range(len(p.joints)):
            j = p.joints[i]
            if to[p, i] != j or j in arm.edit_bones: continue
            e = arm.edit_bones.new(j); e.head, e.tail = (0, 0, 0), (0, .03, 0); e.matrix = Matrix(p.bone(p.rest[i])); kids = [p.bone(p.rest[c])[:3, 3] for c in range(len(p.joints)) if p.up[c] == i and c != i and to[p, c] == p.joints[c]]; e.length = max(.012, min((float(np.linalg.norm(q - p.bone(p.rest[i])[:3, 3])) for q in kids), default=.03))
            if p.up[i] != i: e.parent = arm.edit_bones.get(to[p, p.up[i]])
    bpy.ops.object.mode_set(mode='OBJECT')
    for p in order:
        lod = min(head_lod if p.is_head else body_lod, p.r.getLODCount() - 1)
        for i in p.r.getMeshIndicesForLOD(lod):
            kind = surface(p.meshes[i])
            if kind == 'wet' and not wet: continue                                            # tear film and spit: thin see-through shells few games can afford
            if kind == 'lash' and not picture(files, 'lash', *SEE): left.append('eyelashes: no see-through picture for them in the export'); continue
            m = p.mesh(i); me = bpy.data.meshes.new(m['name']); me.from_pydata(p.place(m['pos']).tolist(), [], m['faces']); u = me.uv_layers.new(name='UV'); u.data.foreach_set('uv', np.array(m['uv'], np.float32).ravel()); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.update()
            o = bpy.data.objects.new(m['name'], me); bpy.context.collection.objects.link(o); o.parent = rig; o.modifiers.new('rig', 'ARMATURE').object = rig; mats[kind] = mats.get(kind) or material(kind, files, tex, used); me.materials.append(mats[kind]); g = {}
            for j in np.flatnonzero(m['w'].any(0)): t = to[p, int(j)]; g[t] = g.get(t, 0) + m['w'][:, j]
            for t, w in g.items():
                vg = o.vertex_groups.new(name=t)
                for v in np.flatnonzero(w > 1e-3): vg.add([int(v)], float(w[v]), 'REPLACE')
            faces = 0
            if p.is_head and p.controls:
                for e, amounts in FACE.items():
                    q = p.place(p.express(m, i, lod, amounts)); d = np.linalg.norm(q - p.place(m['pos']), axis=1).max()
                    if d < 2e-4: continue                                                     # this surface does not take part in this expression
                    if not me.shape_keys: o.shape_key_add(name='Basis')
                    k = o.shape_key_add(name=e, from_mix=False); k.data.foreach_set('co', q.astype(np.float32).ravel()); faces += 1
            me.calc_loop_triangles(); stats[m['name']] = dict(points=len(me.vertices), triangles=len(me.loop_triangles), joints=len(o.vertex_groups), expressions=faces)
    return rig, dict(name=name, head=head_lod, body=body_lod if body else None, bones=len(arm.bones), triangles=sum(s['triangles'] for s in stats.values()), surfaces=stats, textures=used, left_out=sorted(set(left)))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('export', help='the DCC Export: a zip, a folder or one .dna file'); a.add_argument('--name', required=True); a.add_argument('--out', default=str(HERE / 'characters')); a.add_argument('--head-lod', type=int, default=2, help='0 is the finest: 1 for a hero on a computer, 2 for a phone'); a.add_argument('--body-lod', type=int, default=1)
    a.add_argument('--tex', type=int, default=1024, help='largest side of a texture'); a.add_argument('--wet', action='store_true', help='keep the tear film and the other see-through shells'); q = a.parse_args()
    import bpy
    with tempfile.TemporaryDirectory() as tmp:
        parts, files = gather(q.export, tmp); rig, rep = build(parts, files, q.name, q.head_lod, q.body_lod, q.tex, q.wet); out = Path(q.out) / q.name; out.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(out / f'{q.name}.blend')); bpy.ops.export_scene.gltf(filepath=str(out / f'{q.name}.glb'), export_format='GLB', export_skins=True, export_morph=True, export_morph_normal=True, export_animations=False, export_image_format='WEBP', export_yup=True)
        rep['glb_megabytes'] = round((out / f'{q.name}.glb').stat().st_size / 1e6, 2); rep['no_picture_for'] = [f'{k} {s}' for k in ('skin', 'body', 'eye') for s in ('base color', 'normal') if f'{k} {s}' not in rep['textures']]; (out / 'report.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep))


if __name__ == '__main__': main()
