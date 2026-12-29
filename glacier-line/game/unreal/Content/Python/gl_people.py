"""Step 5, people. Two ways:
1. Whoever has a figure with bones, people/<who>.fbx (tool/PEOPLE.md, section 3), becomes /Game/World/People/SK_<who>: GlPerson.cpp moves the bones. `living` does that, with materials of their own (PERSON).
2. The driver and the passengers of ../../unreal/people.zip (GLB files) become models like all others, frozen in one pose. This is all the rest of the file, and what is drawn as long as somebody has no figure.
A GLB is taken apart here: the pictures and the materials go the way of the looks, the shape is written as a .glm file for the importer of the C++ part, so nothing
depends on how the importer of the engine names, turns and colours things. Only if that fails the engine imports a cleaned GLB itself (second_way).
The people in the GLB files look along -y; here they are turned by half a turn, because all models of the game look along +y (DESIGN, section 2).
Names: people/driver, people/p00 ... -> /Game/World/Models/people/SM_people_driver, SM_people_p00 ..."""
import json
import os
import shutil
import struct
import zipfile
from array import array
from operator import sub

import unreal

import gl_looks
import gl_models
import gl_pictures
from gl_base import *

FOLDER = os.path.join(SAVED, 'People')
PAGE = 'float4 a=T0.SampleGrad(Material.Wrap_WorldGroupSettings,UV0,DDX(UV0),DDY(UV0));Metallic=0.0;Roughness=Rough;Specular=Shine;'
BASE = [['Metallic', 1], ['Roughness', 1], ['Specular', 1]]


def parent(name, kind, code, inputs, params, textures, more=()):
    return dict(name=name, kind=kind, two_sided=True, nanite=True, inputs=inputs, params=[['Rough', 'F', [.8]], ['Shine', 'F', [.5]]] + params, textures=textures, outputs=BASE + list(more), code=code, lift='')


PARENTS = [parent('M_people_cloth', 'opaque', PAGE + 'return a.rgb;', ['UV0'], [], [['T0', 'missing_colour', 'color']]),
           parent('M_people_cut', 'cut', PAGE + 'Opacity=a.a;return a.rgb;', ['UV0'], [], [['T0', 'missing_colour', 'color']], [['Opacity', 1]]),          # eyes, brows, lashes: the picture says where there is nothing
           parent('M_people_skin', 'skin', PAGE + 'Opacity=1.0;return a.rgb;', ['UV0'], [], [['T0', 'missing_colour', 'color']], [['Opacity', 1]]),       # the light goes in and comes out again beside it
           parent('M_people_plain', 'opaque', 'Metallic=Metal;Roughness=Rough;Specular=Shine;return float3(UV1.x,UV1.y,UV2.x);', ['UV1', 'UV2'], [['Metal', 'F', [0.]]], [])]      # hair, glasses, buttons: a colour in every corner


# ------------------------------------------------------------------ reading a GLB
class Part: """triangles with one material: slot, rough, metal, picture (its name or None), holes (the picture says where there is nothing), points, directions, uv and colours column by column, corners"""


def take_apart(b, name):
    """(parts, pictures {key: (ending, bytes)}) of a GLB, turned so that the person looks along +y, up is +z, in metres"""
    if b[:4] != b'glTF': raise RuntimeError(f'{name} is no GLB file')
    n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); B = b[28 + n:]; views, A, out, pics = J['bufferViews'], J['accessors'], [], {}
    if len(J['meshes']) != 1 or any(k in J['nodes'][0] for k in ('translation', 'rotation', 'scale', 'matrix')): raise RuntimeError(f'{name} is not made of one mesh in its own place')

    def numbers(i):
        a = A[i]; v = views[a['bufferView']]; w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; t = {5121: 'B', 5123: 'H', 5125: 'I', 5126: 'f'}[a['componentType']]; x = array(t)
        if v.get('byteStride', w * x.itemsize) != w * x.itemsize: raise RuntimeError(f'{name}: numbers with gaps between them')
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0); x.frombytes(B[o:o + a['count'] * w * x.itemsize]); return x, w, {'B': 255., 'H': 65535.}.get(t, 1.)

    def image(i):                                         # whole and half figures share pictures: the same name with another content must not meet
        m = J['images'][J['textures'][i]['source']]; v = views[m['bufferView']]; o = v.get('byteOffset', 0); d = bytes(B[o:o + v['byteLength']]); key = f"people_{m['name']}_{md5(d)[:6]}"
        pics[key] = ('png' if d[:4] == b'\x89PNG' else 'jpg', d); return key

    for p in J['meshes'][0]['primitives']:
        q, m, at = Part(), J['materials'][p['material']], p['attributes']; r = m.get('pbrMetallicRoughness', {}); t = r.get('baseColorTexture')
        q.slot, q.rough, q.metal, q.picture, q.holes = m['name'], r.get('roughnessFactor', 1), r.get('metallicFactor', 1), image(t['index']) if t else None, m.get('alphaMode', 'OPAQUE') != 'OPAQUE'
        g = numbers(at['POSITION'])[0]; h = numbers(at['NORMAL'])[0]; minus = lambda x: [-v for v in x]
        q.points, q.directions = [minus(g[0::3]), list(g[2::3]), list(g[1::3])], [minus(h[0::3]), list(h[2::3]), list(h[1::3])]                          # x, y up, z ahead -> x right, y ahead, z up
        u = numbers(at['TEXCOORD_0'])[0]; q.uv = [list(u[0::2]), list(u[1::2])]; c, w, k = numbers(at['COLOR_0']) if 'COLOR_0' in at else (array('f', [1.] * len(q.uv[0]) * 3), 3, 1.)
        q.colours = [[v / k for v in c[j::w]] for j in range(3)]; q.corners = numbers(p['indices'])[0]; out.append(q)
    return out, pics


# ------------------------------------------------------------------ writing the shape: the format of DESIGN, section 3, without numpy (reference: tool/glm.py)
def planes(col, size): b = array('I', col).tobytes(); return b''.join(b[k::4] for k in range(size))


def pack(columns):
    """(bytes per number, stream): differences, zigzag, column by column, byte by byte"""
    C = [[(d << 1) ^ (d >> 63) for d in map(sub, c, [0] + c[:-1])] for c in columns]; size = max(1, (max(map(max, C)).bit_length() + 7) // 8); return size, b''.join(planes(c, size) for c in C)


def octahedron(D, m):
    X, Y = [], []
    for x, y, z in zip(*D):
        s = abs(x) + abs(y) + abs(z) or 1.; x /= s; y /= s
        if z < 0: x, y = (1 - abs(y)) * (1 if x >= 0 else -1), (1 - abs(x)) * (1 if y >= 0 else -1)
        X.append(round(x * m)); Y.append(round(y * m))
    return [X, Y]


def write_glm(path, name, parts):
    """channels: u, 1 - v, red, green, blue. The colours ride in the second and third set of picture coordinates, because those reach the material as they are"""
    import lzma
    step, m, steps = .0001, 2047, [1 / 16384., 1 / 16384., 1 / 1023., 1 / 1023., 1 / 1023.]; new, code, order, sizes, first = {}, [], [], [], 0
    for k, q in enumerate(parts):
        for i in q.corners:                               # corners in the order of their first use: then most numbers are small
            j = new.get((k, i)); high = len(new)
            if j is None: new[k, i] = high; order.append(i); code.append(0)
            else: code.append(high - j)
        sizes.append([f'{name}_{q.slot}', first, len(q.corners) // 3]); first += len(q.corners) // 3
    cut, n = [], 0                                        # which places of `order` belong to which part
    for k, q in enumerate(parts): c = len(set(q.corners)); cut.append((q, order[n:n + c])); n += c
    col = lambda f: [f(q)[i] for q, o in cut for i in o]
    P = [col(lambda q, j=j: q.points[j]) for j in range(3)]; lo = [min(c) for c in P]; D = [col(lambda q, j=j: q.directions[j]) for j in range(3)]
    C = [col(lambda q: q.uv[0]), [1 - v for v in col(lambda q: q.uv[1])]] + [col(lambda q, j=j: q.colours[j]) for j in range(3)]; cl = [(min(c) // s) * s for c, s in zip(C, steps)]
    b = max(1, (max(code).bit_length() + 7) // 8); S = [(b, planes(code, b)), pack([[round((v - l) / step) for v in c] for c, l in zip(P, lo)]), pack(octahedron(D, m)), pack([[round((v - l) / s) for v in c] for c, l, s in zip(C, cl, steps)])]
    X = [lzma.compress(s, format=lzma.FORMAT_XZ, filters=[dict(id=lzma.FILTER_LZMA2, preset=2, lc=0, lp=0, pb=0)]) for _, s in S]
    H = json.dumps(dict(nv=len(order), nt=first, lo=lo, step=step, m=m, cl=cl, cs=steps, parts=sizes, size=[len(x) for x in X], bytes=[s for s, _ in S], name=f'people/{name}', lib='people', kind='solid', at=[0, 0, 0]), separators=(',', ':')).encode()
    with open(path + '.new', 'wb') as w: w.write(b'GLM1' + struct.pack('<I', len(H)) + H + b''.join(X))
    os.replace(path + '.new', path)


# ------------------------------------------------------------------ the second way: the importer of the engine
def write_glb(path, name, parts):
    """the same shape as a GLB with nothing in it that can go wrong: no pictures, no materials but their names"""
    V, A, P, B = [], [], [], bytearray()

    def add(col, kind, fmt, target, box=False):
        x = array(fmt, [v for row in zip(*col) for v in row]) if len(col) > 1 else array(fmt, col[0]); b = x.tobytes(); V.append(dict(buffer=0, byteOffset=len(B), byteLength=len(b), target=target)); B.extend(b)
        A.append(dict(bufferView=len(V) - 1, componentType={'f': 5126, 'I': 5125}[fmt], count=len(col[0]), type=kind, **(dict(min=[min(array('f', c)) for c in col], max=[max(array('f', c)) for c in col]) if box else {}))); return len(A) - 1

    back = lambda D: [D[0], D[2], [-v for v in D[1]]]     # x right, y ahead, z up -> x, y up, z towards the eye
    for k, q in enumerate(parts):
        zero = [0.] * len(q.uv[0]); at = dict(POSITION=add(back(q.points), 'VEC3', 'f', 34962, True), NORMAL=add(back(q.directions), 'VEC3', 'f', 34962), TEXCOORD_0=add(q.uv, 'VEC2', 'f', 34962), TEXCOORD_1=add(q.colours[:2], 'VEC2', 'f', 34962), TEXCOORD_2=add([q.colours[2], zero], 'VEC2', 'f', 34962))
        P.append(dict(attributes=at, indices=add([q.corners], 'SCALAR', 'I', 34963), material=k))
    J = json.dumps(dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=name)], meshes=[dict(name=name, primitives=P)], materials=[dict(name=f'{name}_{q.slot}', doubleSided=True) for q in parts], accessors=A, bufferViews=V, buffers=[dict(byteLength=len(B))]), separators=(',', ':')).encode()
    J += b' ' * (-len(J) % 4); B += b'\0' * (-len(B) % 4)
    with open(path, 'wb') as w: w.write(b'glTF' + struct.pack('<III', 2, 28 + len(J) + len(B), len(J)) + b'JSON' + J + struct.pack('<I', len(B)) + b'BIN\0' + B)


def second_way(name, parts):
    asset, folder = model_asset('people/' + name), f'{PEOPLE}/{clean(name)}'; short = asset.rpartition('/')[2]; f = os.path.join(FOLDER, short + '.glb'); write_glb(f, name, parts)
    t = import_task(f, f'{folder}/{short}'); TOOLS.import_asset_tasks([t]); os.remove(f)
    M = [a for a in (unreal.load_asset(str(p)) for p in ASSETS.list_assets(folder, True, False)) if isinstance(a, unreal.StaticMesh)]
    if len(M) != 1: raise RuntimeError(f'the engine made {len(M)} meshes of {name}, one was expected')
    box = M[0].get_bounding_box(); lo, hi = (box.get_editor_property(k) for k in ('min', 'max')); row = lambda j, f: f(f(q.points[j]) for q in parts) * 100; Y = [-row(1, max), -row(1, min)]
    if max(abs(a - b) for a, b in zip((lo.x, lo.y, lo.z, hi.x, hi.y, hi.z), (row(0, min), Y[0], row(2, min), row(0, max), Y[1], row(2, max)))) > 1: raise RuntimeError(f'the engine turned or scaled {name}: it reaches from {lo} to {hi}')
    slots = [str(s.get_editor_property('material_slot_name')) for s in M[0].get_editor_property('static_materials')]; want = [f'{name}_{q.slot}' for q in parts]
    if len(slots) != len(want): raise RuntimeError(f'{name} has {len(slots)} materials, {len(want)} were expected')
    for i, s in enumerate(slots): M[0].set_material(i, unreal.load_asset(look_asset(look_name('people', next((w for w in want if clean(w) == clean(s)), want[i])))))
    E = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); n = E.get_nanite_settings(M[0]); n.set_editor_property('enabled', True); E.set_nanite_settings(M[0], n, True)
    if ASSETS.does_asset_exist(asset): ASSETS.delete_asset(asset)
    a = ASSETS.duplicate_loaded_asset(M[0], asset)
    if not a: raise RuntimeError(f'{asset} could not be made')
    save(a, asset); M = None


# ------------------------------------------------------------------ people with bones: their looks
# Pictures: colour (sRGB; alpha: where there is hair), normal (green down, as Unreal wants it), orm (occlusion, roughness, metal; for skin the blue says how much light goes through). Every number behind the pictures is a parameter
# of the instance and may be set in people/<who>.json: {"slots": {"cloth_1": {"kind": "cloth", "params": {"Fuzz": .8}}}}.
# Outside: 1 with the open sky over the head (GlPerson.cpp, number 7 of the thing that is drawn), so rain only wets who stands in it. Finer things than a picture can hold (pores, threads) are made by formula and fade away before they flicker
PROFILES = dict(skin=dict(surface_albedo=(.911, .338, .272), mean_free_path_color=(1., .089, .072), mean_free_path_distance=2.67, roughness0=.75, roughness1=1.3, lobe_mix=.85),      # measured on real skin; the same numbers that the engine takes for scanned faces
                eye=dict(surface_albedo=(.80, .72, .66), mean_free_path_color=(1., .55, .42), mean_free_path_distance=.9, roughness0=1., roughness1=1., lobe_mix=.5))
FIGURES = os.path.join(GAME, 'people')
TAPS = 'float2 dx=DDX(UV0),dy=DDY(UV0);float dd=max(dot(dx,dx),dot(dy,dy));float w=saturate(Wet)*saturate(Outside);\n'
SKIN = TAPS + """float3 c=T0.SampleGrad(SS,UV0,dx,dy).rgb,n=T1.SampleGrad(SS,UV0,dx,dy).xyz*2.0-1.0,m=T2.SampleGrad(SS,UV0,dx,dy).rgb;
float2 q=UV0*Pores;float close=saturate(1.5-2.5*sqrt(dd)*Pores)*step(1.0,Pores)*step(1e-14,dd);float3 h=float3(0,0,0);
if(close>0.0){float2 i=floor(q);for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){float2 k=i+float2(x,y);float3 r=frac(sin(float3(dot(k,float2(127.1,311.7)),dot(k,float2(269.5,183.3)),dot(k,float2(113.5,271.9))))*43758.5453);float2 d=k+r.xy-q;float s=lerp(6.0,16.0,r.z),e=exp(-s*dot(d,d))*(0.4+0.6*r.y);h+=float3(d*s*e,e);}}
h*=close;float pit=saturate(h.z);
Metallic=0.0;
Roughness=lerp(clamp(m.g*Rough+0.1*pit,0.1,1.0),0.16,0.75*w);
Specular=lerp(Shine*lerp(0.35,1.0,m.r)*(1.0-0.5*pit),0.5,0.6*w);
NormalTS=normalize(float3(n.xy*Relief+h.xy*Pit,max(n.z,0.2)));
Occlusion=m.r;
Opacity=saturate(Soft+(1.0-Soft)*m.b);
return c*Tint*(1.0-0.12*pit)*lerp(1.0,0.93,w);"""
# the line of sight is bent at the cornea and goes on to the flat iris behind it. o: away from the middle of the iris, A: where the eye looks (the surface leans away from that by 0.68 r)
EYE = """float2 dx=DDX(UV0),dy=DDY(UV0),uv=UV0,o=(UV0-float2(IrisU,IrisV))/IrisR;float r=length(o);
if(Deep>0.0&&r<1.0){o=r>1e-4?o/r:float2(1.0,0.0);float s=0.68*r,k=sqrt(1.0-s*s);float3 N=normalize(WN),T=normalize(TW),B=-normalize(BW),a=o.x*T+o.y*B,b=o.x*B-o.y*T,A=k*N-s*a,R=refract(normalize(WR),N,0.7485),d=R*(Deep*(1.0-r*r)/max(-dot(R,A),0.35));
uv+=(o*dot(d,k*a+s*N)+float2(-o.y,o.x)*dot(d,b))*(IrisR/0.585);}
float3 c=T0.SampleGrad(SS,uv,dx,dy).rgb,n=T1.SampleGrad(SS,UV0,dx,dy).xyz*2.0-1.0,m=T2.SampleGrad(SS,UV0,dx,dy).rgb;
Metallic=0.0;
Roughness=clamp(m.g*Rough,0.03,1.0);
Specular=Shine;
NormalTS=normalize(float3(n.xy*Relief,max(n.z,0.2)));
Occlusion=m.r;
Opacity=Soft*smoothstep(0.9,1.15,r);
return c*Tint;"""
CLEAR = """float2 dx=DDX(UV0),dy=DDY(UV0);float4 a=T0.SampleGrad(SS,UV0,dx,dy);float3 n=T1.SampleGrad(SS,UV0,dx,dy).xyz*2.0-1.0,m=T2.SampleGrad(SS,UV0,dx,dy).rgb;
float o=saturate(a.a*Dark);
Metallic=m.b*o;
Roughness=clamp(m.g*Rough,0.03,1.0);
Specular=Shine;
NormalTS=normalize(float3(n.xy*Relief,max(n.z,0.2)));
Opacity=o;
return a.rgb*Tint*o;"""
HAIR = TAPS + """float4 a=T0.SampleGrad(SS,UV0,dx,dy);float3 m=T2.SampleGrad(SS,UV0,dx,dy).rgb;float level=max(0.0,0.5*log2(max(dd,1e-14)*4194304.0));
Metallic=Many;
Roughness=lerp(clamp(m.g*Rough*lerp(0.9,1.1,VC.g),0.15,1.0),0.2,0.7*w);
Specular=lerp(Shine*m.r,0.6,w);
NormalTS=float3(0.0,-1.0,0.0);
Occlusion=m.r*lerp(0.5,1.0,VC.b);
Backlit=Back*m.r*VC.b;
Opacity=saturate(a.a*(1.0+0.2*level));
return a.rgb*Tint*lerp(0.9,1.1,VC.g)*lerp(1.0,0.5,w);"""
CLOTH = TAPS + """float3 c=T0.SampleGrad(SS,UV0,dx,dy).rgb,n=T1.SampleGrad(SS,UV0,dx,dy).xyz*2.0-1.0,m=T2.SampleGrad(SS,UV0,dx,dy).rgb;
float2 q=UV0*Threads,i=floor(q),f=q-i-0.5;float close=saturate(1.4-2.4*sqrt(dd)*Threads)*step(1e-14,dd)*(1.0-m.b),over=frac((i.x+i.y)*0.5)<0.25?1.0:0.0,gap=saturate(2.0*dot(f,f))*close*saturate(Weave);
n.xy=n.xy*Relief+lerp(float2(1.1*f.x,2.0*f.y),float2(2.0*f.x,1.1*f.y),over)*Weave*close;
Metallic=m.b;
Roughness=lerp(clamp(m.g*Rough,0.08,1.0),0.3,0.5*w*(1.0-m.b));
Specular=Shine*lerp(0.5,1.0,m.r);
NormalTS=normalize(float3(n.xy,max(n.z,0.2)));
Occlusion=(1.0-Shade*(1.0-m.r))*(1.0-0.3*gap);
Through=saturate(c*Tint*1.2+0.03);
Cloth=Fuzz*(1.0-m.b)*(1.0-0.9*w);
return c*Tint*(1.0-0.18*gap)*lerp(1.0,0.55,w*(1.0-m.b));"""
THING = TAPS + """float3 c=T0.SampleGrad(SS,UV0,dx,dy).rgb,n=T1.SampleGrad(SS,UV0,dx,dy).xyz*2.0-1.0,m=T2.SampleGrad(SS,UV0,dx,dy).rgb;
Metallic=m.b;
Roughness=lerp(clamp(m.g*Rough,0.04,1.0),0.15,0.5*w);
Specular=Shine;
NormalTS=normalize(float3(n.xy*Relief,max(n.z,0.2)));
Occlusion=m.r;
return c*Tint*lerp(1.0,0.8,w*(1.0-m.b));"""


def person(kind, code, inputs, params, outputs, **more):
    of = dict(T0=['T0', 'missing_colour', 'color'], T1=['T1', 'person_flat', 'numbers'], T2=['T2', 'person_even', 'numbers']); code = code.replace('(SS,', '(Material.Wrap_WorldGroupSettings,')
    P = [[k, 'F', [v]] for k, v in params.items()] + [['Tint', 'C', [1., 1., 1.]]] + ([['Outside', 'P', [0., 7]]] if 'Outside' in code else [])
    return dict(name='M_person_' + kind, kind='person_' + kind, two_sided=False, nanite=False, inputs=inputs, params=P, textures=[of[t] for t in of if t + '.' in code], outputs=BASE + [[n, 3 if n in ('NormalTS', 'Through') else 1] for n in outputs.split()], code=code, lift='', **more)


PERSON = [person('skin', SKIN, ['UV0', 'Wet'], dict(Rough=1., Shine=.38, Relief=1., Pores=700., Pit=.06, Soft=.75), 'NormalTS Occlusion Opacity', profile=PEOPLE + '/SP_skin'),      # Pores: how many of them side by side in the whole width of the picture
          person('eye', EYE, ['UV0', 'WR', 'WN', 'TW', 'BW'], dict(Rough=1., Shine=.33, Relief=.5, Soft=.8, Deep=0., IrisU=.5, IrisV=.5, IrisR=.148), 'NormalTS Occlusion Opacity', profile=PEOPLE + '/SP_eye'),      # one ball with a cornea that stands out and the iris painted on it. Deep: centimetres that the iris really lies behind the middle of the cornea
          person('clear', CLEAR, ['UV0'], dict(Rough=1., Shine=.5, Relief=1., Dark=1.), 'NormalTS Opacity'),                 # glasses (alpha of the colour: 1 the frame, little for the lenses); with Dark 0 only what it mirrors is seen
          person('hair', HAIR, ['UV0', 'VC', 'Wet'], dict(Rough=1., Shine=.4, Many=.35, Back=.6), 'NormalTS Occlusion Backlit Opacity'),      # the root of a lock is at the upper edge of its place in the picture. Colour of the points: green a number for every lock, blue the light that comes in from outside
          person('cloth', CLOTH, ['UV0', 'Wet'], dict(Rough=1., Shine=.4, Relief=1., Fuzz=.45, Weave=.22, Threads=2000., Shade=.55), 'NormalTS Occlusion Through Cloth'),      # Threads: how many of them side by side in the whole width of the picture. Shade: how much of the shade in the picture counts. It was reckoned with the arms held out, so all of it would leave dark stains at the armpits
          person('thing', THING, ['UV0', 'Wet'], dict(Rough=1., Shine=.5, Relief=1.), 'NormalTS Occlusion')]
USUAL = dict(skin=('skin', {}), mouth=('skin', dict(Rough=.7, Pores=0., Soft=.35)), eyes=('eye', {}), lashes=('hair', dict(Shine=.2, Many=.1, Back=.2)), brows=('hair', dict(Shine=.25, Many=.2, Back=.3)), hair=('hair', {}), glasses=('clear', {}), things=('thing', {}),
             **{n: ('clear', dict(Dark=0., Rough=.06, Shine=.35)) for n in ('clear', 'cornea', 'tears')})                   # what is not here (cloth_1 ...) is cloth


def figures():
    """{who: file} of everybody who has a figure with bones"""
    return {os.path.splitext(f)[0]: os.path.join(FIGURES, f) for f in sorted(os.listdir(FIGURES)) if f.lower().endswith('.fbx')} if os.path.isdir(FIGURES) else {}


def figure_asset(who): return f'{PEOPLE}/SK_{clean(who)}'


def told(who):
    """what people/<who>.json says, or nothing"""
    f = os.path.join(FIGURES, who + '.json'); J = read_json(f) if os.path.isfile(f) else {}; return J if isinstance(J, dict) else {}


def slots_of(who, J):
    """{slot: what is known about it}. Without a list the names of the pictures tell it"""
    S = J.get('slots') or sorted({x[len(who) + 1:].rsplit('_', 1)[0] for x in os.listdir(FIGURES) if x.startswith(who + '_') and x.rsplit('.', 1)[0].endswith(('_colour', '_normal', '_orm'))})
    return {k: v if isinstance(v, dict) else {} for k, v in S.items()} if isinstance(S, dict) else {n: {} for n in S}


def picture_of(who, slot, said, part):
    """the file of a picture: as the list says, or by its name"""
    named = said.get('pictures'); named = named.get(part) if isinstance(named, dict) else None; named = named.get('file') if isinstance(named, dict) else named
    return next((f for f in (os.path.join(FIGURES, os.path.basename(n)) for n in ([named] if isinstance(named, str) else []) + [f'{who}_{slot}_{part}.{e}' for e in ('png', 'jpg', 'jpeg')]) if os.path.isfile(f)), None)


def person_look(who, slot, said, J):
    """(instance, pictures) of one slot of a person"""
    kind, usual = USUAL.get(slot.lower(), ('cloth', {})); kind = said.get('kind', kind); M = next((m for m in PERSON if m['kind'] == 'person_' + kind), None); pics, T = [], {}
    if M is None: raise RuntimeError(f'nobody knows the kind {kind} of the slot {slot}')
    for t, part in (('T0', 'colour'), ('T1', 'normal'), ('T2', 'orm')):
        f = picture_of(who, slot, said, part) if any(t == x[0] for x in M['textures']) else None
        if f: key = f'person_{who}_{slot}_{part}'; T[t] = key; pics.append(dict(id=key, srgb=part == 'colour', path=f, format=os.path.splitext(f)[1][1:].lower()))
        elif t == 'T0' and usual.get('Dark') != 0: note(f'person {who}: the slot {slot} has no colour picture, so it is grey')
    v = {k: [x] for k, x in usual.items()}; e = J.get('eyes')
    if kind == 'eye' and isinstance(e, dict) and e.get('iris'): m = e.get('middle', (.5, .5)); v.update(IrisU=[m[0]], IrisV=[1 - m[1]], IrisR=[e['iris']], Deep=[.3])
    if said.get('metres') and kind in ('skin', 'cloth') and 'Pores' not in usual: v['Pores' if kind == 'skin' else 'Threads'] = [round(said['metres'] / (.0009 if kind == 'skin' else .0006))]      # how many metres of the person the whole width of the picture shows
    v.update({k: x if isinstance(x, list) else [x] for k, x in (said.get('params') or {}).items()}); return dict(name=look_name('persons', f'{who}_{slot}'), master=M['name'], params=v, textures=T), pics


def light_inside(name, numbers):
    """how light wanders through skin (or the white of the eye) before it comes out again"""
    asset = f'{PEOPLE}/SP_{name}'; k = md5(numbers)
    if STAMPS.fits(asset, k): return
    a = make(asset, unreal.SubsurfaceProfile, unreal.SubsurfaceProfileFactory()); s = a.get_editor_property('settings')
    for n, v in dict(enable_burley=True, world_unit_scale=.1, tint=(1., 1., 1.), transmission_tint_color=(1., 1., 1.), extinction_scale=1., normal_scale=.08, scattering_distribution=.93, ior=1.55, **numbers).items():
        try: s.set_editor_property(n, unreal.LinearColor(*v, 1.) if isinstance(v, tuple) else v)
        except Exception as e: note(f'the light in {name}: this version does not know {n} ({e}), so it keeps its own number')
    tell(a, settings=s); save(a, asset); STAMPS.set(asset, k)


# ------------------------------------------------------------------ people with bones: their meshes
def switch_importer(new):
    """who reads FBX files: the old importer of the engine or the new one"""
    unreal.SystemLibrary.execute_console_command(None, f'Interchange.FeatureFlags.Import.FBX {int(new)}')


def options(o, values):
    """sets the options that this version knows, and says which one it does not know: one name that was changed must not cost all people"""
    for k, v in values.items():
        try: o.set_editor_property(k, v)
        except Exception as e: note(f'the importer of this version does not know the option {k}, so it keeps its own value ({e})')


def old_importer(file, asset):
    """fixed options, so that nothing depends on what somebody chose last in a window: mesh with bones, nothing else; our own materials; normals from the file, tangents made for the picture as Blender makes them"""
    if not hasattr(unreal, 'FbxFactory'): raise RuntimeError('this version does not have it')
    switch_importer(False); o = unreal.FbxImportUI(); u = unreal
    options(o, dict(automated_import_should_detect_type=False, import_mesh=True, import_as_skeletal=True, original_import_type=u.FBXImportType.FBXIT_SKELETAL_MESH, mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH, import_animations=False, import_materials=False, import_textures=False, create_physics_asset=False, override_full_name=True))
    d = o.get_editor_property('skeletal_mesh_import_data')
    options(d, dict(convert_scene=True, force_front_x_axis=False, convert_scene_unit=True, import_uniform_scale=1., import_translation=u.Vector(0., 0., 0.), import_rotation=u.Rotator(0., 0., 0.), import_morph_targets=True, import_mesh_lods=False, import_meshes_in_bone_hierarchy=True, update_skeleton_reference_pose=False, use_t0_as_ref_pose=False,
                     preserve_smoothing_groups=True, normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, normal_generation_method=u.FBXNormalGenerationMethod.MIKK_T_SPACE, vertex_color_import_option=u.VertexColorImportOption.REPLACE))
    t = import_task(file, asset, unreal.FbxFactory()); t.set_editor_property('options', o); return t


def new_importer(file, asset):
    """the same with the importer that takes the place of the old one"""
    switch_importer(True); t = import_task(file, asset); p = unreal.InterchangeGenericAssetsPipeline(); o = unreal.InterchangePipelineStackOverride()
    for part, values in dict(common_meshes_properties=dict(recompute_normals=False, recompute_tangents=True, use_mikk_t_space=True), mesh_pipeline=dict(import_static_meshes=False, import_skeletal_meshes=True, combine_skeletal_meshes=True, create_physics_asset=False, import_morph_targets=True, build_nanite=False),
                             material_pipeline=dict(import_materials=False), animation_pipeline=dict(import_animations=False)).items():
        options(p.get_editor_property(part), values)
    o.add_pipeline(p); t.set_editor_property('options', o); return t


def compare(mesh, who, known):
    """what is wrong with an imported figure: its height and the places of some bones against data/people.json"""
    b = mesh.get_imported_bounds(); at, size = b.origin, b.box_extent; low, high = at.z - size.z, at.z + size.z; tall = 100 * known.get('height', 1.7); out = []
    if not (-12 < low < 12 and .55 * tall < high < 1.25 * tall): out.append(f'it reaches from {low:.1f} to {high:.1f} cm, a person of {tall:.0f} cm was expected')
    bones, A = known.get('bones') or {}, getattr(unreal, 'AnimPoseExtensions', None)
    if bones and A:
        try:
            pose = A.get_reference_pose(mesh.get_editor_property('skeleton')); have = {str(n).lower(): n for n in A.get_bone_names(pose)}; lost = sorted(set(bones) - set(have)); far = []
            if lost: out.append(f"{len(lost)} bones are missing: {' '.join(lost[:8])}")
            for n in ('pelvis', 'head', 'hand_l', 'hand_r', 'ball_l'):
                if n in bones and n in have: t, w = A.get_ref_bone_pose(pose, have[n], unreal.AnimPoseSpaces.WORLD).translation, bones[n]; far.append((n, [max(abs(t.x - 100 * k * w[0]), abs(t.y + 100 * k * w[1]), abs(t.z - 100 * w[2])) for k in (-1, 1)]))
            k = min((0, 1), key=lambda k: max([e[k] for _, e in far] or [0])); far = [f'{n} {e[k]:.1f} cm' for n, e in far if e[k] > 1]      # it looks along +Y like all people in Unreal, or along -Y like our other models: GlPerson.cpp takes both
            if far: out.append(f"bones beside their places: {', '.join(far)}")
        except Exception as e: note(f'person {who}: the bones could not be compared with people.json ({e})')
    return out


def fewer_triangles(mesh, who):
    """three simpler copies for the distance: from about 7, 16 and 35 metres. The engine compares with the size of the whole box on the screen, and ours is wide (below, *_bounds_extension): 3.49 / distance"""
    try:
        if not unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem).regenerate_lod(mesh, 4): raise RuntimeError('the engine says no')
        L = list(mesh.get_editor_property('lod_info'))
        if not all(isinstance(l, unreal.SkeletalMeshLODInfo) for l in L): raise RuntimeError('the list of its copies looks different in this version')
        for l, s in zip(L, (1., .5, .22, .1)): x = unreal.PerPlatformFloat(); x.set_editor_property('default', s); l.set_editor_property('screen_size', x)
        tell(mesh, lod_info=L)
    except Exception as e: note(f'person {who} has no simpler copies for the distance ({e}): it works, but costs more')


def figure(who, file, known, looks):
    """SK_<who>. The importer of the engine for FBX files is being exchanged: the old one is asked first, then the new one. If both do something wrong, that is said and the last one stays: GlPerson.cpp puts a turned or scaled figure right"""
    asset = figure_asset(who); f = os.path.join(FOLDER, asset.rpartition('/')[2] + '.fbx'); shutil.copyfile(file, f); said, better = [], None      # the file has to carry the name of the asset
    for way in (old_importer, new_importer, None):
        way = way or (better if better is old_importer else None)                                  # the new one made nothing at all: the old one once more, with its faults
        if way is None: break
        for a in (asset, asset + '_Skeleton'):
            if ASSETS.does_asset_exist(a): ASSETS.delete_asset(a)
        try:
            t = way(f, asset); TOOLS.import_asset_tasks([t]); m = imported(t, asset, unreal.SkeletalMesh); S = list(m.get_editor_property('materials')); have = [str(s.get_editor_property('material_slot_name')) for s in S]
            if not S: raise RuntimeError('it has no slots for materials')
        except Exception as e: said.append(f"{way.__name__.replace('_', ' ')}: {e}"); continue
        lost = [n for n in have if n.lower() not in looks]; faults = compare(m, who, known) + ([f"nobody knows the slots {' '.join(lost)}"] if lost else [])
        if faults and way is not better:
            said.append(f"{way.__name__.replace('_', ' ')}: {'; '.join(faults)}"); better = better or way
            if way is old_importer: continue
        for s, n in zip(S, have):
            if n.lower() in looks: s.set_editor_property('material_interface', unreal.load_asset(look_asset(looks[n.lower()])))
        tell(m, materials=S); fewer_triangles(m, who); tell(m, positive_bounds_extension=unreal.Vector(45., 60., 25.), negative_bounds_extension=unreal.Vector(45., 60., 10.))      # arms that point, somebody who bends: the engine only knows the rest pose
        k = m.get_editor_property('skeleton')
        if k: save(k, str(k.get_path_name()).split('.')[0])
        save(m, asset); os.remove(f)
        if said: note(f"person {who}: {' | '.join(said)}")
        return
    raise RuntimeError(' | '.join(said))


def whole(masters):
    """are these parents there and made of their present texts? "looks again" forgets them too, and then they have to be made although every person is up to date"""
    return all(saved(look_asset(m['name'])) and STAMPS.get(look_asset(m['name'])) for m in masters)


def living():
    """everybody who has a figure with bones"""
    F = figures(); sizes = os.path.join(GAME, 'data', 'people.json'); known = read_json(sizes) if F and os.path.isfile(sizes) else {}; K, I, P = {}, [], []
    for who, f in F.items():                              # quick: who has not changed since the last time is not even opened
        near = sorted(x for x in os.listdir(FIGURES) if x == who + '.json' or x.startswith(who + '_')); K[who] = '1 ' + md5([gl_looks.VERSION, PERSON, USUAL]) + ' ' + md5([[x, os.path.getsize(os.path.join(FIGURES, x)), int(os.path.getmtime(os.path.join(FIGURES, x)))] for x in [os.path.basename(f)] + near])
    todo = [w for w in F if not STAMPS.fits(figure_asset(w), K[w])]; page()['ready'] += len(F) - len(todo)
    if not todo and (not F or whole(PERSON)): return
    os.makedirs(FOLDER, exist_ok=True); looks, was = {}, (page()['made'], page()['ready'])
    for key, rgb in (('person_flat', (128, 128, 255, 255)), ('person_even', (255, 153, 0, 255))):          # no picture: smooth, open, rather rough, no metal
        f = os.path.join(FOLDER, key + '.png'); P.append(dict(id=key, srgb=False, path=f, format='png'))
        with open(f, 'wb') as w: w.write(gl_pictures.plain_png(rgb))
    for who in todo:
        with care(f'looks of person {who}'):
            J = told(who); looks[who] = {}
            for slot, said in slots_of(who, J).items(): i, p = person_look(who, slot, said, J); I.append(i); P += p; looks[who][slot.lower()] = i['name']
    for n, v in PROFILES.items():
        with care(f'the light in {n}'): light_inside(n, v)
    gl_pictures.bring(gl_pictures.stand_ins() + P, 'pictures of the living people'); gl_looks.build(PERSON, I, P, 'looks of the living people'); page()['made'], page()['ready'] = was          # counts people, not their pictures
    with Progress('people with bones', len(todo)) as bar:
        for who in todo:
            a = figure_asset(who)
            if not left_out(f'person {who}', a, K[who], 'people'):
                with care(f'person {who}'), daring({a: K[who]}): figure(who, F[who], known.get(who, {}), looks.get(who, {})); STAMPS.set(a, K[who]); page()['made'] += 1
            bar.step(who); tidy()
    STAMPS.save()


# ------------------------------------------------------------------ everything
def look(name, q):
    """the instance of one slot"""
    s = q.slot.lower(); v = dict(Rough=[max(q.rough, .05)]); kind = 'plain' if not q.picture else 'cut' if q.holes else 'skin' if s.endswith('_skin') else 'cloth'
    if kind in ('plain', 'cloth'): v['Outdoors'] = [0.]   # they sit inside: no rain. The other two do not get wet at all
    if kind == 'plain': v['Metal'] = [q.metal]
    if 'hair' in s: v['Shine'] = [.3]
    return dict(name=look_name('people', f'{name}_{q.slot}'), master='M_people_' + kind, params=v, textures={'T0': q.picture} if q.picture else {})


def run():
    living()
    if not os.path.isfile(PEOPLE_ZIP): raise RuntimeError(f'{PEOPLE_ZIP} is missing')
    all_, k = people_list(), f'{gl_models.MAKER} {md5(PEOPLE_ZIP)} {md5([gl_looks.VERSION, PARENTS])[:8]}'; N = [(n, inside) for n, inside in all_ if not STAMPS.fits(model_asset('people/' + n), k)]; page()['ready'] += len(all_) - len(N); os.makedirs(FOLDER, exist_ok=True)
    if not N and whole(PARENTS): return
    I, F, P, was = [], [], {}, (page()['made'], page()['ready'])
    with zipfile.ZipFile(PEOPLE_ZIP) as z:
        with Progress('unpacking people', len(N)) as bar:
            for n, inside in N:
                with care(f'person {n}'):
                    parts, pics = take_apart(z.read(inside), n)
                    for key, (e, d) in pics.items():
                        f = os.path.join(FOLDER, clean(key) + '.' + e); P[key] = dict(id=key, srgb=True, path=f, format=e)
                        with open(f, 'wb') as w: w.write(d)
                    f = os.path.join(FOLDER, n + '.glm'); write_glm(f, n, parts); I += [look(n, q) for q in parts]; F.append((n, inside, f))
                parts = pics = None; bar.step(n)
        P = list(P.values()); gl_pictures.bring(gl_pictures.stand_ins() + P, 'pictures of the people'); gl_looks.build(PARENTS, I, P, 'looks of the people'); before = list(page()['errors'])
        with care('people'): gl_models.bring([('people/' + n, f) for n, _, f in F], 'people', 4)
        for n, inside, f in F:
            a = model_asset('people/' + n); mark = f'{PEOPLE}/{n}'
            if saved(a) and STAMPS.get(a): continue
            if stops(mark, k): wrong(f'the importer of the engine ended the whole program with person {n}, so it is left out. "people again" tries it once more (README)'); continue
            with care(f'person {n}, second way') as c, daring({mark: k}): second_way(n, take_apart(z.read(inside), n)[0])
            if c.ok: page()['errors'][:] = [e for e in page()['errors'] if e in before or f'people/{n} ' not in e]; note(f'person {n} came through the importer of the engine')
            tidy()
    for n, _, f in F:
        if saved(model_asset('people/' + n)): STAMPS.set(model_asset('people/' + n), k); os.remove(f)
    page()['made'], page()['ready'] = was[0] + sum(saved(model_asset('people/' + n)) for n, _ in N), was[1]; STAMPS.save()          # counts people, not their pictures
