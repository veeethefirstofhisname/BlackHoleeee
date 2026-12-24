import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from hair import *
from geo import Kit
from face import middle,marks,turned,spectacles,beard,armhair,hatband
from placket import placket,close_front
import traceback,cv2; from drape import drape,densify,finer,bridge,peaks,calm,edges_of,fabric
Zu=Vector((0,0,1))
def upd(): bpy.context.view_layer.update()
def turn(rig,b,q): pb=rig.pose.bones[b]; M=pb.matrix.copy(); h=M.to_translation(); pb.matrix=Matrix.Translation(h)@q.to_matrix().to_4x4()@Matrix.Translation(-h)@M; upd()
def aim(rig,b,d,end=None): B=rig.pose.bones; c=(B[end or b].tail-B[b].head).normalized(); turn(rig,b,c.rotation_difference(Vector(d).normalized()))
def rot(rig,b,ax,a): turn(rig,b,Quaternion(Vector(ax).normalized(),a))
ARM={'lap':((.20,-.26,-1),(-.40,-.90,-.16),(-.42,-.90,-.22),(0,.1,-1),.45),'knee':((.16,-.42,-1),(-.05,-.97,-.20),(-.05,-.95,-.32),(0,0,-1),.30),'table':((.24,-.60,-.80),(-.34,-.94,.10),(-.35,-.93,-.04),(0,0,-1),.35),'phone':((.12,-.36,-.95),(-.34,-.66,.64),(-.30,-.62,.70),(-.2,.75,.55),.75),'photo':((.42,-.72,-.52),(-.52,-.30,.86),(-.50,-.35,.80),(-.6,.5,.1),.85),'point':((.80,-.62,.02),(.82,-.58,.16),(.82,-.58,.12),(.0,.1,-1),.15),'up':((.6, -.7, .3), (.5, -.64, .6), (.5, -.62, .62), (.0, .1, -1), .15),'hang':((.15,.03,-1),(.05,-.20,-1),(.0,-.18,-1),(-1,.1,0),.38),'fwd':((.12,-.42,-.95),(.02,-.62,-.80),(.0,-.5,-.86),(-1,0,0),.38),'back':((.13,.40,-.95),(.08,.14,-1),(.05,.05,-1),(-1,0,0),.38),'hip':((.62,.25,-.80),(-.55,-.55,-.55),(-.6,-.2,-.7),(-.5,.8,0),.5),'desk':((.20,-.52,-.84),(-.10,-.97,.12),(-.12,-.96,-.10),(0,0,-1),.55),'strap':((.22,-.30,-.95),(-.52,-.25,.86),(-.62,-.05,.78),(0,1,0),.95),'pole':((.20,-.30,-1),(.10,-.92,.05),(.05,-.85,-.10),(-1,.0,-.1),1.1)}
def arm(rig,s,name,r):
    x=1 if s=='L' else -1; u,l,h,pn,cu=ARM[name]; j=lambda v:(v[0]*x+r.gauss(0,.035),v[1]+r.gauss(0,.035),v[2]+r.gauss(0,.03)); B=rig.pose.bones
    aim(rig,'upperarm01.'+s,j(u),'upperarm02.'+s); aim(rig,'lowerarm01.'+s,j(l),'lowerarm02.'+s); aim(rig,'wrist.'+s,j(h),'metacarpal2.'+s)
    ax=(B['metacarpal2.'+s].tail-B['wrist.'+s].head).normalized(); ac=(B['metacarpal1.'+s].tail-B['metacarpal4.'+s].tail).normalized(); pal=(ax.cross(ac) if s=='L' else ac.cross(ax)).normalized(); want=Vector((pn[0]*x,pn[1],pn[2])); want=want-ax*want.dot(ax); an=math.atan2(ax.dot(pal.cross(want)),pal.dot(want)); an=max(-1.9,min(1.9,an))
    rot(rig,'lowerarm02.'+s,ax,an*.55); ax=(B['metacarpal2.'+s].tail-B['wrist.'+s].head).normalized(); rot(rig,'wrist.'+s,ax,an*.45)
    ax=(B['metacarpal2.'+s].tail-B['wrist.'+s].head).normalized(); ac=(B['metacarpal1.'+s].tail-B['metacarpal4.'+s].tail).normalized(); pal=(ax.cross(ac) if s=='L' else ac.cross(ax)).normalized()
    for f in range(2,6):
        for k,w in((1,.55),(2,.85),(3,.6)): b=f'finger{f}-{k}.{s}'; d=(B[b].tail-B[b].head).normalized(); a=d.cross(pal).normalized(); rot(rig,b,a,cu*w*(1+.12*(f-3))+r.gauss(0,.05))
    b=f'finger1-2.{s}'; d=(B[b].tail-B[b].head).normalized(); rot(rig,b,d.cross(pal).normalized(),cu*.35)
from mathutils.bvhtree import BVHTree
def bvh_of(objs):
    V,P,n=[],[],0
    for o in objs:
        me=o.data; v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); V+=[tuple(q) for q in v.reshape(-1,3)]; P+=[tuple(i+n for i in p.vertices) for p in me.polygons]; n+=len(me.vertices)
    return BVHTree.FromPolygons(V,P)
def frame(rig,s):
    B=rig.pose.bones; W=B['wrist.'+s].head; a=((B['metacarpal2.'+s].tail+B['metacarpal3.'+s].tail)/2-W).normalized(); c=(B['metacarpal1.'+s].tail-B['metacarpal4.'+s].tail).normalized(); p=(a.cross(c) if s=='L' else c.cross(a)).normalized(); return a,p
def reach(rig,s,T,hint):
    """two-bone solve: the wrist lands exactly on T, the elbow points toward hint"""
    B=rig.pose.bones; S=B['upperarm01.'+s].head.copy(); E=B['lowerarm01.'+s].head.copy(); W=B['wrist.'+s].head.copy(); T=Vector(T); a=(E-S).length; b=(W-E).length; hx0=(E-S).cross(W-E); d=max(min((T-S).length,(a+b)*.997),abs(a-b)*1.05); u=(T-S).normalized(); x=(a*a-b*b+d*d)/(2*d); h=math.sqrt(max(a*a-x*x,0)); w=Vector(hint); w=(w-u*w.dot(u)).normalized(); E2=S+u*x+w*h; T2=S+u*d
    q=(E-S).rotation_difference(E2-S); turn(rig,'upperarm01.'+s,q)
    if hx0.length>1e-4:   # keep the elbow hinge in the plane of the bend
        h0=q@hx0.normalized(); h1=(E2-S).cross(T2-E2).normalized(); ax=(E2-S).normalized(); an=math.atan2(ax.dot(h0.cross(h1)),h0.dot(h1)); an=max(-1.6,min(1.6,an)); rot(rig,'upperarm01.'+s,ax,an*.4); rot(rig,'upperarm02.'+s,ax,an*.6)
    E=B['lowerarm01.'+s].head.copy(); W=B['wrist.'+s].head.copy(); turn(rig,'lowerarm01.'+s,(W-E).rotation_difference(T2-E)); return (T2-T).length
def orient(rig,s,ax,pal):
    B=rig.pose.bones; ax=Vector(ax).normalized(); pal=Vector(pal); pal=(pal-ax*pal.dot(ax)).normalized()
    def need():
        a,p=frame(rig,s); F0=Matrix((a,p,a.cross(p))).transposed(); F1=Matrix((ax,pal,ax.cross(pal))).transposed(); return (F1@F0.transposed()).to_quaternion()
    q=need(); f=(B['wrist.'+s].head-B['lowerarm01.'+s].head).normalized(); v=Vector((q.x,q.y,q.z)).dot(f); tw=2*math.atan2(v,q.w); tw=(tw+math.pi)%(2*math.pi)-math.pi; tw=max(-1.7,min(1.7,tw)); rot(rig,'lowerarm02.'+s,f,tw*.55); q=need(); turn(rig,'wrist.'+s,q); return math.degrees(q.angle if q.angle<math.pi else 2*math.pi-q.angle)
def fingers(rig,s,c,r,thumb=.25,index=None,close=.7):
    B=rig.pose.bones; ax,pal=frame(rig,s)
    for f in range(2,6):
        b=f'finger{f}-1.{s}'; d=(B[b].tail-B[b].head).normalized(); d=(d-pal*d.dot(pal)).normalized(); an=math.atan2(pal.dot(d.cross(ax)),d.dot(ax)); rot(rig,b,pal,an*close)
        cc=index if(index is not None and f==2) else c*(1+.13*(f-3))
        for k,w in((1,.60),(2,.90),(3,.60)): b=f'finger{f}-{k}.{s}'; d=(B[b].tail-B[b].head).normalized(); rot(rig,b,d.cross(pal).normalized(),cc*w+r.gauss(0,.04))
    for k,w in((1,.35),(2,.5),(3,.6)): b=f'finger1-{k}.{s}'; d=(B[b].tail-B[b].head).normalized(); rot(rig,b,d.cross(pal).normalized(),thumb*w)
    b=f'finger1-1.{s}'; d=(B[b].tail-B[b].head).normalized(); an=math.atan2(pal.dot(d.cross(ax)),d.dot(ax)); rot(rig,b,pal,an*.45)
def place(rig,s,T,ax,pal,c,r,hint,**k): e=reach(rig,s,T,hint); w=orient(rig,s,ax,pal); fingers(rig,s,c,r,**k); return e,w
TABLE=.739
def seated_arms(rig,r,L,R,ctx):
    """ctx: lower body surface, shift into seat coordinates, eye position"""
    B=rig.pose.bones; tree,sh,eye=ctx['tree'],ctx['sh'],ctx['eye']; j=lambda a: r.uniform(-a,a); rep=[]
    def top(x,y): h=tree.ray_cast(Vector((x,y,2.)),Vector((0,0,-1.)))[0]; return h.z if h else None
    def both(a): return L==a and R==a
    seat=lambda p: Vector(p)-Vector(sh); o=ctx['pr']
    if both('clasp'):
        hp=(B['upperleg01.L'].head+B['upperleg01.R'].head)/2; kn=(B['lowerleg01.L'].head+B['lowerleg01.R'].head)/2; y=hp.y+(kn.y-hp.y)*(.40+j(.05)); z=max([top(hp.x+q,y) or 0 for q in(-.09,-.05,.05,.09)]); lo=r.choice('LR'); hi='R' if lo=='L' else 'L'
        for s,dz,yy in((lo,.040,0),(hi,.066,-.018)): x=1 if s=='L' else -1; rep.append(place(rig,s,(hp.x+x*(.082+j(.01)),y+.035+yy,z+dz),(-x*.80,-.60,-.10),(-x*.05,.10,-1),.42,r,(x*.75,.45,-.55),thumb=.2))
        return rep
    if both('tclasp'):
        for s,dz,yy in(('R',.036,0),('L',.060,-.02)): x=1 if s=='L' else -1; rep.append(place(rig,s,seat((x*.105,-.44+yy+j(.02),TABLE+dz)),(-x*.86,-.50,-.05),(0,.05,-1),.45,r,(x*.85,.2,-.5),thumb=.2))
        return rep
    if both('phone') or both('map'):
        m=both('map'); dn=.86 if m else .98; g=Vector((0,-math.cos(dn),-math.sin(dn))); C=eye+g*(.43 if m else .37); up=Vector((0,-math.sin(dn),math.cos(dn))); face=-g; wd=.155 if m else .036; o['C']=C; o['R']=(Vector((1,0,0)),up,face); o['kind']='map' if m else 'phone'
        for s in 'LR': x=1 if s=='L' else -1; ax=(up*.78+Vector((-x*.52,0,0))-face*.10).normalized(); pal=(face*.80+Vector((-x*.60,0,0))).normalized(); T=C+Vector((x*wd,0,0))-ax*.085-face*.022-up*.035; rep.append(place(rig,s,T,ax,pal,.62,r,(x*.55,.25,-.85),thumb=.55))
        return rep
    if both('photo'):
        ya=ctx['yaw']; f=Vector((math.sin(ya),-math.cos(ya),0)); sd=Vector((math.cos(ya),math.sin(ya),0)); C=eye+f*.115+Vector((0,0,-.012)); o['C']=C; o['R']=(sd,Vector((0,0,1)),-f); o['kind']='camera'; U=Vector((0,0,1))
        rep.append(place(rig,'R',C-sd*.100-U*.075-f*.030,(f*.40+U*.86+sd*.18),(sd*.9+f*.35),.80,r,(-.55,.1,-.9),thumb=.5)); rep.append(place(rig,'L',C+sd*.055-U*.125-f*.02,(f*.72+U*.55-sd*.42),(U*.75-f*.30-sd*.5),.75,r,(.45,-.1,-.9),thumb=.35)); return rep
    for s,m in(('L',L),('R',R)):
        x=1 if s=='L' else -1; H,K=B['upperleg01.'+s].head,B['lowerleg01.'+s].head
        if m in('lap','knee'):
            t=(.47 if m=='lap' else .72)+j(.04); P=H.lerp(K,t); P.x-=x*(.012+j(.01)); u=(K-H); u.z=0; u.normalize(); u=(u+Vector((-x*(.18+j(.08)),0,0))).normalized(); z0=top(P.x,P.y) or P.z+.08; Q=P+u*.085; zq=top(Q.x,Q.y) or z0; Q2=P+u*.17; z2=top(Q2.x,Q2.y) or zq-.03; w=Vector((P.x,P.y,z0+.046)); q=Vector((Q.x,Q.y,max(zq,.5*(z0+z2))+.030)); rep.append(place(rig,s,w,q-w,(-x*.12,0,-1),.24+.5*max(0,zq-z2-.01)/.05*.4,r,(x*.62,.55,-.5),thumb=.15))
        elif m=='table': rep.append(place(rig,s,seat((x*(.155+j(.015)),-.415+j(.03),TABLE+.036)),(-x*(.42+j(.12)),-.9,-.06),(-x*.10,0,-1),.30,r,(x*.80,.25,-.55),thumb=.18))
        elif m=='cup': c=seat((x*.075,ctx.get('cupy',-.50),TABLE)); o['cup']=c; rep.append(place(rig,s,c+Vector((x*.062,.082,.050)),(-x*.22,-.96,.02),(-x*.98,-.18,0),.86,r,(x*.75,.3,-.6),thumb=.55))
        elif m=='phone': g=Vector((x*.10,-.60,-.79)).normalized(); C=eye+g*.36; face=-g; up=(Vector((0,0,1))-face*face.z).normalized(); sd=up.cross(face); o['C']=C; o['R']=(up.cross(face)*1.,up,face); o['kind']='phone'; ax=(up*.90+Vector((-x*.30,0,0))-face*.05).normalized(); rep.append(place(rig,s,C-ax*.098-face*.030+Vector((x*.012,0,0)),ax,(face+Vector((-x*.25,0,0))),.60,r,(x*.55,.25,-.85),thumb=.55))
        elif m=='point': S=B['upperarm01.'+s].head; d=Vector((x*.42,-.90,.12+j(.05))).normalized(); T=S+Vector((x*(.075+j(.01)),-.385,-.06)); rep.append(place(rig,s,T,d,(0,.1,-1),1.25,r,(x*.5,.2,-1),index=.06,thumb=.7))
    return rep
def head(rig,yaw,pitch,roll):
    for b,w in(('neck01',.15),('neck02',.2),('neck03',.2),('head',.45)): rot(rig,b,(0,0,1),yaw*w); f=Vector((math.sin(yaw*.6),-math.cos(yaw*.6),0)); rot(rig,b,f.cross(Zu),pitch*w); rot(rig,b,f,roll*w)
def eyes(rig,yaw,pitch):
    for s in 'LR': rot(rig,'eye.'+s,(0,0,1),yaw); rot(rig,'eye.'+s,(1,0,0),-pitch)
def sit(rig,r,lean=.24,spread=.13,armL='lap',armR='lap',yaw=0,pitch=0,roll=0,ey=0,cross=False,hz=.565,twist=0,H=0.,ctx=None):
    B=rig.pose.bones; rot(rig,'root',(1,0,0),-.10); hip=(B['upperleg01.L'].head.z+B['upperleg01.R'].head.z)/2; off=hz-hip
    for b,w in(('spine05',.35),('spine04',.35),('spine03',.3)): rot(rig,b,(1,0,0),-lean*w*.75); rot(rig,b,(0,0,1),twist*w)
    for b in('spine02','spine01'): rot(rig,b,(1,0,0),.10)
    for s,x in(('L',1),('R',-1)):
        up=.05 if not(cross and s=='L') else .42; sh=(B['lowerleg02.'+s].tail-B['lowerleg01.'+s].head).length; tl=(B['upperleg02.'+s].tail-B['upperleg01.'+s].head).length
        if not(cross and s=='L'): up=max(min((sh*.985+.085+H-(B['upperleg01.'+s].head.z+off))/tl,.05),-.38)
        sx=spread*x if not(cross and s=='L') else -.16; aim(rig,'upperleg01.'+s,(sx+r.gauss(0,.02),-1,up),'upperleg02.'+s); kz=B['lowerleg01.'+s].head.z+off; sh=(B['lowerleg02.'+s].tail-B['lowerleg01.'+s].head).length; an=.085+H
        if cross and s=='L': d=(-.10,-.42,-.92)
        else: c=max(min((kz-an)/sh,.998),.3); sn=math.sqrt(1-c*c)*(1 if r.random()<.75 else -1); d=(0,-sn,-c)
        aim(rig,'lowerleg01.'+s,d,'lowerleg02.'+s); aim(rig,'foot.'+s,(.12*x,-1,-.30 if not(cross and s=='L') else -.62))
    for b in('neck01','neck02'): rot(rig,b,(1,0,0),lean*.32)
    head(rig,yaw,pitch,roll); eyes(rig,ey,0); full=whole(ctx['body']); me=full.data; v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); hp=(np.array(B['upperleg01.L'].head)+np.array(B['upperleg01.R'].head))/2
    k=(np.abs(v[:,0]-hp[0])<.17)&(np.abs(v[:,1]-hp[1])<.13); dz=.462-v[k,2].min(); k=(np.abs(v[:,0]-hp[0])<.12)&(v[:,2]+dz>.62)&(v[:,2]+dz<1.0); dy=.165-v[k,1].max(); sh=(-hp[0],dy,dz); ctx.update(sh=sh,tree=bvh_of([full]),eye=(B['eye.L'].head+B['eye.R'].head)/2,yaw=yaw+ey,pr={}); bpy.data.objects.remove(full,do_unlink=True)
    if armL=='desk': arm(rig,'L',armL,r); arm(rig,'R',armR,r); rep=[]
    else: rep=seated_arms(rig,r,armL,armR,ctx)
    ctx['rep']=rep
def stand(rig,r,kind='stand',armL='hang',armR='hang',yaw=0,pitch=0,roll=0,ey=0,lean=0):
    legs={'plain':(((.03,0,-1),(0,.03,-1),(.10,-1,-.32)),((-.03,0,-1),(0,.03,-1),(-.10,-1,-.32))),'stand':(((.06,-.02,-1),(.02,.03,-1),(.18,-1,-.32)),((-.09,-.05,-1),(-.03,.05,-1),(-.30,-1,-.32))),'walk':(((.05,.30,-1),(.03,.52,-1),(.05,-.55,-1)),((-.04,-.48,-1),(-.02,-.16,-1),(-.08,-1,-.18))),'step':(((.05,-.62,-1),(.03,.10,-1),(.05,-1,-.30)),((-.05,.12,-1),(-.03,.22,-1),(-.12,-1,-.45)))}[kind]
    for (s,(u,l,f)) in zip('LR',legs): aim(rig,'upperleg01.'+s,u,'upperleg02.'+s); aim(rig,'lowerleg01.'+s,l,'lowerleg02.'+s); aim(rig,'foot.'+s,f)
    for b in('spine05','spine04','spine03'): rot(rig,b,(1,0,0),lean/3)
    arm(rig,'L',armL,r); arm(rig,'R',armR,r); head(rig,yaw,pitch,roll); eyes(rig,ey,0)
def delogo(o):
    """take the printed emblem off the shirt picture"""
    p=mhmat('clothes',o.name.split('.',1)[1].split('.')[0])['d']; q=ROOT+'assets/plain_'+os.path.basename(p)
    if not os.path.exists(q):
        im=cv2.imread(p,cv2.IMREAD_UNCHANGED); b=im[...,:3].astype(int); m=((b[...,2]>b[...,0]+6)|((b.min(-1)>150)&(b[...,0]-b[...,2]<60))).astype(np.uint8); m=cv2.dilate(m,np.ones((9,9),np.uint8)); im[...,:3]=cv2.inpaint(im[...,:3],m,7,cv2.INPAINT_TELEA); cv2.imwrite(q,im)
def freeze(o,name,coll,dg):
    e=o.evaluated_get(dg); me=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg); me.transform(e.matrix_world); me.materials.clear(); [me.materials.append(m) for m in o.data.materials]; n=bpy.data.objects.new(name,me); coll.objects.link(n); return n
def whole(o):
    """posed body without the cut-outs under clothing"""
    st=[(m,m.show_viewport) for m in o.modifiers]
    for m in o.modifiers: m.show_viewport=not(m.type=='MASK' and m.name!='Hide helpers')
    upd(); dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); me=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg); me.transform(e.matrix_world); q=bpy.data.objects.new('whole',me)
    for m,v in st: m.show_viewport=v
    upd(); return q
def cov(o): v=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',v); return v.reshape(-1,3)
def push(v,tree,off):
    for i,p in enumerate(v):
        l,n,_,d=tree.find_nearest(Vector(p),.12)
        if l is None: continue
        q=(Vector(p)-l).dot(n)
        if q<off: v[i]=p+np.array(n)*(off-q)
    return v
def loosen(o,tree,it,off):
    """fabric hangs across hollows instead of clinging, and never goes through the body"""
    me=o.data; v=cov(o); n=len(v); e=np.empty(len(me.edges)*2,np.int64); me.edges.foreach_get('vertices',e); e=e.reshape(-1,2); lp=np.empty(len(me.loops),np.int64); me.loops.foreach_get('edge_index',lp); bd=np.bincount(lp,minlength=len(e))<2; fix=np.zeros(n,bool); fix[e[bd].ravel()]=True; dg=np.bincount(e.ravel(),minlength=n)[:,None]
    for rnd in range(3):
        for _ in range(it): a=np.zeros((n,3)); np.add.at(a,e[:,0],v[e[:,1]]); np.add.at(a,e[:,1],v[e[:,0]]); w=v+(a/np.maximum(dg,1)-v)*.55; v=np.where(fix[:,None],v,w)
        v=push(v,tree,off)
    me.vertices.foreach_set('co',v.ravel()); me.update()
def covered(o,G,dg,rig):
    """skin under clothing, found with the person standing in the rest pose"""
    b=whole(o); me=b.data; v=cov(b); nn=np.empty(len(v)*3); me.vertices.foreach_get('normal',nn); nn=nn.reshape(-1,3); hit=np.zeros(len(v),bool); bn=rig.data.bones; hx=abs(bn['wrist.L'].head_local.x)-.012; hz=bn['neck01'].head_local.z-.01; ok=(np.abs(v[:,0])<hx)&(v[:,2]<hz)
    dg=bpy.context.evaluated_depsgraph_get()
    for c,k,_ in G:
        if 'fedora' in k or 'cap' in k: continue
        f=freeze(c,'r',bpy.context.scene.collection,dg); tr=bvh_of([f]); far=.045 if('suit01' in k and 'female' in k) or 'toigo_female_suit' in k else .10
        for i in np.nonzero(ok&~hit)[0]:
            if tr.ray_cast(Vector(v[i]-nn[i]*.022),Vector(nn[i]),far)[0] is not None: hit[i]=True
        bpy.data.objects.remove(f,do_unlink=True)
    fg={g.index for g in o.vertex_groups if g.name.startswith(('finger','metacarpal'))}                                   # the thumb hangs beside the wrist when the arms hang down: it belongs to the hand all the same
    for i in np.nonzero(ok&(np.abs(v[:,0])>hx-.09))[0]:
        if sum(g.weight for g in me.vertices[i].groups if g.group in fg)>.35: ok[i]=False
    covered.free=ok.astype(np.float32)                                    # hands and head never count as covered
    e=np.empty(len(me.edges)*2,np.int64); me.edges.foreach_get('vertices',e); e=e.reshape(-1,2)
    for _ in range(2): bad=~hit; q=hit.copy(); q[e[bad[e[:,0]],1]]=False; q[e[bad[e[:,1]],0]]=False; hit=q
    bpy.data.objects.remove(b,do_unlink=True); return hit
def tuck(b,gar,reach=.018,over=.018):
    """skin lying on or just above fabric goes under it: sock tops grip the leg, no shoulder shows through"""
    me=b.data; v=cov(b); n=len(v); nn=np.empty(n*3); me.vertices.foreach_get('normal',nn); nn=nn.reshape(-1,3); fr=np.empty(n,np.float32); me.attributes['free'].data.foreach_get('value',fr); c=0
    for g in gar:
        tr=bvh_of([g]); w=cov(g); lo,hi=w.min(0)-.02,w.max(0)+.02
        for i in np.nonzero((fr>.99)&(v>lo).all(1)&(v<hi).all(1))[0]:
            p=Vector(v[i]); l,m,_,d=tr.find_nearest(p,reach)
            if l is None or m.dot(Vector(nn[i]))<(.3 if reach<.02 else -.2): continue
            s=(p-l).dot(m)
            if -.0018<s<over and (p-l-m*s).length<.0045: v[i]=l-m*.0022; c+=1
    me.vertices.foreach_set('co',v.ravel()); me.update(); return c
def cut_skin(b,hit,col=(.035,.036,.04)):
    """leave out the covered skin of arms and legs. the trunk below the collar always stays closed: it wears an underlayer and lies a little deeper under the clothes"""
    me=b.data; n=len(me.vertices); tk=np.empty(n,np.float32); me.attributes['trunk'].data.foreach_get('value',tk); nn=np.empty(n*3); me.vertices.foreach_get('normal',nn); v=cov(b); deep=hit&(tk>.02); v[deep]-=nn.reshape(-1,3)[deep]*.006; me.vertices.foreach_set('co',v.ravel()); hit=hit&~deep
    me.materials.append(plain('underlayer',col,.9,bump=.2,scale=900.)); underlayer(me)
    import bmesh; bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[bm.verts[i] for i in np.nonzero(hit)[0]],context='VERTS'); bm.to_mesh(me); bm.free(); return int(hit.sum()),n
def underlayer(me):
    """every face of the trunk gets the underlayer, never the skin; run again after each change of the mesh"""
    n=len(me.vertices); tk=np.empty(n,np.float32); me.attributes['trunk'].data.foreach_get('value',tk); ls=np.empty(len(me.polygons),np.int64); me.polygons.foreach_get('loop_start',ls); lv=np.empty(len(me.loops),np.int64); me.loops.foreach_get('vertex_index',lv); mi=(np.maximum.reduceat(tk[lv],ls)>.02).astype(np.int32); me.polygons.foreach_set('material_index',mi); me.update(); return int(mi.sum())
def sticks_out(b,gar,by=.0015,reach=.03):
    """points of the underlayer that lie in front of the cloth nearest to them: how many, and how far at most (mm)"""
    me=b.data; n=len(me.vertices); mi=np.empty(len(me.polygons),np.int32); me.polygons.foreach_get('material_index',mi); ls=np.empty(len(me.polygons),np.int64); lt=np.empty(len(me.polygons),np.int64); me.polygons.foreach_get('loop_start',ls); me.polygons.foreach_get('loop_total',lt); lv=np.empty(len(me.loops),np.int64); me.loops.foreach_get('vertex_index',lv)
    k=np.zeros(n,bool); k[lv[np.repeat(mi==1,lt)]]=True; k2=np.zeros(n,bool); k2[lv[np.repeat(mi!=1,lt)]]=True; k&=~k2; v=cov(b); nn=np.empty(n*3); me.vertices.foreach_get('normal',nn); nn=nn.reshape(-1,3); T=[bvh_of([g]) for g in gar]; c=0; far=0.
    for i in np.nonzero(k)[0]:
        p=Vector(v[i]); q=min(((t.find_nearest(p,reach)) for t in T),key=lambda r:r[3] if r[3] is not None else 9.)
        if q[0] is None: continue
        d=p-q[0]; s=d.dot(q[1])
        if s>by and s>.8*q[3] and q[1].dot(Vector(nn[i]))>.2: c+=1; far=max(far,s)          # straight above the cloth, not beside its edge
    return c,round(far*1000,1)
KNOT={'ponytail01':(.494,.581)}          # hair combed back to this point of its picture
UNDER={'p07':(.76,.78,.81),'p00':(.70,.71,.72),'p01':(.44,.53,.66),'p10':(.45,.26,.08),'s00':(.46,.40,.29),'s01':(.22,.23,.25),'s02':(.21,.32,.47),'s06':(.72,.72,.70),'p12':(.76,.78,.81),'p17':(.05,.05,.055),'driver':(.70,.71,.72),'p15':(.70,.71,.72),'p04':(.17,.045,.030),'p08':(.030,.055,.066)}          # colour of what is worn underneath
LOOSE={'toigo_fisherman_sweater':(16,.012),'female_casualsuit01':(9,.006),'male_casualsuit02':(6,.005),'toigo_basic_tucked_t-shirt':(14,.008),'namuhekam_male_polo_shirt':(4,.005),'toigo_wool_pants':(3,.006),'cortu_cargo_pants':(2,.005),'female_elegantsuit01':(7,.006),'toigo_female_suit':(2,.004)}
# name: gender, age, race(af,cau,as), weight, height, muscle, face seed, smile, skin, tint, hair, melanin, red, grey, length, lift, eyes, brow, clothes [(asset, settings)], pose
S=lambda **k:k
# spectacles and beards
FACE={'p02':S(specs='round'),'p08':S(specs='thin'),'p17':S(specs='square',beard=.0022,hairs=15000),'p01':S(specs='thin'),'p14':S(beard=.011,hairs=13000),'p09':S(beard=.0014,hairs=17000),'p12':S(beard=.0008,hairs=11000),'driver':S(beard=.0016,hairs=14000),'p15':S(beard=.0095,hairs=5200,only=True),'p10':S(beard=.0013,hairs=13000)}
FINE={'p09':52000,'p12':42000,'p00':42000,'p04':36000,'p10':34000,'p02':36000,'p08':36000}          # close to the camera: more and finer hair, as thick as it grows
TWEAK={'p09':{'nose/nose-volume-incr':.05,'nose/nose-scale-horiz-decr':.15}}                       # single features set by hand
def hat_arm(cl): return not any('polo' in c or 't-shirt' in c for c,_ in cl)                       # long sleeves cover the arms
def SPEC(style):
    import skin
    return [steel_('specs_metal') if style in('round','thin') else plain('specs_horn',(.035,.016,.009),.22,coat=.6),skin.pane('specs_glass',(.985,.99,.985),.34,film=.0)]
T0=(.80,.68,.63); T1=(.84,.70,.62); TA=(.86,.72,.60); TD=(.95,.88,.82)
CAST={
'p00':(.02,.56,(0,1,0),.45,.50,.45,3,.55,'young_caucasian_female',T0,'ponytail01',.62,.35,0,.13,.003,'brownlight','eyebrow010',[('female_elegantsuit01',S(tex='p00b',pat='stripe',ink=(.085,.17,.38))),('shoes01',{})],S(armL='clasp',armR='clasp',yaw=.75,pitch=-.05,ey=.18)),
'p01':(.98,.80,(0,1,0),.62,.55,.50,11,.40,'old_caucasian_male',T1,'short02',.72,.15,.6,.045,.008,'blue','eyebrow006',[('male_casualsuit05',S(tex='p01b')),('shoes02',{})],S(armL='lap',armR='table',yaw=-.55,pitch=.02,ey=-.12)),
'p02':(.03,.80,(0,1,0),.60,.40,.40,21,.55,'old_caucasian_female',T1,'toigo_curled_under_bob',.12,.1,.7,.12,.004,'grey','eyebrow002',[('toigo_fisherman_sweater',S(col=(.055,.12,.13),k=.92)),('toigo_wool_pants',{}),('shoes04',{})],S(armL='lap',armR='lap',yaw=.45,pitch=-.08,ey=.1)),
'p03':(.02,.50,(0,.1,.9),.42,.42,.42,33,.30,'young_asian_female',TA,'long01',1.0,.1,0,.16,.003,'brown','eyebrow009',[('female_casualsuit01',S(tex='p03')),('shoes05',{})],S(armL='phone',armR='phone',yaw=0.0,pitch=-.38,ey=0)),
'p04':(.02,.60,(1,0,0),.55,.50,.45,41,.40,'middleage_african_female',TD,'afro01',1.0,.1,0,.05,.010,'brown','eyebrow010',[('female_elegantsuit01',S(tex='p04')),('shoes03',{})],S(armL='clasp',armR='clasp',yaw=-.65,pitch=-.03,ey=-.15)),
'p05':(.02,.54,(.15,.45,.4),.45,.45,.42,52,.45,'cutoff3d_indian_female_skin',TA,'braid01',1.0,.2,0,.15,.003,'brown','eyebrow008',[('toigo_fisherman_sweater',S(col=(.42,.21,.035),k=.92)),('cortu_cargo_pants',{}),('shoes06',{})],S(armL='map',armR='map',yaw=.20,pitch=-.12,ey=.05)),
'p06':(.02,.47,(0,1,0),.44,.58,.45,63,.45,'young_caucasian_female2',T0,'toigo_blunt_bob',.19,.42,0,.145,.0075,'lightblue','eyebrow001',[('toigo_fisherman_sweater',S(col=(.52,.47,.38),k=.95)),('toigo_wool_pants',{}),('shoes05',{})],S(armL='lap',armR='phone',yaw=-.15,pitch=-.30,ey=0)),
'p07':(.02,.68,(0,.6,.4),.50,.48,.42,72,.45,'onlytheghosts_middle_aged_eurasian_female',T0,'toigo_inverted_bob',.80,.25,.1,.13,.003,'brown','eyebrow007',[('toigo_female_suit',S(hue=.5,sat=.6,val=1.4)),('shoes03',{})],S(armL='clasp',armR='clasp',yaw=.85,pitch=-.02,ey=.2)),
'p08':(.02,.86,(0,1,0),.58,.38,.38,81,.40,'old_caucasian_female',T1,'rehmanpolanski_hair_bun_brown',.10,.1,.8,.10,.003,'blue','eyebrow003',[('female_elegantsuit01',S(flat=True,col=(.075,.14,.17),pat='floral')),('shoes04',{})],S(armL='clasp',armR='clasp',yaw=-.30,pitch=-.05,ey=-.1)),
'p09':(.98,.52,(0,1,0),.50,.62,.58,91,.50,'young_caucasian_male',T0,'short01',.60,.4,0,.04,.009,'green','eyebrow011',[('namuhekam_male_polo_shirt',S(col=(.02,.05,.13),k=.9)),('cortu_cargo_pants',{}),('shoes05',{})],S(armL='tclasp',armR='tclasp',yaw=-.80,pitch=-.05,ey=-.2)),
'p10':(.98,.60,(1,0,0),.55,.58,.60,101,.60,'mindfront_skin_male_african_middleage',TD,'afro01',1.0,.05,0,.018,.004,'brown','eyebrow012',[('male_casualsuit03',S(tex='p10')),('shoes01',{})],S(armL='lap',armR='lap',yaw=.40,pitch=.0,ey=.1)),
'p11':(.98,.55,(0,.05,.95),.48,.50,.52,112,.25,'young_asian_male',TA,'short04',1.0,.05,0,.04,.009,'brown','eyebrow005',[('male_casualsuit02',S(tex='p11')),('shoes06',{})],S(armL='photo',armR='photo',yaw=-.9,pitch=.05,ey=0)),
'p12':(.98,.70,(0,1,0),.72,.52,.50,121,.50,'middleage_caucasian_male',T0,'short02',.55,.3,.35,.04,.006,'bluegreen','eyebrow006',[('toigo_male_suit_3',S(tex='p12')),('shoes03',{})],S(armL='lap',armR='cup',yaw=.55,pitch=-.02,ey=.1)),
'p13':(.98,.51,(.2,.4,.4),.47,.55,.50,133,.50,'young_asian_male',TD,'culturalibre_hair_02',1.0,.15,0,.04,.008,'brown','eyebrow011',[('namuhekam_male_polo_shirt',S(col=(.045,.13,.075),k=.9)),('cortu_cargo_pants',S(col=(.26,.21,.14),k=.9)),('shoes05',{})],S(armL='lap',armR='point',yaw=-.95,pitch=.0,ey=-.15)),
'p14':(.98,.62,(0,1,0),.60,.60,.60,142,.50,'middleage_caucasian_male',T1,'short01',.22,.8,0,.045,.010,'lightblue','eyebrow012',[('toigo_fisherman_sweater',S(col=(.025,.045,.10),k=.92)),('cortu_cargo_pants',{}),('shoes02',{})],S(armL='knee',armR='lap',yaw=.10,pitch=-.05,ey=.1)),
'p15':(.98,.88,(0,1,0),.50,.45,.42,151,.30,'old_caucasian_male',T0,'short02',.06,.05,.85,.035,.005,'grey','eyebrow002',[('toigo_male_suit_tie_and_jacket',S(hue=.5,sat=.7,val=1.5)),('fedora01',S(hue=.5,sat=.5,val=1.2)),('shoes01',{})],S(armL='knee',armR='lap',yaw=-.45,pitch=-.05,ey=-.1)),
'p16':(.02,.58,(0,1,0),.62,.50,.45,161,.50,'middleage_caucasian_female',T0,'culturalibre_hair_01',.45,.7,0,.15,.004,'green','eyebrow010',[('toigo_basic_tucked_t-shirt',S(col=(.36,.05,.07),k=.9)),('toigo_wool_pants',{}),('shoes04',{})],S(armL='cup',armR='lap',yaw=-.10,pitch=-.05,ey=-.05)),
'p17':(.98,.66,(0,.95,.05),.55,.57,.52,171,.30,'middleage_caucasian_male',T1,'short04',.75,.2,.25,.04,.007,'brownlight','eyebrow005',[('male_casualsuit01',S(tex='p17',pat='plaid',ink=(.012,.022,.035))),('shoes03',{})],S(armL='phone',armR='lap',yaw=.12,pitch=-.34,ey=0)),
'driver':(.98,.64,(0,1,0),.56,.55,.55,181,.10,'middleage_caucasian_male',T1,'short01',.65,.2,.15,.04,.007,'brown','eyebrow006',[('male_casualsuit01',S(tex='driver')),('shoes03',{})],S(armL='desk',armR='desk',yaw=-.10,pitch=-.06,ey=0,H=.02)),
}
EXTRA={'s00':('p14','step',S(armL='pole',armR='pole',yaw=.35,pitch=.05,lean=.10),dict(clothes=[('male_casualsuit05',S(tex='s00b')),('shoes02',{}),('jujube_newsboy_cap',S(col=(.10,.13,.17),k=.9))],pack=(.035,.10,.16))),
's01':('p00','stand',S(armL='photo',armR='photo',yaw=.0,pitch=.20),dict(clothes=[('male_casualsuit05',S(tex='s01')),('shoes06',{})],pack=(.30,.10,.02))),
's02':('p10','stand',S(armL='hip',armR='up',yaw=-.45,pitch=.30),dict(clothes=[('male_casualsuit03',S(tex='s02')),('shoes01',{})],pack=(.05,.09,.05))),
's03':('p06','walk',S(armL='fwd',armR='back',yaw=.25,pitch=.0),dict(pack=(.20,.03,.05),hair=('ponytail01',.36,.05,.13))),
's04':('p12','stand',S(armL='hang',armR='strap',yaw=.30,pitch=-.05),{}),
's05':('p05','walk',S(armL='fwd',armR='back',yaw=-.30,pitch=-.03),{}),
's06':('p01','stand',S(armL='hang',armR='hip',yaw=-.45,pitch=.05),dict(clothes=[('male_casualsuit05',S(tex='s06')),('shoes02',{})])),
's07':('p17','walk',S(armL='fwd',armR='strap',yaw=.05,pitch=-.05),dict(clothes=[('toigo_male_suit_3',S(hue=.5,sat=1.,val=.9)),('shoes03',{})]))}
def sq(c,s,R=np.eye(3),p=3.,nu=28,nv=15):
    u=np.linspace(-np.pi,np.pi,nu,endpoint=False); v=np.linspace(-np.pi/2,np.pi/2,nv); pw=lambda x:np.sign(x)*np.abs(x)**(2/p); U,W=np.meshgrid(u,v); X=np.stack([s[0]*pw(np.cos(W))*pw(np.cos(U)),s[1]*pw(np.cos(W))*pw(np.sin(U)),s[2]*pw(np.sin(W))],-1)@np.asarray(R).T+np.asarray(c); i=np.arange((nv-1)*nu); r,k=divmod(i,nu); return X.reshape(-1,3),np.stack([r*nu+k,r*nu+(k+1)%nu,(r+1)*nu+(k+1)%nu,(r+1)*nu+k],1)
PM={}
def ripstop(name,col,dirt=.35):
    """woven nylon: fine grid, soft creases, dust and rubbed spots"""
    m,t=material(name); P=OBJ(t); S_=t('SeparateXYZ',{0:P}); g=lambda ax:t.math('LESS_THAN',t.math('FRACT',t.math('MULTIPLY',S_.outputs[ax],190.)),.13); gr=t.math('MAXIMUM',g(0),g(2)); n=noise(t,P,16.,5.,.6); c=t.mix(t.ramp(n,[(.3,0),(.75,1)]),tuple(x*.80 for x in col),tuple(min(x*1.16,1) for x in col)); c=t.mix(t.math('MULTIPLY',gr,.16),c,tuple(x*.45 for x in col)); d=t.math('MULTIPLY',t.ramp(noise(t,P,7.,6.,.68),[(.50,0),(.74,1)]),dirt); c=t.mix(d,c,(.21,.18,.14)); w=t('TexWave',{'Vector':P,'Scale':210.}); w.bands_direction='Z'; w2=t('TexWave',{'Vector':P,'Scale':210.}); w2.bands_direction='X'
    f=t('Bump',{'Height':noise(t,t('Mapping',{0:P,3:(1.,1.,1.9)}),26.,4.,.5),'Strength':.30,'Distance':.006}); b=t('Bump',{'Height':t.math('ADD',t.math('MULTIPLY',t.math('ADD',w.outputs[1],w2.outputs[1]),.35),gr),'Strength':.30,'Distance':.0004,'Normal':f}); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':t.math('ADD',.50,t.math('MULTIPLY',n,.22)),'Specular IOR Level':.38,'Sheen Weight':.10,'Normal':b})); return m
def webbing(name,col):
    m,t=material(name); P=OBJ(t); w=t('TexWave',{'Vector':P,'Scale':95.}); w.bands_direction='Z'; w2=t('TexWave',{'Vector':P,'Scale':95.}); w2.bands_direction='X'; t.surf(t('BsdfPrincipled',{'Base Color':t.mix(noise(t,P,60.,4.),tuple(x*.7 for x in col),tuple(x*1.35 for x in col)),'Roughness':.78,'Specular IOR Level':.3,'Normal':t('Bump',{'Height':t.math('ADD',w.outputs[1],w2.outputs[1]),'Strength':.45,'Distance':.0008})})); return m
def pack_mats(name,col,dark=(.030,.032,.036)): return [ripstop('pack_'+name,col),ripstop('packdark_'+name,dark,.5),webbing('packweb',(.035,.037,.042)),plain('packbuckle',(.022,.023,.025),.38,bump=.05,scale=300.),plain('packbottle',(.30,.34,.36),.30,.85,var=.1),plain('packzip',(.10,.10,.11),.45,.3,bump=.6,scale=900.),plain('packlabel',(.34,.33,.30),.7)]
def props(name,rig,coll,ps,ex,shift,PR={}):
    B=rig.pose.bones; K=Kit(); hand=lambda s:np.array((B['metacarpal2.'+s].tail+B['metacarpal3.'+s].tail)/2)
    if not PM: PM.update(m=[plain('phone_body',(.02,.02,.022),.25,coat=.6),glow('phone_screen',(.55,.68,.9),1.3),plain('lens_glass',(.01,.01,.015),.05,coat=1.),plain('strap',(.03,.03,.035),.8),steel_('pole')])
    if PR.get('kind')=='phone': x,u,f=[np.array(q) for q in PR['R']]; c=np.array(PR['C']); R=np.stack([x,f,u],1); K.box(c,(.074,.009,.152),R,.004,0); K.box(c+f*.0048,(.068,.0008,.144),R,m=1)
    if PR.get('kind')=='map':
        x,u,f=[np.array(q) for q in PR['R']]; c=np.array(PR['C']); PM['m']=PM['m'][:5]+[brochure('map_'+name,c+np.array(shift),x,u,f)]; g=np.linspace(-1,1,41); h=np.linspace(-1,1,21); GX,GH=np.meshgrid(g,h); fold=np.abs(((GX+1)*2)%2-1)*.016+.010*GX**2+.004*np.sin(GH*4+GX*2); P=c+x*(GX*.205)[...,None]+u*(GH*.145+.03)[...,None]+f*fold[...,None]; i=np.arange(20*40); a_,b_=divmod(i,40); K.add(P.reshape(-1,3),np.stack([a_*41+b_,a_*41+b_+1,(a_+1)*41+b_+1,(a_+1)*41+b_],1),5)
    if 'cup' in PR: c=np.array(PR['cup']); PM['m']=PM['m'][:5]+[plain('china',(.72,.71,.68),.12,coat=.6)]; K.lathe(c+[0,0,.001],[0,0,1.],[(0,.026),(.004,.029),(.05,.038),(.082,.041),(.084,.040),(.080,.0385),(.05,.035),(.01,.026),(.01,0)],32,5); K.lathe(c+[0,0,.0705],[0,0,1.],[(0,.0372),(.0005,0)],32,0)
    if PR.get('kind')=='camera' or ps.get('armL')=='photo':
        if PR: x,u,f=[np.array(q) for q in PR['R']]; f=-f; c=np.array(PR['C'])
        else: h=(hand('L')+hand('R'))/2; y=Vector((0,-1,0)); y.rotate(Quaternion((0,0,1),ps.get('yaw',0))); f=np.array(y); x=np.cross(f,[0,0,1.]); u=np.array([0,0,1.]); c=h+[0,0,.035]+f*.01
        R=np.stack([x,f,u],1); K.box(c,(.135,.055,.090),R,.012,0); K.box(c+u*.052,(.05,.05,.022),R,.008,0); K.lathe(c+f*.02,f,[(0,.036),(.05,.036),(.052,.039),(.085,.039),(.088,.033),(.080,.030)],24,0); K.lathe(c+f*.02,f,[(.078,.030),(.076,0)],24,2); K.box(c-x*.05,(.035,.075,.085),R,.012,0)
    if 'pack' in ex:
        a,b=np.array(B['spine01'].head),np.array(B['spine04'].head); u=a-b; u/=np.linalg.norm(u); bk=np.array([0,1.,0]); bk-=u*(bk@u); bk/=np.linalg.norm(bk); x=np.cross(bk,u); R=np.stack([x,bk,u],1); c=(a*.45+b*.55)+bk*.215; PM['m']=PM['m'][:5]+pack_mats(name,ex['pack']); import pack; pack.backpack(K,c,R,5,seed=sum(map(ord,name)))
        for sx in(-1,1): sh=np.array(B['shoulder01.'+('L' if sx*x[0]>0 else 'R')].tail)*.55+np.array(B['clavicle.'+('L' if sx*x[0]>0 else 'R')].head)*.45; P=[c+x*sx*.075+u*.20-bk*.06,sh+[0,.035,.065],sh+[0,-.065,.045],sh+[0,-.125,-.10],c+x*sx*.165-u*.15-bk*.17,c+x*sx*.13-u*.19-bk*.04]; from scipy.interpolate import CubicSpline; P=np.array(P); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; Q=CubicSpline(d,P)(np.linspace(0,d[-1],40)); T=np.gradient(Q,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); X_=np.tile(x,(40,1)); X_-=T*(X_*T).sum(1,keepdims=True); X_/=np.linalg.norm(X_,axis=1,keepdims=True); K.sweep([(-.030,-.004),(-.027,-.007),(.027,-.007),(.030,-.004),(.030,.004),(.027,.007),(-.027,.007),(-.030,.004)],[(q_,x_,np.cross(t_,x_)) for q_,x_,t_ in zip(Q,X_,T)],m=6); K.sweep([(-.010,.0068),(.010,.0068),(.010,.0092),(-.010,.0092)],[(q_,x_,np.cross(t_,x_)) for q_,x_,t_ in zip(Q,X_,T)],m=7)
    if ps.get('armL')=='pole':
        for s,sx in(('L',1),('R',-1)): h=hand(s)+[0,.02,-.005]; g0=np.array([h[0]+.05*sx,h[1]-.16,-shift[2]]); d=(h-g0)/np.linalg.norm(h-g0); K.cyl(g0,h-d*.02,.0065,10,r1=.009,m=4); K.cyl(h-d*.07,h+d*.09,.015,12,m=0); K.lathe(g0+d*.06,d,[(0,.004),(.004,.028),(.008,.028),(.01,.008)],14,0)
    if K.V: o=kitmesh(name+'_props',K.arrays(),PM['m'],coll,sharp=40); o.data.transform(Matrix.Translation(Vector(shift)))
def brochure(n,c,x,u,f):
    """unfolded hiking map, printed on both sides (mk_map.py); c middle, x and u the directions of its edges, f towards the reader"""
    m,t=material(n); P=OBJ(t); d=t('VectorMath',{0:P,1:tuple(c)},operation='SUBTRACT').outputs[0]; k=lambda a,h,o:t.math('ADD',.5,t.math('DIVIDE',t.math('SUBTRACT',t('VectorMath',{0:d,1:tuple(a)},operation='DOT_PRODUCT').outputs['Value'],o),2*h)); U,V=k(x,.205,0.),k(u,.145,.03); bk=t('NewGeometry').outputs['Backfacing']; own=np.dot(np.cross(x,u),f)>0
    def side(path,mirror): i=t('TexImage',{0:t('CombineXYZ',{0:t.math('SUBTRACT',1.,U) if mirror else U,1:V})}); i.image=bpy.data.images.load(ROOT+path,check_existing=True); i.interpolation='Cubic'; i.extension='EXTEND'; return i.outputs[0]
    a,b=('assets/map_hike.png','assets/map_back.png') if own else('assets/map_back.png','assets/map_hike.png'); p=t.mix(1,t.mix(bk,side(a,False),side(b,True)),(.86,.85,.83),'MULTIPLY')
    t.surf(t('AddShader',{0:t('BsdfPrincipled',{'Base Color':p,'Roughness':.42,'Specular IOR Level':.35}),1:t('BsdfTranslucent',{'Color':(.05,.05,.045,1)})})); return m
def steel_(n): return plain(n,(.25,.26,.27),.35,1.)
HOOK=None; PPDIR=os.environ.get('PPDIR',ROOT+'lib/pp')
PLAIN=dict(p00=(.115,500,.13,3.),p04=(.115,500,.13,3.),p08=(.115,500,.13,3.),p02=(.115,500,.13,3.))          # how wide and how much the cloth is evened out over the chest (radius and rounds for the shape below it, radius and factor for the garment); the usual values are .07, 90, .08, 1
FOLD=dict(p09=(.0080,.05,.12),p04=(.0066,.02,.30),p10=(.0066,.02,.30),p00=(.0066,.02,.30))          # clothes seen from close by, see drape()
def make(name):
    ex={}; kind='sit'
    if name in EXTRA: b,kind,ps,ex=EXTRA[name]; d=list(CAST[b]); d[18]=ex.get('clothes',d[18]); 
    else: d=list(CAST[name]); ps=d[19]
    g,age,race,wt,ht,mu,face,sm,sk,tint,hn,mel,red,gr,L,lf,eye,br,cl,_=d; hn,mel,gr,L=ex.get('hair',(hn,mel,gr,L)); r=random.Random(name); t0=time.time()
    for o in list(bpy.data.objects): bpy.data.objects.remove(o,do_unlink=True)
    o=body(name,g,age,race,wt,ht,mu,face=face,smile=sm,extra=TWEAK.get(EXTRA[name][0] if name in EXTRA else name,{})); rig=rigged(o); W={}; ctx={'body':o,'cupy':-.40 if g<.5 else -.47}
    bn=rig.data.bones; q=cov(o) if not o.data.shape_keys else None
    if q is None: k_=o.shape_key_add(name='mix_',from_mix=True); q=np.empty(len(o.data.vertices)*3); k_.data.foreach_get('co',q); q=q.reshape(-1,3); o.shape_key_remove(k_)
    top_=bn['upperarm01.L'].head_local.z-.075; lo_=bn['upperleg01.L'].head_local.z-.13; wd=abs(bn['upperarm01.L'].head_local.x)+.015; tk=((q[:,2]<top_)&(q[:,2]>lo_)&(np.abs(q[:,0])<wd)).astype(np.float32); at=o.data.attributes.new('trunk','FLOAT','POINT'); at.data.foreach_set('value',tk); at=o.data.attributes.new('limb','FLOAT','POINT'); at.data.foreach_set('value',np.clip((np.abs(q[:,0])-wd-.01)/.03,0,1).astype(np.float32)*(q[:,2]>bn['upperleg01.L'].head_local.z-.05))
    for k,n,t in(('eyes','high-poly','Eyes'),('eyebrows',br,'Eyebrows'),('eyelashes','eyelashes02' if g<.5 else 'eyelashes01','Eyelashes'),('hair',hn,'Hair')): W[k]=wear(o,k,n,t)
    G=[(wear(o,'clothes',n,'Clothes'),n,k) for n,k in cl]; allm=[o,*W.values(),*[c for c,_,_ in G]]; st={}; upd(); hid=covered(o,G,None,rig); dg0=bpy.context.evaluated_depsgraph_get(); REST={}; f=whole(o); RS_=cov(f); bpy.data.objects.remove(f,do_unlink=True); f=freeze(W['eyes'],'r0',bpy.context.scene.collection,dg0); m0,e0=middle(cov(f)); mk=marks(rig,m0); bpy.data.objects.remove(f,do_unlink=True)
    for c,k,_ in G: f=freeze(c,'r0',bpy.context.scene.collection,dg0); REST[c.name]=cov(f); bpy.data.objects.remove(f,do_unlink=True)
    for q in allm: st[q.name]=[m.show_viewport for m in q.modifiers]; [setattr(m,'show_viewport',False) for m in q.modifiers]
    bpy.context.view_layer.objects.active=rig; B=rig.pose.bones
    for pb in B: pb.rotation_mode='QUATERNION'
    (sit(rig,r,ctx=ctx,**ps) if kind=='sit' else stand(rig,r,kind,**ps))
    for q in allm: [setattr(m,'show_viewport',v) for m,v in zip(q.modifiers,st[q.name])]
    upd(); dg=bpy.context.evaluated_depsgraph_get(); C=bpy.data.collections.new(name); PR=ctx.get('pr',{}); bpy.context.scene.collection.children.link(C); skin_mat(o,sk,tint,age=max(.2,min((age-.4)*2,1.))); eye_mat(W['eyes'],eye); hp=image_of(W['hair']); hx=image_of(W['eyebrows'])
    n=int(ex.get('hairs',FINE.get(name,20000))); M=hair_mat('hair_'+name,mel,red,grey=gr,var=.42 if mel<.4 and not gr else .25); hat=any('fedora' in c or 'cap' in c for _,c,_ in G)
    sk_=whole(o); LN=Hairline(W['hair'],dg,sk_,hp); bpy.data.objects.remove(sk_,do_unlink=True); dg=bpy.context.evaluated_depsgraph_get()
    X,e=strands(W['hair'],dg,n,L,step=.0055 if L>.06 else .0035,lift=lf*(.3 if hat else 1),curl={'afro01':.004,'toigo_blunt_bob':.0036}.get(hn,.0017),seed=face,path=hp,line=None if hat else LN,knot=middle_of(W['hair'],dg,KNOT[hn]) if hn in KNOT and not hat else None); nb_=(3600 if g>.5 else 2400)*(.55 if mel>.9 else 1.); X2,e2=strands(W['eyebrows'],dg,int(nb_),.0085,step=.0014,lift=.0012,base=.0003,curl=.0003,over=.001,seed=5,path=hx)
    if hat: ho=[c for c,k,_ in G if 'fedora' in k or 'cap' in k][0]; hz=min((ho.evaluated_get(dg).matrix_world@v.co).z for v in ho.evaluated_get(dg).data.vertices); k=X[:,:,2].max(1)<hz+.035; X,e=X[k],e[k]; fh=freeze(ho,'h_',bpy.context.scene.collection,dg); th_=bvh_of([fh]); bpy.data.objects.remove(fh,do_unlink=True); k=np.array([not any(th_.ray_cast(Vector(p)+Vector((0,0,.002)),Vector((0,0,-1.)),.10)[0] is not None for p in x_[np.unique(np.linspace(0,max(int(n_)-1,0),5).astype(int))]) for x_,n_ in zip(X,e)],bool); X,e=X[k],e[k]          # no hair comes through the brim
    W['hair'].data.materials.clear(); W['hair'].data.materials.append(cap_mat('cap_'+name,mel,red,gr,hp)); alpha_mat(W['eyebrows'],(.05,.035,.025),.35)
    for c,k,s in G:
        cloth_mat(c,k,**({**s,'crease':s.get('crease',.9)} if name in FOLD else s))          # real folds need no painted ones
        if 'polo' in k: pique(c.data.materials[0])
    F=[freeze(q,q.name+'_f',C,dg) for q in allm if q is not o and q is not (W['hair'] if hat else None)]; [LN.soften(q) for q in F if q.name.startswith(W['hair'].name+'_f')]; full=whole(o); full.name=name+'_skin_f'; full.data.materials.clear(); full.data.materials.append(o.data.materials[0]); full.data.polygons.foreach_set('material_index',np.zeros(len(full.data.polygons),np.int32)); C.objects.link(full); F.insert(0,full)
    for c,k,_ in G:
        pass
    gm=[next(f for f in F if f.name.startswith(c.name+'_f')) for c,_,_ in G]; base=[full]+[f for f,(_,k,_) in zip(gm,G) if 'pants' in k]
    for f,(c,k,_) in zip(gm,G):
        if 'shoe' in k or 'fedora' in k or 'cap' in k: continue
        tree=bvh_of([q for q in base if q is not f]) if 'pants' not in k else bvh_of([full]); it,off=LOOSE.get(k,(0,.0025))
        if os.environ.get('NODRAPE'): loosen(f,tree,it,off); continue
        loosen(f,tree,0,max(off*.6,.003))
    if not os.environ.get('NODRAPE'):                                                 # trousers first, then what is worn over them
        zs_,wd_=bn['upperarm01.L'].head_local.z,abs(bn['upperarm01.L'].head_local.x); PK=peaks(RS_,zs_,wd_); form=bpy.data.objects.new('form',full.data.copy()); C.objects.link(form); e_=edges_of(form.data); pl_=PLAIN.get(name,(.07,90,.08,1.)); form.data.vertices.foreach_set('co',calm(cov(form),RS_,e_,PK,pl_[0],pl_[1]).ravel()); form.data.update(); done=[form]; full.data.vertices.foreach_set('co',cov(form).ravel()); full.data.update()          # the body under the clothes is exactly as plain as the shape the cloth lies on: nothing can show or come through
        for f,(c,k,_) in sorted(zip(gm,G),key=lambda q:'pants' not in q[1][1]):
            if 'shoe' in k or 'fedora' in k or 'cap' in k: continue
            fi=FOLD.get(name) if any(q in k for q in('polo','casualsuit','elegantsuit','t-shirt','sweater')) else None; Rf=densify(f,REST[c.name],*(fi[:1] if fi else [])); v=cov(f)
            if 'pants' not in k:
                fabric(f.data,Rf,RS_,*[np.array(bn[q].head_local) for q in('upperarm01.L','lowerarm01.L','wrist.L')]); e_=edges_of(f.data); h_=np.min([np.linalg.norm(Rf-c,axis=1) for c in PK],0)<.11; a_,b_=Rf[h_]-Rf[h_].mean(0),v[h_]-v[h_].mean(0); u_,_,w_=np.linalg.svd(a_.T@b_); r_=(u_@np.diag([1,1,np.sign(np.linalg.det(u_@w_))])@w_).T; f_=np.array([0,-1.,0]); nr_=int(60*(.0125/fi[0])**2) if fi else 60; v=calm(v,Rf,e_,PK,.075,nr_,r_@f_); Rf=calm(Rf,Rf,e_,PK,.075,nr_,f_)                 # upper garments span the chest, on the standing and on the posed figure
                D_=bridge(Rf,RS_,zs_,wd_,.90 if 'sweater' in k else .96); h_=D_>.002
                if h_.sum()>60: Rf=Rf+D_[:,None]*f_; v=v+D_[:,None]*(r_@f_)
            v=push(v,bvh_of(done),.003); f.data.vertices.foreach_set('co',v.ravel()); f.data.update(); drape(f,Rf,done,k,form,zs_,fine=fi)
            if fi and 'pants' not in k: f.data.vertices.foreach_set('co',push(calm(cov(f),Rf,e_,PK,pl_[2],int(nr_*pl_[3]),r_@f_),bvh_of(done),.0035).ravel()); f.data.update()          # a finer mesh also shows finer bumps: the cloth stays plain over the chest
            done.append(f)
            if len(getattr(drape,'ties',()))>8 and any(q in k for q in('casualsuit','elegantsuit')): close_front(f,drape.ties,Rf,bvh_of(done[:-1])); F+=placket(f,drape.ties,Rf,C,col=(.045,.03,.02) if 'casualsuit03' in k else (.80,.79,.75))
            if 'elegantsuit' in k: m_=finer(f,1); ms=list(f.data.materials); mo=f.data; f.data=m_; m_.materials.clear(); [m_.materials.append(x) for x in ms]; m_.polygons.foreach_set('use_smooth',np.ones(len(m_.polygons),bool)); bpy.data.meshes.remove(mo); f.data.vertices.foreach_set('co',push(cov(f),bvh_of([form]),.0045).ravel()); f.data.update()          # a smooth skirt, no facets
        me_=form.data; bpy.data.objects.remove(form,do_unlink=True); bpy.data.meshes.remove(me_)
    at=full.data.attributes.new('free','FLOAT','POINT'); at.data.foreach_set('value',covered.free); nm_=EXTRA[name][0] if name in EXTRA else name; print('  skin removed',name,cut_skin(full,hid,*[UNDER[q] for q in(name,nm_) if q in UNDER][:1]))
    for q in [full]+[f for f,(_,k,_) in zip(gm,G) if 'shoe' in k]: m_=finer(q,1); ms=list(q.data.materials); q.data=m_; m_.materials.clear(); [m_.materials.append(x) for x in ms]; m_.polygons.foreach_set('use_smooth',np.ones(len(m_.polygons),bool)); q is full and print('  underlayer faces',name,underlayer(m_))      # smooth outlines of face, hands and shoes
    legs=[f for f,(_,k,_) in zip(gm,G) if not('shoe' in k or 'fedora' in k or 'cap' in k)]
    for f in [f for f,(_,k,_) in zip(gm,G) if 'shoe' in k]: at=f.data.attributes.new('free','FLOAT','POINT'); at.data.foreach_set('value',np.ones(len(f.data.vertices),np.float32)); print('  shoes tucked',tuck(f,legs,.035,.028))
    print('  tucked',name,tuck(full,[f for f,(_,k,_) in zip(gm,G) if not('fedora' in k or 'cap' in k)]))
    out_=sticks_out(full,[f for f,(_,k,_) in zip(gm,G) if not('shoe' in k or 'fedora' in k or 'cap' in k)]); print('  underlayer outside the clothes',name,out_); assert out_[0]<=12,f'{name}: the body comes through the clothes'          # never leave the workshop like that
    v=np.empty(len(F[0].data.vertices)*3); F[0].data.vertices.foreach_get('co',v); v=v.reshape(-1,3); allv=np.concatenate([np.array([w.co for w in f.data.vertices]) for f in F])
    if kind=='sit': sh=ctx['sh']; print('  hands',name,[(round(p*1000),round(q)) for p,q in ctx['rep']],'(mm off target, wrist bend deg)')
    else: sh=(-(B['foot.L'].head.x+B['foot.R'].head.x)/2,-(B['foot.L'].head.y+B['foot.R'].head.y)/2,-allv[:,2].min())
    for f in F: f.data.transform(Matrix.Translation(Vector(sh)))
    fc=FACE.get(name,FACE.get(EXTRA[name][0] if name in EXTRA else name,{})); RH=turned(rig); mm=middle(np.concatenate([cov(f) for f in F if f.name.startswith(W['eyes'].name+'_f')]),RH)
    if 'specs' in fc: spectacles(name,RH,mm[0],e0,full,fc['specs'],SPEC(fc['specs']),C)
    [hatband(name,f,C) for f,(_,k,_) in zip(gm,G) if 'fedora' in k]
    if 'beard' in fc: beard(name,RH,mm[0],fc['beard'],full,fc.get('hairs',9000),mk,hair_mat('beard_'+name,min(mel*1.15+.02,1.),min(red+.12,1.),grey=max(gr-.05,0)),C,seed=face,**{a:b for a,b in fc.items() if a in('lip','only')})
    if g>.5 and not hat_arm(cl): armhair(name,full,rig,C,hair_mat('arm_'+name,min(mel*.8+.02,1.),red),np.array(sh),n=5200 if mel<.9 else 3600)
    k_=(20000/max(n,20000))**.5; curves('strands_'+name,X+np.array(sh,np.float32),e,M,.00010*k_,.00003*k_,C); curves('brows_'+name,X2+np.array(sh,np.float32),e2,hair_mat('brow_'+name,min(mel*1.3+.06,.88),red,grey=gr*.6),.00008 if mel<.9 else .000062,.00002,C); props(name,rig,C,ps,ex,sh,PR)
    HOOK and HOOK[0](locals())                                                        # walkers.py reads the bones here
    for q in list(bpy.context.scene.collection.objects): bpy.data.objects.remove(q,do_unlink=True)
    fz=allv[:,2].min()+sh[2]; print('MADE',name,round(time.time()-t0,1),'s verts',sum(len(f.data.vertices) for f in F),'strands',len(e),'height',round(float(allv[:,2].max()+sh[2]),2),'lowest',round(float(fz),3),flush=True)
    # light copy for people far from the camera: same body, a sixth of the hair in thicker strands
    CF=bpy.data.collections.new(name+'f'); [CF.objects.link(q) for q in C.objects if not q.name.startswith('strands_')]; pk=np.arange(len(e))%max(6,round(n/3333))==0; bpy.context.scene.collection.children.link(CF); curves('far_'+name,X[pk][:,::2]+np.array(sh,np.float32),np.maximum((e[pk]+1)//2,2),M,.00026,.00010,CF)
    mi_=np.empty(len(full.data.polygons),np.int32); full.data.polygons.foreach_get('material_index',mi_); assert (mi_==1).sum()>1500 and full.data.materials[1].name.startswith('underlayer'),'underlayer missing on '+name          # nobody leaves this workshop without it
    HOOK[1](locals()) if HOOK else bpy.data.libraries.write(f'{PPDIR}/{name}.blend',{C,CF},fake_user=True); bpy.data.collections.remove(C); bpy.data.collections.remove(CF); bpy.data.orphans_purge(do_recursive=True); PM.clear()
if __name__=='__main__':
    os.makedirs(PPDIR,exist_ok=True); log=io.StringIO()
    with contextlib.redirect_stdout(log): start()
    for n in args():
        try: make(n)
        except Exception: traceback.print_exc()
