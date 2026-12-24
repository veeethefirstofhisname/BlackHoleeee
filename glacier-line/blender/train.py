"""couples locomotive, coaches, driver and passengers on the curve"""
from lib import *
from layout import *
from mathutils import Vector,Matrix
import random,glob,os
LEFT=['p00','p02','p07','p10','p12','p05','p14','p17']; RIGHT=['p01','p04','p08','p09','p15','p06','p16','p13','p11']; WINDOW={'p13','p11','p05'}
FL=1.02; WB=[-6.40+i*1.60 for i in range(9)]; PP={}
def thin_skin(c):
    """light goes two millimetres into the skin, not three: noses and ears glow less"""
    for m in {m for o in c.all_objects if o.type=='MESH' for m in o.data.materials if m and m.node_tree and '_skin' in m.name}:
        for n in m.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED' and n.inputs['Subsurface Scale'].default_value>.0022: n.inputs['Subsurface Scale'].default_value=.0021
GLASS=dict(side_glass=(.745,.780,.755),roof_glass=(.500,.540,.545))
def neutral(c):
    """the panes are grey with a breath of green. The light passes them twice before people inside are seen from outside, so a strong tint would take the colour out of every face"""
    for m in {m for o in c.all_objects if o.type=='MESH' for m in o.data.materials if m and m.node_tree and m.name.split('.')[0] in GLASS}:
        for n in m.node_tree.nodes:
            if n.type=='BSDF_TRANSPARENT' and not n.inputs['Color'].is_linked: n.inputs['Color'].default_value=(*GLASS[m.name.split('.')[0]],1)
def get(path,name):
    k=(path,name)
    if k not in PP:
        with bpy.data.libraries.load(path,link=False) as (a,b): b.collections=[name]
        PP[k]=b.collections[0]
        if 'coach' in os.path.basename(path): neutral(PP[k])
        if '/pp/' in path or '/pt/' in path: thin_skin(PP[k]); from complexion import renew; renew(PP[k])          # real skin colours, see complexion.py
        if ('/pp/' in path or '/pt/' in path) and os.environ.get('EYES','new')!='old': from eyes import living; living(PP[k])                                   # clear eyes with natural lids, see eyes.py
    return PP[k]
LIVING=1
def person(n,near):
    n_=n+('' if near else 'f'); q=f"{os.environ.get('PPDIR',ROOT+'lib/pp')}/{n}.blend"; return get(q if os.path.exists(q) else f'{ROOT}lib/pp/{n}.blend',n_)
def inst(c,name,coll,parent=None,loc=(0,0,0),rz=0.):
    o=bpy.data.objects.new(name,None); o.instance_type='COLLECTION'; o.instance_collection=c; o.empty_display_size=.1; coll.objects.link(o); o.parent=parent; o.location=loc; o.rotation_euler=(0,0,rz); return o
def seat_plan(k):
    """who sits where in coach k: neighbours differ, people at the window look out"""
    r=random.Random(100+k*7); out=[]; last=[]
    for i in range(8):
        y0=-(WB[i]+.80)
        for sx in(-1,1):
            for f in(1,-1):
                used=[]
                for x in(1.005,.52):
                    if r.random()>(.80 if x>.9 else .52): continue
                    pool=LEFT if sx*f<0 else RIGHT; c=[q for q in pool if q not in last[-7:] and q not in used and (x>.9 or q not in WINDOW)]
                    if r.random()<.10 and x<.9: c=['p03']
                    if not c: continue
                    n=r.choice(c); used.append(n); last.append(n); out.append((n,(sx*x,y0-f*.545,FL),math.pi if f>0 else 0.))
    return out
def pose(d,h):
    """vehicle on two pivots at +h and -h of rail distance d"""
    a,b=rail(d+h)[0][0],rail(d-h)[0][0]; a=np.array([a[0],a[1]]); b=np.array([b[0],b[1]]); y=a-b; y/=np.linalg.norm(y); c=(a+b)/2; return Matrix.Translation((c[0],c[1],RZ))@Matrix(((y[1],y[0],0,0),(-y[0],y[1],0,0),(0,0,1,0),(0,0,0,1)))
def other_side(L,by):
    """seen from the left and in front, the mirror board hides the left hand seat. For such a view seat, console, wheel and gauges of the front cab go over to the right hand side, with the driver"""
    n=0
    for o in L.instance_collection.all_objects:
        if o.type!='MESH' or not o.name.startswith('loco_parts'): continue
        m=o.data; N=len(m.vertices); co=np.empty(N*3,np.float32); m.vertices.foreach_get('co',co); co=co.reshape(-1,3); lt,mi=np.empty((2,len(m.polygons)),np.int32); m.polygons.foreach_get('loop_total',lt); m.polygons.foreach_get('material_index',mi); vi=np.empty(len(m.loops),np.int32); m.loops.foreach_get('vertex_index',vi); pm=np.repeat(mi,lt)
        nm=[q.name.split('.')[0] if q else '' for q in m.materials]; of=lambda *w:np.isin(np.arange(N),vi[np.isin(pm,[i for i,q in enumerate(nm) if q in w])]); x,y,z=co.T; box=(x>-1.)&(x<.14)&(y>4.2)&(y<5.75)&(z>1.33)&(z<2.80); seat=of('driver_seat')&box|of('black_paint')&box&(y<4.70)&(z<1.80); rest=of('desk','chrome','paper','black_paint')&box&~seat; co[seat]+=np.float32([by[0],by[1],0]); co[rest]+=np.float32([by[0],0,0]); m.vertices.foreach_set('co',co.ravel()); m.update(); n+=int(seat.sum()+rest.sum())
    print('cab: seat and console on the right hand side, corners moved',n,flush=True); assert n>100
def train(d0=150.6,coaches=8,eye=None,near=26.,people=True,plan=None,crew=None,cab=None):
    C=bpy.data.collections.new('train'); bpy.context.scene.collection.children.link(C); L=inst(get(ROOT+'lib/loco.blend','loco'),'loco',C); L.matrix_world=pose(d0,3.10); V=[L]; eye=np.array(eye if eye is not None else (0,0,RZ+12))
    if cab: other_side(L,cab)
    bx,by=cab or(0.,0.)
    if people: inst(person('driver',True),'driver',C,L,(-.42+bx,4.62+by,1.398),math.pi)
    if people:                                                                       # soft fill in the cab, so the driver can be made out behind the glass
        li=bpy.data.lights.new('cabfill','AREA'); li.energy=5.; li.size=.45; li.color=(1.,.95,.88); lo=bpy.data.objects.new('cabfill',li); C.objects.link(lo); lo.parent=L; lo.location=(-.30+bx,5.75+by*.5,3.22); lo.rotation_euler=(Vector((-.42+bx,4.75+by,2.55))-lo.location).to_track_quat('-Z','Y').to_euler(); lo.visible_camera=False; lo.visible_glossy=False; lo.visible_transmission=False
    d=d0-6.45-9.45; n=0
    TB=sorted(glob.glob(ROOT+'lib/table.blend')); rt=random.Random(41); lt=[]
    for k in range(coaches):
        c=inst(get(ROOT+'lib/'+os.environ.get('COACH','coach.blend'),'coach'),f'coach{k}',C); M=pose(d,6.5); c.matrix_world=M; V.append(c); d-=18.9
        if people:
            on=crew is None or k in crew                                                 # crew: only these coaches have people in them, the others are out of sight
            for q,(who,p,rz) in enumerate((plan[k] if plan and k in plan else seat_plan(k)) if on else []): w=M@Vector(p); nr=np.linalg.norm(np.array(w)-eye)<near; inst(person(who,nr),f'c{k}_{q}_{who}',C,c,p,rz); n+=1
            if on and TB and np.linalg.norm(np.array(M.translation)-eye)<near+9: inst(get(TB[0],'wall'),f'c{k}_wall',C,c)
            for i in range(8 if TB else 0):                                          # laid tables where somebody sits
                for sx in(-1,1):
                    y0=-(WB[i]+.80); p=(sx*.80,y0,FL+.7392); sit=[a for a in(plan[k] if plan and k in plan else seat_plan(k)) if abs(a[1][1]-y0)<.7 and a[1][0]*sx>0]
                    if not sit or np.linalg.norm(np.array(M@Vector(p))-eye)>=near: continue
                    j=rt.choice([q for q in range(6) if q not in lt[-3:]]); lt.append(j); on and inst(get(TB[0],f'set{j}'),f'c{k}_table{i}_{sx}',C,c,p,0. if sx>0 else math.pi)
    print('TRAIN vehicles',len(V),'people',n,flush=True); return V
