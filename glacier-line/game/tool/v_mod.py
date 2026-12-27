"""looks at the masonry pieces, put together: v_mod.py out.jpg"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np; from view import Scene,turn
S=Scene(); g=np.random.default_rng(3); W={}
def put(n,x,y,z,a=0.): W.setdefault('mod/'+n,[]).append(turn(x,y,z,a))
def tilt(x,y,z,b): c,s=np.cos(b),np.sin(b); return [[1,0,0,x],[0,c,-s,y],[0,s,c,z]]
b=-.125
for r in range(4):
    for i in range(7): W.setdefault('mod/wall_%d'%g.integers(6),[]).append(tilt(-6+2*i+(r%2),-(r+1)*np.sin(-b),-(r+1)*np.cos(b),b))
for i in range(3): put('coping_%d'%i,-6+2*i,0,0)
for i in range(2): put('parapet_%d'%i,.4+i*3.7,.44,.0)
for i in range(3): put('guard_%d'%i,-5+i*1.8,1.6,.0)
[S.add(k,v) for k,v in W.items()]; out=sys.argv[1]; S.draw(out,(-1.,-4.2,.2),12,-9,62,1280,720,sun=(215.,38.),size=14.,centre=(1,0,-1)); S.draw(out.replace('.jpg','b.jpg'),(1.2,2.6,1.6),200,-22,55,1280,720,sun=(150.,38.),size=14.,centre=(1,0,-1))
