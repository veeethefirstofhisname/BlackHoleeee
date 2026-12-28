"""letters of the siding: a narrow engineers' alphabet made of strokes, as it was used on plates and stencils in the forties; drawn into pictures (signs, papers) or laid on walls as thin shapes with the bridges of a stencil"""
import numpy as np, math, os, json
TX='/tmp/claude-0/s/952884577171/scratchpad/b3d/assets/tx/st_siding_'
def _arc(cx,cy,rx,ry,a,b,n=9): t=np.radians(np.linspace(a,b,n)); return np.stack([cx+rx*np.cos(t),cy+ry*np.sin(t)],1)
def _j(*p): return np.concatenate([np.atleast_2d(np.asarray(q,float)) for q in p])
def _glyphs():
    """height 7, thickness of the strokes 1: name -> (width, strokes as middle lines, stencil cuts as (stroke, place 0..1))"""
    A=_arc; o=_j(A(2,5,1.5,1.5,90,180),A(2,2,1.5,1.5,180,360),A(2,5,1.5,1.5,0,90)); G={}
    G['A']=(4.2,[[(.45,0),(2.1,6.75)],[(2.1,6.75),(3.75,0)],[(1.0,1.95),(3.2,1.95)]]); G['B']=(4.1,[[(.5,0),(.5,7)],_j((.9,6.5),(2.0,6.5),A(2.0,5.1,1.35,1.4,90,-90),(.9,3.7)),_j((2.1,3.7),A(2.1,2.1,1.5,1.6,90,-90),(.9,.5))])
    G['C']=(4,[_j(A(2,5,1.5,1.5,5,180),A(2,2,1.5,1.5,180,355))]); G['D']=(4.1,[[(.5,0),(.5,7)],_j((.95,6.5),(1.8,6.5),A(1.9,4.8,1.7,1.7,90,0),A(1.9,2.2,1.7,1.7,0,-90),(.95,.5))]); G['E']=(3.8,[[(.5,0),(.5,7)],[(.95,6.5),(3.6,6.5)],[(.95,3.6),(3.2,3.6)],[(.95,.5),(3.6,.5)]]); G['F']=(3.6,[[(.5,0),(.5,7)],[(.95,6.5),(3.5,6.5)],[(.95,3.5),(3.1,3.5)]])
    G['G']=(4.1,[_j(A(2,5,1.5,1.5,8,180),A(2,2,1.5,1.5,180,360),(3.5,3.2),(2.2,3.2))]); G['H']=(4.2,[[(.5,0),(.5,7)],[(3.7,0),(3.7,7)],[(.95,3.6),(3.25,3.6)]]); G['I']=(1,[[(.5,0),(.5,7)]]); G['J']=(3.2,[_j((2.7,7),A(1.4,1.8,1.3,1.3,0,-150))]); G['K']=(4.1,[[(.5,0),(.5,7)],[(3.5,7),(.9,2.7)],[(1.75,4.1),(3.75,0)]]); G['L']=(3.6,[[(.5,0),(.5,7)],[(.95,.5),(3.5,.5)]])
    G['M']=(5.2,[[(.5,0),(.5,7)],[(.75,6.5),(2.6,2.1)],[(2.6,2.1),(4.45,6.5)],[(4.7,0),(4.7,7)]]); G['N']=(4.3,[[(.5,0),(.5,7)],[(.65,6.7),(3.65,.3)],[(3.8,0),(3.8,7)]]); G['O']=(4,[o]); G['P']=(4,[[(.5,0),(.5,7)],_j((.95,6.5),(2,6.5),A(2,4.95,1.5,1.55,90,-90),(.95,3.4))]); G['Q']=(4,[o,[(2.3,1.8),(3.8,-.1)]]); G['R']=(4.1,[[(.5,0),(.5,7)],_j((.95,6.5),(2,6.5),A(2,5.0,1.5,1.5,90,-90),(.95,3.5)),[(2.1,3.4),(3.65,0)]])
    G['S']=(4,[_j(A(2,5.05,1.45,1.45,15,180),A(2.0,5.05,1.45,1.5,180,235,5),(2.6,3.05),A(2.0,1.98,1.5,1.48,40,-165,14))]); G['T']=(3.9,[[(.05,6.5),(3.85,6.5)],[(1.95,6.05),(1.95,0)]]); G['U']=(4.1,[_j((.5,7),A(2.05,2.05,1.55,1.55,180,360),(3.6,7))]); G['V']=(4.1,[[(.4,7),(2.05,.25)],[(2.05,.25),(3.7,7)]]); G['W']=(5.8,[[(.4,7),(1.6,.3)],[(1.6,.3),(2.9,6.6)],[(2.9,6.6),(4.2,.3)],[(4.2,.3),(5.4,7)]]); G['X']=(4.1,[[(.45,7),(3.65,0)],[(3.65,7),(.45,0)]]); G['Y']=(4.1,[[(.4,7),(2.05,3.3)],[(3.7,7),(2.05,3.3)],[(2.05,3.3),(2.05,0)]]); G['Z']=(3.9,[[(.35,6.5),(3.35,6.5)],[(3.35,6.4),(.55,.6)],[(.4,.5),(3.6,.5)]])
    G['0']=(4,[o]); G['1']=(2.7,[[(2.1,0),(2.1,7)],[(1.8,6.4),(.55,5.2)]]); G['2']=(4,[_j(A(2,5.05,1.45,1.45,172,-28,12),(.75,.75)),[(.45,.5),(3.6,.5)]]); G['3']=(4,[_j(A(1.95,5.15,1.35,1.35,165,-85,12)),_j(A(1.95,2.1,1.55,1.6,88,-160,12))]); G['4']=(4.2,[[(2.55,7),(.6,2.0)],[(.6,1.9),(4.0,1.9)],[(3.0,3.7),(3.0,0)]]); G['5']=(4,[[(3.4,6.5),(.95,6.5)],[(.95,6.5),(.8,3.65)],_j(A(1.95,2.3,1.55,1.8,125,-150,13))]); G['6']=(4,[_j((2.95,6.9),A(3.6,2.6,3.1,2.9,130,180,6),A(2,2.05,1.5,1.55,180,540,20))])
    G['7']=(3.7,[[(.3,6.5),(3.35,6.5)],[(3.3,6.3),(1.35,0)]]); G['8']=(4,[A(2,5.2,1.3,1.3,-90,270,20),A(2,2.1,1.5,1.6,90,450,20)]); w,q=G['6']; G['9']=(4,[np.array([4,7.])-q[0]]); G['-']=(2.6,[[(.3,3.4),(2.3,3.4)]]); G['.']=(1,[[(.5,0),(.5,1.)]]); G[',']=(1,[[(.6,1.),(.3,-.8)]]); G[':']=(1,[[(.5,1.),(.5,2.)],[(.5,4.2),(.5,5.2)]]); G['/']=(3.4,[[(.4,-.4),(3.,7.2)]]); G['+']=(3.8,[[(.3,3.4),(3.5,3.4)],[(1.9,1.8),(1.9,5.)]]); G["'"]=(1,[[(.5,5.2),(.5,7.)]])
    return {k:(w,[np.asarray(q,float) for q in s]) for k,(w,s) in G.items()}
G=_glyphs(); SPACE=2.4
def width(t,cap,gap=1.15): return (sum(SPACE if c==' ' else G[c][0]+gap for c in t)-gap)*cap/7
def strokes(t,cap,gap=1.15):
    """middle lines of a text in metres (or pixels), y up, begins at x = 0"""
    x=0.; out=[]
    for c in t:
        if c==' ': x+=SPACE; continue
        w,S=G[c]; out+=[((q+[x,0])*cap/7,c) for q in S]; x+=w+gap
    return out
def ribbon(q,w):
    """a stroke of even width with square ends as quads: points left and right"""
    q=np.asarray(q,float); d=np.linalg.norm(np.diff(q,axis=0),axis=1); q=q[np.r_[True,d>1e-6]]; T=np.diff(q,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); A=np.r_[T[:1],T]; B=np.r_[T,T[-1:]]; N=A+B; N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12; k=np.clip((N*A).sum(1),.5,1); M=np.stack([-N[:,1],N[:,0]],1)*(w/2/k)[:,None]; return q+M,q-M
def stencil(t,cap,weight=1.,bridge=.75):
    """a text as it comes through a stencil: closed letters stand on bridges. (points, triangles, width)"""
    V,F=[],[]; n=0; w=weight*cap/7
    for q,c in strokes(t,cap):
        d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; L=d[-1]; b=bridge*cap/7; cut=[]
        if c in 'OQ0' and len(q)>9: cut=[.0,.5]
        elif c in 'C': cut=[.5]
        elif c in 'DBPR' and len(q)>5: cut=[.5]
        elif c in '689' and len(q)>9: cut=[.30,.80] if c!='8' else [.25,.75]
        elif c in 'GSU2356' and len(q)>5: cut=[.5]
        elif c in 'AVWMN' and L>cap*.8: cut=[.52]
        e=[0.]+[x for k in cut for x in((k*L-b/2,k*L+b/2) if 0<k<1 else ((b/2,) if k==0 else ()))]+[L-(b/2 if 0. in cut else 0)]
        if 0. in cut: e=e[1:]
        for a,z in zip(e[::2],e[1::2]):
            if z-a<w*.3: continue
            s=np.unique(np.r_[a,d[(d>a+1e-6)&(d<z-1e-6)],z]); p=np.stack([np.interp(s,d,q[:,i]) for i in(0,1)],1); l,r=ribbon(p,w); m=len(l); V+=[l,r]; i=np.arange(m-1); F+=[np.stack([n+i,n+m+i,n+m+i+1],1),np.stack([n+i,n+m+i+1,n+i+1],1)]; n+=2*m
    return np.concatenate(V),np.concatenate(F),width(t,cap)
# ---- the pictures
def pictures():
    """all signs and papers of the siding on one picture: name -> (x0,y0,x1,y1) of 2048 x 2048, y down"""
    from PIL import Image,ImageDraw,ImageFont; from scipy.ndimage import gaussian_filter as blur,distance_transform_edt as edt,maximum_filter
    N=2048; im=Image.new('RGB',(2*N,2*N),(92,84,72)); d=ImageDraw.Draw(im); R={}; g=np.random.default_rng(3); kind=np.zeros((N,N),np.int8); hole=np.zeros((N,N),bool)
    def text(t,cap,cx,y,col,w=1.,left=False):
        x=cx if left else cx-width(t,cap)/2; T=w*cap/7
        for q,_ in strokes(t,cap): l,r=ribbon(np.c_[x+q[:,0],y-q[:,1]],T); [d.polygon([tuple(2*l[i]),tuple(2*l[i+1]),tuple(2*r[i+1]),tuple(2*r[i])],fill=col) for i in range(len(l)-1)]
    def enamel(name,x,y,w,h,bg,fg,lines,frame=12,screws=2,k=1):
        d.rectangle((2*x-24,2*y-24,2*(x+w)+24,2*(y+h)+24),fill=bg); f=frame
        if f: d.rounded_rectangle((2*(x+f),2*(y+f),2*(x+w-f),2*(y+h-f)),44,outline=fg,width=int(f*1.1))
        R[name]=(x,y,x+w,y+h); kind[y-10:y+h+10,x-10:x+w+10]=k; [text(t,c,x+w/2,y+b,fg,q) for t,c,b,q in lines]
        for px,py in(((x+34,y+h/2),(x+w-34,y+h/2)) if screws==2 else ((x+32,y+32),(x+w-32,y+32),(x+32,y+h-32),(x+w-32,y+h-32)) if screws==4 else ()): yy,xx=np.ogrid[:N,:N]; hole[(xx-px)**2+(yy-py)**2<11**2]=1
    W,Bk,Bl,Rd,Ye=(214,208,190),(26,26,27),(24,42,84),(148,30,22),(206,166,46)
    enamel('both',20,20,1240,340,W,Rd,[('BOTH AT ONCE',138,192,1.05),('TWO LEVERS - TWO MEN - FOUR SECONDS',46,284,.95)],14,4); enamel('pocket',1290,20,738,340,Ye,Bk,[('KEEP OUT',112,166,1.05),('THE GATE NEEDS THIS ROOM',38,240,.95),('AND DOES NOT STOP',38,298,.95)],14,4)
    enamel('drain',20,390,620,250,Bl,W,[('DRAIN',104,144,1.05),('OPEN: TURN LEFT',42,212,.95)],12); enamel('phone',670,390,560,360,W,Bk,[('TELEPHONE',58,100,1.),('1  GATE HOUSE',38,166,.95),('2  GALLERY',38,220,.95),('3  STATION',38,274,.95),('4  DAM',38,328,.95)],10,4)
    enamel('end',1260,390,768,360,W,Bk,[('END OF TRACK',84,142,1.05),('LOOSE ROCK',66,234,1.),('DO NOT ENTER',48,310,.95)],14,4); enamel('load',20,670,620,150,Bk,W,[('COUNTERWEIGHT 1200 KG',35,92,.98)],7); enamel('winch',20,850,620,220,(52,51,48),(176,168,146),[('WINCH NO. 7',62,96,1.05),('CLOSE THE GATE BY HAND',32,148,.95),('210 TURNS',32,194,.95)],7,4)
    enamel('lamp',1260,790,360,150,(190,178,140),Bk,[('LAMPS 12',50,100,1.)],0,0,2); enamel('fuse',1650,790,370,150,(190,178,140),Bk,[('FUSES',54,102,1.)],0,0,2)
    x,y,w,h=670,790,560,760; d.rectangle((2*x-24,2*y-24,2*(x+w)+24,2*(y+h)+24),fill=(206,190,150)); R['order']=(x,y,x+w,y+h); kind[y-10:y+h+10,x-10:x+w+10]=3; F='/usr/share/fonts/truetype/liberation/LiberationMono-%s.ttf'; f=ImageFont.truetype(F%'Regular',2*28); fb=ImageFont.truetype(F%'Bold',2*36); d.text((2*x+88,2*y+92),'STANDING ORDER F',font=fb,fill=(48,42,40)); d.line((2*x+88,2*y+180,2*x+780,2*y+182),fill=(60,54,50),width=5)
    for i,t in enumerate(('1. The gate opens from','   the inside only.','2. Both levers at once.','3. Nobody in the pocket.','4. Lamps out before the','   gate moves.','5. Water: open the drain,','   then report.','6. Nobody speaks about','   this place. Ever.')):
        for j,c in enumerate(t): v=int(g.integers(44,96)); d.text((2*(x+44)+j*2*17.4+g.normal(0,1.),2*(y+128+i*49)+g.normal(0,1.3)),c,font=f,fill=(v,v-6,v-8))
    from scipy.interpolate import CubicSpline as CS; s=np.array([(0,6),(8,-24),(18,-34),(16,4),(30,2),(40,-20),(44,2),(56,-10),(62,3),(78,-8),(84,4),(104,-30),(112,-26),(102,16),(118,0),(136,-8),(142,3),(170,-6),(236,-16)],float); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(s,axis=0),axis=1))]; s=CS(t,s)(np.linspace(0,t[-1],160)); d.line([(2*(x+280)+2*a,2*(y+688)+2*b) for a,b in s],fill=(52,56,104),width=5,joint='curve'); a=np.asarray(im.resize((N,N),Image.LANCZOS)).astype(np.float32)/255
    n=lambda s,k: (lambda q:q/q.std())(blur(g.normal(0,1,(N,N)).astype(np.float32),s,mode='wrap'))*k; e=np.full((N,N),999.,np.float32)
    for x0,y0,x1,y1 in R.values(): yy,xx=np.mgrid[y0:y1,x0:x1]; e[y0:y1,x0:x1]=np.minimum(np.minimum(xx-x0,x1-1-xx),np.minimum(yy-y0,y1-1-yy))
    big=n(46,1.); mid=n(13,1.); fine=n(3.2,1.); tiny=n(1.1,1.); hd=edt(~hole); en=kind==1
    c=.62*np.exp(-e/13)+.95*np.exp(-np.maximum(hd-11,0)/9)+.30*big*np.exp(-e/70)+.27*mid+.13*fine-.03*big; chip=en&((c>1.02)|hole); r=blur(chip.astype(np.float32),2.2); halo=np.clip(r*2.4,0,1)*~chip
    run=np.zeros((N,N),np.float32); src=np.clip(blur(chip.astype(np.float32),2.)*1.4,0,1)*np.clip(.55+.5*n(2.2,1.),0,1); row=np.zeros(N,np.float32)
    for y in range(N): row=np.maximum(row*.986,src[y]); run[y]=row
    run=blur(run,(3,1.3))*en*~chip
    film=np.clip(.34+.20*big+.11*mid+.25*np.exp(-e/30),0,.8)[...,None]; dust=np.array([.33,.27,.19]); a=np.where(en[...,None],a*(1-film*.55)+a*dust*film*.55*1.9,a); a=a*(1-.62*run[...,None])+np.array([.34,.155,.055])*.62*run[...,None]; a=a*(1-.75*halo[...,None])+np.array([.20,.085,.035])*.75*halo[...,None]
    ru=np.array([.155,.078,.042])*(1+.30*fine+.18*tiny)[...,None]; ed=en&~chip&(maximum_filter(chip,3)); a[chip]=ru[chip]; a[ed]=a[ed]*.55+.10
    pa=kind==3; fold=np.minimum(np.abs(np.mgrid[:N,:N][0]-(y0:=R['order'][1])-388),np.abs(np.mgrid[:N,:N][1]-R['order'][0]-283)).astype(np.float32); st=np.clip(.35*big+.22*mid+.8*np.exp(-e/42)-.15,0,1); ring=np.exp(-((np.hypot(np.mgrid[:N,:N][1]-R['order'][0]-430,np.mgrid[:N,:N][0]-R['order'][1]-610)-52)/3.2)**2)*(.5+.3*mid); a[pa]=(a*(1-.50*st[...,None]*np.array([.65,.95,1.35])*.8)*(1-.30*np.exp(-fold/1.6)[...,None])*(1-.42*np.clip(ring,0,1)[...,None]*np.array([.7,1,1.3]))*(1+.022*tiny)[...,None])[pa]
    la=kind==2; a[la]=(a*(1-.42*np.clip(.22*big+.16*mid+.6*np.exp(-e/16)+.12,0,1)[...,None]*np.array([.7,1.,1.4])))[la]; a=a*(1+.012*tiny)[...,None]; os.makedirs(os.path.dirname(TX),exist_ok=True); Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).save(TX+'signs.png'); json.dump({k:[int(q) for q in v] for k,v in R.items()},open(TX+'signs.json','w')); return R
def signs():
    """places of the signs on the picture; the picture is made with the other Python (Blender has no PIL) when it is missing or older than this script"""
    import subprocess
    if not os.path.exists(TX+'signs.json') or os.path.getmtime(TX+'signs.json')<os.path.getmtime(__file__): e={k:v for k,v in os.environ.items() if not k.startswith('PYTHON')}; subprocess.run(['/tmp/claude-0/s/952884577171/scratchpad/b3d/venv/bin/python',os.path.abspath(__file__)],check=True,env=e)
    return json.load(open(TX+'signs.json'))
if __name__=='__main__': pictures()
