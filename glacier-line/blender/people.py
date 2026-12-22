import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from mats import *
import glob,random,contextlib,io
from mathutils import Vector,Matrix,Quaternion
D=ROOT+'bcfg/extensions/.user/user_default/mpfb/data/'; TG=ROOT+'bcfg/extensions/user_default/mpfb/data/targets/'
def start():
    reset(); bpy.ops.preferences.addon_enable(module='bl_ext.user_default.mpfb'); global HS,TS,RS
    from bl_ext.user_default.mpfb.services.humanservice import HumanService as HS
    from bl_ext.user_default.mpfb.services.targetservice import TargetService as TS
    from bl_ext.user_default.mpfb.services.rigservice import RigService as RS
def asset(kind,n,ext='mhclo'): return sorted(glob.glob(f'{D}{kind}/{n}/*.{ext}'))[0]
def body(name,g,age,race=(0,1,0),weight=.5,height=.5,muscle=.45,face=0,smile=.3,extra={}):
    """race = (african, caucasian, asian)"""
    o=HS.create_human(mask_helpers=True,detailed_helpers=True,extra_vertex_groups=True,feet_on_ground=True,scale=.1,macro_detail_dict=dict(gender=g,age=age,muscle=muscle,weight=weight,proportions=.55,height=height,cupsize=.30,firmness=.75,race=dict(african=race[0],caucasian=race[1],asian=race[2]))); o.name=name
    r=random.Random(face); T={}
    def pair(d,n,a,b,m): v=r.gauss(0,m); T[f'{d}/{n}-{b if v>0 else a}']=min(abs(v),.8)
    for n in('scale-horiz','scale-vert','hump','point-width','volume','width2','nostrils-width'): pair('nose','nose-'+n,'decr','incr',.28)
    pair('nose','nose-curve','concave','convex',.2); pair('nose','nose-point','down','up',.2)
    for n in('scale-horiz','lowerlip-volume','upperlip-volume','lowerlip-height'): pair('mouth','mouth-'+n,'decr','incr',.25)
    for n in('width','height','prominent','jaw-drop','cleft'): pair('chin','chin-'+n,'decr','incr',.28)
    for n in('scale-horiz','scale-vert','fat'): pair('head','head-'+n,'decr','incr',.16)
    T['head/head-'+r.choice(['oval','round','rectangular','square','triangular','diamond'])]=r.uniform(.05,.35)
    for n in('volume','bones','inner'): v=r.gauss(0,.25); [T.__setitem__(f'cheek/{s}-cheek-{n}-{"incr" if v>0 else "decr"}',min(abs(v),.7)) for s in 'lr']
    v=r.gauss(0,.2); [T.__setitem__(f'eyes/{s}-eye-scale-{"incr" if v>0 else "decr"}',abs(v)) for s in 'lr']
    if age>.62: [T.__setitem__(f'eyes/{s}-eye-bag-incr',min((age-.6)*1.6,.6)) for s in 'lr']; T['mouth/mouth-laugh-lines-in']=min((age-.55)*1.2,.5)
    if smile>0: T['expression/units/caucasian/mouth-corner-puller']=smile; T['mouth/mouth-dimples-in']=smile*.3; [T.__setitem__(f'expression/units/caucasian/eye-{s}-slit',smile*.35) for s in('left','right')]
    T.update(extra)
    for k,w in T.items():
        f=[p for e in('.target.gz','.ptarget.gz','.target') for p in glob.glob(TG+k+e)]
        if not f: print('no target',k); continue
        TS.load_target(o,f[0],weight=float(w))
    return o
def wear(o,kind,n,ty,sub=1): 
    c=HS.add_mhclo_asset(asset(kind,n),o,asset_type=ty,subdiv_levels=sub,material_type='MAKESKIN'); return c
def rigged(o): return HS.add_builtin_rig(o,'default')
def skin(o,n,ty='ENHANCED_SSS'): HS.set_character_skin(asset('skins',n,'mhmat'),o,skin_type=ty,material_instances=False)
