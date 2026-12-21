import bpy, json, numpy as np, math, os, sys, random
from mathutils import Vector, Matrix
# run: node scripts/export.js   then   blender -b --factory-startup -P scripts/build.py
HERE=os.path.dirname(os.path.abspath(__file__)); D=os.environ.get('HOUSE_DATA',os.path.join(HERE,'..','data'))+'/'; OUT=os.environ.get('HOUSE_OUT',os.path.join(HERE,'..','cutaway-house.blend'))
random.seed(4); rng=np.random.default_rng(4)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.name='House'
FPS=24; S.render.fps=FPS
meta=json.load(open(D+'meta.json')); prims=meta['prims']; B=meta['buckets']; LAMPS=meta['lamps']
ax=lambda p:(p[0],-p[2],p[1])                      # web axes (y up) to Blender (z up)
COLS={}
def coll(n,parent=None):
    if n not in COLS:
        c=bpy.data.collections.new(n); (COLS[parent] if parent else S.collection).children.link(c) if not parent else COLS[parent].children.link(c); COLS[n]=c
    return COLS[n]
FL=['1 Atrium','2 Bedroom and workshop','3 Lounge','4 Studio and library']
for n in FL+['Outside','Front walls (hidden)','Effects','Lights','Cameras']: coll(n)

# ───────────────── node helper: write maths as Python expressions ─────────────────
class X:
    def __init__(s,t,o,v=False): s.t,s.o,s.v=t,o,v
    def m(s,op,*a,c=False):
        n=s.t.nodes.new('ShaderNodeMath'); n.operation=op; n.use_clamp=c
        for i,q in enumerate((s,)+a): s.put(n.inputs[i],q)
        return X(s.t,n.outputs[0])
    def put(s,i,q):
        if isinstance(q,X): s.t.links.new(q.o,i)
        else: i.default_value=q
    def vm(s,op,*a,out=0):
        n=s.t.nodes.new('ShaderNodeVectorMath'); n.operation=op; ins=n.inputs
        for i,q in enumerate((s,)+a):
            if op=='SCALE' and i==1: s.put(ins['Scale'],q)
            else: s.put(ins[i],q)
        return X(s.t,n.outputs['Value' if out else 'Vector'],not out)
    def __add__(s,q): return s.vm('ADD',q) if s.v else s.m('ADD',q)
    __radd__=__add__
    def __sub__(s,q): return s.vm('SUBTRACT',q) if s.v else s.m('SUBTRACT',q)
    def __rsub__(s,q): return s*-1+q
    def __mul__(s,q): return s.vm('SCALE',q) if s.v and not(isinstance(q,X) and q.v) else (s.vm('MULTIPLY',q) if s.v else s.m('MULTIPLY',q))
    __rmul__=__mul__
    def __truediv__(s,q): return s*(1/q) if not isinstance(q,X) else s.m('DIVIDE',q)
    def __pow__(s,q): return s.m('POWER',q)
    def sin(s): return s.m('SINE')
    def cos(s): return s.m('COSINE')
    def fr(s): return s.m('FRACT')
    def clamp(s): return s.m('ADD',0.0,c=True)
    def xyz(s):
        n=s.t.nodes.new('ShaderNodeSeparateXYZ'); s.put(n.inputs[0],s); return [X(s.t,o) for o in n.outputs]
def vec(t,a,b,c):
    n=t.nodes.new('ShaderNodeCombineXYZ'); h=X(t,None)
    for i,q in zip(n.inputs,(a,b,c)): h.put(i,q)
    return X(t,n.outputs[0],True)
def maprange(x,a,b,c=0.,d=1.,smooth=True):
    n=x.t.nodes.new('ShaderNodeMapRange'); n.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR'; x.put(n.inputs[0],x)
    for i,q in enumerate((a,b,c,d)): x.put(n.inputs[i+1],q)
    return X(x.t,n.outputs[0])

# ───────────────── materials ─────────────────
def mat(name): 
    m=bpy.data.materials.new(name); m.use_nodes=True; m.node_tree.nodes.clear(); return m,m.node_tree
def attr(t,n,out='Color',v=True):
    a=t.nodes.new('ShaderNodeAttribute'); a.attribute_name=n; return X(t,a.outputs[out],v)
def noise(t,co,scale,detail=4,rough=.55,dist=0,w=None):
    n=t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; n.inputs['Roughness'].default_value=rough; n.inputs['Distortion'].default_value=dist
    if w is not None: n.noise_dimensions='4D'; co.put(n.inputs['W'],w)
    co.put(n.inputs['Vector'],co); return X(t,n.outputs[0])
def uvn(t): 
    n=t.nodes.new('ShaderNodeUVMap'); n.uv_map='UV'; return X(t,n.outputs[0],True)
def surface(name,pat,rough=.6,bump=.2,metal=0,coat=0,coatr=.1,sheen=0,alpha=None,dist=.02,emit=None):
    m,t=mat(name); P=t.nodes.new('ShaderNodeBsdfPrincipled'); o=t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(P.outputs[0],o.inputs[0]); c=attr(t,'Col'); h=X(t,None); 
    r=pat(t) if pat else (1.,None,rough); tint,hgt,ro=r
    h.put(P.inputs['Base Color'],c*tint if not(isinstance(tint,float)) else c); h.put(P.inputs['Roughness'],ro); P.inputs['Metallic'].default_value=metal; P.inputs['Coat Weight'].default_value=coat; P.inputs['Coat Roughness'].default_value=coatr
    if sheen: P.inputs['Sheen Weight'].default_value=sheen; P.inputs['Sheen Roughness'].default_value=.5
    if hgt is not None and bump: b=t.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=bump; b.inputs['Distance'].default_value=dist; h.put(b.inputs['Height'],hgt); t.links.new(b.outputs[0],P.inputs['Normal'])
    return m
def brickn(t,u,w,h,mortar,off=.5,c1=(.62,)*3,c2=(1.,)*3,cm=(.7,)*3,smooth=.1):
    n=t.nodes.new('ShaderNodeTexBrick'); n.offset=off; i=n.inputs; u.put(i['Vector'],u); i['Color1'].default_value=(*c1,1); i['Color2'].default_value=(*c2,1); i['Mortar'].default_value=(*cm,1); i['Scale'].default_value=1; i['Mortar Size'].default_value=mortar; i['Mortar Smooth'].default_value=smooth; i['Brick Width'].default_value=w; i['Row Height'].default_value=h
    return X(t,n.outputs[0],True),X(t,n.outputs[1])
def gray(x): return vec(x.t,x,x,x)
def p_plaster(t): u=uvn(t); n=noise(t,u,9,5); return gray(maprange(n,.3,.7,.9,1.02)),n,maprange(n,.3,.7,.8,.92)
def grain(t,u,sx=3,sy=60): x,y,_=u.xyz(); return noise(t,vec(t,x*sx,y*sy,0),1,4,.6,.6)
def p_wood(t):
    u=uvn(t); x,y,_=u.xyz(); g=grain(t,u,3,70); w=noise(t,vec(t,x*1.5,y*6,0),1,2); r=((y*12+w*5)*6.283).sin()*.5+.5; k=.58+g*.55+r*.12; return vec(t,k,k*(.95+r*.03),k*(.87+r*.06)),g,.38+g*.3
def p_planks(t):
    u=uvn(t); b,m=brickn(t,u,.5,.125,.002,.37,(.66,)*3,(1.02,)*3,(.2,)*3); g=grain(t,u,4,130); return b*(.62+g*.72),g*.3-m,.3+g*.3
def p_brick(t):
    u=uvn(t); b,m=brickn(t,u,.2,.0833,.0055,.5,(.62,.58,.56),(1.08,1.02,.98),(.74,.68,.64),.2); n=noise(t,u,60,5); return b*(.68+n*.62),n*.5-m*1.2,.88
def p_board(t):
    u=uvn(t); b,m=brickn(t,u,50.,.111,.0016,.0,(.78,)*3,(1.02,)*3,(.45,)*3); g=grain(t,u,5,150); n=noise(t,u,9,6); p=maprange(noise(t,u,120,1),.68,.78); return b*(.55+n*.55+g*.32-p*.12),g*.4+n*.3-m-p*.5,.85
def p_conc(t): u=uvn(t); n=noise(t,u,6,8,.6); p=maprange(noise(t,u,90,1),.7,.8); return gray(.62+n*.7-p*.12),n*.6-p*.4,.8
def p_fabric(t):
    u=uvn(t); x,y,_=u.xyz(); a=((x*402).sin()*(y*402).sin()); n=noise(t,u,8,3); return gray(.8+a*.08+(n-.5)*.4),a*.5+noise(t,u,200,1)*.4,.92
def p_knit(t):
    u=uvn(t); x,y,_=u.xyz(); fx=(x*14).fr()-.5; q=((y*22.4+fx.m('ABSOLUTE')*1.5)*3.1416).sin().m('ABSOLUTE'); c=1-(fx.m('ABSOLUTE')*4-1)**2.; h=c.clamp()*(.35+q*.65); return gray(.55+h*.5),h,.95
def p_corr(t): u=uvn(t); x,y,_=u.xyz(); h=maprange((x*50.27).cos(),-.6,.6); n=noise(t,u,4,4); return gray(.84+h*.12+(n-.5)*.25),h,.45
def p_sand(t): u=uvn(t); x,y,_=u.xyz(); n=noise(t,u,5,4); w=((y*16+n*3.4)*6.283).sin()*.5+.5; f=noise(t,u,220,2); return gray(.68+n*.25+w*.07+f*.22),w*.6+f*.5,.95
def p_stone(t): u=uvn(t); n=noise(t,u,7,8,.62); f=noise(t,u,30,4); return gray(.45+n*.7+f*.25),n+f*.4,.9
def p_bark(t): u=uvn(t); x,y,_=u.xyz(); n=noise(t,vec(t,x*26,y*5,0),1,5,.6,.8); return gray(.4+n*1.1),n,.92
def p_leather(t): u=uvn(t); n=noise(t,u,42,4); w=noise(t,u,5,3); return gray(.6+w*.7),n,.34+n*.28
def p_metal(t): u=uvn(t); n=noise(t,u,6,3); return 1.,None,.22+n*.22
MATS={}
for k,a in dict(plaster=dict(pat=p_plaster,bump=.12),dark=dict(pat=p_plaster,bump=.2,coat=.05),wood=dict(pat=p_wood,bump=.25,coat=.12,coatr=.3),planks=dict(pat=p_planks,bump=.3,coat=.2,coatr=.25),brick=dict(pat=p_brick,bump=.7,dist=.03),board=dict(pat=p_board,bump=.5,dist=.03),conc=dict(pat=p_conc,bump=.35),fabric=dict(pat=p_fabric,bump=.3,sheen=.35,dist=.01),knit=dict(pat=p_knit,bump=.9,sheen=.4,dist=.025),corr=dict(pat=p_corr,bump=1.,dist=.05,coat=.2),sand=dict(pat=p_sand,bump=.45),stone=dict(pat=p_stone,bump=.6,dist=.04),bark=dict(pat=p_bark,bump=.9,dist=.04),leather=dict(pat=p_leather,bump=.2,coat=.25,coatr=.3,dist=.01),metal=dict(pat=p_metal,metal=1),paint=dict(pat=None,rough=.42,coat=.1),gloss=dict(pat=None,rough=.14,coat=.8,coatr=.04),paper=dict(pat=None,rough=.85)).items(): MATS[k]=surface(k.capitalize(),**a)
img=bpy.data.images.load(D+'atlas.png'); img.pack()
def art(name,em):
    m,t=mat(name); P=t.nodes.new('ShaderNodeBsdfPrincipled'); o=t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(P.outputs[0],o.inputs[0]); i=t.nodes.new('ShaderNodeTexImage'); i.image=img; u=uvn(t); u.put(i.inputs[0],u); t.links.new(i.outputs[0],P.inputs['Base Color']); P.inputs['Roughness'].default_value=.2 if em else .7
    if em: t.links.new(i.outputs[0],P.inputs['Emission Color']); P.inputs['Emission Strength'].default_value=1.1
    return m
MATS['art']=art('Art',0); MATS['screen']=art('Screen',1)
def leafm():
    m,t=mat('Leaf'); c=attr(t,'Col'); d=t.nodes.new('ShaderNodeBsdfPrincipled'); d.inputs['Roughness'].default_value=.48; tr=t.nodes.new('ShaderNodeBsdfTranslucent'); mx=t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value=.38; o=t.nodes.new('ShaderNodeOutputMaterial')
    c.put(d.inputs['Base Color'],c); c.put(tr.inputs[0],c*1.15); t.links.new(d.outputs[0],mx.inputs[1]); t.links.new(tr.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],o.inputs[0]); return m
MATS['leaf']=leafm()
def glassm(name,base):
    m,t=mat(name); lw=t.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; fx=X(t,lw.outputs['Facing'])**4.*.55+.04; g=t.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.03; tr=t.nodes.new('ShaderNodeBsdfTransparent'); mx=t.nodes.new('ShaderNodeMixShader'); o=t.nodes.new('ShaderNodeOutputMaterial'); c=attr(t,'Col'); a=t.nodes.new('ShaderNodeMix'); a.data_type='RGBA'; a.inputs[0].default_value=base; a.inputs[6].default_value=(1,1,1,1); c.put(a.inputs[7],c); t.links.new(a.outputs[2],tr.inputs[0])
    fx.put(mx.inputs[0],fx); t.links.new(tr.outputs[0],mx.inputs[1]); t.links.new(g.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],o.inputs[0]); return m
MATS['glass']=glassm('Glass',.16); MATS['jar']=glassm('Jar glass',.45)
GLOW=[]
LK=dict(zip([l['name'] for l in LAMPS],[2.2,7,7,3.0,5,11,11,8,9,3.4,3.0,11,11,3.6]))
for i,l in enumerate(LAMPS):
    m,t=mat('Glow '+l['name']); e=t.nodes.new('ShaderNodeEmission'); o=t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0],o.inputs[0]); c=l['color']; e.inputs[0].default_value=(*[.35*x+.65*y for x,y in zip((1,.8,.55),c)],1); e.inputs[1].default_value=LK[l['name']]; m.cycles.emission_sampling='NONE'; GLOW.append(m)

# ───────────────── wind: one Geometry Nodes group shared by every plant ─────────────────
def gn(name): 
    g=bpy.data.node_groups.new(name,'GeometryNodeTree'); g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); g.is_modifier=True; return g,g.nodes.new('NodeGroupInput'),g.nodes.new('NodeGroupOutput')
def named(g,n,ty='FLOAT'): a=g.nodes.new('GeometryNodeInputNamedAttribute'); a.data_type=ty; a.inputs[0].default_value=n; return X(g,a.outputs[0],ty=='FLOAT_VECTOR')
def windgroup():
    g=bpy.data.node_groups.new('Wind','GeometryNodeTree'); I=g.interface; I.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    for n,d in (('Strength',1.),('Flutter',1.),('Speed',1.)): s=I.new_socket(n,in_out='INPUT',socket_type='NodeSocketFloat'); s.default_value=d; s.min_value=0; s.max_value=10
    I.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); g.is_modifier=True; gi=g.nodes.new('NodeGroupInput'); go=g.nodes.new('NodeGroupOutput'); st,fl,sp=[X(g,gi.outputs[i]) for i in (1,2,3)]
    tm=X(g,g.nodes.new('GeometryNodeInputSceneTime').outputs['Seconds'])*sp; P=X(g,g.nodes.new('GeometryNodeInputPosition').outputs[0],True); x,y,z=P.xyz(); w=named(g,'sway'); tip=named(g,'tip'); rn=named(g,'rnd')
    ph=x*.55-y*.4+z*.22; gust=.55+.45*(tm*.62+ph*.35).sin()                      # gusts roll across the scene
    bend=(.32+.5*(tm*1.55-ph).sin()+.24*(tm*3.1-ph*2.1+1.3).sin())*gust*w*st
    side=(.35*(tm*2.05-ph*1.4+2.).sin())*w*st; a=tm*(5.+rn*5.)+rn*40.; k=tip*fl*(.45+gust*.75)
    off=vec(g,bend*.8+a.sin()*k*.5,bend*.55-side+(a*.83+1.).cos()*k*.4,side*.25-bend.m('ABSOLUTE')*.12+(a*1.21).sin()*k)
    sp_=g.nodes.new('GeometryNodeSetPosition'); g.links.new(gi.outputs[0],sp_.inputs[0]); off.put(sp_.inputs['Offset'],off); g.links.new(sp_.outputs[0],go.inputs[0]); return g
WIND=windgroup()
def add_wind(o,s,f,sp=1.):
    m=o.modifiers.new('Wind','NODES'); m.node_group=WIND; ids=[i.identifier for i in WIND.interface.items_tree if i.in_out=='INPUT']; m[ids[1]]=float(s); m[ids[2]]=float(f); m[ids[3]]=float(sp)

# ───────────────── sort the modelled parts into named objects ─────────────────
SW={'LanternA':(-1.9,5.84,1.6),'LanternB':(-.6,5.84,-.25),'LanternC':(-3.1,5.84,-.25),'BenchPendant':(3.1,10.44,-1.7),'KitchenPendant':(5.9,10.44,-2.7),'BalconyLantern1':(-4.2,8.5,7.35),'BalconyLantern2':(-3.3,8.5,7.35),'BalconyLantern3':(-2.5,8.5,7.35),'Pod':(3.95,15.,-1.),'Glider':(-1.5,20.2,.2),'GlobeA':(-1.9,20.24,2.6),'GlobeB':(-2.9,20.24,1.7)}
BOX={'LanternA':(.56,.56,4.1),'LanternB':(.45,.45,4.1),'LanternC':(.4,.4,4.6),'BenchPendant':(.46,.46,9.1),'KitchenPendant':(.36,.36,9.4),'BalconyLantern1':(.16,.16,8.),'BalconyLantern2':(.16,.16,8.),'BalconyLantern3':(.16,.16,8.),'Pod':(1.15,1.15,11.1),'Glider':(1.55,1.55,18.8),'GlobeA':(.3,.3,18.1),'GlobeB':(.25,.25,18.4)}
FLO={'LanternA':0,'LanternB':0,'LanternC':0,'BenchPendant':1,'KitchenPendant':1,'BalconyLantern1':1,'BalconyLantern2':1,'BalconyLantern3':1,'Pod':2,'Glider':3,'GlobeA':3,'GlobeB':3}
cars=[(3.1+math.cos(1.1+i*.24)*.95,3.7+math.sin(1.1+i*.24)*.5) for i in range(3)]
ROOTS={'blossom':((-3.9,9.2,6.7),3.6,.30,.055),'pine':((6.35,11.4,-3.2),7.2,.38,.05),'bonsai':((-3.75,1.0,2.),2.,.05,.012)}
def classify(f,mt,lo,hi,c,kind,grp,seq):
    """returns (object name, pivot or None, wind tuple or None)"""
    for n,p in SW.items():
        if FLO[n]!=f: continue
        a,b,y=BOX[n]
        if lo[0]>p[0]-a and hi[0]<p[0]+a and lo[2]>p[2]-b and hi[2]<p[2]+b and lo[1]>y and hi[1]<p[1]+.06: return n,p,None
    if kind: return 'Plants',None,('plant',kind)
    if f==1:
        if mt in('leaf','bark') and c[2]>5.2 and c[1]>8.9: return 'Blossom tree '+('leaves' if mt=='leaf' else 'trunk'),None,('blossom',)
        if mt in('leaf','bark') and c[0]>4.6 and c[1]>11: return 'Blue-green tree '+('leaves' if mt=='leaf' else 'trunk'),None,('pine',)
        if mt=='gloss' and 2<c[0]<4.3 and 3<c[2]<4.4 and hi[1]<7.05 and max(hi-lo)<.3:
            i=int(np.argmin([math.hypot(c[0]-a,c[2]-b) for a,b in cars])); return f'Train car {i+1}',(cars[i][0],6.62,cars[i][1]),None
        if mt=='fabric' and abs(c[0]+4.3)<.5 and abs(c[2]-1.9)<.9 and 7<c[1]<8.6 and hi[1]-lo[1]>.6: return 'Hanging clothes',None,('cloth',)
    if f==0 and mt in('leaf','bark') and math.hypot(c[0]+3.75,c[2]-2)<.8 and lo[1]>.9: return 'Bonsai',None,('bonsai',)
    if f==2:
        if mt=='knit' and np.all(np.abs(c-np.array([-1.35,12.83,-3.28]))<.42) and max(hi-lo)<.62: return 'Cat',(-1.35,12.73,-3.28),None
        if mt=='paint' and hi[0]-lo[0]>8 and lo[1]>13.8: return 'Bulb string',None,('festoon',)
        if mt=='leaf' and 11.6<lo[1]<12.6 and .9<c[2]<2.6 and c[0]<1.2: return 'Plants',None,('planter',)
    if f==3 and mt=='art' and abs(c[0]-4.15)<.1 and abs(c[2]+.35)<.1 and hi[1]-lo[1]<.7: return 'World globe',(4.15,16.55,-.35),None
    if mt=='leaf': return 'Plants',None,('puff',)
    return None,None,None
OB={}
def bucketfaces(i): 
    v=np.fromfile(f'{D}{i}.v',np.float32).reshape(-1,14); t=np.fromfile(f'{D}{i}.i',np.uint32).reshape(-1,3); return v,t
pk={}
for q in prims: pk.setdefault((q[0],q[1]),[]).append(q)
names=['Atrium','Room','Lounge','Studio']; lampmap={'lamp7':('Bulb string',('festoon',))}
for bi,(grp,mt,nv,ni) in enumerate(B):
    v,t=bucketfaces(bi); f=int(grp.split('floor')[1][0]) if 'floor' in grp else 1; isl=grp.startswith('lamp'); isp=grp.startswith('panel'); isb=grp=='bird'
    m=GLOW[int(grp[4:].split('<')[0])] if isl else MATS[mt]
    if isp: OB.setdefault(('Panel '+grp.split('#')[1],None),[]).append((m,v,t,('panel',f),None)); continue
    P=pk[(grp,mt)]; st=np.array([p[2] for p in P]); pid=np.searchsorted(st,t[:,0],side='right')-1; sel={}
    for k,p in enumerate(P):
        a=v[p[2]:p[2]+p[3]]; lo,hi=a[:,:3].min(0),a[:,:3].max(0); c=(lo+hi)/2; kind=p[5]
        if isb: n,pv,w=('Bird body' if k<10 or k>33 else 'Bird wing L' if k<22 else 'Bird wing R'),(0,0,0),None
        else: n,pv,w=classify(f,mt,lo,hi,c,kind,grp,k)
        if not w and not isb and (hi-lo).max()>.25: # grow each part by its own hair's breadth so touching faces never coincide
            e=.0008+.0007*((bi*5+k*7)%11); a[:,:3]=c+(a[:,:3]-c)*(1+2*e/np.maximum(hi-lo,.02))
        if isl and n is None: n='Glow '+LAMPS[int(grp[4:].split('<')[0])]['name']; 
        if isl and grp.startswith('lamp7'): n,w='Bulb string',('festoon',)
        if isl and grp.startswith('lamp2<'): n='Embers bed'
        if n is None: n=f"{names[f]} {'structure' if p[4]==0 else 'set %03d'%p[4]}"
        if w:
            s=a[:,11]; y=a[:,1]
            if w[0]=='plant':
                h=max(.12,float(s.max())); amp=min(.13,h*.1); a[:,11]=(s/h)**1.4*amp; a[:,12]*=min(.03,h*.035)
                if w[1].startswith('grass'): a[:,12]*=1.6
            elif w[0] in ROOTS:
                r,H,am,tp=ROOTS[w[0]]; d=np.clip((np.linalg.norm(a[:,:3]-np.array(r),axis=1))/H,0,1.3); a[:,11]=d**1.5*am; a[:,12]*=tp
            elif w[0]=='cloth': a[:,11]=np.clip(8.4-y,0,2)*.09
            elif w[0]=='festoon': u=np.clip((a[:,0]+4.78)/9.18,0,1); a[:,11]=np.sin(u*math.pi)*.11; a[:,12]=0
            elif w[0]=='planter': a[:,11]=np.clip(y-11.7,0,1)*.13; a[:,12]*=.012
            elif w[0]=='puff': a[:,11]=.012; a[:,12]*=.012
        sel.setdefault((n,f),[]).append((k,pv,w))
    for (n,ff),l in sel.items():
        ks=np.array([q[0] for q in l]); fm=np.isin(pid,ks); tt=t[fm]; u,inv=np.unique(tt,return_inverse=True); OB.setdefault((n,ff),[]).append((m,v[u],inv.reshape(-1,3),('floor',ff),(l[0][1],l[0][2])))
def make(name,parts,pv,smooth=True,normals=True):
    V=np.concatenate([p[1] for p in parts]); off=0; T=[]; MI=[]; ms=[]
    for m,v,t,_,_ in parts:
        if m not in ms: ms.append(m)
        T.append(t+off); off+=len(v); MI.append(np.full(len(t),ms.index(m),np.int32))
    T=np.concatenate(T).astype(np.int32); MI=np.concatenate(MI); me=bpy.data.meshes.new(name); co=np.stack([V[:,0],-V[:,2],V[:,1]],1); piv=np.array(ax(pv)) if pv else np.zeros(3); co=co-piv
    me.vertices.add(len(co)); me.vertices.foreach_set('co',co.ravel().astype(np.float32)); me.loops.add(T.size); me.loops.foreach_set('vertex_index',T.ravel()); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start',np.arange(0,T.size,3,dtype=np.int32)); me.polygons.foreach_set('material_index',MI); 
    for m in ms: me.materials.append(m)
    uv=me.uv_layers.new(name='UV'); uv.data.foreach_set('uv',V[T.ravel(),6:8].ravel()); c=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); c.data.foreach_set('color',np.concatenate([V[:,8:11],np.ones((len(V),1),np.float32)],1).ravel())
    me.update(calc_edges=True); me.validate(); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    if normals: N=np.stack([V[:,3],-V[:,5],V[:,4]],1); N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-6); me.normals_split_custom_set_from_vertices(N.tolist())
    o=bpy.data.objects.new(name,me); o.location=piv; return o,V
EMP=[]
for i,n in enumerate(FL): e=bpy.data.objects.new('Move floor '+n,None); e.empty_display_size=1.5; e.location=(0,0,0); COLS[n].objects.link(e); EMP.append(e)
O={}; WAMP={'blossom':(1,1),'pine':(1,1)}
for (n,ff),parts in OB.items():
    kind,f=parts[0][3]; inf=parts[0][4]; pv=inf[0] if inf else None; w=next((p[4][1] for p in parts if p[4] and p[4][1]),None); lf=w is not None
    o,V=make(n,parts,pv,normals=not(lf and w[0]!='festoon')); 
    if kind=='panel': COLS['Front walls (hidden)'].objects.link(o); o.parent=EMP[f]; continue
    out=ff==1 and (n.startswith('Blossom') or n.startswith('Blue') or n.startswith('Balcony')); (COLS['Outside'] if out or n.startswith('Bird') else COLS[FL[ff]]).objects.link(o); O.setdefault(n,o); O[(n,ff)]=o
    if not n.startswith('Bird'): o.parent=EMP[ff]
    if lf:
        for nm,c in (('sway',11),('tip',12),('rnd',13)): a=o.data.attributes.new(nm,'FLOAT','POINT'); a.data.foreach_set('value',V[:,c].astype(np.float32))
        k=w[0]; add_wind(o,1.9 if k in('blossom','pine') else 1.6,1.6 if k in('blossom','pine') else 1.4)
for g in GLOW:
    for o in bpy.data.objects:
        if o.type=='MESH' and g.name in o.data.materials: 
            if len(o.data.materials)==1: o.visible_shadow=False
COLS['Front walls (hidden)'].hide_render=True; COLS['Front walls (hidden)'].hide_viewport=True
print('objects',len(bpy.data.objects),'tris',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH')); print(sorted(k for k in O if isinstance(k,str) and 'set' not in k))
exec(open(HERE+'/life.py').read())
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True); print('saved',os.path.getsize(OUT)>>20,'MB')
