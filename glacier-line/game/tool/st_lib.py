"""what all places of the story have in common. Every script st_NAME.py looks like this (see MODELS.md):
    from st_lib import *
    def build():  ... models in Blender ...
    def place(b): ... where they stand, what is solid, what moves, which lamps burn ...
    run('NAME',build,place)
st.sh NAME runs the whole chain."""
import sys,os,json,math,glob; sys.dont_write_bytecode=True; H=os.path.dirname(os.path.abspath(__file__))+'/'; B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; sys.path[:0]=[H,B+'py']; import numpy as np
PK,PL,SO=B+'game/pkg/',B+'game/place/',B+'game/solid/'
KINDS=dict(rock=0,grass=1,gravel=2,asphalt=3,stone=4,wood=5,metal=6,snow=7,forest=8,mud=9); WHAT=('house','wall','road','track','tunnel','rock','thing')
try: import bpy
except ImportError: bpy=None
if bpy:
    from limestone import *; from skin import *; from geo import Kit; import subprocess
    def model(name):
        """a new model: everything in this collection becomes story/<name>.glm. Its zero point is the zero point of the scene"""
        c=bpy.data.collections.new(name); assert c.name==name,'two models called '+name; bpy.context.scene.collection.children.link(c); return c
    def borrow(lib,*names):
        """materials of an older library, with their own names. One name gives one material, several give a list"""
        with bpy.data.libraries.load(ROOT+'lib/%s.blend'%lib,link=False) as (a,b):
            miss=[n for n in names if n not in a.materials]; assert not miss,(lib,'has no',miss); b.materials=list(names)
        m=list(b.materials); return m[0] if len(m)==1 else m
    def put(c,name,K,mats,sharp=38,uv=None): return kitmesh(name,K.arrays(),mats if isinstance(mats,(list,tuple)) else [mats],c,sharp=sharp,uv=uv)
    def scanned(asset,k,src,tint=(1.,1.,1.),rough=None):
        """a scanned object of Poly Haven as a material of the game: colour, roughness, metal and relief of the scan"""
        im=[x.image for x in src.node_tree.nodes if x.bl_idname=='ShaderNodeTexImage' and x.image] if src and src.use_nodes else []; fs=sorted({os.path.basename(bpy.path.abspath(i.filepath).replace('\\','/')) for i in im}); F=lambda f:next(iter(glob.glob('%smodels/%s/**/%s'%(A,asset,f),recursive=True)),None); pick=lambda *w:next((f for f in fs if any(re_.search(q,f.lower()) for q in w) and F(f)),None); import re as re_
        m,t=material('ph_%s_%d'%(asset,k)); T=lambda f,cs:(lambda x:(setattr(x,'image',bpy.data.images.load(F(f),check_existing=True)),setattr(x.image.colorspace_settings,'name',cs),x)[2])(t('TexImage')); d,ro,me,nr,al=pick('_diff','_col'),pick('_rough'),pick('_metal'),pick('_nor'),pick('_alpha','_opacity')
        kw={'Base Color':t.mix(1,T(d,'sRGB').outputs[0],tuple(tint),'MULTIPLY') if d else (*tint,1.),'Specular IOR Level':.5,'Roughness':T(ro,'Non-Color').outputs[0] if ro and rough is None else .5 if rough is None else rough}
        if me: kw['Metallic']=T(me,'Non-Color').outputs[0]
        if nr: kw['Normal']=t('NormalMap',{'Color':T(nr,'Non-Color').outputs[0]})
        if al: kw['Alpha']=T(al,'Non-Color').outputs[0]
        t.surf(t('BsdfPrincipled',kw)); return m
    MADE={}
    def scan(c,asset,at=(0,0,0),turn=0.,size=1.,tint=(1,1,1),rough=None,res='2k',only=None,axis=None,centre=True):
        """puts a scanned object of Poly Haven (free for everything, CC0) into the model c: it stands with the middle of its foot on `at`, turned by `turn` degrees to the left. only: a pattern for the names of its parts; axis: 3x3 matrix instead of turn; centre=False keeps its own zero point. Gives the object. Loads the scan if it is not here yet"""
        p='%smodels/%s/%s.blend'%(A,asset,asset); import re
        if not os.path.exists(p): r=subprocess.run([sys.executable if 'python' in sys.executable else B+'venv/bin/python',B+'py/phget.py','models',res,asset],capture_output=True,text=True); assert os.path.exists(p),(asset,r.stdout[-300:],r.stderr[-300:])
        with bpy.data.libraries.load(p,link=False) as (a,b): b.objects=list(a.objects)
        new=[o for o in b.objects if o]; [bpy.context.scene.collection.objects.link(o) for o in new]; bpy.context.view_layer.update(); obs=[o for o in new if o.type=='MESH' and not re.search(r'LOD[1-9]',o.name) and (not only or re.search(only,o.name))]; assert obs,(asset,[o.name for o in new]); V,L,S,U,M,ms,off=[],[],[],[],[],[],0
        for o in obs:
            e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me=e.to_mesh(); g=lambda s,k,n,ty:(lambda z:(s.foreach_get(k,z),z)[1])(np.zeros(n,ty)); v=g(me.vertices,'co',len(me.vertices)*3,float).reshape(-1,3); W=np.array(o.matrix_world); v=v@W[:3,:3].T+W[:3,3]; l=g(me.loops,'vertex_index',len(me.loops),int); s=g(me.polygons,'loop_total',len(me.polygons),int); u=np.zeros(len(me.loops)*2); me.uv_layers.active and me.uv_layers.active.data.foreach_get('uv',u); q=g(me.polygons,'material_index',len(me.polygons),int)
            if np.linalg.det(W[:3,:3])<0: st=np.r_[0,np.cumsum(s)[:-1]]; ix=np.concatenate([np.arange(a+n-1,a-1,-1) for a,n in zip(st,s)]); l=l[ix]; u=u.reshape(-1,2)[ix].ravel()
            V.append(v); L.append(l+off); S.append(s); U.append(u.reshape(-1,2)); M.append(np.minimum(q,max(len(o.material_slots)-1,0))+len(ms)); off+=len(v)
            for x in (o.material_slots or [None]):
                key=(asset,x.material.name if x and x.material else '',tuple(tint),rough)
                if key not in MADE: MADE[key]=scanned(asset,sum(k[0]==asset for k in MADE),x.material if x else None,tint,rough)
                ms.append(MADE[key])
            e.to_mesh_clear()
        v,l,s,u,q=(np.concatenate(x) for x in(V,L,S,U,M)); lo,hi=v.min(0),v.max(0); v=(v-(np.array([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]]) if centre else 0))*size; a=math.radians(turn); R=np.array(axis,float) if axis is not None else np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1.]]); v=v@R.T+np.array(at,float)
        me=bpy.data.meshes.new('ph_'+asset); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(len(l)); me.loops.foreach_set('vertex_index',l); me.polygons.add(len(s)); me.polygons.foreach_set('loop_start',np.r_[0,np.cumsum(s)[:-1]]); me.polygons.foreach_set('material_index',q); me.update(calc_edges=True); me.uv_layers.new(name='UVMap').data.foreach_set('uv',u.ravel()); me.validate(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40)); [me.materials.append(m) for m in ms]; o=bpy.data.objects.new('ph_'+asset,me); c.objects.link(o)
        for x in new: bpy.data.objects.remove(x,do_unlink=True)
        print('scan',asset,'size',((hi-lo)*size).round(3).tolist(),'triangles',int((s-2).sum()),'materials',len(ms),flush=True); return o
    def save(name):
        for l in list(bpy.data.libraries): bpy.data.libraries.remove(l)
        bpy.data.orphans_purge(do_recursive=True)
        for i in bpy.data.images:
            if not i.packed_file: i.filepath=bpy.path.abspath(i.filepath)
        top=[c for c in bpy.context.scene.collection.children]; assert top,'no model'; loose=[o.name for o in bpy.context.scene.collection.objects if o.type=='MESH']; assert not loose,('meshes outside of a model',loose[:9]); bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/st_%s.blend'%name,compress=False); print('SAVED st_'+name,[c.name for c in top],'materials',len(bpy.data.materials),flush=True)
# ---- where things stand: matrices of 3 rows and 4 columns (right, ahead, up, place), metres. Models look along +y
def at(x,y,z,yaw=0.,pitch=0.,roll=0.,size=1.):
    """yaw in degrees: 0 looks along +y (north), 90 along +x (east). pitch lifts the front, roll lowers the right side"""
    a,p,r=map(math.radians,(yaw,pitch,roll)); f=np.array([math.sin(a)*math.cos(p),math.cos(a)*math.cos(p),math.sin(p)]); q=np.array([math.cos(a),-math.sin(a),0]); u=np.cross(q,f); return np.c_[np.stack([q*math.cos(r)-u*math.sin(r),f,u*math.cos(r)+q*math.sin(r)],1)*size,[x,y,z]]
_L={}
def line(name):
    import lines
    if name not in _L: _L[name]=lines.read(name)
    return _L[name]
def on(name,metre,right=0.,up=0.,yaw=0.,level=False):
    """beside a line of the game (rail: top of the rails, metres grow downhill; siding; path_gallery; road_east ...): ahead is where its metres grow. level: up is straight up, not across the slope"""
    x,p=line(name); f=lambda u:np.array([np.interp(u,x,p[:,i]) for i in range(3)]); m=np.clip(metre,x[0],x[-1]); a,b=max(m-1,x[0]),min(m+1,x[-1]); d=(f(b)-f(a))/(b-a); q=f(m)+d*(metre-m); d/=np.linalg.norm(d); r=np.array([d[1],-d[0],0]); r/=np.linalg.norm(r)
    if level: d=np.array([-r[1],r[0],0.])
    u=np.cross(r,d); w=math.radians(yaw); return np.c_[np.stack([r*math.cos(w)-d*math.sin(w),d*math.cos(w)+r*math.sin(w),u],1),q+r*right+u*up]
def times(M,p): M=np.asarray(M,float); return np.asarray(p,float)@M[:,:3].T+M[:,3]                    # a point of the model in the valley
def both(M,N): M,N=np.asarray(M,float),np.asarray(N,float); return np.c_[M[:,:3]@N[:,:3],M[:,:3]@N[:,3]+M[:,3]]        # N seen from M
class Solid:
    """what one can stand on and walk into, much simpler than the model. Front sides look to where somebody can be"""
    def __init__(s): s.V=[]; s.F=[]; s.K=[]; s.n=0
    def add(s,v,f,kind): v=np.asarray(v,float).reshape(-1,3); f=np.asarray(f,int); f=np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]]) if f.shape[1]==4 else f; s.V.append(v); s.F.append(f+s.n); s.K.append(np.full(len(f),KINDS[kind])); s.n+=len(v); return s
    def box(s,lo,hi,kind,M=None):
        lo,hi=np.minimum(lo,hi),np.maximum(lo,hi); v=np.array([[(lo,hi)[i][0],(lo,hi)[j][1],(lo,hi)[k][2]] for k in(0,1) for j in(0,1) for i in(0,1)],float); v=v if M is None else times(M,v); return s.add(v,[[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]],kind)
    def quad(s,a,b,c,d,kind): return s.add([a,b,c,d],[[0,1,2,3]],kind)
    def grid(s,X,kind,flip=False): X=np.asarray(X,float); n,m=X.shape[:2]; r,c=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij'); a=(r*m+c).ravel(); q=np.stack([a,a+1,a+m+1,a+m],1); return s.add(X.reshape(-1,3),q[:,::-1] if flip else q,kind)
    def arrays(s): return dict(v=np.concatenate(s.V).astype(np.float32),f=np.concatenate(s.F).astype(np.uint32),k=np.concatenate(s.K).astype(np.uint8))
class Book:
    """what is written down about a library of the story"""
    def __init__(s,name): s.name='st_'+name; s.P={}; s.J=dict(models={},lamps=[],dry=[],both=[],lamp=[],pictures={}); s.S={}; s.T=[]; s.L=[]
    def model(s,name,what,places=(),solid=None,shape=None,**k):
        """a model and all its places. what: house wall road track tunnel rock thing (decides from how far it is drawn). solid: rock grass gravel asphalt stone wood metal mud, or nothing. shape: a Solid made by hand (needed for everything one can walk into). e, least: how coarse the automatic solid shape may be (metres), smallest piece that counts (metres)"""
        assert what in WHAT and (solid is None or solid in KINDS),(name,what,solid); q=np.asarray(places,float).reshape(-1,3,4); s.P['story/'+name]=q; s.J['models']['story/'+name]={'what':what,**({'solid':solid.upper()} if solid else {'solid':None}),**k}
        if shape is not None: s.S['story/'+name]=shape
    def lamp(s,p,d=(0,0,-1),colour=(1.,.78,.52),lumen=800.,reach=12.,cone=(70.,89.),size=.05,dark=0,name=None,on='world',when=None,gone=None):
        """a lamp at the point p that shines to d. cone: half angles in degrees where it begins to fade and where it ends; (0,0) shines all around. reach: metres; size: radius of what glows; dark=1: burns only in the dark. With when/gone ('light boathouse', 'used light_switch') or on (a vehicle) it needs a name and burns only then"""
        d=(np.asarray(d,float)/np.linalg.norm(d)).tolist(); cone=[math.radians(c) for c in cone]
        if not(when or gone or on!='world'): s.J['lamps'].append([*map(float,p),*d,*map(float,colour),float(lumen),float(reach),*cone,float(size),float(dark)]); return
        assert name,'a lamp that is switched needs a name'; w=lambda *v:' '.join('%.4f'%x for x in v); s.T.append('\n'.join(['lamp '+name,'  on '+on,'  at '+w(*map(float,p)),'  to '+w(*d),'  light '+w(*map(float,colour),float(lumen),float(reach),*cone,float(size),float(dark))]+['  %s %s'%(k,v) for k,v in(('when',when),('gone',gone)) if v]))
    def loop(s,name,sound,p,volume=1.,reach=20.,pitch=1.,on='world',when=None,gone=None):
        """a sound that goes on and on at one place (names: sounds/sounds.json, those that are loops)"""
        w=lambda *v:' '.join('%.4f'%x for x in v); s.T.append('\n'.join(['loop '+name,'  on '+on,'  at '+w(*map(float,p)),'  play %s '%sound+w(float(volume),float(reach),float(pitch))]+['  %s %s'%(k,v) for k,v in(('when',when),('gone',gone)) if v]))
    def slots(s,**k):
        """names of materials: dry = never rained on, both = thin sheets or things seen from behind, lamp = they glow"""
        for a,b in k.items(): s.J[a]+=[b] if isinstance(b,str) else list(b)
    def thing(s,name,model,M,on='world',slide=None,turn=None,when=None,gone=None,shown=None,sound=None,boxes=(),wet=()):
        """a part that moves or comes and goes. M: its place when closed, in the valley or in the vehicle `on`. slide: (dx,dy,dz,seconds) in its own axes; turn: (axis x,y,z, degrees, seconds) around its zero point; when: 'open rock_gate' or 'used door_wheel'; gone/shown: the same, it disappears or appears then; boxes: solid (x0,y0,z0,x1,y1,z1) in its own axes; wet: for a surface of water, the areas of the valley (x0,y0,x1,y1) in which people get wet below it"""
        M=np.asarray(M,float); r,f,u=M[:,0],M[:,1],M[:,2]; yaw=math.degrees(math.atan2(f[0],f[1])); pitch=math.degrees(math.asin(np.clip(f[2],-1,1))); q=at(0,0,0,yaw,pitch); roll=math.degrees(math.atan2(-(r@q[:,2]),r@q[:,0])); assert np.abs(at(*M[:,3],yaw,pitch,roll)-M).max()<1e-4,(name,'stands askew'); w=lambda *v:' '.join('%.4f'%x if isinstance(x,(float,np.floating)) else str(x) for x in v)
        s.T.append('\n'.join(['thing '+name,'  model story/'+model,'  on '+on,'  at '+w(*M[:,3].tolist(),yaw,pitch,roll)]+['  %s %s'%(k,w(*map(float,v))) for k,v in(('slide',slide),('turn',turn)) if v is not None]+['  %s %s'%(k,v) for k,v in(('when',when),('gone',gone),('shown',shown),('sound',sound)) if v]+['  box '+w(*map(float,b)) for b in boxes]+['  wet '+w(*map(float,b)) for b in wet])); s.J['models'].setdefault('story/'+model,{'what':'thing','solid':None})
    def spot(s,text): s.L.append(text)                                                # a line for story/places.txt, or a note about one that starts with #
    def write(s):
        os.makedirs(SO,exist_ok=True); f=PL+s.name; twin={m+'_glass':q for m,q in s.P.items() if os.path.exists(PK+m+'_glass.glm')}; q={k:v for k,v in {**s.P,**twin}.items() if len(v)}
        if q: np.savez(f+'.npz',**{k.replace('/','__'):v.astype(np.float32) for k,v in q.items()})
        elif os.path.exists(f+'.npz'): os.remove(f+'.npz')
        json.dump(s.J,open(f+'.json','w',encoding='utf-8'),indent=1); [np.savez(SO+m.replace('/','__')+'.npz',**S.arrays()) for m,S in s.S.items()]
        for e,t in(('.things','\n\n'.join(s.T)),('.places','\n'.join(s.L))): open(f+e,'w',encoding='utf-8').write(t+'\n' if t else '')
        print('PLACED',s.name,{k:len(v) for k,v in q.items()} if len(q)<14 else '%d models at %d places'%(len(q),sum(map(len,q.values()))),'lamps',len(s.J['lamps']),'solid shapes',len(s.S),'things',len(s.T),'spots',len(s.L))
def run(name,build,place):
    if bpy: reset(); build(); save(name)
    else: b=Book(name); place(b); b.write()
