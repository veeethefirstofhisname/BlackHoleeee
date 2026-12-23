"""does any vehicle or walker run through a thing that stands in the village (table, crate, parked car, lamp, bench, fence, tree)? uses the lists the scene is built from"""
import sys,math,re; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np,moves,village as VV; G=moves.B+'geo/'
s=open(moves.B+'py/scene.py').read(); a=s.index('def village_props'); b=s.index("cars=[p for p in P if p[0]=='covered_car']",a); body=s[a:b].split('\n',2)[2]; body='\n'.join(l[4:] for l in body.split('\n')); g=dict(np=np,math=math,G=G,VV=VV); exec(body,g); P=[(p[0],p[1],p[2]) for p in g['P']]
R=dict(covered_car=1.1,washing_0=.3,washing_1=.3,trampoline=1.6,bed=.7,wooden_picnic_table=.9,outdoor_table_chair_set_01=1.2,bale_a=.6,bale_b=.8,round_wooden_table_01=.7,water_manhole_cover=-9,garden_gnome=.1,poles=.2,wooden_ladder_02=.2)
T=[(n,x,y,R.get(n,.35)) for n,x,y in P]
c=[('cafe table',-221.6+(i-1)*2.7,2241.3+j*2.7,1.15) for i in range(3) for j in range(2)]; T+=c
import importlib.util
src=open(moves.B+'py/b_village.py').read(); T.append(('fountain',-203.6,2188.,1.85)); T+= [('fence',*(np.array(u)*(1-t)+np.array(w)*t),.08) for L in re.findall(r'fence\(K,(\[\(.*?\)\])\)',src) for q in [eval(L)] for u,w in zip(q[:-1],q[1:]) for t in np.linspace(0,1,40)]
for v in ('vil_s1','vil_s2','village'):
    q=np.load(G+f'view_{v}.npz',allow_pickle=True); T+=[('tree',x,y,.35) for x,y in q['near_trees'][:,:2]]+[('broadleaf',x,y,.4) for x,y in q['broad'][:,:2]]
T=[t for t in T if -290<t[1]<-120 and 2040<t[2]<2290]; X=np.array([t[1:] for t in T]); print(len(T),'things')
hs=[(t,px,py,c_,s_,hw,hd) for (t,a_,b_,k_),(px,py,c_,s_,hw,hd) in zip(VV.VILH,VV.pads(VV.VILH))]
for clip,n in(('s1',240),('s2',200),('ov',250)):
    n=int(dict(q.split('=') for q in sys.argv[1:]).get(clip,n)); O=list(moves.load(clip))                      # s2=376 looks further ahead
    for i,a_ in enumerate(O):                                                          # do any two come too close to each other?
        for b_ in O[i+1:]:
            near=[]
            for f in range(0,n,2):
                A,C=a_.at(f),b_.at(f); g=[(np.array([o.h[0],o.h[1]]) if isinstance(o,moves.Drive) else np.array([.30,.22])) for o in(a_,b_)]
                if np.hypot(*(A[:2,3]-C[:2,3]))>g[0].max()+g[1].max()+1.: continue
                P=lambda M,h:(M@np.array([[sx*h[0],sy*h[1],0,1.] for sx in np.linspace(-1,1,5) for sy in np.linspace(-1,1,9)]).T)[:2].T; e=np.sqrt(((P(A,g[0])[:,None]-P(C,g[1])[None])**2).sum(-1).min()); near.append((e,f))
            if near and min(near)[0]<.25: print(clip,a_.n,'and',b_.n,'come within',round(min(near)[0],2),'m in picture',min(near)[1])
    for o in O:
        hit={}
        for f in range(0,n,2):
            M=o.at(f); hx,hy=(o.h[0],o.h[1]) if isinstance(o,moves.Drive) else(.32,.25); d=X[:,:2]-M[:2,3]; u,w=d@M[:2,0],d@M[:2,1]; e=np.hypot(np.maximum(np.abs(u)-hx,0),np.maximum(np.abs(w)-hy,0))-X[:,2]
            for i in np.flatnonzero(e<0): k=(T[i][0],round(T[i][1],1),round(T[i][2],1)); hit.setdefault(k,[f,f,0.]); hit[k][1]=f; hit[k][2]=min(hit[k][2],float(e[i]))
            for t,px,py,c_,s_,hw,hd in hs:                                                # houses: their pads are 60 cm bigger than the walls
                for sx in(-1,0,1):
                    for sy in(-1,-.5,0,.5,1): p=(M@np.array([sx*hx,sy*hy,0,1.]))[:2]-(px,py); 
                    if abs(p@(c_,s_))<hw-.6 and abs(p@(-s_,c_))<hd-.6: hit.setdefault(('house '+t,round(px,1),round(py,1)),[f,f,0.])[1]=f
        for k,(f0,f1,e) in hit.items(): print(clip,o.n,'meets',k,'in pictures',f0,'to',f1,'depth',round(-e,2),'m')
