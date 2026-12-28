"""stands on a road (or anywhere) in the finished valley and looks around:
vg.py out.jpg what way:place:turn[:side:height:pitch] [fov] [sun azimuth,height] [reach]      what = land,bridge,village or model names joined by +; turn 0 = along the road, 180 = back
vg.py out.jpg what x,y,z,yaw,pitch [fov] ...       z starting with + means above the ground"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np,os,json
if __name__=='__main__': from gate import gate; _gate=gate('vg',1,5500); os.nice(8)          # a picture beside carved rock takes up to 5.5 GB: only one at a time
from view import Scene,T; V=T+'valley/'
def stand(w):
    nm,s,turn,*o=w.split(':'); s,turn=float(s),float(turn); r=float(o[0]) if o else 0.; h=float(o[1]) if len(o)>1 else 1.7; pit=float(o[2]) if len(o)>2 else None
    if nm=='rail': q=np.load(V+'rail.npz'); P=np.c_[q['P'],q['z']]; S=q['x']
    elif nm=='stream': P=np.load(V+'stream.npy'); S=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,:2],axis=0).T))]
    else: P=np.load(V+'way_%s.npz'%nm)['P']; S=np.r_[0,np.cumsum(np.hypot(*np.diff(P[:,:2],axis=0).T))]
    f=lambda u:np.array([np.interp(u,S,P[:,i]) for i in(0,1,2)]); a,b=f(s-3),f(s+3); t=(b-a)/np.hypot(*(b-a)[:2]); p=f(s)+np.array([t[1],-t[0],0])*r+[0,0,h]; yaw=np.degrees(np.arctan2(t[0],t[1]))+turn; return p,yaw,(np.degrees(np.arctan(t[2]))*np.cos(np.radians(turn)) if pit is None else pit)
def floor(x,y):
    """height of the ground, from the tiles"""
    import glm
    for nm,(a,b,s,*_) in json.load(open(T+'pkg/land/index.json')).items():
        if a<=x<a+s and b<=y<b+s: H,v,*_=glm.read(T+'pkg/land/'+nm+'.glm'); d=np.hypot(v[:,0]+H['at'][0]-x,v[:,1]+H['at'][1]-y); i=np.argsort(d)[:6]; return float(np.max(v[i,2]))
def land(S,p,yaw,fov,reach):
    """the tiles that can be seen"""
    n=0; L=[('land/'+k,v) for k,v in json.load(open(T+'pkg/land/index.json')).items()]
    if os.path.exists(T+'pkg/crag/index.json') and not os.environ.get('NOCRAG'): L+=[('crag/'+k,v) for k,v in json.load(open(T+'pkg/crag/index.json')).items()]
    for nm,(x,y,s,lo,hi,*_) in L:
        d=max(abs(x+s/2-p[0]),abs(y+s/2-p[1]))-s/2; c=np.array([x+s/2-p[0],y+s/2-p[1]]); a=np.degrees(np.arctan2(c[0],c[1]))-yaw; a=abs((a+180)%360-180); w=np.degrees(np.arctan2(s*.75,max(np.hypot(*c),1)))
        if d<reach and (d<130 or a<fov/2+w+3): S.add(nm); n+=1
    return n
if __name__=='__main__':
    a=sys.argv; out,ms,w=a[1:4]; fov=float(a[4]) if len(a)>4 else 70.; sun=tuple(float(q) for q in a[5].split(',')) if len(a)>5 else (210.,42.); reach=float(a[6]) if len(a)>6 else 5000.; S=Scene()
    if ',' in w: q=w.split(','); p,yaw,pit=np.array([float(b) for b in q[:3]]),float(q[3]),float(q[4]); p[2]+=floor(p[0],p[1]) if q[2][0]=='+' else 0
    else: p,yaw,pit=stand(w)
    L=os.listdir(T+'pkg')
    for m in ms.split('+'):
        if m=='land': print('tiles',land(S,p,yaw,fov,reach))
        elif m=='road': [S.add(d+'/'+k) for d in('road','bridge') for k,v in json.load(open(T+'pkg/'+d+'/index.json')).items() if max(v[0]-p[0],p[0]-v[2],v[1]-p[1],p[1]-v[3])<reach]
        elif m=='rail': [S.add('track/'+k) for k,v in json.load(open(T+'pkg/track/index.json')).items() if max(v[0]-p[0],p[0]-v[2],v[1]-p[1],p[1]-v[3])<min(reach,1500)]
        elif m.startswith('@'):                                                    # a list of placed pieces, only those near the eye
            q=np.load(T+'place/'+m[1:]+'.npz'); f=np.array([np.sin(np.radians(yaw)),np.cos(np.radians(yaw))])
            if 'kind' in q.files:                                                  # trees, bushes and stones: number of the kind, place, size, turn (and tilt). TREES = metres up to which they are drawn, small things a third of it
                X=np.c_[q['x'],q['y'],q['z']].astype(float); d=X[:,:2]-p[:2]; L_=np.hypot(*d.T); far=float(os.environ.get('TREES',240. if m=='@forest' else reach)); N=[str(n) for n in q['names']]; big=np.array([n.startswith(('trees_','broad_','woods')) for n in N])[q['kind']]
                c=(L_<np.where(big,far,far/3))&(d@f>-25)&(d@np.array([f[1],-f[0]])*np.sign(d@np.array([f[1],-f[0]]))<np.maximum(d@f,0)*np.tan(np.radians(fov/2+6))+14); n=0
                for j in np.unique(q['kind'][c]):
                    w=np.flatnonzero(c&(q['kind']==j)); u=q['turn'][w].astype(float); al,be=(q[o][w].astype(float) if o in q.files else np.zeros(len(w)) for o in 'ab'); ca,sa,cb,sb,cc,sc=np.cos(al),np.sin(al),np.cos(be),np.sin(be),np.cos(u),np.sin(u)
                    R=np.stack([np.stack([cc*cb,cc*sb*sa-sc*ca,cc*sb*ca+sc*sa],-1),np.stack([sc*cb,sc*sb*sa+cc*ca,sc*sb*ca-cc*sa],-1),np.stack([-sb,cb*sa,cb*ca],-1)],1)*q['s'][w].astype(float)[:,None,None]; S.add(N[j].replace('__','/'),np.concatenate([R,X[w][:,:,None]],2)); n+=len(w)
                print(m,n,'plants and stones'); continue
            for k in q.files:
                a=q[k]; d=a[:,:2,3]-p[:2]; c=(np.hypot(*d.T)<min(reach,110. if k.startswith('ballast') else 260. if 'panel' in k or 'hooks' in k else 1e9))&(d@f>-30); 
                if c.any(): S.add(k.replace('__','/'),a[c])
        elif m=='fall': S.add('lake/fall'); S.add('lake/puff',np.load(T+'place/mist.npz')['lake__puff'])
        elif m=='lake': S.add('lake/lake'); S.add('lake/tarn')
        elif m=='water': [S.add('water/'+k) for k,v in json.load(open(T+'pkg/water/index.json')).items() if max(v[0]-p[0],p[0]-v[3],v[1]-p[1],p[1]-v[4])<reach]
        elif m=='bridge': [S.add(f[:-4]) for f in L if f.startswith(('stones_','mortar','edge_','railing','rock_face','rock_cut','rock_plug','portal_stones','portal_mortar'))]
        else: S.add(m)
    print('eye',p.round(1),'yaw %.0f pitch %.0f'%(yaw,pit)); f=np.array([np.sin(np.radians(yaw)),np.cos(np.radians(yaw)),0]); S.draw(out,p,yaw,pit,fov,1280,720,sun=sun,size=float(os.environ.get('SIZE',160. if 'bridge' not in ms else 220.)),centre=p+f*float(os.environ.get('SIZE',160.))*.69,mode=float(os.environ.get('MODE',0)),now=float(os.environ.get('NOW',3.)))
