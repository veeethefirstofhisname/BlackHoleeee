"""is the inside of a car closed? Rays from the eyes of everybody in the car: what does one see first that belongs to the outside, and where does one look through a crack?
bl.sh -P st_cars_holes.py -- [DIR of the cut cars]      prints per car and eye the share of rays that meet nothing, and what of the outside is seen from inside with one place of each"""
import sys,os; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool'); from st_lib import *; import glm,subprocess; from mathutils.bvhtree import BVHTree; from mathutils import Vector
a=args(); PG=(a[0].rstrip('/') if a else PK.rstrip('/'))+'/'; EYES=dict(coupe_blue=[(-.42,-.05,1.06),(.40,-.05,1.06),(-.36,-.88,1.10),(0,.35,.75)],jeep_body=[(-.38,-.19,1.52),(.38,-.19,1.52),(.32,-1.2,1.60),(-.38,.15,.95)],bus_body=[(-.55,3.05,1.83),(.3,3.1,2.0),(-.42,-.9,1.75),(.83,-3.7,1.75),(.2,.5,1.0)])
EXE=os.environ.get('GL_BUILD','/tmp/claude-0/s/952884577171/scratchpad/work/cars/build')+'/test_cabin'
def tris(p): H,v,n,c,f=glm.read(p); m=[]; [m.extend([q[0]]*q[2]) for q in H['parts']]; return v,f,m
for car,E in EYES.items():
    V,F,M,o=[],[],[],0
    for x in('','_glass'): p=PG+car+x+'.glm'; p=p if os.path.exists(p) else PK+car+x+'.glm'; v,f,m=tris(p); V.append(v); F.append(f+o); M+=['OUT '+q+x for q in m]; o+=len(v)
    for l in subprocess.run([EXE,'poses',car,'0','0','0','0'],capture_output=True,text=True).stdout.splitlines():
        w=l.split(); n=w[0].split('/')[-1]; T=np.array(w[1:],float).reshape(3,4); z=np.load(B+'geo/cars_%s.npz'%n)
        for a_,b_ in(('sv','st'),('kv','kq'),('fv','fq')):
            if a_ in z and 'wiper' not in n: q=z[b_]; q=q if q.shape[1]==3 else np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); V.append(z[a_]@T[:,:3].T+T[:,3]); F.append(q+o); o+=len(z[a_]); M+=[n]*len(q)
    V=np.concatenate(V); F=np.concatenate(F).astype(int); t=BVHTree.FromPolygons(V.tolist(),F.tolist()); N=30000; i=np.arange(N)+.5; u=1-2*i/N; ph=i*math.pi*(3-5**.5); D=np.stack([np.sqrt(1-u*u)*np.cos(ph),np.sqrt(1-u*u)*np.sin(ph),u],1)
    R=dict(coupe_blue=2.4,jeep_body=2.4,bus_body=5.)[car]; bad={}                               # from outside: does anything of the new inside stand in front of the old shell?
    for i in range(26):
        an=i*2*math.pi/13; o_=Vector((math.sin(an)*R*1.5,math.cos(an)*R*1.7,.35 if i<13 else R*1.1))
        for x_ in np.linspace(-1.2,1.2,60):
            for y_ in np.linspace(-R*.95,R*.95,130 if R<3 else 220):
                g=Vector((x_,y_,.45+.9*((i*7+len(bad))%3)/2)); d=(g-o_).normalized(); h=t.ray_cast(o_,d)
                if h[0] is not None and not M[h[2]].startswith('OUT'): b=bad.setdefault((M[h[2]],tuple(np.round(np.array(h[0])*4)/4)),[0,tuple(round(q,3) for q in h[0])]); b[0]+=1
    print('POKES %-10s'%car,sorted([(k,m,p) for (m,_),(k,p) in bad.items()],reverse=True)[:14],flush=True)
    for e in E:
        none=0; seen={}; ex=[]
        for d in D:
            h=t.ray_cast(Vector(e),Vector(d))
            if h[0] is None: none+=1; ex.append(d) if len(ex)<3 else 0
            elif M[h[2]].startswith('OUT'): s=seen.setdefault(M[h[2]][4:],[0,None]); s[0]+=1; s[1]=s[1] or tuple(round(x,2) for x in h[0])
        print('HOLES %-10s eye %s nothing %d %s of %d; outside seen: %s'%(car,e,none,[tuple(d.round(2).tolist()) for d in ex],N,', '.join('%s %d %s'%(k,*v) for k,v in sorted(seen.items(),key=lambda q:-q[1][0]) if v[0]>2)),flush=True)
