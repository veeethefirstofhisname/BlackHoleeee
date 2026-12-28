"""small things of the story that lie in the train of today, and the solid shape of a coach. The train itself: st_coach_body.py (coach), st_coach_loco.py with st_coach_cab.py (engine), st_coach_kit.py; drawn pictures: st_coach_pics.py
models: watch (the silver pocket watch J. S. on its strap, with the note), timetable_book (the old book of the driver, open, with the paper band of the bank), bag_case, bag_case_brown, bag_basket (luggage for the racks)
the solid shape (floor, walls, seats, tables, vestibules, open doors) is written to game/solid/coach.npz"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_lib import *
import st_coach_pics as PIC
TABLE=1.7592; DESK=2.245                                                               # tops of a table in the coach and of the right desk in the cab
WATCH=at(-.780,2.205,TABLE,62.); BOOK=at(.450,5.500,DESK,3.)
# ---------------------------------------------------------------- models
def pictures():
    f=[PIC.TX+n+'.png' for n in('book','note','watch','watch_n','watch_r')]; me=H+'st_coach_pics.py'
    if all(os.path.exists(p) and os.path.getmtime(p)>os.path.getmtime(me) for p in f): return
    r=subprocess.run([B+'venv/bin/python','-W','ignore',me],capture_output=True,text=True); assert r.returncode==0 and all(map(os.path.exists,f)),r.stderr[-600:]; print(r.stdout.strip())
def printed(name,file,rough=.82):
    """paper or cloth with a drawn picture"""
    m,t=material(name); x=t('TexImage',{0:t('UVMap',uv_map='UVMap').outputs[0]}); x.image=bpy.data.images.load(PIC.TX+file+'.png',check_existing=True); x.image.colorspace_settings.name='sRGB'; t.surf(t('BsdfPrincipled',{'Base Color':x.outputs[0],'Roughness':rough,'Specular IOR Level':.35})); return m
class Sheets:
    """surfaces with picture coordinates: grids of points, each with its own rectangle of the picture"""
    def __init__(s): s.V=[]; s.F=[]; s.U=[]; s.n=0
    def grid(s,X,uv,flip=False,u=None,v=None):
        """X rows x columns x 3; the columns run along u, the rows along v of the rectangle uv=(u0,v0,u1,v1)"""
        X=np.asarray(X,float); n,m=X.shape[:2]; u=np.linspace(0,1,m) if u is None else np.asarray(u); v=np.linspace(0,1,n) if v is None else np.asarray(v); uu,vv=np.meshgrid(uv[0]+(uv[2]-uv[0])*u,uv[1]+(uv[3]-uv[1])*v); r,c=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij'); a=(r*m+c).ravel(); q=np.stack([a,a+1,a+m+1,a+m],1)+s.n
        s.V.append(X.reshape(-1,3)); s.U.append(np.stack([uu,vv],-1).reshape(-1,2)); s.F.append(q[:,::-1] if flip else q); s.n+=n*m
    def mesh(s,c,name,mat,sharp=50):
        v,f,u=np.concatenate(s.V),np.concatenate(s.F),np.concatenate(s.U); me=bpy.data.meshes.new(name); me.from_pydata(v.tolist(),[],f.tolist()); me.uv_layers.new(name='UVMap').data.foreach_set('uv',u[f.ravel()].ravel().astype(np.float32)); me.materials.append(mat); me.validate(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp)); o=bpy.data.objects.new(name,me); c.objects.link(o); return o
def book():
    """the pages in the middle of the winter 1973/74. x to the right, y to the upper edge of the pages, foot of the cover at z 0"""
    c=model('timetable_book'); m=printed('coach_book','book'); S=Sheets(); R=PIC.R; pw,ph,cb=.120,.174,.0026; g=np.random.default_rng(6)
    crest=lambda s,t:np.interp(s,[0,.03,.08,.18,.35,.60,1.],[.10*t,.62*t,t+.0016,t+.0032,t+.0026,t+.0010,t])
    top={}
    for sd,t in((-1,.0086),(1,.0066)):
        s=np.r_[0,.012,.03,.05,.08,.12,.18,np.linspace(.25,1,20)]; y=np.linspace(-ph/2,ph/2,27); X,Y=np.meshgrid(s*pw,y); Z=cb+crest(X/pw,t)
        wave=sum(a*np.sin(X*k+Y*l+p) for a,k,l,p in((.00035,60,45,g.uniform(0,6)),(.00025,95,-70,g.uniform(0,6)),(.0002,30,120,g.uniform(0,6))))*np.clip(X/pw*2-.4,0,1); curl=(.0075 if sd>0 else .0035)*np.exp(-(((X-pw)/.026)**2+((Y+ph/2)/.030)**2))+.0016*np.exp(-(((X-pw)/.03)**2+((Y-ph/2)/.04)**2)); Z=Z+np.maximum(wave,-.0004)+curl; edge=pw-.0008*np.abs(np.sin(y*140.))
        P=np.stack([sd*np.minimum(X,edge[:,None]),Y,Z],-1); uv=R['right' if sd>0 else 'left']; S.grid(P,uv,flip=sd<0,u=s if sd>0 else 1-s); top[sd]=(s*pw,cb+crest(s,t))
        # cut edges: outside, above and below
        lo=P[:,-1].copy(); lo[:,0]=sd*(pw-.0016); lo[:,2]=cb; e=R['edge']; k=np.linspace(0,1,5)[:,None,None]; S.grid(lo[None]*(1-k)+P[:,-1][None]*k,e,flip=sd<0)
        for i,f in((0,False),(-1,True)): a=P[i].copy(); b=a.copy(); b[:,2]=cb; S.grid(b[None]*(1-k)+a[None]*k,e,flip=f if sd>0 else not f)
        # board of the cover with worn cloth, its rim
        x0,x1,y1,q=.0050,.1246,.0896,R['cloth']; bx=lambda z,d=0.:np.array([[(sd*x0,-y1-d,z),(sd*(x1+d),-y1-d,z)],[(sd*x0,y1+d,z),(sd*(x1+d),y1+d,z)]]); n=9; I=lambda A:np.array([[A[0,0]*(1-u)*(1-v)+A[0,1]*u*(1-v)+A[1,0]*(1-u)*v+A[1,1]*u*v for u in np.linspace(0,1,n)] for v in np.linspace(0,1,n)]); S.grid(I(bx(cb,-.0006)),q,flip=sd<0)
        a,b=bx(cb,-.0006),bx(cb-.0008); d=bx(0.); rim=lambda A:np.array([A[0,0],A[0,1],A[1,1],A[1,0]]); S.grid(np.stack([rim(d),rim(b),rim(a)]),q,flip=sd<0)
    # cloth of the back, a loose leaf that has slipped out
    q=R['cloth']; S.grid(np.array([[(x,y,.0012+.0010*(1-(x/.0056)**2)) for x in np.linspace(-.0056,.0056,7)] for y in np.linspace(-.0890,.0890,5)]),q)
    w=math.radians(-2.2); L=np.array([[(.010+u*pw,-ph/2+v*ph) for u in np.linspace(0,1,9)] for v in np.linspace(0,1,12)]); L=np.stack([L[...,0]*math.cos(w)-L[...,1]*math.sin(w)-.0015,L[...,0]*math.sin(w)+L[...,1]*math.cos(w)-.0010,np.full(L.shape[:2],cb+.0043)],-1); u0,v0,u1,v1=R['left']; blank=(u0+(u1-u0)*.12,v0+(v1-v0)*.03,u0+(u1-u0)*.86,v0+(v1-v0)*.13); S.grid(L,blank); S.grid(L-[0,0,.0002],blank,flip=True)
    # the band of the bank bridges the fold
    xs=np.r_[-top[-1][0][::-1],top[1][0]]; zs=np.r_[top[-1][1][::-1],top[1][1]]; s=np.linspace(-.110,.054,60); z=np.interp(s,xs,zs); i,j=np.argmax(np.where(s<0,z,0)),np.argmax(np.where(s>0,z,0)); z[i:j+1]=np.interp(s[i:j+1],[s[i],s[j]],[z[i],z[j]]); z=z+.0008+.0030*np.clip((s-.036)/.018,0,1)**2; w=math.radians(1.6); G=np.array([[(a,b,h) for a,h in zip(s,z)] for b in np.linspace(-.012,.012,5)]); G=np.stack([G[...,0]*math.cos(w)-G[...,1]*math.sin(w),G[...,0]*math.sin(w)+G[...,1]*math.cos(w)-.0750,G[...,2]],-1); S.grid(G,R['band']); S.grid(G-[0,0,.00015],blank,flip=True); S.mesh(c,'book',m)
def watch():
    """lies on its back, the bow points to +y. Zero point: middle of the case on the table"""
    c=model('watch'); s=.82; A_=np.array([[1.,0,0],[0,0,1.],[0,-1.,0]]); n='vintage_pocket_watch'; kw=dict(size=s,centre=False,at=(0,0,.0069*s)); o=scan(c,n,only=n+'$',axis=A_,**kw)
    IM={}
    for key,file,cs in(('_diff','watch','sRGB'),('_nor','watch_n','Non-Color'),('_rough','watch_r','Non-Color')): im=bpy.data.images.load(PIC.TX+file+'.png',check_existing=True); im.colorspace_settings.name=cs; IM[key]=[im,0]          # made over in st_coach_pics.py: silver, no names of others, the letters J. S. 1961. engraved on the back, hands at twenty to seven
    for m in {m for q in c.objects for m in q.data.materials}:
        for x in m.node_tree.nodes:
            if x.bl_idname=='ShaderNodeTexImage' and x.image:
                for key in IM:
                    if key in x.image.filepath: x.image=IM[key][0]; IM[key][1]+=1; break
    assert all(k for _,k in IM.values()),'a picture of the watch was not found'; o.data.materials[0]=borrow('houses','window_glass')                                                  # the first material of the scan is its glass
    me=o.data; cap=sorted({i for p in me.polygons if p.material_index==2 for i in p.vertices}); assert 20<len(cap)<600; v=np.array([me.vertices[i].co for i in cap]); mid=(v[:,:2].min(0)+v[:,:2].max(0))/2; assert np.hypot(*mid)<.0006; v[:,:2]=(v[:,:2]-mid)*.46          # the nut that holds the hands: polished, on their axis, and not wider than they are
    for i,q in zip(cap,v): me.vertices[i].co=q
    K=Kit()
    # ring and strap: brown leather, two rows of stitches, a stud, the end cut to a point
    a=np.linspace(0,2*np.pi,41)[:-1]; tl=math.radians(24); K.tube([(.0052*math.cos(q),.0432+.0052*math.sin(q)*math.cos(tl),.0050+.0052*math.sin(q)*math.sin(tl)) for q in a],.00075,10,1,close=True)
    y=np.r_[np.linspace(.0462,.060,8),np.linspace(.064,.138,30)]; z=.0020+.0042*np.exp(-((y-.0462)/.010)**2)+.0011*np.sin((y-.06)*60)*np.clip((y-.06)/.02,0,1)*np.clip((.138-y)/.02,0,1)*.6+.0016*np.clip((y-.118)/.02,0,1)**2; w=np.clip((.1385-y)/.0105,.06,1.)**.75; w=w*np.clip((y-.0440)/.006,.35,1); T_=np.stack([np.zeros(len(y)),np.gradient(y),np.gradient(z)],1); T_/=np.linalg.norm(T_,axis=1,keepdims=True); N=np.cross([1.,0,0],T_)
    prof=[(-.0068,-.0006),(-.0065,-.0010),(.0065,-.0010),(.0068,-.0006),(.0068,.0006),(.0062,.0011),(-.0062,.0011),(-.0068,.0006)]; K.sweep(prof,[((0,b,h),(q,0,0),n_) for b,h,q,n_ in zip(y,z,w,N)],m=2)
    for b in np.arange(.054,.128,.0030):
        i=np.interp(b,y,np.arange(len(y))); h=np.interp(b,y,z); e=np.interp(b,y,w); [K.tube([(q*e*.0053,b-.0009,h+.0009),(q*e*.0053,b-.0004,h+.0013),(q*e*.0053,b+.0004,h+.0013),(q*e*.0053,b+.0009,h+.0009)],.00022,5,3) for q in(-1,1)]
    K.lathe((0,.0585,np.interp(.0585,y,z)+.0009),(0,0,1),[(0,.0026),(.0007,.0026),(.0013,.0017),(.0015,0)],24,1)
    metal=plain('watch_ring',(.60,.585,.555),.30,1.,var=.10,scale=300.); me.materials[2]=metal
    put(c,'strap',K,[metal,metal,plain('watch_strap',(.080,.034,.014),.52,var=.45,scale=260.,spec=.45),plain('watch_thread',(.46,.36,.22),.85)],sharp=45)
    # the note below it: folded once and once again, its corners have lifted
    S=Sheets(); w=math.radians(74.); u,v=np.meshgrid(np.linspace(-.032,.032,25),np.linspace(-.024,.024,19)); x=u*math.cos(w)-v*math.sin(w)+.002; y=u*math.sin(w)+v*math.cos(w)+.098; lift=.0019*np.exp(-(u/.004)**2)*0+.0024*np.abs(u/.032)**1.5+.0018*np.abs(v/.024)**1.6+.0010*np.exp(-(np.abs(u)/.003))+.0008*np.exp(-(np.abs(v)/.003)); far=np.clip(np.abs(x)-.0066,0,1); h=.0003+lift*(1-np.exp(-(far/.010)**1.5)); G=np.stack([x,y,h],-1); S.grid(G,(0,0,1,1)); S.grid(G-[0,0,.00018],(.03,.045,.97,.115),flip=True); S.mesh(c,'note',printed('coach_note','note',.88),60)
def bags():
    """lying suitcases: handle to -y. Baskets stand"""
    for name,big,tint in(('bag_case',.88,(1.,1.,1.)),('bag_case_brown',.80,(1.,.70,.62))):          # the other suitcase of the scan is covered with stickers of real places: not used
        c=model(name); o=scan(c,'vintage_suitcase',only='suitcase_01',axis=np.array([[1.,0,0],[0,0,-1.],[0,1.,0]]),size=big,tint=tint); v=np.zeros(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); lo,hi=v.min(0),v.max(0); v-=[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]]; o.data.vertices.foreach_set('co',v.ravel()); o.data.update(); print('BAG',name,(hi-lo).round(3).tolist())
    scan(model('bag_basket'),'wicker_basket_01',size=1.05)
def build(): pictures(); watch(); book(); bags()
# ---------------------------------------------------------------- solid shape of a coach, by hand
FL,XW,YE=1.020,1.300,9.900
def shape():
    """y of the coach runs to the engine. What stands in the two vestibules is the same, turned by half a circle"""
    S=Solid(); bx=lambda x0,y0,z0,x1,y1,z1,k='wood':S.box((x0,y0,z0),(x1,y1,z1),k); D0,D1=7.055,7.805
    # floor, and the plates in the bellows, which reach a little into the next carriage
    bx(-XW-.06,-8.985,FL-.10,XW+.06,8.985,FL); [bx(-.60,s*8.95,FL-.10,.60,s*YE,FL,'metal') for s in(1,-1)]
    # side walls up to the glass of the roof: the door at the front is on the right, the one at the back on the left
    for s in(1,-1):
        a,b=(D0,D1) if s>0 else (-D1,-D0)
        for y0,y1 in((-9.10,a),(b,9.10)): bx(s*XW,y0,FL-.05,s*(XW+.06),y1,2.70); S.quad(*[(s*x,y,z) for x,y,z in(((XW,y0,2.70),(XW,y1,2.70),(.98,y1,3.32),(.98,y0,3.32)) if s>0 else ((XW,y1,2.70),(XW,y0,2.70),(.98,y0,3.32),(.98,y1,3.32)))],'wood')
        bx(s*XW,a,2.95,s*(XW+.06),b,3.10); [bx(s*1.150,s*7.43-.35,z-.035,s*1.352,s*7.43+.35,z,'metal') for z in(.800,.555)]
    bx(-1.05,-9.10,3.32,1.05,9.10,3.38)
    for s in(1,-1):
        T=np.array([[s,0,0,0],[0,s,0,0],[0,0,1.,0]],float); q=lambda x0,y0,z0,x1,y1,z1,k='wood':S.box((x0,y0,z0),(x1,y1,z1),k,T)
        for x in((-XW,-.450),(.450,XW)): q(x[0],8.985,FL,x[1],9.110,3.32)                      # end wall, its opening is .90 x 1.96
        q(-.450,8.985,2.980,.450,9.110,3.32); [q(*sorted((e*.471,e*.620))[:1],9.110,FL-.05,sorted((e*.471,e*.620))[1],YE,3.05,'metal') for e in(1,-1)]; q(-.620,9.110,2.985,.620,YE,3.05,'metal')
        for x in((-XW,-.405),(.405,XW)): q(x[0],6.755,FL,x[1],6.805,3.32)                      # partition to the vestibule
        q(-.405,6.755,3.090,.405,6.805,3.32); q(.650,7.972,FL,XW,8.985,3.32); q(-1.085,8.700,FL,-.560,8.985,2.030)
        if s>0: q(-1.255,6.870,FL,-.640,8.300,2.900)                                           # luggage rack
        else: q(-XW,6.805,FL,-.520,8.250,3.32)                                                  # toilet
    # seats in groups of four around a table
    for y in(-5.6,-4.0,-2.4,-.8,.8,2.4,4.0,5.6):
        for s in(1,-1):
            bx(s*.350,y-.250,1.732,s*XW,y+.250,1.7592)
            for e in(1,-1): bx(s*.285,y+e*.260,FL,s*1.260,y+e*.670,1.500); bx(s*.285,y+e*.660,FL,s*1.260,y+e*.800,2.290)
    return S
def place(b):
    b.model('timetable_book','thing'); b.model('watch','thing'); [b.model(n,'thing') for n in('bag_case','bag_case_brown','bag_basket')]
    b.thing('watch','watch',WATCH,on='coach_1',gone='used watch_table',sound='pick_up'); b.thing('timetable_book','timetable_book',BOOK,on='loco')
    # racks at the front of every coach: boards at z 1.640 and 2.280, x -1.25 .. -.64, y 6.87 .. 8.30
    lo,hi=1.6525,2.2925
    for n,L in((1,(('bag_case',-.955,7.28,lo,88),('bag_basket',-.930,7.98,lo,12),('bag_case_brown',-.945,7.60,hi,93))),(2,(('bag_case_brown',-.950,7.86,lo,-91),('bag_basket',-.940,7.20,hi,-20))),(3,(('bag_case',-.950,7.50,hi,90),)),(4,(('bag_basket',-.930,7.30,lo,31),('bag_case_brown',-.950,7.88,hi,87)))):
        for i,(m,x,y,z,w) in enumerate(L): b.thing('coach_%d_bag_%d'%(n,i+1),m,at(x,y,z,w),on='coach_%d'%n)
    b.S['coach']=shape(); b.slots(dry=['coach_book','coach_note','watch_ring','watch_strap','watch_thread','ph_vintage_pocket_watch_1','ph_vintage_suitcase_0','ph_vintage_suitcase_1','ph_wicker_basket_01_0'],both=['coach_note'])
    b.J['pictures'].update({'st_coach_book':'two pages of an old timetable with notes in pencil and ink, the paper band of a bank, drawn for the game','st_coach_note':'three lines in pencil on a leaf from a pad, drawn for the game','st_coach_watch':'colours of the scanned pocket watch of Poly Haven (CC0), made over as silver, without a word on the dial','st_coach_watch_n':'relief of the scanned pocket watch of Poly Haven (CC0): two names of others taken out, the letters J. S. 1961. engraved','st_coach_watch_r':'roughness of the same scan, made over in the same way'})
    b.spot('watch_table         thing    in:coach_1:-0.76,2.22,1.77           1.6   the watch on your table | Pick up the watch                                new')
if __name__=='__main__': run('coach',build,place)
