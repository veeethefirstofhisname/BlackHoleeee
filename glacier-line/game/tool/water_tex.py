"""pictures for moving water, all of them repeat without a seam
water_foam.png    6.4 m: R = foam pattern as a rank (foam where R > 1 - coverage), G = bubbles, B = height of the choppy water, A = slow mottling
water_relief.png  6.4 m: RG = slope of the foam, BA = slope of the choppy water
water_wave.npz    lake waves as a loop (96 pictures, 6.4 s, 6.4 m): slope x, slope y, height"""
import sys; sys.dont_write_bytecode=True; import numpy as np,numba as nb,cv2,os
OUT='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/packed/'; N=2048; L=6.4; CH=.0095      # CH metres = one step of the choppy height
def field(n,beta,lo,hi,seed,L=L):
    """random field with a power law between two wave lengths (metres), spread 1"""
    g=np.random.default_rng(seed); k=np.hypot(*np.meshgrid(np.fft.fftfreq(n,L/n),np.fft.rfftfreq(n,L/n),indexing='ij')); a=np.where(k>0,np.maximum(k,1e-9)**-beta,0)*np.exp(-(k*lo)**2)*(1-np.exp(-(k*hi)**4)); f=np.fft.irfft2(a*np.fft.rfft2(g.normal(size=(n,n))),s=(n,n)); return (f/f.std()).astype(np.float32)
@nb.njit(parallel=False,fastmath=True)
def cells(P,X,Y,m,E,C):
    """distance to the nearest cell wall and number of the cell; P (m,m,2) points in units of one cell, repeats"""
    h,w=X.shape
    for i in range(h):
        for j in range(w):
            x,y=X[i,j],Y[i,j]; a,b=int(np.floor(x)),int(np.floor(y)); d1=1e9; px=py=0.; c=0
            for u in range(-1,2):
                for v in range(-1,2):
                    q,r=(a+u)%m,(b+v)%m; ex=a+u+P[q,r,0]-x; ey=b+v+P[q,r,1]-y; d=ex*ex+ey*ey
                    if d<d1: d1=d; px,py=ex,ey; c=q*m+r
            e=1e9
            for u in range(-2,3):
                for v in range(-2,3):
                    q,r=(a+u)%m,(b+v)%m; ex=a+u+P[q,r,0]-x; ey=b+v+P[q,r,1]-y; dx,dy=ex-px,ey-py; n=dx*dx+dy*dy
                    if n>1e-9: t=(.5*(ex+px)*dx+.5*(ey+py)*dy)/np.sqrt(n); e=min(e,t)
            E[i,j]=e; C[i,j]=c
def wall(m,seed,wx,wy,st=1.):
    """walls of m x m cells over the picture, bent by the fields wx, wy (metres)"""
    g=np.random.default_rng(seed); P=.5+(g.random((m,m,2))-.5)*.92; y,x=np.meshgrid((np.arange(N)+.5)/N*L,(np.arange(N)+.5)/N*L,indexing='ij'); E=np.empty((N,N),np.float32); C=np.empty((N,N),np.int32); cells(P,((x+wx)/L*m).astype(np.float64),((y+wy)/L*m).astype(np.float64),m,E,C); return E*L/m,g.random(m*m)[C].astype(np.float32)
rank=lambda a:(np.argsort(np.argsort(a.ravel(),kind='stable'),kind='stable').reshape(a.shape)/a.size).astype(np.float32)
def slope(h,st): return (np.roll(h,-1,1)-np.roll(h,1,1))/(2*st),(np.roll(h,-1,0)-np.roll(h,1,0))/(2*st)
def foam():
    w=[field(N,1.6,.03,1.5,s) for s in range(4)]; ex=lambda e,k:np.exp(-(e/k)**1.6); big=field(N,1.7,.05,3.2,9); mid=field(N,1.5,.012,.6,10); fine=field(N,1.1,.004,.12,11)
    e1,_=wall(11,1,w[0]*.10,w[1]*.10); e2,c2=wall(29,2,w[0]*.07+w[2]*.018,w[1]*.07+w[3]*.018); e3,c3=wall(83,3,w[2]*.030,w[3]*.030); e4,c4=wall(230,4,w[2]*.012+fine*.0012,w[3]*.012); e5,c5=wall(560,5,fine*.0012,mid*.002)
    thick=1/(1+np.exp(-1.4*big)); H=1.05*ex(e1,.030+.075*thick)+.80*ex(e2,.012+.030*thick)*(.35+.9*thick)+.50*ex(e3,.0048+.007*thick)*(.3+.9*thick)+.22*ex(e4,.0026)+.20*big+.20*mid+.06*fine; R=rank(H)
    bub=.46*(1-ex(e4,.0055))*(.55+.45*c4)+.34*(1-ex(e5,.0024))*(.5+.5*c5)+.12*fine; G_=rank(bub)
    r1=1-np.abs(field(N,1.35,.02,1.4,21))*.8; r2=1-np.abs(field(N,1.2,.008,.42,22))*.8; chop=.62*r1+.24*r2+.30*field(N,1.6,.02,2.4,23); chop=(chop-chop.mean())/chop.std(); A=rank(field(N,1.9,.10,4.,31)); st=L/N
    h=cv2.GaussianBlur((.020*(R**1.5)+.0045*G_).astype(np.float32),(0,0),1.1,borderType=cv2.BORDER_REPLICATE); sx,sy=slope(h,st); cx,cy=slope(chop*CH,st); q=lambda a,s:np.clip(a/s*.5+.5,0,1); print('slopes foam',np.percentile(np.hypot(sx,sy),[50,95]).round(2),'chop',np.percentile(np.hypot(cx,cy),[50,95]).round(2),'height of chop',(chop*CH).std().round(3))
    B=np.clip(chop/6+.5,0,1); im=np.stack([R,G_,B,A],-1); re=np.stack([q(sx,1.5),q(sy,1.5),q(cx,1.5),q(cy,1.5)],-1); wr=lambda n,a:cv2.imwrite(OUT+n,cv2.cvtColor((a*255+.5).astype(np.uint8),cv2.COLOR_RGBA2BGRA)); wr('water_foam.png',im); wr('water_relief.png',re)
    pr=np.concatenate([np.clip((R-(1-c))/.10+.5,0,1)[:1024,:1024]*(.55+.45*G_[:1024,:1024]) for c in(.12,.35,.75)],1); cv2.imwrite(OUT+'../../../dem/foam.jpg',cv2.resize((pr**.6*255).astype(np.uint8),(1536,512),interpolation=cv2.INTER_AREA))
def wave(n=256,F=96,T=6.4):
    """light wind over a long lake: every wave runs with its own right speed, the loop closes because all of them have whole numbers of turns"""
    g=np.random.default_rng(77); kx=2*np.pi*np.fft.fftfreq(n,L/n); KY,KX=np.meshgrid(kx,kx,indexing='ij'); k=np.hypot(KX,KY); th=np.arctan2(KY,KX); w0=np.sqrt(9.81*k+7.4e-5*k**3); q=2*np.pi/T; w=np.maximum(np.round(w0/q),1)*q; peak=2*np.pi/3.4
    with np.errstate(all='ignore'): S=np.where(k>0,k**-4.*np.exp(-1.25*(peak/np.maximum(k,1e-9))**2),0)*(np.cos(th*.5)**6*.9+.1)*np.exp(-(k*.035)**2)              # most of them run downwind (+x)
    a=np.sqrt(S)*(g.normal(size=(n,n))+1j*g.normal(size=(n,n))); O=np.empty((F,n,n,3),np.float32)
    for f in range(F): z=a*np.exp(-1j*w*f/F*T); O[f,:,:,0]=np.fft.ifft2(1j*KX*z).real; O[f,:,:,1]=np.fft.ifft2(1j*KY*z).real; O[f,:,:,2]=np.fft.ifft2(z).real
    s=np.sqrt((O[...,:2]**2).sum(-1).mean()); O/=s; O[...,2]-=O[...,2].mean(); print('wave: height for slope 1 (m)',O[...,2].std().round(4),'largest slope',np.abs(O[...,:2]).max().round(2)); hs=float(np.abs(O[...,2]).max()); q8=np.concatenate([np.clip(O[...,:2]/4.5*.5+.5,0,1),np.clip(O[...,2:]/hs*.5+.5,0,1)],-1); np.savez_compressed(OUT+'water_wave.npz',a=(q8*255+.5).astype(np.uint8),slope=4.5,height=hs,L=L,T=T)
    cv2.imwrite(OUT+'../../../dem/wave.jpg',cv2.resize(np.concatenate([np.clip(O[f,:,:,0]*.18+.5,0,1) for f in(0,4,8)],1)*255,(1536,512)))
def fall(n=1024):
    """falling water: across 1.6 m, downwards 1.2 seconds. R = threads as a rank, G = lumps, B = slope across, A = slow changes"""
    def f(bx,by,lo,hi,seed,p=1.5):
        g=np.random.default_rng(seed); ky,kx=np.meshgrid(np.fft.fftfreq(n,1/n),np.fft.rfftfreq(n,1/n),indexing='ij'); k=np.hypot(kx*bx,ky*by); a=np.where(k>0,np.maximum(k,1e-9)**-p,0)*np.exp(-(k*lo)**2)*(1-np.exp(-(k*hi)**4)); h=np.fft.irfft2(a*np.fft.rfft2(g.normal(size=(n,n))),s=(n,n)); return (h/h.std()).astype(np.float32)
    w=f(1,1.,.02,.6,1)*9; thr=1-np.abs(f(1.,7.,.004,.30,2,1.25)); thr2=1-np.abs(f(1.,4.5,.003,.12,3,1.05)); lump=f(1.,2.2,.012,.8,4,1.6); fine=f(1.,1.6,.002,.05,5,.9); y,x=np.meshgrid(np.arange(n),np.arange(n),indexing='ij'); mv=lambda a:a[y,((x+w).astype(int))%n]; H=.62*mv(thr)+.34*mv(thr2)+.52*lump+.12*fine; R=rank(H); h=cv2.GaussianBlur(np.pad(R,8,mode='wrap'),(0,0),1.5)[8:-8,8:-8]; sx=(np.roll(h,-2,1)-np.roll(h,2,1)); G_=rank(.6*mv(thr2)+.5*fine+.4*lump); B=np.clip(.5+sx*1.4,0,1); A=rank(f(1.,1.5,.08,2.,6,1.9)); im=np.stack([R,G_,B,A],-1); cv2.imwrite(OUT+'water_fall.png',cv2.cvtColor((im*255+.5).astype(np.uint8),cv2.COLOR_RGBA2BGRA)); cv2.imwrite(OUT+'../../../dem/fall.jpg',np.concatenate([(np.clip((R-(1-c))/.16+.5,0,1)*(.6+.4*G_))**.6*255 for c in(.25,.55,.85)],1)[::2,::2])
def puff(n=512):
    """four small clouds of spray in one picture (R, G, B, A), each fading to nothing at the rim"""
    y,x=np.meshgrid((np.arange(n)+.5)/n*2-1,(np.arange(n)+.5)/n*2-1,indexing='ij'); r=np.hypot(x,y); o=[]
    for k in range(4): h=field(n,1.75,.012,1.1,40+k,L=2.); q=np.exp(-(r*1.75)**2)*(1-np.clip((r-.72)/.26,0,1)**2)*np.clip(.55+.42*h,0,1.6); o.append(np.clip(q/np.percentile(q,99.5),0,1))
    im=np.stack(o,-1); cv2.imwrite(OUT+'water_puff.png',cv2.cvtColor((im*255+.5).astype(np.uint8),cv2.COLOR_RGBA2BGRA)); cv2.imwrite(OUT+'../../../dem/puff.jpg',np.concatenate(o,1)[::2,::2]*255)
if __name__=='__main__': [dict(foam=foam,wave=wave,fall=fall,puff=puff)[k]() for k in(sys.argv[1:] or['foam','wave','fall','puff'])]
