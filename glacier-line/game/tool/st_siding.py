"""the package siding: the cave in the tunnel at metre 254 to 300, the points, the gate of 1943 that looks like rock, and the hidden siding behind it with everything in it.
Parts: st_siding_base (lines, frames, meshes), _rock (cave), _track (points, sleepers, ballast, rubble), _gate, _tunnel, _things, _mats"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_siding_base import *
from geo import Kit
import st_siding_rock as RO, st_siding_track as TR, st_siding_gate as GA, st_siding_tunnel as TU, st_siding_cave as CA, st_siding_things as TH, st_siding_letters as LT
if bpy: import st_siding_mats as MA; from st_siding_mats import tri,putk,cast,castk
PART=[p for p in os.environ.get('PART','').split(',') if p]                            # while working: only some parts
def behind(v,f,L,U,y=.42):
    """the right wall of the chamber ends behind the rock, it must not look out of it"""
    v=v.copy(); k=(v[:,0]>2.9)&(v[:,1]<y); v[k,1]=y; a=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)>1e-8; return v,f[a],L,U if len(U)==len(v) else U.reshape(len(f),-1,2)[a].reshape(-1,2) if len(U)>len(f) else U[a]
def want(p): return not PART or p in PART
def lend(lib,*names):
    """materials of other libraries, every one fetched only once"""
    r=[bpy.data.materials.get(n) or borrow(lib,n) for n in names]; return r[0] if len(r)==1 else r
STONE_TINT=(.68,.655,.62); ROCK=('cr','tone','wet'); STONE=('a','edge','cav','wet')
def build():
    rock,wood,railm,rustg,conc,steelg,cable=(lambda g,v:(g[0],v,*g[1:]))(lend('game','tunnel_rock','rail_game','rust_game','concrete','steel_game','cable'),lend('via','sleeper'))
    if want('rock'):
        cv={n:model(n) for n in RO.cave()}; [tri(cv[n],n,v,f,L,ROCK,rock) for n,(v,f,L) in RO.cave().items()]; [tri(cv['siding_cave_%d'%i],'collar%d'%i,*RO.collar(e),ROCK,rock) for i,e in((0,0),(3,1))]
        v,f,L,e=RO.around(); v,f,L=RO.backs(v,f,L,v); cw=model('siding_wall'); tri(cw,'siding_wall',v,f,L,ROCK,rock); tri(cw,'foot',*RO.foot(),ROCK,rock)
    old=MA.iron('siding_rust',rust=1.,dust=.35)
    if want('gate') or want('tunnel'): army=MA.army('siding_concrete'); iron=MA.iron('siding_iron',(.105,.125,.095),.42,.50,.55); grease=MA.iron('siding_grease',(.060,.052,.045),.30,.34,.25); grip=MA.timber('siding_wood',(.80,.70,.58),.05,.55)
    if want('gate'):
        v,f,L=GA.slab_front(); c=model('rock_gate'); tri(c,'gate_face',v,f,L,('cr','tone'),MA.gate_paint()); C,I=GA.slab_body(); castk(c,'slab',C,army,.30,.10); put(c,'irons',I,[iron])
        put(model('gate_rollers'),'rollers',GA.right_out(GA.roller()),[grease]); put(model('gate_weight'),'weight',GA.weight(),[iron])
        for n,K in(('gate_shaft',GA.line_shaft()),('gate_standing_shaft',GA.standing_shaft()),('gate_big_wheel',GA.big_wheel()),('gate_upper_wheel',GA.upper_wheel()),('gate_fan',GA.fan()),('gate_dog',GA.dog())): put(model(n),n,K,[grease])
        A,B_=GA.pinion(); c=model('gate_pinion'); put(c,'shaft',A,[grease]); putk(c,'grip',B_,[grip])
        c=model('gate_works'); put(c,'beam',GA.beam(),[iron]); put(c,'guides',GA.guides(),[iron]); W,C,_=GA.winch(); put(c,'winch',W,[iron]); castk(c,'foot',C,army); put(c,'dogs',GA.dog_post(),[iron]); C,I=GA.sill(); castk(c,'sill',C,army,.45,.35); put(c,'grooves',I,[old]); castk(c,'floor',GA.floor(),army,.45,.25)
        c=model('gate_chamber'); cast(c,'walls',*behind(*GA.chamber()),army); C,E_=GA.jambs(); castk(c,'jamb',C,army,1.6,.3); [tri(c,'ledge%d'%i,v,f,L,ROCK,rock) for i,(v,f,L) in enumerate(E_)]; [tri(c,'pocket%d'%i,v,f,L,ROCK,rock) for i,(v,f,L) in enumerate(GA.pocket())]
        sg=MA.sheet('siding_signs','st_siding_signs.png'); R=LT.signs(); nx=(-1.,0,0); up=(0,0,1.); TH.sign(c,'sign_pocket',R,'pocket',(-3.44,.992,1.72),nx,up,.44,sg); TH.sign(c,'sign_load',R,'load',(GA.WX+.07,GA.CY+.3755,1.66),nx,up,.27,sg); TH.sign(c,'sign_winch',R,'winch',(2.5805,GA.CY+.02,GA.GZ+.03),(0,-1.,0),up,.160,sg,bulge=.0015)
    if want('track'):
        stone=MA.stones(tint=STONE_TINT)
        A,B_=TR.rails(); c=model('siding_points'); put(c,'rails',A,[railm]); put(c,'irons',B_,[old,old])
        A,B_=TR.sleepers(); c=model('siding_sleepers'); put(c,'wood',A,[wood,old]); put(c,'irons',B_,[old,old])
        c=model('siding_stones'); v,f,L=TR.ballast_points(); tri(c,'stones',v,f,L,STONE,stone).data.set_sharp_from_angle(angle=.35); v,f,L=TR.base_sheet(); tri(c,'fines',v,f,L,STONE,stone)
        c=model('siding_ground'); v,f,L=TR.ground(); tri(c,'ground',v,f,L,ROCK,rock); v,f,L=TR.splinters(); tri(c,'splinters',v,f,L,STONE,stone).data.set_sharp_from_angle(angle=.35); v,f,L=TR.big_rocks(); tri(model('siding_rocks'),'rocks',v,f,L,ROCK,rock).data.set_sharp_from_angle(angle=.6)
        for i,K in enumerate(TR.siding_rails()): put(model('siding_rails_%d'%i),'rails',K,[railm,old])
        for i,(m,cv) in enumerate(((.25,1),(.75,1),(1.,1),(.12,0),(.45,0))): A,B_,(v,f,L),(v2,f2,L2)=TR.bed_piece(60+i,m,bool(cv)); c=model('siding_bed_%d'%i); put(c,'wood',A,[wood]); put(c,'irons',B_,[old,old]); tri(c,'stones',v,f,L,STONE,stone).data.set_sharp_from_angle(angle=.35); tri(c,'fines',v2,f2,L2,STONE,stone)
        for i,n in enumerate(('gate_heap','gate_heap_clear')): c=model(n); v,f,L=TR.heap(i,40+i); tri(c,'rocks',v,f,L,ROCK,rock).data.set_sharp_from_angle(angle=.6); v,f,L=TR.heap_small(i,44+i); tri(c,'small',v,f,L,STONE,stone).data.set_sharp_from_angle(angle=.35)
        put(model('point_blades'),'blades',TR.blades(),[railm,old])
        v,f,sid,tn=TR.trough(); c=model('siding_trough'); mesh('trough',v,f,mat=conc,coll=c,attrs=dict(sid=sid,tone=tn)).data.set_sharp_from_angle(angle=.6); K=Kit(); [K.tube(P,r,10,m=0) for P,r in TR.cable_lines()]; put(model('siding_cables'),'cables',TR.right_out(K),[cable])
    if want('tunnel'):
        stone=bpy.data.materials.get('siding_stones') or MA.stones(tint=STONE_TINT); por,wire,glass=(lambda a,b,c:(a,b,c))(lend('via','porcelain'),lend('game','wire_game'),lend('houses','window_glass')); dark=MA.army('siding_stencil',paint=(.030,.030,.032),cover=.60); white=MA.army('siding_white',paint=(.50,.49,.45),cover=.57); plaster=MA.army('siding_floor',tint=(.80,.78,.75),lime=.6,rough=.9)
        v,f,L,U=TU.lining(); wall=TU.Wall(v); cu=v[f].mean(1)[:,1]; m=TU.F(323.25)[1]
        def part(k): u=np.unique(f[k]); r=np.zeros(len(v),int); r[u]=np.arange(len(u)); return v[u],r[f[k]],L[u],U[u]
        c0,c1=model('siding_tunnel_0'),model('siding_tunnel_1'); cast(c0,'lining0',*part(cu<m),army); cast(c1,'lining1',*part(cu>=m),army); cast(c1,'pieces',*TU.pieces(),army); castk(c1,'collar',TU.frame_door(),army,.35,.5)
        K,D=TU.slabs(); damp=lambda v:np.clip(.10+ss(TU.F(320.)[1],TU.F(334.)[1],v[:,1])*.8,0,1); castk(c1,'slabs',K,plaster,.42,damp); castk(c1,'covers',D,plaster,.55,damp); v2,f2,L2=TU.gutter(); tri(c1,'gutter',v2,f2,L2,STONE,stone); v2,f2,L2=TU.crumbs(); tri(c1,'crumbs',v2,f2,L2,STONE,stone).data.set_sharp_from_angle(angle=.35)
        (v2,f2,L2,U2),(v3,f3,L3,U3)=TU.stencils(wall); c=model('siding_letters'); [mesh(n,a,b_,mat=q,coll=c,uv=w,attrs=dict(a=.5+0*a[:,0],tone=.2+0*a[:,0],cr=0*a[:,0],cav=0*a[:,0],wet=.15+0*a[:,0])) for n,a,b_,w,q in(('dark',v2,f2,U2,dark),('white',v3,f3,U3,white))]
        c=model('siding_fittings'); put(c,'conductor',TU.conductor(),[steelg,iron,wire,por]); put(c,'pipes',TU.pipes(),[iron])
        A,B_=TU.buffer_stop(); c=model('siding_buffer'); put(c,'rails',A,[old]); putk(c,'beam',B_,[MA.timber('siding_beam',(.95,.88,.78),.10,.80)])
        castk(model('siding_closed'),'plate',TU.closed(),army,.45,.45)
        put(model('lever_stand'),'stand',TU.lever_stand(),[iron]); A,B_=TU.lever(); c=model('gate_lever'); put(c,'lever',A,[iron]); putk(c,'grip',B_,[grip])
        put(model('drain_pipe'),'pipe',TU.valve(),[iron]); put(model('drain_wheel'),'wheel',TU.hand_wheel(),[MA.iron('siding_red',(.32,.045,.030),.30,.45,.35)])
        for on_ in(0,1): A,B_,C=TU.lamp(on_); c=model(('siding_lamp','siding_lamp_on')[on_]); put(c,'cage',A,[iron]); put(c,'glass',B_,[glass]); put(c,'bulb',C,[glow('weak_bulb',(1.,.50,.18),5.) if on_ else por])
    if want('cave'):
        C=RO.cave(); galv,por=(lambda q:(q[0],q[1]))(lend('via','galvanised','porcelain')); dead=MA.iron('siding_copper',(.085,.150,.115),.62,.62,.20); K,D=CA.wires(C); c=model('siding_wires'); put(c,'main',K,[galv,por]); put(c,'dead',D,[old,por,dead])
        pale,dark_=MA.iron('siding_pale',(.42,.40,.35),.42,.55,.35),MA.iron('siding_dark',(.022,.022,.024),.40,.45,.35); c=model('points_stand'); put(c,'stand',CA.lever_stand(),[old]); put(c,'pipe',CA.rodding(),[old]); put(model('points_lever'),'lever',CA.lever(),[old,pale,dark_])
        K,I,D=CA.old_stop(); c=model('old_stop'); put(c,'wood',K,[wood]); put(c,'irons',I,[old]); put(c,'plate',D,[MA.iron('siding_red_old',(.27,.040,.026),.52,.55,.40),pale])
        sg=bpy.data.materials.get('siding_signs') or MA.sheet('siding_signs','st_siding_signs.png'); R=LT.signs(); K,I,o=CA.post(); c=model('end_post'); putk(c,'wood',K,[MA.timber('siding_post',(.70,.66,.60),.25,.88)]); put(c,'irons',I,[old]); TH.sign(c,'plate',R,'end',np.array(o)+[0,-.004,0],(1.,0,0),(0,0,1.),.74,sg)
        c=model('cable_pits'); [(castk(c,'rim%d'%i,A,army if want('gate') or want('tunnel') else MA.army('siding_concrete'),.45,.4),put(c,'cover%d'%i,B_,[iron if want('gate') or want('tunnel') else old])) for i,(A,B_) in enumerate(CA.pits())]
    if want('store'): store()
def slope(u): r,a=TU.fr(u); y=a*TU.LV[1]+TU.E3*TU.LV[2]; return np.stack([r,y,np.cross(r,y)],1)
def setk(K,u,n,z,yaw=0.,tilt=False,level=0.):
    """a kit made in its own axes, set down beside the siding (frame MT)"""
    R,p=TU.local(u,n,z); R=(slope(u) if tilt else R)@GA.turn((0,0,1),yaw); K.V=[np.asarray(v,float)@R.T+p for v in K.V]; return K
def sets(c,asset,u,n,z,turn=0.,tilt=True,lean=None,**k):
    """a scanned thing set down beside the siding; gives its height. lean: more turning, seen from the thing itself"""
    R,p=TU.local(u,n,z); R=(slope(u) if tilt else R)@GA.turn((0,0,1),turn); R=R if lean is None else R@lean; o=scan(c,asset,at=p,axis=R,**k); v=np.zeros(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',v); v=(v.reshape(-1,3)-p)@R; return float(v[:,2].max()),v.min(0),v.max(0)
def store():
    """what stands and hangs in the siding tunnel, frame MT"""
    import st_siding_things as TH; g=np.random.default_rng(90); F=TU.F; wood=bpy.data.materials.get('siding_wood') or MA.timber('siding_wood',(.80,.70,.58),.05,.55); plank=MA.timber('siding_plank',(.86,.76,.62),.16,.80); iron=bpy.data.materials.get('siding_iron') or MA.iron('siding_iron',(.105,.125,.095),.42,.50,.55); old=bpy.data.materials.get('siding_rust') or MA.iron('siding_rust',rust=1.,dust=.35); sg=bpy.data.materials.get('siding_signs') or MA.sheet('siding_signs','st_siding_signs.png'); R=LT.signs(); rope_,leather,canvas,linen,rubber=lend('props','p_rope','p_leather','p_fab_sage','p_fab_linen','p_rubber'); brass,glass=lend('houses','brass_h','window_glass'); helm=MA.iron('siding_helmet',(.075,.085,.060),.16,.52,.60); bake=MA.iron('siding_bakelite',(.012,.011,.011),.02,.30,.45); sleeper=lend('via','sleeper'); wax=MA.iron('siding_wax',(.62,.56,.42),-.35,.45,.25); chalk=MA.army('siding_chalk',paint=(.62,.61,.58),cover=.58); wall=lambda s,u,z,o=.012:(F(u,s*(2.5-o),z),TU.fr(u)[1]*(-s),TU.E3)
    L=model('siding_left'); Q=model('siding_right'); W=model('siding_visitor')
    # signs on the walls
    for key,s,u,z,w in(('both',-1,303.63,1.64,.62),('both',-1,315.62,1.64,.62),('drain',-1,326.02,1.30,.40),('phone',-1,323.46,1.84,.34)): O,X,Y=wall(s,u,z); TH.sign(L,'sign_%s_%d'%(key,u),R,key,O,X,Y,w,sg); [put(L,'screw%d'%i,TH.right_out(TH.bolt_(O+X*e*(w/2-.017*w/.62)+TU.fr(u)[0]*-s*.004,TU.fr(u)[0]*-s)),[old]) for i,e in enumerate((-1,1))]
    # hooks with what hangs on them
    A,B_,H=TH.hook_board(); u0,z0=318.35,1.62; putk(L,'hook_board',setk(A,u0,-2.488,z0),[plank]); put(L,'hooks',setk(B_,u0,-2.488,z0),[old]); R0,p0=TU.local(u0,-2.488,z0); hook=lambda i:p0+R0@np.array(H[i])
    for i,(yaw,lean) in {0:(8,-62),1:(-12,-66),4:(20,-60)}.items():
        A,B_=TH.helmet(); M=R0@GA.turn((0,0,1),yaw)@GA.turn((0,1,0),-lean); o=hook(i)+R0@np.array([.045,0,-.150]); [setattr(K,'V',[np.asarray(v)@M.T+o for v in K.V]) for K in(A,B_)]; put(L,'helmet%d'%i,A,[helm]); put(L,'strap%d'%i,B_,[leather])
    A,B_=TH.bag(g); [setattr(K,'V',[np.asarray(v)@R0.T+hook(3) for v in K.V]) for K in(A,B_)]; put(L,'bag',A,[canvas],60); put(L,'bag_strap',B_,[leather]); K=TH.rope(); K.V=[np.asarray(v)@R0.T+hook(5)+R0@np.array([.0,0,-.004]) for v in K.V]; put(L,'rope',K,[rope_])
    # telephone
    A,B_,C,D=TH.telephone(); [setk(K,323.46,-2.488,1.36) for K in(A,B_,C,D)]; put(L,'phone',A,[iron]); put(L,'receiver',B_,[bake]); put(L,'bells',C,[brass]); put(L,'cord',D,[rubber])
    # workbench on the right
    ub=322.0; A,B_=TH.bench(); zb=-.20-1.*TU.SLOPE*.86; [setk(K,ub,2.485,zb) for K in(A,B_)]; putk(Q,'bench',A,[plank]); put(Q,'bench_irons',B_,[old]); A,B_=TH.shelf(); [setk(K,ub+.35,2.49,1.42) for K in(A,B_)]; putk(Q,'shelf',A,[plank]); put(Q,'shelf_irons',B_,[old]); top=zb+.8735
    O,X,Y=wall(1,ub-.72,1.52,.022); K=Kit(); r,a=TU.fr(ub-.72); K.box(O+r*.006,(.30,.40,.014),np.stack([X,Y,np.cross(X,Y)],1),bev=.002,m=0,a=.8); putk(Q,'order_board',TH.right_out(K),[plank]); TH.sign(Q,'order',R,'order',O-r*.004,X,Y,.21,sg,bulge=.0015)
    put_things(L,Q,W,sets,setk,dict(top=top,ub=ub,F=F,plank=plank,wood=wood,iron=iron,old=old,canvas=canvas,linen=linen,sleeper=sleeper,wax=wax,glass=glass,chalk=chalk,sg=sg,R=R,g=g,wall=wall))
def verts(o): v=np.zeros(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',v); return v.reshape(-1,3)
def setv(o,v): o.data.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); o.data.update()
def lean(c,asset,u,side,z,ang=12.,head='down',spin=0.,**k):
    """a long scanned thing that leans against the wall: its head down or up"""
    o=scan(c,asset,**k); v=verts(o); v=v-v.mean(0); ax=int(np.ptp(v,axis=0).argmax()); v=v[:,[(ax+1)%3,(ax+2)%3,ax]]; t=v[:,2]; L=np.ptp(t); w=lambda q:np.ptp(v[q][:,:2],axis=0).max(); big=w(t<t.min()+.15*L)>w(t>t.max()-.15*L); v=v if big==(head=='down') else v*[1,-1,-1]
    v=v@GA.turn((0,0,1),spin).T@GA.turn((0,1,0),ang*side).T; v[:,2]-=v[:,2].min(); v[:,0]-=v[:,0].min() if side<0 else v[:,0].max(); R,p=TU.local(u,side*(2.5-.012),z); setv(o,v@R.T+p); return o
def lying(c,asset,u,n,z,yaw=0.,over=False,level=True,**k):
    """a tool that lies on its flattest side, its length along the tunnel, then turned by yaw"""
    o=scan(c,asset,**k); v=verts(o); v=v-(v.max(0)+v.min(0))/2; d=np.ptp(v,axis=0); i=np.argsort(d); q=[i[1],i[2],i[0]]; v=v[:,q]; v=v if (q in([0,1,2],[1,2,0],[2,0,1])) else v*[-1,1,1]; v=v*[1,-1,-1] if over else v; v[:,2]-=v[:,2].min(); R,p=TU.local(u,n,z); R=(R if level else slope(u))@GA.turn((0,0,1),yaw); setv(o,v@R.T+p); return float(np.ptp(v[:,2]))
def stand(c,asset,u,side,z,R,gap=.012,**k):
    """a scanned thing turned by R (seen from the siding: x right, y ahead, z up) that stands on its lowest point and touches the wall"""
    o=scan(c,asset,**k); v=verts(o)@np.asarray(R,float).T; v[:,2]-=v[:,2].min(); v[:,1]-=(v[:,1].min()+v[:,1].max())/2; v[:,0]-=v[:,0].min() if side<0 else v[:,0].max(); R_,p=TU.local(u,side*(2.5-gap),z); setv(o,v@slope(u).T+p); return np.ptp(v,axis=0)
def put_things(L,Q,W,sets,setk,D):
    """tools, crates and the corner of the visitor"""
    g=D['g']; F=D['F']; top,ub=D['top'],D['ub']; straw=MA.iron('siding_straw',(.25,.205,.11),-.4,.85,.1); petal=MA.iron('siding_petal',(.40,.30,.235),-.4,.85,.1); card=MA.iron('siding_card',(.30,.22,.13),-.4,.88,.45); wallv=kept('wallv',lambda:TU.lining()[0],TU.lining,TU.boards); WL=TU.Wall(wallv)
    # on the bench
    sets(Q,'bench_vice_01',ub+.62,1.96,top,-90.,False); lying(Q,'cross_pein_hammer',ub+.12,2.02,top,72.); lying(Q,'rusted_hacksaw',ub-.42,2.10,top,-14.); lying(Q,'pliers',ub-.10,1.98,top,118.); lying(Q,'pipe_wrench',ub-.55,1.93,top,96.); sets(Q,'can_rusted',ub+.28,2.33,top,20.,False); sets(Q,'oil_tin',ub-.80,2.32,top,-60.,False)
    zs=1.42+.0145
    for i,(du,key) in enumerate(((-.12,'lamp'),(.10,'fuse'),(.11,None))):
        w,d,h=((.20,.13,.115),(.15,.12,.10),(.15,.12,.10))[i]; z=zs+(.10 if i==2 else 0); K=TH.carton(d,w,h,g); setk(K,ub+.35+du,2.37,z,(4,-7,9)[i]); put(Q,'carton%d'%i,K,[card])
        if key: O,X,Y=F(ub+.35+du,2.37,z+h*.45),-TU.fr(ub)[1],TU.E3; Rz=TU.local(ub+.35+du,0,0)[0]@GA.turn((0,0,1),(4,-7,9)[i]); TH.sign(Q,'label%d'%i,D['R'],key,O-Rz[:,0]*(d/2+.0012),-Rz[:,1],Y,w*.72,D['sg'],bulge=.0)
    sets(Q,'oil_tin',ub+.35+.52,2.36,zs,35.,False,size=.8); sets(Q,'can_rusted',ub+.35-.45,2.38,zs,80.,False)
    # crates, half of them under a canvas
    p=-.20; h,lo,hi=sets(Q,'wooden_military_crate',324.38,2.17,p,91.5); sets(Q,'wooden_military_crate',324.44,2.19,p+h,267.); h2,l2,k2=sets(Q,'wooden_military_crate',325.76,2.16,p,88.); sets(Q,'ammo_box',325.48,2.22,p+h2,98.); sets(Q,'ammo_box',325.50,2.05,p+h2,84.); sets(Q,'ammo_box',323.50,2.30,p,4.); sets(Q,'ammo_box',323.38,2.27,p,-7.)
    stand(Q,'old_military_crate',327.42,1,p,GA.turn((0,1,0),-7.)@GA.turn((0,1,0),90.)@GA.turn((0,0,1),90.))      # a flat one on its edge, leaning against the wall
    [sets(Q,'metal_jerrycan',328.50+i*.215,2.27+g.normal(0,.02),p,float(g.normal(0,4))) for i in range(3)]
    # sleepers kept for repairs, sandbags against the water
    K=Kit()
    for j in range(2):
        for i in range(3-j): u0=329.35+g.normal(0,.04); n=1.62+i*.265+j*.13; z=p+.078+j*.152; CA.beam_(K,F(u0,n+g.normal(0,.008),z),F(u0+2.0,n+g.normal(0,.008),z),.235,.148,TU.E3,g)
    put(Q,'sleepers',TR.right_out(K),[D['sleeper']]); B_=Kit()
    for j in range(4):
        for i in range(4-(j%2)):
            K=TH.sandbag(g); R=slope(333.2)@GA.turn((0,0,1),90.+g.normal(0,6)); o=F(333.45+g.normal(0,.02)-.0*j,1.62+.29*(i+.5*(j%2))+g.normal(0,.015)*1.,p+j*.105); B_.add(np.concatenate(K.V)@R.T+o,np.concatenate(K.Q),0,g.random())
            if j<2: K=TH.sandbag(g); o=F(333.10+g.normal(0,.02),1.66+.29*(i+.5*(j%2)),p+j*.105); B_.add(np.concatenate(K.V)@R.T+o,np.concatenate(K.Q),0,g.random())
    put(Q,'sandbags',B_,[D['linen']],60)
    # tools at the water
    lean(L,'rusted_spade_01',340.35,-1,p,13.,'down',20.); lean(L,'picke_dirty_01',340.95,-1,p,11.,'up',80.); sets(L,'wooden_bucket_01',339.55,-2.15,p,40.)
    # somebody comes here once a year: a seat, a crate as a table, candles, flowers, strokes on the wall
    h,lo,hi=sets(W,'wooden_crate_02',320.62,-2.20,p,90.); sets(W,'wooden_stool_01',319.80,-2.16,p,18.); lean(W,'wooden_broom',321.92-.55,-1,p,9.,'down',8.); sets(W,'small_oil_can_01',321.78,-2.33,p,70.)
    K=TH.rag(g); setk(K,320.42,-2.12,p+h,30.,True); put(W,'cloth',K,[D['linen']],70); C=Kit(); q=p+h
    for x,y,c in((.02,.24,.052),(.09,.19,.031),(-.05,.30,.018),(.12,.29,.012)): K=TH.candle(c,g); R=slope(320.62); o=F(320.62,-2.20,q)+R@np.array([x,y,.002]); K.V=[np.asarray(v)@TU.local(320.62)[0].T+o for v in K.V]; [C.add(v,f-sum(len(w) for w in K.V[:i]),int(m[0]),1.) for i,(v,f,m) in enumerate(zip(K.V,K.Q,K.QM))]
    put(W,'candles',C,[D['wax'],D['old']]); G_=TH.jar(); S,P=TH.flowers(g); [setk(K,320.55,-2.30,q+.002) for K in(G_,S,P)]; put(W,'jar',G_,[D['glass']]); put(W,'stems',S,[straw],70); put(W,'petals',P,[petal,straw],70)
    V,T,A,n=[],[],[],0
    for v,f,age in TH.strokes(g): a,b=WL.lay(v,-1,319.72,1.16,.0012,.05,f); V.append(a); T.append(b+n); A.append(np.full(len(a),age)); n+=len(a)
    V,T,A=np.concatenate(V),np.concatenate(T),np.concatenate(A); mesh('strokes',V,T,mat=D['chalk'],coll=W,uv=np.stack([V[:,2],V[:,1]],1),attrs=dict(a=.4+.6*A,tone=.35*(1-A),cr=0*A,cav=0*A,wet=0*A))
def bed_places():
    """where the pieces of the old track lie: metre and number of the piece"""
    g=np.random.default_rng(3); q=[]; i=0
    while 272.72+i*1.86<299.4: u=272.72+i*1.86; q.append((u,int(g.choice(3,p=(.5,.3,.2) if u<285 else (.2,.4,.4))),int(g.integers(2)))); i+=1
    i=0
    while 302.42+i*1.86<342.6: q.append((302.42+i*1.86,3+int(g.random()<.45),int(g.integers(2)))); i+=1
    return q
def place(b):
    import st_siding_solid as SO
    G=lambda *p:np.c_[MG[:,:3],times(MG,p)]; op='open rock_gate'; deg=math.degrees
    if want('rock') or want('track'): C=RO.cave()
    if want('rock'):
        for i in range(4): b.model('siding_cave_%d'%i,'tunnel',[MC])
        b.model('siding_wall','tunnel',[MG],shape=SO.room())
    if want('cave'):
        b.model('siding_wires','track',[MC]); b.model('points_stand','track',[MC]); b.model('old_stop','track',[CA.stop_place()],solid='wood',e=.04,least=.3); b.model('end_post','track',[SIDE.M(287.4,-.28,0.,yaw=11.)@np.eye(4)]); b.model('cable_pits','track',[MC])
        M=CA.lever_frame(); b.thing('points_lever','points_lever',M,turn=(0,1,0,129.6,1.3),when=op,sound='lever_click')
    if want('gate'):
        b.model('gate_works','tunnel',[MG]); b.model('gate_chamber','tunnel',[MG]); t=GA.TIME; w=GA.WAY; q=w/GA.CR
        b.thing('rock_gate','rock_gate',MG,slide=(-w,0,0,t),when=op,sound='gate',boxes=[(-2.6,-.02,.0,2.62,.56,5.42)])
        for i,x in enumerate(GA.ROLL): b.thing('gate_rollers_%d'%i,'gate_rollers',G(x,GA.BY,5.742),slide=(-w,0,0,t),turn=(0,1,0,-deg(w/.11),t),when=op)
        b.thing('gate_weight','gate_weight',G(GA.WX,GA.CY,GA.WZ),slide=(0,0,-w,t),when=op,sound='chain_falls')
        b.thing('gate_shaft','gate_shaft',G(0,GA.CY,GA.CZ),turn=(1,0,0,-deg(q),t),when=op); b.thing('gate_standing_shaft','gate_standing_shaft',G(GA.UX,GA.CY,GA.CZ),turn=(0,0,1,deg(q),t),when=op); b.thing('gate_upper_wheel','gate_upper_wheel',G(GA.UX,GA.CY,GA.VZ),turn=(1,0,0,deg(q),t),when=op)
        k=deg(q)*.12/GA.GR; b.thing('gate_big_wheel','gate_big_wheel',G(GA.GX,GA.CY,GA.GZ),turn=(1,0,0,-k,t),when=op); PY,PZ=GA.CY-(GA.GR+GA.PR)*math.cos(.62),GA.GZ+(GA.GR+GA.PR)*math.sin(.62); b.thing('gate_pinion','gate_pinion',G(GA.GX,PY,PZ),turn=(1,0,0,k*GA.MUL,t),when=op); b.thing('gate_fan','gate_fan',G(GA.GX,PY,PZ+.42),turn=(1,0,0,-k*GA.MUL*GA.FAN,t),when=op)
        for z,n in zip(GA.DOGS,'ab'): b.thing('gate_dog_'+n,'gate_dog',G(GA.DX,GA.DY,z),turn=(0,0,1,82.,.8),when='used gate_lever_'+n,sound='lever_click')
    if want('track'):
        for n in ('siding_points','siding_sleepers','siding_stones','siding_rails_0','siding_rails_1','siding_trough','siding_cables'): b.model(n,'track',[MC])
        b.model('siding_ground','track',[MC],shape=SO.cave(C)); b.model('siding_rocks','track',[MC],solid='rock',e=.07,least=.40)
        P=[[] for _ in range(5)]
        for u,k,f in bed_places():
            a,e=SIDE.p(u),SIDE.p(u+1.86); d=(e-a)/np.linalg.norm(e-a); r=np.array([d[1],-d[0],0.]); r/=np.linalg.norm(r); w=np.cross(r,d); P[k].append(np.c_[np.stack([-r,-d,w],1),e] if f else np.c_[np.stack([r,d,w],1),a])
        for k in range(5): b.model('siding_bed_%d'%k,'track',P[k])
        b.thing('gate_heap','gate_heap',MG,gone=op,boxes=[(-2.7,-1.55,-.9,3.0,-.05,.10),(-2.6,-.95,.0,2.7,-.05,.38)]); b.thing('gate_heap_clear','gate_heap_clear',MG,shown=op); b.thing('point_blades','point_blades',np.c_[MC[:,:3],times(MC,TR.PIV)],turn=(0,0,1,deg(TR.ANG),1.3),when=op)
    if want('tunnel'):
        for n in ('siding_tunnel_0','siding_letters','siding_fittings','siding_buffer'): b.model(n,'tunnel',[MT])
        import st_lib; no=not os.path.exists(st_lib.PL+'st_gallery.json')           # as long as the gallery is not there nobody may walk out of the opening into nothing
        b.model('siding_tunnel_1','tunnel',[MT],shape=SO.tunnel(BOXES,no))
        if no: b.model('siding_closed','tunnel',[MT]); print('there is no gallery yet: a plate closes the opening at metre 336.6. When the gallery is placed: st.sh siding place')
        lv=lambda m:SIDE.M(m,-2.66,.24,level=True); b.model('lever_stand','tunnel',[lv(m) for m in TU.LEV]); b.model('drain_pipe','tunnel',[SIDE.M(326.,-2.23,.58,level=True)])
        for n,m in zip('ab',TU.LEV): b.thing('gate_lever_'+n,'gate_lever',lv(m),turn=(1,0,0,-50.,1.1),when='used gate_lever_'+n,sound='lever_click')
        b.thing('drain_wheel','drain_wheel',SIDE.M(326.,-2.23,.58,level=True),turn=(0,0,1,900.,5.),when='used drain_valve',sound='hatch')
        for on_ in(0,1): b.model(('siding_lamp','siding_lamp_on')[on_],'tunnel',[SIDE.M(u,-2.5,TU.LZ,level=True) for u,o in TU.LAMPS if o==on_])
        for u,o in TU.LAMPS:
            if o: M=SIDE.M(u,-2.5,TU.LZ,level=True); b.lamp(times(M,(.20,0,-.02)),M[:,0]*.9-np.array([0,0,.35]),(1.,.60,.28),190.,9.,(72.,89.),.04)
        pool(b)
    if want('store'): [b.model(n,'tunnel',[MT]) for n in ('siding_left','siding_right','siding_visitor')]
    if not PART:
        b.spot('rock_gate        thing siding:300:0.00,1.60           14  the painted concrete gate that looks like rock     | Look at the wall'); b.spot('gate_lever_a     thing siding:302.6:-2.30,1.00         2  the left lever of the gate | Pull the lever'); b.spot('gate_lever_b     thing siding:314.6:-2.30,1.00         2  the right lever of the gate | Pull the lever'); b.spot('drain_valve      thing siding:326:-2.20,0.60           2  the valve of the drain | Open the drain'); b.spot('siding_points    spot  rail:254                       8  the points of the siding'); b.spot('siding_end       spot  siding:336.6:-2.30,-0.40       3  where the gallery comes into the hidden siding')
BOXES=[(320.95,323.05,1.80,2.5,-.3,.67,'wood'),(323.05,325.06,1.88,2.5,-.3,.72,'wood'),(325.06,326.42,1.88,2.5,-.3,.28,'wood'),(326.42,329.05,2.05,2.5,-.3,.76,'wood'),(329.05,331.42,1.50,2.5,-.3,.10,'wood'),(332.92,333.75,1.46,2.5,-.3,.22,'stone'),(319.60,321.22,-2.5,-1.92,-.3,.27,'wood')]      # what stands in the siding tunnel: metres, right, height, stuff
def pool(b):
    """the water that rises: a flat surface a little larger than the tunnel between metre 322 and its end"""
    import glm; x0,x1=322.,344.6; u=np.linspace(x0,x1,47); n=np.linspace(-2.62,2.62,12); U_,N_=np.meshgrid(u,n,indexing='ij'); P=SIDE.p(U_.ravel())+SIDE.right(U_.ravel())*N_.ravel()[:,None]; z0,z1=269.45,270.55; c=np.r_[P[:,:2].mean(0).round(1),z0]; v=np.c_[P[:,:2]-c[:2],0*P[:,0]]; f=gridf(47,12); f=f if normals(v,f)[:,2].mean()>0 else f[:,::-1]
    o='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg/story/'; os.makedirs(o,exist_ok=True); no=np.zeros_like(v); no[:,2]=1; k=glm.write(o+'siding_pool.glm',v.astype(np.float32),no.astype(np.float32),np.zeros((len(v),0),np.float32),f.astype(np.uint32),[['lake_game',0,len(f)]],step=.01,nbit=8,name='story/siding_pool',lib='water_game',kind='water'); print('siding_pool',len(f),'triangles',k,'bytes, middle',c.round(2).tolist())
    wet=[]; e=np.linspace(x0,344.5,10)
    for a,q in zip(e[:-1],e[1:]): w=np.concatenate([SIDE.p([a,q])+SIDE.right([a,q])*s for s in(-2.5,2.5)]); wet.append((*w[:,:2].min(0),*w[:,:2].max(0)))
    b.thing('siding_pool','siding_pool',np.c_[np.eye(3),c],slide=(0,0,z1-z0,300.),when='water rise',wet=wet)
run('siding',build,place)
