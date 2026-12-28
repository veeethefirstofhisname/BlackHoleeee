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
def arch(p):
    """the new inside of the coupe leaves the room of the rear wheels free: a soft bulge in the side panel, bench and carpet end before the wheel house. Can be run again at any time"""
    H,v,n,c,f=glm.read(p); v,n=v.astype(np.float64),n.astype(np.float64); x,y,z=v.T; a=np.abs(x); dy,dz=y+1.235,z-.335; r=np.hypot(dy,dz)+1e-9; t=np.clip((r-.415)/.14,0,1); lim=.578+.24*t*t; w=(a>lim)&(y<-.62)&(y>-1.80)&(z<.95)
    g=np.where((t>0)&(t<1),.48*t/.14,0.); s=np.sign(x); inner=w&(n[:,0]*s<0); q=np.stack([-s,g*dy/r,g*dz/r],1); q/=np.linalg.norm(q,axis=1,keepdims=True); n[inner]=q[inner]; v[w,0]=(s*lim)[w]; print('arch: corners moved',int(w.sum()),'of them seen from inside',int(inner.sum()))
    info={b:e for b,e in H.items() if b not in('nv','nt','lo','step','m','cl','cs','parts','size','bytes')}; glm.write(p+'.new',v,n,c,f,H['parts'],H['step'],int(H['m']+1).bit_length(),H['cs'],**info); os.replace(p+'.new',p)
if __name__=='__main__':
    a=sys.argv[1]; keep(); a!='keep' and cut(PK if a=='make' else a.rstrip('/')+'/'); a=='make' and arch(PK+'story/car_coupe.glm')
