"""flat places for a house beside the roads: shelf.py way length depth [first last]"""
import sys; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool'); from ways import *
G=base2(); B=np.load(V+'stream.npy')
def best(nm,L,D,a=0,b=1e9,gap=5.,n=10):
    q=np.load(V+'way_%s.npz'%nm); P=q['P']; s=along(P[:,:2]); t=np.gradient(P[:,:2],axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); r=np.stack([t[:,1],-t[:,0]],-1); R=np.load(V+'rail.npz')['P']; o=[]
    for i in range(0,len(s),3):
        if not a<=s[i]<=b: continue
        for sd in(1,-1):
            for g in(gap,gap+4,gap+8,gap+14):
                u,w=np.meshgrid(np.linspace(-L/2,L/2,7),np.linspace(g,g+D,6)); x=P[i,0]+t[i,0]*u+r[i,0]*sd*w; y=P[i,1]+t[i,1]*u+r[i,1]*sd*w; z=G(x.ravel(),y.ravel()); dz=z-P[i,2]
                if z.min()<1.4: continue
                if np.hypot(R[:,0]-x.mean(),R[:,1]-y.mean()).min()<25: continue
                o.append((z.max()-z.min()+.35*abs(np.median(dz)),round(float(s[i])),'right' if sd>0 else 'left',g,round(float(x.mean()),1),round(float(y.mean()),1),round(float(z.min()),1),round(float(z.max()),1),round(float(P[i,2]),1)))
    o.sort(); k=[]
    for e in o:
        if all(abs(e[1]-f[1])>L*1.5 or e[2]!=f[2] for f in k): k.append(e)
        if len(k)>=n: break
    print(nm,'house %dx%d'%(L,D)); [print('   score %.1f  s %d %s gap %.0f  at (%.1f, %.1f)  ground %.1f..%.1f  road %.1f'%e) for e in k]
if __name__=='__main__':
    best('east',14,11,1400,4000); best('east',14,11,900,2000,n=6); best('west',44,18,250,1600,n=8); best('west',14,11,0,900,n=5); best('forest',12,10,700,1100,n=6); best('ridge',14,11,0,400,n=5)
