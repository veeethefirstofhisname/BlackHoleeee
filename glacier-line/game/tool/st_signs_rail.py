"""signs of the railway: number plates of the tunnels, kilometre boards, small stones every hundred metres, whistle boards and speed boards. A board looks along +y; on a post its zero point is the ground"""
from st_signs_kit import *; from st_signs_mat import I; import st_signs_kit as SK
X1=-1500.                                                                             # kilometre 0 of the line: where the first tunnel begins
from st_signs_base import TUN
LONG={1:248,2:83,3:123,4:836,5:141,6:362,7:30,8:82,9:734,10:38,11:452}
def tunnel_no(n):
    """cast iron plate on four bolts, the letters are cast with it and painted white"""
    def f(K):
        w,h=.52,.40; K.SCREW=I.rust; K.plate(rr(w,h,.030),.012,(0,0,0),*FR,m=I.black,r=.004)
        o=rr(w-.028,h-.028,.020,8); i=rr(w-.052,h-.052,.012,8); k=len(o); a=np.arange(k); b=(a+1)%k; V=np.concatenate([o,o,i,i]); D=np.r_[np.full(k,.012),np.full(k,.0165),np.full(k,.0165),np.full(k,.012)]; K.add(np.c_[-V[:,0],D,V[:,1]],np.concatenate([np.stack([a+q*k,b+q*k,b+q*k+k,a+q*k+k],1) for q in range(3)]),None,None,I.cream,.3,np.r_[np.full(k,.3),np.full(2*k,.92),np.full(k,.3)])
        def cast(t,cap,z,**q):
            from skin import text2d
            v,f,b=text2d(t,cap,**q); v=v-[b/2,cap/2]; E=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1); u,c=np.unique(E,axis=0,return_counts=True); d=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); key={tuple(x) for x in u[c==1]}; d=np.array([x for x in d if tuple(sorted(x)) in key]); n=len(v); K.add(np.c_[-v[:,0],np.full(n,.0172),v[:,1]+z],f,(0,1,0),v,I.cream,.3,.80)
            A=np.concatenate([np.c_[-v[:,0],np.full(n,.0172),v[:,1]+z],np.c_[-v[:,0],np.full(n,.0118),v[:,1]+z]]); K.add(A,np.stack([d[:,0],d[:,1]+n,d[:,1],d[:,1]],1),None,None,I.cream,.3,.55); K.add(A,np.stack([d[:,0],d[:,0]+n,d[:,1]+n,d[:,1]+n],1),None,None,I.cream,.3,.55)
        cast('TUNNEL',.040,.118,space=1.15); cast(str(n),.150,.010); cast('%d m'%LONG[n],.036,-.128,space=1.05)
        K.many([(s*(w/2-.040),.0118,t*(h/2-.040)) for s in(-1,1) for t in(-1,1)],[(0,1,0)],bolt(.012,.009,thread=.008),m=I.rust)
    return f
def km(t,post=True):
    """white enamel, black figures, readable from both sides, on an old rail that stands in the ground (or on the wall of a tunnel)"""
    def f(K):
        K.SCREW=I.rust; w,h=.40,.30; a,b=t.split('.'); z=1.62 if post else 0.
        if post: P=[(0,0,-.55),(K.g.normal(0,.01),K.g.normal(0,.008),.7),(0,0,1.80)]; railbar(K,[np.array(p)+[0,.030*0,0] for p in P],I.rust,up=(1.,0,0),s=.62); K.LAY
        for s,(X,Y),y in((1,FR,.062 if post else .010),(-1,BK,-.010))[:2 if post else 1]:
            S=[(u*(w/2-.03),v*(h/2-.03)) for u in(-1,1) for v in(-1,1)]; board(K,rr(w,h),(0,y,z),I.enam,I.black,X,Y,th=.0016,screws=S,h=.010,edge=.007,chips=[(-.17,.13,.016),(.19,-.05,.010)] if s>0 else [(.15,-.14,.018)],cr=.010); o=y+s*.0021
            words(K,a,.165,(s*.075,o,z+.03),I.black,X,Y); words(K,b,.095,(s*-.085,o,z+.065),I.black,X,Y); K.box((s*-.005*0,o,z-.083),(.24,.0006,.010),r=.0001,m=I.black)
            for v in(-.09,.09): (K.between((-.15,min(y,0)-.001 if s<0 else .038,z+v-.014),(.15,.0 if s<0 else y-.001,z+v+.014),m=I.iron,r=.002) if post else K.between((-.15,-.004,z+v-.014),(.15,y,z+v+.014),m=I.iron,r=.002))
    return f
def hm(n):
    """a small stone of granite with the number of the hundred metres in black paint, both faces"""
    def f(K):
        g=K.g; w,d,h=g.uniform(.185,.215),g.uniform(.125,.15),g.uniform(.40,.47); stone(K,rr(w,d),-.35,h,I.gran,taper=g.uniform(.03,.10),top='dome',hs=.030,h=.016,seed=n+20,rough=.003,wear=.016,edge=.016,r=.022,moss=.62,lean=g.normal(0,.02))
        from skin import text2d
        for s,(X,Y) in((1,FR),(-1,BK)):
            v,q,b=text2d(str(n),.105); v=v-[b/2,.0525]; tp=1-.07*(h*.72+.35)/(h+.35); L=K.L[0][0]; p=np.c_[-s*v[:,0],np.zeros(len(v)),v[:,1]+h*.66]; from scipy.spatial import cKDTree; m=(L[:,1]*s>0); t=cKDTree(L[m][:,[0,2]]); D,i=t.query(p[:,[0,2]],k=3); W=1/np.maximum(D,1e-5); p[:,1]=(L[m][:,1][i]*W).sum(1)/W.sum(1)+s*.0016; r=vn(np.c_[v,0*v[:,:1]],.05,n); K.add(p,q,(0,s,0),v,I.black,.3,.55+.25*np.clip(r,0,1))
    return f
def panel(K,poly,z,m,screws,X=FR[0],Y=FR[1],y=.040,**k): board(K,poly,(0,y,z),m,I.zinc,X,Y,th=.0020,screws=screws,h=.014,**k)
def onpipe(K,z1,zs,lean=(0,0),bow=0.,m=I.galv,r=.030,y=.036):
    """a pipe in a lump of concrete, two clips behind the board"""
    f=pipe(K,0,0,-.45,z1,r,m,lean=(lean[0],0. if zs else lean[1]),bow=0. if zs else bow);                        # with a board it leans only sideways: else the pipe comes through the board
    stone(K,ngon(.17,20)*(1.,.9),-.42,.035,I.conc,top='dome',hs=.035,seed=int(z1*37)%50,h=.030,wear=.02,rough=.006,edge=.03,r=0.,moss=.85)
    for z in zs: clamp(K,f(z),r,I.zinc,I.rust)
    return f
def whistle(K):
    """W: the driver whistles. White board with a black letter, on a leaning pipe"""
    K.SCREW=I.rust; onpipe(K,2.42,(2.02,2.30),lean=(.03,.02)); w,h=.36,.46; panel(K,rr(w,h),2.16,I.white,[(0,.14),(0,-.14)],cr=.025,chips=[(.16,-.21,.020),(-.17,.05,.010),(.06,.225,.010)]); words(K,'W',.200,(0,.0425,2.16),I.black); ring(K,rr(w-.022,h-.022,.02),rr(w-.046,h-.046,.012),(0,.0425,2.16),I.black)
def ring(K,o,i,O,m,X=FR[0],Y=FR[1]):
    k=len(o); a=np.arange(k); b=(a+1)%k; V=np.concatenate([o,i]); O,X,Y=(np.asarray(q,float) for q in(O,X,Y)); K.add(O+V[:,:1]*X+V[:,1:]*Y,np.stack([a,b,k+b,k+a],1),np.cross(X,Y),V,m,0.,.5)
def speed(v,on=True):
    def f(K):
        K.SCREW=I.rust; g=K.g; onpipe(K,2.30,(1.86,2.12),lean=(g.normal(0,.03),g.normal(0,.03)),bow=g.normal(0,.012)); w,h=.44,.40; panel(K,rr(w,h),1.99,I.yellow if on else I.white,[(0,.13),(0,-.13)],cr=.02,chips=[(-.19,.17,.016),(.21,.02,.011)]); words(K,str(v),.205,(0,.0425,1.99),I.black,w=.34); ring(K,rr(w-.02,h-.02,.016),rr(w-.044,h-.044,.008),(0,.0425,1.99),I.black)
    return f
def models():
    S={'tunnel_%02d'%n:tunnel_no(n) for n in range(1,12)}; S.update({'km_'+t.replace('.','_'):km(t) for t in('3.5','4.0')}); S.update({'kmw_'+t.replace('.','_'):km(t,False) for t in('0.5','1.0','2.0','2.5','3.0','4.5','5.0')}); S.update({'hm_%d'%n:hm(n) for n in range(1,10)}); S['whistle']=whistle; S.update({'speed_%d'%v:speed(v,v<60) for v in(35,45,60)}); return S
