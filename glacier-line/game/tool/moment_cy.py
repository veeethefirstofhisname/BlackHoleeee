"""puts one moment of the game (written down by core/test/moment.cpp) into a picture of shot.py: vehicles and moving things where the rules want them, every person with the bones of that moment and with
the very files that Unreal gets (people/<who>.fbx and its pictures), the lamps that burn, the sun of that hour. Not run by itself: shot.py runs it when its job says so:
  "extra": ".../tool/moment_cy.py", "moment": "FILE.json"       further words of the job: "me":1 draws oneself as well (without the head, for the own eyes), "me":2 with the head, for a camera that stands beside, "things":metres (400), "only":[names of people], "noon":1 keeps the light of the job, "panes":0 to 1 how much of the reflection in the panes of a car the camera itself sees (0)
A job for a moment:  python3 moment_cy.py FILE.json JOB.json OUT.exr [word=value ...]        (value as json; eye=[x,y,z] yaw= pitch= for a camera beside the player)"""
import sys,os,json,math
if __name__=='__main__' and 'bpy' not in sys.modules and len(sys.argv)>3 and sys.argv[1].endswith('.json'):
    m=json.load(open(sys.argv[1])); J=dict(out=sys.argv[3],eye=m['eye'],yaw=m['yaw'],pitch=m['pitch'],fov=m['fov'],W=1280,H=720,spp=48,bounces=(5,2,3,6,96),moment=os.path.abspath(sys.argv[1]),extra=os.path.abspath(__file__))
    d=240+m['day']; de=math.radians(23.44)*math.sin(2*math.pi*(d-81)/365.25); la=math.radians(46.7); h=math.radians(15*(m['clock']-13.483)); el=math.asin(math.sin(la)*math.sin(de)+math.cos(la)*math.cos(de)*math.cos(h)); az=math.atan2(-math.cos(de)*math.sin(h),math.sin(de)*math.cos(la)-math.cos(de)*math.sin(la)*math.cos(h)); J['sun']=[round(math.degrees(az)%360,2),round(math.degrees(el),2)]; J['dark']=int(math.degrees(el)<3)
    so=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(max((x-a)/(b-a),0),1)); J['dark']=int(so(5.2,7.,m['clock'])*so(20.9,19.4,m['clock'])<.35 or m['storm']>.6)          # when street lamps burn, as in gl_weather.h
    for w in sys.argv[4:]:
        k,x=w.split('=',1)
        try: J[k]=json.loads('0'+x if x[:1]=='.' else x)          # .6 is no number for json
        except ValueError: J[k]=x
    json.dump(J,open(sys.argv[2],'w'),indent=0); print('job',sys.argv[2],'sun',J['sun'],'eye',[round(q,2) for q in J['eye']],'yaw %.1f pitch %.1f fov %.0f'%(J['yaw'],J['pitch'],J['fov'])); sys.exit()
import numpy as np,bpy
from mathutils import Matrix
import fg_fbx
PEO=T+'people/'; FIG={}
def figure(who):
    """the skeletal mesh as Unreal reads it: points, corners, weights, slots"""
    if who in FIG: return FIG[who]
    R=fg_fbx.load(PEO+who+'.fbx'); O=R['Objects']; ids={n.p[0]:n for n in O.kids}; nm=lambda n:n.p[1].split('\0')[0]; up={}; [up.setdefault(c.p[1],[]).append(c.p[2]) for c in R['Connections'].kids]; tr=lambda n:np.array([r.p[4:7] for r in n['Properties70'].kids if r.p[0]=='Lcl Translation'][0],float)
    def place(i): q=[u for u in up.get(i,[]) if u in ids and ids[u].name=='Model']; return tr(ids[i])+(place(q[0]) if q else 0)
    B={nm(n):place(i)/fg_fbx.AXES for i,n in ids.items() if n.name=='Model' and n.p[2]=='LimbNode'}; g=[n for n in O.kids if n.name=='Geometry'][0]; V=g['Vertices'].p[0].reshape(-1,3)/fg_fbx.AXES; F=g['PolygonVertexIndex'].p[0].reshape(-1,3).copy(); F[:,2]=~F[:,2]
    N=g['LayerElementNormal']['Normals'].p[0].reshape(-1,3)/np.sign(fg_fbx.AXES); u=g['LayerElementUV']; UV=u['UV'].p[0].reshape(-1,2)[u['UVIndex'].p[0]]; m=g['LayerElementMaterial']['Materials'].p[0]; slots=[nm(ids[c.p[1]]) for c in R['Connections'].kids if c.p[1] in ids and ids[c.p[1]].name=='Material']
    names=sorted(B); I=[]; W=[]; K=[]
    for n in O.kids:
        if n.name=='Deformer' and n.p[2]=='Cluster' and n.find('Indexes'): i=np.asarray(n['Indexes'].p[0]); K.append(i); I.append(np.full(len(i),names.index(nm(n)))); W.append(np.asarray(n['Weights'].p[0],float))
    FIG[who]=dict(V=V,F=F,N=N,UV=UV,m=np.asarray(m),slots=slots,names=names,rest=np.array([B[n] for n in names]),K=np.concatenate(K),I=np.concatenate(I),W=np.concatenate(W)); return FIG[who]
def below(n,top='neck_02'):
    import fg_rig
    while n and n!=top: n=fg_rig.PARENT.get(n)
    return n==top
def bent(G,bones,names,own=False):
    """points and corner normals that follow the bones: the same sum that the graphics card makes in the game"""
    A=np.array([bones[names.index(n)] for n in G['names']],float); at,R=A[:,:3],A[:,3:].reshape(-1,3,3); t=at-np.einsum('bij,bj->bi',R,G['rest'])
    if own: q=np.array([below(n) for n in G['names']]); c=at[G['names'].index('neck_02')]; t[q]=c+.001*(t[q]-c); R=R.copy(); R[q]*=.001          # one's own head shrinks to a point at the neck, as in the game: the camera is where the eyes are
    K,I,W=G['K'],G['I'],G['W']; n=len(G['V']); v=np.zeros((n,3)); M=np.zeros((n,3,3)); s=np.zeros(n)
    np.add.at(v,K,W[:,None]*(np.einsum('kij,kj->ki',R[I],G['V'][K])+t[I])); np.add.at(M,K,W[:,None,None]*R[I]); np.add.at(s,K,W); v/=np.maximum(s,1e-9)[:,None]; c=G['F'].ravel(); q=np.einsum('kij,kj->ki',M[c],G['N']); return v,q/np.maximum(np.linalg.norm(q,axis=1,keepdims=True),1e-9)
PM={}
def holes(f): return f.endswith('png') and open(f,'rb').read(26)[25] in(4,6)          # has the picture a fourth channel
def person_material(who,slot):
    """the pictures of the figure on a plain honest surface: colour (alpha: holes), normal (green down), occlusion roughness metal"""
    if (who,slot) in PM: return PM[who,slot]
    pic=lambda k:next((PEO+f'{who}_{slot}_{k}.{e}' for e in('png','jpg','jpeg') if os.path.exists(PEO+f'{who}_{slot}_{k}.{e}')),None); m=bpy.data.materials.new(f'{who}_{slot}'); m.use_nodes=True; t=m.node_tree; N=t.nodes; L=t.links.new; N.clear(); out=N.new('ShaderNodeOutputMaterial'); P=N.new('ShaderNodeBsdfPrincipled'); kind='cloth' if slot.startswith('cloth') else slot
    def image(k,data):
        f=pic(k)
        if not f: return None
        q=N.new('ShaderNodeTexImage'); q.image=bpy.data.images.load(f,check_existing=True); q.image.colorspace_settings.name='Non-Color' if data else 'sRGB'; q.interpolation='Cubic' if kind in('skin','eyes') else 'Linear'
        if not data and holes(f): q.image.alpha_mode='CHANNEL_PACKED'          # not image.depth: asking for it loads the whole picture, 150 MB for every person
        return q
    def put(k,v):
        if k in P.inputs: P.inputs[k].default_value=v
    c=image('colour',False); r=image('orm',True); n=image('normal',True); hole=c is not None and kind in('hair','brows','lashes','glasses')
    if c: L(c.outputs['Color'],P.inputs['Base Color'])
    if r:
        s=N.new('ShaderNodeSeparateColor'); L(r.outputs['Color'],s.inputs[0]); rough=N.new('ShaderNodeMath'); rough.operation='MULTIPLY'; rough.inputs[1].default_value=.7 if kind=='mouth' else 1.; L(s.outputs[1],rough.inputs[0]); L(rough.outputs[0],P.inputs['Roughness'])
        if kind in('things','cloth','glasses'): L(s.outputs[2],P.inputs['Metallic'])          # buttons, buckles, rivets
    if n: s=N.new('ShaderNodeSeparateColor'); j=N.new('ShaderNodeCombineColor'); i=N.new('ShaderNodeInvert'); L(n.outputs['Color'],s.inputs[0]); L(s.outputs[0],j.inputs[0]); L(s.outputs[1],i.inputs['Color']); q=N.new('ShaderNodeSeparateColor'); L(i.outputs[0],q.inputs[0]); L(q.outputs[0],j.inputs[1]); L(s.outputs[2],j.inputs[2]); b=N.new('ShaderNodeNormalMap'); b.inputs['Strength'].default_value=.5 if kind=='eyes' else 1.; L(j.outputs[0],b.inputs['Color']); L(b.outputs[0],P.inputs['Normal'])
    put('Specular IOR Level',dict(skin=.38,eyes=.5,hair=.4,brows=.3,lashes=.25,cloth=.4,mouth=.5).get(kind,.5))
    if kind in('skin','mouth'): put('Subsurface Weight',.6 if kind=='skin' else .3); put('Subsurface Radius',(1.,.36,.19)); put('Subsurface Scale',.0024)          # as in gp_skin.py: red light goes 2.4 mm through real skin (2.7 in the profile of Unreal); with 4.5 noses and ears glowed
   
    if kind=='eyes': put('Coat Weight',1.); put('Coat Roughness',.03); put('Coat IOR',1.376); put('Subsurface Weight',.25); put('Subsurface Radius',(1.,.55,.42)); put('Subsurface Scale',.002)
    if kind=='cloth': put('Sheen Weight',.25); put('Sheen Roughness',.5)
    sh=P.outputs[0]
    if kind in('hair','brows','lashes') and c: q=N.new('ShaderNodeBsdfTranslucent'); L(c.outputs['Color'],q.inputs[0]); x=N.new('ShaderNodeMixShader'); x.inputs[0].default_value=.25; L(sh,x.inputs[1]); L(q.outputs[0],x.inputs[2]); sh=x.outputs[0]
    if hole: q=N.new('ShaderNodeBsdfTransparent'); x=N.new('ShaderNodeMixShader'); L(c.outputs['Alpha'],x.inputs[0]); L(q.outputs[0],x.inputs[1]); L(sh,x.inputs[2]); sh=x.outputs[0]
    L(sh,out.inputs[0]); PM[who,slot]=m; return m
def lighter(G,v,n,e):
    """a person who stands further away with fewer triangles: no point moves more than e metres (a third of a pixel), folds, light and pictures stay. -> points, normals, uv, triangles, slot numbers"""
    F=G['F'].astype(np.int64).ravel(); q=np.round(G['UV']*16384).astype(np.int64)&32767; key=(F<<30)|(q[:,0]<<15)|q[:,1]; _,at,inv=np.unique(key,return_index=True,return_inverse=True); inv=inv.reshape(-1,3).astype(np.uint32)
    N=np.zeros((len(at),3)); np.add.at(N,inv.ravel(),n); N/=np.maximum(np.linalg.norm(N,axis=1),1e-9)[:,None]; V=v[F[at]].astype(np.float32); U=G['UV'][at]; o=[]; S=[]; L=np.c_[N,U].astype(np.float32)
    for k,s in enumerate(G['slots']):
        f=inv[G['m']==k].ravel().copy()
        if not len(f): continue
        thin_=s in('hair','brows','lashes'); a=e*(.3 if thin_ else 1.); g=np.empty(f.size,np.uint32); r=np.zeros(1,np.float32); w=np.r_[np.full(3,.8*a),np.full(2,a/.004)].astype(np.float32)
        j=mo.simplify_with_attributes(g,f,V,L,w,target_index_count=0,target_error=a,options=mo.SIMPLIFY_ERROR_ABSOLUTE|(0 if thin_ else mo.SIMPLIFY_PRUNE),result_error=r); o.append(g[:j].reshape(-1,3)); S.append(np.full(j//3,k,np.int32))
    f=np.concatenate(o); u,i=np.unique(f,return_inverse=True); return V[u],N[u],U[u],i.reshape(-1,3),np.concatenate(S)
def person(p,names,k):
    """one figure with the bones of this moment"""
    who=p['who']; G=figure(who); v,n=bent(G,p['bones'],names,bool(p['own']) and J.get('me')!=2); M=np.array(p['m'],float).reshape(3,4); v=v@M[:,:3].T; n=n@M[:,:3].T; o0=M[:,3].copy()
    if p['own'] and J.get('me')!=2 and p['act'] not in('sit','drive'):                                      # whoever stands or walks: the body hangs below the camera
        a=[names.index('eye_'+s) for s in'lr']; o0+=np.array(J['eye'],float)-(np.array(p['bones'],float)[a,:3].mean(0)@M[:,:3].T+M[:,3])
    me=bpy.data.meshes.new(f'{who}_{k}'); e=.35*min(PIX,ONE)*(np.linalg.norm(v+(o0-np.array(J['eye'],float)),axis=1).min()); all_=v          # people are never coarser than a pixel, however coarse the landscape behind them may be
    if e>.0008: v,n,U,F,m=lighter(G,v,n,e)
    else: F,m,U=G['F'],G['m'],None
    nt=len(F); TOP['people']=TOP.get('people',0)+nt
    me.vertices.add(len(v))
    me.vertices.foreach_set('co',v.astype(np.float32).ravel())
    me.loops.add(3*nt)
    me.loops.foreach_set('vertex_index',F.astype(np.int32).ravel())
    me.polygons.add(nt)
    me.polygons.foreach_set('loop_start',np.arange(0,3*nt,3,dtype=np.int32))
    [me.materials.append(person_material(who,s)) for s in G['slots']]
    me.polygons.foreach_set('material_index',m.astype(np.int32))
    me.polygons.foreach_set('use_smooth',np.ones(nt,bool))
    u=me.uv_layers.new(name='UVMap')
    u.uv.foreach_set('vector',(G['UV'] if U is None else U[F.ravel()]).astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.attributes.new('custom_normal','FLOAT_VECTOR','CORNER' if U is None else 'POINT').data.foreach_set('vector',n.astype(np.float32).ravel())          # not normals_split_custom_set: Blender 5.2 ends in it with a segmentation fault now and then
    o=bpy.data.objects.new(me.name,me)
    o.location=o0
    o.pass_index=3
    coll('people').objects.link(o); FIG.clear()          # the raw figure takes 100 to 200 MB, and most people come once
    return o,all_+o0,nt
BOATS=('boat_a','boat_b','sail_0','sail_1')
def dry(A,eye):
    """no lake inside the boats, as in the game (boats() in looks.py): where the water would stand between the planks it is not drawn. A: the models of the moment with their places"""
    m=MAT.get(('water_game','lake_game')); L=[(n,M) for n in BOATS for M in A.get(n,[]) if np.linalg.norm(M[:,3]-eye)<60 and abs(M[2,3])<1.2]
    if m is None or not L: return
    t=m.node_tree; N=t.nodes; link=t.links.new; out=next(q for q in N if q.type=='OUTPUT_MATERIAL' and q.inputs['Surface'].is_linked); from_=out.inputs['Surface'].links[0].from_socket; cut=None
    def op(k,a,b):
        q=N.new('ShaderNodeMath'); q.operation=k
        for i,x in enumerate((a,b)):
            if x is None: continue
            if hasattr(x,'links'): link(x,q.inputs[i])
            else: q.inputs[i].default_value=x
        return q.outputs[0]
    for n,M in L:
        H,v,_,_,f=glm.read(PK+n+'.glm'); v=np.asarray(v,float)+np.array(H.get('at') or [0,0,0]); w=v@M[:,:3].T+M[:,3]; q=np.asarray(f).reshape(-1,3); d=w[q][:,:,2]; hit=(d.min(1)<0)&(d.max(1)>=0); q=q[hit]; d=d[hit]; P=[]
        for a,b in zip(v[q],d): P.append([a[i]+(a[(i+1)%3]-a[i])*b[i]/(b[i]-b[(i+1)%3]) for i in range(3) if (b[i]<0)!=(b[(i+1)%3]<0)])
        if not P: continue
        P=np.array(P); P=P[np.abs(P[:,:,0]).max(1)<1.3]; a,b=P[:,0],P[:,1]; y0,y1=P[:,:,1].min(),P[:,:,1].max(); Y=np.linspace(y0,y1,33); W=np.zeros(33)
        for i,y in enumerate(Y):
            k=(np.minimum(a[:,1],b[:,1])<=y)&(np.maximum(a[:,1],b[:,1])>=y)&(np.abs(a[:,1]-b[:,1])>1e-9)
            if k.any(): u=(y-a[k,1])/(b[k,1]-a[k,1]); W[i]=max(np.abs(a[k,0]+(b[k,0]-a[k,0])*u).max()-.014,0)
        W[[0,-1]]=0; e=bpy.data.objects.new('dry_'+n,None); coll('people').objects.link(e); e.matrix_world=Matrix([*M.tolist(),[0,0,0,1]]); c=N.new('ShaderNodeTexCoord'); c.object=e; s=N.new('ShaderNodeSeparateXYZ'); link(c.outputs['Object'],s.inputs[0])
        h=N.new('ShaderNodeFloatCurve'); C=h.mapping.curves[0]; h.mapping.use_clip=False
        while len(C.points)<33: C.points.new(.5,.5)
        for i,p in enumerate(C.points): p.location=(i/32,W[i]/1.4); p.handle_type='VECTOR'
        h.mapping.update(); y=op('DIVIDE',op('SUBTRACT',s.outputs[1],float(y0)),float(y1-y0)); link(y,h.inputs['Value']); x=op('MULTIPLY',op('LESS_THAN',op('ABSOLUTE',s.outputs[0],None),op('MULTIPLY',h.outputs[0],1.4)),op('MULTIPLY',op('GREATER_THAN',y,0.),op('LESS_THAN',y,1.))); cut=x if cut is None else op('MAXIMUM',cut,x)
        print('no water in %s: %.2f m long, at most %.2f m wide where it swims'%(n,y1-y0,2*W.max()))
    if cut is None: return
    x=N.new('ShaderNodeMixShader'); link(cut,x.inputs[0]); link(from_,x.inputs[1]); link(N.new('ShaderNodeBsdfTransparent').outputs[0],x.inputs[2]); link(x.outputs[0],out.inputs['Surface'])
def moment(J):
    S=json.load(open(J['moment'])); eye=np.array(J['eye'],float); near=J.get('things',400.); A={}; lost=set()
    for d in S['things']:
        M=np.array(d['m'],float).reshape(3,4)
        q=np.linalg.norm(M[:,3]-eye)
        if q>near+30 or (d['own'] and not J.get('me') and d['model'].startswith('people/')) or not(q<30 or E.sees(M[0,3],M[1,3],12.)): continue          # what is behind the camera and far is not needed
        for n in(d['model'],d['model']+'_glass'):
            if os.path.exists(PK+n+'.glm'): A.setdefault(n,[]).append(M)
            elif n==d['model']: lost.add(n)
    for n,m in sorted(A.items()): add(n,np.array(m))
    if lost: print('no model for',sorted(lost))
    dry(A,eye); print('things of the moment',mb(),flush=True)
    k=0
    for p in S['people']:
        M=np.array(p['m'],float).reshape(3,4); far=np.linalg.norm(M[:,3]-eye)
        if far>J.get('people',120.) or (p['own'] and not J.get('me')) or (J.get('only') and p['who'] not in J['only']) or not(far<5 or E.sees(M[0,3],M[1,3],1.5)): continue
        if os.path.exists(ROOT+'lib/pp/%s.blend'%p['who']) and not os.path.exists(PEO+p['who']+'.fbx'):                      # the passengers of the film: they sit as they sat there, and look along -y
            import train as TR
            TR.inst(TR.person(p['who'],far<J.get('faces',9.)),p['who'],coll('people')).matrix_world=Matrix([*M.tolist(),[0,0,0,1]])@Matrix.Rotation(math.pi,4,'Z'); k+=1; print('passenger',p['who'],round(float(far),1),'m',mb(),flush=True); continue
        if not os.path.exists(PEO+p['who']+'.fbx'): print('no figure yet:',p['who'],round(far,1),'m'); continue
        o,v,nt=person(p,S['names'],k); k+=1; print('person %-10s %-6s %-12s %.1f m, lowest point %.3f above its place, highest %.2f, %d thousand triangles'%(p['who'],p['act'],p['doing'],far,v[:,2].min()-M[2,3],v[:,2].max()-M[2,3],nt/1000),mb(),flush=True)
    for r in S['lights']:
        if math.dist(r[:3],eye)<J.get('lamps',60.)+40: lamp_(list(r)+[0])
    if not J.get('noon'):                                                                 # the sun of the hour: weaker and warmer when it stands low
        el=J['sun'][1]; q=bpy.data.objects.get('sun'); f=float(np.clip((el+1)/14,0,1))**.6
        if q: q.data.energy*=f*(1-.92*S['storm'])*(1-.55*max(S['cloud']-.45,0)/.55); q.data.color=tuple(np.array(q.data.color)*(1.,.62+.38*f,.32+.68*f))
        g=float(np.clip((el+7)/22,.004,1))**1.3*(1-.6*S['storm'])
        for b in [b for b in bpy.context.scene.world.node_tree.nodes if b.type=='BACKGROUND']: b.inputs[1].default_value*=g
    print('moment: %d kinds of things, %d people, %d lamps, %.2f o\'clock'%(len(A),k,len(S['lights']),S['clock']),flush=True)
def panes(J,names=('glass_c','glass_v')):
    """whoever looks out through a car's window: the few rays that the pane throws back at random spoil the guide pictures of the noise filter, and all fine grain behind the glass (rock, asphalt) is smeared as if painted. For the camera's own rays the pane only tints; mirrors, other people's windows seen in them and shadows keep the whole glass"""
    k=float(J.get('panes',0)); done=[]
    for m in bpy.data.materials:
        if m.name.split('.')[0] not in names or not m.node_tree or 'camera sees' in m.node_tree.nodes: continue
        t=m.node_tree; lp=t.nodes.new('ShaderNodeLightPath'); lp.name='camera sees'; a=t.nodes.new('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; a.inputs[1].default_value=k-1.; a.inputs[2].default_value=1.; t.links.new(lp.outputs['Is Camera Ray'],a.inputs[0])
        for x in [x for x in t.nodes if x.type=='MIX_SHADER']:
            b=t.nodes.new('ShaderNodeMath'); b.operation='MULTIPLY'; f=x.inputs[0]
            if f.is_linked: t.links.new(f.links[0].from_socket,b.inputs[0])
            else: b.inputs[0].default_value=f.default_value
            t.links.new(a.outputs[0],b.inputs[1]); t.links.new(b.outputs[0],f)
        done.append(m.name)
    print('panes that only tint for the camera:',done,flush=True)
moment(J); panes(J)
