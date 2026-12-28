"""turns round the triangles that look the wrong way: Unreal does not draw the back of a surface (Blender does, so nobody notices it there).
turn.py count [NAME ...]    how many there are in the packed models, by library, and how large they are on materials with one side; a NAME is the beginning of a path below pkg/
turn.py make  [NAME ...]    turns them (and their directions) in the .glm files; a second run finds nothing more
pack.py asks wrong() itself, so what is packed from now on is right at once"""
import sys,os,json,re,numpy as np; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
PK='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg/'; LAND=('land/','crag/','far/','lake/','water/','woods/')
def wrong(v,t,step=1e-5,room=.60):
    """bool for every triangle.   v: points (n,3), t: triangles (m,3) as numbers of points
    Points at the same place count as one; neighbours have to use their common edge in opposite directions. A body whose faces disagree is put right as a whole:
    when it is closed its volume decides, when it is open the side with the larger area wins. A body that agrees with itself but is inside out is turned only when it is closed and
    thin (less than `room` metres in one direction, or in the middle less than 25 cm): the inside of a room is a closed box that looks inwards on purpose"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    v=np.asarray(v,float); t=np.asarray(t).astype(np.int64); m=len(t); out=np.zeros(m,bool)
    if not m: return out
    g=np.unique(np.round(v/step).astype(np.int64),axis=0,return_inverse=True)[1].reshape(-1)[t]; n=int(g.max())+1; ok=(g[:,0]!=g[:,1])&(g[:,1]!=g[:,2])&(g[:,2]!=g[:,0]); F=np.flatnonzero(ok); g=g[ok]
    if not len(F): return out
    a=g.reshape(-1); b=np.roll(g,-1,1).reshape(-1); own=np.repeat(F,3); up=a<b; key=np.where(up,a*n+b,b*n+a); o=np.argsort(key,kind='stable'); _,st,cn=np.unique(key[o],return_index=True,return_counts=True); two=st[cn==2]; i,j=o[two],o[two+1]; same=up[i]==up[j]; fi,fj=own[i],own[j]
    e0=np.r_[fi,fi+m]; e1=np.r_[np.where(same,fj+m,fj),np.where(same,fj,fj+m)]; lab=connected_components(coo_matrix((np.ones(len(e0),np.int8),(e0,e1)),shape=(2*m,2*m)),directed=False)[1]; p,q=lab[:m],lab[m:]; body=np.minimum(p,q); keep=p==body; nb=int(body.max())+1      # every triangle twice, as it is and turned round: a body falls into two halves
    P=v[t]; mid=np.zeros((nb,3)); w=np.bincount(body,minlength=nb).astype(float); mid=np.stack([np.bincount(body,P[...,k].mean(1),minlength=nb) for k in range(3)],1)/np.maximum(w,1)[:,None]; Q=P-mid[body][:,None]; c=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); area=np.linalg.norm(c,axis=1)/2; vol=np.einsum('ij,ij->i',Q[:,0],np.cross(Q[:,1],Q[:,2]))/6; s=np.where(keep,1.,-1.)
    V=np.bincount(body,vol*s,minlength=nb); A=np.bincount(body,area*s,minlength=nb); openb=np.zeros(nb,bool); openb[body[own[np.repeat(st,cn)[np.repeat(cn,cn)!=2]]]] = True if (cn!=2).any() else False
    openb[:]=False; bad=np.repeat(cn!=2,cn); openb[body[own[o[bad]]]]=True; mixed=np.bincount(body,keep,minlength=nb); mixed=(mixed>0)&(mixed<w); twist=np.zeros(nb,bool); twist[body[p==q]]=True
    lo=np.full((nb,3),1e9); hi=-lo; [np.minimum.at(lo,body,P[:,k]) for k in range(3)]; [np.maximum.at(hi,body,P[:,k]) for k in range(3)]; thin=((hi-lo).min(1)<room)|(2*np.abs(V)<.25*np.abs(A)); size=np.abs(np.bincount(body,area,minlength=nb))**1.5
    # a long beam that lies askew is thin as well: twice its volume by its skin
    side=np.where(openb,A>=0,V>=0); turn_half=~side                                       # True: the half called keep is the wrong one
    out=np.where(turn_half[body],keep,~keep); agree=~mixed; stay=twist|(agree&(openb|~thin|(np.abs(V)<1e-6*size))); out[stay[body]]=False; out[~ok]=False; return out
def turned(n,c,v,f,q):
    """the arrays of a model with the triangles q the other way round; corners that both kinds use are doubled"""
    f=f.astype(np.int64).copy(); f[q]=f[q][:,[0,2,1]]; good=np.zeros(len(v),bool); good[f[~q]]=True; bad=np.zeros(len(v),bool); bad[f[q]]=True; both=np.flatnonzero(good&bad); n=n.copy(); n[bad&~good]*=-1
    if len(both): to=np.arange(len(v)); to[both]=len(v)+np.arange(len(both)); f[q]=to[f[q]]; v=np.concatenate([v,v[both]]); n=np.concatenate([n,-n[both]]); c=np.concatenate([c,c[both]])
    return n,c,v,f
def sides():
    """names of the materials that show both sides"""
    m=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/../looks/materials.json')); two={x['name'] for x in m['masters'] if x['two_sided']}; return {i['name'] for i in m['instances'] if i['master'] in two}
def one(job):
    import glm; path,make,two=job; H,v,n,c,f=glm.read(path); lib=H.get('lib',''); q=wrong(v.astype(float),f); w=int(q.sum()); P=v[f[q]].astype(float) if w else np.zeros((0,3,3)); ar=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1)/2; S={}
    for s,a,k in H['parts']:
        m=q[a:a+k]; single='MI_%s__%s'%(lib,'__'.join(re.sub(r'[^A-Za-z0-9_]','_',x.replace('-','m')) for x in s.split('#'))) not in two
        if m.any() and single: x=np.flatnonzero(m)+a; r=np.searchsorted(np.flatnonzero(q),x); S[s]=round(float(ar[r].sum()),4)
    if w and make:
        n2,c2,v2,f2=turned(n,c,v,f,q); again=int(wrong(v2.astype(float),f2).sum()); info={k:x for k,x in H.items() if k not in('nv','nt','lo','step','m','cl','cs','parts','size','bytes')}; glm.write(path+'.new',v2,n2,c2 if c.shape[1] else None,f2,H['parts'],H['step'],int(H['m']).bit_length()+1,H['cs'],**info)
        h,a,b,e,g=glm.read(path+'.new'); assert h['nt']==H['nt'] and [p[2] for p in h['parts']]==[p[2] for p in H['parts']] and set(h)==set(H),path; d=np.abs(a[g].reshape(-1,3)-v2[f2].reshape(-1,3)).max(); assert d<H['step']*.51,(path,d); os.replace(path+'.new',path); return path[len(PK):],lib,len(f),w,S,again
    return path[len(PK):],lib,len(f),w,S,0
if __name__=='__main__':
    import glob; from multiprocessing import get_context; do=sys.argv[1]; A=sorted(p for p in glob.glob(PK+'**/*.glm',recursive=True) if not p[len(PK):].startswith(LAND) and (len(sys.argv)<3 or p[len(PK):].startswith(tuple(sys.argv[2:])))); A.sort(key=os.path.getsize,reverse=True); two=sides(); L={}
    with get_context('fork').Pool(int(os.environ.get('N','2')),maxtasksperchild=40) as pool:
        for nm,lib,nt,w,S,again in pool.imap_unordered(one,[(p,do=='make',two) for p in A]):
            e=L.setdefault(lib,[0,0,0,0.,[],0]); e[0]+=1; e[1]+=nt; e[2]+=w; e[3]+=sum(S.values()); e[5]+=again
            if S: e[4].append((round(sum(S.values()),3),nm,max(S,key=S.get)))
    for lib,e in sorted(L.items(),key=lambda x:-x[1][3]): print('%-13s %4d models %9d triangles, wrong way round %7d, on materials with one side %8.2f m2%s  '%(lib,*e[:4],'' if do!='make' else ', left %d'%e[5]),sorted(e[4],reverse=True)[:3])
