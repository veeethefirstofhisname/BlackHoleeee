"""clothes that have been worn and washed for years: the colour goes where the cloth rubs and where the sun gets at it (thighs, knees, seat, elbows, hems, the ridges of the folds) and stays where nobody touches it.
worn(k,c,...) takes the baked colour picture of one slot and gives it back worn; called by figure.py"""
import numpy as np,cv2
from fg_lib import spread,margin
THREADS=((.00115,'denim'),(.00125,'twill'),(.0008,'suiting'),(.0010,'jersey'),(.0032,'corduroy'),(.0039,'knit'),(.0067,'fleece'),(.00105,'linen'),(.0006,'poplin'),(.0013,'canvas'),(.0009,'wool'))
def stuff_of(period): p,n=min(THREADS,key=lambda q:abs(q[0]-period)); return n if abs(p-period)<2e-5 else ''
#            washed out by place, by the ridges of folds, lighter by (share of its own colour, plus a little of the white yarn), darker where it was never touched
HOW=dict(denim=(1.,.50,.35,(.077,.090,.100),.36),twill=(.55,.46,.38,(.013,.013,.013),.23),canvas=(.55,.46,.38,(.013,.013,.013),.23),corduroy=(.50,.30,.42,(.012,.011,.010),.22),linen=(.0,.22,.16,(.010,.010,.010),.12),poplin=(.0,.16,.12,(.008,.008,.008),.08),jersey=(.0,.20,.14,(.008,.008,.008),.10),wool=(.0,.12,.12,(.0,.0,.0),.10),suiting=(.0,.08,.10,(.0,.0,.0),.08),knit=(.0,.10,.10,(.0,.0,.0),.08),fleece=(.0,.10,.10,(.0,.0,.0),.08))
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
#   good cloth is even: so much of the small stains goes. (The painted colour has fine noise in it that a picture with 2 mm a point turns into stains, a suit looks like felt and a cotton shirt like suede.)
EVEN=dict(suiting=.90,poplin=.80,twill=.62,wool=.60,jersey=.62,canvas=.35,linen=.30,corduroy=.30,knit=.30,fleece=.30)
def even(im,w,k,part,ppm,say=lambda *a:None,names={}):
    """im: colour (linear); w: where there is cloth; k: 0..1 how much of the stains goes; part: number of the garment at every point of the picture; ppm: points of the picture per metre of cloth. Seams, stitches, buttons and dyed patterns differ much more from their surroundings than a stain and stay"""
    L=np.log(np.maximum(im@np.array([.21,.72,.07],np.float32),0)+.003).astype(np.float32); out=np.zeros_like(L); f=w.astype(np.float32); told=[]
    bl=lambda x,m,s:cv2.GaussianBlur(x*m,(0,0),s)/np.maximum(cv2.GaussianBlur(m,(0,0),s),1e-3)
    for g in np.unique(part[w]):
        m=(w&(part==g)); q=float(k[m].max()) if m.any() else 0.
        if q<=0 or m.sum()<400: continue
        m=m.astype(np.float32); low=bl(L,m,.022*ppm); d=L-low; n=m*(np.abs(d)<.42); low=bl(L,n,.022*ppm); d=np.where(m>0,L-low,0)          # the second time without what does not belong to the cloth itself
        s=float(np.sqrt((d[(m>0)&(np.abs(d)<.42)]**2).mean())); odd=float((np.abs(d[m>0])>.42).mean())
        if odd>.16: told.append((names.get(int(g),int(g)),'patterned, stays')); continue
        wide=bl(L,n,.075*ppm); d2=low-wide; out+=m*(-q*d*(1-ss(.30,.55,np.abs(d)))-.6*q*d2*(1-ss(.10,.25,np.abs(d2)))); told.append((names.get(int(g),int(g)),'stains %.3f, less by %.2f'%(s,q)))
    say('even cloth:',told); return im*np.exp(out)[...,None]
def leather(nm,rough,keep=.28):
    """the grain of leather is finer than a picture with 1 to 1.5 mm a point can hold: what is left of it is noise that glitters like fur in the light. It goes down to a hint; seams, laces, creases and rough cloth stay. nm: normal picture (8 bit), rough: 0..255"""
    n=nm.astype(np.float32); S=len(n); d=n-cv2.GaussianBlur(n,(0,0),1.7); a=np.sqrt(cv2.GaussianBlur((d*d).max(2),(0,0),2.2)); r=cv2.resize(rough.astype(np.float32),(S,S),interpolation=cv2.INTER_LINEAR)/255.
    k=(1-keep)*(1-ss(15,26,a))*(1-ss(.60,.72,r)); v=(n-k[...,None]*d)/127.5-1; v/=np.maximum(np.linalg.norm(v,axis=2,keepdims=True),1e-6); return np.clip((v+1)*127.5+.5,0,255).astype(np.uint8)
def noise(p,seed=1):
    """soft random numbers 0..1 in space, one every unit"""
    p=np.asarray(p,float); i=np.floor(p).astype(np.int64); t=p-i; t=t*t*(3-2*t); o=np.zeros(len(p))
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):
                h=((i[:,0]+a)*73856093)^((i[:,1]+b)*19349663)^((i[:,2]+c)*83492791)^(seed*2654435761); h=(h^(h>>13))*1274126177&0x7fffffff; o+=((h^(h>>16))%65536)/65535.*np.where(a,t[:,0],1-t[:,0])*np.where(b,t[:,1],1-t[:,1])*np.where(c,t[:,2],1-t[:,2])
    return o
def ridges(v,n,f,rounds=5,at=55.):
    """1 on the back of a fold, -1 at its bottom"""
    e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); e=np.concatenate([e,e[:,::-1]]); d=v[e[:,1]]-v[e[:,0]]; l=np.maximum((d*d).sum(1),1e-8); k=np.bincount(e[:,0],2*(d*n[e[:,0]]).sum(1)/l,len(v)); c=np.maximum(np.bincount(e[:,0],minlength=len(v)),1); k/=c; k=np.clip(k,-400,400)
    for _ in range(rounds): k=.5*k+.5*np.bincount(e[:,0],k[e[:,1]],len(v))/c
    return np.clip(-k/at,-1,1)
def legs(v,P):
    """how much a pair of trousers has been rubbed, by place; and where nobody touches it"""
    zh=(P['thigh_l'][2]+P['thigh_r'][2])/2; zk=(P['calf_l'][2]+P['calf_r'][2])/2; z=v[:,2]; out=np.zeros(len(v)); front=np.zeros(len(v))
    for s in('_l','_r'):
        a,b,c=(P[k+s] for k in('thigh','calf','foot')); sd=np.sign(a[0]) or 1.; m=v[:,0]*sd>=0; zz=np.array([c[2],b[2],a[2]]); ax=np.stack([np.interp(z[m],zz,[c[i],b[i],a[i]]) for i in(0,1)],1); out[m]=(v[m,0]-ax[:,0])*sd; front[m]=v[m,1]-ax[:,1]
    ph=np.arctan2(out,front); bk=np.pi-np.abs(ph); g=lambda x,w:np.exp(-(x/w)**2); fr=g(ph,.85); thigh=ss(zh-.015,zh-.115,z)*ss(zk-.17,zk-.03,z); x=np.abs(v[:,0])
    knee=g(z-zk-.012,.062)*g(ph,.70); shin=ss(zk-.03,zk-.17,z)*fr; seat=g(z-zh+.010,.085)*g(bk,.80); inner=g(ph+np.pi/2,.60)*ss(zh+.02,zh-.05,z); outer=g(ph-np.pi/2,.42); hollow=g(z-zk,.075)*g(bk,.85); hem=ss(z.min()+.020,z.min()+.003,z)
    lift=z-.36*x-(zh-.052); rough=noise(v*np.array([26.,26.,26.]),7); whisk=np.maximum(np.cos(2*np.pi*(lift/.0205)+3.2*(rough-.5)),0)**1.6*g(lift,.036)*ss(.012,.045,x)*(1-ss(.125,.185,x))*ss(.0,.05,front)
    return .85*thigh*fr+.42*knee+.24*shin+.50*seat+.55*whisk+.32*hem-.42*inner-.20*outer-.12,hollow
def worn(who,k,c,M,part,parts,stuff,P,say=lambda *a:None):
    """c: picture (8 bit, as seen); M: the finest mesh of the slot (v n f uv); part: number of the garment for every point; parts: number -> name; stuff: name of a garment -> cloth"""
    S=c.shape[0]; v,n,f=M['v'],M['n'],M['f']; use=[(int(g),parts[str(int(g))],stuff.get(parts[str(int(g))],'')) for g in np.unique(part)]; use=[u for u in use if u[2] in HOW and not u[1].endswith('|under')]
    if not use: return c
    im=c[...,:3].astype(np.float32)/255.; im=np.where(im<=.04045,im/12.92,((im+.055)/1.055)**2.4).astype(np.float32); rd=ridges(v,n,f); plus=np.zeros((len(v),4),np.float32); minus=np.zeros(len(v),np.float32); calm_=np.zeros(len(v),np.float32); told=[]
    for g,name,st in use:
        m=part==g; calm_[m]=EVEN.get(st,0); place,fold,more,white,less=HOW[st]; w=v[m]; d=rd[m]*fold; uv=M['uv'][m]; px=np.clip(((1-uv[:,1])*S).astype(int),0,S-1),np.clip((uv[:,0]*S).astype(int),0,S-1); lum=float(np.median(im[px]@np.array([.21,.72,.07]))); s=float(np.clip(lum/.085,.42,1.)) if st=='denim' else 1.
        if name.endswith('_pants') and place: l,hollow=legs(w,P); d=d*(1+1.3*hollow)+place*l
        elif place and 'lowerarm_l' in P:                                                # a jacket: elbows and the tops of the shoulders
            e=min_(w,[P['lowerarm_l'],P['lowerarm_r']]); d=d+place*(.55*np.exp(-(e/.075)**2)*ss(.02,-.03,w[:,1]-P['lowerarm_l'][1])+.45*ss(.55,.9,n[m][:,2])*ss(P['upperarm_l'][2]-.03,P['upperarm_l'][2]+.02,w[:,2]))
        q=noise(w*np.array([62.,62.,15.]),3)-.5; q2=noise(w*np.array([19.,19.,19.]),5)-.5; d=np.clip(d*(1+.55*q+.35*q2)+.16*(q+q2)*(1 if place else .4),-1,1); a=np.maximum(d,0)*s; plus[m,0]=a*more; plus[m,1:]=a[:,None]*np.array(white,np.float32); minus[m]=np.maximum(-d,0)*less*s; told.append((name,st,'%.2f'%s))
    A,mm=spread(M['uv'],f,np.c_[plus,minus].astype(np.float32),S); ok=mm>0; r=np.random.default_rng(len(who)*7+S); g1=cv2.GaussianBlur(r.normal(0,1,(S,S)).astype(np.float32),(0,0),.8); g2=cv2.GaussianBlur(r.normal(0,1,(S,S)).astype(np.float32),(0,0),2.4); grain=1+.030*g1/g1.std()+.025*g2/g2.std(); A=margin(A,mm,8); A[(mm==0)]*=1.
    if calm_.any():
        a3=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1).sum(); e1,e2=M['uv'][f[:,1]]-M['uv'][f[:,0]],M['uv'][f[:,2]]-M['uv'][f[:,0]]; ppm=S*float(np.sqrt(np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]).sum()/max(a3,1e-9))); B_,m2=spread(M['uv'],f,np.c_[calm_,part.astype(np.float32)],S); on=(m2>0)&(np.abs(B_[...,1]-np.round(B_[...,1]))<.02); im=even(im,on,B_[...,0]*on,np.where(on,np.round(B_[...,1]),-1).astype(int),ppm,say,{u[0]:u[1] for u in use}); grain=1+(grain-1)*(1-.75*np.clip(B_[...,0]*on,0,1))
    o=im*(1+A[...,:1]-A[...,4:5])*grain[...,None]+A[...,1:4]; o=np.clip(o,0,1); o=np.where(o<=.0031308,o*12.92,1.055*np.clip(o,1e-9,None)**(1/2.4)-.055); say('worn:',told); q=c.copy(); q[...,:3]=np.where((c[...,:3].sum(2,keepdims=True)>0),(o*255+.5).astype(np.uint8),c[...,:3]); return q
def min_(w,pts): return np.min([np.linalg.norm(w-p,axis=1) for p in pts],0)
