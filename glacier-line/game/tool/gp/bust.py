"""bust.py BLOCK.py [name ...] shots=face,34:sun px=480 spp=48 out=sheet.jpg : heads with my copies of gp_face, gp_hair, gp_skin (folder py/), nothing below the collar exists: the trunk wears the underlayer and ends there.
BLOCK defines P=[(label, who, {settings that go over the entry})...]; each person: body, skin, head, then the pictures of all shots in one row"""
import sys,os,time,traceback; sys.dont_write_bytecode=True; B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; W='/tmp/claude-0/s/952884577171/scratchpad/work/lean/heads/'; sys.path.insert(0,B+'py')
import importlib.util
def own(n):
    f=W+'py/'+n+'.py'
    if not os.path.exists(f): return __import__(n)
    sp=importlib.util.spec_from_file_location(n,f); m=importlib.util.module_from_spec(sp); sys.modules[n]=m; sp.loader.exec_module(m); return m
[own(n) for n in('gp_hair','gp_skin','gp_face','gp')]
import gp; from gp import *; print('own:',gp.__file__,gp_hair.__file__,gp_skin.__file__)
import gp_cast,gp_look,gp_face,gp_hair,gp_skin,cv2; from mathutils import Vector,Matrix
o=dict(a.split('=',1) for a in args() if '=' in a); a=[q for q in args() if '=' not in q]; g={k:v for k,v in vars(gp_face).items() if not k.startswith('__')}; g['GP']=gp_cast.GP; exec(open(a[0]).read(),g); L=[q for q in g['P'] if not a[1:] or q[0] in a[1:]]
class Bust(gp.Person):
    def hidden(s):
        v=s.Pc; top=s.J['neck01'][2] if 0 else (s.T[s.names.index('neck01')]@np.r_[s.J['neck01'],1.])[2]; s.cut=top-.022; s.top=top; return (v[:,2]<s.cut)
    def skin(s):
        gp.Person.skin(s); import bmesh; bm=bmesh.new(); bm.from_mesh(s.full.data); bmesh.ops.delete(bm,geom=[q for q in bm.verts if q.co.z<s.cut],context='VERTS'); bm.to_mesh(s.full.data); bm.free(); assert s.full.data.materials[1].name.startswith('underlayer'); s.cape(); return s
    def cape(s):
        """a grey cloth round the neck, as at the hairdresser: nothing below the neck is ever in a picture"""
        v=cov(s.full); n=48; z=s.top+.012; b=v[np.abs(v[:,2]-z)<.008]; b=b[np.hypot(b[:,0],b[:,1]-np.median(b[:,1]))<.11]; c=b[:,:2].mean(0); th=np.linspace(0,2*np.pi,n,endpoint=False); a=np.arctan2(b[:,1]-c[1],b[:,0]-c[0]); r=np.array([np.hypot(*(b[np.abs(np.angle(np.exp(1j*(a-t))))<.25]-np.r_[c,0])[:,:2].T).max() if (np.abs(np.angle(np.exp(1j*(a-t))))<.25).any() else .065 for t in th]); r=(np.roll(r,1)+r+np.roll(r,-1))/3; P=[]; F=[]
        for i,(e,dz) in enumerate(((.0015,.014),(.005,.018),(.010,.012),(.030,-.004),(.075,-.030),(.130,-.062),(.200,-.12),(.26,-.22))): q=r+e+(.004*np.sin(th*7+i)*min(1,i/4)); P+=[(c[0]+q[j]*math.cos(th[j])*(1 if i<4 else 1.12),c[1]+q[j]*math.sin(th[j])*(1 if i<4 else .92),z+dz) for j in range(n)]
        F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(7) for j in range(n)]; me=bpy.data.meshes.new('cape'); me.from_pydata(P,[],F); [setattr(p,'use_smooth',True) for p in me.polygons]; m=bpy.data.materials.new('cape'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.22,.24,.27,1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9; me.materials.append(m); o=bpy.data.objects.new('cape',me); s.C.objects.link(o)
def coach(c,yaw=0.):
    """the light that the coach throws on a face: panorama env_coach.exr"""
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; n=w.node_tree.nodes; e=n.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load('/tmp/claude-0/s/952884577171/scratchpad/work/portraits/env_coach.hdr',check_existing=True); m=n.new('ShaderNodeMapping'); t=n.new('ShaderNodeTexCoord'); m.inputs['Rotation'].default_value[2]=yaw; l=w.node_tree.links.new; l(t.outputs['Generated'],m.inputs[0]); l(m.outputs[0],e.inputs[0]); l(e.outputs[0],n['Background'].inputs[0]); s.view_settings.view_transform='AgX'; s.view_settings.look='None'; s.view_settings.exposure=float(o.get('exp',.5)); return [w]
gl0=gp_look.light; gp_look.light=lambda k,c:coach(c,math.radians(float(o.get('yaw',0)))) if k=='coach' else gl0(k,c)
gp_look.SHOT['t']=('eyes',(0,-.045,.022),.60,-68,2,.085,1.); keep_={}; tied0=gp_hair.tied
def tied1(H,**k): p=tied0(H,**k); keep_.update(H=H,p=p); return p
gp_hair.tied=tied1
def temple(s):
    """where are the hairs in front of the ear: how many roots, how high above the real skin"""
    if 'H' not in keep_: return
    from mathutils.bvhtree import BVHTree; H=keep_['H']; X=np.asarray(keep_['p'][0][0]); R=X[:,0]-H.m; an=np.degrees(np.arctan2(np.abs(R[:,0]),-(R[:,1]/H.k-.09)*H.k)); d=H.inside(R); e=s.full.evaluated_get(bpy.context.evaluated_depsgraph_get()); me=e.to_mesh(); V=np.array([tuple(s.full.matrix_world@v.co) for v in me.vertices]); T=BVHTree.FromPolygons([tuple(p) for p in V],[tuple(p.vertices) for p in me.polygons]); print('   skin points',len(s.full.data.vertices),'drawn',len(V))
    me_=s.full.data; np.savez(W+'dump.npz',P=H.P,D=H.D,N=H.N,X=(X[:,:8]-H.m).astype(np.float32),d=d,V=cov(s.full)-H.m,scalp=np.zeros(1),k=H.k)
    for lo,hi in((0,15),(30,45),(52,62),(62,72)):
        i=np.nonzero((an>lo)&(an<hi)&(d>0)&(d<.010))[0]; j=i[:300]; hh=[]
        for q in range(1,7):
            h=[]; 
            for p in X[j,q]: l,n,_,_=T.find_nearest(tuple(p)); h.append((np.array(p)-np.array(l))@np.array(n)*1000)
            hh.append(round(float(np.median(h)),2))
        print('   temple',lo,hi,'roots',len(i),'step mm',round(float(np.linalg.norm(X[j,2]-X[j,1],axis=1).mean()*1000),1),'height mm at points 1..6',hh,flush=True)
gp_look.SHOT['close']=('eyes',(0,0,-.028),.40,-16,0,.165,1.25); gp_look.SHOT['q']=('eyes',(0,-.02,-.030),.70,-32,2,.255,1.25); gp_look.SHOT['p']=('eyes',(0,-.05,-.030),.80,-82,0,.29,1.25); gp_look.SHOT['b']=('eyes',(0,-.09,-.030),.80,-140,6,.30,1.25); gp_look.SHOT['f']=('eyes',(0,0,-.025),.70,-6,0,.245,1.25)
shots=o.get('shots','f,q').split(','); px=int(o.get('px',480)); R=[]; out=o.get('out',W+'bust.jpg')
for lb,who,kv in L:
    t=time.time()
    try:
        s=Bust(who); s.D['wear']=[]; s.D['old']=[]; s.D['things']=[]
        for k,v in kv.items():
            if isinstance(v,dict) and k in('hair','brows') and v.get('+'): v={**s.D[k],**{x:y for x,y in v.items() if x!='+'}}
            s.D[k]=v
        s.body(); t1=time.time(); s.skin(); s.head(); o.get('dump') and temple(s); t2=time.time(); f=W+f'_{lb}.png'; gp_look.look(who,f,shots,px=px,spp=int(o.get('spp',40)),cols=9,live=s,threads=2); im=cv2.imread(f); cv2.putText(im,lb,(6,im.shape[0]-10),0,.6,(255,255,255),1,16); R.append(im); print('BUST',lb,'body',round(t1-t),'head',round(t2-t1),'pictures',round(time.time()-t2),flush=True); os.remove(f)
        if o.get('save'): s.keep('bust',W)
        w=max(r.shape[1] for r in R); q=np.vstack([cv2.copyMakeBorder(r,0,0,0,w-r.shape[1],0) for r in R]) if o.get('stack','v')=='v' else np.hstack(R); k=min(1,1600/q.shape[1]); q=cv2.resize(q,None,fx=k,fy=k,interpolation=3) if k<1 else q; cv2.imwrite(out,q,[1,93])
    except Exception: traceback.print_exc()
print('ALL DONE',out,flush=True)
