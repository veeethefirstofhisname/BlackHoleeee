"""moving parts of a view on layers of their own: whatever stands still only cuts holes into the picture, so just the moving things cost time.
args: view tag width samples first last [what=train v=metres per frame d0=start ad=noise prog=1 plate=samples sun=samples part=x0,y0,x1,y1 libs= near= ...]
plate: the same view with nothing that moves. sun: how much of that light comes from the sun (for the shadows that travel over it)."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from scene import *; from train import *; from mathutils import Matrix,Vector
a=args(); name,tag,W,spp,f0,f1=a[0],a[1],*map(int,a[2:6]); kv=dict(x.split('=',1) for x in a[6:]); V=dict(VIEWS[name]); what=kv.get('what','train').split(','); H=W*716//1280; MO=OUT+f'mo/{tag}/'; os.makedirs(MO,exist_ok=True)
reset(); cycles(W,H,spp,threads=4,adaptive=float(kv.get('ad',.03))); SUN=daylight(az=float(kv.get('sun_az',V.get('sun',152))),el=float(V.get('el',37)),view=float(V.get('sky',90)),up=V.get('up',(6.,1.6))); t0=time.time(); s=bpy.context.scene; r=s.render
KEEP=float(kv.get('keep',0)); PATH=rail(np.arange(-20,190,4.))[0] if 'train' in what else np.zeros((0,2))
if 'village' in what: import roads; PATH=np.concatenate([roads.DOWN.P[1100::40],roads.UP.P[:-1100:40],roads.PROM,roads.LEFT.P[::40]])
if 'path' in kv: PATH=np.concatenate([PATH,np.array([[float(q) for q in w.split(':')] for w in kv['path'].split(',')])])
if KEEP and ('keepplate' in kv or 'plate' not in kv and 'sun' not in kv):                                     # plants far from the camera and from the way of the moving things are not needed here
    from scipy.spatial import cKDTree; _in,_tr=instancer,cKDTree(np.concatenate([PATH,np.array([[V['eye'][0],V['eye'][1]]])]))
    def instancer(n,pts,coll,seed=0):
        pts=np.asarray(pts); k=_tr.query(pts[:,:2])[0]<KEEP; print('keep',n,int(k.sum()),'of',len(k)); return _in(n,pts[k],coll,seed) if k.any() else None
    import scene; scene.instancer=instancer
libs=[l for l in kv.get('libs',V.get('libs','via,cliff,water')).split(',') if l and l!='train']
landscape(near=V.get('ground',True) if V.get('ground')!='near' else True,vil='vil' in libs and V.get('ground')!='vil')
e=[float(v) for v in V['eye']]; y,p=math.radians(V['yaw']),math.radians(V['pitch']); c=camera(e,(e[0]+math.sin(y)*math.cos(p),e[1]+math.cos(y)*math.cos(p),e[2]+math.sin(p)),fov=V['fov'],fstop=V.get('fstop'),focus=V.get('focus'))
if kv.get('cover')!='0': cover(kv.get('cover',name))
for l in libs:
    if l=='water': place('water'); instancer('stream_stones',np.load(G+'water.npz')['stones'],load_coll('plants',('stones',))['stones'])
    elif l in('alp','vil'): houses(l)
    else: place(l); l=='cliff' and plugs()
if V.get('extra') and kv.get('extra')!='0': exec(V['extra'])
if 'post' in kv: exec(open(ROOT+'py/'+kv['post']).read())                             # what this view needs changed before the camera runs
s.cycles_curves.shape='RIBBONS'; still=[o for o in s.objects if o.type not in('CAMERA','LIGHT')]
def exr(depth='16'):
    im=r.image_settings
    if hasattr(im,'media_type'): im.media_type='MULTI_LAYER_IMAGE'
    im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth=depth; im.exr_codec='ZIP'; v=s.view_layers[0]; v.use_pass_mist=True; v.use_pass_z=True; s.world.mist_settings.start=0; s.world.mist_settings.depth=60000; s.world.mist_settings.falloff='LINEAR'; r.film_transparent=True
def box(x0,y0,x1,y1): r.use_border=True; r.use_crop_to_border=True; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=x0,x1,y0,y1
light_images()
if 'plate' in kv or 'sun' in kv:
    P_=[float(q) for q in kv['part'].split(',')] if 'part' in kv else None; x_='_'+kv.get('name','part') if P_ else ''
    if P_: box(P_[0],1-P_[3],P_[2],1-P_[1])
    ns=int(kv.get('strips',1))
    if 'plate' in kv: s.cycles.samples=int(kv['plate']); s.cycles.adaptive_threshold=float(kv.get('pad',.02)); passes(MO+f'plate{x_}.exr',ns); P_ or os.path.exists(MO+'sky.exr') or 'nosky' in kv or print('sky later')
    if 'sun' in kv:
        s.cycles.samples=int(kv['sun']); s.cycles.adaptive_threshold=.05; W_=s.world.node_tree; [setattr(n.inputs[1],'default_value',0.) for n in W_.nodes if n.type=='BACKGROUND' and not n.inputs[1].is_linked]; hid=[o for o in s.objects if o.type=='LIGHT' and o!=SUN and not o.hide_render]; [setattr(o,'hide_render',True) for o in hid]; passes(MO+f'sunny{x_}.exr',ns)
    print('PLATE done',round(time.time()-t0,1),flush=True); sys.stdout.flush(); os._exit(0)
CATCH=tuple(q for q in kv.get('catch','').split(',') if q)                                # what takes the shadows of the moving things
for o in still:
    if CATCH and o.name.split('.')[0].startswith(CATCH): o.is_shadow_catcher=True
    else: o.is_holdout=True
if CATCH and 'fullground' not in kv:                                                   # under the shadows a plain ground does: only how much darker it gets is kept
    from mats import material,ATT; m,t=material('ground_plain'); col=t.mix(ATT(t,'mead'),(.30,.27,.22),(.085,.120,.035)); [col:=t.mix(ATT(t,q_),col,w_) for q_,w_ in(('path',(.40,.33,.24)),('edge',(.26,.25,.22)),('lane',(.165,.162,.155)),('quay',(.42,.39,.33)))]; t.surf(t('BsdfDiffuse',{'Color':col}))
    for o in still:
        if o.is_shadow_catcher and o.type=='MESH': [setattr(sl,'material',m) for sl in o.material_slots]
    s.cycles.max_bounces=6; s.cycles.diffuse_bounces=2; s.cycles.glossy_bounces=3
if CATCH: print('catching shadows:',sorted({o.name.split('.')[0] for o in still if o.is_shadow_catcher}))
r.use_persistent_data=True; UPD=[]; MOV=[]                                                     # moving things: (object, function frame -> matrix, half sizes for the picture frame)
if 'train' in what:
    VEL=float(kv.get('v',.60)); D0=float(kv.get('d0',-22.)); T=train(D0,eye=(e[0],e[1],e[2]),near=float(kv.get('near',.1)),plan=V.get('plan'))
    for k,o in enumerate(T): MOV.append((o,(lambda f,k=k:pose(D0+VEL*f-(0 if k==0 else 15.9+18.9*(k-1)),3.10 if k==0 else 6.5)),(1.6,6.75 if k==0 else 9.75,-.3,6.0 if k==0 else 4.2)))
for w_ in what:
    if w_ not in('train',): exec(open(ROOT+f'py/mv_{w_}.py').read())
if f0>=900: MOV=[(o,(lambda f,fn=fn:fn(f-1000)),h) for o,fn,h in MOV]; UPD=[(lambda f,u=u:u(f-1000)) for u in UPD]                   # pictures 900 to 999 are the moments just before picture 0 (for a clean loop)
for o,fn,_ in MOV:
    o.rotation_mode='QUATERNION'; q0=None
    for f in range(f0-1,f1+2):
        o.matrix_world=fn(f); q=o.rotation_quaternion.copy()
        if q0 is not None and q0.dot(q)<0: q.negate(); o.rotation_quaternion=q
        q0=q; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
r.use_motion_blur='still' not in kv; r.motion_blur_shutter=float(kv.get('shutter',.5)); exr()
LD=None
if CATCH: bpy.context.view_layer.update(); v_=SUN.matrix_world.to_3x3()@Vector((0,0,-1)); LD=np.array(v_)/abs(v_[2]); print('shadow per metre of height',np.round(LD,2))      # way of the light, per metre of height
def bbox(f):
    """one frame around everything that moves, or with split=1 one around each group of things"""
    bpy.context.view_layer.update(); M=np.array(c.matrix_world.inverted()); k=.5/math.tan(c.data.angle_x/2); B_=[]
    for o,fn,h in MOV:
        if h is None: continue
        P=[]; n=0
        for g in(f-.3,f+.3):
            m=np.array(fn(g))
            for yy in np.linspace(-h[1],h[1],9):
                for x in(-h[0],h[0]):
                    for z in(h[2],h[3]):
                        w=m@np.array([x,yy,z,1.]); L=[w]
                        if LD is not None and z==h[3]: L.append(np.r_[w[:3]+LD*(h[3]-h[2])*1.15,1.])
                        for w_ in L:
                            q=M@w_; z_=max(-q[2],.8); n+=q[2]<-.8; P.append((.5+q[0]/z_*k,.5+q[1]/z_*k*W/H))
        if not n: continue
        P=np.array(P); q=6/W if LD is None else 14/W; b=max(0,P[:,0].min()-q),max(0,P[:,1].min()-q*2),min(1,P[:,0].max()+q),min(1,P[:,1].max()+q*2)
        if b[2]-b[0]>2/W and b[3]-b[1]>2/H: B_.append(list(b))
    if not B_: return []
    if 'split' not in kv: B_=np.array(B_); return [[B_[:,0].min(),B_[:,1].min(),B_[:,2].max(),B_[:,3].max()]]
    ch=True
    while ch:                                                                          # boxes that touch become one
        ch=False
        for i in range(len(B_)):
            for j in range(i+1,len(B_)):
                p,q=B_[i],B_[j]
                u=[min(p[0],q[0]),min(p[1],q[1]),max(p[2],q[2]),max(p[3],q[3])]; A_=lambda b:(b[2]-b[0])*(b[3]-b[1])
                if (min(p[2],q[2])>max(p[0],q[0])-4/W and min(p[3],q[3])>max(p[1],q[1])-4/H) or A_(u)-A_(p)-A_(q)<float(kv.get('join',.012)): B_[i]=u; B_.pop(j); ch=True; break
            if ch: break
    return B_
bbox0=bbox
if kv.get('spot') in('wheels','rects'):                                                                        # only pieces of one thing are rendered again: spot=wheels of the bus (motion.py ... V2w ... spot=wheels)
    import json; AX_=json.load(open(G+'cars.json'))['bus']['axles']; BUS=[q for q in MOV if q[0].name.startswith('drive_bus')][0]
    def bbox(f):
        bpy.context.view_layer.update(); M=np.array(c.matrix_world.inverted()); k=.5/math.tan(c.data.angle_x/2); m0=np.array(BUS[1](f)); sg=1 if (np.linalg.inv(m0)@np.array([*c.matrix_world.translation,1.]))[0]>0 else -1; B_=[]
        for y,x,r_,_ in(AX_ if kv['spot']=='wheels' else()):
            P=[]
            for g in(f-.3,f,f+.3):
                m=np.array(BUS[1](g))
                for x_ in(.60,1.28):
                    for y_ in(-.62,0,.62):
                        for z_ in(.0,1.0): q=M@(m@np.array([sg*x_,y+y_,z_,1.])); q[2]<-.8 and P.append((.5+q[0]/-q[2]*k,.5+q[1]/-q[2]*k*W/H))
            if len(P)<20: continue
            P=np.array(P); a_=14/W; b=[max(0,P[:,0].min()-a_),max(0,P[:,1].min()-a_*W/H),min(1,P[:,0].max()+a_),min(1,P[:,1].max()+a_*W/H)]
            if b[2]-b[0]>10/W and b[3]-b[1]>10/H: B_.append(b)
        for q_ in kv.get('rects','').split(';'):                                       # x0,y0,x1,y1 from the top left
            if not q_: continue
            q0,q1,q2,q3=(float(v) for v in q_.split(','))
            for w_ in bbox0(f):
                b=[max(w_[0],q0),max(w_[1],1-q3),min(w_[2],q2),min(w_[3],1-q1)]
                if b[2]-b[0]>8/W and b[3]-b[1]>8/H: B_.append(b)
        ch=True
        while ch:
            ch=False
            for i in range(len(B_)):
                for j in range(i+1,len(B_)):
                    p_,q_=B_[i],B_[j]
                    if min(p_[2],q_[2])>max(p_[0],q_[0]) and min(p_[3],q_[3])>max(p_[1],q_[1]): B_[i]=[min(p_[0],q_[0]),min(p_[1],q_[1]),max(p_[2],q_[2]),max(p_[3],q_[3])]; B_.pop(j); ch=True; break
                if ch: break
        return B_
if kv.get('spot')=='body':                                                               # only the vehicles and people themselves, and only the big ones: the rest of the picture is worked out from the pictures beside it
    BIG=float(kv.get('big',120))                                                       # height in the picture from which a thing counts as big
    def bbox(f):
        bpy.context.view_layer.update(); M=np.array(c.matrix_world.inverted()); k=.5/math.tan(c.data.angle_x/2); B_=[]
        for o,fn,h in MOV:
            if h is None or 'who' in kv and not o.name.startswith(tuple(kv['who'].split(','))): continue
            P=[]; n=0
            for g in(f-.27,f,f+.27):
                m=np.array(fn(g))
                for yy in np.linspace(-h[1],h[1],7):
                    for x in(-h[0],h[0]):
                        for z in(h[2],h[3]): q=M@(m@np.array([x,yy,z,1.])); n+=q[2]<-.6; P.append((.5+q[0]/max(-q[2],.6)*k,.5+q[1]/max(-q[2],.6)*k*W/H))
            if n<4: continue
            P=np.array(P); a_=12/W; b=[max(0,P[:,0].min()-a_),max(0,P[:,1].min()-a_*W/H),min(1,P[:,0].max()+a_),min(1,P[:,1].max()+a_*W/H)]
            if (P[:,1].max()-P[:,1].min())*H<BIG or b[2]-b[0]<8/W or b[3]-b[1]<8/H: continue
            b[0]=max(0,b[0]-float(kv.get('cast',0))*(P[:,1].max()-P[:,1].min())*H/W)                   # cast=.7: room for the shadow on the left, in heights of the body
            B_.append(b)
        ch=True
        while ch:
            ch=False
            for i in range(len(B_)):
                for j in range(i+1,len(B_)):
                    p_,q_=B_[i],B_[j]
                    if min(p_[2],q_[2])>max(p_[0],q_[0]) and min(p_[3],q_[3])>max(p_[1],q_[1]): B_[i]=[min(p_[0],q_[0]),min(p_[1],q_[1]),max(p_[2],q_[2]),max(p_[3],q_[3])]; B_.pop(j); ch=True; break
                if ch: break
        if 'one' in kv and B_: B_=[[min(q[0] for q in B_),min(q[1] for q in B_),max(q[2] for q in B_),max(q[3] for q in B_)]]   # one=1: a single frame round all of them costs less than several
        return B_
if kv.get('spot')=='walk':                                                               # the people of who= with their shadows, and whatever else moves where the still picture has changed since (changed= mask of the picture)
    MK=np.load(ROOT+kv['changed']); WHO=tuple(kv['who'].split(',')); MOV_=MOV; assert MK.shape==(H,W),MK.shape
    def bbox(f):
        bpy.context.view_layer.update(); M=np.array(c.matrix_world.inverted()); k=.5/math.tan(c.data.angle_x/2); A_,B_=[],[]; ar=lambda q:(q[2]-q[0])*(q[3]-q[1])
        for o,fn,h in MOV_:
            if h is None: continue
            P=[]; n=0; per=o.name.startswith('root_'); h=(.42,.42,0.,1.85) if per else h
            for g in(f-.3,f+.3):
                m=np.array(fn(g))
                for yy in np.linspace(-h[1],h[1],9):
                    for x in(-h[0],h[0]):
                        for z in(h[2],h[3]):
                            w=m@np.array([x,yy,z,1.])
                            for w_ in([w] if z==h[2] else [w,np.r_[w[:3]+LD*(h[3]-h[2])*1.2,1.]]): q=M@w_; z_=max(-q[2],.6); n+=q[2]<-.8; P.append((.5+q[0]/z_*k,.5-q[1]/z_*k*W/H))
            if not n: continue
            P=np.array(P); b=[int(max(0,P[:,0].min()*W-14)),int(max(0,P[:,1].min()*H-14)),int(min(W,P[:,0].max()*W+14)),int(min(H,P[:,1].max()*H+14))]
            if b[2]-b[0]<3 or b[3]-b[1]<3: continue
            if o.name.startswith(WHO): A_.append(b); continue
            q=MK[b[1]:b[3],b[0]:b[2]]
            if q.sum()>=25: yy,xx=np.nonzero(q); B_.append([max(0,b[0]+int(xx.min())-6),max(0,b[1]+int(yy.min())-6),min(W,b[0]+int(xx.max())+7),min(H,b[1]+int(yy.max())+7)])
        if A_: A_=[[min(q[0] for q in A_),min(q[1] for q in A_),max(q[2] for q in A_),max(q[3] for q in A_)]]
        L=A_+B_; ch=True
        while ch:
            ch=False
            for i in range(len(L)):
                for j in range(i+1,len(L)):
                    p_,q_=L[i],L[j]; u=[min(p_[0],q_[0]),min(p_[1],q_[1]),max(p_[2],q_[2]),max(p_[3],q_[3])]
                    if ar(u)-ar(p_)-ar(q_)<12000: L[i]=u; L.pop(j); ch=True; break
                if ch: break
        return [[q[0]/W,1-q[3]/H,q[2]/W,1-q[1]/H] for q in L]
def order(n0,n1):
    L=[]
    for q,o in((8,7),(8,3),(4,1),(2,0)): L+=[f for f in range(n1-1,n0-1,-1) if f%q==o]
    return L
print('SCENE ready',round(time.time()-t0,1),flush=True)
if 'empty' in kv:                                                                      # the same layer once without the moving things: what the houses and trees already keep dark
    if not os.path.exists(MO+'empty.exr'):
        h_=[o for o,_,_ in MOV]; h_+=[q for o in h_ for q in o.children_recursive]; h_+=[q for c_ in bpy.data.collections if c_.name.startswith(('walk_','traffic')) for q in c_.objects]; w_=[(o,o.hide_render) for o in set(h_)]; [setattr(o,'hide_render',True) for o,_ in w_]; n_=s.cycles.samples; s.cycles.samples=int(kv['empty']); s.frame_set(f0); box(0,0,1,1); r.filepath=MO+'tmp_empty.exr'; bpy.ops.render.render(write_still=True); os.replace(MO+'tmp_empty.exr',MO+'empty.exr'); [setattr(o,'hide_render',v) for o,v in w_]; s.cycles.samples=n_; print('EMPTY done',round(time.time()-t0,1),flush=True)
if 'emptyfix' in kv and not os.path.exists(MO+'empty_fix.exr'):                       # the same for one rectangle only
    e_=[float(q) for q in kv['emptyfix'].split(',')]; h_=[o for o,_,_ in MOV]; h_+=[q for o in h_ for q in o.children_recursive]; h_+=[q for c_ in bpy.data.collections if c_.name.startswith(('walk_','traffic')) for q in c_.objects]; w_=[(o,o.hide_render) for o in set(h_)]; [setattr(o,'hide_render',True) for o,_ in w_]; n_=s.cycles.samples; s.cycles.samples=32; s.frame_set(f0); box(e_[0],1-e_[3],e_[2],1-e_[1]); r.filepath=MO+'empty_fix.exr'; bpy.ops.render.render(write_still=True); [setattr(o,'hide_render',v) for o,v in w_]; s.cycles.samples=n_; print('EMPTY part done',round(time.time()-t0,1),flush=True)
for f in ([int(q) for q in kv['only'].split(',')] if 'only' in kv else [f for f in (order(f0,f1) if 'prog' in kv else range(f0,f1)) if ('odd' not in kv or f%2) and ('step' not in kv or f%int(kv['step'])==1)]):
    fn=MO+f'{f:04d}.exr'
    if os.path.exists(fn): continue
    ex=float(kv.get('shutter',.5))                                                          # how long the shutter is open, in pictures
    if 'close' in kv: a_,b_,v_=[float(q) for q in kv['close'].split(',')]; ex=v_+(ex-v_)*min(max((f-a_)/(b_-a_),0.),1.)      # close=229,253,.5: half a picture until 229, from there to 253 ever shorter
    if 'open' in kv: a_,b_,v_=[float(q) for q in kv['open'].split(',')]; ex=ex+(v_-ex)*min(max((f-a_)/(b_-a_),0.),1.)         # open=300,328,.5: from picture 300 to 328 it grows again to half a picture
    r.motion_blur_shutter=ex
    t1=time.time(); s.frame_set(f); t2=time.time(); [u(f) for u in UPD]; bb=bbox(f); t3=time.time()
    if not bb: np.save(MO+f'{f:04d}.npy',np.zeros(4)); continue
    t=time.time()
    for i,b in enumerate(bb):                                                           # NNNN.exr, then NNNN_1.exr, ... with their frames in NNNN.npy
        x_=f'_{i}' if i else ''; box(*b); r.filepath=MO+f'tmp_{f:04d}{x_}.exr'; s.cycles.seed=int(kv.get('seed',f)); bpy.ops.render.render(write_still=True); 'prof' in kv and print('  part',i,round((b[2]-b[0])*W),'x',round((b[3]-b[1])*H),'after',round(time.time()-t,1),'s; frame set',round(t2-t1,1),'moves',round(t3-t2,1),flush=True)
    np.save(MO+f'{f:04d}.npy',np.array(bb[0] if len(bb)==1 else bb))
    for i in range(len(bb)-1,-1,-1): x_=f'_{i}' if i else ''; os.replace(MO+f'tmp_{f:04d}{x_}.exr',MO+f'{f:04d}{x_}.exr')
    print(f'FRAME {f} boxes {len(bb)} {np.round(bb[0],3).tolist()} {time.time()-t:.1f}s',flush=True)
    if os.path.exists(OUT+'yield'): print('YIELD',flush=True); os._exit(75)          # something urgent waits: this job goes on later
