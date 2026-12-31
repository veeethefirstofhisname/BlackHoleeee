"""Checks import_metahuman.py on a stand-in person written with Epic's own library: no Epic character is needed, and none is included.
    python3 metahuman/test_import.py"""
import json
import struct
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

sys.argv = sys.argv[:1]; sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_metahuman as mh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Matrix, Vector  # noqa: E402

dna = mh.dna
# name, parent, where it is in the file's own axes (centimetres), and how it is turned
BODY = [('root', 0, (0, 0, 0), (0, 0, 0)), ('pelvis', 0, (0, 0, 95), (0, 0, 0)), ('spine_01', 1, (0, 0, 10), (0, 0, 0)), ('spine_04', 2, (0, 0, 25), (0, 0, 0)), ('neck_01', 3, (0, 0, 20), (0, 0, 0)), ('head', 4, (0, 0, 10), (0, 0, 0)),
        ('clavicle_l', 3, (0, -3, 15), (10, 20, 30)), ('upperarm_l', 6, (0, -15, 0), (0, 0, 5)), ('upperarm_correctiveRoot_l', 7, (0, 0, 0), (0, 0, 0)), ('hand_l', 7, (0, -50, 0), (0, 0, 0)), ('index_01_l', 9, (0, -8, 0), (0, 0, 0)), ('thigh_l', 1, (0, -9, -5), (0, 0, 0)), ('foot_l', 11, (0, 0, -82), (0, 0, 0))]
HEAD = [('spine_04', 0, (0, 130, 0), (0, 0, 0)), ('neck_01', 0, (0, 20, 0), (0, 0, 0)), ('head', 1, (0, 10, 0), (0, 0, 0)), ('FACIAL_C_FacialRoot', 2, (0, 4, 2), (0, 0, 0)), ('FACIAL_C_Jaw', 3, (0, 0, 2), (0, 0, 0)), ('FACIAL_L_Eye', 3, (3, 5, 8), (0, 0, 0))]


def box(lo, hi):
    p = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]; return p, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def write(path, joints, mesh, p, faces, weights, axes, jaw=None):
    s = dna.FileStream(str(path), dna.FileStream.AccessMode_Write, dna.FileStream.OpenMode_Binary); w = dna.BinaryStreamWriter(s); c = dna.CoordinateSystem(); c.x, c.y, c.z = axes
    w.setName('stand-in'); w.setTranslationUnit(dna.TranslationUnit_cm); w.setRotationUnit(dna.RotationUnit_degrees); w.setCoordinateSystem(c); w.setLODCount(1); w.setMeshName(0, mesh); w.setMeshIndices(0, [0]); w.setLODMeshMapping(0, 0)
    for i, j in enumerate(joints): w.setJointName(i, j[0])
    w.setJointHierarchy([j[1] for j in joints]); w.setNeutralJointTranslations([list(map(float, j[2])) for j in joints]); w.setNeutralJointRotations([list(map(float, j[3])) for j in joints]); w.setJointIndices(0, list(range(len(joints)))); w.setLODJointMapping(0, 0)
    w.setVertexPositions(0, [list(map(float, q)) for q in p]); w.setVertexTextureCoordinates(0, [[0., 0.], [1., 0.], [1., 1.], [0., 1.]]); w.setVertexNormals(0, [[0., 0., 1.]]); lay, idx = [], []
    for f in faces: idx.append([len(lay) + k for k in range(len(f))]); lay += [[v, k % 4, 0] for k, v in enumerate(f)]
    w.setVertexLayouts(0, lay)
    for i, f in enumerate(idx): w.setFaceVertexLayoutIndices(0, i, f)
    w.setMaximumInfluencePerVertex(0, 2)
    for i, q in enumerate(weights): w.setSkinWeightsValues(0, i, list(map(float, q.values()))); w.setSkinWeightsJointIndices(0, i, [next(k for k, j in enumerate(joints) if j[0] == n) for n in q])
    if jaw is not None: w.setRawControlName(0, 'CTRL_expressions.jawOpen'); w.setJointRowCount(len(joints) * 9); w.setJointColumnCount(1); w.setJointGroupLODs(0, [1]); w.setJointGroupInputIndices(0, [0]); w.setJointGroupOutputIndices(0, [jaw * 9 + 3]); w.setJointGroupValues(0, [25.]); w.setJointGroupJointIndices(0, [jaw])
    w.write(); assert dna.Status.isOk(), dna.Status.get().message


def main():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); front, left, up, right = dna.Direction_front, dna.Direction_left, dna.Direction_up, dna.Direction_right; d = t / 'src'; d.mkdir()
        # the body the way Unreal writes it (x to the front, y to the right, z up), the head the way Maya does (x to the left, y up, z to the front)
        p, f = box((-12, -20, 0), (12, 20, 150)); write(d / 'body.dna', BODY, 'body_lod0_mesh', p, f, [{'upperarm_correctiveRoot_l': .6, 'upperarm_l': .4} if q[1] < 0 and q[2] > 100 else {'pelvis': 1} for q in p], (front, right, up))
        q, g = box((-8, 150, -9), (8, 176, 11)); chin = [k for k, v in enumerate(q) if v[1] == 150 and v[2] == 11]; write(d / 'head.dna', HEAD, 'head_lod0_mesh', q, g, [{'FACIAL_C_Jaw': 1} if k in chin else {'head': 1} for k in range(8)], (left, up, front), 4)
        for n, c in (('Head_BaseColor', (.8, .5, .4, 1)), ('Head_Normal', (.5, .5, 1, 1)), ('Body_BaseColor', (.7, .5, .4, 1))): i = bpy.data.images.new(n, 64, 64); i.pixels[:] = list(c) * 4096; i.filepath_raw = str(d / f'{n}.png'); i.file_format = 'PNG'; i.save()
        with zipfile.ZipFile(t / 'export.zip', 'w') as z: [z.write(k, k.name) for k in d.iterdir()]
        sys.argv = ['x', str(t / 'export.zip'), '--name', 'standin', '--out', str(t / 'out'), '--tex', '32']; mh.main(); o = t / 'out/standin'; r = json.loads((o / 'report.json').read_text())
        rig = next(x for x in bpy.data.objects if x.type == 'ARMATURE'); body, head = bpy.data.objects['body_lod0_mesh'], bpy.data.objects['head_lod0_mesh']; at = lambda n: np.array(rig.data.bones[n].head_local)      # noqa: E731
        assert {b.name for b in rig.data.bones} == {'root', 'pelvis', 'spine_01', 'spine_04', 'neck_01', 'head', 'clavicle_l', 'upperarm_l', 'hand_l', 'index_01_l', 'thigh_l', 'foot_l', 'FACIAL_L_Eye'}, 'only joints a game animates'
        assert rig.data.bones['FACIAL_L_Eye'].parent.name == 'head' and rig.data.bones['hand_l'].parent.name == 'upperarm_l', 'parents skip what was left out'
        z = np.array([v.co for v in head.data.vertices]); b = np.array([v.co for v in body.data.vertices]); assert abs(z[:, 2].max() - 1.76) < 1e-5 and abs(b[:, 2].min()) < 1e-5, 'metres, standing on the floor'
        assert at('hand_l')[0] > .4 and at('FACIAL_L_Eye')[0] > 0 and z[:, 1].min() < -.10, 'left is left and the face looks forward, from both kinds of file'
        # where the turned collarbone carries the arm, worked out a second way
        loc = lambda k: Matrix.Translation(Vector(BODY[k][2])) @ Euler([np.radians(a) for a in BODY[k][3]], 'XYZ').to_matrix().to_4x4(); m = loc(0) @ loc(1) @ loc(2) @ loc(3) @ loc(6) @ loc(7); e = m.translation; assert np.allclose(at('upperarm_l'), (-e.y / 100, -e.x / 100, e.z / 100), atol=1e-4), 'turned joints'      # noqa: E731
        names = {g.index: g.name for g in body.vertex_groups}; assert set(names.values()) == {'pelvis', 'upperarm_l'} and all(abs(sum(g.weight for g in v.groups) - 1) < 1e-5 for v in body.data.vertices), 'skin of a helper joint goes to the arm'
        for ob in (body, head): out = [q.normal.dot(q.center - sum((v.co for v in ob.data.vertices), Vector()) / 8) for q in ob.data.polygons]; assert min(out) > 0, f'{ob.name} is right side out'
        k = head.data.shape_keys.key_blocks; mv = np.array([k['jaw'].data[i].co - k['Basis'].data[i].co for i in range(8)]); assert all(mv[i][2] < -.01 for i in chin) and np.abs(np.delete(mv, chin, 0)).max() < 1e-6, 'the jaw drops the chin and nothing else'
        assert r['textures']['skin base color'] == 'Head_BaseColor.png' and r['textures']['body base color'] == 'Body_BaseColor.png' and 'skin normal' in r['textures'], r['textures']
        raw = (o / 'standin.glb').read_bytes(); j = json.loads(raw[20:20 + struct.unpack('<I', raw[12:16])[0]]); assert len(j['skins'][0]['joints']) == 13 and len(j['images']) == 3 and 'jaw' in next(x for x in j['meshes'] if 'extras' in x)['extras']['targetNames'], 'the game file holds skeleton, pictures and faces'
        print('ok: axes, size, skeleton, skin, face, pictures and the game file are right')


if __name__ == '__main__': main()
