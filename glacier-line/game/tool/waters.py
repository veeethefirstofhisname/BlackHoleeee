"""water for the feet, the wheels and the ears: where the stream stands, how fast it pulls, where it is loud, and which squares belong to the mountain lake (the big lake is simply everything below its waves)
waters.py          data/waters.bin, read by core/gl_waters.h
"GLA1", double level of the mountain lake, uint32 n: squares of 16 m that touch it (int16 x, y); uint32 n: squares of the stream (int16 x, y, float z0, 256 uint16 surface in cm above z0 + 1 or 0 = dry, 256 int8 and 256 int8 flow towards x and y in 1/20 m/s; cells of 1 m, rows of growing y);
uint32 n: places that are heard (float x, y, z, loudness 0 to 1, 0 stream / 1 waterfall)"""
import sys,struct; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np,torrent as T
V=T.V; OUT=__file__.rsplit('/',2)[0]+'/data/waters.bin'; A=16
def main():
    P=[]
    for tag in T.PARTS:
        c=np.load(V+'creek_%s.npz'%tag); h=c['w']-c['B']; m=(h>.05)&(((c['s']<=T.CUT[0]) if tag=='up' else (c['s']>T.CUT[1]))[:,None]); t,r=c['t'][:,None,:],c['r'][:,None,:]; f=c['u'][...,None]*t+c['v'][...,None]*r; P.append(np.concatenate([np.stack([c['X'][m],c['Y'][m],c['w'][m],h[m]],-1),f[m]],1))
    o=T.film(); s,p,t,r=T.axis(); m=(o['dep']>.03)&(o['s']>T.CUT[0])&(o['s']<T.CUT[1]); i=np.clip(np.searchsorted(s,o['s'][m]),0,len(s)-1); P.append(np.concatenate([np.stack([o['x'][m],o['y'][m],o['z'][m],o['dep'][m]],-1),t[i]*o['spd'][m][:,None]],1)); P=np.concatenate(P)
    x,y=np.floor(P[:,0]).astype(int),np.floor(P[:,1]).astype(int); key=(y+20000)*100000+(x+20000); u,i=np.unique(key,return_inverse=True); n=np.bincount(i); mean=lambda a:np.bincount(i,a)/n; X,Y,Z,D,FX,FY=u%100000-20000,u//100000-20000,mean(P[:,2]),mean(P[:,3]),mean(P[:,4]),mean(P[:,5]); ok=(n>=4)&(D>.05); X,Y,Z,D,FX,FY=(q[ok] for q in(X,Y,Z,D,FX,FY))
    S={}
    for k in range(len(X)): S.setdefault((X[k]//A,Y[k]//A),[]).append(k)
    q=np.load(V+'lakes2.npz'); lv=float(q['lv']); j,i=np.nonzero(q['tarn']>0); tarn=np.unique(np.stack([np.floor((i*2-3600)/A),np.floor((j*2-2600)/A)],-1).astype(int),axis=0); w=[b'GLA1',struct.pack('<dI',lv,len(tarn)),tarn.astype('<i2').tobytes(),struct.pack('<I',len(S))]
    for (a,b),k in sorted(S.items()):
        k=np.array(k); z0=float(Z[k].min()); c=(Y[k]-b*A)*A+X[k]-a*A; g=np.zeros(256,'<u2'); g[c]=np.round((Z[k]-z0)*100).astype(int)+1; fx=np.zeros(256,np.int8); fy=np.zeros(256,np.int8); fx[c]=np.clip(np.round(FX[k]*20),-127,127); fy[c]=np.clip(np.round(FY[k]*20),-127,127); w+=[struct.pack('<hhf',a,b,z0),g.tobytes(),fx.tobytes(),fy.tobytes()]
    b=np.load(V+'stream.npy'); d=np.r_[0,np.cumsum(np.hypot(*np.diff(b[:,:2],axis=0).T))]; e=[]
    for a in np.arange(0,d[-1]-12,12.):
        q0,q1=(np.array([np.interp(a+k,d,b[:,i]) for i in range(3)]) for k in(0,12)); drop=q0[2]-q1[2]; e.append([*((q0+q1)/2),float(np.clip(.22+drop/2.6,.12,1.)),0.])
    q=np.load(T.PL+'mist.npz'); M=np.concatenate([np.asarray(q[k]).reshape(-1,3,4)[:,:,3] for k in q.files]); foot=np.percentile(M,[50],axis=0)[0]; foot[2]=np.percentile(M[:,2],10); e.append([*foot,1.,1.]); e=np.array(e,'<f4'); w+=[struct.pack('<I',len(e)),e.tobytes()]; w=b''.join(w); open(OUT,'wb').write(w)
    print('cells of the stream',len(X),'squares',len(S),'mountain lake squares',len(tarn),'level %.2f'%lv,'flow up to %.1f m/s'%np.hypot(FX,FY).max(),'heard at',len(e),'places, waterfall at',foot.round(1),len(w),'bytes')
if __name__=='__main__': main()
