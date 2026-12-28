"""opens the great cliff where the hollow behind the waterfall is cut into it (tile rock_face_0_0). To be run after every new make of the cliff (tool/crag.py), then hull.py all:
     python tool/st_gallery_holes.py          opens it; a tile that is open already is left alone
     python tool/st_gallery_holes.py back     puts the closed tile back
The cut follows the same broken surface as the walls of the hollow (st_gallery_out.field), so that both meet in one edge"""
from st_gallery_out import *
import glm,shutil,sys
TILE=PK+'rock_face_0_0.glm'; KEEP='/tmp/claude-0/s/952884577171/scratchpad/b3d/keep/rock_face_0_0.closed.glm'; SIGN='hollow 1'
def inside(P):
    """positive: rock that stays"""
    g=np.ones(len(P)); i=np.flatnonzero((P[:,0]>49.5)&(P[:,0]<66.)&(P[:,1]>114.8)&(P[:,1]<131.5)&(P[:,2]>260.)&(P[:,2]<268.5))
    if len(i): d,_=field(P[i]); fl=zf(P[i,0],P[i,1])-.22; u,_,_=WAY.find(P[i]); g[i]=np.maximum(np.maximum(d,fl-P[i,2]),u-6.4)
    return g
def opened(path=TILE):
    H_,v,n,c,f=glm.read(path)
    if H_.get('open')==SIGN: print('the cliff is open already'); return
    if H_.get('open'): assert os.path.exists(KEEP),'opened by an older version and no closed tile is left: make the cliff again first'; H_,v,n,c,f=glm.read(KEEP)
    else: os.makedirs(os.path.dirname(KEEP),exist_ok=True); shutil.copy2(path,KEEP)
    o=np.array(H_['at'],float); P=v.astype(float)+o; g=inside(P); L=np.c_[n,c].astype(float); assert len(H_['parts'])==1; w,F,L,e=cut(P,f.astype(np.int64),L,g); F=F[np.linalg.norm(np.cross(w[F[:,1]]-w[F[:,0]],w[F[:,2]]-w[F[:,0]]),axis=1)>1e-9]; N=L[:,:3]/np.linalg.norm(L[:,:3],axis=1,keepdims=True)
    info={k:H_[k] for k in('name','lib','kind','at') if k in H_}; by=glm.write(path+'.new',(w-o),N,L[:,3:].astype(np.float32),F,[[H_['parts'][0][0],0,len(F)]],step=H_['step'],cstep=H_['cs'],open=SIGN,**info); os.replace(path+'.new',path); print('opened: %d triangles before, %d now, %d points on the edge, %d bytes'%(len(f),len(F),len(e),by))
if __name__=='__main__':
    if sys.argv[1:]==['back']: shutil.copy2(KEEP,TILE); print('closed again')
    else: opened()
