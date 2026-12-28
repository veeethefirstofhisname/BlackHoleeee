"""the package gallery: over the stream, along the cliff, behind the waterfall, through iron door seven and the mountain to the hidden siding.
     st.sh gallery                 every step
     python tool/st_gallery_holes.py    opens the great cliff behind the waterfall (after every new make of the cliff), then hull.py all"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from st_gallery_base import *
from st_gallery_wood import Wood
import st_gallery_tube as TB, st_gallery_out as O, st_gallery_door as D, st_gallery_things as T, st_gallery_solid as S_, st_gallery_data as DA
PART=None; NTUBE=len(TB.SEC)
MODELS={'stones':['gallery_stones'],'path':['gallery_path'],'hollow':['gallery_hollow'],'rope':['gallery_rope_%d'%k for k in(1,2,3)],'door':['gallery_door','gallery_door_leaf','gallery_door_wheel','gallery_door_wheel_2'],**{'l%d'%k:['gallery_ledge_%d'%k] for k in(1,2,3)},**{'t%d'%k:['gallery_tube_%02d'%k] for k in range(1,NTUBE+1)}}
MODELS_={'gallery_ledge_%d'%k:k for k in(1,2,3)}
def models_of(parts): return [n for p in parts for n in MODELS[p]]
def ledge_part(k): e=np.linspace(O.UA,O.UE,4); return kept('ledge_%d'%k,lambda:O.ledge(e[k-1],e[k]),'3',T.inspect_(O.ledge),T.inspect_(O.tread),T.inspect_(bedded),T.inspect_(O.centre))
def hollow_part(): return kept('hollow',O.hollow,'2',T.inspect_(O.hollow),T.inspect_(O.bite),T.inspect_(O.clear),T.inspect_(O.zf),T.inspect_(bedded))
def tube_part(i):
    """walls of one of the twelve pieces: list of (kind, results)"""
    a,b,k=TB.SEC[i]; src=[T.inspect_(q) for q in(TB._depth,TB._holes,TB.rock,TB.masonry,TB.chamber,TB._room,TB.cast,TB.wider,broken,blocks,TB.look,TB.soil)]+[str(TB.ROUGH),str(TB.BIG),str(TB.WET)]
    if k=='cast': return kept('tube_%d'%i,lambda:TB.cast(a,b,500+i),'1',*src)
    if k=='stone': return kept('tube_%d'%i,lambda:TB.masonry(a,b),'1',*src)
    if a<TB.CH<b: return kept('tube_%d'%i,lambda:join([TB.rock(a,74.6),TB.chamber(),TB.rock(85.9,b)]),'2',*src)
    return kept('tube_%d'%i,lambda:TB.rock(a,b),'1',*src)
def floor_part(i): a,b,k=TB.SEC[i]; return kept('floor_%d'%i,lambda:TB.floor(a,b),'1',T.inspect_(TB.floor),T.inspect_(TB.ground),T.inspect_(TB._pools),str(TB.WET))
def prepare(what):
    """everything that takes long, without Blender (only fills the store in the temporary folder)"""
    for w in what: t=time.time(); (hollow_part if w=='hollow' else (lambda:ledge_part(int(w[1:]))) if w[0]=='l' else (lambda:(tube_part(int(w[1:])-1),floor_part(int(w[1:])-1))))(); print('prepared',w,round(time.time()-t,1),flush=True)
if bpy:
    from st_gallery_mats import *
    import st_gallery_mats as MT
    from mathutils.bvhtree import BVHTree
    def rope_picture():
        """the mantle of a rope: strands that run crosswise over and under each other, two of them blue"""
        p=ROOT+'assets/tx/st_gallery_rope.png'
        if os.path.exists(p): return
        n=512; Y,X=np.meshgrid((np.arange(n)+.5)/n,(np.arange(n)+.5)/n,indexing='ij'); a=(X+Y)*16; b=(X-Y)*16; i,j=np.floor(a),np.floor(b); u,w=a-i-.5,b-j-.5; over=((i+j)//2)%2==0; d=np.where(over,np.abs(u),np.abs(w)); l=np.where(over,np.abs(w),np.abs(u)); s=np.where(over,i%16,16+j%16); h=np.clip(1-(d/.5)**2,0,1)**.5*(1-.35*l); g=np.random.default_rng(4); c=np.array([.74,.70,.60])*(1+g.normal(0,.05,(32,1))); c[[3,19]]=(.05,.13,.34); c[[4,20]]=(.62,.20,.07); f=.90+.10*np.sin((np.where(over,w,u))*38+s*1.7); C=c[s.astype(int)]*(.22+.78*h)[...,None]*f[...,None]; from PIL import Image as I_; I_.fromarray((np.clip(C,0,1)**(1/2.2)*255).astype(np.uint8)).save(p)
    def library():
        """all materials, made once in one Blender (again when their file has changed)"""
        k=os.path.getmtime(MT.__file__); q=bpy.app.driver_namespace.get('gallery_library')
        if q and q[0]==k:
            try: [m.name for m in q[1].values()]; return q[1]
            except ReferenceError: pass
        rope_picture(); old=[m for m in bpy.data.materials if m.name.startswith('gallery_')]; [setattr(m,'name','old_'+m.name) for m in old]
        M=dict(rock=vein(),cast=cast(),wood=timber(),floor=mud(),stones=stones('gallery_rubble'),rust=iron('gallery_rust',(.085,.068,.055),1.,.62,.55),door=iron('gallery_door_paint',(.135,.165,.125),.335,.50,.35),wheel=iron('gallery_wheel_paint',(.30,.030,.018),.34,.42,.30),lamp=iron('gallery_lamp_iron',(.055,.065,.058),.55,.5,.5),cable=iron('gallery_cable',(.030,.029,.028),.0,.62,.55),sheet=iron('gallery_sheet_iron',(.12,.11,.10),.95,.6,.4),grease=grease_(),white=paint('gallery_white',(.72,.71,.66)),red=paint('gallery_red',(.50,.045,.03)),rope=sheet('gallery_rope','st_gallery_rope.png',.82,.35),on=glow('gallery_lamp_on',(1.,.66,.36),2.4),off=iron('gallery_lamp_glass',(.40,.39,.34),.0,.22,.55))
        # the height of the old water line is counted from the zero point of a model: outside there is none, at the door it lies 4 cm over the sill
        LINE[0]=-60.; M.update(rock_out=vein('gallery_rock_out'),wood_out=timber('gallery_timber_out'),floor_out=mud('gallery_floor_out')); LINE[0]=.04; M['cast_door']=cast('gallery_concrete_door'); LINE[0]=1.80
        for key,lib,n in(('lime','cliff','limestone'),('lining','game','lining_stone'),('rubber','props','p_rubber')): M[key]=bpy.data.materials.get(n) or borrow(lib,n)
        for m in old: n=bpy.data.materials.get(m.name[4:]); n and m.user_remap(n); bpy.data.materials.remove(m)
        bpy.app.driver_namespace['gallery_library']=(k,M); return M
    def moved(K,M): K.V=[times(M,v) for v in K.V]; return K
    def decal(tree,o,X,Y,d,x,y,g,lift=.0011,jump=.03,far=3.):
        """a thin sheet that lies on what is hit by rays along d; g (len x, len y): positive where there is paint. Gives points and triangles"""
        A_,B_=np.meshgrid(x,y,indexing='ij'); P=(np.asarray(o)+A_[...,None]*np.asarray(X)+B_[...,None]*np.asarray(Y)).reshape(-1,3); d=np.asarray(d,float); V=np.empty_like(P); t=np.empty(len(P))
        for i,p in enumerate(P):
            h=tree.ray_cast(p.tolist(),d.tolist(),far)
            if h[0] is None: t[i]=-1; V[i]=p
            else: n=np.array(h[1]); n=n if n@d<0 else -n; V[i]=np.array(h[0])+n*lift; t[i]=h[3]
        f=facing(V,gridf(len(x),len(y)),-d); T_=t[f]; f=f[(T_.min(1)>0)&(np.ptp(T_,axis=1)<jump)]; v,f,_,_=cut(V,f,np.zeros((len(V),1)),np.asarray(g,float).ravel()); return v,f
    def rope_mesh(c,name,K,n,mat,turn=.035):
        """a rope: the picture runs once around it and repeats every 35 mm"""
        for i,(v,q) in enumerate(zip(K.V,K.Q)):
            o=sum(map(len,K.V[:i])); q=q-o; k=len(v)//n; w=v.reshape(k,n,3).mean(1); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(w,axis=0),axis=1))]/turn; m=(k-1)*n; r,s=q[:m]//n,q[:m]%n; U=s/n; U=np.where((U.max(1,keepdims=True)-U>.5),U+1,U); uv=np.zeros((len(q),4,2)); uv[:m,:,0]=U; uv[:m,:,1]=d[r]; uv[m:]=.03; quads(c,'%s_%d'%(name,i),v,q,0,uv,{'a':0.},[mat],60)
    # ---- outside
    BANK=('namaqualand_boulder_06','rock_07','namaqualand_boulder_05','namaqualand_boulder_04'); WATER=('namaqualand_boulder_03','namaqualand_boulder_05','namaqualand_boulder_06','namaqualand_boulder_04')
    def stones_(M):
        c=model('gallery_stones'); L=O.layout(); G_={}
        for i,(x,y,top,a,b,yaw,wa,green,kind) in enumerate(L):
            g=np.random.default_rng(300+i); n=(WATER if kind else BANK)[i%4]; V,F,U,N=grab(n,16000 if kind else 6000); mt=G_.get(n) or boulder_('gallery_'+n,n) if 'gallery_'+n not in bpy.data.materials else bpy.data.materials['gallery_'+n]; G_[n]=mt; e=np.ptp(V,axis=0); o=np.argsort(-e); lay_=np.eye(3)[[o[0],o[1],o[2]]]; lay_[2]*=np.sign(np.linalg.det(lay_)); v=V@lay_.T; no=N@lay_.T; v=v-(v.max(0)+v.min(0))/2
            if g.random()<.5: v=v*[-1,-1,1]; no=no*[-1,-1,1]
            e=np.ptp(v,axis=0); s=np.array([2*a*1.12/e[0],2*b*1.16/e[1],0.]); s[2]=(s[0]+s[1])/2*.9; hh=e[2]*s[2]; need=.62 if kind else .40; s[2]*=max(1.,need/hh); v=v*s; no=no/s; no/=np.linalg.norm(no,axis=1,keepdims=True); mid=(np.abs(v[:,0])<a*.7)&(np.abs(v[:,1])<b*.7)&(no[:,2]>.2); z0=np.quantile(v[mid,2],.30) if mid.any() else v[:,2].max()*.8; k=v[:,2]>z0; flat_=.14; v[k,2]=z0+(v[k,2]-z0)*flat_; no[k]=no[k]*[flat_*1.6,flat_*1.6,1.]; no/=np.linalg.norm(no,axis=1,keepdims=True); v[:,2]-=z0; low=-v[:,2].min(); need=(top-DA.STONES[i-len(DA.STEPS_NEAR),3]+.20) if kind else .34; q_=v[:,2]<0; v[q_,2]*=max(1.,need/low); w=math.radians(-yaw)      # it stands on the bed of the stream
            R=np.array([[math.cos(w),-math.sin(w),0],[math.sin(w),math.cos(w),0],[0,0,1.]]); P=v@R.T+[x,y,top]-MS[:,3]; no=no@R.T; zw=(wa if wa>0 else -99.)-MS[2,3]; f_=lambda sc,sd:fbm(P[:,0],P[:,1],P[:,2],scale=sc,oct=4,seed=sd)
            wet=np.clip(ss(.17,.03,P[:,2]-zw+.10*f_(.4,801))+(.30 if kind else .12),0,1); gr=np.clip(green*(.55+.9*f_(.5,802))*ss(.0,.5,no[:,2]+.35)+.75*ss(.10,-.05,P[:,2]-zw+.05*f_(.3,803))*(wa>0),0,1); laid(c,'%s_%d'%(n,i),P,F,U,no,mt,{'wet':wet,'cav':gr,'tone':np.clip(.5+f_(.6,804)-.5*wet,0,1)})
    def path_(M):
        c=model('gallery_path'); W_=None
        for i,(x,y,z,w) in enumerate(O.footsteps()): A_=inv(MP,at(x,y,z,w)); w_,(v,f,L)=O.logstep(i); w_.moved(lambda q:times(A_,q)); grown_(c,'log_%d'%i,w_,[M['wood_out']]); tri(c,'earth_%d'%i,times(A_,v),f,L,FLOOR,M['floor_out'])
        R_=rocks()
        for i,(x,y,z,w) in enumerate(O.path_marks()):
            v,f=R_[(i*5+2)%26]; A_=inv(MP,at(x,y,z,w)); s=.62+.05*(i%3); e=np.ptp(v,axis=0); v=v@np.array([[1.,0,0],[0,.34,.94],[0,-.94,.34]]).T; v=v*s; v[:,2]-=v[:,2].min()+.10; v[:,:2]-=(v[:,:2].max(0)+v[:,:2].min(0))/2; P=times(A_,v); f_=lambda sc,sd:fbm(P[:,0],P[:,1],P[:,2],scale=sc,oct=4,seed=sd); tri(c,'mark_%d'%i,P,f,np.stack([.62+.05*i+0*P[:,0],np.clip(.25*f_(.4,811),0,1),np.clip(.35+.4*f_(.3,812),0,1),.08+0*P[:,0]],1),STONE,M['stones']); tree=BVHTree.FromPolygons(P.tolist(),f.tolist()); X_,Y_=A_[:,0],A_[:,1]; a=np.arange(-.105,.106,.0035); top=float(np.quantile(v[:,2],.80)); b=np.arange(top-.20,top+.03,.0035); A2,B2=np.meshgrid(a,b,indexing='ij'); n=fbm(A2.ravel(),B2.ravel(),0*A2.ravel()+i,scale=.05,oct=5,seed=813).reshape(A2.shape)
            for j,m in((0,'white'),(1,'red'),(2,'white')): h0=top-.155+.048*j; g=np.minimum(np.minimum(.085-np.abs(A2)+.006*n,.0232-np.abs(B2-h0-.024)+.004*n),(.42-n)*.05); q,t=decal(tree,times(A_,[0,-1.2,0]),X_,Z3,Y_,a,b,g); len(t) and tri(c,'paint_%d_%d'%(i,j),q,t,np.zeros((len(q),1)),('a',),M[m])
    def irons(c,name,rows,M):
        for i,q in enumerate(rows): K=moved(O.ring(q[0]>0),inv(MO,O.frame(q[2:5],q[5:8]))); putk(c,'%s_%d'%(name,i),K,[M['rust']],50)
    def ledge_(M,k):
        c=model('gallery_ledge_%d'%k); v,f,L=ledge_part(k); tri(c,'shelf',v,f,L,LIME,M['lime']); v,f,L=O.trodden(k); tri(c,'trodden',v,f,L,FLOOR,M['floor_out']); v,f,L=O.crumbs(k); tri(c,'crumbs',v,f,L,STONE,M['stones']); W_,I,_=O.planks(k-1); grown_(c,'planks',W_,[M['wood_out']]); putk(c,'bars',I,[M['rust']],50); e=np.linspace(O.UA,O.UE+.6,4); P=DA.PINS; irons(c,'iron',P[(P[:,1]>=e[k-1])&(P[:,1]<e[k])],M)
    def rope_(M):
        for k in(1,2,3): c=model('gallery_rope_%d'%k); rope_mesh_all(c,O.rope(k),M)
    def rope_mesh_all(c,K,M):
        n0=0
        for i in range(len(K.V)): Q=Kit(); Q.V=[K.V[i]]; Q.Q=[K.Q[i]-n0]; n0+=len(K.V[i]); rope_mesh(c,'rope_%d'%i,Q,12 if i==0 else 10,M['rope'])
    def hollow_(M):
        c=model('gallery_hollow'); v,f,L=hollow_part(); tri(c,'walls',v,f,L,LIME,M['lime']); v,f,L=O.hollow_floor(); tri(c,'floor',v,f,L,ROCK,M['rock_out']); (v,f,L),(p,q,l)=O.hollow_things(); tri(c,'debris',v,f,L,STONE,M['stones']); tri(c,'puddles',p,q,l,FLOOR,M['floor_out'])
    def door_(M):
        c=model('gallery_door'); [tri(c,'concrete_%d'%i,v,f,L,CAST,M['cast_door'],uv=U) for i,(v,f,L,U) in enumerate(D.passage())]; putk(c,'frame',D.frame(),[M['door']],38); g0,g1=D.grease(); tri(c,'grease',*g1,np.zeros((len(g1[0]),1)),('a',),M['grease'],sharp=80); o=scan(c,'small_oil_can_01',(-.53,-.50,.02),40.)
        c=model('gallery_door_leaf'); putk(c,'leaf',D.leaf(),[M['door'],M['rubber']],38); tri(c,'grease',*g0,np.zeros((len(g0[0]),1)),('a',),M['grease'],sharp=80); v,f,L=D.seven(); tri(c,'seven',v,f,L,('a',),M['white'])
        c=model('gallery_door_wheel'); putk(c,'wheel',D.wheel(),[M['wheel']],50); c=model('gallery_door_wheel_2'); putk(c,'wheel',D.wheel((D.WX-D.HX,D.WY-D.HY,D.WZ)),[M['wheel']],50)
    # ---- the tube
    def tube_(M,i):
        a,b,k=TB.SEC[i]; c=model('gallery_tube_%02d'%(i+1)); R=tube_part(i); W_=Wood(900+i); K=Kit(); C_=Kit(); St=[]; Sh=[]
        if k=='cast': v,f,L,U=R; tri(c,'concrete',v,f,L,CAST,M['cast'],uv=U)
        elif k=='stone': (v,f,L),(v2,f2,L2)=R; tri(c,'stones',v,f,L,BLOCK,M['lining']); tri(c,'mortar',v2,f2,L2,BLOCK,M['lining'])
        else: v,f,L=R; tri(c,'rock',v,f,L,ROCK,M['rock'])
        w,g,l=floor_part(i); tri(c,'floor',w,g,l,FLOOR,M['floor']); tree=None
        if k in('cast','stone'):
            pr=TB.CASTP if k=='cast' else TB.VAULT
            for u,back_ in((a,True),(b,False)):
                if u in(D.U0,) or u>=TB.BULK: continue
                q=TB.endface(u,pr,.95 if u in(24.,146.,170.,288.) else .8,back_,int(u)); tri(c,'end_%d'%u,q[0],q[1],q[2],CAST,M['cast'],uv=q[3])
        if a<TB.CH<b: q=TB.room_floor(); tri(c,'room_floor',*q,FLOOR,M['floor']); T.stub(K,W_); T.props(W_); wagon_(c,M); tools(c,M)
        if i==0: v1,f1,L1,U1=D.passage()[-1]; tri(c,'door_wall',times(inv(MG,D.MD),v1),f1,L1,CAST,M['cast'],uv=U1)
        if i==NTUBE-1: [tri(c,'last_%d'%j,q[0],q[1],q[2],CAST,M['cast'],uv=q[3]) for j,q in enumerate(TB.passage())]
        T.track(K,W_,a,b)
        if k=='sets': T.sets(W_,St,a,b)
        if k=='arches': T.arches(K,W_,Sh,a,b)
        T.boards_(W_,a,b); T.cable(K,a,b); LK=Kit(); [T.lamp(LK,*T.lamp_place(u),on) for u,on in T.LAMPS if a<=u<b]
        putk(c,'iron',K,[M['rust'],M['cable']],45); W_.n and grown_(c,'wood',W_,[M['wood']]); LK.V and putk(c,'lamps',LK,[M['lamp'],M['cable'],M['on'],M['off']],40)
        for j,(P,N) in enumerate(Sh): [tri(c,'sheet_%d_%d'%(j,z),(P+N*(.0006*z)).reshape(-1,3),gridf(*P.shape[:2]) if z>0 else gridf(*P.shape[:2])[:,::-1],np.zeros((P.shape[0]*P.shape[1],1)),('a',),M['sheet']) for z in(-1,1)]
        rb=T.rubble(a,b)
        if St: St=np.array(St); g_=np.random.default_rng(i); rb.append(scatter(stone_pool(),St[:,:3],St[:,3],g_,np.tile([.5,.1,.6,.4],(len(St),1)),.6))
        tri(c,'rubble',*join(rb),STONE,M['stones'],sharp=40)
        for u,h,text,size in T.MARKS:
            if not a<=u<b: continue
            tree=tree or BVHTree.FromPolygons(v.tolist(),f.tolist()); _,wd=T.strokes(text); st=.0035; x=np.arange(-.15,wd+.15,st/size); y=np.arange(-.12,1.13,st/size); X,Y=np.meshgrid(x,y,indexing='ij'); g=T.brush(text,X,Y,.082,int(u)); r=WAY.right(u); q,t=decal(tree,G(u,.0,h),-WAY.ahead(u)*size,Z3*size,r,x-wd/2,y,g*size); len(t) and tri(c,'mark_%d'%u,q,t,np.zeros((len(q),1)),('a',),M['white'])
    def wagon_(c,M): putk(c,'wagon',moved(T.wagon(),T.WAGON),[M['rust']],35); v,f,L=T.heap(); tri(c,'heap',times(T.WAGON,v),f,L,STONE,M['stones'],sharp=40)
    def tools(c,M):
        """what the men left behind"""
        P=lambda x,a,h=0.:T.XR(x,a,h).tolist(); w=math.degrees(math.atan2(*WAY.ahead(TB.CH)[:2])); put_=lambda n,x,a,h,t=0.,s=1.,**k:scan(c,n,P(x,a,h),t-w,s,**k)
        for n,x,a,h,t in(('wooden_crate_02',1.35,-2.28,.0,8.),('metal_jerrycan',.95,-2.22,.0,80.),('Lantern_01',-1.92,-2.62,.533,20.),('wooden_bucket_01',-1.35,-4.55,.0,0.),('old_military_crate',-1.75,-4.75,.0,85.),('oil_tin',-1.86,-3.30,.533,-35.)): put_(n,x,a,h,t,**(dict(tint=(.40,1.15,.95)) if n=='metal_jerrycan' else {}))
        S=lambda t:np.array([[math.cos(t),-math.sin(t),0],[math.sin(t),math.cos(t),0],[0,0,1.]]); base=S(math.radians(-w))
        for n,x,a,h,lean,t in(('picke_dirty_01',-.95,-5.50,.0,12.,5.),('rusted_spade_01',-1.25,-5.52,.0,10.,-12.),('sledgehammer_01',.92,-5.50,.0,14.,8.),('crowbar_01',1.12,-5.55,.0,9.,0.)):
            l=math.radians(lean); scan(c,n,P(x,a,h),axis=base@S(math.radians(t))@np.array([[1,0,0],[0,math.cos(l),math.sin(l)],[0,-math.sin(l),math.cos(l)]]))
    def build():
        M=library(); w=PART or {q for q in os.environ.get('GALLERY','').split(',') if q} or set(MODELS); do=lambda p,f:p in w and (lambda t:(f(),print('built',p,round(time.time()-t,1),'s',flush=True)))(time.time())
        for p,f in(('stones',stones_),('path',path_),('hollow',hollow_),('rope',rope_),('door',door_)): do(p,lambda:f(M))
        for k in(1,2,3): do('l%d'%k,lambda:ledge_(M,k))
        for i in range(NTUBE): do('t%d'%(i+1),lambda:tube_(M,i))
else: build=None
def pool(b):
    """the water that rises: a flat surface a little wider than the tube, from metre 3.6 to 213, with the side chamber"""
    import glm; z0,z1=258.75,261.95; c=np.array([130.,210.,z0]); V,F=[],[]; n0=0; H=lambda U,N:np.c_[(WAY(U.ravel(),N.ravel())-c)[:,:2],0*U.ravel()]
    for u,n in((np.arange(3.6,213.1,1.),np.linspace(-1.78,1.78,8)),(np.linspace(TB.CH-2.9,TB.CH+2.9,8),np.linspace(-6.4,-1.78,7))):
        U,N=np.meshgrid(u,n,indexing='ij'); v=H(U,N); f=gridf(*U.shape); f=facing(v,f,Z3); V.append(v); F.append(f+n0); n0+=len(v)
    v,f=np.concatenate(V),np.concatenate(F); no=np.tile(Z3,(len(v),1)); o=PK+'story/'; os.makedirs(o,exist_ok=True); k=glm.write(o+'gallery_pool.glm',v.astype(np.float32),no.astype(np.float32),np.zeros((len(v),0),np.float32),f.astype(np.uint32),[['lake_game',0,len(f)]],step=.01,nbit=8,name='story/gallery_pool',lib='water_game',kind='water'); print('gallery_pool',len(f),'triangles',k,'bytes')
    wet=[]; e=np.linspace(3.6,213.,32)
    for a,q in zip(e[:-1],e[1:]): w=np.concatenate([WAY(np.linspace(a,q,5),s) for s in(-1.5,1.5)]); wet.append((*w[:,:2].min(0),*w[:,:2].max(0)))
    w=np.concatenate([WAY([TB.CH-2.6,TB.CH+2.6],s) for s in(-6.1,-1.5)]); wet.append((*w[:,:2].min(0),*w[:,:2].max(0))); b.thing('gallery_pool','gallery_pool',np.c_[np.eye(3),c],slide=(0,0,z1-z0,400.),when='water rise',wet=wet)
def place(b):
    b.model('gallery_stones','rock',[MS],'rock',S_.stones([q[:6] for q in O.layout()])); b.model('gallery_path','rock',[MP],'mud',S_.path())
    for k in(1,2,3): b.model('gallery_ledge_%d'%k,'rock',[MO],'rock',S_.ledge(k-1))
    b.model('gallery_hollow','rock',[O.MA],'rock',S_.hollow()); b.model('gallery_door','tunnel',[D.MD],'stone',S_.door())
    for i in range(NTUBE): b.model('gallery_tube_%02d'%(i+1),'tunnel',[MG],'mud',S_.tube(i))
    for k in(1,2,3): b.thing('gallery_rope_%d'%k,'gallery_rope_%d'%k,MO,shown='used rope_ring_3')
    b.thing('iron_door','gallery_door_leaf',D.MH,turn=(0,0,1,100.,6.5),when='open iron_door',sound='hatch',boxes=[(.045,-.055,.02,1.185,.10,2.13)])
    b.thing('door_wheel','gallery_door_wheel',D.MW,turn=(0,1,0,-720.,2.6),when='used door_wheel',gone='open iron_door',sound='lever_click'); b.thing('door_wheel_2','gallery_door_wheel_2',D.MH,turn=(0,0,1,100.,6.5),when='open iron_door',shown='open iron_door')
    for u,on in T.LAMPS:
        if on: P,d=T.lamp_place(u); b.lamp(P+MG[:,3]+d*.23,d,(1.,.70,.42),float(120+40*math.sin(u*7)),8.5,(0,0),.045)
    b.loop('gallery_fall','waterfall',(54.6,122.6,263.),1.,60.); b.loop('gallery_drops','water_lap',WAY(124.,.4,.1),.35,26.); b.loop('gallery_wind','wind_open',WAY(4.,0.,1.5),.35,14.,.8); pool(b)
    b.slots(dry=['gallery_rock','gallery_rock_out','gallery_concrete','gallery_concrete_door','gallery_timber','gallery_floor','gallery_rubble','gallery_door_paint','gallery_wheel_paint','gallery_lamp_iron','gallery_cable','gallery_sheet_iron','gallery_grease','gallery_white','gallery_lamp_glass'],both=['gallery_sheet_iron','gallery_white','gallery_red'],lamp=['gallery_lamp_on']); b.J['pictures'].update({'st_gallery_rope':'the mantle of a climbing rope, drawn for the game'})
    R=DA.PINS[DA.PINS[:,0]>0]; f=lambda *v:','.join('%.2f'%x for x in v)
    for k,q in enumerate(R): p=np.array(min(DA.SEEN,key=lambda a:abs(a[2]-q[4]))); b.spot('%srope_ring_%d thing %s 2 the %s iron ring | Fix the rope'%('# ' if k<2 else '',k+1,f(*p),('first','second','third')[k]))
    e=O.LP(60.9,O.centre(60.9),float(O.tread(60.9))+.05); b.spot('rope_ledge spot %s 3'%f(*e)); b.spot('gallery_mouth spot path:gallery:2.0 3.2'); b.spot('iron_door spot path:gallery:10.6 2'); b.spot('door_wheel thing path:gallery:8.55:%.2f,1.10 1.6'%D.WX)
if __name__=='__main__' and sys.argv[1:2]==['prepare']: prepare(sys.argv[2:] or ['hollow','l1','l2','l3',*['t%d'%k for k in range(1,NTUBE+1)]])
elif __name__=='__main__': run('gallery',build,place)
