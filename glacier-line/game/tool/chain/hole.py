import sys,json,numpy as np; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool'); import glm
PK='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg/'
def at(x,y,r=6.):
    for d in('land','crag','road','bridge'):
        try: I=json.load(open(PK+d+'/index.json'))
        except Exception as e: print(d,e); continue
        for k,b in I.items():
            if d in('land','crag'): x0,y0,s=b[0],b[1],b[2]; box=(x0,y0,x0+s,y0+s)
            else: q=b if len(b)<8 else [b[0],b[1],b[3],b[4]]; box=tuple(q[:4])
            if box[0]-r<=x<=box[2]+r and box[1]-r<=y<=box[3]+r:
                H,v,n,c,f=glm.read(PK+d+'/'+k+'.glm'); v=v+np.array(H.get('at',[0,0,0])); t=v[f]; m=(t[:,:,0].min(1)<x+r)&(t[:,:,0].max(1)>x-r)&(t[:,:,1].min(1)<y+r)&(t[:,:,1].max(1)>y-r)
                if m.any(): print(d,k,'triangles near',int(m.sum()),'z',t[m][:,:,2].min().round(2),t[m][:,:,2].max().round(2),[p[0] for p in H['parts']])
for a in sys.argv[1:]: x,y=map(float,a.split(',')); print('---',x,y); at(x,y)
