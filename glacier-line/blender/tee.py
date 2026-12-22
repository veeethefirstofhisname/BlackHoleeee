"""shirts without the emblem, dyed per person (colours in sRGB)"""
import cv2,numpy as np
D='bcfg/extensions/.user/user_default/mpfb/data/clothes/'
S=2048/700
def lin(c): return np.array(c)[::-1]*255.
def load(k):
    im=cv2.imread(D+f'{k}/{k}_diffuse.png').astype(np.float32); a=np.zeros(im.shape[:2],np.float32); f=k.startswith('f'); c,r=((1618,474),182) if f else ((1144,348),140); sh=(-390,0) if f else (0,330); yy,xx=np.mgrid[0:2048,0:2048]; m=np.clip((r-np.hypot(xx-c[0],yy-c[1]))/14,0,1)[...,None]; im=im*(1-m)+np.roll(im,(-sh[1],-sh[0]),(0,1))*m
    y,x=yy/S,xx/S; shirt=((y<300)|((x>508)&(y>398)&(y<602))) if f else ((y<288)|((x>505)&(y>40)&(y<655)&((y<285)|(y>420))))
    return im,shirt,x,y,f
def dye(k,name,col,stripe=None,trim=None,w=9.,duty=.30):
    im,sh,x,y,f=load(k); l=im.mean(-1); hsv=cv2.cvtColor(np.clip(im,0,255).astype(np.uint8),cv2.COLOR_BGR2HSV); orange=(hsv[...,0]<25)&(hsv[...,1]>90)&sh; orange=cv2.dilate(orange.astype(np.uint8),np.ones((7,7)))>0; base=np.median(l[sh&~orange&(l<140)]); q=np.where(orange,1.,np.clip(l/base,.55,1.35)); q=1+(q-1)*.75; c=np.ones(im.shape,np.float32)*lin(col)
    if stripe is not None: u=(x if f else y); s=((u/w)%1)<duty; s=cv2.GaussianBlur(s.astype(np.float32),(0,0),1.1)[...,None]; c=c*(1-s)+lin(stripe)*s
    if trim is not None: c[orange]=lin(trim)
    out=np.where(sh[...,None],np.clip(c*q[...,None],0,255),im); cv2.imwrite(f'assets/tee_{name}.png',out.astype(np.uint8))
dye('female_casualsuit01','p03',(.90,.89,.86),stripe=(.10,.14,.27)); dye('male_casualsuit02','p11',(.52,.54,.56))
dye('female_casualsuit01','w2',(.62,.20,.17)); dye('male_casualsuit02','m2',(.88,.87,.84))
def pieces(k,masks):
    """the rough boxes only say what a pattern piece is; its exact outline comes from the garment's own layout"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.ndimage import distance_transform_edt
    vt,F=[],[]
    for l in open(D+f'{k}/{k}.obj',errors='ignore'):
        if l.startswith('vt '): vt.append([float(q) for q in l.split()[1:3]])
        elif l.startswith('f '): F.append([int(q.split('/')[1])-1 for q in l.split()[1:]])
    vt=np.array(vt); P=np.c_[vt[:,0]*2048,(1-vt[:,1])*2048]; key=np.unique(np.round(vt*8192).astype(int),axis=0,return_inverse=True)[1].ravel(); a=np.concatenate([[(key[f[i]],key[f[i-1]]) for i in range(len(f))] for f in F]); n=key.max()+1; L=connected_components(coo_matrix((np.ones(len(a)),(a[:,0],a[:,1])),shape=(n,n)),directed=False)[1]
    lab=np.full((2048,2048),-1,np.int32)
    for f in F: cv2.fillPoly(lab,[np.round(P[f]).astype(np.int32)],int(L[key[f[0]]]))
    for f in F: cv2.polylines(lab,[np.round(P[f]).astype(np.int32)],True,int(L[key[f[0]]]),2)
    ids=np.unique(lab[lab>=0]); own={i:int(np.argmax([(m&(lab==i)).sum() for m in masks])) for i in ids}; o=np.full(lab.shape,-1); 
    for i in ids: o[lab==i]=own[i]
    ij=distance_transform_edt(o<0,return_distances=False,return_indices=True); o=o[ij[0],ij[1]]; print(k,'pieces',len(ids),{i:own[i] for i in ids}); return [o==i for i in range(len(masks))]
def box(x,y,*B): m=np.zeros(x.shape,bool); [m.__ior__((x>a)&(x<b)&(y>c)&(y<d)) for a,b,c,d in B]; return m
def outfit(k,name,shirt=None,stripe=None,jacket=None,pants=None,wash=.75):
    im=cv2.imread(D+f'{k}/{k}_diffuse.png').astype(np.float32); yy,xx=np.mgrid[0:2048,0:2048]; x,y=xx/S,yy/S; l=im.mean(-1); mx=im.max(-1); out=im.copy()
    if k=='male_casualsuit05': J=box(x,y,(0,414,388,700)); H=box(x,y,(0,112,84,118),(0,146,126,156),(404,486,0,214),(584,672,174,392),(424,562,386,442)); K=~J&~H
    elif k=='male_casualsuit03': H=box(x,y,(28,102,182,362),(300,336,202,392),(552,700,138,396))|(y>416)|((x<104)&(y>362)); H|=((x>385)&(y>395)); J=~H; K=np.zeros_like(J)
    elif k=='male_casualsuit01': J=box(x,y,(252,496,0,336),(252,494,344,700)); F=box(x,y,(0,212,50,214),(504,614,86,136)); H=~J&~F; K=np.zeros_like(J)
    else: K=box(x,y,(0,554,0,384)); H=~K; J=np.zeros_like(H)
    H,J,K=pieces(k,(H,J,K))
    def tint(M,col,p,floor=.35):
        q=l[M&(l>12)]; b=np.median(q); f=np.clip(l/b,floor,1.7); f=1+(f-1)*p; out[M]=np.clip(lin(col)*f[...,None],0,255)[M]
    if jacket is not None: tint(K,jacket,.9)
    if pants is not None: tint(J,pants,wash)
    if shirt is not None:
        if k=='male_casualsuit01': tint(H,shirt,1.)
        else: s=np.clip((mx-46)/90,0,1)[...,None]; c=lin(shirt)*(1-s)+lin(stripe if stripe is not None else shirt)*s; out[H]=c[H]
    cv2.imwrite(f'assets/tee_{name}.png',out.astype(np.uint8))
E='female_elegantsuit01'; M5='male_casualsuit05'; M3='male_casualsuit03'; M1='male_casualsuit01'
outfit(E,'p00',(.86,.88,.90),(.33,.45,.66),(.17,.20,.29)); outfit(E,'p04',(.89,.85,.76),None,(.42,.17,.11)); outfit(M5,'p01',(.72,.78,.86),(.93,.94,.95),(.40,.33,.25),(.22,.25,.33)); outfit(M3,'p10',(.77,.60,.34),None,None,(.20,.21,.25)); outfit(M5,'s00',(.80,.74,.62),(.55,.42,.30),(.22,.29,.20),(.49,.43,.33),.5); outfit(M5,'s01',(.55,.56,.58),None,(.62,.13,.10),(.20,.21,.23),.45); outfit(M3,'s02',(.52,.63,.75),None,None,(.55,.50,.42),.5); outfit(M5,'s06',(.90,.90,.88),None,(.15,.18,.26),(.30,.38,.50)); outfit(M1,'driver',(.55,.63,.74),None,None,(.17,.18,.22),.6); outfit(M1,'p17',(.24,.33,.27),None,None,(.30,.33,.40))
outfit(E,'p00b',(.87,.89,.91),None,(.17,.20,.29)); outfit(M3,'p10b',(.84,.71,.49),None,None,(.20,.21,.25))
outfit(M5,'p01b',(.72,.78,.86),None,(.40,.33,.25),(.22,.25,.33)); outfit(M5,'s00b',(.78,.73,.63),None,(.22,.29,.20),(.49,.43,.33),.5)
