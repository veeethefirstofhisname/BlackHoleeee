"""Measure and annotate the Nightglass Kestrel combat clips (MIT, (c) 2026 Kevin Ngo).

usage: kestrel_study.py <path to dist/blender/Kestrel-dummy.blend> [--data]
Reads the exported Blender scenes, samples every frame, and writes docs/research/frame_01..12.jpg, sheet.jpg and measurements.json.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs' / 'research'
W, H = 900, 900
CLIPS = {'greatsword': ('01  Falling Star', 'greatsword', [49, 90, 110, 159]), 'spear': ('02  Needle Rain', 'spear', [50, 65, 148]), 'daggers': ('03  Crosswind', 'dagger_r', [43, 88, 126, 149]), 'hammer': ('04  Anvil Break', 'hammer', [47, 138]), 'bow': ('05  Skyfall', 'arrow_1', [50, 146])}
PICK = [('greatsword', 36, 'Load', 'Hips slide back and the chest winds past them before anything goes forward.'), ('greatsword', 49, 'Contact: thrust', 'The front foot is planted before the point lands; the arm is the last thing to extend.'),
        ('greatsword', 76, 'Turn', 'The pelvis is already round; chest and blade are still arriving.'), ('greatsword', 140, 'Apex', 'The highest hips of the clip are saved for the frame before the heaviest cut.'),
        ('greatsword', 159, 'Contact: cleave', 'Weight arrives with the blade: the hips fall through the hit rather than after it.'), ('greatsword', 176, 'Hold', 'The pose settles low and stays there. The stillness is what sells the weight.'),
        ('spear', 50, 'Contact: jab', 'A short clean line. Little body turn, so the next jab can follow at once.'), ('spear', 148, 'Contact: sweep', 'The long shaft makes the tip fast without a fast body.'),
        ('daggers', 88, 'Contact: turning cut', 'The turn lands as it cuts: the lowest foot is already back at floor height.'), ('daggers', 149, 'Contact: low cross', 'Both blades end low and wide: a clear full stop.'),
        ('hammer', 122, 'Load', 'The head trails far behind the hands: the lag shows its mass.'), ('hammer', 138, 'Contact: slam', 'Hands, head and hips all bottom out together.')]


def font(size, bold=False):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def scene_of(clip):
    s = bpy.data.scenes[CLIPS[clip][0]]
    bpy.context.window.scene = s
    rig = next(o for o in s.objects if o.type == 'ARMATURE')
    wp = next(o for o in s.objects if o.type == 'MESH' and o.name.startswith('Weapon'))
    return s, rig, wp


def tip_vertex(s, rig, wp, bone):
    """The weapon point furthest from the hand in rest pose, followed through its bone."""
    b = rig.data.bones[bone]
    inv = b.matrix_local.inverted()
    M = rig.matrix_world.inverted() @ wp.matrix_world
    g = wp.vertex_groups.get(bone)
    P = [inv @ (M @ v.co) for v in wp.data.vertices if g is None or any(q.group == g.index and q.weight > .5 for q in v.groups)] or [inv @ (M @ v.co) for v in wp.data.vertices]
    return max(P, key=lambda p: p.length)


def sample(clip):
    s, rig, wp = scene_of(clip)
    bone = CLIPS[clip][1]
    tip = tip_vertex(s, rig, wp, bone)
    r = dict(tip=[], hip=[], pel=[], che=[], foot=[])
    for f in range(241):
        s.frame_set(f)
        P, M = rig.pose.bones, rig.matrix_world
        yaw = lambda n: math.atan2(*(M.to_3x3() @ P[n].matrix.to_3x3().col[0]).xy[::-1])
        r['tip'].append((M @ (P[bone].matrix @ tip))[:]), r['hip'].append((M @ P['pelvis'].head).z), r['pel'].append(yaw('pelvis')), r['che'].append(yaw('chest'))
        r['foot'].append(min((M @ P['ball_l'].head).z, (M @ P['ball_r'].head).z))
    r = {k: np.array(v) for k, v in r.items()}
    r['pel'], r['che'] = np.degrees(np.unwrap(r['pel'])), np.degrees(np.unwrap(r['che']))
    r['speed'] = np.r_[0, np.linalg.norm(np.diff(r['tip'], axis=0), axis=1) * 60]
    return r


def findings(clip, r):
    out = []
    rate = lambda a: np.abs(np.gradient(a))
    for h in CLIPS[clip][2]:
        a, b = max(0, h - 14), min(240, h + 10)
        pk = a + int(np.argmax(r['speed'][a:b]))
        k = np.arange(-10, 11)
        c = [np.corrcoef(rate(r['pel'])[a:b], np.interp(np.arange(a, b) + j, np.arange(241), rate(r['che'])))[0, 1] for j in k]
        after = r['speed'][h:h + 40]
        out.append(dict(contact=h, peak_speed_frame=pk, peak_speed=round(float(r['speed'][pk]), 1), speed_at_contact=round(float(r['speed'][h]), 1), pelvis_leads_chest_by=int(k[int(np.nanargmax(c))]), hip_at_contact=round(float(r['hip'][h]), 3), hip_highest_before=round(float(r['hip'][max(0, h - 25):h].max()), 3), frames_until_tip_is_slow=int(np.argmax(after < .12 * r['speed'][pk])) if (after < .12 * r['speed'][pk]).any() else None))
    return out


def draw(i, clip, f, label, note, r):
    s, rig, wp = scene_of(clip)
    s.frame_set(f)
    s.render.engine = 'CYCLES'
    s.cycles.device, s.cycles.samples, s.cycles.use_denoising = 'CPU', 20, True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, 100
    s.render.image_settings.file_format = 'PNG'
    cam = s.camera
    q = rig.matrix_world @ rig.pose.bones['pelvis'].head
    near = r['tip'][max(0, f - 12):f + 5]
    far = max(1.35, float(np.max(np.linalg.norm(near[:, :2] - np.array(q.xy), axis=1))) * .92)
    cam.data.lens = 50
    cam.location = (q.x + 3.1 * far / 1.1, q.y - 4.3 * far / 1.1, 1.35)
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = (Vector((q.x, q.y, .95)) - cam.location).to_track_quat('-Z', 'Y')
    if cam.animation_data:
        cam.animation_data_clear()
    p = OUT / f'_{i}.png'
    s.render.filepath = str(p)
    bpy.ops.render.render(write_still=True, scene=s.name)
    im = Image.open(p).convert('RGB')
    p.unlink()
    d = ImageDraw.Draw(im, 'RGBA')
    pr = lambda v: (lambda c: (c.x * W, (1 - c.y) * H))(world_to_camera_view(s, cam, Vector(v)))
    pts = [pr(r['tip'][k]) for k in range(max(0, f - 16), min(240, f + 7))]
    n0 = max(0, f - 16)
    for k in range(1, len(pts)):
        now = n0 + k
        v = min(1, r['speed'][now] / max(r['speed'].max(), 1e-6))
        d.line([pts[k - 1], pts[k]], fill=(255, int(210 - 150 * v), 60, 255 if now <= f else 90), width=int(3 + 6 * v))
    for k, q2 in enumerate(pts):
        if (n0 + k - f) % 4 == 0:
            e = 5 if n0 + k != f else 10
            d.ellipse([q2[0] - e, q2[1] - e, q2[0] + e, q2[1] + e], fill=(255, 255, 255, 235) if n0 + k != f else (230, 50, 30, 255))
    y = pr((*(rig.matrix_world @ rig.pose.bones['pelvis'].head)[:],))
    d.line([(y[0] - 70, y[1]), (y[0] + 70, y[1])], fill=(90, 200, 255, 255), width=3)
    d.text((y[0] + 76, y[1] - 11), f"hips {r['hip'][f]:.2f} m", font=font(18, True), fill=(150, 225, 255, 255))
    d.rectangle([0, 0, W, 78], fill=(16, 13, 12, 215)), d.rectangle([0, H - 104, W, H], fill=(16, 13, 12, 215))
    d.text((22, 12), f'{i:02d}  {label}', font=font(27, True), fill='#fff1d6')
    d.text((22, 47), f'{CLIPS[clip][0][4:]}  ({clip})   frame {f} of 240 at 60 fps', font=font(17), fill='#d8c8a6')
    d.text((22, H - 94), f"tip {r['speed'][f]:.1f} m/s     chest ahead of pelvis {r['che'][f] - r['pel'][f] - (r['che'][0] - r['pel'][0]):+.0f} deg     lowest foot {max(0, r['foot'][f]) * 100:.0f} cm", font=font(19, True), fill='#ffcf8a')
    words, line, yy = note.split(), '', H - 64
    for w in words:
        if d.textlength(line + w, font=font(19)) > W - 44:
            d.text((22, yy), line, font=font(19), fill='#f3e8d2')
            yy, line = yy + 25, ''
        line += w + ' '
    d.text((22, yy), line, font=font(19), fill='#f3e8d2')
    im.save(OUT / f'frame_{i:02d}.jpg', quality=88)
    print('frame', i, clip, f, flush=True)
    return im


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
    R = {c: sample(c) for c in CLIPS}
    data = {c: findings(c, r) for c, r in R.items()}
    (OUT / 'measurements.json').write_text(json.dumps(data, indent=1))
    for c, L in data.items():
        for q in L:
            print(c, q)
    if '--data' not in sys.argv:
        only = [int(a[2:]) for a in sys.argv if a.startswith('--') and a[2:].isdigit()]          # --9 redraws one frame
        ims = [draw(i + 1, *p, R[p[0]]) if not only or i + 1 in only else Image.open(OUT / f'frame_{i + 1:02d}.jpg') for i, p in enumerate(PICK)]
        s = Image.new('RGB', (4 * 450, 3 * 450))
        for i, im in enumerate(ims):
            s.paste(im.resize((450, 450), Image.LANCZOS), (i % 4 * 450, i // 4 * 450))
        s.save(OUT / 'sheet.jpg', quality=88)
