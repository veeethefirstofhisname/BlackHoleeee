import sys; sys.path.insert(0,'.')
import bpy,numpy as np,human,bl,garment as G,rig
from specs import SPECS
from paths import WORK
bl.reset(); h=human.Human(SPECS['ronin'])
_,_,F,_,g=human.base()
body=bl.mesh('b',h.co[:13380],[f for f,k in zip(F,g) if k=='body'],mats=[bl.material('b')])
for i,grp in enumerate(['helper-tights','helper-skirt']):
    o=G.tights(h,grp,0,group=grp); o.location.x=1.6*(i+1); m=bl.material(grp); bl.principled(m).inputs['Base Color'].default_value=(.2,.3,.5,1); o.data.materials.append(m)
    w=o.copy(); w.data=o.data.copy(); bl.link(w); md=w.modifiers.new('w','WIREFRAME'); md.thickness=.004; mm=bl.material('wire'); bl.principled(mm).inputs['Base Color'].default_value=(0,0,0,1); w.data.materials.clear(); w.data.materials.append(mm)
    print(grp,len(o.data.vertices), h.co.shape)
bl.studio((1.6,0,1)); bl.cycles((1100,700),12); bl.camera((1.6,-7,1.2),(1.6,0,.92),70); bl.render(f'{WORK}/tights.png')
