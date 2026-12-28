"""what hangs on walls and what closes the jetty. Everything has its back at y=0, looks to +y, x to the left of the reader's right hand (as in all models that look along +y); zero point: the middle"""
from st_things_shape import *
from st_things_rail import print_
def pframe(K,w,h,O,m=I.oak,bar=.018,deep=.020,mat=.0,picture=None,pane=True,tilt=0.,face=None,capt=None,wire=False):
    """a small picture frame that looks to +y: w,h of the picture"""
    a=math.radians(tilt); X=np.array([-math.cos(a),0,-math.sin(a)]); Z=np.array([math.sin(a)*1,0,math.cos(a)]); Z=np.cross((0,1,0),X)*1.; Z=np.cross(np.array([0,1.,0]),X); O=np.asarray(O,float); Y=np.array([0,1.,0]); W,H=w+2*mat,h+2*mat
    K.box(O+Y*.003,(W+.010,.004,H+.010),R=np.stack([X,Y,np.cross(X,Y)],1) if 0 else np.stack([-X,Y,Z],1),m=I.kraft,r=.0006); prof=[(-.004,.0055),(-.004,.011),(.002,deep-.002),(.007,deep),(bar-.004,deep-.004),(bar,deep-.010),(bar,.0),(.004,.0)]; moulding(K,W,H,prof,m,O,X,Z,.0016)
    if mat: K.plate([(-W/2,-H/2),(W/2,-H/2),(W/2,H/2),(-W/2,H/2)],.0010,O+Y*.0064,X,Z,holes=[[(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]],m=I.cream if face is None else face,r=.0003)
    if picture: print_(K,picture,O+Y*.0050,(w,h),X,Z,.0008)
    if pane: glass(K,W+.006,H+.006,O+Y*.0085,X,Z,.0012)
CAPT=['bridge','arches','engine','church','houses','dam','tunnel','camp','carriage','mountain']
def photo_wall(K):
    """the board beside the church door. 1.30 m wide. In the middle the picture of the night train (a model of its own: photo_1974_framed)"""
    W,H=1.30,1.16; w,h=W/2,H/2; back=.045
    # four boards of the back, two battens behind them, frame, and a small roof
    n=8; bh=H/n; [K.box((K.g.normal(0,.0008),back,-h+bh*(i+.5)),(W-.02,.018,bh-.0025),m=I.pine,r=.0025,ins=.004) for i in range(n)]; [K.box((s*.46,back-.027,0),(.06,.036,H-.04),m=I.raw,r=.003) for s in(-1,1)]
    fr=[(-.012,.024),(-.012,.062),(-.006,.070),(.040,.070),(.048,.062),(.048,.024)]; moulding(K,W,H,fr,I.oak,(0,0,0),(-1,0,0),(0,0,1),.004,seg=3); [K.many([(sx*(w+.020),.0702,sz*(h+.020)) for sx in(-1,1) for sz in(-1,1)],(0,1,0),screw(.0045,I.brass))]
    for i,(y0,y1,z0,z1) in enumerate([(-.0,.088,.105,.076),(.070,.158,.0835,.055)]): p,q=np.array((0,y0,h+z0)),np.array((0,y1,h+z1)); d=unit(q-p); R=np.stack([(1.,0,0),d,np.cross((1.,0,0),d)],1); K.box((p+q)/2,(W+.24,np.linalg.norm(q-p),.016),R,m=I.oak,r=.0025,ins=.004)
    [K.plate([(0,0),(.150,0),(.150,.018),(.0,.066)],.022,(s*(w-.02)-.011,.0,h+.048),(0,1,0),(0,0,1),m=I.oak,r=.002) for s in(-1,1)]
    print_(K,'title',(0,back+.0135,h-.078),(.88,.110),(-1,0,0),(0,0,1)); K.box((0,back+.011,h-.078),(.905,.005,.130),m=I.enamel,r=.0015); screws(K,[(a*.44,back+.0135,h-.078) for a in(-1,1)],(0,1,0),.0035,I.brass)
    g=np.random.default_rng(14); slots=[(-1.5,1),(-.5,1),(.5,1),(1.5,1),(-1.5,0),(1.5,0),(-1.5,-1),(-.5,-1),(.5,-1),(1.5,-1)]; y=back+.009; mats=[I.oak,I.lacq,I.oak,I.pine,I.oak,I.lacq,I.oak,I.oak,I.lacq,I.pine]
    for i,(c,r) in enumerate(slots):
        x=-c*.298+g.normal(0,.003); z=-.060+r*.318+.022+g.normal(0,.003); hgt=pic.R[CAPT[i]][2]; s_=1.; pframe(K,hgt[0]*s_,hgt[1]*s_,(x,y,z),mats[i],bar=(.014,.018,.012)[i%3],deep=.016+.003*(i%2),mat=(.012 if i%3 else .0),picture=CAPT[i],tilt=float(g.normal(0,.7))); K.cyl((x,y,z+hgt[1]/2+.036),(x,y+.007,z+hgt[1]/2+.038),.0016,8,m=I.brass); cz=z-hgt[1]/2-.043; K.box((x,y+.0012,cz),(.190,.0014,.026),m=I.enamel,r=.0004); print_(K,'cap_'+CAPT[i],(x,y+.0019,cz),(.188,.0245),(-1,0,0),(0,0,1),.0007); [K.lathe((x+a*.088,y+.0024,cz),(0,1,0),[(0,.0030),(.0012,.0026),(.0018,.0)],14,I.brass) for a in(-1,1)]
    # the place in the middle: a pale field where the frame hung, its nail, its caption
    K.box((0,y+.0012,-.232),(.330,.0014,.034),m=I.enamel,r=.0004); print_(K,'cap_night',(0,y+.0019,-.232),(.328,.0325),(-1,0,0),(0,0,1),.0007); [K.lathe((a*.158,y+.0024,-.232),(0,1,0),[(0,.0030),(.0012,.0026),(.0018,.0)],14,I.brass) for a in(-1,1)]; [K.cyl((a*.10,y-.01,.108),(a*.10,y+.012,.111),.0017,10,m=I.brass) for a in(-1,1)]
NIGHT=(.340,.240)
def night_frame(K,empty):
    """the frame in the middle of the board, zero point its middle: with the photograph or with its empty card"""
    pframe(K,*NIGHT,(0,0,0),I.oak,.024,.022,picture=None if empty else 'night_wall',pane=not empty)
    if empty: print_(K,'empty',(0,.0050,0),NIGHT,(-1,0,0),(0,0,1))
def bell_frame(K):
    """the certificate of the bells with the first banknote and its band, behind glass, in a gilded frame of 1974"""
    w,h=.300,.400; X,Z=np.array((-1.,0,0)),np.array((0,0,1.)); K.box((0,.006,0),(w+.05,.006,h+.05),m=I.pine,r=.001); prof=[(-.005,.012),(-.005,.017),(.004,.020),(.010,.031),(.018,.034),(.026,.031),(.030,.024),(.036,.022),(.040,.016),(.040,.0),(.004,.0)]; moulding(K,w,h,prof,I.oak,(0,0,0),X,Z,.002,seg=3); moulding(K,w,h,[(-.0055,.0165),(-.0055,.0185),(.0035,.0215),(.0045,.0195)],I.brass,(0,0,0),X,Z,.0005)
    print_(K,'bell',(0,.0095,0),(w,h),X,Z)
    q=lambda nm,O,size,tilt,off:(lambda a:print_(K,nm,O,size,(-math.cos(a),0,-math.sin(a)),(-math.sin(a)*-1,0,math.cos(a)),off))(math.radians(tilt))
    note(K,'bellnote',(0,.0112,-.098),.170,.088,3.,m=I.docs); band_round(K,'band_bell',(0,.0118,-.098),.172,.030,-24.,.0014)
    glass(K,w+.008,h+.008,(0,.0150,0),X,Z,.0015); [K.box((s*.10,.003,h/2+.030),(.030,.004,.020),m=I.brass,r=.001) for s in(-1,1)]; [K.lathe((s*.10,.004,h/2+.050),(0,1,0),[(0,.0045),(.0035,.004),(.005,.002),(.005,0)],14,I.iron,.0005) for s in(-1,1)]; [K.box((s*.10,.0032,h/2+.040),(.012,.0025,.024),m=I.brass,r=.0008) for s in(-1,1)]
def axes(tilt): a=math.radians(tilt); X=np.array([-math.cos(a),0,math.sin(a)]); return X,np.cross((0,1.,0),X)*-1. if np.cross((0,1.,0),X)[2]<0 else np.cross((0,1.,0),X)
def note(K,name,O,w,h,tilt,m=None,bow=.0025,back=False):
    """a paper that lies nearly flat on something that hangs: a little hollow under it"""
    X,Z=axes(tilt); Y=np.cross(X,Z)*1.; Y=Y if Y[1]>0 else -Y; s,q,_=pic.R[name]; U,V=np.meshgrid(np.linspace(-1,1,13),np.linspace(-1,1,7)); P=np.asarray(O,float)+(U*w/2)[...,None]*X+(V*h/2)[...,None]*Z+(.0008+bow*(1-U**2)*(1-V**4)*.6)[...,None]*Y; K.grid(P,np.stack([q[0]+(U+1)/2*(q[2]-q[0]),q[1]+(V+1)/2*(q[3]-q[1])],-1),SHEET[s],.5,np.where((np.abs(U)>.98)|(np.abs(V)>.98),.62,.5))
def band_round(K,name,O,w,h,tilt,lift=.0040,part=None):
    """the paper band laid over it, its ends bent behind: only its front half is seen"""
    X,Z=axes(tilt); s,q,_=pic.R[name]; u0,u1=part or (0.,1.); U,V=np.meshgrid(np.linspace(-1,1,25),np.linspace(-1,1,3)); up=.0010+lift*(1-np.clip(np.abs(U),0,1)**6); P=np.asarray(O,float)+(U*w/2)[...,None]*X+(V*h/2)[...,None]*Z+up[...,None]*np.array([0,1.,0]); a=q[0]+(q[2]-q[0])*u0; b=q[0]+(q[2]-q[0])*u1; K.grid(P,np.stack([a+(U+1)/2*(b-a),q[1]+(V+1)/2*(q[3]-q[1])],-1),SHEET[s],.5,np.where(np.abs(V)>.9,.64,.5))
def house_deed(K):
    """the contract: two sheets, held together at the top by a paper band that runs through a slit, in a flat black frame"""
    w,h=.236,.330; X,Z=np.array((-1.,0,0)),np.array((0,0,1.)); K.box((0,.004,0),(w+.03,.005,h+.03),m=I.kraft,r=.0006); moulding(K,w,h,[(-.004,.010),(-.004,.016),(.0,.020),(.013,.020),(.016,.017),(.016,.0),(.003,.0)],I.lacq,(0,0,0),X,Z,.0012); K.box((0,.0070,0),(w+.004,.0012,h+.004),m=I.felt,r=.0003)
    note(K,'deed2',(.0035,.0082,-.0045),.210,.297,-.9,bow=.0008); note(K,'deed',(0,.0094,0),.210,.297,.5,bow=.0012); band_round(K,'band_deed',(0,.0104,-.0250),.213,.0290,.7,.0016)
    glass(K,w+.006,h+.006,(0,.0140,0),X,Z,.0015); K.box((0,.004,h/2+.022),(.030,.003,.022),m=I.brass,r=.0008); K.lathe((0,.004,h/2+.030),(0,1,0),[(0,.0045),(.003,.004),(.0045,.0018),(.0045,0)],14,I.iron,.0005)
def barn_nail(K):
    """a wrought nail in the post of the barn door, and on it the paper band that a farmer pushed there in 1974. Zero point: where the nail goes into the wood"""
    p=np.array((0,0,0.)); R=rot((1,0,0),-9); K.push(R); K.sweep(rect(.0062,.0058,.0010),[(0,-.004,0),(0,.030,0),(0,.046,.0002)],(0,0,1),m=I.iron); K.lathe((0,.044,.0),(0,1,.02),[(0,.0045),(.0003,.0088),(.0024,.0092),(.0045,.0060),(.0055,0)],11,I.iron,.0008); K.pop()
    s,q,_=pic.R['band_barn']; L=.236; n=64; g=np.random.default_rng(5)                                               # hangs lengthways, pierced near its end, bent by the damp of fifty winters
    u=np.linspace(0,1,n); z=.026-u*L*1.0; y=.024+.010*np.sin(u*5.2)*np.exp(-u*.6)-.012*u+.018*np.clip(u-.72,0,1)*2.6*(1+.4*np.sin(u*30)); y=np.maximum(y,.0045); tw=np.radians(14*np.sin(u*3.1)+26*np.clip(u-.62,0,1)*2.2); x=.004*np.sin(u*4)-.006*u
    v=np.linspace(-1,1,7); hw=.0150*(1-.0*u); V=v[None]; c=np.cos(tw)[:,None]; s_=np.sin(tw)[:,None]; cup=.0022*(V**2); P=np.stack([x[:,None]-V*hw[:,None]*c,y[:,None]+V*hw[:,None]*s_+cup,np.repeat(z[:,None],7,1)],-1); uv=np.stack([q[0]+(1-u[:,None])*(q[2]-q[0])+0*V,q[1]+(1-(V+1)/2)*(q[3]-q[1])+0*u[:,None]],-1); w=np.where((np.abs(V)>.9)|(u[:,None]>.985)|(u[:,None]<.015),.80,.5)
    f=pic.R['tape'][1]; un=np.stack([f[0]+u[:,None]*(f[2]-f[0])+0*V,f[1]+(V+1)/2*(f[3]-f[1])+0*u[:,None]],-1); K.grid(P,uv,I.docs,.5,w,flip=True); K.grid(P+[0,-.0002,0],un,I.docs,.5,w)
# ---- the jetty
def shackle(K,p,R,s=1.,m=None):
    K.push(R,p); t=np.linspace(0,np.pi,17); K.tube(np.concatenate([[(-.013*s,0,-.022*s)],np.stack([-.013*s*np.cos(t),0*t,.013*s*np.sin(t)],1),[(.013*s,0,-.022*s)]]),.0045*s,10,m or I.galv); K.cyl((-.022*s,0,-.020*s),(.024*s,0,-.020*s),.0044*s,12,m=m or I.galv); K.lathe((.018*s,0,-.020*s),(1,0,0),[(0,.0085*s),(.007*s,.0085*s),(.008*s,.006*s),(.008*s,0)],6,m or I.galv,.0006); K.pop()
def posts(K):
    """two new posts of the harbour office, screwed on the end of the jetty: square larch, an iron cap, a ring. Zero point: on the boards in the middle between them"""
    for s in(-1,1):
        x=s*PX; K.box((x,0,.54),(.115,.115,1.06),m=I.raw,r=.006,g=2,ins=.012); K.box((x,0,1.074),(.127,.127,.010),m=I.galv,r=.003); K.lathe((x,0,1.079),(0,0,1),[(0,.052),(.006,.050),(.016,.028),(.020,0)],4,I.galv,.003,x=(1,1,0)) if 0 else None
        for q in(-1,1): K.box((x+q*.0635,0,.15),(.007,.090,.34),m=I.galv,r=.002); K.box((x+q*.1005,0,.0045),(.080,.090,.007),m=I.galv,r=.002); bolts(K,[(x+q*.067,y,z) for y in(-.024,.024) for z in(.10,.26)],(q,0,0),.0085,.006); bolts(K,[(x+q*.112,y,.008) for y in(-.026,.026)],(0,0,1),.0085,.006)
        ye=(x-s*.058,0,.985); K.cyl((x-s*.045,0,.985),(x-s*.072,0,.985),.0125,20,m=I.galv); K.tube(np.stack([x-s*(.093+.021*np.cos(t:=np.linspace(0,2*np.pi,25)[:-1])),0*t,.985+.021*np.sin(t)],1),.0052,12,I.galv,close=True)
PX=.885; RINGX=PX-.112; RINGZ=.978
def chain_closed(K):
    """from post to post, the lock in the middle"""
    A,B=np.array((-RINGX,0,RINGZ)),np.array((RINGX,0,RINGZ)); base=link(.044,.0285,.0082,I.steel,8,18); q=sag(A,B,.150,80); mid=len(q)//2; chain(K,q[:mid],.0278,base); chain(K,q[mid+1:][::-1],.0278,base); lock(K,q[mid]+[0,0,.004],closed=True)
    # what is left over hangs down beside the left post
    e=line([(-RINGX-.005,.004,.970),(-RINGX+.006,.012,.86),(-RINGX+.010,.010,.70),(-RINGX+.006,.012,.55)],40); chain(K,e,.0278,base)
def chain_fallen(K):
    """the same after the lock was opened: two heaps in front of the posts, the lock open on the boards"""
    base=link(.044,.0285,.0082,I.steel,8,18); g=np.random.default_rng(8)
    for s in(-1,1):
        P=[(s*RINGX,0,.975),(s*(RINGX-.004),.010,.70),(s*(RINGX-.006),.012,.35),(s*(RINGX-.010),.014,.06)]+[(s*(RINGX-.03-.050*k-g.uniform(-.016,.016)),.03+.062*math.sin(k*1.35+s)*g.uniform(.25,1.5)+.012*k,.0085+.010*(k%3==1)) for k in range(9)]; q=line(P,160); chain(K,heap(q,0,.0085),.0278,base)
    K.push(rot((0,1,0),90)@rot((0,0,1),35),(.36,.20,.0145)); lock(K,(0,0,0),closed=False); K.pop()
def lock(K,p,closed=True,s=1.):
    """a brass padlock with a hard shackle; p: where the chain runs through"""
    p=np.asarray(p,float); w,h,d=.050*s,.044*s,.021*s; c=p+[0,0,-.050*s]; prof,N,C=fil([(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)],.006*s,4); K.sweep((prof,N,C),[c-[0,0,h/2],c+[0,0,h/2]],(0,1,0),m=I.brass,cap=.0018); r=.0155*s; t=np.linspace(0,np.pi,21); up=0. if closed else .016*s; a=0. if closed else 52.
    Q=np.concatenate([[(-r,0,0)],np.stack([-r*np.cos(t),0*t,.022*s+r*np.sin(t)],1),[(r,0,(.0 if closed else .016*s))]]); Q=(Q+[r,0,0])@rot((0,0,1),a).T-[r,0,0]; K.tube(Q+c+[0,0,h/2+up-.002*(0)],.0041*s,14,I.chrome,ends='round'); K.box(c+[0,d/2+.0004,-.004*s],(.034*s,.0010,.020*s),m=I.steel,r=.0004); [K.box(c+[0,d/2+.0012,(-.004+k*.006)*s],(.026*s,.0005,.0016*s),m=I.black,r=.0001) for k in(-1,0,1)]; K.lathe(c+[0,0,-h/2],(0,0,-1),[(0,.0075*s),(.0008,.0072*s),(.0008,.005*s),(0,.005*s),(0,0)],20,I.steel); K.box(c+[0,0,-h/2-.0006],(.0016,.0075*s,.0008),m=I.black,r=.0002)
def sign(K):
    """new sign of the harbour office, enamelled sheet with a rolled edge. Zero point: its upper edge, where it hangs"""
    w,h=.42,.30; z=-h/2-.085; K.plate([(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)],.0022,(0,-.0011,z),(-1,0,0),(0,0,1),cr=.014,r=.0008,m=I.alu,holes=[[(a*.185+.004*math.cos(t),h/2-.013+.004*math.sin(t)) for t in np.arange(12)*2*np.pi/12] for a in(-1,1)]); print_(K,'sign',(0,.0011,z-.004),(w-.012,h-.030),(-1,0,0),(0,0,1))
    for a in(-1,1): x=a*.185; K.tube(bend([(x,.007,z+h/2-.018),(x,.010,z+h/2-.004),(x,.004,-.004),(x,-.003,.006),(x,-.009,-.004),(x,-.010,z+h/2-.004),(x,-.007,z+h/2-.018),(x,.0,z+h/2-.0155),(x,.007,z+h/2-.018)],.006,5),.0022,10,I.steel)
def boat_chain(K,edge,boat,seed,z=0.):
    """from a new ring on the boards over the edge into the boat, round its bench: edge, boat are points as seen from the ring"""
    base=link(.036,.024,.0066,I.steel,8,16); K.box((0,0,.004),(.09,.09,.007),m=I.galv,r=.002); bolts(K,[(a*.031,b*.031,.0075) for a in(-1,1) for b in(-1,1)],(0,0,1),.007,.005); t=np.linspace(0,np.pi,15); K.tube(np.concatenate([[(-.016,0,.004)],np.stack([-.016*np.cos(t),0*t,.018+.016*np.sin(t)],1),[(.016,0,.004)]]),.0050,10,I.galv); u=np.linspace(0,2*np.pi,25)[:-1]; K.tube(np.stack([.030+.024*np.cos(u),.024*np.sin(u),.0095+.018*(1-np.cos(u))*.35],1),.0050,10,I.galv,close=True)
    e,b=np.asarray(edge,float),np.asarray(boat,float); g=np.random.default_rng(seed); s=unit(np.array([-e[1],e[0],0])); P=[(.048,0,.010),e*.45+s*.10+[0,0,.007],e*.78-s*.05+[0,0,.007],e*[1,1,0]+[0,0,.009],e*1.04+[0,0,-.03]]; q=line(P,60); dn=sag(P[-1],b,.13+.05*g.random(),50); chain(K,np.concatenate([q,dn[1:],line([b,b+[0,.024,.010],b+[0,.050,.004],b+[0,.066,-.026]],14)[1:]]),.0238,base); b=b+[0,.066,-.030]
    R=rot((0,0,1),math.degrees(math.atan2(b[1]-e[1],b[0]-e[0]))-90); K.push(R); lock(K,np.linalg.inv(R)@b+[0,0,.010],True,.9); K.pop()
