"""water seen from the bank: the simulated flow again, refined to a few picture points per facet, with chop, froth on the crests, spray, and stones that are wet where the water reaches them"""
from mats import *
import time
from noise import fbm,ridged,billow,ss
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter,map_coordinates,distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def refine(q,E,yaw,R0=1.3,R1=46.,half=43.,dl=.0024,seed=61):
    """returns new vertices, quads, attributes and which old faces they replace"""
    v,f=q['v'].astype(float),q['f']; rel=v[:,:2]-E[:2]; r=np.hypot(*rel.T); ph=np.degrees(np.arctan2(rel[:,0],rel[:,1]))-yaw; ph=(ph+180)%360-180; near=(r<R1+1.5)&(np.abs(ph)<half+6)|(r<R0+.6); fk=near[f].all(1); F=f[fk]; id_=np.unique(F); m=np.full(len(v),-1); m[id_]=np.arange(len(id_)); Fl=m[F]; lab=connected_components(coo_matrix((np.ones(3*len(Fl)),(np.r_[Fl[:,0],Fl[:,1],Fl[:,2]],np.r_[Fl[:,1],Fl[:,2],Fl[:,3]])),shape=(len(id_),)*2),directed=False)[1]; cnt=np.bincount(lab)
    # water level without the short waves, on a plain raster
    x0,y0=v[id_,0].min()-1,v[id_,1].min()-1; h=.10; nx,ny=int((v[id_,0].max()+1-x0)/h)+1,int((v[id_,1].max()+1-y0)/h)+1; ok=q['dep'][id_]>.01; I=((v[id_,1]-y0)/h).round().astype(int)*nx+((v[id_,0]-x0)/h).round().astype(int); n=np.bincount(I[ok],minlength=nx*ny).reshape(ny,nx).astype(float); z=np.bincount(I[ok],weights=v[id_[ok],2],minlength=nx*ny).reshape(ny,nx); lev=gaussian_filter(z,7.5)/np.maximum(gaussian_filter(n,7.5),1e-4)
    a=np.radians(np.arange(-half,half,np.degrees(dl))+yaw); rr=R0*np.exp(np.arange(int(np.log(R1/R0)/dl))*dl); A,RR=np.meshgrid(a,rr); X,Y=E[0]+RR*np.sin(A),E[1]+RR*np.cos(A); H,W=X.shape; VV,FF,AA=[],[],[]; nv=0; old=np.zeros(len(f),bool); src=[]
    for c in np.argsort(-cnt):
        if cnt[c]<400: break
        k=id_[lab==c]; T=cKDTree(v[k,:2]); d=T.query(np.c_[X.ravel(),Y.ravel()],distance_upper_bound=.075,workers=-1)[0].reshape(H,W); on=d<.07
        if on.sum()<200: continue
        x,y=X[on],Y[on]; Q=LinearNDInterpolator(v[k,:2],np.c_[v[k,2],q['foam'][k],q['dep'][k],q['flow'][k]])(np.c_[x,y]); bad=np.isnan(Q[:,0]); j=T.query(np.c_[x[bad],y[bad]])[1]; Q[bad]=np.c_[v[k,2],q['foam'][k],q['dep'][k],q['flow'][k]][j]; Z,Fo,D,S,P=Q.T
        b=Z-map_coordinates(lev,[(y-y0)/h,(x-x0)/h],order=1,mode='nearest'); Z=Z-.42*np.maximum(b-.02,0)*ss(.12,.40,D); crest=ss(.05,.22,b)
        w1=fbm(x,y,scale=.9,oct=2,seed=seed); w2=fbm(x+31,y,scale=.9,oct=2,seed=seed+1); c1=ridged(x+w1*.30,y+w2*.30,scale=.62,oct=3,seed=seed+2); c2=ridged(x+w2*.09,y+w1*.09,scale=.23,oct=3,seed=seed+3); c3=fbm(x,y,scale=.075,oct=3,seed=seed+4); st=fbm(S*1.2,P*5.5,scale=1.,oct=4,seed=seed+5)
        Fo=np.clip(Fo+crest*(.10+.55*ss(.35,.75,c1))+.30*ss(.62,.92,c2)*ss(.12,.5,Fo),0,1.2); tb=np.clip(.20+1.05*Fo,0,1.15)*ss(.015,.16,D); fr=1-billow(x+w1*.05,y+w2*.05,scale=.135,oct=3,seed=seed+6)*1.9
        Z=Z+tb*((c1-.40)*.085+(c2-.40)*.036+c3*.011)+st*.020*ss(.04,.30,D)+ss(.45,.95,Fo)*fr*.030*ss(.03,.15,D)
        ij=np.full((H,W),-1); ij[on]=np.arange(on.sum()); g=np.stack([ij[:-1,:-1],ij[1:,:-1],ij[1:,1:],ij[:-1,1:]],-1).reshape(-1,4); g=g[(g>=0).all(1)&((D>-.03)[g].any(1))]; VV.append(np.stack([x,y,Z],-1)); FF.append(g+nv); AA.append(np.stack([Fo,D,S,P],-1)); nv+=len(x); src.append(k)
    V=np.concatenate(VV); G_=np.concatenate(FF); A_=np.concatenate(AA)
    if np.cross(V[G_[:,1]]-V[G_[:,0]],V[G_[:,3]]-V[G_[:,0]])[:,2].mean()<0: G_=G_[:,::-1]
    done=np.zeros(len(v),bool); done[np.concatenate(src)]=True; cen=v[f].mean(1); rc=np.hypot(cen[:,0]-E[0],cen[:,1]-E[1]); pc=(np.degrees(np.arctan2(cen[:,0]-E[0],cen[:,1]-E[1]))-yaw+180)%360-180; old=done[f].all(1)&(rc>R0)&(rc<R1)&(np.abs(pc)<half-.3)
    wet=np.where(n>0,z/np.maximum(n,1),np.nan); ii=distance_transform_edt(n==0,return_distances=True,return_indices=True); lv=wet[ii[1][0],ii[1][1]]; lv=gaussian_filter(lv,1.2); lv[ii[0]*h>1.6]=-1e4
    return V,G_,A_,old,(lv,x0,y0,h)
class T_(NT):
    """node builder that adds to a finished material"""
    def __init__(s,mat): s.t=mat.node_tree; s.n=s.t.nodes; s.out=next(n for n in s.n if n.type=='OUTPUT_MATERIAL')
def level_mask(t,lv,reach=.30):
    """1 where a surface point lies below the reach of the water"""
    L,x0,y0,h=lv; ny,nx=L.shape; im=bpy.data.images.get('waterlevel')
    if im is None:
        im=bpy.data.images.new('waterlevel',nx,ny,float_buffer=True,is_data=True); b=np.ones((ny,nx,4),np.float32); b[...,:3]=np.maximum(L,-1000.)[...,None]; im.pixels.foreach_set(b.ravel()); im.update(); im.pack()
    P=t('NewGeometry').outputs['Position']; s=t('SeparateXYZ',{0:P}); uv=t('CombineXYZ',{0:t.math('DIVIDE',t.math('SUBTRACT',s.outputs[0],x0-h/2),nx*h),1:t.math('DIVIDE',t.math('SUBTRACT',s.outputs[1],y0-h/2),ny*h)}); q=t('TexImage',{'Vector':uv.outputs[0]}); q.image=im; q.extension='EXTEND'; lev=t('SeparateColor',{0:q.outputs[0]}).outputs[0]
    n=t.math('ADD',t.math('MULTIPLY',noise(t,P,1.7,4.),.55),t.math('MULTIPLY',noise(t,P,9.,5.,.65),.45)); up=t.math('SUBTRACT',s.outputs[2],lev); return t.math('SUBTRACT',1.,t.ramp(t.math('DIVIDE',t.math('ADD',up,.02),t.math('MULTIPLY',n,reach*2.)),[(.72,0),(1.,1)]))
def wet_stones(mats_,lv):
    """dark and glossy up to the splash line"""
    n=0
    for m in mats_:
        nt=m.node_tree; pb=[k for k in nt.nodes if k.type=='BSDF_PRINCIPLED']
        if not pb: continue
        t=T_(m); w=level_mask(t,lv)
        for b in pb:
            for sock,fn in(('Base Color',lambda c:(lambda d:t.mix(w,d,t.mix(1,d,(.40,.41,.40),'MULTIPLY')))(t.mix(1,c,(.70,.76,.78),'MULTIPLY'))),('Roughness',lambda r:t.math('ADD',t.math('MULTIPLY',r,t.math('SUBTRACT',1.,w)),t.math('MULTIPLY',w,.13)))):
                i=b.inputs[sock]; old=i.links[0].from_socket if i.is_linked else (tuple(i.default_value) if sock=='Base Color' else i.default_value); [nt.links.remove(l) for l in list(i.links)]; r=fn(old); nt.links.new(r.outputs[0] if hasattr(r,'outputs') else r,i)
            sp=b.inputs.get('Specular IOR Level'); 
            if sp is not None and not sp.is_linked: sp.default_value=max(sp.default_value,.5)
            n+=1
    print('WET stones: materials',n)
def spray(V,A,q,E,mat,coll,n=9000,far=26.,seed=5):
    """drops thrown up where the water breaks, each drawn as far as it flies while the shutter is open"""
    g=np.random.default_rng(seed); r=np.hypot(V[:,0]-E[0],V[:,1]-E[1]); p=ss(.62,1.05,A[:,0])*r**2*(r<far)*(r>2.2)*(A[:,1]>.04); i=g.choice(len(V),n,p=p/p.sum()); vel=q['vel']; j=cKDTree(vel[:,2:4]).query(V[i,:2])[1]; u=vel[j,:2]*g.uniform(.2,.9,(n,1)); up=g.normal(0,.9,n); s=np.c_[u+g.normal(0,.35,(n,2)),up]; P=V[i]+np.c_[g.normal(0,.05,(n,2)),np.minimum(g.exponential(.055,n),.42)]; d=s/250.; k=3; X=np.stack([P+d*(t_-.5) for t_ in np.linspace(0,1,k)],1)
    rad=np.repeat(np.clip(np.exp(g.normal(np.log(.0016),.42,n)),.0007,.0042)[:,None],k,1); c=bpy.data.hair_curves.new('spray'); c.add_curves([k]*n); c.points.foreach_set('position',X.astype(np.float32).ravel()); c.points.foreach_set('radius',rad.astype(np.float32).ravel()); c.materials.append(mat); o=bpy.data.objects.new('spray',c); coll.objects.link(o); x=c.attributes.new('al','FLOAT','CURVE'); x.data.foreach_set('value',np.full(n,.75,np.float32)); return o
def closeup(eye,yaw,gravel=True,stand=(),**k):
    t0=time.time(); q=np.load(G+'water.npz'); q={n:q[n] for n in('v','f','foam','dep','flow','vel')}; E=np.array(eye,float); R=None
    if gravel: import gravel as gv_; R=gv_.survey(q,E,keep=stand); q=gv_.drain(q,R,E)
    V,F,A,old,lv=refine(q,E,yaw,**k); o=bpy.data.objects['stream']; C=o.users_collection[0]; m=o.data.materials[0]; me=o.data; keep=q['f'][~old]; u=np.unique(keep); mp=np.full(len(q['v']),-1); mp[u]=np.arange(len(u)); at=lambda a,fo,d:{'foam':fo,'dep':d,'flow':np.c_[a,np.zeros(len(a))]}
    bpy.data.objects.remove(o,do_unlink=True); bpy.data.meshes.remove(me); mesh('stream',q['v'][u],mp[keep],mat=m,coll=C,attrs=at(q['flow'][u],q['foam'][u],q['dep'][u])); mesh('stream_near',V,F,mat=m,coll=C,attrs=at(A[:,2:4],A[:,0],A[:,1]))
    fm=next((x.data.materials[0] for x in C.objects if x.name.split('.')[0]=='mist'),None)
    if fm: spray(V,A,q,E,fm,C)
    bm=set()
    if R: P_,m_=gv_.bank(R); bm={m_}; gv_.instancer('bank_stones',P_,next(c for c in bpy.data.collections if c.name.split('.')[0]=='stones'))
    wet_stones({s.material for st in bpy.data.collections if st.name.split('.')[0]=='stones' for x in st.objects for s in x.material_slots if s.material}|bm,lv); print('CLOSE WATER',len(V),'points instead of',int(old.sum()),'faces,',round(time.time()-t0,1),'s',flush=True)
