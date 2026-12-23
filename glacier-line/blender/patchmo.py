"""puts pieces that were rendered again into finished files, with soft edges.
args: tag of the pictures, tag of the pieces  |  fix tag x0,y0,x1,y1 (the corner of a plate that changed: plate_fix.exr and empty_fix.exr go into plate, plate_part and empty)"""
import sys,os,glob; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np,OpenEXR
from cut import MO,cutpx
W,H=1920,1074
def load(p,box=None):
    F=OpenEXR.File(p,separate_channels=True); ch={(i,k):c for i,q in enumerate(F.parts) for k,c in q.channels.items()}; h,w=next(iter(ch.values())).pixels.shape
    if box is None: return F,ch,0,0,w,h
    return F,ch,min(max(cutpx(box[0],W),0),W-w),min(max(H-cutpx(box[1],H)-h,0),H-h),w,h
def lay(O,N,edge=8.):
    """the new piece N over the old picture O (both from load); its rim fades unless it lies on the rim of the picture"""
    _,ch,x0,y0,w,h=O; _,cn,a0,b0,u,v=N; xa,xb,ya,yb=max(x0,a0),min(x0+w,a0+u),max(y0,b0),min(y0+h,b0+v)
    if xb-xa<4 or yb-ya<4: return False
    yy,xx=np.mgrid[ya:yb,xa:xb].astype(np.float32); d=np.minimum(np.minimum(np.where(a0<=0,1e3,xx-a0),np.where(a0+u>=W,1e3,a0+u-1-xx)),np.minimum(np.where(b0<=0,1e3,yy-b0),np.where(b0+v>=H,1e3,b0+v-1-yy))); g=np.clip((d-3)/edge,0,1); n=0
    s_,t_=np.s_[ya-y0:yb-y0,xa-x0:xb-x0],np.s_[ya-b0:yb-b0,xa-a0:xb-a0]
    for k,c in ch.items():
        if k not in cn: continue
        o_,n_=c.pixels[s_].astype(np.float32),cn[k].pixels[t_].astype(np.float32); c.pixels[s_]=(np.where(g>.5,n_,o_) if 'Depth' in k[1] or 'Index' in k[1] else o_*(1-g)+n_*g).astype(c.pixels.dtype); n+=1
    assert n==len(ch),(n,len(ch)); return True
def save(F,p): F.write(p[:-4]+'_new.exr'); os.replace(p[:-4]+'_new.exr',p)
if __name__=='__main__':
    if sys.argv[1]=='fix':
        D=MO(sys.argv[2]); q=[float(v) for v in sys.argv[3].split(',')]; b=(q[0],1-q[3],q[2],1-q[1]); os.makedirs(D+'before',exist_ok=True)
        for n,m in(('plate','plate_fix'),('plate_part','plate_fix'),('empty','empty_fix')):
            if not os.path.exists(D+m+'.exr') or not os.path.exists(D+n+'.exr'): print('missing',n,m); continue
            if os.path.exists(D+f'before/{n}.exr'): print(n,'was done before'); continue
            if n=='plate_part' and 'noboats' in sys.argv: continue
            O=load(D+n+'.exr'); N=load(D+m+'.exr',b)
            if n=='plate_part': bx=[float(v) for v in open(D+'boats.txt').read().split(',')]; F_,ch_,_,_,w,h=O; O=(F_,ch_,min(cutpx(bx[0],W),W-w),min(H-cutpx(1-bx[1],H),H-h),w,h)
            print(n,'at',O[2:],'piece at',N[2:]); os.link(D+n+'.exr',D+f'before/{n}.exr'); ok=lay(O,N); save(O[0],D+n+'.exr'); print(n,'patched' if ok else 'not touched')
        sys.exit()
    A,P=MO(sys.argv[1]),MO(sys.argv[2]); os.makedirs(P+'before',exist_ok=True); n=0
    def parts(D,f):
        O=[]
        for i,b in enumerate(np.atleast_2d(np.load(D+f'{f:04d}.npy'))):
            p=D+f'{f:04d}'+(f'_{i}' if i else '')+'.exr'
            if b[2]>b[0] and os.path.exists(p): O.append((p,load(p,b)))
        return O
    for q in sorted(glob.glob(P+'[0-9][0-9][0-9][0-9].npy')):
        f=int(os.path.basename(q)[:4])
        if not os.path.exists(A+f'{f:04d}.npy') or os.path.exists(P+f'before/{f:04d}.ok'): continue
        N=parts(P,f); done=0
        for p,O in parts(A,f):
            b_=P+'before/'+os.path.basename(p); hit=[lay(O,q_) for _,q_ in N]
            if any(hit): os.path.exists(b_) or os.link(p,b_); save(O[0],p); done+=1
        open(P+f'before/{f:04d}.ok','w').write('1'); n+=done>0
    print('patched',n)
