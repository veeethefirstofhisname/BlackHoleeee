"""gp_things.py: things a person of the game carries, as objects of their own (thing_*). Used by gp.py, settings under things= in gp_cast.py.
Every function takes the Person (after its clothes are hung) and places the thing in the rest pose; property bone: the bone it hangs on, if it is stiff."""
import sys; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/py')
from cast import *
import bmesh
from scipy.spatial import cKDTree
from gp_hair import ss,un
import gp_tailor as tl
def bind(o,W,names,most=6):
    """new weights for an object: only bones, at most so many per point, sum 1"""
    o.vertex_groups.clear(); I=np.argsort(-W,1)[:,:most]; Q=np.take_along_axis(W,I,1); Q=np.where(Q<.004,0,Q); Q/=np.maximum(Q.sum(1,keepdims=True),1e-9); vg={}
    for k in range(I.shape[1]):
        for b in np.unique(I[Q[:,k]>0,k]):
            g=vg.get(b) or vg.setdefault(b,o.vertex_groups.new(name=names[b])); r=np.nonzero((I[:,k]==b)&(Q[:,k]>0))[0]; w=np.round(Q[r,k],4)
            for u in np.unique(w): g.add(r[w==u].tolist(),float(u),'REPLACE')
class Kit:
    """collects parts: x to the right of the person, y ahead, z up, metres"""
    def __init__(s): s.V=[];s.F=[];s.M=[];s.n=0
    def add(s,V,F,m): s.V.append(np.asarray(V,float)); s.F+=[[i+s.n for i in f] for f in F]; s.M+=[m]*len(F); s.n+=len(V)
    def box(s,c,d,r,m,seg=3,taper=0.):
        bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1.)
        for v in bm.verts: k=1-taper*(v.co.z>0); v.co=Vector((v.co.x*d[0]*k,v.co.y*d[1]*k,v.co.z*d[2]))
        bmesh.ops.bevel(bm,geom=list(bm.edges),offset=r,segments=seg,profile=.5,affect='EDGES'); bm.verts.index_update(); s.add([np.array(v.co)+c for v in bm.verts],[[v.index for v in f.verts] for f in bm.faces],m); bm.free()
    def lathe(s,c,prof,n,axis='y',rib=None):
        """prof: (radius, along the axis, material); rib: rows with ribs"""
        a=np.arange(n)*2*np.pi/n; R=[]
        for i,(r,h,_) in enumerate(prof): q=r+(.00045*np.where(np.arange(n)%2,1,-1) if rib and i in rib else 0); x,y=np.cos(a)*q,np.sin(a)*q; R.append(np.stack([x,np.full(n,h),y],1) if axis=='y' else np.stack([x,-y,np.full(n,h)],1))
        base=s.n; s.V.append(np.concatenate(R)+np.array(c)); s.n+=n*len(prof)
        for i in range(len(prof)-1): s.F+=[[base+i*n+j,base+(i+1)*n+j,base+(i+1)*n+(j+1)%n,base+i*n+(j+1)%n] for j in range(n)]; s.M+=[prof[i+1][2]]*n
    def make(s,name,mats,C,place):
        V=np.concatenate(s.V); me=bpy.data.meshes.new(name); me.from_pydata((V@place[0].T+place[1]).tolist(),[],s.F); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index',np.array(s.M,np.int32)); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool)); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); [setattr(e,'smooth',e.calc_face_angle(0.)<.62) for e in bm.edges if len(e.link_faces)==2]; bm.to_mesh(me); bm.free(); o=bpy.data.objects.new(name,me); C.objects.link(o); o['slot']='things'; return o
def leather(name,col,scale=850.,rough=.55):
    m,t=material(name); P=OBJ(t); v=t('TexVoronoi',{'Vector':P,'Scale':scale}); v.feature='DISTANCE_TO_EDGE'; h=t.math('ADD',t.math('MULTIPLY',t.ramp(v.outputs[0],[(0,0),(.12,1)]),.12),t.math('MULTIPLY',noise(t,P,220.,3.),.10)); t.surf(t('BsdfPrincipled',{'Base Color':t.mix(t.ramp(noise(t,P,60.,4.),[(.35,0),(.7,1)]),(*col,1),tuple(c*1.5+.004 for c in col)+(1,)),'Roughness':t.math('ADD',rough,t.math('MULTIPLY',noise(t,P,140.,3.),.15)),'Normal':t('Bump',{'Height':h,'Strength':1.,'Distance':.001})})); return m
def camera(s,low=.045,strap=(.020,.028,.020),edge=(.40,.33,.20)):
    """a camera hanging on a strap around the neck. low: how far below the waist its middle hangs (metres above 0: higher), strap, edge: colours"""
    F=s.F; k=Kit(); B0,LE,ME,GL,RU=range(5)
    k.box((0,0,0),(.130,.034,.080),.007,B0); k.box((0,0,-.006),(.1312,.0354,.050),.0066,LE); k.box((.052,.013,-.003),(.027,.056,.072),.0110,LE,4); k.box((-.004,.001,.047),(.046,.042,.026),.0070,B0,3,.22); k.box((-.004,-.001,.0605),(.021,.020,.0026),.0006,ME,1); k.box((-.004,-.022,.047),(.036,.011,.024),.0045,RU); k.box((-.016,-.0172,-.004),(.072,.0024,.049),.0010,GL,2); k.box((.047,-.0172,.004),(.016,.0024,.016),.0030,RU)
    k.lathe((-.006,.0165,-.004),[(.0335,0,ME),(.0335,.0035,ME),(.0312,.0040,B0),(.0312,.0130,B0),(.0326,.0136,RU),(.0326,.0330,RU),(.0312,.0336,B0),(.0312,.0420,B0),(.0326,.0426,RU),(.0326,.0520,RU),(.0318,.0526,B0),(.0342,.0560,B0),(.0342,.0660,B0),(.0334,.0672,B0),(.0296,.0668,B0),(.0280,.0590,B0),(.0262,.0580,GL),(.0180,.0612,GL),(.0090,.0628,GL),(.0002,.0634,GL)],96,'y',{4,5,8,9})
    for c,r,h,m in(((.047,-.004,.040),.0088,.0075,RU),((.027,-.006,.040),.0070,.0060,RU),((-.046,-.002,.040),.0092,.0070,RU)): k.lathe(c,[(.0001,0,B0),(r,0,B0),(r,h*.85,m),(r*.93,h,B0),(.0001,h,ME)],48,'z',{1,2})
    k.lathe((.053,.022,.033),[(.0001,0,ME),(.0056,0,ME),(.0056,.0040,ME),(.0044,.0052,ME),(.0001,.0046,ME)],32,'z')
    for sx in(1,-1): k.lathe((sx*.0665,.002,.029),[(.0040+.0013*math.cos(a),.0013*math.sin(a),ME) for a in np.linspace(0,2*math.pi,9)],20,'y')
    # where it hangs
    sh=np.concatenate([g['V'] for g in s.sheets]); z=F.zw-low; q=sh[(np.abs(sh[:,0])<.05)&(np.abs(sh[:,2]-z)<.05)]; yf=q[:,1].min(); ti=math.radians(-15); L=np.array([[-1,0,0],[0,-1,0],[0,0,1.]])@np.array([[1,0,0],[0,math.cos(ti),-math.sin(ti)],[0,math.sin(ti),math.cos(ti)]]); at=np.array([.004,yf-.030,z])
    mats=[leather('camera_body',(.012,.012,.013),2600.,.42),leather('camera_leather',(.010,.010,.0105)),plain('camera_metal',(.42,.42,.43),.30,metal=1.),plain('camera_glass',(.006,.007,.012),.04,coat=1.),leather('camera_rubber',(.014,.014,.014),3200.,.70)]; o=k.make('thing_camera',mats,s.C,(L,at)); o['bone']='spine03'; i=s.names.index('spine03'); W=np.zeros((len(o.data.vertices),len(s.names))); W[:,i]=1; bind(o,W,s.names); o['bound']=1
    # the strap: a thread pulled tight over everything that is worn
    T=[tl.BVHTree.FromPolygons(s.Pc.tolist(),s.faces)]+[tl.BVHTree.FromPolygons(g['V'].tolist(),g['F']) for g in s.sheets]; lug=[L@np.array([sx*.0705,.002,.029])+at for sx in(1,-1)]; J=lambda n:(s.T[s.names.index(n)]@np.r_[s.J[n],1.])[:3]; nk=J('neck01'); X=[]
    for a in(-1,1): p=lug[0] if a<0 else lug[1]; X.append([p,[a*.075,yf-.03,F.zs-.12],[a*.072,nk[1]-.045,F.zs+.10],[a*.066,nk[1]+.01,F.zs+.145],[a*.040,nk[1]+.075,F.zs+.135]])
    P=np.array(X[0]+[[0,nk[1]+.095,F.zs+.13]]+X[1][::-1]); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; n=150; X=np.stack([np.interp(np.linspace(0,u[-1],n),u,P[:,i]) for i in range(3)],1); N=np.zeros_like(X)
    for r in range(420):
        X[1:-1]=.5*X[1:-1]+.25*(X[:-2]+X[2:]); X[1:-1,2]-=.00002
        if r%4 and r<400: continue
        N*=.6
        for i in range(1,n-1):
            for t in T:
                l,m,_,d=t.find_nearest(Vector(X[i]),.045)
                if l is None: continue
                w=Vector(X[i])-l; h=w.dot(m)
                if (w-m*h).length<.006:
                    if h<.0022: X[i]+=np.array(m)*(.0022-h)
                    if h<.012: N[i]+=np.array(m)*.4
        if r%40==0: u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))]; X=np.stack([np.interp(np.linspace(0,u[-1],n),u,X[:,i]) for i in range(3)],1)
    u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))]; Tn=un(np.gradient(X,axis=0)); w=np.linalg.norm(N,axis=1)>.05; N[~w]=[0,-1.,0]; 
    for _ in range(25): N[1:-1]=.25*N[:-2]+.5*N[1:-1]+.25*N[2:]; N=un(N-Tn*(N*Tn).sum(1,keepdims=True))
    b=np.cross(Tn,N); e=np.minimum(u,u[-1]-u); wd=np.interp(e,[0,.085,.10,.16],[.0045,.0045,.0050,.0165]); ac=np.array([-1,-.94,-.80,-.4,0,.4,.80,.94,1.]); G=X[None]+b[None]*(wd[None]*ac[:,None])[...,None]; G=G+N[None]*(.0010-.0009*np.abs(ac)[:,None,None]**6)
    for q in G.reshape(-1,3):
        for t in T:
            l,m,_,d=t.find_nearest(Vector(q),.02)
            if l is not None:
                w=Vector(q)-l; h=w.dot(m)
                if (w-m*h).length<.003 and h<.0016: q+=np.array(m)*(.0016-h)
    r,c=G.shape[:2]; V=np.concatenate([G.reshape(-1,3),(G-N[None]*.0016).reshape(-1,3)]); f=[]; 
    for i in range(r-1): f+=[[i*c+j,i*c+j+1,(i+1)*c+j+1,(i+1)*c+j] for j in range(c-1)]
    m0=r*c; f+=[[q+m0 for q in x[::-1]] for x in f]; bd=[*range(c),*[i*c+c-1 for i in range(1,r)],*range((r-1)*c+c-2,(r-1)*c-1,-1),*[i*c for i in range(r-2,0,-1)]]; f+=[[bd[i],bd[i]+m0,bd[(i+1)%len(bd)]+m0,bd[(i+1)%len(bd)]] for i in range(len(bd))]
    me=bpy.data.meshes.new('thing_strap'); me.from_pydata(V.tolist(),[],f); me.polygons.foreach_set('use_smooth',np.ones(len(f),bool)); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); q=me.attributes.new('across','FLOAT','POINT'); q.data.foreach_set('value',np.tile(np.repeat(ac,c),2).astype(np.float32)); q=me.attributes.new('along','FLOAT','POINT'); q.data.foreach_set('value',np.tile(np.tile(u,r),2).astype(np.float32))
    m,t=material('camera_strap'); a,l=ATT(t,'across'),ATT(t,'along'); mu=t.math; sl=mu('SINE',mu('ADD',mu('MULTIPLY',l,2*math.pi/.0016),mu('MULTIPLY',mu('ABSOLUTE',a),9.))); st=t.ramp(mu('ABSOLUTE',a),[(.60,0),(.63,1),(.76,1),(.79,0)]); col=t.mix(st,(*strap,1),(*edge,1)); col=t.mix(1,col,t.ramp(noise(t,OBJ(t),600.,3.),[(.3,(.8,.8,.8)),(.7,(1.15,1.15,1.15))]),'MULTIPLY'); t.surf(t('BsdfPrincipled',{'Base Color':col,'Roughness':.82,'Sheen Weight':.15,'Normal':t('Bump',{'Height':mu('MULTIPLY',sl,.16),'Strength':1.,'Distance':.001})})); me.materials.append(m); o=bpy.data.objects.new('thing_strap',me); s.C.objects.link(o); o['slot']='things'; j=cKDTree(s.Pc).query(V,k=6); g=1/np.maximum(j[0],.004)**2; g/=g.sum(1,keepdims=True); Wt=(s.WB[j[1]]*g[...,None]).sum(1); ban=[i for i,q in enumerate(s.names) if q.startswith(('upperarm','lowerarm','wrist','finger','metacarpal','breast'))]; Wt[:,ban]=0; Wt/=np.maximum(Wt.sum(1,keepdims=True),1e-6); e2=np.tile(np.tile(e,r),2)[:,None]; one=np.zeros(len(s.names)); one[s.names.index('spine03')]=1; k_=ss(.22,.04,e2); Wt=Wt*(1-k_)+one*k_; bind(o,Wt,s.names); o['bound']=1; print(f'   camera hangs at {at.round(3).tolist()}, strap {u[-1]:.2f} m')
# ------------------------------------------------------------------ hats, glasses, bags, rope, watch, pen
def _env(s):
    """what the strips of gp_sew.py want to know: the layers they lie on"""
    return dict(p=s,F=s.F,who=s.who,sheets=s.sheets,C=s.C,bind=bind,layers=[(tl.BVHTree.FromPolygons(s.F.P.tolist(),s.faces),.002)]+[(tl.BVHTree.FromPolygons(g['V'].tolist(),g['F']),g['off']) for g in s.sheets if g['edge'] is not None])
def _one(s,bone): w=np.zeros((1,len(s.names))); w[0,s.names.index(bone)]=1; return w
def _done(s,b,name,mats): o=b.build('thing_'+name,mats,s.C,bind,s.names,'things'); o['bound']=1; return o
def _sheet(s): import gp_sew; return gp_sew.trunk(s.F,np.concatenate([g['V'] for g in s.sheets if g['edge'] is not None and g['name']!='shoes']))
def hat(s,style='felt',**k): import gp_sew; gp_sew.hat(s,style,**k)
def glasses(s,style='round',col=(.10,.055,.030),metal=0.,down=.0035):
    """spectacles with clear lenses"""
    from face import spectacles; m=(s.eye['L']+s.eye['R'])/2; e=abs(s.eye['L'][0]-s.eye['R'][0])/2; g,t=material('lens_'+s.who); t.surf(t('BsdfPrincipled',{'Base Color':(.86,.90,.92,1),'Roughness':.03,'Alpha':.09,'Specular IOR Level':.7})); spectacles(s.who,np.eye(3),m,e,s.full,style,[plain('rim_'+s.who,col,.30 if metal else .24,metal=metal,coat=.4),g],s.C,down)
def _pack(b,o,ax,wd,hh,dp,prof,mat,W,n=60,p=4.5):
    """a filled bag: rings along its height. ax: rows across, back, up; prof: (height 0..1, breadth, depth)"""
    th=np.arange(n)*2*np.pi/n; c,s_=np.cos(th),np.sin(th); G=[]
    for z,kw,kd in prof: x=np.sign(c)*np.abs(c)**(2/p)*wd/2*kw; y=np.sign(s_)*np.abs(s_)**(2/p)*dp/2*kd+dp/2; G.append(np.stack([x*(1+.012*np.sin(y*90+z*7)),y+.0025*np.sin(x*70+z*19)*kd,np.full(n,(z-.5)*hh)+.002*np.sin(th*3+z*11)],1)@ax+o)
    G=np.array(G); b.grid(G,np.repeat(W,G.shape[0]*n,0),mat,True,flip=o+ax[1]*dp/2); return G
def backpack(s,col=(.030,.055,.075),second=(.014,.015,.016),size=(.27,.42,.145),down=.0):
    """a small day pack on both shoulders"""
    import gp_sew as gs; E=_env(s); F=s.F; b=gs.Bits(.0016); W=_one(s,'spine02'); sh=_sheet(s); w,h,d=size; zc=F.zs-h*.5+.045-down; q=sh[(np.abs(sh[:,0])<w*.4)&(np.abs(sh[:,2]-zc)<h*.42)&(sh[:,1]>F.mid(zc))]; lo=q[q[:,2]<zc-h*.15][:,1].max(); hi=q[q[:,2]>zc+h*.15][:,1].max(); yb=max(lo,hi)+.004; ti=float(np.clip((hi-lo)/(h*.6),-.25,.25)); up=un(np.array([0,ti,1.])); bk=np.cross(up,[1.,0,0]); bk*=np.sign(bk[1]); ax=np.stack([[1.,0,0],bk,up]); o=np.array([0,(yb if abs(ti)<.02 else max(lo,hi)),zc])+bk*.004
    e=lambda *a:[(z,x,y) for z,x,y in a]; _pack(b,o,ax,w,h,d,e((0.,.02,.02),(.002,.72,.72),(.012,.86,.86),(.04,.95,.95),(.10,1,1),(.25,1.01,1.03),(.45,1.,1.02),(.62,.985,.98),(.78,.95,.90),(.88,.89,.78),(.945,.77,.62),(.98,.60,.46),(.997,.36,.28),(1.,.02,.02)),0,W); G=_pack(b,o+bk*(d*.84)-up*h*.17,ax,w*.86,h*.52,d*.42,e((0.,.02,.02),(.003,.76,.7),(.02,.90,.88),(.07,.98,1),(.3,1.,1.05),(.6,1,1.),(.85,.97,.9),(.95,.90,.75),(.985,.76,.55),(1.,.02,.02)),1 if False else 0,W)
    zp=lambda P,m,r: b.tube(P,np.full(len(P),r),np.repeat(W,len(P),0),m,8); t=np.linspace(-1.,1.,40); arc=np.array([o+ax[0]*(w*.5*math.sin(a*1.5)*.955)+bk*(d*.80)+up*(h*(.17+.255*math.cos(a*1.5)**.8)) for a in t]); zp(arc,2,.0030); arc=np.array([o+ax[0]*(w*.86*.5*math.sin(a*1.45)*.99)+bk*(d*1.20)+up*(h*(-.015+.090*math.cos(a*1.45)**.8)) for a in t]); zp(arc,2,.0026); gs.plate(b,arc[3],bk,up,.007,.026,.003,3,W); hl=np.array([o+ax[0]*x+bk*(.030)+up*(h*.5-.010+.045*math.cos(x/.045*np.pi/2)**.7) for x in np.linspace(-.045,.045,17)]); b.tube(hl,np.full(17,.0085),np.repeat(W,17,0),1,8,.45); gs.plate(b,o+bk*(d*1.305)-up*h*.10,bk,up,.085,.030,.0015,1,W)
    for sd in(1,-1):
        a0=o+ax[0]*sd*.055+up*(h*.40)+bk*.006; z=F.zs; f=lambda zz:(lambda r:r-.012)(sh[(np.abs(sh[:,0]-sd*.105)<.02)&(np.abs(sh[:,2]-zz)<.015)][:,1].min()); P=[a0,[sd*.082,F.mid(z)+.035,z+.090],[sd*.094,F.mid(z)-.050,z+.060],[sd*.112,f(z-.07),z-.07],[sd*.128,f(z-.16),z-.16],[sd*.165,F.mid(z-.23)-.045,z-.235]]; X,N,_=gs.strip(E,b,P,np.r_[.052,.060,.062,.062,.058,.052,.034],.0085,1,.0040,n=90,rounds=130,nc=9); q0,q1=X[-1],o+ax[0]*sd*w*.44-up*h*.40+bk*.02; X2,N2,_=gs.strip(E,b,[q0-0*N[-1],[sd*(abs(q0[0])+.022),(q0[1]+q1[1])/2-.02,(q0[2]*.45+q1[2]*.55)],q1],.022,.0018,1,.0030,n=46,rounds=60,nc=7); gs.plate(b,q0+N[-1]*.0095,N[-1],q0-X[-6],.030,.024,.0050,3,gs.near_w(E,q0[None])); j=int(.80*len(X)); gs.plate(b,X[j]+N[j]*.0092,N[j],X[j]-X[j+2],.032,.010,.0035,3,gs.near_w(E,X[j][None]))
    k=tl.fabric_mat; _done(s,b,'backpack',[k('pack_'+s.who,'canvas',col,.25,lines=(),seams=(),crease=.9,dirt=.15,rough=.8),k('pack2_'+s.who,'canvas',second,.2,lines=(('patch',.004),),seams=(),crease=.3),plain('pack_zip',(.02,.02,.022),.5),plain('pack_buckle',(.013,.013,.014),.35)])
def rope(s,col=(.10,.30,.36),fleck=(.62,.60,.52),turns=7,right=True):
    """a climbing rope coiled over one shoulder and across the body"""
    import gp_sew as gs; E=_env(s); F=s.F; b=gs.Bits(); sd=-1 if right else 1; g=np.random.default_rng(4); z=F.zs; m,yh=.0047,F.mid(F.zh+.06); r=lambda t,zz:float(F.belt(np.array([t]),np.array([zz]))[0])+.05
    for i in range(turns):
        j=(i-(turns-1)/2); dz=j*.0096; k=g.uniform(-1,1,6)*.010; zl=F.zh+.055-abs(j)*.004+k[0]; P=[[sd*(.088+j*.0085),F.mid(z)-.01,z+.10],[sd*(.055+j*.008),F.mid(z-.10)-r(sd*.4,z-.10),z-.10],[-sd*.045+j*.007*sd,F.mid(z-.24)-r(0,z-.24),z-.25+dz+k[1]],[-sd*.125,F.mid(zl+.06)-r(-sd*.9,zl+.06)*.72,zl+.055+dz+k[2]],[-sd*(r(-sd*1.5,F.zh+.05)+.01),F.mid(F.zh+.05),zl+dz],[-sd*.125,F.mid(zl+.06)+r(-sd*2.3,zl+.06)*.72,zl+.055+dz+k[3]],[-sd*.045+j*.007*sd,F.mid(z-.24)+r(np.pi,z-.24),z-.24+dz+k[4]],[sd*(.055+j*.008),F.mid(z-.09)+r(np.pi-.4*sd,z-.09),z-.08+k[5]]]; X,N=gs.pull(P,[t for t,_ in E['layers']],m+.0008+(.0066 if i%3==1 else 0),rounds=90,n=104,closed=True); b.tube(X,np.full(len(X),m),gs.near_w(E,X),0,7,closed=True)
    c=X[int(len(X)*.42)]; mt_=flatmat_=gs.flatmat; ma,t=material('rope_'+s.who); at=t('Attribute'); at.attribute_name='cloth'; sx=t('SeparateXYZ',{0:at.outputs['Vector']}); u,v=sx.outputs[0],sx.outputs[1]; mu=t.math; a1=mu('SINE',mu('ADD',mu('MULTIPLY',u,2*np.pi/.0074),mu('MULTIPLY',v,2*np.pi/.0148))); a2=mu('SINE',mu('SUBTRACT',mu('MULTIPLY',u,2*np.pi/.0074),mu('MULTIPLY',v,2*np.pi/.0148))); h=mu('MULTIPLY',a1,a2); c_=t.mix(mu('GREATER_THAN',a1,.62),(*col,1),(*fleck,1)); c_=t.mix(mu('GREATER_THAN',a2,.80),c_,tuple(x*.35 for x in col)+(1,)); t.surf(t('BsdfPrincipled',{'Base Color':c_,'Roughness':.8,'Sheen Weight':.2,'Normal':t('Bump',{'Height':mu('MULTIPLY',h,.35),'Strength':1.,'Distance':.001})})); _done(s,b,'rope',[ma])
def bag(s,col=(.030,.018,.011),left=True,printer=True,size=(.27,.205,.085)):
    """a shoulder bag of leather at the hip on a strap across the body; printer: a small ticket printer hangs in front of it"""
    import gp_sew as gs; E=_env(s); F=s.F; b=gs.Bits(.0024); W=_one(s,'pelvis.L' if 'pelvis.L' in s.names else 'spine05')*.4+_one(s,'spine05')*.6; sd=1 if left else -1; sh=_sheet(s); z=F.zh-.035; q=sh[(np.abs(sh[:,2]-z)<size[1]*.5)&(sh[:,0]*sd>0)]; q=q[np.abs(q[:,1]-F.mid(F.zh))<.12]; xo=np.abs(q[:,0])[np.abs(q[:,0])<.30].max(); ax=np.stack([[0,-1.,0],[sd*1.,0,0],[0,0,1.]]); o=np.array([sd*(xo+.004),F.mid(F.zh)+.005,z]); w,h,d=size; pr=[(0.,.02,.02),(.004,.86,.80),(.03,.96,.95),(.10,1,1),(.5,1,1.02),(.90,1,.94),(.975,.97,.86),(1.,.92,.74),(1.001,.02,.02)]; _pack(b,o,ax,w,h,d,pr,0,W,p=7.); nx=np.linspace(-1,1,21); vv=np.linspace(0,1,24); G=[]
    for v in vv: a=np.interp(v,[0,.22,.36,1.],[0.,1.,1.25,1.25]); y=np.interp(v,[0,.18,.30,1.],[.006,d*.86,d*1.03,d*1.055]); zz=np.interp(v,[0,.10,.18,.30,1.],[h*.49,h*.507,h*.505,h*.44,-h*.20]); zz=zz-0*nx; cut=.014*np.maximum(np.abs(nx)-.80,0)/.2*(v>.95); G.append(np.stack([nx*w*.507,np.full(21,y),zz+cut],1)@ax+o)
    G=np.array(G); lr=np.repeat((nx[None]*w/2),24,0); lc=np.repeat((vv*(d+h*.7))[:,None],21,1); de=np.minimum(w/2-np.abs(lr),lc[-1:]-lc); nn=np.gradient(G,axis=0); N=np.cross(np.gradient(G,axis=1),nn); N=un(N); N*=np.sign((N*(G-o-ax[1]*d*.4)).sum()); b.slab(G,lr,lc,np.repeat(np.repeat(W[None],24,0),21,1),.0026,0,de,up=N); 
    for x in(-.075,.075): P=np.array([o+ax[0]*x+ax[1]*(d*1.055+.002)+ax[2]*q_ for q_ in np.linspace(h*.10,-h*.30,8)]); g=P[None]+ax[0]*(np.array([-1,-.8,0,.8,1.])*.0095)[:,None,None]; b.slab(g,np.repeat((np.array([-1,-.8,0,.8,1.])*.0095)[:,None],8,1),np.repeat(np.linspace(0,.08,8)[None],5,0),np.repeat(np.repeat(W[None],5,0),8,1),.0022,0,np.repeat(((1-np.abs(np.array([-1,-.8,0,.8,1.])))*.0095)[:,None],8,1),up=np.repeat(ax[1][None],8,0)[None]); gs.plate(b,P[5]+ax[1]*.001,ax[1],ax[2],.026,.021,.0032,1,W)
    z=F.zs; a0=o-ax[0]*w*.47+ax[1]*d*.45+ax[2]*h*.42; a1=o+ax[0]*w*.47+ax[1]*d*.45+ax[2]*h*.42; f=lambda x,zz,s_:(lambda q_:(q_[:,1].min()-.01 if s_<0 else q_[:,1].max()+.01) if len(q_) else F.mid(zz)+s_*.13)(sh[(np.abs(sh[:,0]-x)<.02)&(np.abs(sh[:,2]-zz)<.015)]); P=[a1,[sd*.13,f(sd*.13,F.zh+.12,-1),F.zh+.12],[0,f(0,F.zs-.20,-1),F.zs-.20],[-sd*.072,F.mid(z)-.08,z+.03],[-sd*.082,F.mid(z)+.005,z+.105],[-sd*.070,F.mid(z)+.09,z+.03],[0,f(0,F.zs-.20,1),F.zs-.20],[sd*.13,f(sd*.13,F.zh+.12,1),F.zh+.12],a0]; X,N,_=gs.strip(E,b,P,.032,.0026,0,.0030,n=150,rounds=200)
    if printer:
        c=a1+(X[14]-a1)*0+ax[1]*(d*.60+.026)-ax[2]*(.045)+ax[0]*(-.045); c=o+ax[1]*(d*1.06+.0225)+ax[0]*.0-ax[2]*.030; k=np.stack([ax[0],ax[1],ax[2]]); _pack(b,c-ax[1]*.022,k,.084,.150,.044,[(0.,.02,.02),(.004,.86,.8),(.03,.97,.96),(.08,1,1),(.92,1,1),(.97,.97,.96),(.996,.86,.8),(1.,.02,.02)],2,W,p=9.); gs.plate(b,c+ax[1]*.0222+ax[2]*.026,ax[1],ax[2],.062,.060,.0012,3,W); [gs.plate(b,c+ax[1]*.0222+ax[0]*x+ax[2]*y,ax[1],ax[2],.014,.009,.0022,4,W) for x in(-.022,0,.022) for y in(-.020,-.035,-.050)]; pp=np.linspace(0,1,8); g=np.array([[c+ax[0]*x+ax[2]*(.074+.040*q_)+ax[1]*(.006+.016*q_**2) for q_ in pp] for x in np.linspace(-.027,.027,6)]); b.slab(g,np.repeat(np.linspace(0,.05,6)[:,None],8,1),np.repeat(pp[None]*.05,6,0),np.repeat(np.repeat(W[None],6,0),8,1),.0003,5,up=np.repeat(ax[1][None],8,0)[None])
    _done(s,b,'bag',[gs.flatmat('bag_'+s.who,col,.42,300.,.1,grain=900.,stitch=(.30,.22,.13),lines=(.0045,),wear=.35),plain('bag_metal',(.55,.54,.50),.28,metal=1.),plain('printer_case',(.020,.021,.023),.45),plain('printer_screen',(.012,.016,.020),.08,coat=.8),plain('printer_key',(.09,.10,.11),.5),plain('printer_paper',(.72,.72,.69),.8)])
def watch(s,left=True,case=(.60,.59,.56),dial=(.70,.69,.65),strap=(.020,.012,.009),up=.014):
    """a wrist watch with a leather strap and hands, no name on it"""
    import gp_sew as gs; b=gs.Bits(.0022); F=s.F; x='L' if left else 'R'; J=lambda n:(F.T[s.names.index(n)]@np.r_[F.J[n],1.])[:3]; wr,el=J('wrist.'+x),J('lowerarm01.'+x); T=un(wr-el); c0=wr-T*up; own=[i for i,n in enumerate(s.names) if n.endswith('.'+x) and n.startswith(('lowerarm','wrist'))]; V=s.Pc[F.W[:,own].sum(1)>.6]; k=np.abs((V-c0)@T)<.008; V=V[k]; V=V[np.linalg.norm(V-c0,axis=1)<.06]; c=V.mean(0); a=un(np.array([1. if left else -1.,0,0])-T*((1. if left else -1.)*T[0])); bb=np.cross(T,a); Q=np.stack([(V-c)@a,(V-c)@bb],1); th=np.arange(64)*2*np.pi/64; r=gs.hull(Q,np.zeros(2),np.stack([np.cos(th),np.sin(th)],1))+.0012; r=gs.gaussian_filter1d(r,1.5,mode='wrap'); w=_one(s,'lowerarm02.'+x); ac=np.array([-1,-.94,-.5,0,.5,.94,1.])*.0088; ring=c+a[None]*(np.cos(th)*r)[:,None]+bb[None]*(np.sin(th)*r)[:,None]; ring=np.r_[ring,ring[:1]]; o_=un(ring-c); G=ring[None]+T*ac[:,None,None]+o_[None]*.0022; b.slab(G,np.repeat(ac[:,None],65,1),np.repeat(np.linspace(0,.19,65)[None],7,0),np.repeat(np.repeat(w[None],7,0),65,1),.0020,0,np.repeat((.0088-np.abs(ac))[:,None],65,1),up=np.repeat(o_[None],7,0)); j=0; p=c+a*(r[0]+.0010); t2=np.arange(40)*2*np.pi/40; R=lambda q,h:p+T[None]*(np.cos(t2)*q)[:,None]+bb[None]*(np.sin(t2)*q)[:,None]+a*h; W=lambda n:np.repeat(w,n*40,0); G=np.array([R(.0165,.0),R(.0190,.0012),R(.0192,.0060),R(.0180,.0078),R(.0168,.0080),R(.0164,.0068)]); b.grid(G,W(6),1,True,flip=p); G=np.array([R(.0165,.0068),R(.0002,.0068)]); b.grid(G,W(2),2,True,flip=p-a*.01); m=lambda q,l,wd,h,mt_:gs.plate(b,p+a*h+(T*math.cos(q)+bb*math.sin(q))*l[0],a,T*math.cos(q)+bb*math.sin(q),wd,l[1],.0003,mt_,w); [m(i*np.pi/6,(.0142,.0028),.0009,.0069,3) for i in range(12)]; m(.9,(.0045,.0095),.0011,.0072,3); m(2.6,(.0062,.0130),.0008,.0075,3)
    for sg in(1,-1): b.tube(np.array([p+bb*sg*.0185+T*q+a*.0025 for q in(-.0098,.0098)]),np.full(2,.0011),np.repeat(w,2,0),1,8)
    b.tube(np.array([p-T*0+T*.0190+a*.0040,p+T*.0222+a*.0040]),np.array([.0021,.0021]),np.repeat(w,2,0),1,10); _done(s,b,'watch',[gs.flatmat('watch_strap',strap,.45,grain=1800.,stitch=(.12,.08,.05),lines=(.0018,)),plain('watch_case',case,.22,metal=1.),plain('watch_dial',dial,.35,coat=1.),plain('watch_hand',(.02,.02,.022),.3)])
def pen(s,x=.088,top=.099,col=(.45,.45,.46),second=(.012,.020,.060)):
    """a ball pen in the breast pocket: only its end and the clip can be seen. top: how far below the shoulder joint"""
    import gp_sew as gs; b=gs.Bits(); t=_env(s)['layers'][-1][0]; F=s.F; z=F.zs-top; h=t.ray_cast(Vector((x+.030,-1.,z-.03)),Vector((0,1.,0)),2.); p=np.array(h[0]) if h[0] is not None else np.array([x,F.mid(z)-.12,z-.03]); W=gs.near_w(_env(s),p[None]); y=p[1]; P=np.array([[p[0],y-.0030,z-.020],[p[0],y-.0036,z+.004],[p[0],y-.0036,z+.010]]); b.tube(P,np.array([.0042,.0042,.0030]),np.repeat(W,3,0),1,12); P=np.array([[p[0],y-.0044,z+.012],[p[0],y-.0088,z+.008],[p[0],y-.0088,z-.010],[p[0],y-.0082,z-.032]]); b.tube(P,np.full(4,.0012),np.repeat(W,4,0),0,6,1.8); b.tube(np.array([[p[0],y-.0036,z+.009],[p[0],y-.0036,z+.019]]),np.array([.0024,.0024]),np.repeat(W,2,0),0,10); _done(s,b,'pen',[plain('pen_metal',col,.25,metal=1.),plain('pen_case',second,.25,coat=.5)])
