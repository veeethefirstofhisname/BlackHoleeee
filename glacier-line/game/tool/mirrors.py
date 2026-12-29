"""mirrors.py: the glass of the outside mirrors gets a slot of its own (mirror_glass). As a part of the chrome it was slightly rough, and everything in it blurred. The glass is turned to the eyes of the driver, as everybody does before driving off:
only its normals, the pane stays where it is in its frame (jeep and bus had it square to the car and showed the driver the meadow beside the road). To run after pack.py cars and lamps.py; can be run again at any time"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import glm,numpy as np,os
R='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg/'; unit=lambda a:a/np.linalg.norm(a)
#        the glass lies in this box on the left (and, turned round, on the right): x from, to, y from, to, z from, to; eyes of the driver (gl_rides.h)
CARS={**{'coupe_'+c:((.70,.99,.44,.50,.97,1.11),(-.42,-.05,1.06)) for c in('blue','red','silver','white')},'jeep_body':((.80,1.06,.449,.453,1.33,1.51),(-.38,-.19,1.52)),'bus_body':((1.10,1.32,4.142,4.146,1.89,2.27),(-.55,3.05,1.83)),'loco':((1.398,1.406,4.95,5.66,2.40,3.17),None)}
def split(m,box,eye):
    H,v,n,c,f=glm.read(R+m+'.glm'); v,n,c,f=np.asarray(v,np.float64),np.asarray(n,np.float64),np.asarray(c),np.asarray(f).reshape(-1,3); T=v[f]; q=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); a=np.linalg.norm(q,axis=1); q/=np.maximum(a,1e-12)[:,None]; lo,hi=T.min(1),T.max(1); sl=np.empty(len(f),object)
    for s,i,l in H['parts']: sl[i:i+l]=s
    x0,x1,y0,y1,z0,z1=box; y=np.stack([lo[:,1],hi[:,1]]); y=np.abs(y) if eye is None else y; look=q[:,1]<-.90 if eye else q[:,0]*np.sign(T[:,:,0].mean(1))<-.95; g=np.isin(sl,('chrome_v','chrome','mirror_glass'))&look&(np.abs(T[:,:,0]).min(1)>x0)&(np.abs(T[:,:,0]).max(1)<x1)&(y.min(0)>y0)&(y.max(0)<y1)&(lo[:,2]>z0)&(hi[:,2]<z1)
    assert g.any(),m; u=np.unique(f[g]); both=np.intersect1d(u,np.unique(f[~g])); new=np.arange(len(v)); new[u]=len(v)+np.arange(len(u)); v,n,c=np.r_[v,v[u]],np.r_[n,n[u]],np.r_[c,c[u]]; f=f.copy(); f[g]=new[f[g]]; tell=[]
    if eye:
        for s in(-1,1):
            k=np.unique(f[g&(np.sign(T[:,:,0].mean(1))==s)]); p=v[k].mean(0); to=unit(np.array([.10*s,-1.,-.03])); n[k]=unit(unit(np.array(eye)-p)+to); tell.append('%s %d corners at %s look along %s'%('left' if s<0 else 'right',len(k),p.round(2).tolist(),n[k[0]].round(2).tolist()))
    sl[g]='mirror_glass'; o=[]; F=[]; k=0
    for s in sorted(set(sl.tolist())): e=f[sl==s]; o.append([s,k,len(e)]); F.append(e); k+=len(e)
    f=np.concatenate(F); us=np.unique(f); rm=np.zeros(len(v),np.int64); rm[us]=np.arange(len(us)); info={i:b for i,b in H.items() if i not in('nv','nt','lo','step','m','cl','cs','parts','size','bytes')}; glm.write(R+m+'.glm',v[us],n[us],c[us],rm[f].astype(np.uint32),o,H['step'],int(H['m']+1).bit_length(),H['cs'],**info)
    print(m,'glass %.3f m2, %d triangles, %d corners had been shared |'%(a[g].sum()/2,g.sum(),len(both)),' | '.join(tell),flush=True)
if __name__=='__main__':
    for m in sys.argv[1:] or CARS: split(m,*CARS[m])
