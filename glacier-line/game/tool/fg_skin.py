"""the photographs of the skin are pale and yellow around the ears, where somebody has painted the sideburns away.
temples(im, v, f, uv, eye) takes the wide colour there from the cheek in front of it; everything finer than a finger stays. im: picture of the skin (0..1, r g b), v f uv: skin in person space (y ahead, z up), eye: middle between the eyes.
python3 fg_skin.py WHO OUT.jpg        (after the figure is made) shows the head before and after, without hair"""
import sys,os,numpy as np,cv2; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from fg_lib import spread,margin
def ease(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def temples(im,v,f,uv,eye,say=print):
    S=im.shape[0]; P,m=spread(uv,f,v-eye,S); m=m>0; ax,y,z=np.abs(P[...,0]),P[...,1],P[...,2]
    side=m&(ax>.045)&(z>-.095)&(z<.045)&(y<.012)&(y>-.115)                                # one side of the head; both are done together, x is counted from the middle
    if side.sum()<2000: return im
    # one picture of the side of the head, 1 mm a cell, seen from beside: the outermost skin of both halves for itself
    out=im.copy(); K=200; o=(-.125,-.105); n=(150,160)
    for s in(-1,1):
        h=side&(np.sign(P[...,0])==s); Y=((y[h]-o[0])*1000).astype(int); Z=((z[h]-o[1])*1000).astype(int); ok=(Y>=0)&(Y<n[0])&(Z>=0)&(Z<n[1]); i=(Z*n[0]+Y)[ok]; a=ax[h][ok]; top=np.full(n[0]*n[1],-1.); np.maximum.at(top,i,a); c=im[h][ok]; near=a>top[i]-.0035; cnt=np.bincount(i[near],minlength=n[0]*n[1]); g=np.stack([np.bincount(i[near],c[near,k],minlength=n[0]*n[1]) for k in range(3)],-1).reshape(n[1],n[0],3); w=cnt.reshape(n[1],n[0]).astype(np.float32); T=top.reshape(n[1],n[0])
        # the ear stands out: its outline is where the outermost skin leaves the smooth side of the head
        lay=cv2.morphologyEx(cv2.medianBlur(T.astype(np.float32),5),cv2.MORPH_OPEN,np.ones((45,45),np.uint8)); ear=(T-lay>.006)&(T>0); ear=cv2.morphologyEx(ear.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)); q,lab,st,_=cv2.connectedComponentsWithStats(ear)
        if q<2: say('no ear found'); continue
        e=lab==1+int(np.argmax(st[1:,4])); d=cv2.distanceTransform((~e).astype(np.uint8),cv2.DIST_L2,5); yy=(np.arange(n[0])/1000+o[0])[None,:]; zz=(np.arange(n[1])/1000+o[1])[:,None]; skin=w>0; have=skin&~e; bl=lambda x,sd:cv2.GaussianBlur(x.astype(np.float32),(0,0),sd)
        wide=lambda q,sd:bl(g*q[...,None],sd)/np.maximum(bl(w*q,sd),1e-3)[...,None]; low=np.where(e[...,None],wide(skin,2.5),wide(have,4.)); front=float(np.nonzero(e.any(0))[0].max())/1000+o[0]; lo=float(np.nonzero(e.any(1))[0].min())/1000+o[1]
        give=have&(yy>front+.030)&(yy<front+.055)&(zz>lo-.030)&(zz<lo+.055)               # the cheek two fingers in front of the ear
        if give.sum()<200: say('no cheek found'); continue
        goal=bl(np.where(give[...,None],low,0),14.)/np.maximum(bl(give,14.),1e-4)[...,None]; ref=np.median(low[give],0); far=np.clip(bl(give,14.)*8,0,1)[...,None]; goal=goal*far+ref*(1-far)
        chroma=lambda x:x/np.maximum(x@np.array([.30,.59,.11]),1e-3)[...,None]; k=np.clip(chroma(goal)/np.maximum(chroma(low),1e-3),.80,1.25); lum=np.clip((goal@np.array([.30,.59,.11]))/np.maximum(low@np.array([.30,.59,.11]),1e-3),.80,1.0)[...,None]          # paler skin is made as dark as the cheek, darker skin (the shade of the hair) stays
        pale=np.clip((chroma(low)[...,1]-chroma(goal)[...,1]-.004)/.018,0,1)[...,None]; u=(1-ease(.030,.052,d/1000))[...,None]*skin[...,None]*np.where(e[...,None],pale,1.)*(1-ease(.016,.042,zz))[...,None]*ease(-.113,-.100,yy)[...,None]; G=1+(k*(1+(lum-1)*pale)-1)*u;          # an ear is redder than the cheek; what is pale and yellow within its outline is the skin beside it
        G=bl(G,1.5); q_=np.clip(np.stack([(z[h]-o[1])*1000-.5,(y[h]-o[0])*1000-.5]),0,None); from scipy.ndimage import map_coordinates; gain=np.stack([map_coordinates(G[...,j],q_,order=1,mode='nearest') for j in range(3)],-1); it=np.abs(ax[h]-map_coordinates(np.where(T>0,T,0),q_,order=0,mode='nearest'))<.012; gain=1+(gain-1)*it[:,None]; out[h]=out[h]*gain
        near_=have&(d<25)&(yy>front-.002); say('beside the ear','left' if s<0 else 'right',': ear from y %.0f to %.0f mm, '%(1000*(np.nonzero(e.any(0))[0].min()/1000+o[0]),1000*front),'skin before it',(np.median(low[near_],0)*255).round().astype(int).tolist(),'cheek',(ref*255).round().astype(int).tolist(),'gain',np.median(G[near_],0).round(3).tolist())
    g_=np.where(m[...,None],out/np.maximum(im,1e-3),1.).astype(np.float32); return np.clip(im*margin(g_,m.astype(np.uint8),8),0,1)
if __name__=='__main__':
    import json,fg_fbx; who,o=sys.argv[1:3]; B='/tmp/claude-0/s/952884577171/scratchpad/b3d'; R=f'{B}/out/raw21/{who}/'; D=np.load(R+'raw.npz'); I=json.load(open(R+'raw.json')); J=I['joints']; import fg_rig as rg; t=rg.ahead(J); fl=np.array([t,t,1.]); v=D['skin|v'].astype(float)*fl; lv=D['skin|lv'].astype(np.int64); tl=D['skin|tl']; uv=D['skin|uv_fg'].astype(float); f=tl; V=v[lv]; e=(np.array(J['eye.L'][:3])+np.array(J['eye.R'][:3]))/2*fl
    P=os.environ.get('PEOPLE',B+'/game/people/'); im=cv2.imread(P+who+'_skin_colour.jpg')[...,::-1].astype(np.float32)/255; new=temples(im,V,f,uv,e); from fg_lib import render,tangents; k=(V[f][...,2]>e[2]-.14).all(1); u,i=np.unique(f[k],return_inverse=True); F=i.reshape(-1,3); N=D['skin|n'].astype(float)[u]*fl; rows=[]
    for c in(im,new): p=dict(v=V[u],n=N,uv=uv[u],f=F,t=tangents(V[u],N,uv[u],F),colour=(np.clip(c,0,1)*255+.5).astype(np.uint8),kind=1,cut=False); rows.append(np.hstack([render([p],e+np.array(d),e+np.array([0,-.05,0]),24,460,470,6,'day') for d in((-.40,.47,.02),(-.62,-.03,.02),(.62,.05,.02))]))
    cv2.imwrite(o,np.vstack(rows)[...,::-1],[1,90])
