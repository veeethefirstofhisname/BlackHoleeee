"""the models of the libraries -> one file for every thing that stands in the game: python pack.py library [library ...]"""
import sys; sys.dont_write_bytecode=True; T='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/'; sys.path.insert(0,T+'tool')
import json,re,os,time,numpy as np,hl_gen,glm,turn
from hl_code import PIVOT
import meshoptimizer as mo
# where every layer of the models goes: four pairs of texture coordinates are all that Nanite keeps
CH=dict(UV=(0,1),lane=(0,),quay=(1,),a=(2,),rock=(2,),c=(2,),la=(2,),tip=(2,),h=(2,),sid=(3,),gravel=(3,),rnd=(3,),tone=(4,),mead=(4,),foam=(4,),cr=(5,),path=(5,),dep=(5,),cav=(6,),edge=(6,),wet=(7,),tc=(3,4,5),Attribute=(3,4,5),flow=(2,3),snow=(2,),rib=(3,),bed=(4,),wood=(5,),bare=(6,),green=(7,))
STEP=dict(UV=1/8192.,sid=1.,tc=1/4096.,flow=1/1024.)                                   # everything else: 1/255 of a mask or finer
SPLIT=dict(via=64.,cliff=64.,water=80.,x_land=0.); FINE=dict(loco=.0002,coach=.0002,cars=.0002,table=.00005,props=.0002,plants=.0002,houses=.0004,village=.0004)
def kind(g):
    """glass (seen through, not for Nanite), water, or a normal surface"""
    return {'8095':'glass','36db':'glass','6796':'water','de04':'water','4111':'water'}.get(g.name[-4:],'solid')
def islands(n,t):
    p=np.arange(n)
    while True:
        q=np.minimum.reduce([p[t[:,0]],p[t[:,1]],p[t[:,2]]]); r=p.copy(); [np.minimum.at(r,t[:,i],q) for i in range(3)]; r=r[r]
        if (r==p).all(): return p
        p=r
def layer(z,j,dom,lo,vi,tri): a=z['a_%d'%j]; a=a[vi] if dom=='POINT' else a[lo] if dom=='CORNER' else a[np.repeat(tri,3)]; return a.reshape(len(vi),-1).astype(np.float32)
def corners(lib,key,m,M,G,need,col):
    """one object as loose corners: place, direction, channels and the material of every triangle"""
    z=np.load(T+'raw/'+lib+'/'+m['file']); t=z['t']; lo=t.reshape(-1); vi=z['lv'][lo]; v=z['v'].astype(np.float64); C=np.zeros((len(vi),8),np.float32); names=[a for a,_,_ in m['layers']]; mats=[x for x in m['mats']]; want=set().union(*[need.get(x,set()) for x in mats if x]) if mats else set(); used=set()
    for w in want:
        if w=='UV': js=[j for j,(a,d,ty) in enumerate(m['layers']) if ty=='FLOAT2' and a not in('branch_id',)]; j=js[0] if js else None
        else: j=names.index(w) if w in names else None
        if j is None: continue
        x=layer(z,j,m['layers'][j][1],lo,vi,np.arange(len(t)))
        if w=='tc':                                                                      # boards carry a random shift of up to 60 m: keep it below 4 m, that is more exact in the engine
            p=islands(len(v),vi.reshape(-1,3))[vi]; mn=np.full((len(v),3),1e9); [np.minimum.at(mn[:,i],p,x[:,i]) for i in range(3)]; x=x-(np.floor(mn[p]/4.)*4.).astype(np.float32)
        for k,ch in enumerate(CH[w]): C[:,ch]=x[:,min(k,x.shape[1]-1)]; used.add(ch)
    M=np.array(M,float).reshape(3,4); n=z['n'][lo].astype(np.float64)/32767; N=np.linalg.inv(M[:,:3]).T; n=n@N.T; n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12); p=(v@M[:,:3].T+M[:,3])[vi]
    if np.linalg.det(M[:,:3])<0: fl=np.arange(len(p)).reshape(-1,3)[:,::-1].reshape(-1); p,n,C=p[fl],n[fl],C[fl]
    k=turn.wrong(v,z['lv'][t])                                                                 # what looks inwards is turned round: Blender shows both sides, Unreal only one
    if k.any(): f=np.arange(len(p)).reshape(-1,3); f[k]=f[k][:,[0,2,1]]; f=f.reshape(-1); p,n,C=p[f],n[f],C[f]; n[np.repeat(k,3)]*=-1
    sl=[None if x is None else x+(('#%02x%02x%02x'%tuple(int(round(min(max(q,0),1)*255)) for q in col[:3])) if x in G and 'OCOL' in G[x].geo and col else '') for x in mats] or [None]; return p,n,C,np.array([sl[min(i,len(sl)-1)] or '' for i in z['tm']]) if len(sl)>1 else np.full(len(t),sl[0] or ''),used
def weld(p,n,C,mat,name,lib,used,info,split=0.,step=.0005):
    """same corners become one; written part by part"""
    out=[]; slots=sorted(set(mat.tolist())); ce=p.reshape(-1,3,3).mean(1); cell=np.floor(ce[:,:2]/split).astype(int) if split and np.ptp(p,0)[:2].max()>1.6*split and len(mat)>200000 else np.zeros((len(ce),2),int); ch=sorted(used); w=(max(ch)//2+1)*2 if ch else 0
    qb=14 if lib in('loco','coach','cars','table') or lib.startswith('st_') else 12; m_=(1<<(qb-1))-1; cs=[1/8192.]*8
    for a in info: 
        for c in CH[a]: cs[c]=STEP.get(a,1/1023.)
    for cx,cy in np.unique(cell,axis=0):
        k=(cell==(cx,cy)).all(1); idx=np.flatnonzero(k); idx=idx[np.argsort(np.searchsorted(slots,mat[idx]),kind='stable')]; e=(idx[:,None]*3+np.arange(3)).reshape(-1); P,N,K=p[e],n[e],C[e][:,:w]; q=np.round(P/step).astype(np.int64); o=np.round(glm.octa(N)*m_).astype(np.int32); r=np.round(K/np.array(cs[:w])).astype(np.int32) if w else np.zeros((len(e),0),np.int32)
        h=np.zeros(len(e),np.uint64); rows=np.concatenate([q,o,r],1).astype(np.int64)
        for c in range(rows.shape[1]): h^=rows[:,c].view(np.uint64)+np.uint64(0x9E3779B97F4A7C15)+(h<<np.uint64(6))+(h>>np.uint64(2)); h*=np.uint64(0xff51afd7ed558ccd); h^=h>>np.uint64(33)
        _,i0,inv=np.unique(h,return_index=True,return_inverse=True); assert (rows[i0][inv.reshape(-1)]==rows).all(),'two different corners joined'; f=inv.reshape(-1,3); bad=(f[:,0]==f[:,1])|(f[:,1]==f[:,2])|(f[:,0]==f[:,2]); sm=np.searchsorted(slots,mat[idx]); f=f[~bad]; sm=sm[~bad]; F=[]; parts=[]
        if not len(f): continue
        for s in np.unique(sm):
            g=f[sm==s].astype(np.uint32).reshape(-1).copy(); b=np.zeros(len(g),np.uint32); mo.optimize_vertex_cache(b,g,len(g),len(i0)); parts.append([slots[s],sum(len(x) for x in F)//3,len(b)//3]); F.append(b)
        nm=name+('' if len(np.unique(cell,axis=0))==1 else '_%d_%d'%(cx,cy)); out.append((nm,P[i0],N[i0],K[i0] if w else None,np.concatenate(F).reshape(-1,3),parts,step,qb,cs[:w]))
    return out
ONE={'via':('viaduct',{'stones':'stones','mortar':'mortar','track':'track','railing_in':'railing','railing_out':'railing'}),'cliff':('cliff',{k:k for k in('rock_face','rock_cut','rock_plug','portal_stones','portal_mortar','portal_kit')})}
SINGLE={'_ballast','_ger','broadleaf','broad_far','spruce_near','spruce_far','broad','bush','fern','flowers','grass','grass_far','herbs','stones','tall','dry','fire','green','hawk'}   # every object of these is a thing of its own
def plan(lib,I):
    """name of the thing -> its objects"""
    A={}
    for c,key,M,inst,par,rid,hid in I['places']:
        if not I['meshes'].get(key): continue
        b=key.split('|')[0]; b=re.sub(r'^.*:','',b)
        if lib in ONE:
            if c=='_ballast': A.setdefault('ballast_'+b[-1],[]).append((key,M)); continue
            if b in ONE[lib][1]: A.setdefault(ONE[lib][1][b],[]).append((key,M))
            continue
        if c in SINGLE: A.setdefault('%s_%s'%(lib,b) if c!='_ger' else b,[]).append((key,M)); continue
        if lib=='table': A.setdefault('table_%s_%s'%(c,re.sub(r'_\d+$','',re.sub(r'_\d+$','',b)) if c!='wall' else b),[]).append((key,M)); continue
        A.setdefault(c if lib!='village' or c!='village' else 'lakeside',[]).append((key,M))
    return A
def run(lib):
    t0=time.time(); I=json.load(open(T+'raw/'+lib+'/index.json')); L,D=hl_gen.build([lib]); G={}; need={}; os.makedirs(T+'pkg',exist_ok=True); tot=[0,0,0]; col=json.load(open(T+'raw/colours.json')).get(lib,{}) if os.path.exists(T+'raw/colours.json') else {}; rep=[]
    for g in L:
        w=set(g.attr); w|={'UV'} if {'UV','TX'}&g.geo else set(); w={'UV' if x in('UVMap','UVTex') else x for x in w}
        for l,m,_ in g.m: G[m]=g; need[m]=w
    story=lib.startswith('st_'); os.makedirs(T+'pkg/story',exist_ok=True)
    for name,obs in plan(lib,I).items():
        S=[corners(lib,k,I['meshes'][k],M,G,need,col.get(k.split('|')[0])) for k,M in obs]; p,n,C=(np.concatenate([s[i] for s in S]) for i in range(3)); at=PIVOT.get(name) or (PIVOT.get(lib) if not name.startswith('ballast_') else None) or (0.,0.,0.); mat=np.concatenate([s[3] for s in S]); used=set().union(*[s[4] for s in S]); base=np.array([x.split('#')[0] for x in mat]) if any('#' in x for x in set(mat.tolist())) else mat; u=np.unique(base); kd={x:kind(G[x]) if x in G else 'solid' for x in u}; info=set().union(*[need.get(x,set()) for x in u])
        for kn in('solid','glass','water'):
            k=np.isin(base,[x for x in u if kd[x]==kn])
            if not k.any(): continue
            e=np.repeat(k,3); nm='story/'*story+name+('' if kn!='glass' else '_glass')
            for a in weld(p[e]-np.array(at),n[e],C[e],mat[k],nm,lib,used,info,SPLIT.get(lib,0.),FINE.get(lib,.0002 if story else .0005)):
                b=glm.write(T+'pkg/'+a[0]+'.glm',a[1],a[2],a[3],a[4],a[5],step=a[6],nbit=a[7],cstep=a[8],name=a[0],lib=lib,kind=kn,at=list(at)); tot[0]+=1; tot[1]+=len(a[4]); tot[2]+=b; rep.append((b,a[0],len(a[4])))
    print('PACK',lib,'files',tot[0],'triangles %.2f M'%(tot[1]/1e6),'%.1f MB'%(tot[2]/1e6),'%.2f bytes per triangle'%(tot[2]/max(tot[1],1)),round(time.time()-t0,1),'s; largest',[(n,t,b//1000) for b,n,t in sorted(rep,reverse=True)[:4]],flush=True)
if __name__=='__main__':
    for l in sys.argv[1:]: run(l)
