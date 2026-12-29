"""the water in the bilge: flat sheets cut out along the inside of the planks, for some heights and for some angles at which the boat leans, and the table that says how high so much water stands (core/gl_boat_water.h).
Made without Blender in the step `place` of st_boat.py.   st_boat_bilge.py FILE   writes only the table"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np,math,os
from st_boat_hull import Hull
Z=[.055,.080,.110,.145,.190,.255,.350]; LEAN=[-9.,-4.5,0.,4.5,9.]
BOATS=dict(b=(Hull(4.80,1.55,.55),2.38,4.82*1.62*.81*420),a=(Hull(4.30,1.45,.52),2.13,4.32*1.52*.78*420))
def table(H,end,hold,n=33):
    """height of the water for 0 to 1 of the load that the rules know"""
    ys=np.linspace(-end,end+.0,121); zs=np.linspace(.02,.70,69); w=np.array([[2*max(float(np.interp(z,q[2],q[1],left=0.,right=q[1][-1])),0) for z in zs] for y in ys for q in [H.sec(y,121)]]); kg=np.r_[0,np.cumsum((w[:,1:]+w[:,:-1]).mean(0)*0.5*np.diff(zs))]*(2*end)*1000*.93; s=np.linspace(0,1,n)*hold; return np.minimum(np.interp(s,kg,zs),.62)
def header(path):
    f=lambda n,v:'constexpr std::array<double, %d> %s{{%s}};'%(len(v),n,', '.join('%.3f'%x for x in v))
    t='// How high the water stands in the two wooden boats, metres above the keel, from empty to the most they can hold; and which sheets of water there are. Written by tool/st_boat_bilge.py.\n#pragma once\n#include <array>\n\nnamespace gl { namespace tackle {\n'+'\n'.join([f('kFillB',table(*BOATS['b'])),f('kFillA',table(*BOATS['a'])),f('kSheetZ',Z),f('kSheetLean',LEAN)])+'\n}  // namespace tackle\n}  // namespace gl\n'; open(path,'w').write(t)
def sheet(H,end,z,deg,nx=9):
    """grid in the frame of the sheet: + leans the right side down"""
    a=math.radians(deg); V=[]; ys=np.linspace(-end,H.L/2-.07,46)
    for y in ys:
        q=H.sec(y,161); e=[]
        for sd in(1,-1):
            s=np.linspace(0,1.0,201); zz=z-sd*s*math.sin(a); x=s*math.cos(a); h=np.interp(zz,q[2],q[1],left=-1.,right=q[1][-1])+.003; ok=np.where(h>=x)[0]; e.append(float(s[ok[-1]]) if len(ok) and ok[0]==0 else 0.)
        e=e if min(e)>0 or max(e)>.02 else [0.,0.]; V.append([(x,y,0.) for x in np.linspace(-e[1],e[0],nx)])
    V=np.array(V); k=(V[:,-1,0]-V[:,0,0])>.03; return V[k]
def write(b=None):
    import glm; o='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg/story/'; n=0; T=0
    for c,(H,end,_) in BOATS.items():
        for i,z in enumerate(Z):
            for j,d in enumerate(LEAN):
                V=sheet(H,end,z,d); r,k=V.shape[:2]; v=V.reshape(-1,3); q=np.arange((r-1)*(k-1)); ro,cc=divmod(q,k-1); f=ro*k+cc; f=np.concatenate([np.stack([f,f+1,f+k+1],1),np.stack([f,f+k+1,f+k],1)]); no=np.zeros_like(v); no[:,2]=1; nm='boat_bilge_%s%d_%d'%(c,i+1,j+1); glm.write(o+nm+'.glm',v.astype(np.float32),no.astype(np.float32),np.zeros((len(v),0),np.float32),f.astype(np.uint32),[['lake_still',0,len(f)]],step=.001,nbit=8,name='story/'+nm,lib='water_game',kind='water'); n+=1; T+=len(f); b and b.model(nm,'thing')
    print('water in the boats:',n,'sheets,',T,'triangles')
if __name__=='__main__': header(sys.argv[1])
