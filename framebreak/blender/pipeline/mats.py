"""Procedural + scanned (CC0) node materials. All tile in metres on the active UV layer."""
import bpy
import numpy as np

import bl
from paths import PH, MH

T = PH / 'textures'


def f(name, ch):
    for e in ('jpg', 'png'):
        p = T / name / f'{ch}.{e}'
        if p.exists():
            return p
    raise FileNotFoundError(name + '/' + ch)


class Mat:
    def __init__(self, name):
        self.m = bl.material(name)
        self.N = bl.Nodes(self.m.node_tree)
        self.p = bl.principled(self.m)
        self.uv = self.N.new('ShaderNodeTexCoord').outputs['UV']
        geo = self.N.new('ShaderNodeNewGeometry')
        self.pos, self.point = geo.outputs['Position'], geo.outputs['Pointiness']
        self.nor = None

    def scaled(self, s, rot=0.0, offset=(0, 0, 0), vec=None):
        n = self.N.new('ShaderNodeMapping')
        self.N.set(n.inputs['Vector'], vec if vec is not None else self.uv)
        n.inputs['Scale'].default_value = (s, s, s) if np.isscalar(s) else s
        n.inputs['Rotation'].default_value = (0, 0, rot)
        n.inputs['Location'].default_value = offset
        return n.outputs[0]

    def scan(self, tex, size, rot=0.0, strength=1.0, vec=None):
        """Scanned set tiled so one repeat covers `size` metres. -> colour, roughness, metal; sets the normal."""
        N = self.N
        v = self.scaled(1 / size, rot, vec=vec)
        c = N.tex(f(tex, 'diff'), True, v).outputs[0]
        arm = N.new('ShaderNodeSeparateColor', {'Color': N.tex(f(tex, 'arm'), False, v)})
        nm = N.new('ShaderNodeNormalMap', {'Color': N.tex(f(tex, 'nor'), False, v)})
        nm.inputs['Strength'].default_value = strength
        self.nor = nm.outputs[0]
        return c, arm.outputs[1], arm.outputs[2]

    def lum(self, c, gain=1.0, contrast=1.0):
        """Greyscale of a colour, normalised round `gain` so a tint can drive it."""
        n = self.N.new('ShaderNodeRGBToBW', {'Color': c}).outputs[0]
        return self.N.math('POWER', self.N.math('MULTIPLY', n, gain), contrast)

    def tint(self, value, dark, light):
        return self.N.ramp(value, [(0.0, tuple(dark)), (1.0, tuple(light))])

    def ao(self, dist=.05, samples=10, inside=False):
        n = self.N.new('ShaderNodeAmbientOcclusion', samples=samples, inside=inside, only_local=False)
        n.inputs['Distance'].default_value = dist
        return n.outputs['AO']

    def edges(self, radius=.004, samples=6):
        """1 on convex edges: compares the rounded and the shading normal."""
        N = self.N
        b = N.new('ShaderNodeBevel', samples=samples)
        b.inputs['Radius'].default_value = radius
        g = N.new('ShaderNodeNewGeometry')
        d = N.new('ShaderNodeVectorMath', {0: b.outputs[0], 1: g.outputs['Normal']}, operation='DOT_PRODUCT')
        hard = N.ramp(d.outputs['Value'], [(.80, 1.0), (.985, 0.0)])
        return N.math('MAXIMUM', hard, N.ramp(self.point, [(.512, 0.0), (.575, 1.0)]))      # pointiness catches modelled bevels

    def height(self, lo, hi):
        """Vertical gradient in world space, 0 at lo, 1 at hi."""
        N = self.N
        z = N.new('ShaderNodeSeparateXYZ', {0: self.pos}).outputs[2]
        n = N.new('ShaderNodeMapRange', {0: z})
        n.inputs[1].default_value, n.inputs[2].default_value = lo, hi
        return n.outputs[0]

    def bump(self, h, strength=.3, distance=.002):
        self.nor = self.N.bump(h, strength, distance, self.nor)

    def out(self, color, rough, metal=0.0, sheen=0.0, coat=0.0, alpha=None, sss=0.0, emit=None, emit_strength=0.0, aniso=0.0, spec=None):
        p, N = self.p, self.N
        for k, v in (('Base Color', color), ('Roughness', rough), ('Metallic', metal)):
            if isinstance(v, tuple) and len(v) == 3:
                v = (*v, 1)
            N.set(p.inputs[k], v)
        if self.nor is not None:
            N.set(p.inputs['Normal'], self.nor)
        if sheen:
            p.inputs['Sheen Weight'].default_value = sheen
            p.inputs['Sheen Roughness'].default_value = .45
        if coat:
            N.set(p.inputs['Coat Weight'], coat)
            p.inputs['Coat Roughness'].default_value = .18
        if alpha is not None:
            N.set(p.inputs['Alpha'], alpha)
        if sss:
            p.inputs['Subsurface Weight'].default_value = sss
            p.inputs['Subsurface Radius'].default_value = (.010, .0042, .0022)
            p.inputs['Subsurface Scale'].default_value = 1.0
        if emit is not None:
            N.set(p.inputs['Emission Color'], (*emit, 1) if isinstance(emit, tuple) else emit)
            p.inputs['Emission Strength'].default_value = emit_strength
        if aniso:
            p.inputs['Anisotropic'].default_value = aniso
        if spec is not None:
            p.inputs['Specular IOR Level'].default_value = spec
        return self.m


def cloth(name, tex='rough_linen', size=.35, dark='#141316', light='#4a474b', rough=.86, dust='#8d7a62', hem=(.1, .9), dusty=.35, strokes=.5, ink='#08070a', sheen=.25, strength=1.0, contrast=1.0, gain=1.6, faded=.35, pattern=None, rib=0.0, stains=0.0):
    """Woven cloth: scanned weave, sun-fade on ridges, ink-brushed creases, travel dust at the hem."""
    M = Mat(name)
    N = M.N
    c, r, _ = M.scan(tex, size, strength=strength)
    v = M.lum(c, gain, contrast)
    big = N.noise(M.scaled(3.2), 1.0, 5, .6)
    v = N.math('ADD', N.math('MULTIPLY', v, .62), N.math('MULTIPLY', big, .42))
    col = M.tint(v, bl.srgb(dark), bl.srgb(light))
    if pattern:
        col = pattern(M, col)
    # sun-bleached ridges
    ridge = N.ramp(M.point, [(.49, 0.0), (.58, 1.0)])
    col = N.mix(N.math('MULTIPLY', ridge, faded), col, (*[min(1, x * 2.1 + .02) for x in bl.srgb(light)], 1))
    # dry-brush ink sitting in the folds: noise stretched along the cloth
    ao = M.ao(.045)
    streak = N.noise(M.scaled((160, 9, 1), rot=.35), 1.0, 4, .7)
    crease = N.ramp(ao, [(.25, 1.0), (.8, 0.0)])
    brush = N.ramp(N.math('ADD', N.math('MULTIPLY', crease, .9), N.math('MULTIPLY', streak, .55)), [(.60, 0.0), (.78, 1.0)])
    col = N.mix(N.math('MULTIPLY', brush, strokes), col, (*bl.srgb(ink), 1))
    # road dust
    h = M.height(*hem)
    grime = N.noise(M.scaled(9.0), 1.0, 8, .65)
    d = N.ramp(N.math('ADD', N.math('SUBTRACT', 1.0, h), N.math('MULTIPLY', N.math('SUBTRACT', grime, .5), 1.1)), [(.55, 0.0), (1.15, 1.0)])
    col = N.mix(N.math('MULTIPLY', d, dusty), col, (*bl.srgb(dust), 1))
    if stains:
        st = N.noise(M.scaled(1.0, vec=M.pos), 11.0, 7, .62, .6)
        st = N.ramp(st, [(.50, 0.0), (.56, .8), (.60, .45), (.72, 1.0)])
        col = N.mix(N.math('MULTIPLY', st, stains), col, (*[x * .45 for x in bl.srgb(dust)], 1))
    if rib:
        s = N.new('ShaderNodeSeparateXYZ', {0: M.pos})
        a = N.math('MULTIPLY', N.math('ARCTAN2', s.outputs[0], N.math('MULTIPLY', s.outputs[1], -1.0)), .16)
        M.bump(N.math('SINE', N.math('MULTIPLY', a, 6.2832 / rib)), .55, .0012)
    M.bump(grime, .12, .0015)
    return M.out(col, N.math('ADD', N.math('MULTIPLY', r, .25), rough - .2, clamp=True), sheen=sheen)


def leather(name, tex='brown_leather', size=.5, dark='#1a0d08', light='#6b3a20', rough=.5, scuff='#b08a62', wear=.6, coat=.0, strength=1.0, gain=2.2):
    M = Mat(name)
    N = M.N
    c, r, _ = M.scan(tex, size, strength=strength)
    v = N.math('ADD', N.math('MULTIPLY', M.lum(c, gain), .6), N.math('MULTIPLY', N.noise(M.scaled(4.0), 1.0, 6, .6), .45))
    col = M.tint(v, bl.srgb(dark), bl.srgb(light))
    e = M.edges(.006)
    n = N.noise(M.scaled(38.0), 1.0, 8, .7)
    w = N.ramp(N.math('ADD', N.math('MULTIPLY', e, .75), N.math('MULTIPLY', n, .6)), [(.62, 0.0), (.92, 1.0)])
    col = N.mix(N.math('MULTIPLY', w, wear), col, (*bl.srgb(scuff), 1))
    ao = N.ramp(M.ao(.03), [(.2, 1.0), (.75, 0.0)])
    col = N.mix(N.math('MULTIPLY', ao, .65), col, (.006, .004, .003, 1))
    crack = N.ramp(N.voronoi(M.scaled(150.0), 1.0, 'DISTANCE_TO_EDGE'), [(0.0, 0.0), (.06, 1.0)])
    M.bump(crack, .10, .0008)
    rr = N.math('ADD', N.math('MULTIPLY', r, .4), N.math('ADD', rough - .22, N.math('MULTIPLY', w, .22)), clamp=True)
    return M.out(col, rr, coat=coat)


def metal(name, base='#8d8f94', dark='#3a3b3f', rough=.34, wear=.5, rust=0.0, brushed=(260, 6), tex=None, size=.5, grime=.6, rust_col=('#2a0f06', '#8a3d12')):
    """Bare steel: directional brushing, bright edges, grime in recesses, optional rust bloom."""
    M = Mat(name)
    N = M.N
    vec = M.scaled((brushed[0], brushed[1], brushed[0]))
    g = N.noise(vec, 1.0, 5, .6)
    blot = N.noise(M.scaled(7.0), 1.0, 7, .62)
    col = N.mix(N.math('MULTIPLY', blot, .8), (*bl.srgb(base), 1), (*bl.srgb(dark), 1))
    e = M.edges(.003)
    col = N.mix(N.math('MULTIPLY', e, wear), col, (*[min(1, x * 1.5 + .08) for x in bl.srgb(base)], 1))
    cav = N.ramp(M.ao(.02), [(.15, 1.0), (.8, 0.0)])
    col = N.mix(N.math('MULTIPLY', cav, grime), col, (.012, .010, .009, 1))
    met, rr = 1.0, N.math('ADD', N.math('ADD', N.math('MULTIPLY', g, .16), rough - .08), N.math('MULTIPLY', blot, .12), clamp=True)
    M.bump(g, .06, .0004)
    M.bump(N.noise(M.scaled(55.0), 1.0, 3, .5), .10, .0008)
    if rust:
        n = N.noise(M.scaled(16.0), 1.0, 10, .7)
        k = N.ramp(N.math('ADD', N.math('MULTIPLY', n, .8), N.math('MULTIPLY', cav, .35)), [(.95 - rust * .55, 0.0), (1.02 - rust * .5, 1.0)])
        rc = M.tint(N.noise(M.scaled(70.0), 1.0, 6, .7), bl.srgb(rust_col[0]), bl.srgb(rust_col[1]))
        col = N.mix(k, col, rc)
        met = N.math('SUBTRACT', 1.0, k)
        rr = N.math('MAXIMUM', rr, N.math('MULTIPLY', k, .85))
        M.bump(k, .25, .0008)
    return M.out(col, rr, met)


def paint(name, color='#b8322a', under='#c9b89a', steel='#77797d', rough=.36, chips=.5, coat=.35, scale=22.0, grime=.6, fade=.3, stripe=None):
    """Worn enamel: colour coat chipped through primer to steel, thickest wear on edges."""
    M = Mat(name)
    N = M.N
    blot = N.noise(M.scaled(5.0), 1.0, 6, .6)
    base = (*bl.srgb(color), 1)
    col = N.mix(N.math('MULTIPLY', blot, fade), base, (*[x * .55 for x in bl.srgb(color)], 1))
    if stripe:
        col = stripe(M, col)
    e = M.edges(.0045)
    n = N.noise(M.scaled(scale), 1.0, 10, .68)
    s = N.math('ADD', N.math('MULTIPLY', e, .62), N.math('MULTIPLY', n, .78))
    lo = 1.02 - chips * .42
    prim = N.ramp(s, [(lo - .055, 0.0), (lo - .045, 1.0)])
    bare = N.ramp(s, [(lo, 0.0), (lo + .012, 1.0)])
    col = N.mix(prim, col, (*bl.srgb(under), 1))
    col = N.mix(bare, col, (*bl.srgb(steel), 1))
    cav = N.ramp(M.ao(.025), [(.15, 1.0), (.8, 0.0)])
    col = N.mix(N.math('MULTIPLY', cav, grime), col, (.013, .010, .008, 1))
    drip = N.ramp(N.noise(M.scaled((60, 5, 1)), 1.0, 6, .6), [(.58, 0.0), (.75, 1.0)])
    col = N.mix(N.math('MULTIPLY', drip, .28 * grime), col, (.02, .014, .010, 1))
    M.bump(N.math('SUBTRACT', 1.0, prim), .35, .0009)
    M.bump(N.noise(M.scaled(240.0), 1.0, 2, .5), .03, .0004)
    rr = N.math('ADD', N.math('ADD', rough, N.math('MULTIPLY', blot, .12)), N.math('MULTIPLY', cav, .3), clamp=True)
    return M.out(col, rr, N.math('MULTIPLY', bare, .95), coat=N.math('MULTIPLY', N.math('SUBTRACT', 1.0, prim), coat))


def flat(name, color, rough=.5, metal=0.0, noise=.25, scale=30.0, coat=0.0, bump=.1, **k):
    M = Mat(name)
    N = M.N
    n = N.noise(M.scaled(scale), 1.0, 6, .6)
    c = bl.srgb(color)
    col = N.mix(n, (*[x * (1 - noise) for x in c], 1), (*[min(1, x * (1 + noise)) for x in c], 1))
    cav = N.ramp(M.ao(.02), [(.15, 1.0), (.8, 0.0)])
    col = N.mix(N.math('MULTIPLY', cav, .5), col, (*[x * .18 for x in c], 1))
    M.bump(n, bump, .001)
    return M.out(col, N.math('ADD', N.math('MULTIPLY', n, .15), rough - .07), metal, coat=coat, **k)


def glow(name, color, strength=6.0, base='#111111'):
    M = Mat(name)
    return M.out(bl.srgb(base), .3, emit=bl.srgb(color), emit_strength=strength)


def hair(name, dark='#0c0908', light='#3a2f2a', streak=None, amount=0.0, rough=.42, strands=900.0, bump=.45, tips=None, cavity=.75):
    """Strand shading along the lock: fine lengthwise lines, per-lock tone, optional grey or dyed streaks."""
    M = Mat(name)
    N = M.N
    s = N.noise(M.scaled((22, strands, 1)), 1.0, 4, .7)
    fuzz = N.noise(M.scaled((strands * .45, strands * .9, 1), rot=.5), 1.0, 3, .7)
    rnd = N.new('ShaderNodeAttribute', attribute_name='tone').outputs['Fac']
    v = N.math('ADD', N.math('MULTIPLY', s, .75), N.math('MULTIPLY', rnd, .30))
    col = M.tint(v, bl.srgb(dark), bl.srgb(light))
    if streak:
        k = N.ramp(N.math('ADD', rnd, N.math('MULTIPLY', N.math('SUBTRACT', s, .5), .5)), [(max(0, .98 - amount), 0.0), (min(1, 1.18 - amount), 1.0)])
        g = M.tint(N.math('ADD', N.math('MULTIPLY', s, .7), N.math('MULTIPLY', fuzz, .4)), [x * .30 for x in bl.srgb(streak)], bl.srgb(streak))
        col = N.mix(N.math('MULTIPLY', k, .9), col, g)
    if tips:
        t = N.new('ShaderNodeAttribute', attribute_name='along').outputs['Fac']
        col = N.mix(N.ramp(N.math('ADD', t, N.math('MULTIPLY', N.math('SUBTRACT', s, .5), .35)), [(.35, 0.0), (1.0, 1.0)]), col, (*bl.srgb(tips), 1))
    cav = N.ramp(M.ao(.02), [(.1, 1.0), (.7, 0.0)])
    col = N.mix(N.math('MULTIPLY', cav, cavity), col, (.003, .002, .002, 1))
    M.bump(N.math('ADD', N.math('MULTIPLY', s, .7), N.math('MULTIPLY', fuzz, .5)), bump, .0014)
    return M.out(col, N.math('ADD', N.math('MULTIPLY', s, .18), rough - .06), aniso=.5, spec=.5)


def scalp(m, center, line, soft=5.0):
    """0..1 mask of the hair-bearing scalp: elevation above a hairline given as (azimuth, elevation) pairs."""
    N = m.N
    d = N.new('ShaderNodeVectorMath', {0: m.pos, 1: tuple(float(x) for x in center)}, operation='SUBTRACT').outputs[0]
    u = N.new('ShaderNodeSeparateXYZ', {0: N.new('ShaderNodeVectorMath', {0: d}, operation='NORMALIZE').outputs[0]})
    az = N.math('DIVIDE', N.math('ABSOLUTE', N.math('ARCTAN2', u.outputs[0], N.math('MULTIPLY', u.outputs[1], -1.0))), 3.14159265)
    el = N.math('MULTIPLY', N.math('ARCSINE', u.outputs[2]), 57.29578)
    h = N.ramp(az, [(a / 180.0, (e + 90) / 180.0) for a, e in line])
    edge = N.math('SUBTRACT', N.math('MULTIPLY', h, 180.0), 90.0)
    n = N.math('MULTIPLY', N.math('SUBTRACT', N.noise(m.scaled(1.0, vec=m.pos), 160.0, 4, .7), .5), soft * 2.2)
    return N.ramp(N.math('ADD', N.math('DIVIDE', N.math('ADD', N.math('SUBTRACT', el, edge), n), soft * 2), .5), [(0.0, 0.0), (1.0, 1.0)])


def eye(name, iris='#5a3417', ring='#120a06', sclera='#d8cfc4', glow=None):
    """Radial iris: limbal ring, fibres, collarette and pupil. UV centre is the pupil."""
    M = Mat(name)
    N = M.N
    uv = N.new('ShaderNodeVectorMath', {0: M.uv, 1: (.5, .5, 0)}, operation='SUBTRACT').outputs[0]
    r = N.math('MULTIPLY', N.new('ShaderNodeVectorMath', {0: uv}, operation='LENGTH').outputs['Value'], 2 * 1.9)
    sep = N.new('ShaderNodeSeparateXYZ', {0: uv})
    ang = N.math('ARCTAN2', sep.outputs[1], sep.outputs[0])
    vec = N.new('ShaderNodeCombineXYZ', {0: N.math('MULTIPLY', ang, 11.0), 1: N.math('MULTIPLY', r, 2.4), 2: 0.0})
    fib = N.noise(vec.outputs[0], 1.0, 6, .75)
    c = bl.srgb(iris)
    ir = N.mix(N.ramp(fib, [(.3, 0.0), (.75, 1.0)]), (*[x * .35 for x in c], 1), (*[min(1, x * 2.3 + .02) for x in c], 1))
    ir = N.mix(N.ramp(r, [(.20, 1.0), (.30, 0.0)]), ir, (*[min(1, x * 1.4 + .05) for x in c], 1))
    ir = N.mix(N.ramp(r, [(.42, 0.0), (.53, 1.0)]), ir, (*bl.srgb(ring), 1))
    ir = N.mix(N.ramp(r, [(.17, 1.0), (.20, 0.0)]), ir, (.002, .002, .002, 1))
    vein = N.ramp(N.noise(M.scaled(14.0), 1.0, 8, .72, 1.5), [(.60, 0.0), (.72, 1.0)])
    sc = N.mix(N.math('MULTIPLY', N.math('MULTIPLY', vein, N.ramp(r, [(.6, 0.0), (1.4, 1.0)])), .55), (*bl.srgb(sclera), 1), (.42, .07, .05, 1))
    sc = N.mix(N.ramp(r, [(.9, 0.0), (1.7, .7)]), sc, (.38, .17, .13, 1))
    col = N.mix(N.ramp(r, [(.525, 0.0), (.575, 1.0)]), ir, sc)
    m = M.out(col, .06, coat=1.0)
    return m


def skin(name, spec, tint=(1, 1, 1), scars=None, stubble=None, rough=.46, pores=.35, sss=.14, warm=.25, paint=None, uvname='UVMap'):
    """Painted CC0 skin plus pores, blood flow, oil on the T-zone and hand-placed scars."""
    M = Mat(name)
    N = M.N
    t = N.tex(spec['skin'], True, M.uv)
    col = N.mix(1.0, t.outputs[0], (*tint, 1), 'MULTIPLY')
    if spec.get('skin_nrm'):
        nm = N.new('ShaderNodeNormalMap', {'Color': N.tex(spec['skin_nrm'], False, M.uv)})
        nm.inputs['Strength'].default_value = 1.15
        M.nor = nm.outputs[0]
    p3 = M.scaled(1.0, vec=M.pos)
    mott = N.noise(p3, 38.0, 6, .6)
    col = N.mix(N.math('MULTIPLY', N.ramp(mott, [(.45, 0.0), (.8, 1.0)]), warm), col, N.mix(1.0, col, (1.25, .62, .52, 1), 'MULTIPLY'))
    pore = N.voronoi(p3, 620.0, 'SMOOTH_F1')
    M.bump(pore, pores * .32, .0006)
    fine = N.noise(p3, 260.0, 4, .6)
    M.bump(fine, pores * .35, .0008)
    cav = N.ramp(M.ao(.018), [(.1, 1.0), (.75, 0.0)])
    col = N.mix(N.math('MULTIPLY', cav, .42), col, N.mix(1.0, col, (.42, .17, .12, 1), 'MULTIPLY'))
    if paint:
        col = paint(M, col)
    rr = N.math('ADD', N.math('ADD', rough - .08, N.math('MULTIPLY', fine, .16)), N.math('MULTIPLY', cav, .1), clamp=True)
    return M.out(col, rr, sss=sss, spec=.45)
