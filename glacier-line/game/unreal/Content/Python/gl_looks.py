"""Step 3, looks: the materials. Every master of looks/materials.json becomes one Custom node with its text, its raw inputs, parameters and pictures
(DESIGN, section 5); every instance only carries numbers and pictures. The people use the same way with their own small texts (gl_people.py)."""
import glob
import os
import re

import unreal

from gl_base import *
from gl_pictures import STAND_IN

VERSION = 3                                               # a new number makes all materials again
SCALARS = dict(Time=0., Wet=0., Wind=.2, WindHeading=0., Snow=0., Dark=0.)                  # of MPC_Valley, with their values in the editor
VECTORS = {**{f'Wave{k}': (0., 0., 1., 0.) for k in range(8)}, 'LakeEye': (0., 0., 0., 0.), **{f'HullA{k}': (0., 0., 0., -1.) for k in range(10)}, **{f'HullB{k}': (0., 1., 0., 0.) for k in range(10)}}
MPC = LOOKS + '/MPC_Valley'
B, S, P, L = unreal.BlendMode, unreal.MaterialShadingModel, unreal.MaterialProperty, unreal.TranslucencyLightingMode
# kind: blend, shading model, two sided (None: as the file says), where Opacity goes, further settings. `cut` and `skin` are for the people that sit frozen, person_... for those with bones (gl_people.py)
KIND = dict(
    opaque=(B.BLEND_OPAQUE, S.MSM_DEFAULT_LIT, None, None, {}),
    coat=(B.BLEND_OPAQUE, S.MSM_CLEAR_COAT, None, None, {}),
    masked=(B.BLEND_MASKED, S.MSM_TWO_SIDED_FOLIAGE, True, P.MP_OPACITY_MASK, dict(opacity_mask_clip_value=.5)),
    soft=(B.BLEND_MASKED, S.MSM_TWO_SIDED_FOLIAGE, True, P.MP_OPACITY_MASK, dict(opacity_mask_clip_value=.3333, dither_opacity_mask=True)),      # cobwebs and dust: half there
    foliage=(B.BLEND_OPAQUE, S.MSM_TWO_SIDED_FOLIAGE, True, None, {}),
    glass=(B.BLEND_TRANSLUCENT, S.MSM_DEFAULT_LIT, True, P.MP_OPACITY, dict(translucency_lighting_mode=L.TLM_SURFACE_PER_PIXEL_LIGHTING)),
    water=(B.BLEND_OPAQUE, S.MSM_SINGLE_LAYER_WATER, False, P.MP_OPACITY, {}),
    fall=(B.BLEND_MASKED, S.MSM_TWO_SIDED_FOLIAGE, True, P.MP_OPACITY_MASK, dict(dither_opacity_mask=True)),
    spray=(B.BLEND_TRANSLUCENT, S.MSM_DEFAULT_LIT, True, P.MP_OPACITY, dict(translucency_lighting_mode=L.TLM_VOLUMETRIC_NON_DIRECTIONAL)),
    sky=(B.BLEND_OPAQUE, S.MSM_UNLIT, True, None, dict(is_sky=True)),
    cloud=(B.BLEND_ADDITIVE, S.MSM_DEFAULT_LIT, False, None, dict(material_domain=unreal.MaterialDomain.MD_VOLUME, used_with_volumetric_cloud=True)),      # the colour is the albedo, Through the extinction per metre
    cut=(B.BLEND_MASKED, S.MSM_DEFAULT_LIT, True, P.MP_OPACITY_MASK, dict(opacity_mask_clip_value=.5)),
    skin=(B.BLEND_OPAQUE, S.MSM_SUBSURFACE_PROFILE, None, P.MP_OPACITY, {}),
    person_skin=(B.BLEND_OPAQUE, S.MSM_SUBSURFACE_PROFILE, False, P.MP_OPACITY, {}),
    person_eye=(B.BLEND_OPAQUE, S.MSM_SUBSURFACE_PROFILE, False, P.MP_OPACITY, {}),
    person_clear=(B.BLEND_ALPHA_COMPOSITE, S.MSM_DEFAULT_LIT, False, P.MP_OPACITY, dict(translucency_lighting_mode=L.TLM_SURFACE_PER_PIXEL_LIGHTING)),      # only what it mirrors is added to what lies behind it
    person_hair=(B.BLEND_MASKED, S.MSM_HAIR, True, P.MP_OPACITY_MASK, dict(opacity_mask_clip_value=.3333, dither_opacity_mask=True)),
    person_cloth=(B.BLEND_OPAQUE, S.MSM_CLOTH, True, None, {}),
    person_thing=(B.BLEND_OPAQUE, S.MSM_DEFAULT_LIT, True, None, {}))
WHERE = dict(Metallic=P.MP_METALLIC, Roughness=P.MP_ROUGHNESS, Specular=P.MP_SPECULAR, NormalWS=P.MP_NORMAL, Emissive=P.MP_EMISSIVE_COLOR, Through=P.MP_SUBSURFACE_COLOR, Cut=P.MP_OPACITY_MASK, NormalTS=P.MP_NORMAL, Occlusion=P.MP_AMBIENT_OCCLUSION)
WIDE = {1: unreal.CustomMaterialOutputType.CMOT_FLOAT1, 2: unreal.CustomMaterialOutputType.CMOT_FLOAT2, 3: unreal.CustomMaterialOutputType.CMOT_FLOAT3, 4: unreal.CustomMaterialOutputType.CMOT_FLOAT4}
# rain: wet ground is darker and smoother. Only what looks up gets wet, and only where the instance says that it can rain there
WET = 'float w=saturate(Wet)*Outdoors*saturate(N.z*1.6-0.2);RoughWet=lerp(Rough,0.12+0.35*Rough,w);return Base*lerp(1.0,0.62,w);'
MEL = unreal.MaterialEditingLibrary


def words(text): return set(re.findall(r'[A-Za-z_]\w*', re.sub(r'//[^\n]*|/\*.*?\*/', ' ', text, flags=re.S)))


# ------------------------------------------------------------------ one material
class Nodes:
    """the nodes of one material. Inputs, parameters and pictures are made when a text asks for them, and only once"""
    RAW = ('WP', 'WR', 'WA', 'LP', 'WN', 'TW', 'BW', 'LN', 'MX', 'MY', 'MZ', 'MXs', 'OP', 'Side', 'PixelAngle', 'UV0', 'UV1', 'UV2', 'UV3', 'Beat', 'Near', 'CR', 'CU', 'Air', 'DiskA', 'VC') + tuple(SCALARS) + tuple(VECTORS)
    def __init__(s, material, collection): s.m, s.mpc, s.got, s.n = material, collection, {}, 0

    def add(s, kind, **values):
        e = MEL.create_material_expression(s.m, kind, -1500 + 300 * (s.n // 12), 160 * (s.n % 12)); s.n += 1
        if e is None: raise RuntimeError(f'the node {kind.__name__} could not be made')
        put(e, **values); return e

    def wire(s, a, out, b, *names):
        """output `out` of a into the input of b that has one of these names; empty: the first one"""
        if not any(MEL.connect_material_expressions(a, out, b, n) for n in names): raise RuntimeError(f"{type(a).__name__} '{out}' could not be connected with {' or '.join(names)} of {type(b).__name__}")
        return b

    def direct(s, node, out, where):
        if not MEL.connect_material_property(node, out, where): raise RuntimeError(f"'{out}' could not be connected with {where}")

    def constant(s, *v): return s.add(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(*map(float, v), 0.))

    def turned(s, node, source, to):
        """a direction in other axes"""
        return s.wire(node, '', s.add(unreal.MaterialExpressionTransform, transform_source_type=source, transform_type=to), '')

    def plain(s, node):
        """places in the world come in two numbers per axis since version 5; the texts want one"""
        return s.wire(node, '', s.add(unreal.MaterialExpressionTruncateLWC), '')

    def raw(s, name):
        """a raw input of the table in DESIGN, section 5"""
        name = {'MXs': 'MX'}.get(name, name)
        if name not in s.got: s.got[name] = s.make_raw(name)
        return s.got[name]

    def make_raw(s, n):
        u, From, To = unreal, unreal.MaterialVectorCoordTransformSource, unreal.MaterialVectorCoordTransform
        if n == 'WP': return s.plain(s.add(u.MaterialExpressionWorldPosition, world_position_shader_offset=u.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS))
        if n == 'WR': return s.add(u.MaterialExpressionWorldPosition, world_position_shader_offset=u.WorldPositionIncludedOffsets.WPT_CAMERA_RELATIVE_NO_OFFSETS)
        if n == 'WA': return s.plain(s.add(u.MaterialExpressionWorldPosition, world_position_shader_offset=u.WorldPositionIncludedOffsets.WPT_DEFAULT))
        if n == 'LP': return s.add(u.MaterialExpressionLocalPosition, included_offsets=u.PositionIncludedOffsets.EXCLUDE_OFFSETS, local_origin=u.LocalPositionOrigin.INSTANCE)
        if n == 'WN': return s.add(u.MaterialExpressionVertexNormalWS)
        if n == 'TW': return s.add(u.MaterialExpressionVertexTangentWS)
        if n == 'BW': return s.turned(s.constant(0, -1, 0), From.TRANSFORMSOURCE_TANGENT, To.TRANSFORM_WORLD)
        if n == 'LN': return s.turned(s.raw('WN'), From.TRANSFORMSOURCE_WORLD, To.TRANSFORM_INSTANCE)
        if n in ('MX', 'MY', 'MZ'): return s.turned(s.constant(n == 'MX', n == 'MY', n == 'MZ'), From.TRANSFORMSOURCE_WORLD, To.TRANSFORM_INSTANCE)
        if n in ('CR', 'CU'): return s.turned(s.constant(n == 'CR', n == 'CU', 0), From.TRANSFORMSOURCE_CAMERA, To.TRANSFORM_WORLD)
        if n == 'OP':
            t = s.add(u.MaterialExpressionTransformPosition, transform_source_type=u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE, transform_type=u.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
            return s.plain(s.wire(s.constant(0, 0, 0), '', t, ''))
        if n == 'Side': return s.add(u.MaterialExpressionTwoSidedSign)
        if n == 'VC': return s.add(u.MaterialExpressionVertexColor)                              # the colour of the points: hair of people
        if n == 'PixelAngle': return s.text(n, 'return 2.0*View.ViewSizeAndInvSize.z/View.ViewToClip[0][0];', [], [], 1)
        if n in ('UV0', 'UV1', 'UV2', 'UV3'): return s.add(u.MaterialExpressionTextureCoordinate, coordinate_index=int(n[2]))
        if n == 'Beat': return s.add(u.MaterialExpressionTime)                                      # the clock of the engine: for the wind, it also knows the time of the picture before
        if n == 'Near':
            d = s.add(u.MaterialExpressionSubtract); s.wire(s.add(u.MaterialExpressionSceneDepth), '', d, 'A'); return s.wire(s.add(u.MaterialExpressionPixelDepth), '', d, 'B')
        if n == 'Air': return s.add(u.MaterialExpressionSkyAtmosphereViewLuminance)               # cd/m2 of the air in this direction, and of the sun behind it
        if n == 'DiskA': return s.add(u.MaterialExpressionSkyAtmosphereLightDiskLuminance, light_index=0)
        if n in SCALARS or n in VECTORS:
            c = s.add(u.MaterialExpressionCollectionParameter, collection=s.mpc); tell(c, parameter_name=n); return c      # the node finds its parameter only when it is told
        raise RuntimeError(f'nobody knows the raw input {n}')

    def param(s, n, kind, value):
        if n not in s.got:
            if kind == 'F': s.got[n] = s.add(unreal.MaterialExpressionScalarParameter, parameter_name=n, default_value=float(value[0]))
            elif kind == 'P': s.got[n] = s.add(unreal.MaterialExpressionScalarParameter, parameter_name=n, default_value=float(value[0]), use_custom_primitive_data=True, primitive_data_index=int(value[1]))      # a number of the thing that is drawn: SetCustomPrimitiveDataFloat in C++
            else: s.got[n] = s.add(unreal.MaterialExpressionVectorParameter, parameter_name=n, default_value=colour(value))
        return s.got[n]

    def picture(s, n, key, get):
        if n not in s.got:
            t = get(key); srgb = t.get_editor_property('srgb')
            s.got[n] = s.add(unreal.MaterialExpressionTextureObjectParameter, parameter_name=n, texture=t, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if srgb else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        return s.got[n]

    def text(s, title, code, inputs, outputs, width=3):
        """one Custom node: inputs [(name, node, output)] in the order of its arguments, outputs [(name, width)] after them"""
        A = [x[0].lower() for x in inputs + outputs]      # the engine does not tell capital from small letters here: the second one would be wired to the first
        if len(set(A)) < len(A): raise RuntimeError(f"the text {title} has the same name twice among its inputs and outputs: {', '.join(sorted({a for a in A if A.count(a) > 1}))}")
        e = s.add(unreal.MaterialExpressionCustom); I, O = [], []
        for n, _, _ in inputs: i = unreal.CustomInput(); i.set_editor_property('input_name', n); I.append(i)
        for n, w in outputs: o = unreal.CustomOutput(); o.set_editor_property('output_name', n); o.set_editor_property('output_type', WIDE[w]); O.append(o)
        put(e, description=title, code=code, output_type=WIDE[width], inputs=I)
        if O: tell(e, additional_outputs=O)               # only this message gives the node its new outputs. Nothing is connected yet, so it costs little
        for n, a, out in inputs: s.wire(a, out, e, n)
        return e


def colour(v): v = [float(x) for x in v]; return unreal.LinearColor(*(v + [0., 0.])[:3], v[3] if len(v) > 3 else 1.)


def coat(node, out, material, pin):
    """the two inputs of the clear coat are hidden from Python. A helper of the C++ part connects them; without it they keep 1 and 0.1. The first one is also how much cloth is fuzz and how much light comes through hair"""
    helper = getattr(own_class('GlImport'), 'connect_material_input', None)
    if helper and helper(node, out, material, pin): return
    for name in ('MP_CLEAR_COAT' if pin == 'ClearCoat' else 'MP_CLEAR_COAT_ROUGHNESS', 'MP_CUSTOM_DATA0' if pin == 'ClearCoat' else 'MP_CUSTOM_DATA1'):      # perhaps a newer version shows them
        where = getattr(P, name, None)
        if where is not None and MEL.connect_material_property(node, out, where): return
    note('the inputs of the clear coat could not be connected: varnish has the full coat with roughness 0.1 everywhere (and the cloth of people is all fuzz, their hair as bright as it can be against the light)')


def asks(M):
    """the inputs, parameters and pictures of the second text (`lift`), in the usual order. The list names the inputs and pictures; without that they are found in the text"""
    w = words(M['lift']); return [n for n in M.get('lift_inputs') or Nodes.RAW if n in w], [p for p in M['params'] if p[0] in w], [t for t in M['textures'] if t[0] in w]


def feed(g, inputs, params, textures, get):
    return [(n, g.raw(n), '') for n in inputs] + [(p[0], g.param(*p[:3]), '') for p in params] + [(t[0], g.picture(t[0], t[1], get), '') for t in textures]


def master(M, mpc, get):
    """one parent material. All texts first, then the connections and settings, and only then the engine is told. Some nodes have to be told things while they are made,
    and every time the engine compiles the whole material: as long as nothing is connected that is an empty one"""
    asset = look_asset(M['name']); blend, shade, sides, opacity, more = KIND[M['kind']]; m = make(asset, unreal.Material, unreal.MaterialFactoryNew())
    for _ in range(40):                                   # some versions leave half of the nodes in every turn
        if not MEL.get_num_material_expressions(m): break
        MEL.delete_all_material_expressions(m)
    outs = [(n, int(w)) for n, w in M['outputs']]; have = {n for n, _ in outs}
    if 'Cut' in have: blend, more = B.BLEND_MASKED, dict(more, opacity_mask_clip_value=.5)      # the lake: a square around the eye and the inside of the boats are left out
    if shade == S.MSM_TWO_SIDED_FOLIAGE and 'Through' not in have: shade = S.MSM_DEFAULT_LIT                       # a net or a flower pot: without a colour of its own the engine would let white light shine through
    g = Nodes(m, mpc); c = g.text(M['name'], M['code'], feed(g, M['inputs'], M['params'], M['textures'], get), outs); lift = g.text(M['name'] + ' lift', M['lift'], feed(g, *asks(M), get), []) if M.get('lift') else None
    base, rough = (c, ''), (c, 'Roughness') if 'Roughness' in have else None
    if M['kind'] in ('opaque', 'coat'):
        if not rough: rough = (g.add(unreal.MaterialExpressionConstant, r=.5), '')
        e = g.text('rain', WET, [('Base', *base), ('Rough', *rough), ('N', *((c, 'NormalWS') if 'NormalWS' in have else (g.raw('WN'), ''))), ('Wet', g.raw('Wet'), ''), ('Outdoors', g.param('Outdoors', 'F', [1.]), '')], [('RoughWet', 1)])
        base, rough = (e, ''), (e, 'RoughWet')
    g.direct(*base, P.MP_EMISSIVE_COLOR if M['kind'] == 'sky' else P.MP_BASE_COLOR)
    if rough: g.direct(*rough, P.MP_ROUGHNESS)
    for n, _ in outs:
        if n == 'Roughness' or n in ('Scatter', 'Absorb') and M['kind'] == 'water': continue
        if n == 'Cut':                                    # rays that come from somewhere else (mirrors, bounced light) see the whole lake
            q = g.add(unreal.MaterialExpressionRayTracingQualitySwitch); g.wire(c, n, q, 'Normal'); g.wire(g.add(unreal.MaterialExpressionConstant, r=1.), '', q, 'RayTraced', 'Ray Traced', 'Raytraced'); g.direct(q, '', WHERE[n])
        elif n in WHERE: g.direct(c, n, WHERE[n])
        elif n == 'Opacity' and opacity: g.direct(c, n, opacity)
        elif n == 'Coat' and M['kind'] == 'coat': coat(c, n, m, 'ClearCoat')
        elif n == 'CoatRoughness' and M['kind'] == 'coat': coat(c, n, m, 'ClearCoatRoughness')
        elif n == 'Cloth' and shade == S.MSM_CLOTH or n == 'Backlit' and shade == S.MSM_HAIR: coat(c, n, m, 'ClearCoat')
        elif n == 'CoatNormalWS' and M['kind'] == 'coat': g.wire(c, n, g.add(unreal.MaterialExpressionClearCoatNormalCustomOutput), '')
        else: note(f"{M['name']}: a material of the kind {M['kind']} has no place for {n}")
    if M['kind'] == 'cloud':                              # how light goes through a cloud: most of it straight on, a little back, and once more without a direction
        g.add(unreal.MaterialExpressionVolumetricAdvancedMaterialOutput, const_phase_g=.6, const_phase_g2=-.25, const_phase_blend=.35, const_multi_scattering_contribution=.55, const_multi_scattering_occlusion=.35, const_multi_scattering_eccentricity=.5, multi_scattering_approximation_octave_count=1, ground_contribution=False, gray_scale_material=False, ray_march_volume_shadow=True)
    if M['kind'] == 'water':
        w = g.add(unreal.MaterialExpressionSingleLayerWaterMaterialOutput); pins = [str(n) for n in MEL.get_material_expression_input_names(w)]
        for n, spare in (('Scatter', 'Scattering Coefficients'), ('Absorb', 'Absorption Coefficients')):
            if n in have: k = g.wire(c, n, g.add(unreal.MaterialExpressionMultiply, const_b=.01), 'A'); g.wire(k, '', w, *[p for p in pins if p.lower().startswith(n[:5].lower())], spare, spare.replace(' ', ''))      # per metre -> per centimetre
    if lift:
        g.direct(lift, '', P.MP_WORLD_POSITION_OFFSET)
        if M.get('nanite'): put(m, max_world_position_offset_displacement=100.)             # without a limit Nanite throws away pieces that sway out of their box
    bones = M['kind'].startswith('person_')
    if M.get('profile'): put(m, subsurface_profile=load(M['profile'], unreal.SubsurfaceProfile))
    put(m, blend_mode=blend, two_sided=bool(M.get('two_sided')) if sides is None else sides, tangent_space_normal='NormalWS' not in have, used_with_instanced_static_meshes=not bones, used_with_nanite=bool(M.get('nanite')) or M['kind'] == 'soft', **(dict(used_with_skeletal_mesh=True) if bones else {}), **more)
    tell(m, shading_model=shade); save(m, asset)          # the message compiles it. Not recompile_material: in 5.8 that ends the whole program when the text of a material is wrong


def instance(I, M, parent, get):
    """one instance: only the values that differ from its parent"""
    asset = look_asset(I['name']); a = make(asset, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.clear_all_material_instance_parameters(a); MEL.set_material_instance_parent(a, parent); kinds = {p[0]: p for p in M['params']}; pics = {t[0]: t for t in M['textures']}
    if M['kind'] in ('opaque', 'coat'): kinds.setdefault('Outdoors', ['Outdoors', 'F', [1.]])
    for n, v in I.get('params', {}).items():
        v = v if isinstance(v, (list, tuple)) else [v]
        if n not in kinds: note(f"{I['name']}: its parent {M['name']} has no parameter {n}"); continue
        if [float(x) for x in v] == [float(x) for x in kinds[n][2]]: continue
        if kinds[n][1] in ('F', 'P'): MEL.set_material_instance_scalar_parameter_value(a, n, float(v[0]))
        else: MEL.set_material_instance_vector_parameter_value(a, n, colour(v))
    for n, key in I.get('textures', {}).items():
        if n not in pics: note(f"{I['name']}: its parent {M['name']} has no picture {n}"); continue
        if key != pics[n][1]: MEL.set_material_instance_texture_parameter_value(a, n, get(key))
    MEL.update_material_instance(a); save(a, asset)


# ------------------------------------------------------------------ pictures for the materials
class Pictures:
    """loads the texture of a picture; if it is missing, the plain grey one takes its place"""
    def __init__(s, P): s.srgb, s.volume = {p['id']: bool(p.get('srgb')) for p in P}, {p['id'] for p in P if p.get('volume')}
    def missing(s, key): return not saved(picture_asset(key))
    def __call__(s, key):
        t = load(picture_asset(key), unreal.Texture)
        if t: return t
        note(f'picture {key} is missing: grey takes its place')
        t = unreal.load_asset('/Engine/EngineResources/DefaultVolumeTexture') if key in s.volume else load(picture_asset(STAND_IN[s.srgb.get(key, True)]), unreal.Texture)
        if not t: raise RuntimeError(f'picture {key} is missing, and nothing can take its place')
        return t


# ------------------------------------------------------------------ everything
def collection():
    """MPC_Valley: the numbers that the weather and the lake change for all materials at once"""
    c = make(MPC, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew()); new = False
    for want, names, prop, kind, value in ((SCALARS, c.get_scalar_parameter_names(), 'scalar_parameters', unreal.CollectionScalarParameter, float), (VECTORS, c.get_vector_parameter_names(), 'vector_parameters', unreal.CollectionVectorParameter, lambda v: unreal.LinearColor(*v))):
        have = {str(n) for n in names}; A = list(c.get_editor_property(prop))                # what is there stays as it is: the materials know it by its number
        for n, v in want.items():
            if n not in have: p = kind(); p.set_editor_property('parameter_name', n); p.set_editor_property('default_value', value(v)); A.append(p)
        if len(A) > len(have): tell(c, **{prop: A}); new = True
    if new or not saved(MPC): save(c, MPC)
    return c


class Log:
    """what the engine has written into its log since this moment"""
    def __init__(s): unreal.log_flush(); F = glob.glob(os.path.join(full(unreal.Paths.project_log_dir()), '*.log')); s.file = max(F, key=os.path.getmtime) if F else None; s.at = os.path.getsize(s.file) if F else 0
    def bad_looks(s, names):
        """{name: first lines of the error} of the materials that did not compile"""
        if not s.file: return {}
        unreal.log_flush(); out = {}
        with open(s.file, 'rb') as f: f.seek(s.at if s.at <= os.path.getsize(s.file) else 0); T = f.read().decode('utf-8', 'replace').splitlines()
        for i, t in enumerate(T):
            if 'Failed to compile Material' in t:
                w = words(t)
                for n in names:
                    if n in w: out[n] = ' | '.join(x.split(': ', 1)[-1].strip() for x in T[i + 1:i + 9] if 'rror' in x or '(Node' in x)[:600]
        return out


def failed(names, log):
    """waits until the materials are compiled. (could be checked, {name: what is wrong with its text})"""
    N = {}
    with Progress('compiling looks', len(names)) as bar:
        for n in names:
            with care(f'look {n}'): m = load(look_asset(n), unreal.Material); N[n] = MEL.get_statistics(m).get_editor_property('num_pixel_shader_instructions')
            m = None; bar.step(n)
            if bar.done % 20 == 0: tidy()
    with care('waiting for the compiler'):
        c = own_class('GlImport')
        if c: c.import_models([], [])                    # nothing to import: it only waits until everything that is being compiled is finished, so that the log is complete
    bad = {}
    with care('reading the log'): bad = log.bad_looks(names)
    sure = any(N.values()) or bool(bad)                   # nothing at all: this start has no graphics, so nothing was compiled
    for n, k in N.items():
        if sure and not k and n not in bad: note(f'{n} shows no instructions, but the log says nothing about it: look at it in the editor')
    return sure, bad


def build(masters, instances, P, title='looks'):
    """makes what is not ready of a list of masters and instances. For the people as well"""
    get, log, mpc = Pictures(P), Log(), collection(); M = {m['name']: m for m in masters}; prove = []
    key = lambda what, pics: f"{VERSION} {md5(what)} {' '.join(sorted(k for k in set(pics) if get.missing(k)))}".strip()      # a picture that was missing makes its materials again when it is there
    with Progress(title + ', parents', len(masters)) as bar:
        for n, m in enumerate(masters):
            a = look_asset(m['name']); k = key(m, [t[1] for t in m['textures']])
            if STAMPS.fits(a, k): page()['ready'] += 1
            elif not left_out(f"look {m['name']}", a, k, 'looks'):
                with care(f"look {m['name']}"):
                    if m['kind'] not in KIND: raise RuntimeError(f"nobody knows the kind {m['kind']}")
                    STAMPS.drop(a)
                    with daring({a: k}): master(m, mpc, get)
                    STAMPS.set(a, k); page()['made'] += 1
            if STAMPS.fits(a, k) and STAMPS.get('proved ' + a) != k: prove.append((m['name'], a, k))
            bar.step(m['name'])
            if n % 10 == 9: tidy()
    with Progress(title + ', instances', len(instances)) as bar:
        parent = None
        for n, i in enumerate(sorted(instances, key=lambda i: i['master'])):
            m = M.get(i['master']); a = look_asset(i['name']); k = key([i, m and m['params'], m and m['textures']], i.get('textures', {}).values())
            if STAMPS.fits(a, k): page()['ready'] += 1
            else:
                with care(f"look {i['name']}"):
                    if m is None: raise RuntimeError(f"its parent {i['master']} is not in the list")
                    if parent is None or parent[0] != i['master']: parent = (i['master'], load(look_asset(i['master']), unreal.Material) if STAMPS.get(look_asset(i['master'])) else None)      # without a stamp it is only half made
                    if parent[1] is None: raise RuntimeError(f"its parent {i['master']} is missing")
                    instance(i, m, parent[1], get); STAMPS.set(a, k); page()['made'] += 1
            bar.step(i['name'])
            if n % 40 == 39: parent = None; STAMPS.save(); tidy()
        parent = None
    if prove:
        sure, bad = failed([n for n, _, _ in prove], log)
        if not sure: note('the texts of the materials were not compiled in this start, so nobody knows yet whether they are right. Start once more with -AllowCommandletRendering, or open the editor')
        for n, a, k in prove:
            if n in bad: STAMPS.drop(a); wrong(f'the text of {n} does not compile. {bad[n]}'.strip())      # without its stamp it is made again next time
            elif sure: STAMPS.set('proved ' + a, k)
    STAMPS.save(); tidy()


def run():
    masters, instances = look_list(); names = [x['name'] for x in masters + instances]
    for n in {n for n in names if names.count(n) > 1}: wrong(f'the name {n} is used by two looks')
    build(masters, instances, picture_list())
