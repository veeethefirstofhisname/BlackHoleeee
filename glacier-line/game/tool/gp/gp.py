"""gp.py: one person of the game, from the design in gp_cast.py to lib/gp/<who>.blend

    cd b3d; export BLENDER_USER_RESOURCES=$PWD/bcfg
    H/tool/bl.sh -P py/gp.py -- tomas [mira ...] [look=1]        (the start takes some seconds, a person some minutes)
"""
import sys,os; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/py')
import cast,people,complexion as cx,importlib,json,pickle
import gp_skin,gp_hair,gp_tailor
from cast import *
from scipy.spatial import cKDTree
import drape as dr
OUTGP=ROOT+'lib/gp/'
class Still:
    """a chance that never does anything: the rest pose is the same for everybody"""
    def gauss(s,a,b): return 0.
    def uniform(s,a,b): return (a+b)/2
    def random(s): return .5
    def choice(s,q): return q[0]
class Sized:
    """the service of MPFB, with another size of the body"""
    def __init__(s,h,k): s.__dict__.update(h=h,k=k)
    def create_human(s,**a): a['scale']=.1*s.k; return s.h.create_human(**a)
    def __getattr__(s,n): return getattr(s.h,n)
NBODY=13380                                                                              # the first points of the MakeHuman mesh are the body, the rest are helpers
def shape_of(o):
    """places of the points with all shape keys mixed"""
    if not o.data.shape_keys: return cov(o)
    k=o.shape_key_add(name='mix_',from_mix=True); q=np.empty(len(o.data.vertices)*3); k.data.foreach_get('co',q); o.shape_key_remove(k); return q.reshape(-1,3)
def rest(rig,k=1.,bent=0.):
    """the rest pose of tool/PEOPLE.md section 2. MPFB people look along -y and have their left at +x; they are turned into person space at the very end.
    k: size of the person against 1.60 m and more (children stand narrower), bent: degrees a bent back leans forward"""
    B=rig.pose.bones; Z=Still(); a=.10*k; foot0={s:(rig.data.bones['foot.'+s].matrix_local.to_3x3(),rig.data.bones['toe2-1.'+s].head_local-rig.data.bones['foot.'+s].head_local) for s in 'LR'}
    if bent:
        for b,w in(('spine03',.30),('spine02',.40),('spine01',.30)): rot(rig,b,(1,0,0),math.radians(bent)*w)
        for b in('neck01','neck02','head'): rot(rig,b,(1,0,0),-math.radians(bent)*.8/3)
    for s,x in(('L',1),('R',-1)):
        H=B['upperleg01.'+s].head.copy(); l1=(B['lowerleg01.'+s].head-H).length; kx=x*(abs(H.x)*.72+a*.28); dx=(kx-H.x)/l1; aim(rig,'upperleg01.'+s,(dx,-.0311,-1),'upperleg02.'+s)
        K=B['lowerleg01.'+s].head.copy(); l2=(B['foot.'+s].head-K).length; dx=(x*a-K.x)/l2; aim(rig,'lowerleg01.'+s,(dx,.0558,-math.sqrt(1-dx*dx-.0031)),'lowerleg02.'+s)
        F0,t=foot0[s]; al=x*(math.radians(6)-math.atan2(t.x*x,-t.y)); f=B['foot.'+s]; f.matrix=Matrix.Translation(f.head.copy())@(Matrix.Rotation(al,3,'Z')@F0).to_4x4(); upd()
        s30,c30,s12,c12=(f_(math.radians(d_)) for d_ in(30,12) for f_ in(math.sin,math.cos)); up=(x*s30,0,-c30); lo=(x*s30*c12,-s12,-c30*c12); aim(rig,'upperarm01.'+s,up,'upperarm02.'+s); aim(rig,'lowerarm01.'+s,lo,'lowerarm02.'+s); aim(rig,'wrist.'+s,lo,'metacarpal2.'+s)
        ax,pal=frame(rig,s); want=Vector((-x*c30,.05,-s30)); want=(want-ax*want.dot(ax)).normalized(); an=math.atan2(ax.dot(pal.cross(want)),pal.dot(want)); an=max(-2.2,min(2.2,an)); rot(rig,'lowerarm02.'+s,ax,an*.55); ax,pal=frame(rig,s); rot(rig,'wrist.'+s,ax,an*.45)
        fingers(rig,s,.60,Z,thumb=.30,close=.72)
        ax,pal=frame(rig,s); print('  hand',s,'fingers along',[round(float(q),2) for q in ax],'palm to',[round(float(q),2) for q in pal],'forearm turned',round(math.degrees(an)))
def groups(o,names):
    """weights of the named groups of an object, one column each"""
    ix={g.index:i for i,n in enumerate(names) for g in [o.vertex_groups.get(n)] if g}; W=np.zeros((len(o.data.vertices),len(names)),np.float32)
    for v in o.data.vertices:
        for g in v.groups:
            i=ix.get(g.group)
            if i is not None: W[v.index,i]=g.weight
    return W
def bind(o,W,names,most=6):
    """new weights for an object: only bones, at most so many per point, sum 1"""
    o.vertex_groups.clear(); I=np.argsort(-W,1)[:,:most]; Q=np.take_along_axis(W,I,1); Q=np.where(Q<.004,0,Q); Q/=np.maximum(Q.sum(1,keepdims=True),1e-9); vg={}
    for k in range(I.shape[1]):
        for b in np.unique(I[Q[:,k]>0,k]):
            g=vg.get(b) or vg.setdefault(b,o.vertex_groups.new(name=names[b])); r=np.nonzero((I[:,k]==b)&(Q[:,k]>0))[0]; w=np.round(Q[r,k],4)
            for u in np.unique(w): g.add(r[w==u].tolist(),float(u),'REPLACE')
def mix_edges(me,A,rounds,s=.5):
    """evens numbers out along the edges of a mesh"""
    from scipy.sparse import coo_matrix; n=len(me.vertices); e=edges_of(me); M=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); d=np.maximum(np.bincount(e.ravel(),minlength=n),1)[:,None]
    for _ in range(rounds): A=(1-s)*A+s*(M@A)/d
    return A
def weigh(o,T,W,names,ban=(),rounds=12):
    """clothes follow the body below them: weights of the nearest skin, evened out; ban: beginnings of the names of bones that never move this piece"""
    d,j=T.query(cov(o),k=8); g=1/np.maximum(d,.002)**2; g/=g.sum(1,keepdims=True); A=(W[j]*g[...,None]).sum(1); bad=[i for i,n in enumerate(names) if n.startswith(tuple(ban))] if ban else []; A[:,bad]=0; z=A.sum(1)<.12
    if z.any() and not z.all(): ok=np.nonzero(~z)[0]; A[z]=A[ok[cKDTree(cov(o)[ok]).query(cov(o)[z])[1]]]
    A/=np.maximum(A.sum(1,keepdims=True),1e-6); A=mix_edges(o.data,A,rounds); bind(o,A,names)
def shift_all(C,M,rig):
    M3=np.array(M)
    for o in C.objects:
        if o is rig: o.data.transform(M)
        elif o.type=='CURVES': P=np.empty(len(o.data.points)*3,np.float32); o.data.position_data.foreach_get('vector',P); P=P.reshape(-1,3)@M3[:3,:3].T+M3[:3,3]; o.data.position_data.foreach_set('vector',P.astype(np.float32).ravel())
        elif o.type=='MESH': o.data.transform(M); o.data.update()
def pack_(x):
    """objects of Blender become their names, so that a half finished person can be put aside"""
    if isinstance(x,bpy.types.ID): return('@',type(x).__name__,x.name)
    if isinstance(x,dict): return{k:pack_(v) for k,v in x.items()}
    return[pack_(v) for v in x] if isinstance(x,list) else x
def unpack_(x):
    if isinstance(x,tuple) and len(x)==3 and x[0]=='@': return {'Object':bpy.data.objects,'Collection':bpy.data.collections,'Material':bpy.data.materials}[x[1]].get(x[2])
    if isinstance(x,dict): return{k:unpack_(v) for k,v in x.items()}
    return[unpack_(v) for v in x] if isinstance(x,list) else x
def features(seed,k=1.):
    """what makes a face its own beyond nose, mouth and chin: lids, cheeks, brow, ears, shape of the head, and that left and right are never quite alike"""
    r=random.Random(seed*7919+13); T={}
    def two(d,n,a,b,s,mid=0.):
        v=r.gauss(0,s)*k+mid
        for x in 'lr': T[f'{d}/{x}-{n}-{b if v>0 else a}']=min(abs(v)*(1+r.gauss(0,.10)),.85)
    def one(d,n,a,b,s): v=r.gauss(0,s)*k; T[f'{d}/{n}-{b if v>0 else a}']=min(abs(v),.85)
    for n,s,mid in(('height1',.22,-.12),('height2',.18,-.20),('height3',.22,-.12),('scale',.16,0.),('bag',.22,0.)): two('eyes','eye-'+n,'decr','incr',s,mid)      # lids a little lower than MakeHuman's: wide open eyes stare
    for n,s in(('corner1',.32),('corner2',.32),('eyefold-angle',.32),('eyefold',.34)): two('eyes','eye-'+n,'down','up',s)
    two('eyes','eye-eyefold','concave','convex',.30); [two('eyes','eye-'+n,'in','out',s) for n,s in(('trans',.20),('push1',.28),('push2',.28))]
    for n,s in(('bones',.32),('inner',.28),('volume',.32)): two('cheek','cheek-'+n,'decr','incr',s)
    two('cheek','cheek-trans','down','up',.28); [two('ears','ear-'+n,'decr','incr',s) for n,s in(('lobe',.40),('scale',.22),('wing',.36),('scale-vert',.28),('flap',.3))]; two('ears','ear-rot','backward','forward',.3)
    for n,s in(('scale-vert',.26),('temple',.30),('nubian',.22)): one('forehead','forehead-'+n,'decr','incr',s)
    one('forehead','forehead-trans','backward','forward',.26); one('eyebrows','eyebrows-angle','down','up',.30); one('eyebrows','eyebrows-trans','down','up',.30); one('eyebrows','eyebrows-trans','backward','forward',.26)
    for n,s in(('width1',.28),('width3',.28),('flaring',.24),('greek',.26),('septumangle',.28)): one('nose','nose-'+n,'decr','incr',s)
    one('nose','nose-base','down','up',.28); one('nose','nose-nostrils-angle','down','up',.28); [one('mouth','mouth-'+n,'decr','incr',s) for n,s in(('cupidsbow',.36),('cupidsbow-width',.28),('philtrum-volume',.28),('upperlip-height',.28))]; [one('mouth','mouth-'+n,'in','out',.24) for n in('dimples','laugh-lines')]
    one('chin','chin-bones','decr','incr',.28); T['head/head-'+r.choice(('oval','round','square','triangular','invertedtriangular','diamond','rectangular'))]=r.uniform(.05,.42)*k; [one('neck','neck-scale-'+n,'decr','incr',.22) for n in('horiz','depth')]
    for n in r.sample([f'{a}-{i}' for a,m in(('brown',2),('cheek',2),('ear',4),('eye',8),('jaw',3),('mouth',2),('nose',4),('temple',2)) for i in range(1,m+1)],9): T[f'asym/asym-{n}-{r.choice("lr")}']=r.uniform(.06,.26)*k
    return T
def design(D):
    """the face of a person: what chance gives (face=), and over it what is told (shape=). x- stands for both sides; what is told pushes out its opposite, which chance may have chosen"""
    R={}; [R.update({k.replace('/x-','/'+x+'-'):v for x in(('l','r') if '/x-' in k else ('',))}) for k,v in D['shape'].items()]; T={**features(D['face'],D.get('character',1.)),**R}; O=dict(incr='decr',up='down',forward='backward',out='in',convex='concave',compress='uncompress'); O.update({b:a for a,b in O.items()})
    for k in R:
        a,b=k.rsplit('-',1); q=f'{a}-{O.get(b)}'
        if b in O and q not in R and glob.glob(cast.TG+q+'.target.gz'): T[q]=0.
    if any(k.startswith('head/head-') and k.count('-')==1 for k in R):
        for n in('oval','round','rectangular','square','triangular','diamond','invertedtriangular'): T['head/head-'+n]=R.get('head/head-'+n,0.)
    return T
class Person:
    """one person on the way from the design to the finished file. The steps body, clothes, skin, head, finish follow each other; keep(n) puts the state aside, Person.at(who,n) takes it up again"""
    def __init__(s,who): import gp_cast; importlib.reload(gp_cast); s.who=who; s.D=dict(gp_cast.GP[who]); s.age=gp_cast.age_of(s.D['years']); s.old=max(0.,min((s.age-.5)*2,1.)); s.female=s.D['sex']<.5
    def keep(s,n,folder): bpy.ops.wm.save_as_mainfile(filepath=f'{folder}/{s.who}_{n}.blend',compress=False,copy=True); pickle.dump(pack_(s.__dict__),open(f'{folder}/{s.who}_{n}.pkl','wb')); print('  put aside',s.who,n,flush=True)
    @classmethod
    def at(c,who,n,folder): bpy.ops.wm.open_mainfile(filepath=f'{folder}/{who}_{n}.blend',load_ui=False); s=c(who); d=s.D; s.__dict__.update(unpack_(pickle.load(open(f'{folder}/{who}_{n}.pkl','rb')))); s.D=d; bpy.context.view_layer.update(); return s
    def body(s):
        """the bare figure of MakeHuman in the right size, its bones, eyes, teeth, MakeHuman clothes (old=), and all of it in the rest pose"""
        D,who=s.D,s.who
        with contextlib.redirect_stdout(io.StringIO()): start()
        HS0=people.HS; k=1.
        for _ in range(3):
            people.HS=Sized(HS0,k); o=body(who,D['sex'],s.age,D['race'],D['weight'],D['height'],D['muscle'],face=D['face'],smile=D['smile'],extra=design(D)); q=shape_of(o); h=float(np.ptp(q[:NBODY,2]))
            if abs(h-D['tall'])<.0015: break
            k*=D['tall']/h; print('  body',round(h,3),'m, wanted',D['tall']); bpy.data.objects.remove(o,do_unlink=True)
        rig=rigged(o); bn=rig.data.bones; W={}; s.rig=rig
        top_=bn['upperarm01.L'].head_local.z-D.get('bare',.075); lo_=bn['upperleg01.L'].head_local.z-.13; wd=abs(bn['upperarm01.L'].head_local.x)+.015; at=o.data.attributes.new('trunk','FLOAT','POINT'); at.data.foreach_set('value',((q[:,2]<top_)&(q[:,2]>lo_)&(np.abs(q[:,0])<wd)).astype(np.float32)); at=o.data.attributes.new('limb','FLOAT','POINT'); at.data.foreach_set('value',np.clip((np.abs(q[:,0])-wd-.01)/.03,0,1).astype(np.float32)*(q[:,2]>bn['upperleg01.L'].head_local.z-.05))
        for key,n,t in(('eyes','high-poly','Eyes'),('eyebrows',D['brows']['card'],'Eyebrows'),('teeth','teeth_base','Teeth'),('tongue','tongue01','Tongue')): W[key]=wear(o,key,n,t)
        G=[(wear(o,'clothes',n,'Clothes'),n,k_) for n,k_ in D.get('old',())]; allm=[o,*W.values(),*[c for c,_,_ in G]]; upd(); hid=covered(o,G,None,rig); s.free=covered.free.copy(); s.hid=np.array(hid,bool); dg0=bpy.context.evaluated_depsgraph_get(); MW=rig.matrix_world.copy()
        b=whole(o); A=cov(b); s.faces=[tuple(p.vertices) for p in b.data.polygons]; s.names=[x.name for x in rig.data.bones]; s.WB=groups(b,s.names); s.WB/=np.maximum(s.WB.sum(1,keepdims=True),1e-6); E_=edges_of(b.data); bpy.data.objects.remove(b,do_unlink=True); s.J={x.name:np.array(MW@x.head_local) for x in rig.data.bones}; REST={}
        for c,_,_ in G: f=freeze(c,'r0',bpy.context.scene.collection,dg0); REST[c.name]=cov(f); bpy.data.objects.remove(f,do_unlink=True)
        st={q_.name:[m.show_viewport for m in q_.modifiers] for q_ in allm}; [setattr(m,'show_viewport',False) for q_ in allm for m in q_.modifiers]; bpy.context.view_layer.objects.active=rig
        for pb in rig.pose.bones: pb.rotation_mode='QUATERNION'
        rest(rig,min(1.,D['tall']/1.60),D.get('bent',0.))
        for q_ in allm: [setattr(m,'show_viewport',v) for m,v in zip(q_.modifiers,st[q_.name])]
        upd(); dg=bpy.context.evaluated_depsgraph_get(); s.T=np.stack([np.array(MW@rig.pose.bones[n].matrix@rig.data.bones[n].matrix_local.inverted()@MW.inverted()) for n in s.names]); C=bpy.data.collections.new(who); bpy.context.scene.collection.children.link(C); s.C=C; full=whole(o); full.name=who+'_skin'; C.objects.link(full); P=cov(full); Q=np.einsum('nb,bij->nij',s.WB,s.T); d=np.linalg.norm((Q[:,:3,:3]@A[...,None])[...,0]+Q[:,:3,3]-P,axis=1); print(f'   {who}: {len(P)} points of the body, own turning against the one of Blender at most {d.max()*1000:.1f} mm, 99 % {np.percentile(d,99)*1000:.1f}')
        PK=peaks(A,s.J['upperarm01.L'][2],abs(s.J['upperarm01.L'][0])); s.Ac=calm(A,A,E_,PK,.115,300); s.Pc=calm(P,A,E_,PK,.115,300); full.data.vertices.foreach_set('co',s.Pc.ravel()); full.data.update(); gp_skin.regions(full,A,s.WB,s.names,s.J,None); at=full.data.attributes.new('free','FLOAT','POINT'); at.data.foreach_set('value',s.free); s.full=full; s.bare=full.data.copy(); s.bare.use_fake_user=True; s.bare=s.bare.name
        s.eye={x:np.array(MW@rig.pose.bones['eye.'+x].head) for x in 'LR'}; f=freeze(W['eyes'],'r0',bpy.context.scene.collection,dg); v=cov(f); r=np.concatenate([np.linalg.norm(v[(v[:,0]>0)==(x=='L')]-s.eye[x],axis=1) for x in 'LR']); s.R=float(np.median(r[r>np.percentile(r,40)]))*1000; print('   eyeballs of MakeHuman: middle',{x:q.round(4).tolist() for x,q in s.eye.items()},'distances mm',np.percentile(r*1000,[1,10,25,50,75,90,99]).round(1).tolist()); bpy.data.objects.remove(f,do_unlink=True)
        X2,_=strands(W['eyebrows'],dg,2400,.0085,step=.0014,lift=.0012,base=.0003,curl=.0003,over=.001,seed=5,path=image_of(W['eyebrows'])); s.browroots=X2[:,0].copy(); s.mouth=[freeze(W[key],f'{who}_{key}',C,dg) for key in('teeth','tongue')]
        s.low=min([A[:,2].min()]+[v_[:,2].min() for v_ in REST.values()]); s.form=bpy.data.objects.new('form',full.data.copy()); s.form.data.materials.clear(); s.form.use_fake_user=True; s.gm=[]; s.sheets=[]; s.F=None; s.kinds=[n for _,n,_ in G]; [cloth_mat(c,n,**k_) for c,n,k_ in G]; s.olds=[freeze(c,f'{who}_{n}',C,dg) for c,n,_ in G]; s.shoes=[f for f in s.olds if any(q_ in f.name for q_ in('shoe','boot'))]
        zs_=s.J['upperarm01.L'][2]; done=[s.form]
        for f,(c,n,_) in sorted(zip(s.olds,G),key=lambda q_:'pants' not in q_[1][1]):                             # whole garments of MakeHuman, hung as in the film
            if f in s.shoes or any(q_ in n for q_ in('hat','cap','fedora','helmet')): continue
            Rf=densify(f,REST[c.name]); v=cov(f)
            if 'pants' not in n: fabric(f.data,Rf,A,*[s.J[q_] for q_ in('upperarm01.L','lowerarm01.L','wrist.L')])
            v=push(v,bvh_of(done),.003); f.data.vertices.foreach_set('co',v.ravel()); f.data.update(); drape(f,Rf,done,n,s.form,zs_); done.append(f); s.gm.append(f); s.sheets.append(dict(V=cov(f),F=[tuple(p.vertices) for p in f.data.polygons],off=.0035,edge=None))
        for q_ in[o,*W.values(),*[c for c,_,_ in G]]: bpy.data.objects.remove(q_,do_unlink=True)
        return s
    def clothes(s,first=0):
        """everything that is cut and sewn for this body (wear=), from the skin outwards"""
        C=s.C; n0=len(s.gm); import gp_sew,gp_things
        if not s.F: f_=gp_tailor.Form(s.Ac,s.Pc,s.faces,s.WB,s.names,s.T,s.J); A2,P2=gp_tailor.dummy(f_,None,edges_of(s.form.data)); s.form.data.vertices.foreach_set('co',P2.ravel()); s.form.data.update(); s.F=gp_tailor.Form(A2,P2,s.faces,s.WB,s.names,s.T,s.J)
        for q in s.D.get('wear',())[first:]:
            q=dict(q); kind=q.pop('kind'); t=time.time(); trees=[(BVHTree.FromPolygons(s.F.P.tolist(),s.faces),.0022)]+[(BVHTree.FromPolygons(g['V'].tolist(),g['F']),g['off']) for g in s.sheets]; cols=[]
            for g in s.sheets: me=bpy.data.meshes.new('col'); me.from_pydata(g['V'].tolist(),[],g['F']); cols.append(bpy.data.objects.new('col',me))
            env=dict(p=s,sheets=s.sheets,who=s.who,F=s.F,form=s.form,cols=cols,layers=trees,C=C,bind=bind,ground=s.low,female=s.female,body=trees[0][0],slot=f'cloth_{len(s.gm)+1}'); o,sheet=(getattr(gp_sew,kind,None) if kind in gp_sew.MADE else getattr(gp_tailor,kind))(env,**q); s.gm.append(o); s.sheets.append(sheet or dict(V=np.array([[0,0,-50.],[.01,0,-50],[0,.01,-50]]),F=[[0,1,2]],off=0.,edge=None,name='strip')); [bpy.data.objects.remove(c,do_unlink=True) for c in cols]; print(f'  {kind} ready after {time.time()-t:.0f} s',flush=True)
        for q in s.D.get('things',()): q=dict(q); getattr(gp_things,q.pop('kind'))(s,**q)
        return s
    def hidden(s):
        """which points of the body nobody can see: rays through the skin hit cloth from within, far from its openings"""
        hit=s.hid.copy(); v=s.Pc; n=dr.tree_of; me=s.full.data; nn=gp_tailor.normals(v,s.faces); ok=s.free>.5; deep=np.where(s.WB[:,[i for i,n in enumerate(s.names) if n.startswith('upperarm')]].sum(1)>.5,.085,.034)          # into a wide short sleeve one looks as soon as the arm goes up
        for g in s.sheets:
            if g['edge'] is None: continue
            tr=BVHTree.FromPolygons(g['V'].tolist(),g['F']); far=cKDTree(g['edge']).query(v)[0]; lo,hi=g['V'].min(0)-.01,g['V'].max(0)+.01
            for i in np.nonzero(ok&~hit&(far>deep)&(v>lo).all(1)&(v<hi).all(1))[0]:
                a=tr.ray_cast(Vector(v[i]-nn[i]*.012),Vector(nn[i]),.13)
                if a[0] is not None and a[1].dot(Vector(nn[i]))>0: hit[i]=True
        return hit
    def skin(s):
        """takes away the skin below the clothes, refines the rest and paints it"""
        D,who,full=s.D,s.who,s.full; full.data=bpy.data.meshes[s.bare].copy(); full.data.materials.clear(); full.data.materials.append(gp_skin.skin_mat('skin_'+who,D,skin_tex(D['skin']),s.old)); full.data.polygons.foreach_set('material_index',np.zeros(len(full.data.polygons),np.int32)); print('  skin removed',who,cut_skin(full,s.hidden(),D.get('under',(.035,.036,.04))))
        for q_ in[full]+[x for x in s.shoes if not x.get('fine')]: m_=finer(q_,1); ms=list(q_.data.materials); q_.data=m_; m_.materials.clear(); [m_.materials.append(x) for x in ms]; m_.polygons.foreach_set('use_smooth',np.ones(len(m_.polygons),bool)); q_['fine']=1; q_ is full and underlayer(m_)
        gp_skin.form(s)
        for i,o in enumerate(s.gm[:-1]):                                                               # cloth that lies hidden under other cloth goes away
            if not o.get('bound'): continue
            v=cov(o); nb=gp_tailor.normals(s.Pc,s.faces)[cKDTree(s.Pc).query(v)[1]]; hit=np.zeros(len(v),bool); lim=np.where(np.minimum(*[np.linalg.norm(v-np.array(s.J['upperarm01.'+q_])[:3],axis=1) for q_ in'LR'])<.26,.100,.045)          # through the armhole of a vest one sees deep below it when the arm goes up
            for g in s.sheets[i+1:]:
                if g['edge'] is None: continue
                tr=BVHTree.FromPolygons(g['V'].tolist(),g['F']); far=cKDTree(g['edge']).query(v)[0]
                for j in np.nonzero(~hit&(far>lim))[0]: a=tr.ray_cast(Vector(v[j]-nb[j]*.004),Vector(nb[j]),.10); hit[j]=a[0] is not None and a[1].dot(Vector(nb[j]))>0
                if not any(k in o.name for k in('shoes','socks')): hit[v[:,2]<s.F.zh+.13]=False                                           # around the hips everything stays: whoever sits down shows what the shirt covered
                if any(k in o.name for k in('pants','belt','shoes')):                                                                # pockets and loops that stick out through the shirt above them go below it
                    low=0
                    for j in range(len(v)):
                        l,n,_,dist=tr.find_nearest(Vector(v[j]),.014)
                        if l is None: continue
                        q=Vector(v[j])-l; h=q.dot(n)
                        if h>-.0016 and (q-n*h).length<.0015: v[j]=v[j]-np.array(n)*(h+.0016); low+=1
                    if low: o.data.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); print(f'   {o.name}: {low} points of pockets, buckles and laces laid below the cloth above')
            import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); f_=[f for f in bm.faces if all(hit[q.index] for q in f.verts)]; bmesh.ops.delete(bm,geom=f_,context='FACES'); bmesh.ops.delete(bm,geom=[q for q in bm.verts if not q.link_faces],context='VERTS'); bm.to_mesh(o.data); bm.free(); print(f'   {o.name}: {len(f_)} faces below other cloth taken away, {len(o.data.vertices)} points stay')
        single=[]
        for g in s.sheets: me=bpy.data.meshes.new('sheet'); me.from_pydata(g['V'].tolist(),[],g['F']); single.append(bpy.data.objects.new('sheet',me))
        for f in s.shoes: gp_skin.put(f.data,'free',np.ones(len(f.data.vertices))); tuck(f,single,.035,.028)
        tuck(full,single+s.shoes); out_=sticks_out(full,single) if single else (0,0.); print('  underlayer outside the clothes',who,out_); [bpy.data.objects.remove(q_,do_unlink=True) for q_ in single]; assert out_[0]<=12,f'{who}: the body comes through the clothes'; return s
    def head(s):
        """eyes, lashes, hair, eyebrows"""
        D,who,C,full=s.D,s.who,s.C,s.full; [bpy.data.objects.remove(o,do_unlink=True) for o in list(C.objects) if o.get('head')]; m=(s.eye['L']+s.eye['R'])/2; hr=dict(D['hair']); mel,red,grey=hr.pop('mel'),hr.pop('red'),hr.pop('grey',0.); kind=hr.pop('kind','short'); line={k:hr.pop(k) for k in('front','recede','line') if k in hr}; fuzz=hr.pop('fuzz',1.)
        n0=set(C.objects); s.eyes=list(gp_skin.eyes_new(who,D,C,full,{k_:v_.copy() for k_,v_ in s.eye.items()},s.R,D.get('lashes',1. if s.female else .82))); H=gp_hair.Head(full,m,s.female,seed=D['face'],thin=hr.pop('thin',0.),**line); q_=cov(full)-H.m; gp_skin.put(full.data,'scalp',ss_(*((.0030,.0130) if kind=='short' else (.0060,.0250)),H.inside(q_))*H.dense(q_)*(H.earless)*(line['line'].get('scalp',1.) if isinstance(line.get('line'),dict) else 1.)*(1-.7*np.exp(-((np.degrees(np.arctan2(np.abs(q_[:,0]),.09*H.k-q_[:,1]))-56)/17)**2) if kind=='short' else 1.) if kind!='none' else np.zeros(len(full.data.vertices)))
        M=gp_hair.hair_look('hair_'+who,mel,red,grey); b=D['brows']; M2=gp_hair.hair_look('brow_'+who,min(mel*b.get('dark',1.25)+.05,.92),red*b.get('warm',.6),grey*.6)
        if kind!='none': parts=getattr(gp_hair,kind)(H,**hr); gp_hair.grow(who+'_hair',parts,M,C); gp_hair.grow(who+'_babyhair',[(gp_hair.baby(H,int(2600*fuzz)),0.,1.)],M,C,.000022,.000007)
        gp_hair.grow(who+'_browhair',[(gp_hair.brows(s.browroots,full,m,b['wide'],b['long'],n=b.get('n',430),arch=b.get('arch',.72),span=b.get('span',44. if not s.female else 38.),**{k_:b[k_] for k_ in('start','tail') if k_ in b}),0.,1.)],M2,C,.000036,.000010)
        if D.get('beard'): q=dict(D['beard']); M3=gp_hair.hair_look('beard_'+who,q.pop('mel',mel),q.pop('red',red),q.pop('grey',grey)); o=gp_hair.grow(who+'_beardhair',[(gp_hair.beard(H,s.marks,**q),0.,1.)],M3,C,.000052,.000014); o['slot']='hair'
        for o in set(C.objects)-n0: o['head']=1
        if getattr(s,'hatfit',None): import gp_sew; gp_sew.press(s)
        return s
    def finish(s,path=None):
        """weights, the pose becomes the rest pose of the bones, person space, the file"""
        C,rig,who=s.C,s.rig,s.who; b=bpy.data.objects.new('b',bpy.data.meshes[s.bare].copy()); T=cKDTree(s.Pc); hands=('finger','metacarpal'); names=s.names; bpy.data.objects.remove(b,do_unlink=True); print('  weights',end=' ')
        for q_ in C.objects:
            if q_.type!='MESH' or q_.get('bound') or q_ is s.eyes[0]: continue
            print(q_.name,end=' ')
            if q_ in s.gm: weigh(q_,T,s.WB,names,hands+(('upperarm','lowerarm','wrist','clavicle','shoulder') if 'pants' in q_.name else ()))
            elif q_ in s.shoes: weigh(q_,T,s.WB,names,rounds=4)
            elif q_ in s.eyes[1:]: weigh(q_,T,s.WB,names,rounds=0)
            else: A=groups(q_,names); z=A.sum(1)<.5; A[z,names.index('head')]+=1.; A/=A.sum(1,keepdims=True); bind(q_,A,names)
        print(); s.form and bpy.data.objects.remove(s.form,do_unlink=True); s.form=None
        [c_.objects.unlink(rig) for c_ in list(rig.users_collection)]; C.objects.link(rig); rig.name='rig_'+who; rig.hide_set(False); bpy.context.view_layer.objects.active=rig; rig.select_set(True); bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.armature_apply(selected=False); bpy.ops.object.mode_set(mode='OBJECT')
        rig.data.transform(rig.matrix_world); rig.matrix_world=Matrix(); J=rig.data.bones; low=min(cov(q_)[:,2].min() for q_ in C.objects if q_.type=='MESH'); fm=(J['foot.L'].head_local+J['foot.R'].head_local)/2; shift_all(C,Matrix.Rotation(math.pi,4,'Z')@Matrix.Translation((-fm.x,-fm.y+.045,-low)),rig)
        for q_ in C.objects:
            if q_.type=='MESH': q_.parent=rig; a_=q_.modifiers.new('rig','ARMATURE'); a_.object=rig
            elif q_.type=='CURVES': q_['bone']='head'
        slot={'_skin':'skin','_eyes':'eyes','_wet':'eyes','_lashes':'lashes','_teeth':'mouth','_tongue':'mouth','_hair':'hair','_babyhair':'hair','_browhair':'brows'}
        for q_ in C.objects:
            if q_ is not rig and not q_.get('slot'): q_['slot']=slot.get(q_.name[len(who):].split('.')[0],f'cloth_{min(4,len(s.gm)+1)}')
        finish(who,C,rig,s.D,path); return C
ss_=gp_hair.ss
def make(who,path=None,keep=None):
    t0=time.time(); s=Person(who)
    for i,q in enumerate((s.body,s.clothes,s.skin,s.head)): t=time.time(); q(); print(f'[{who}] {q.__name__} {time.time()-t:.0f} s',flush=True); keep and i in(0,1,2) and s.keep(i+1,keep)
    C=s.finish(path); print('MADE',who,round(time.time()-t0),'s',flush=True); return C
# movements for the test: bone, degrees around the axis from left to right (above 0: forwards)
POSES=dict(stride=(('upperleg01.L',30),('upperleg01.R',-18),('lowerleg01.L',-14),('lowerleg01.R',-32),('upperarm01.L',-22),('upperarm01.R',24),('lowerarm01.L',16),('lowerarm01.R',26)),sit=(('upperleg01.L',82),('upperleg01.R',82),('lowerleg01.L',-82),('lowerleg01.R',-82),('upperarm01.L',18),('upperarm01.R',18),('lowerarm01.L',45),('lowerarm01.R',45)),
    reach=(('upperarm01.L',80),('upperarm01.R',80),('lowerarm01.L',12),('lowerarm01.R',12)),up=(('upperarm01.L',-10),('upperarm01.R',140)),turn=())
def posed(rig,name):
    for b in rig.pose.bones: b.rotation_mode='QUATERNION'; b.matrix_basis.identity()
    upd(); [rot(rig,b,(1,0,0),math.radians(a)) for b,a in POSES.get(name,())]
    if name=='turn': [rot(rig,b,(0,0,1),math.radians(a)) for b,a in(('spine03',10),('spine02',10),('neck01',14),('head',20))]
    upd()
def check(who,path=None):
    """moves the finished person and counts what comes through the clothes: points of the underlayer in front of the cloth, points of skin in front of cloth"""
    from lib import reset; reset(); s=bpy.context.scene
    with bpy.data.libraries.load(path or f'{OUTGP}{who}.blend',link=False) as (a,b): b.collections=[c for c in a.collections if c==who]
    C=b.collections[0]; s.collection.children.link(C); rig=next(o for o in C.objects if o.type=='ARMATURE'); R={}
    for n in['rest',*POSES]:
        posed(rig,n); dg=bpy.context.evaluated_depsgraph_get(); T=[]; b=None
        for o in C.objects:
            if o.type!='MESH' or not(o.name==who+'_skin' or str(o.get('slot','')).startswith('cloth')): continue
            q=freeze(o,'t',s.collection,dg); T.append(q) if o.name!=who+'_skin' else None; b=q if o.name==who+'_skin' else b
        c,far=sticks_out(b,T); me=b.data; k=np.ones(len(me.vertices),bool); [k.__setitem__(i,False) for p in me.polygons if p.material_index==1 for i in p.vertices]; tr=bvh_of(T); v=cov(b); m=0
        for i in np.nonzero(k&(v[:,2]<rig.data.bones['neck02'].head_local.z))[0]:
            p=Vector(v[i]); l,nn,_,d=tr.find_nearest(p,.015)
            if l is not None: w=p-l; q=w.dot(nn); m+=q>.0025 and (w-nn*q).length<.0015
        R[n]=(c,round(far,1),m); [bpy.data.objects.remove(q,do_unlink=True) for q in T+[b]]
    print('CHECK',who,'pose: (underlayer in front of the cloth, by mm at most, skin in front of cloth)',R,flush=True); return R
def casting(who,seeds,out,px=300,spp=12,**change):
    """the same person with other faces (numbers for face=), each as a portrait in one sheet"""
    import gp_look,cv2; T=[]
    for f in seeds:
        s=Person(who); s.D.update(face=f,wear=(),**change); s.body(); s.skin(); s.head(); gp_look.look(who,out+'.one.png',['mug'],px=px,spp=spp,live=s,threads=4); im=cv2.imread(out+'.one.png'); os.remove(out+'.one.png'); cv2.putText(im,f'{who} {f}',(6,34),cv2.FONT_HERSHEY_SIMPLEX,.6,(255,255,255),1,cv2.LINE_AA); T.append(im)
    n=min(5,len(T)); T+=[T[0]*0]*(-len(T)%n); cv2.imwrite(out,np.vstack([np.hstack(T[i:i+n]) for i in range(0,len(T),n)]),[1,92]); print('CASTING',out,flush=True)
def finish(who,C,rig,D,path=None):
    C['who']=who; C['space']='person space: x to the right, y ahead, z up, metres'; C['tall']=D['tall']; C['years']=D['years']; C['woman']=D['sex']<.5
    J=rig.data.bones; print('  bones',who,{n:[round(float(v),3) for v in J[n].head_local] for n in('upperarm01.L','lowerarm01.L','wrist.L','upperleg01.L','lowerleg01.L','foot.L','toe2-1.L','eye.L','jaw')})
    os.makedirs(OUTGP,exist_ok=True); p=path or f'{OUTGP}{who}.blend'; bpy.data.libraries.write(p+'.new',{C},fake_user=True,compress=True); os.replace(p+'.new',p); print('  saved',p,os.path.getsize(p)//1024,'KB',[(q.name,len(q.data.vertices) if q.type=='MESH' else len(q.data.points) if q.type=='CURVES' else len(q.data.bones)) for q in C.objects])
if __name__=='__main__':
    for n in args():
        if '=' in n: continue
        try: make(n)
        except Exception: traceback.print_exc()
