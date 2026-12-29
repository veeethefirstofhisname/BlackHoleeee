"""the finished game world in Blender: reads the game files themselves (models with their layers, lists of places) and renders what a camera in the valley sees.
blender -b -t 4 --disable-autoexec -P shot.py -- job.json      job: out,eye,yaw,pitch,fov,W,H,spp,sun[az,el],what[...],reach, see build()"""
import sys; sys.path[:0]=['/home/user/BlackHoleeee/glacier-line/game/tool','/tmp/claude-0/s/952884577171/scratchpad/b3d/py']; sys.dont_write_bytecode=True
from scene import *; import json,glm,water_cy,horizon; from same import SAME
T=ROOT+'game/'; PK=T+'pkg/'; PL=T+'place/'; V_=T+'valley/'
CH=dict(UV=(0,1),lane=(0,),quay=(1,),a=(2,),rock=(2,),c=(2,),la=(2,),tip=(2,),h=(2,),sid=(3,),gravel=(3,),rnd=(3,),tone=(4,),mead=(4,),foam=(4,),cr=(5,),path=(5,),dep=(5,),cav=(6,),edge=(6,),spd=(6,),wet=(7,),lake=(7,),tc=(3,4,5),Attribute=(3,4,5),flow=(2,3),snow=(2,),rib=(3,),bed=(4,),wood=(5,),bare=(6,),green=(7,))
MAT={}; NEED={}; MESH={}; STAT=dict(tri=0,obj=0,inst=0)
def materials(lib,names):
    todo=[n for n in names if (lib,n) not in MAT]
    for n in [n for n in todo if n=='mirror_glass']: q=SAME[lib,n]; materials(q[0],[q[1]]); MAT[lib,n],NEED[lib,n]=MAT[q],NEED[q]; todo.remove(n)
    if not todo: return
    if lib=='water_game':
        for n in todo: MAT[lib,n]=water_cy.make(n)
    else:
        with bpy.data.libraries.load(ROOT+'lib/%s.blend'%lib,link=False) as (a,b): miss=[n for n in todo if n not in a.materials]; b.materials=[n for n in todo if n in a.materials]
        if miss: print('NO MATERIAL',lib,miss)
        for n,m in zip([n for n in todo if n not in miss],b.materials): MAT[lib,n]=m; 'leaf' in n.lower() and dull(m)
    for n in todo:
        s=set(); m=MAT.get((lib,n))
        if m is None: continue
        for q in nodes_of(m.node_tree):
            if q.type=='ATTRIBUTE': s.add(q.attribute_name)
            elif q.type=='UVMAP': s.add('uv:'+(q.uv_map or 'UVMap'))
            elif q.type in('NORMAL_MAP','TANGENT'): s.add('uv:'+(q.uv_map or 'UVMap'))
            elif q.type=='TEX_IMAGE' and not q.inputs[0].is_linked: s.add('uv:UVMap')
            elif q.type=='TEX_COORD' and q.outputs['UV'].is_linked: s.add('uv:UVMap')
        NEED[lib,n]=s
def dull(m,near=12.,far=60.,rough=.85,less=.45):
    """leaves shine like wax from close. From far away one pixel holds many of them, each turned another way: there the light is spread, and a single one must not flash like a mirror (the materials of the game do the same, see SPREAD in looks.py)"""
    for t in {id(q.id_data):q.id_data for q in nodes_of(m.node_tree)}.values():
        for b in [q for q in t.nodes if q.type=='BSDF_PRINCIPLED']:
            d=t.nodes.new('ShaderNodeCameraData'); r=t.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value=near; r.inputs[2].default_value=far; t.links.new(d.outputs['View Distance'],r.inputs[0])
            def put(s,op,x):
                a=t.nodes.new('ShaderNodeMath'); a.operation=op; a.inputs[1].default_value=x; mix=t.nodes.new('ShaderNodeMix'); mix.data_type='FLOAT'; t.links.new(r.outputs[0],mix.inputs[0])
                for i in(a.inputs[0],mix.inputs[2]):
                    if s.is_linked: t.links.new(s.links[0].from_socket,i)
                    else: i.default_value=s.default_value
                t.links.new(a.outputs[0],mix.inputs[3]); t.links.new(mix.outputs[0],s)
            put(b.inputs['Roughness'],'MAXIMUM',rough); put(b.inputs['Specular IOR Level'],'MULTIPLY',1-less)
def nodes_of(t):
    for q in t.nodes:
        yield q
        if q.type=='GROUP' and q.node_tree: yield from nodes_of(q.node_tree)
def tinted(lib,slot):
    """a material with the colour of its object built in"""
    b,_,h=slot.partition('#')
    if not h: return MAT.get((lib,b))
    if (lib,slot) not in MAT:
        m=MAT[lib,b].copy(); t=m.node_tree; c=t.nodes.new('ShaderNodeRGB'); c.outputs[0].default_value=[int(h[i:i+2],16)/255 for i in(0,2,4)]+[1]; [t.links.new(c.outputs[0],l.to_socket) for q in list(t.nodes) if q.type=='OBJECT_INFO' for l in list(q.outputs['Color'].links)]; MAT[lib,slot]=m
    return MAT[lib,slot]
import meshoptimizer as mo,ctypes as ct; _f=mo.simplifier.lib.meshopt_simplifyWithAttributes; _u,_p=ct.c_size_t,ct.POINTER; _f.argtypes=[_p(ct.c_uint),_p(ct.c_uint),_u,_p(ct.c_float),_u,_u,_p(ct.c_float),_u,_p(ct.c_float),_u,_p(ct.c_ubyte),_u,ct.c_float,ct.c_uint,_p(ct.c_float)]; _f.restype=_u
SWAP={}; EYE=np.zeros(3); PIX=0.; ONE=0.; BEHIND=1.; HOR=None; TOP={}; BOX=json.load(open(T+'boxes.json')) if os.path.exists(T+'boxes.json') else {}; WHOLE=('arm','mast','railing','hooks','sail','boat_','pr_','rail_guard','coupe','jeep','bus','anchor','trees','broad','plants','panel','woods','lake/','ballast','loco','coach','lamp')
def thinner(v,n,c,f,P,e,far=0.):
    """as few triangles as one can see from here: no point moves more than e metres, light and layers stay (Nanite does this in Unreal). far: 0 near, 1 from 400 m on: there the light may differ more (it alone kept three quarters of all triangles) and the borders of the tiles are free (gaps of less than a pixel, the coarse ground lies below); up to 2 from 4500 m on, where all lies in haze. Loose small parts go when they are smaller than e"""
    b=max(far-1.,0.); far=min(far,1.); L=np.c_[n,c[:,:8]].astype(np.float32); w=np.r_[np.full(3,(1.5-1.*far-.25*b)*e),np.full(L.shape[1]-3,(1-.8*b)*e)].astype(np.float32); o=[]; Q=[]; k=0
    for s,a,b in P: q=f[a:a+b].astype(np.uint32).ravel().copy(); g=np.empty(q.size,np.uint32); r=np.zeros(1,np.float32); m=mo.simplify_with_attributes(g,q,v.astype(np.float32),L,w,target_index_count=0,target_error=e,options=(0 if far>.5 else mo.SIMPLIFY_LOCK_BORDER)|mo.SIMPLIFY_ERROR_ABSOLUTE|mo.SIMPLIFY_PRUNE,result_error=r); o.append(g[:m].reshape(-1,3)); Q.append((s,k,m//3)); k+=m//3
    f=np.concatenate(o); u,i=np.unique(f,return_inverse=True); return v[u],n[u],c[u],i.reshape(-1,3),[q for q in Q if q[2]]
def away(v,at,M):
    """how far the nearest point of the model, or of its nearest copy, is from the eye"""
    if M is None: return float(np.sqrt(((v+(at-EYE))**2).sum(1).min()))
    M=np.asarray(M,float).reshape(-1,3,4); r=np.linalg.norm(v+at,axis=1).max(); return float((np.linalg.norm(M[:,:,3]-EYE,axis=1)-r*np.linalg.norm(M[:,:,:3],axis=1).max(1)).min())
def model(name,M=None,keep=None):
    """file -> mesh with its layers, once"""
    if name in MESH: return MESH[name]
    H,v,n,c,f=glm.read(SWAP.get(name,PK+name+'.glm')); lib=H['lib']; P=[p for p in H['parts'] if p[2] and p[0]]; STAT['all']=STAT.get('all',0)+len(f)
    if PIX and len(f)>300 and not any(w in name for w in WHOLE):
        d=away(v,np.array(H.get('at',[0,0,0]),float),M); e=.35*PIX*d*BEHIND
        if e>.004: v,n,c,f,P=thinner(v,n,c,f,P,e,min(max((d-100)/300,0.),1.)+min(max((d-1500)/3000,0.),1.))
    TOP[name]=len(f)
    materials(lib,sorted({p[0].split('#')[0] for p in P})); me=bpy.data.meshes.new(name.replace('/','_')); nt=len(f); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.astype(np.float32).ravel()); me.loops.add(3*nt); me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel()); me.polygons.add(nt); me.polygons.foreach_set('loop_start',np.arange(0,3*nt,3,dtype=np.int32)); mi=np.zeros(nt,np.int32); need=set()
    for k,(s,a,b) in enumerate(P):
        m=tinted(lib,s); me.materials.append(m); mi[a:a+b]=k; need|=NEED.get((lib,s.split('#')[0]),set())
    me.polygons.foreach_set('material_index',mi); me.polygons.foreach_set('use_smooth',np.ones(nt,bool)); me.update(calc_edges=False); at=me.attributes.new('custom_normal','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',n.astype(np.float32).ravel())
    for a in sorted(need):
        if a.startswith('uv:'): 
            if c.shape[1]>1: u=me.uv_layers.new(name=a[3:]); u.uv.foreach_set('vector',c[f.ravel()][:,:2].astype(np.float32).ravel())
        elif a in CH and CH[a][0]<c.shape[1]:
            j=[i for i in CH[a] if i<c.shape[1]]
            if len(j)==1: at=me.attributes.new(a,'FLOAT','POINT'); at.data.foreach_set('value',c[:,j[0]].astype(np.float32).copy())
            else: w=np.zeros((len(v),3),np.float32); w[:,:len(j)]=c[:,j]; at=me.attributes.new(a,'FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',w.ravel())
    STAT['tri']+=nt; MESH[name]=(me,np.array(H.get('at',[0,0,0]),float),H); return MESH[name]
def mb(): return '%d MB'%(int(open('/proc/self/statm').read().split()[1])*4096/1e6)
def coll(n):
    if n not in bpy.data.collections: bpy.context.scene.collection.children.link(bpy.data.collections.new(n))
    return bpy.data.collections[n]
def split(M):
    """matrices 3x4 -> place, turn (XYZ), size"""
    M=np.asarray(M,float).reshape(-1,3,4); s=np.linalg.norm(M[:,:,:3],axis=1); d=np.linalg.det(M[:,:,:3])<0; s[d,0]*=-1; R=M[:,:,:3]/s[:,None,:]; return M[:,:,3],np.stack([np.arctan2(R[:,2,1],R[:,2,2]),-np.arcsin(np.clip(R[:,2,0],-1,1)),np.arctan2(R[:,1,0],R[:,0,0])],-1),s
def points(name,p,r,s,ob):
    """many copies of one model"""
    n=len(p); me=bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set('co',p.astype(np.float32).ravel())
    for k,a in(('rot',r),('siz',s)): at=me.attributes.new(k,'FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',a.astype(np.float32).ravel())
    o=bpy.data.objects.new(name,me); ng=bpy.data.node_groups.new(name,'GeometryNodeTree'); ng.interface.new_socket('G',in_out='INPUT',socket_type='NodeSocketGeometry'); ng.interface.new_socket('G',in_out='OUTPUT',socket_type='NodeSocketGeometry'); N=ng.nodes; L=ng.links.new; i=N.new('NodeGroupInput'); u=N.new('NodeGroupOutput'); ip=N.new('GeometryNodeInstanceOnPoints'); oi=N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value=ob; oi.inputs['As Instance'].default_value=True
    def attr(nm): a=N.new('GeometryNodeInputNamedAttribute'); a.data_type='FLOAT_VECTOR'; a.inputs[0].default_value=nm; return a.outputs[0]
    L(i.outputs[0],ip.inputs['Points']); L(oi.outputs['Geometry'],ip.inputs['Instance']); L(attr('rot'),ip.inputs['Rotation']); L(attr('siz'),ip.inputs['Scale']); L(ip.outputs[0],u.inputs[0]); md=o.modifiers.new('i','NODES'); md.node_group=ng; STAT['inst']+=n; return o
def add(name,M=None,index=0,where='world'):
    """a model once (at its own place) or at every matrix of the list"""
    me,at,H=model(name,M); S=coll(where)
    if M is None: o=bpy.data.objects.new(name,me); o.location=at; o.pass_index=index; S.objects.link(o); STAT['obj']+=1; return o
    M=np.asarray(M,float).reshape(-1,3,4).copy(); M[:,:,3]+=M[:,:,:3]@at; p,r,s=split(M)
    if len(M)<9:
        for a,b,c in zip(p,r,s): o=bpy.data.objects.new(name,me); o.location=a; o.rotation_euler=b; o.scale=c; o.pass_index=index; S.objects.link(o); STAT['obj']+=1
        return
    src=bpy.data.objects.new('src_'+name,me); src.pass_index=index; o=points('at_'+name,p,r,s,src); o.pass_index=index; S.objects.link(o)
class Eye:
    def __init__(s,J): s.p=np.array(J['eye'],float); s.yaw=J['yaw']; w=J.get('fov',60.)/2; s.w=w; s.f=np.array([math.sin(math.radians(s.yaw)),math.cos(math.radians(s.yaw))])
    def sees(s,x,y,r,m=4.):
        """is a round thing of radius r at x, y inside the picture (seen from above)"""
        dx,dy=x-s.p[0],y-s.p[1]; d=np.hypot(dx,dy); a=np.abs((np.degrees(np.arctan2(dx,dy))-s.yaw+180)%360-180); return (d<r+30)|(a<s.w+m+np.degrees(np.arcsin(np.clip(r/np.maximum(d,r+1e-6),0,1))))
def clear(x,y,s,above=32.): return HOR is None or HOR.tile(x,y,s,above)          # not hidden behind a mountain. above: how high something on this ground may reach
def land(E,reach=9000.,behind=170.):
    global BEHIND; got=[]
    for d in('land','crag'):
        for k,(x,y,s,lo,hi,*_) in json.load(open(PK+d+'/index.json')).items():
            q=max(abs(x+s/2-E.p[0]),abs(y+s/2-E.p[1]))-s/2
            see=bool(E.sees(x+s/2,y+s/2,s*.72))
            if q<behind or (q<reach and see and clear(x,y,s)): BEHIND=1. if see else 6.; add(d+'/'+k); got+=[(x,y,s)] if d=='land' else []          # what lies beside or behind the camera only throws shadow and light
    BEHIND=1.; return got
def far(E,reach=30000.):
    """the mountains around the valley"""
    got=[]
    for k,(x,y,s,lo,hi,*_) in json.load(open(PK+'far/index.json')).items():
        if math.hypot(x+s/2-E.p[0],y+s/2-E.p[1])-s*.72<reach and E.sees(x+s/2,y+s/2,s*.72) and clear(x,y,s): add('far/'+k); got+=[(x,y,s)]
    return got
def coarse(E,got,wide=False):
    """the rest of the mountains from the wide 20 m map, so that their shadow and their light are there"""
    h=np.load(ROOT+'../dem/r20.npy').astype(np.float32); h=np.nan_to_num(h,nan=600.); st=20.; n=h.shape[0]; g=(np.arange(n)+.5)*st-18000.; X,Y=np.meshgrid(g,g); inn=(X>-3584)&(X<3584)&(Y>-2560)&(Y<5632); have=np.zeros(h.shape,bool)
    for x,y,s in got: have[max(int((y+18000)/st),0):int((y+s+18000)/st),max(int((x+18000)/st),0):int((x+s+18000)/st)]=True
    hh=h-np.where(inn,6.,30.); use=(inn|wide)&~have&(h>-20); m=3; n//=m; b=lambda a:a.reshape(n,m,n,m); use=b(use).any((1,3)); hh=b(hh).min((1,3)); X,Y=b(X).mean((1,3)),b(Y).mean((1,3)); i=np.arange(n*n).reshape(n,n); q=use[:-1,:-1]|use[1:,1:]|use[1:,:-1]|use[:-1,1:]; f=np.stack([i[:-1,:-1][q],i[:-1,1:][q],i[1:,1:][q],i[1:,:-1][q]],-1); u,inv=np.unique(f,return_inverse=True)
    if len(f): mesh('coarse',np.stack([X.ravel()[u],Y.ravel()[u],hh.ravel()[u]],-1),inv.reshape(-1,4),mat=plain_('coarse',(.05,.065,.03)),coll=coll('world'))
def plain_(n,c): m,t=material(n); t.surf(t('BsdfPrincipled',{'Base Color':(*c,1),'Roughness':.95,'Specular IOR Level':.1})); return m
def boxes(folder,E,reach,index=0):
    for k,v in json.load(open(PK+folder+'/index.json')).items():
        b=v if len(v)<8 else [v[0],v[1],v[3],v[4]]; x,y,r=(b[0]+b[2])/2,(b[1]+b[3])/2,math.hypot(b[2]-b[0],b[3]-b[1])/2
        if math.hypot(x-E.p[0],y-E.p[1])-r<reach and E.sees(x,y,r+15) and clear(x-r,y-r,2*r,130. if folder=='track' else 60.): add(folder+'/'+k,index=index)
def listed(name,E,reach,index=0,file=None):
    """the copies of a list that can be seen from here: inside the picture, bigger than a pixel, not behind a mountain. Counted from the middle of the model, for some of them have their zero point far away (the furniture of the cafe has)"""
    q=np.load(file or PL+name+'.npz')
    for k in q.files:
        a=q[k].reshape(-1,3,4); n=k.replace('__','/'); lim=min(reach,240. if k.startswith('ballast') else 700. if 'hooks' in k else 1e9); known=n in BOX
        if known: lo,hi=np.array(BOX[n][1]),np.array(BOX[n][2]); g=np.linalg.norm(a[:,:,:3],axis=1).max(1); c=a[:,:,:3]@((lo+hi)/2)+a[:,:,3]; r=np.linalg.norm(hi-lo)/2*g; top=c[:,2]+(np.abs(a[:,2,:3])@(hi-lo))/2
        else: c=a[:,:,3]; r=np.full(len(a),25.); top=c[:,2]+25
        d=np.hypot(c[:,0]-E.p[0],c[:,1]-E.p[1]); m=(d-r<lim)&E.sees(c[:,0],c[:,1],r+6.)
        if known: m&=(d-r<60)|(r>.6*ONE*d)
        if HOR is not None: m&=HOR.free(c[:,0],c[:,1],top,r)
        if m.any(): add(n,a[m],index)
FAR={**{'trees_sp%d'%k:('trees_so%d'%k,1.) for k in range(6)},'trees_sp6':('trees_so5',8.5/12.5),'trees_sp7':('trees_so5',5/12.5)}
def forest(E,near=170.,reach=9000.,behind=150.):
    q=np.load(PL+'forest.npz'); nm=[str(n) for n in q['names']]; x,y=q['x'],q['y']; d=np.hypot(x-E.p[0],y-E.p[1]); see=((d<behind)|E.sees(x,y,6.))&(d<reach); see&=True if HOR is None else HOR.free(x,y,q['z']+34.,6.); kd=q['kind']; tot=0
    for k,n in enumerate(nm):
        base=see&(kd==k); big=n.startswith(('trees_sp','broad'))
        if not big: base&=d<(420. if 'plants_b' in n else 300.)
        for far in((False,True) if big else (False,)):
            m=base&((d>=near) if far else (d<near) if big else True)
            if not m.any(): continue
            i=np.flatnonzero(m); sc=q['s'][i].astype(float); name=n
            if far:
                if n in FAR: name,f=FAR[n]; sc=sc*f
                else:
                    HB=dict(broad_bl0_lime=10.6,broad_bl1_maple=8.5,broad_bl2_apple=4.7,broad_bl3_pear=6.7,broad_bl4_young=4.2)[n]; HF=[17.,15.,12.,14.5,13.]; v=(i*7919)%5
                    for w in range(5):
                        j=i[v==w]
                        if len(j): put_('broad_bf%d'%w,q,j,q['s'][j].astype(float)*HB/BF[w]); tot+=len(j)
                    continue
            put_(name,q,i,sc); tot+=len(i)
    print('plants',tot)
def pieces(E,file,reach=30000.):
    """far woods, whole pieces of forest"""
    q=np.load(PL+file+'.npz'); q={k:q[k] for k in q.files}; q['a']=q['b']=np.zeros(len(q['x']),np.float32); see=E.sees(q['x'],q['y'],45.)&(np.hypot(q['x']-E.p[0],q['y']-E.p[1])<reach); see&=True if HOR is None else HOR.free(q['x'],q['y'],q['z']+45.,45.); tot=0
    N=[str(a) for a in q['names']]; kd=q['kind']; kd=kd if PIX==0 else kd-kd%2          # of every kind there are two; one, turned differently every time, is enough for a picture
    for k,n in enumerate(N):
        i=np.flatnonzero(see&(kd==k))
        if len(i): put_(n,q,i,q['s'][i].astype(float)); tot+=len(i)
    print(file,tot)
BF={}
def put_(name,q,i,s):
    me,at,H=model(name); src=bpy.data.objects.new('src_'+name+str(len(bpy.data.objects)),me); src.pass_index=9; o=points('for_'+name,np.stack([q['x'][i],q['y'][i],q['z'][i]],-1),np.stack([q['a'][i],q['b'][i],q['turn'][i]],-1),np.repeat(s[:,None],3,1),src); o.pass_index=9; coll('forest').objects.link(o)
def heights():
    for w in range(5): me,_,_=model('broad_bf%d'%w); a=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',a); BF[w]=float(a[2::3].max())
def lamp_(r):
    """a lamp as the game describes it: x y z, direction, colour, lumen, reach, cone, size, only in the dark. One unit of light is worth 1000 cd/m2"""
    from mathutils import Vector; spot=r[12]>0; L=bpy.data.lights.new('lamp','SPOT' if spot else 'POINT'); L.energy=r[9]/1000.*(2./(1.-math.cos(min(r[12],1.55))) if spot else 1.); L.color=r[6:9]; L.shadow_soft_size=max(r[13],.02); o=bpy.data.objects.new('lamp',L); o.location=r[:3]; coll('world').objects.link(o)
    if spot: o.rotation_euler=Vector(r[3:6]).to_track_quat('-Z','Y').to_euler(); L.spot_size=min(2*r[12],3.1); L.spot_blend=min(max(1-r[11]/r[12],.05),1.)
def build(J):
    global PIX,ONE,HOR; E=Eye(J); ONE=0. if J.get('full') else 2*math.tan(math.radians(J.get('fov',60.)/2))/J.get('W',960); HOR=None if J.get('full') or J.get('nohide') else horizon.Horizon(J['eye'],J['yaw'],J.get('fov',60.)); EYE[:]=E.p; PIX=0. if J.get('full') else J.get('lod',.35)/.35*2*math.tan(math.radians(J.get('fov',60.)/2))/J.get('W',960); R=J.get('reach',9000.); W=J.get('what',['land','road','rail','bridge','water','lake','fall','walls','bridges','track','tunnel','stream','town','forest','far','story']); t=time.time(); say=lambda n:print('  %-8s'%n,round(time.time()-t,1),'s',{k:v for k,v in STAT.items()},mb(),flush=True)
    if 'land' in W: got=land(E,R); wide='far' in W; got+=far(E,J.get('wide',30000.)) if wide else []; coarse(E,got,wide); say('land')
    if 'road' in W: boxes('road',E,R); boxes('bridge',E,R); say('road')
    if 'rail' in W: boxes('track',E,min(R,4000.))
    for n in('walls','bridges','track','tunnel','stream','town'):
        if n in W and os.path.exists(PL+n+'.npz'): listed(n,E,R); say(n)
    if 'story' in W:                                                                    # the places of the story (st_NAME.py) and their lamps
        for f in sorted(os.listdir(PL)):
            if not(f.startswith('st_') and f.endswith('.json')): continue
            if os.path.exists(PL+f[:-5]+'.npz'): listed(f[:-5],E,R)
            for r in json.load(open(PL+f))['lamps']:
                if math.dist(r[:3],E.p)<J.get('lamps',60.) and (J.get('dark',1) or len(r)<15 or not r[14]): lamp_(r)          # the last number: burns only in the dark
        say('story')
    if J.get('cover'): listed('cover',E,R,9,J['cover']); say('cover')                                  # made for this standpoint by cover.py eye X Y
    if 'bridge' in W:
        for f in sorted(os.listdir(PK)):
            if not f.startswith(('stones_','mortar','edge_','railing','rock_face','rock_cut','rock_plug','portal_stones','portal_mortar','portal_kit')): continue
            if f[:-4] in BOX: _,lo,hi,_=BOX[f[:-4]]; x,y,r=(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,math.hypot(hi[0]-lo[0],hi[1]-lo[1])/2; q=math.hypot(x-E.p[0],y-E.p[1])-r
            if f[:-4] not in BOX or J.get('full') or q<40 or (E.sees(x,y,r+5) and (HOR is None or HOR.free(x,y,hi[2],r))): add(f[:-4])
        say('bridge')
    if 'water' in W: boxes('water',E,R,7); say('water')
    if 'lake' in W: add('lake/lake',index=8); add('lake/tarn',index=8)
    if 'fall' in W: add('lake/fall',index=7)
    if 'forest' in W: heights(); forest(E,J.get('near',170.),R); say('forest')
    if 'forest' in W: pieces(E,'woods',R); say('woods')
    if 'far' in W: pieces(E,'woods_far',J.get('woods',16000.)); say('far')
    a={}; [a.__setitem__(n.split('/')[0],a.get(n.split('/')[0],0)+t) for n,t in TOP.items()]; print('  most triangles (thousands):',', '.join('%s %d'%(n,t/1000) for n,t in sorted(a.items(),key=lambda q:-q[1])[:14]),flush=True)
    return E
if __name__=='__main__':
    J=json.load(open(args()[0])); SWAP.update(J.get('swap',{})); reset(); W,H=J.get('W',960),J.get('H',540); cycles(W,H,J.get('spp',32),threads=J.get('threads',4),adaptive=J.get('ad',.03),bounces=tuple(J.get('bounces',(4,2,3,5,12)))); s=bpy.context.scene; s.render.use_simplify=True; s.cycles.debug_use_compact_bvh=True; s.cycles.texture_limit_render=str(J.get('tex','2048')); az,el=J.get('sun',(160.,38.)); daylight(az=az,el=el,view=J.get('sky',80.),up=tuple(J.get('up',(6.,1.6)))); water_cy.NOW=J.get('now',3.); E=build(J); y,p=math.radians(J['yaw']),math.radians(J['pitch']); e=J['eye']; camera(e,(e[0]+math.sin(y)*math.cos(p),e[1]+math.cos(y)*math.cos(p),e[2]+math.sin(p)),fov=J.get('fov',60.),fstop=J.get('fstop'),focus=J.get('focus'),clip=(.05,60000)); s.cycles_curves.shape='RIBBONS'
    if any(J.get(k) for k in('train','cars','walkers')): import life; life.all_(J)
    if J.get('extra'): exec(open(J['extra']).read())
    if J.get('quick'): s.view_settings.exposure=J.get('ev',.5); render(J['out'])
    else: passes(J['out'],J.get('strips',1)); J.get('nosky') or sky_only(J['out'][:-4]+'_sky.exr')
