"""takes the simple old insides out of the packed cars (coupe_*, jeep_body, bus_body): everything one sees from outside stays triangle for triangle.
st_cars_cut.py keep      copies the packed cars to b3d/keep/cars/ (only if nothing is there yet)
st_cars_cut.py DIR       writes the cut cars into DIR            st_cars_cut.py make    writes them into game/pkg, as the game uses them
The film library lib/cars.blend is not touched. If somebody packs the library cars again (pack.py cars), run `keep` after deleting b3d/keep/cars and then `make` again."""
import sys,os,shutil,json; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import numpy as np,glm
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; PK=B+'game/pkg/'; KP=B+'keep/cars/'
NAMES=['coupe_blue','coupe_silver','coupe_red','coupe_white','jeep_body','bus_body']
def keep():
    os.makedirs(KP,exist_ok=True)
    for n in NAMES:
        for f in(n,n+'_glass'):
            if not os.path.exists(KP+f+'.glm'): shutil.copy2(PK+f+'.glm',KP+f+'.glm')
def platform():
    """the middle points of the triangles of the coupe's floor pan, which stays"""
    R=B+'game/raw/cars/'; J=json.load(open(R+'index.json')); q=next(p for p in J['places'] if p[1].startswith('Platform_blue')); z=np.load(R+J['meshes'][q[1]]['file']); M=np.array(q[2],float).reshape(3,4); v=z['v']@M[:,:3].T+M[:,3]; return v[z['lv'][z['t']]].mean(1)
def goes(n,m,c,lo,hi):
    """which triangles of the material m go: c their middles, lo and hi their corners"""
    x,y,z=c.T; no=np.zeros(len(c),bool); all_=~no
    if n.startswith('coupe'):
        if m=='trim_v': from scipy.spatial import cKDTree; return (cKDTree(platform()).query(c)[0]>.0008)
        if m=='ink_v': return (np.abs(x+.42)<.26)&(y>.1)&(y<.62)&(z>.4)&(z<1.)
    if n=='jeep_body':
        if m in('vinyl_v','trim_v','floor_v'): return all_
        if m=='ink_v': return (np.abs(x)<.76)&(y>.0)&(y<.565)&(z>.80)&(z<1.215)|(np.abs(x+.38)<.27)&(y>0)&(y<.44)&(z>.8)&(z<1.45)
        if m=='under_v': return (np.minimum(np.abs(lo[:,0]),np.abs(hi[:,0]))<.505)&(np.abs(x)>.3)&(z>.57)&(np.abs(y+1.12)<.52)
        if m=='farm_green': return (hi[:,1]<.555)&(np.abs(x)<.838)&(z<1.215)&(lo[:,1]>.36)&(np.abs(x)<.836)
    if n=='bus_body':
        if m in('seat_v','trim_v','pole_v','floor_v'): return all_
        if m=='white_v': return (z>2.55)&(z<2.66)
        if m=='ink_v': return (np.abs(x)<1.03)&(y>3.2)&(y<4.21)&(z>.66)&(z<1.70)
    if n=='bus_body_glass': return (z>2.55)&(z<2.66)&(np.abs(x)<1.)
    return no
def cut(to):
    for n in NAMES+['bus_body_glass']:
        H,v,nn,c,f=glm.read(KP+n+'.glm'); F,P,k=[],[],0; gone={}; v=v.copy()
        for m,s,l in H['parts']:
            t=f[s:s+l].astype(np.int64); q=v[t]; g=goes(n,m,q.mean(1),q.min(1),q.max(1)); gone[m]=int(g.sum()); t=t[~g]
            if n.startswith('coupe') and m=='trim_v' and len(t):                    # the wall of the rear wheel house 35 mm further out, so that it stands behind the new side panel and not in front of it (the tyre begins at .595)
                u=np.unique(t); x,y,z=v[u].T; w=u[(np.abs(x)>.545)&(np.abs(x)<.57)&(y>-1.76)&(y<-.80)&(z>.2)]; v[w,0]=np.sign(v[w,0])*.585
            if len(t): P.append([m,k,len(t)]); F.append(t); k+=len(t)
        info={a:b for a,b in H.items() if a not in('nv','nt','lo','step','m','cl','cs','parts','size','bytes')}; F=np.concatenate(F); size=glm.write(to+n+'.glm.new',v,nn,c,F,P,H['step'],int(H['m']+1).bit_length(),H['cs'],**info); os.replace(to+n+'.glm.new',to+n+'.glm')
        H2,v2,n2,c2,f2=glm.read(to+n+'.glm'); a=np.sort(v[F].reshape(len(F),-1).round(4),0); b=np.sort(v2[f2].reshape(len(f2),-1).round(4),0); assert len(f2)==len(F) and np.abs(a-b).max()<.0003,n; print('CUT %-16s %7d -> %7d triangles, gone %s'%(n,len(f),len(F),{m:k for m,k in gone.items() if k}))
def finer(v,n,c,f,parts,mark,rounds=7):
    """divides every edge that mark(a,b) names (it sees only the places of the two ends, so both sides of a seam are divided alike)"""
    for _ in range(rounds):
        F,P,k,did=[],[],0,0; new={}
        e=np.sort(np.stack([f,np.roll(f,-1,1)],-1).reshape(-1,2),1); m=mark(v[e[:,0]],v[e[:,1]]); u,inv=np.unique(e[m],axis=0,return_inverse=True)
        if not len(u): break
        w=n[u[:,0]]+n[u[:,1]]; w/=np.linalg.norm(w,axis=1,keepdims=True)+1e-12; mid=np.full(len(e),-1); mid[m]=len(v)+inv.ravel(); mid=mid.reshape(-1,3); v=np.vstack([v,(v[u[:,0]]+v[u[:,1]])/2]); n=np.vstack([n,w]); c=np.vstack([c,(c[u[:,0]].astype(np.float64)+c[u[:,1]])/2])
        for q,s0,l in parts:
            t,d=f[s0:s0+l],mid[s0:s0+l]; g=(d>=0).sum(1); o=[t[g==0]]
            for r in range(3):
                x=np.roll(t,-r,1); y=np.roll(d,-r,1); i=(g==1)&(y[:,0]>=0); A,B,C,X=*x[i].T,y[i,0]; o+=[np.stack([A,X,C],1),np.stack([X,B,C],1)]
                i=(g==2)&(y[:,2]<0); A,B,C,X,Y=*x[i].T,y[i,0],y[i,1]; o+=[np.stack([X,B,Y],1),np.stack([A,X,C],1),np.stack([X,Y,C],1)]
            i=g==3; A,B,C=t[i].T; X,Y,Z=d[i].T; o+=[np.stack([A,X,Z],1),np.stack([X,B,Y],1),np.stack([Z,Y,C],1),np.stack([X,Y,Z],1)]
            o=np.concatenate(o); P.append([q,k,len(o)]); F.append(o); k+=len(o)
        f=np.concatenate(F); parts=P
    return v,n,c,f,parts
def arch(p):
    """the new inside of the coupe leaves the room of the rear wheels free: a soft bulge in the side panel, bench and carpet end before the wheel house. Can be run again at any time"""
    H,v,n,c,f=glm.read(p); v,n,c,f=v.astype(np.float64),n.astype(np.float64),np.asarray(c,np.float64),f.astype(np.int64); was=len(f); far=lambda q:np.hypot(q[:,1]+1.235,q[:,2]-.335)
    def mark(a,b): m=(a+b)/2; return (np.linalg.norm(a-b,axis=1)>.014)&(np.abs(m[:,0])>.52)&(far(m)<.60)&(m[:,1]<-.50)&(m[:,2]<.96)&(m[:,2]>.2)
    v,n,c,f,P0=finer(v,n,c,f,H['parts'],mark); x,y,z=v.T; a=np.abs(x); dy,dz=y+1.235,z-.335; r=np.hypot(dy,dz)+1e-9; t=np.clip((r-.454)/.12,0,1); lim=.577+.26*t*t; w=(a>lim)&(y<-.55)&(y>-1.80)&(z<.96)
    g=np.where((t>0)&(t<1),.52*t/.12,0.); s=np.sign(x); inner=w&(n[:,0]*s<0); q=np.stack([-s,g*dy/r,g*dz/r],1); q/=np.linalg.norm(q,axis=1,keepdims=True); n[inner]=q[inner]; v[w,0]=(s*lim)[w]
    F,P,k,gone=[],[],0,0                                                         # the back of the panel, pressed flat against its front, goes
    for m,q0,l in P0:
        e=f[q0:q0+l]; q=v[e]; no=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]); b=w[e].all(1)&((no*n[e].mean(1)).sum(1)*0+n[e].mean(1)[:,0]*np.sign(q[:,0,0])>.0); e=e[~b]; gone+=int(b.sum())
        if len(e): P.append([m,k,len(e)]); F.append(e); k+=len(e)
    f=np.concatenate(F); print('arch: triangles',was,'->',len(f),'corners moved',int(w.sum()),'of them seen from inside',int(inner.sum()),'back faces taken away',gone)
    info={b:e for b,e in H.items() if b not in('nv','nt','lo','step','m','cl','cs','parts','size','bytes')}; glm.write(p+'.new',v,n,c,f,P,H['step'],int(H['m']+1).bit_length(),H['cs'],**info); os.replace(p+'.new',p)
if __name__=='__main__':
    a=sys.argv[1]; keep(); a!='keep' and cut(PK if a=='make' else a.rstrip('/')+'/'); a=='make' and arch(PK+'story/car_coupe.glm')
