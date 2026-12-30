import sys,time; sys.path.insert(0,'.')
import bpy, numpy as np, human, bl
from paths import *
name=sys.argv[1]; views=sys.argv[2].split(',')
import importlib
SPECS=importlib.import_module('specs').SPECS
sp=SPECS[name]
t=time.time()
bl.reset(); h=human.Human(sp)
v,uv,f,fuv,g=human.base()
keep=[i for i in range(len(f)) if g[i]=='body']
skin=bl.material('skin'); p=bl.principled(skin); N=bl.Nodes(skin.node_tree)
tx=N.tex(sp['skin']); N.set(p.inputs['Base Color'],tx); p.inputs['Roughness'].default_value=.48
p.inputs['Subsurface Weight'].default_value=.12; p.inputs['Subsurface Radius'].default_value=(.012,.005,.003); p.inputs['Subsurface Scale'].default_value=1
if sp.get('skin_nrm'):
    nm=N.new('ShaderNodeNormalMap',inputs={'Strength':1.0,'Color':N.tex(sp['skin_nrm'],False)}); N.set(p.inputs['Normal'],nm)
co=h.co[:13380].copy()
if len(sys.argv)>3:
    d=h.delta({k:float(w) for k,w in (x.split('=') for x in sys.argv[3].split(','))}); 
else: d=np.zeros((19158,3))
o=bl.mesh('body',co+d[:13380],[f[i] for i in keep],uv,[fuv[i] for i in keep],[skin])
m=o.modifiers.new('s','SUBSURF'); m.render_levels=2; m.levels=0
sysa=MH/'makehuman_system_assets_cc0'
def proxy(path,tex,alpha=False,rough=.3,nm='x'):
    P,vt,pf,pft,rows=h.fit(path); P=P+human.proxy_delta(rows,d)
    m=bl.material(nm); b=bl.principled(m); n=bl.Nodes(m.node_tree); t=n.tex(tex); n.set(b.inputs['Base Color'],t); b.inputs['Roughness'].default_value=rough
    if alpha: n.set(b.inputs['Alpha'],t.outputs[1])
    return bl.mesh(nm,P,pf,vt,pft,[m])
proxy(sysa/'eyes/high-poly/high-poly.mhclo',sysa/f"eyes/materials/{sp.get('eye','brown')}_eye.png",False,.05,'eyes')
proxy(sysa/'teeth/teeth_base/teeth_base.mhclo',sysa/'teeth/teeth_base/teeth.png',False,.25,'teeth')
proxy(sysa/'eyelashes/eyelashes01/eyelashes01.mhclo',sysa/'eyelashes/eyelashes01/eyelashes01.png',True,.6,'lash')
if sp.get('brow'):
    b=sp['brow']; proxy(b,next(b.parent.glob('*.png')),True,.7,'brow')
hd=h.joint('head'); bl.studio((0,0,hd[2]) if 'face' in views[0] else (0,0,1))
bl.cycles((560,700),24)
for w in views:
    ang={'face':0,'face34':-38,'faceside':-90,'front':0,'front34':-35,'back':180,'side':-90}[w]*np.pi/180
    if w.startswith('face'): c=np.array([0,-.06,hd[2]+.045]); r,l=1.45,85
    else: c=np.array([0,0,sp['stature']*.5]); r,l=5.6,75
    bl.camera((c[0]+r*np.sin(ang),c[1]-r*np.cos(ang),c[2]+.02*r),c,l)
    t1=time.time(); bl.render(f"{WORK}/h_{name}_{w}.png"); print(w,time.time()-t1)
