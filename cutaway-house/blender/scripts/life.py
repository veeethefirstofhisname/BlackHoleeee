# ───────────────── life: drivers, effects, light, camera ─────────────────
E_=COLS['Effects']; LC=COLS['Lights']
def drv(o,path,idx,expr):
    d=(o.driver_add(path,idx) if idx is not None else o.driver_add(path)).driver; d.type='SCRIPTED'; d.expression=expr
_a=O['Blossom tree leaves'].data.attributes['Col'].data; _c=np.zeros(len(_a)*4,np.float32); _a.foreach_get('color',_c); _c=_c.reshape(-1,4); _c[:,:3]=np.clip(_c[:,:3],0,1)**np.array([.5,.66,.68]); _a.foreach_set('color',_c.ravel())
def swing(n,deg,per,ph,twist=0,tper=7.):
    o=O[n]; a=math.radians(deg); drv(o,'rotation_euler',0,f'{a:.5f}*(sin(frame*{math.tau/per/FPS:.5f}+{ph:.2f})+.35*sin(frame*{math.tau/per/FPS*1.83:.5f}))'); drv(o,'rotation_euler',1,f'{a*.7:.5f}*cos(frame*{math.tau/per/FPS*.93:.5f}+{ph*1.7:.2f})')
    if twist: drv(o,'rotation_euler',2,f'{math.radians(twist):.5f}*sin(frame*{math.tau/tper/FPS:.5f}+{ph:.2f})')
for a in (('LanternA',2.6,3.4,0.,6),('LanternB',3.2,3.,1.7,6),('LanternC',2.8,2.6,3.1,6),('BenchPendant',1.6,2.7,.6),('KitchenPendant',1.8,2.4,2.2),('BalconyLantern1',7,1.7,0),('BalconyLantern2',7,1.6,1.2),('BalconyLantern3',7,1.8,2.3),('Pod',1.9,4.2,.4,11,8.),('Glider',2.2,4.,.3,38,14.),('GlobeA',1.5,3.6,1.,0),('GlobeB',1.8,3.1,2.4,0)): swing(*a)
drv(O['World globe'],'rotation_euler',2,'frame*.012')
c=O['Cat']; drv(c,'scale',2,'1+.035*sin(frame*.115)'); drv(c,'scale',1,'1+.022*sin(frame*.115)')
for i in range(3):
    o=O[f'Train car {i+1}']; a0=1.1+i*.24; w=.022; drv(o,'location',0,f'3.1+.95*cos({a0}+frame*{w})'); drv(o,'location',1,f'-(3.7+.5*sin({a0}+frame*{w}))'); drv(o,'rotation_euler',2,f'-(atan2(.5*cos({a0}+frame*{w}),-.95*sin({a0}+frame*{w}))-{math.atan2(.5*math.cos(a0),-.95*math.sin(a0))})')
# warm lights for every lamp; the hanging ones swing with their fittings
LCOL=[tuple(.62*q+.38*w for q,w in zip(l['color'],(1,.66,.4))) for l in LAMPS]; LP=[]
def plight(name,p,i,share=1.,r=.09,parent=None,off=(0,0,0)):
    d=bpy.data.lights.new(name,'POINT'); d.color=LCOL[i]; d.shadow_soft_size=r; o=bpy.data.objects.new(name,d); LC.objects.link(o); W=4*math.pi*LAMPS[i]['power']*share; LP.append((d,W,i))
    if parent: o.parent=O[parent]; o.location=Vector(ax(p))-O[parent].location
    else: o.location=ax(p); o.parent=EMP[off[0]] if off!=(0,0,0) else None
    return o
plight('Lantern A light',(-1.9,4.75,1.6),0,.5,.35,'LanternA'); plight('Lantern B light',(-.6,4.55,-.25),0,.3,.25,'LanternB'); plight('Lantern C light',(-3.1,5,-.25),0,.25,.2,'LanternC')
plight('Gallery light',LAMPS[1]['pos'],1,1,.12); FIREL=plight('Campfire light',(.7,1.05,.7),2,1.35,.22); plight('Bedside light',LAMPS[3]['pos'],3,.9,.12); plight('Bookshelf light',LAMPS[4]['pos'],4,1,.2)
plight('Bench light',(3.1,9.12,-1.7),5,1,.1,'BenchPendant'); plight('Kitchen light',(5.9,9.42,-2.7),6,1,.09,'KitchenPendant')
for k,x in enumerate((-3.2,-.6,1.9,3.7)): plight(f'Bulb string light {k+1}',(x,13.75,[2.0,.55,-1.2,-3.3][k]),7,.3,.12)
plight('Corner tube light',LAMPS[8]['pos'],8,.6,.3); plight('Reading light',LAMPS[9]['pos'],9,1,.14); plight('Globe A light',(-1.9,18.5,2.6),10,.6,.25,'GlobeA'); plight('Globe B light',(-2.9,18.77,1.7),10,.35,.17,'GlobeB'); plight('Desk light',LAMPS[11]['pos'],11,1,.05); plight('Arc light',LAMPS[12]['pos'],12,1,.09)
for k,x in enumerate((-4.2,-3.3,-2.5)): plight(f'Balcony light {k+1}',(x,8.15,7.35),13,.33,.09,f'BalconyLantern{k+1}')
for m in GLOW: # lampshades glow but let their own light through
    t=m.node_tree; e=t.nodes['Emission']; o=t.nodes['Material Output']; lp=t.nodes.new('ShaderNodeLightPath'); lw=t.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; k=X(t,lw.outputs['Facing']); st=(1.-k**2.*.55)*e.inputs[1].default_value; st.put(e.inputs[1],st); tr=t.nodes.new('ShaderNodeBsdfTransparent'); mx=t.nodes.new('ShaderNodeMixShader'); t.links.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]); t.links.new(e.outputs[0],mx.inputs[1]); t.links.new(tr.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],o.inputs[0])
# sun and studio world: cream from the left, teal from the right; the camera sees the split backdrop
sd=bpy.data.lights.new('Softbox sun','SUN'); sd.angle=math.radians(13); sd.color=(1,.92,.8); so=bpy.data.objects.new('Softbox sun',sd); LC.objects.link(so); so.rotation_euler=Vector((.2,-1,.62)).to_track_quat('Z','Y').to_euler(); so.location=(6,-30,20)
def lin(h): h=h.lstrip('#'); return [((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)>10 else int(h[i:i+2],16)/255/12.92 for i in (0,2,4)]
def unN(h): # colour that Khronos PBR Neutral turns back into h
    c=lin(h); p=max(c); q=p+.04 if p<=.76 else (.0576/(1-p)+.52)+.04; return [x*(q-.04)/p+.04 for x in c]
W=bpy.data.worlds.new('Studio'); S.world=W; W.use_nodes=True; t=W.node_tree; t.nodes.clear(); h=X(t,None)
nv=t.nodes.new('ShaderNodeValue'); nv.name=nv.label='Night'; nv.outputs[0].default_value=0; NIGHT=X(t,nv.outputs[0]); sv=t.nodes.new('ShaderNodeValue'); sv.name=sv.label='Split'; sv.outputs[0].default_value=.5; SPLIT=X(t,sv.outputs[0]); tc=t.nodes.new('ShaderNodeTexCoord'); wx,wy,_=X(t,tc.outputs['Window'],True).xyz()
def mixc(f,a,b): T_=next(q.t for q in (f,a,b) if isinstance(q,X)); n=T_.nodes.new('ShaderNodeMix'); n.data_type='RGBA'; h=X(T_,None); h.put(n.inputs[0],f); [h.put(n.inputs[k],q if isinstance(q,X) else (*q,1)) for k,q in ((6,a),(7,b))]; return X(T_,n.outputs[2],True)
def backdrop(wx,wy,N,SP):
    def side(a,b,c): return mixc(maprange(wy,.0,.36),unN(c),mixc(maprange(wy,.3,1.),unN(b),unN(a)))
    sp=maprange(wx-SP,-.0005,.0005,smooth=False); return mixc(N,mixc(sp,side('#f0e7dd','#e6dbd1','#d6cbc5'),side('#a6e8de','#8ddfd5','#74c3bc')),mixc(sp,side('#2a2d3e','#33323f','#1f212c'),side('#0f3e4b','#14505b','#0c2f3a')))
bk=backdrop(wx,wy,NIGHT,SPLIT)
g=X(t,tc.outputs['Generated'],True); x,y,z=g.xyz(); r=x*.7071+y*.7071; fr=x*.7071-y*.7071; k=(.5+fr.m('MAXIMUM',0.)*1.15+z.m('MAXIMUM',0.)*.95)*.84; amb=mixc(maprange(r,-.55,.55),(1.02,.95,.87),(.74,.97,.94)); amb=amb*k; nk=NIGHT*-.90+1.; amb=mixc(NIGHT,amb,mixc(.5,amb,(.3,.45,.9)))*nk
b1=t.nodes.new('ShaderNodeBackground'); b2=t.nodes.new('ShaderNodeBackground'); h.put(b1.inputs[0],amb); h.put(b2.inputs[0],bk); lp=t.nodes.new('ShaderNodeLightPath'); mx=t.nodes.new('ShaderNodeMixShader'); wo=t.nodes.new('ShaderNodeOutputWorld'); t.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]); t.links.new(b1.outputs[0],mx.inputs[1]); t.links.new(b2.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],wo.inputs[0])
# floor: its colour is the backdrop divided by the light an unshadowed floor receives, so it vanishes into the backdrop except where shadows fall
SUN_E,SUN_C=2.3,np.array([1,.92,.8]); SUN_Z=Vector((.2,-1,.62)).normalized().z
def floor_light(N):
    q=np.random.default_rng(1).normal(size=(400000,3)); q/=np.linalg.norm(q,axis=1,keepdims=True); q[:,2]=abs(q[:,2]); X_,Y_,Z_=q.T; ss=lambda v:(lambda k:k*k*(3-2*k))(np.clip(v,0,1)); rr=(X_+Y_)*.7071; ff=(X_-Y_)*.7071; k=((.5+np.maximum(ff,0)*1.15+Z_*.95)*.84)[:,None]; m=ss((rr+.55)/1.1)[:,None]
    am=(np.array([1.02,.95,.87])*(1-m)+np.array([.74,.97,.94])*m)*k; nt=am*.5+np.array([.3,.45,.9])*.5; am=(am*(1-N)+nt*N)*(1-.9*N); return (am*Z_[:,None]*2).mean(0)+SUN_E*(1-.95*N)*SUN_C*SUN_Z/math.pi
e0,e5,e1=floor_light(0),floor_light(.5),floor_light(1); q2=2*e0-4*e5+2*e1; q1=e1-e0-q2; print('FLOOR',e0,e1)
bpy.ops.mesh.primitive_circle_add(vertices=128,radius=64,fill_type='NGON',location=(0,0,-.012)); fl=bpy.context.object; fl.name='Studio floor'; fm,ft=mat('Floor')
def link(name,path):
    n=ft.nodes.new('ShaderNodeValue'); n.label=name; d=n.outputs[0].driver_add('default_value').driver; d.type='SCRIPTED'; v=d.variables.new(); v.name='v'; v.targets[0].id_type='WORLD'; v.targets[0].id=W; v.targets[0].data_path=f'node_tree.nodes["{path}"].outputs[0].default_value'; d.expression='v'; return X(ft,n.outputs[0])
fN,fS=link('Night','Night'),link('Split','Split'); ftc=ft.nodes.new('ShaderNodeTexCoord'); fx_,fy_,_=X(ft,ftc.outputs['Window'],True).xyz(); fb=backdrop(fx_,fy_,fN,fS); fbx,fby,fbz=fb.xyz(); E3=[fN*fN*float(q2[i])+fN*float(q1[i])+float(e0[i]) for i in range(3)]; alb=vec(ft,*(c/e for c,e in zip((fbx,fby,fbz),E3)))
fd=ft.nodes.new('ShaderNodeBsdfDiffuse'); alb.put(fd.inputs[0],alb); fe=ft.nodes.new('ShaderNodeEmission'); fb.put(fe.inputs[0],fb); fr_=maprange(X(ft,ftc.outputs['Object'],True).vm('LENGTH',out=1),17.,52.); f1=ft.nodes.new('ShaderNodeMixShader'); fr_.put(f1.inputs[0],fr_); ft.links.new(fd.outputs[0],f1.inputs[1]); ft.links.new(fe.outputs[0],f1.inputs[2])
fp=ft.nodes.new('ShaderNodeBsdfDiffuse'); fp.inputs[0].default_value=(.62,.66,.64,1); flp=ft.nodes.new('ShaderNodeLightPath'); f2=ft.nodes.new('ShaderNodeMixShader'); ft.links.new(flp.outputs['Is Camera Ray'],f2.inputs[0]); ft.links.new(fp.outputs[0],f2.inputs[1]); ft.links.new(f1.outputs[0],f2.inputs[2]); ft.links.new(f2.outputs[0],ft.nodes.new('ShaderNodeOutputMaterial').inputs[0]); fm.cycles.emission_sampling='NONE'
fl.data.materials.append(fm); [q.objects.unlink(fl) for q in list(fl.users_collection)]; COLS['Outside'].objects.link(fl)

# ── campfire flames: cards with procedural fire
def cards(name,L,m): # (x,y,z base web, w, h, phase)
    V=[];Fc=[];Uv=[];Ph=[]; d=Vector((.7071,.7071,0))
    for x,y,z,w,hh,ph in L:
        p=Vector(ax((x,y,z))); b=len(V); V+=[p-d*w,p+d*w,p+d*w+Vector((0,0,hh)),p-d*w+Vector((0,0,hh))]; Fc.append((b,b+1,b+2,b+3)); Uv+=[(0,0),(1,0),(1,1),(0,1)]; Ph+=[ph]*4
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V],[],Fc); u=me.uv_layers.new(name='UV'); u.data.foreach_set('uv',[c for q in Uv for c in q]); a=me.attributes.new('ph','FLOAT','POINT'); a.data.foreach_set('value',Ph); me.materials.append(m); o=bpy.data.objects.new(name,me); E_.objects.link(o); o.visible_shadow=False; o.visible_diffuse=False; return o
def timev(t,k): n=t.nodes.new('ShaderNodeValue'); n.label='Seconds'; d=n.outputs[0].driver_add('default_value').driver; d.type='SCRIPTED'; d.expression=f'frame/{FPS}*{k}'; return X(t,n.outputs[0])
fm,t=mat('Flame'); u=uvn(t); x,y,_=u.xyz(); ph=attr(t,'ph','Fac',False); T=timev(t,1.); px=x*2-1; n1=noise(t,vec(t,ph,y*1.7-T*1.5,0),1.3,2); px=px+(n1-.5)*1.5*y; n2=noise(t,vec(t,px*1.7+ph,y*2.1-T*2.4,T*.3),1.9,3,.5); wd=((1-y)**.75)*.62*maprange(y,-.03,.12); f=maprange(px.m('ABSOLUTE')+(n2-.5)*1.05*(y+.22),wd*.95+.1,wd*.1,0,1)*maprange(y+(n2-.5)*.6,1.,.5)
def ramp(t,fac,st): n=t.nodes.new('ShaderNodeValToRGB'); fac.put(n.inputs[0],fac); e=n.color_ramp.elements; e[0].position,e[0].color=st[0][0],(*st[0][1],1); e[1].position,e[1].color=st[-1][0],(*st[-1][1],1); [setattr(e.new(p),'color',(*c,1)) for p,c in st[1:-1]]; return X(t,n.outputs[0],True)
col=ramp(t,f,[(0,(0,0,0)),(.18,(.30,.02,.001)),(.5,(.9,.13,.008)),(.85,(1,.36,.03)),(1,(1,.6,.12))]); em=t.nodes.new('ShaderNodeEmission'); col.put(em.inputs[0],col); em.inputs[1].default_value=1.15; tr=t.nodes.new('ShaderNodeBsdfTransparent'); ad=t.nodes.new('ShaderNodeAddShader'); t.links.new(em.outputs[0],ad.inputs[0]); t.links.new(tr.outputs[0],ad.inputs[1]); t.links.new(ad.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0]); fm.cycles.emission_sampling='NONE'
FLA=cards('Flames',[(.7,.5,.7,.5,1.75,0.),(.5,.48,.9,.36,1.15,3.1),(.95,.48,.8,.34,1.05,5.7),(.62,.5,.45,.38,1.35,8.3),(.9,.5,.5,.32,.95,11.9)],fm)
# ── steam from the kettle and mugs
sm,t=mat('Steam'); u=uvn(t); x,y,_=u.xyz(); ph=attr(t,'ph','Fac',False); T=timev(t,1.); n=noise(t,vec(t,x*1.6+ph+(y*4-T*1.3).sin()*.12,y*1.8-T*.55,T*.12),2.4,4,.6,.8); a=maprange(n,.44,.75)*maprange((x*2-1).m('ABSOLUTE'),.95,.1)*maprange(y,0,.12)*maprange(y,1.,.35)*.5; d=t.nodes.new('ShaderNodeEmission'); d.inputs[0].default_value=(.95,.93,.9,1); d.inputs[1].default_value=.75; tr=t.nodes.new('ShaderNodeBsdfTransparent'); mx=t.nodes.new('ShaderNodeMixShader'); a.put(mx.inputs[0],a); t.links.new(tr.outputs[0],mx.inputs[1]); t.links.new(d.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0]); sm.cycles.emission_sampling='NONE'
cards('Steam',[(3.95,7.98,-4.05,.22,1.0,0.),(-1.6,12.55,-1.25,.09,.5,4.),(-1.4,12.55,-1.75,.09,.45,9.),(-3.3,7.75,-3.9,.08,.4,14.)],sm)
# ── falling petals and fire sparks: tiny cards moved by geometry nodes
def drift(name,n,pos,size,m,build):
    V=[];Fc=[];C=[];R=[]
    for i in range(n):
        p=Vector(ax(pos())); b=len(V); s=size*random.uniform(.6,1.3); V+=[(-s,-s*.6,0),(s,-s*.5,s*.2),(s*1.05,s*.6,0),(-s,s*.55,s*.2)]; V[-4:]=[tuple(Vector(q)+p) for q in V[-4:]]; Fc.append((b,b+1,b+2,b+3)); C+=[tuple(p)]*4; R+=[(i+random.random())/n]*4
    me=bpy.data.meshes.new(name); me.from_pydata(V,[],Fc); a=me.attributes.new('home','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',[q for c in C for q in c]); a=me.attributes.new('rnd','FLOAT','POINT'); a.data.foreach_set('value',R); cl=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); cs=[lin(random.choice(['#efb8ab','#f9ddd1','#da9389','#f3c8bb'])) for _ in range(n)]; cl.data.foreach_set('color',[q for c in cs for _ in range(4) for q in (*c,1)]); me.materials.append(m); o=bpy.data.objects.new(name,me); E_.objects.link(o)
    g,gi,go=gn(name); T=X(g,g.nodes.new('GeometryNodeInputSceneTime').outputs['Seconds']); P=X(g,g.nodes.new('GeometryNodeInputPosition').outputs[0],True); H=named(g,'home','FLOAT_VECTOR'); r=named(g,'rnd'); new=build(g,T,P-H,H,r); sp=g.nodes.new('GeometryNodeSetPosition'); g.links.new(gi.outputs[0],sp.inputs[0]); new.put(sp.inputs['Position'],new); g.links.new(sp.outputs[0],go.inputs[0]); o.modifiers.new(name,'NODES').node_group=g; return o
def rot(g,v,ax_,a): n=g.nodes.new('ShaderNodeVectorRotate'); n.rotation_type=ax_; v.put(n.inputs['Vector'],v); v.put(n.inputs['Angle'],a); return X(g,n.outputs[0],True)
def petal(g,T,v,H,r):
    q=(T/9.5+r).fr(); s=maprange(q,0,.05)*maprange(q,1.,.96); v=rot(g,rot(g,v*s,'X_AXIS',T*2.3+r*50),'Z_AXIS',T*1.4+r*90); _,_,hz=H.xyz(); a=T*1.5+r*60; return H+v+vec(g,q*4.2+a.sin()*.5*q,q*2.2+(a*.8).cos()*.45*q,(hz-.02)*-1*(q**1.15))
drift('Falling petals',95,lambda:(-5.1+random.gauss(0,1.25),random.uniform(9.7,12.4),7.4+random.gauss(0,1.1)),.075,MATS['leaf'],petal)
sk,t=mat('Spark'); e=t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(1,.33,.06,1); e.inputs[1].default_value=14; t.links.new(e.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0]); sk.cycles.emission_sampling='NONE'
def spark(g,T,v,H,r): q=(T*(.26+r*.22)+r*17).fr(); a=T*3+r*70; return H+v*maprange(q,1.,.3)*maprange(q,0,.1)+vec(g,a.sin()*.28*q+q*.25,(a*1.3).cos()*.26*q,q*2.7)
SPK=drift('Fire sparks',34,lambda:(.7+random.uniform(-.25,.25),.85,.7+random.uniform(-.25,.25)),.016,sk,spark); SPK.visible_shadow=False

# ── bird: flies a path, wings flap
BE=bpy.data.objects.new('Bird',None); COLS['Outside'].objects.link(BE); BE.scale=(.95,)*3
for n in ('Bird body','Bird wing L','Bird wing R'): O[n].parent=BE
flap='.30+.62*sin(frame*1.02)'; drv(O['Bird wing L'],'rotation_euler',0,flap); drv(O['Bird wing R'],'rotation_euler',0,'-('+flap+')'); drv(O['Bird body'],'location',2,'-.05*sin(frame*1.02-.5)')
def cr(P,u): # Catmull-Rom
    n=len(P)-1; i=min(int(u*n),n-1); f=u*n-i; p=[Vector(P[max(0,min(n,j))]) for j in (i-1,i,i+1,i+2)]; return .5*((2*p[1])+(p[2]-p[0])*f+(2*p[0]-5*p[1]+4*p[2]-p[3])*f*f+(3*p[1]-p[0]-3*p[2]+p[3])*f**3)
def fly(P,f0,f1):
    P=[ax(p) for p in P]
    for f in range(f0,f1+1):
        u=(f-f0)/(f1-f0); p=cr(P,u); d=(cr(P,min(1,u+.01))-cr(P,max(0,u-.01))).normalized(); BE.location=p; e=Vector((0,-math.asin(max(-1,min(1,d.z)))*.8,math.atan2(d.y,d.x))); 
        if f>f0: # keep the heading continuous
            while e.z-last>math.pi: e.z-=math.tau
            while e.z-last<-math.pi: e.z+=math.tau
            e.x=max(-.6,min(.6,(e.z-last)*-7))
        last=e.z; BE.rotation_euler=e; BE.keyframe_insert('location',frame=f); BE.keyframe_insert('rotation_euler',frame=f)

# ───────────────── shots ─────────────────
from bpy_extras.object_utils import world_to_camera_view as w2c
S.render.resolution_x,S.render.resolution_y=1920,1080
SH=[('Whole house',1,88),('Blossom',89,138),('Lounge',139,192),('Campfire',193,242),('After dark',243,314)]; CAM={}
def cam(n):
    d=bpy.data.cameras.new(n); d.sensor_fit='VERTICAL'; d.angle_y=math.radians(37); d.clip_end=600; d.clip_start=.1; o=bpy.data.objects.new('Cam '+n,d); COLS['Cameras'].objects.link(o); o.rotation_mode='QUATERNION'; CAM[n]=o; return o
def orbit(az,dist,y,ty=11.35): a=math.pi/4+az; return (math.sin(a)*dist,y,math.cos(a)*dist),(0,ty,0)
es=lambda u:u*u*(3-2*u); L3=lambda a,b,u:tuple(p+(q-p)*u for p,q in zip(a,b))
PATH={'Whole house':lambda u:orbit(-.2+.34*(u*.6+es(u)*.4),43.5-2.5*u,7.2+1.*u),
 'Blossom':lambda u:(L3((1.2,8.4,18.2),(2.4,9.6,17.0),u),L3((-4.3,9.2,6.6),(-4.4,9.7,6.6),u)),
 'Lounge':lambda u:(L3((5.9,14.,8.3),(7.1,14.3,7.0),u),L3((.6,12.6,-.7),(1.0,12.6,-.9),u)),
 'Campfire':lambda u:(L3((6.4,3.2,9.2),(4.9,3.5,9.4),u),L3((.35,2.35,-.6),(.1,2.45,-.6),u)),
 'After dark':lambda u:orbit(.18-.3*es(u),42+1.5*u,7.6)}
FST={'Blossom':.45,'Lounge':.55,'Campfire':.6}; sp_=W.node_tree.nodes['Split'].outputs[0]
for n,a,b in SH:
    o=cam(n)
    for f in range(a,b+1):
        p,tg=PATH[n]((f-a)/(b-a)); p,tg=Vector(ax(p)),Vector(ax(tg)); o.location=p; o.rotation_quaternion=(tg-p).to_track_quat('-Z','Y'); o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
        S.camera=o; bpy.context.view_layer.update(); sp_.default_value=w2c(S,o,Vector((0,0,p.z))).x; sp_.keyframe_insert('default_value',frame=f)
    if n in FST: o.data.dof.use_dof=True; o.data.dof.focus_distance=(tg-p).length*(.93 if n=='Campfire' else 1); o.data.dof.aperture_fstop=FST[n]
    m=S.timeline_markers.new(n,frame=a); m.camera=o
S.camera=CAM['Whole house']; S.frame_start,S.frame_end=1,SH[-1][2]
fly([(16,12.5,-3),(12,14,4),(5,15.8,11),(-5,14.5,13.5),(-13,15.5,8),(-15,18,-3),(-6,21.5,-12),(6,20,-13)],1,88); fly([(-9,16,16),(-3,12.6,12.4),(4,12.8,7),(12,16,2)],92,138); fly([(14,17,-8),(11,14.5,2),(3,12.5,12),(-7,13.6,12),(-14,17,4),(-13,20,-8)],243,314)
# day to night, lamp levels, flickering fire
def key(o,path,v,f,ip='LINEAR'):
    setattr(o,path,v); o.keyframe_insert(path,frame=f)
ns=W.node_tree.nodes['Night'].outputs[0]
for f in (1,242,248,253,258,263,268,273,278,282,314): key(ns,'default_value',es(max(0,min(1,(f-248)/34))),f)
lamp_k=lambda n:.46+.6*n; fr=random.Random(3)
for f in range(1,315):
    n=es(max(0,min(1,(f-248)/34))) 
    if f in (1,242,248,253,258,263,268,273,278,282,314):
        key(sd,'energy',2.3*(1-.95*n),f)
        for d,wv,i in LP:
            if i!=2: key(d,'energy',wv*lamp_k(n),f)
    fl_=1+.16*math.sin(f*.9)+.11*math.sin(f*2.17+1)+.1*(fr.random()-.5); FIREL.data.energy=LAMPS[2]['power']*4*math.pi*1.35*(.75+.6*n)*fl_; FIREL.data.keyframe_insert('energy',frame=f)
    if f%2: FIREL.location=Vector(ax((.7+.04*math.sin(f*1.3),1.05+.05*math.sin(f*.83),.7))); FIREL.keyframe_insert('location',frame=f)

# ───────────────── render settings ─────────────────
R=S.render; R.engine='CYCLES'; cy=S.cycles; cy.device='CPU'; cy.samples=96; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.05; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.max_bounces=5; cy.diffuse_bounces=3; cy.glossy_bounces=2; cy.transmission_bounces=2; cy.transparent_max_bounces=12; cy.sample_clamp_indirect=3; cy.sample_clamp_direct=20; cy.caustics_reflective=cy.caustics_refractive=False; cy.blur_glossy=1.
R.use_persistent_data=True; R.film_transparent=False; S.view_settings.view_transform='Khronos PBR Neutral'; S.view_settings.look='None'; R.image_settings.file_format='PNG'; R.filepath='//render/'
S.frame_set(1)

S.frame_set(170); _c=S.camera; _fr=[_c.matrix_world@v for v in _c.data.view_frame(scene=S)]; _u,_v=.395,1-.80  # nap spot: the teal pouf
_tr,_br,_bl,_tl=_fr; _p=_bl+(_br-_bl)*_u+(_tl-_bl)*_v; _o=_c.matrix_world.translation
_h=S.ray_cast(bpy.context.view_layer.depsgraph,_o,(_p-_o).normalized()); print('NAP',_h[1],_h[4].name if _h[4] else None)
c.location=_h[1]+Vector((0,0,-.03)); c.rotation_euler=(0,0,.5); c.delta_scale=(1.15,)*3
S.frame_set(1)
print('CAT',O['Cat'].location,'NP',[tuple(round(v,2) for v in O[k].location) for k in ('Pod','Glider','World globe')])
