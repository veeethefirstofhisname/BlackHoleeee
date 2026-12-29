"""a plain clay picture of a moment of the game in seconds (written by core/test/moment.cpp): what stands where in the picture, before Cycles draws it for a quarter of an hour.
python3 moment_see.py OUT.jpg FILE.json[:word=value:word=value] ...        several views become one sheet, three beside one another
words: eye=x,y,z  dx=metres (to the right) dy=(ahead) dz=(up): moves the camera from where the player's eyes are; yaw= pitch= fov=  turn=degrees more to the right; reach=metres (260) far=1 (mountains) me=1"""
import sys,os,json,math,lzma,struct; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,numba as nb,cv2,glm
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PKG=os.environ.get('GL_PKG','/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg'); W_,H_=640,360
COL=np.array([(120,150,80),(150,150,150),(120,140,130),(95,95,100),(190,180,160),(120,95,80),(170,165,150),(110,105,100),(160,160,150),(215,190,150),(200,170,120),(50,95,45),(70,115,55),(45,85,45),(50,85,60),(90,160,190),(60,140,170),(210,230,240),(230,240,245)],np.float32)
@nb.njit(cache=True,fastmath=True)
def draw(V,F,col,cam,A,fx,cx,cy,z,im,sun):
    """V: points in the world; A: rows right, up, ahead of the camera; z: nearest so far as 1/distance"""
    h,w=z.shape; P=np.zeros((4,3))
    for t in range(len(F)):
        n=0; p=np.zeros((3,3))
        for k in range(3):
            q=V[F[t,k]]-cam
            for r in range(3): p[k,r]=A[r,0]*q[0]+A[r,1]*q[1]+A[r,2]*q[2]
        for k in range(3):                                                         # cut at 6 cm before the eye
            a,b=p[k],p[(k+1)%3]
            if a[2]>=.06: P[n]=a; n+=1
            if (a[2]>=.06)!=(b[2]>=.06): s=(.06-a[2])/(b[2]-a[2]); P[n]=a+(b-a)*s; n+=1
        if n<3: continue
        e1=V[F[t,1]]-V[F[t,0]]; e2=V[F[t,2]]-V[F[t,0]]; m0=e1[1]*e2[2]-e1[2]*e2[1]; m1=e1[2]*e2[0]-e1[0]*e2[2]; m2=e1[0]*e2[1]-e1[1]*e2[0]; l=math.sqrt(m0*m0+m1*m1+m2*m2)
        if l<1e-14: continue
        g=(m0*sun[0]+m1*sun[1]+m2*sun[2])/l; li=.42+.18*m2/l+.55*max(g,0.)
        for k in range(1,n-1):
            a,b,c=P[0],P[k],P[k+1]; ax=cx+fx*a[0]/a[2]; ay=cy-fx*a[1]/a[2]; bx=cx+fx*b[0]/b[2]; by=cy-fx*b[1]/b[2]; dx=cx+fx*c[0]/c[2]; dy=cy-fx*c[1]/c[2]; D=(bx-ax)*(dy-ay)-(by-ay)*(dx-ax)
            if abs(D)<1e-9: continue
            y0=max(0,int(math.ceil(min(ay,by,dy)))); y1=min(h-1,int(math.floor(max(ay,by,dy)))); x0=max(0,int(math.ceil(min(ax,bx,dx)))); x1=min(w-1,int(math.floor(max(ax,bx,dx))))
            for y in range(y0,y1+1):
                for x in range(x0,x1+1):
                    w1=((x-ax)*(dy-ay)-(y-ay)*(dx-ax))/D; w2=((bx-ax)*(y-ay)-(by-ay)*(x-ax))/D; w0=1-w1-w2
                    if w0<0 or w1<0 or w2<0: continue
                    d=w0/a[2]+w1/b[2]+w2/c[2]
                    if d>z[y,x]: z[y,x]=d; im[y,x,0]=col[0]*li; im[y,x,1]=col[1]*li; im[y,x,2]=col[2]*li
def world():
    b=lzma.decompress(open(os.environ.get('GL_WORLD_BIN',H+'/data/world.bin'),'rb').read()); assert b[:4]==b'GLW1'; p=4; n,=struct.unpack_from('<I',b,p); p+=4; M=[]
    for _ in range(n): k,=struct.unpack_from('<H',b,p); nm=b[p+2:p+2+k].decode(); p+=2+k; q=struct.unpack_from('<BBBBff3d',b,p); p+=struct.calcsize('<BBBBff3d'); M.append((nm,q[0],q[1],q[4],q[5],np.array(q[6:9])))
    n,=struct.unpack_from('<I',b,p); p+=4; G=[]
    for _ in range(n): i,c=struct.unpack_from('<II',b,p); p+=8; G.append((i,np.frombuffer(b,'<f4',12*c,p).reshape(c,3,4))); p+=48*c
    return M,G
KEEP={}
def model(n):
    if n not in KEEP:
        f=f'{PKG}/{n}.glm'
        if not os.path.exists(f): KEEP[n]=None; print('no model',n)
        else: H1,v,_,_,f_=glm.read(f); KEEP[n]=(v.astype(np.float64)+np.array(H1.get('at') or [0,0,0],float),f_.astype(np.int64))
    return KEEP[n]
def cone(r):
    a=np.arange(7)*2*np.pi/7; v=np.r_[np.c_[np.cos(a)*r*.30,np.sin(a)*r*.30,np.full(7,.12*r)],[[0,0,1.9*r]],[[0,0,0]]]; return v,np.array([[i,(i+1)%7,7] for i in range(7)]+[[(i+1)%7,i,8] for i in range(7)],np.int64)
def see(spec,WL):
    f,*w=spec.split(':'); S=json.load(open(f)); o=dict(q.split('=',1) for q in w); eye=np.array(S['eye'],float) if 'eye' not in o else np.array([float(q) for q in o['eye'].split(',')]); yaw=float(o.get('yaw',S['yaw']))+float(o.get('turn',0)); pitch=float(o.get('pitch',S['pitch'])); fov=float(o.get('fov',S['fov'])); reach=float(o.get('reach',260))
    y,p=math.radians(yaw),math.radians(pitch); ah=np.array([math.sin(y)*math.cos(p),math.cos(y)*math.cos(p),math.sin(p)]); ri=np.array([math.cos(y),-math.sin(y),0]); up=np.cross(ri,ah); eye=eye+ri*float(o.get('dx',0))+np.array([math.sin(y),math.cos(y),0])*float(o.get('dy',0))+np.array([0,0,1.])*float(o.get('dz',0)); A=np.stack([ri,up,ah]); fx=W_/2/math.tan(math.radians(fov/2)); z=np.zeros((H_,W_)); im=np.zeros((H_,W_,3),np.float32); im[:]=(200,215,235); sun=np.array([.45,-.55,.70]); cnt=0
    side=math.hypot(W_/2,H_/2)/fx; s2=math.sqrt(1+side*side)
    def show(n,M,col,shape=None):
        g=shape or model(n)
        if g is None: return 0
        V=g[0]@M[:,:3].T+M[:,3]; draw(V,g[1],np.asarray(col,np.float32),eye,A,fx,W_/2-.5,H_/2-.5,z,im,sun); return len(g[1])
    M_,G=WL
    for i,C in G:
        n,kind,what,rad,far,at=M_[i]
        if what in(2,14,18) and not (what==2 and o.get('far')): continue
        c=C[:,:,:3]@at+C[:,:,3]; s=np.linalg.norm(C[:,:,0],axis=1); r=rad*s; d=c-eye; l=np.linalg.norm(d,axis=1); a=d@ah; b=np.linalg.norm(d-a[:,None]*ah,axis=1); far_=60000 if what==2 else 420 if what in(0,1,9,11) else reach
        k=np.nonzero((l-r<far_)&(a>-r)&(b<side*np.maximum(a,0)+r*s2)&(r*fx/np.maximum(l,.1)>1.2))[0]
        for j in k: cnt+=show(n,C[j].astype(float),COL[what],cone(rad) if what in(11,12,13) and (l[j]>30 or what==13) else None)
    for t in S['things']:
        M=np.array(t['m'],float).reshape(3,4)
        if np.linalg.norm(M[:,3]-eye)<reach: cnt+=show(t['model'],M,(200,60,45) if t['model'] in('loco','coach') else (210,180,90))
    for q in S['people']:
        if q.get('own') and not o.get('me'): continue
        M=np.array(q['m'],float).reshape(3,4); a={'sit':'_sit','drive':'_drive'}.get(q['act'],''); n='people/'+q['who']
        if np.linalg.norm(M[:,3]-eye)<90: n=n+a if os.path.exists(f'{PKG}/{n}{a}.glm') else n; cnt+=show(n,M,(235,150,215))
    im=np.clip(im,0,255).astype(np.uint8)[...,::-1].copy(); t=f"{os.path.basename(f)[:-5]} {' '.join(w)}"; cv2.putText(im,t,(6,14),cv2.FONT_HERSHEY_SIMPLEX,.42,(20,20,20),1,cv2.LINE_AA)
    for q in S['people']:
        if q.get('own'): continue
        d=np.array(q['m'][3::4],float)+[0,0,1.0]-eye; a=d@ah
        if a>.3 and a<45: x=W_/2+fx*(d@ri)/a; y_=H_/2-fx*(d@up)/a; cv2.putText(im,q['who'],(int(x)-14,int(min(max(y_,24),H_-4))),cv2.FONT_HERSHEY_SIMPLEX,.36,(120,20,90),1,cv2.LINE_AA) if 0<x<W_ else None
    print(spec[-60:],'eye',eye.round(2).tolist(),'yaw %.1f pitch %.1f fov %.0f'%(yaw,pitch,fov),cnt,'triangles',flush=True); return im
if __name__=='__main__':
    WL=world(); I=[see(q,WL) for q in sys.argv[2:]]; n=min(3,len(I)); I+=[np.full_like(I[0],60)]*(-len(I)%n); cv2.imwrite(sys.argv[1],np.vstack([np.hstack(I[i:i+n]) for i in range(0,len(I),n)]),[1,88])
