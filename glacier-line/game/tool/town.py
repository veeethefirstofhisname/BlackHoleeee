"""houses, boats, gardens and cars at their places in the new valley: the lake village moved by (40,500), the farm where it always was.
town.py          place/town.npz (matrices per model) and place/town.json (cars that can be driven, boats, places of people)"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from ground import *; import json,math,os; sys.path.insert(0,__file__.rsplit('/',1)[0]); from roads import height
W0='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; PL=W0+'game/place/'; PK=W0+'game/pkg/'; sys.path.append(W0+'py'); import village as VV
def M(x,y,z,a=0.,s=1.,tilt=0.): c,n,b,d=math.cos(a),math.sin(a),math.cos(tilt),math.sin(tilt); R=np.array([[c,-n,0],[n,c,0],[0,0,1.]])@np.array([[b,0,d],[0,1,0],[-d,0,b]]); return np.c_[R*s,[x,y,z]]
def main():
    VV.VILH[:]=[(h[0],*next(((b[0]-DX,b[1]-DY) for a,b in MOVED.items() if abs(a[0]-DX-h[1])<.6 and abs(a[1]-DY-h[2])<.6),(h[1],h[2])),*h[3:]) for h in VV.VILH]; Hh=height(); g=np.random.default_rng(4); W={}; J=dict(cars=[],boats=[],people=[]); has=lambda n:os.path.exists(PK+n+'.glm')
    def add(n,m,glass=True):
        W.setdefault(n,[]).append(m)
        if glass and has(n+'_glass'): W.setdefault(n+'_glass',[]).append(m)
    h1=lambda x,y:float(Hh(x,y)[0])
    # the village: pads were made for exactly these houses
    q=np.load(W0+'geo/vil.npz',allow_pickle=True)
    from ground import Net,base2; PL_={p.nm:p for p in Net(base2()).plots}; h=PL_['lakehouse']; add('chalet_b',M(h.x,h.y,h.z,math.radians(h.turn)))           # this chalet had to make room for the lake road
    for t,p in zip(q['types'],q['pads']):
        if abs(p[1]+DX-54)<3 and abs(p[2]+DY-2850)<3: continue
        x,y=float(p[1])+DX,float(p[2])+DY; x,y=next((b for a,b in MOVED.items() if abs(a[0]-x)<.6 and abs(a[1]-y)<.6),(x,y)); z=float(p[3]); add(str(t),M(x,y,z,float(p[4]))); r=np.radians(np.arange(0,360,30)); w,d=VV.SIZE[str(t)]; e=Hh(x+np.cos(r)*w*.55,y+np.sin(r)*d*.55); (abs(np.nanmedian(e)-z)>.8 and str(t)!='boathouse') and print('  look at',t,round(x),round(y),'floor',round(z,2),'ground',np.nanpercentile(e,[0,50,100]).round(2))
    for t,x,y,z,a in VV.stand(VV.ALPH,lambda X,Y:Hh(X,Y)): add(t,M(x,y,z,a)); print('  farm',t,round(x),round(y),round(z,2))
    add('lakeside',M(DX,DY,0)); 
    # boats at the jetty and out on the lake
    q=np.load(W0+'geo/moor.npz'); u=(q['tip']-q['root'])[:2]; u/=np.linalg.norm(u); v=np.array([-u[1],u[0]]); a=math.atan2(u[1],u[0])-math.pi/2; R=q['root'][:2]+[DX,DY]
    def boat(n,x,y,z,t,tilt): add(n,M(x,y,z,t,1.,tilt)); J['boats'].append(dict(model=n,x=round(x,3),y=round(y,3),z=z,yaw=round(math.degrees(t),1)))
    for n,l,s_,t in(('boat_a',8.,2.35,.10),('boat_b',15.5,2.4,-.05),('boat_a',21.5,2.3,.04),('boat_b',9.5,-2.4,3.05),('boat_a',18.5,-2.45,3.2)): p=R+u*l+v*s_; boat(n,p[0],p[1],-.13,a+t,.02)
    p=R+u*22+v*7.6; boat('sail_1',p[0],p[1],0,a+.35,.03)
    for n,x,y,t in(('sail_0',-60,2520,2.0),('sail_1',-335,2760,2.5),('sail_0',150,3060,1.7),('sail_1',-120,3500,2.2),('sail_0',-560,3900,2.4)): 
        x,y=x+DX,y+DY; y=min(y,3800 if x<-300 else 4100); boat(n,x,y,0,t,.07)
    for n,x,y,t in(('boat_a',-160,2292,2.2),('boat_b',-262,2310,.9)): boat(n,x+DX,y+DY,-.13,t,0.)
    # gardens: the list is read from the film scene, so both stay the same
    src=open(W0+'py/scene.py').read(); i=src.index("    P=[]; put=lambda n,x,y,t,s=1."); k=src.index("    cars=[p for p in P if p[0]=='covered_car']"); body=src[i:k]
    def at(h,u,o): t,x,y,a=VV.VILH[h]; w,d=VV.SIZE[t]; r=math.radians(a); lx,ly=u,-(d/2+o); return x+lx*math.cos(r)-ly*math.sin(r),y+lx*math.sin(r)+ly*math.cos(r),a
    E=dict(VV=VV,at=at,math=math); import textwrap; exec(textwrap.dedent(body),E); P=E['P']; cars=[p for p in P if p[0]=='covered_car']
    for n,x,y,t,s,_ in P:
        if n=='covered_car': continue
        x,y=x+DX,y+DY; z=h1(x,y); m=M(x,y,z+(.23 if n=='wooden_axe' else -.012),math.radians(t),s)
        if n=='wooden_axe': c,b=math.cos(math.radians(62)),math.sin(math.radians(62)); m[:,:3]=m[:,:3]@np.array([[1,0,0],[0,c,-b],[0,b,c]])
        assert has('pr_'+n),n; add('pr_'+n,m)
    # parked cars, standing on their four wheels
    I_=json.load(open(W0+'geo/cars.json')); inf=lambda n:I_['coupe' if n.startswith('coupe') else n.split('_')[0]]
    def park(n,x,y,t):
        I=inf(n); a=math.radians(t); f=np.array([-math.sin(a),math.cos(a)]); s_=np.array([math.cos(a),math.sin(a)]); ax=[(sg*x_,y_,r,st,sg) for y_,x_,r,st in I['axles'] for sg in(-1,1)]; T=np.array([[*(np.array([x,y])+s_*wx+f*wy),0] for wx,wy,*_ in ax]); T[:,2]=Hh(T[:,0],T[:,1]); c=T.mean(0); u=np.linalg.svd(T-c)[2][2]; u*=np.sign(u[2]); fy=np.array([*f,0.]); fy-=u*(fy@u); fy/=np.linalg.norm(fy); X=np.cross(fy,u); my=sum(q[1] for q in ax)/4; B=np.c_[X,fy,u,c-fy*my]; add(n,B); wl=dict(bus_body='bus_wheel',jeep_body='jeep_wheel').get(n,'coupe_wheel')
        for wx,wy,r,st,sg in ax: e=.12*st; Z_=np.array([[math.cos(e),-math.sin(e),0],[math.sin(e),math.cos(e),0],[0,0,1.]]); k=-(.7*sg+wy); X_=np.array([[1,0,0],[0,math.cos(k),-math.sin(k)],[0,math.sin(k),math.cos(k)]]); F_=np.diag([-1.,-1.,1.]) if sg<0 else np.eye(3); add(wl,np.c_[B[:,:3]@Z_@X_@F_,B[:,:3]@np.array([wx,wy,r])+B[:,3]])
        J['cars'].append(dict(model=n,x=round(float(B[0,3]),3),y=round(float(B[1,3]),3),z=round(float(B[2,3]),3),yaw=round(t,1)))
    [park(c_,p[1]+DX,p[2]+DY,p[3]+f_) for p,c_,f_ in zip(cars,('coupe_red','coupe_white','jeep_body','coupe_silver'),(180,0,0,0))]
    L=np.load(V+'way_gorge.npz')['P']; e=L[-1]; b=L[-8]; d=(e-b)[:2]/np.linalg.norm((e-b)[:2]); r=np.array([d[1],-d[0]]); p=e[:2]-d*7+r*3.6; park('jeep_body',p[0],p[1],math.degrees(math.atan2(-d[0],d[1]))+8)                                                      # Sepp's green off-roader in the farmyard
    np.savez(PL+'town.npz',**{k:np.array(v,np.float32) for k,v in W.items()}); json.dump(J,open(PL+'town.json','w'),indent=1); print('models',len(W),'places',sum(len(v) for v in W.values()),'cars',len(J['cars']),'boats',len(J['boats']))
if __name__=='__main__': main()
