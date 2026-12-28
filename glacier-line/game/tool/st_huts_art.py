"""the pictures of the lonely houses, one sheet of 2048 points: chalk board, log book, label of the honey, plate with the outline of the mountains, small signs
venv/bin/python st_huts_art.py -> assets/tx/st_huts_papers.png and geo/st_huts_cards.json (st_huts.py calls it)"""
import sys,os; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from st_houses_art import *; import json; from st_huts_base import ground,PLOT
S=2048; IM=Image.new('RGB',(S,S),(120,118,110)); C={}
def put(n,im,x,y): IM.paste(im,(x,y)); w,h=im.size; C[n]=[(x+2)/S,1-(y+h-2)/S,(x+w-2)/S,1-(y+2)/S]; assert x+w<=S and y+h<=S,n
def chalk(im,t,xy,px,th=3.,col=(214,214,206),seed=1,a=.86):
    """a line written with chalk: the grain of the board shows through"""
    M,b,p,W=lettering(t,px,'hand',th,seed); m=M.astype(np.float32)/255; g=np.clip(.62+.9*cloud(*m.shape,3,2),0,1); m=cv2.GaussianBlur(m,(0,0),.7)*g*a; im.paste(Image.new('RGB',(m.shape[1],m.shape[0]),col),(int(xy[0]-p),int(xy[1]-b)),Image.fromarray((m.clip(0,1)*255).astype(np.uint8))); return W
def board():
    w,h=1000,760; a=.5+.5*cloud(h,w,260); im=np.stack([30+13*a+cloud(h,w,5,2)*2.2]*3,-1)*np.array([.97,1.02,1.]); y,x=np.mgrid[:h,:w]
    for k in range(26): u,v=r.uniform(0,w),r.uniform(0,h); t=r.uniform(-.5,.5); d=np.abs((x-u)*math.sin(t)+(y-v)*math.cos(t)); l=np.abs((x-u)*math.cos(t)-(y-v)*math.sin(t)); im+=(np.exp(-(d/34)**4)*np.exp(-(l/220)**4)*7*(.6+.5*cloud(h,w,9,2)))[...,None]                      # wiped with a cloth
    im=Image.fromarray(im.clip(0,255).astype(np.uint8)); chalk(im,'POST SEVEN',(60,112),64,5.,seed=3); chalk(im,'Watch   Cpl. Frei',(62,196),36,3.2,seed=4); chalk(im,'Relief   not yet',(62,262),36,3.2,seed=5); d=ImageDraw.Draw(im); q=np.array([[(u,134+3*math.sin(u*.021)) for u in range(56,560,8)]])
    chalk(im,'Day',(62,392),54,4.5,seed=6); chalk(im,'18 332',(250,398),104,8.,seed=7); chalk(im,'nothing to report',(62,478),38,3.,seed=8)
    M=np.zeros((h,w),np.float32); [cv2.polylines(M,[np.round(np.array(p)*16).astype(np.int32)],False,1.,t,cv2.LINE_AA,4) for p,t in [(q[0],4)]]; X=66
    for row in range(4):                                                                 # the days of this summer, in fives
        for k in range(11 if row<3 else 6):
            x0=62+k*82; y0=528+row*56; n=5 if not(row==3 and k==5) else 2
            for i in range(min(n,4)): u=x0+i*12+r.normal(0,1.2); cv2.polylines(M,[np.round(np.array([(u,y0+r.normal(0,2)),(u+r.normal(1,1.5),y0+34+r.normal(0,2))])*16).astype(np.int32)],False,1.,3,cv2.LINE_AA,4)
            if n==5: cv2.polylines(M,[np.round(np.array([(x0-7,y0+28+r.normal(0,2)),(x0+45,y0+6+r.normal(0,2))])*16).astype(np.int32)],False,1.,3,cv2.LINE_AA,4)
    M=cv2.GaussianBlur(M,(0,0),.8)*np.clip(.6+.9*cloud(h,w,3,2),0,1)*.8; b=np.array(im,np.float32); b=b*(1-M[...,None])+np.array([212,212,204])*M[...,None]; return Image.fromarray(b.clip(0,255).astype(np.uint8))
def log():
    """a page of the watch book: every day the same words"""
    im=sheet(700,980,(224,212,180),1.3); d=ImageDraw.Draw(im); [d.line([(40,150+i*42),(664,150+i*42)],fill=(168,172,176),width=1) for i in range(20)]; [d.line([(u,96),(u,950)],fill=(176,120,110),width=2) for u in(150,260)]; text(im,(350,60),'WATCH BOOK   POST SEVEN',SAN,30,(70,66,60),gap=3)
    for i in range(16): hand(im,(52,144+i*42),'%d'%(18317+i),17,th=2,seed=i); hand(im,(166,144+i*42),('0600','0615','0600')[i%3],16,th=2,seed=40+i); hand(im,(276,144+i*42),('all quiet','all quiet','all quiet, snow','all quiet','all quiet, fog','all quiet','2 chamois','all quiet')[(i*5)%8],18,th=2,seed=80+i)
    return im
def label():
    im=sheet(420,300,(238,226,186),.7); d=ImageDraw.Draw(im); y_=(176,112,16); d.rectangle([12,12,407,287],outline=y_,width=5); d.rectangle([22,22,397,277],outline=y_,width=2); text(im,(210,86),'HONEY',SEB,64,(92,52,10),gap=8); text(im,(210,150),'from the forest meadow',SEI,28,(92,52,10)); text(im,(210,240),'R. Moser',SEI,32,(60,40,20))
    for u in(150,210,270): p=[(u+17*math.cos(math.radians(60*k+30)),196+17*math.sin(math.radians(60*k+30))) for k in range(7)]; d.line(p,fill=y_,width=3)
    return im
def peaks():
    """what one sees from the bench, only as a line scratched into metal: ridges behind each other, small crosses for the tops, the bridge below, no names"""
    w,h=1800,560; b=np.stack([96+6*cloud(h,w,90)+3*cloud(h,w,4,2)]*3,-1)*np.array([1.,.985,.94]); x=np.arange(w); M=np.zeros((h,w),np.float32); q=np.random.default_rng(12); below=np.full(w,h*1.)
    def ridge(y0,amp,f0,sd):
        g=np.random.default_rng(sd); y=np.zeros(w); a=1.; f=f0
        for _ in range(7): n=int(w*f)+3; k=g.normal(0,1,n); u=x*f; i=u.astype(int); t=u-i; y+=a*(k[i]*(1-t)+k[i+1]*t); a*=.52; f*=2.1
        return y0-amp*(y-y.min())/np.ptp(y)
    R=[ridge(300,215,.0030,5),ridge(355,150,.0042,8),ridge(430,95,.0060,21)]
    front=np.minimum.accumulate(np.stack(R[::-1]),0)[::-1]
    for i,y in enumerate(R):
        nearer=np.min(np.stack(R[i+1:]),0) if i<2 else np.full(w,1e9); v=y<nearer-2; p=np.stack([x,y],1); s=0
        for e in np.flatnonzero(np.diff(np.r_[v,False].astype(int))): 
            seg=[j for j in range(e,-1,-1) if v[j]] and p[max(np.flatnonzero(~v[:e+1])[-1]+1 if (~v[:e+1]).any() else 0,0):e+1]; len(seg)>2 and cv2.polylines(M,[np.round(seg*16).astype(np.int32)],False,1.,(4,5,6)[i],cv2.LINE_AA,4)
        for j in range(40,w-40,9):                                                   # hatching on the shadow side
            if v[j] and y[min(j+14,w-1)]>y[j]+3: L=22+30*q.random(); cv2.line(M,(j,int(y[j]+5)),(int(j+L*.55),int(y[j]+5+L)),.55,1,cv2.LINE_AA)
        T=[j for j in range(60,w-60) if y[j]==y[j-55:j+56].min() and v[j]][:5]
        for j in T: cv2.line(M,(j-9,int(y[j]-20)),(j+9,int(y[j]-20)),1.,2,cv2.LINE_AA); cv2.line(M,(j,int(y[j]-30)),(j,int(y[j]-8)),1.,2,cv2.LINE_AA)
    zb=478; cv2.line(M,(980,zb),(1560,zb-26),1.,5,cv2.LINE_AA)
    for k in range(9): u=990+k*70; z0=int(zb-26*(u-980)/580); cv2.line(M,(u,z0),(u,z0+40+int(26*math.sin(k/8*3.1))),1.,4,cv2.LINE_AA); k<8 and cv2.ellipse(M,(u+35,z0+22),(30,18),0,180,360,1.,2,cv2.LINE_AA)
    M=cv2.GaussianBlur(M,(0,0),.7); hl=np.roll(M,(2,2),(0,1)); b=b*(1-.80*M[...,None])+34*np.clip(hl-M,0,1)[...,None]; return Image.fromarray(b.clip(0,255).astype(np.uint8))
def small(t,w,h,col,ink,f=SAB,px=60,gap=4):
    im=sheet(w,h,col,.5); text(im,(w/2,h/2+2),t,f,px,ink,gap=gap); return im
def order():
    im=sheet(420,466,(226,218,196),1.2); text(im,(210,50),'STANDING ORDERS',SAB,30,(40,38,36),gap=1); d=ImageDraw.Draw(im); d.line([(40,78),(380,78)],fill=(60,56,52),width=2)
    for i,t in enumerate(('1  Nobody passes.','2  The gate stays shut.','3  Look at the lake','    morning and evening.','4  Oil the hinges in May.','5  Keep the paths raked.','6  Wait for relief.')): d.text((44,96+i*42),t,font=font(SER,29),fill=(44,40,38))
    d.ellipse([300,380,366,446],outline=(120,40,40),width=4); return im
if __name__=='__main__':
    put('board',board(),0,0); put('log',log(),1010,0); put('peaks',peaks(),0,1000); put('label',label(),0,1580); put('order',order(),430,1575)
    put('post',small('POST 7',560,150,(188,186,170),(28,30,28),px=92),870,1580); put('honey',small('HONEY',420,130,(222,196,120),(70,40,10),SEB,74),870,1745); put('name',small('M. ITEN',300,96,(226,222,206),(34,40,60),SEI,54,2),1310,1745)
    put('yard',small('BOATS BUILT AND MENDED',900,120,(40,74,108),(226,220,200),SAB,56,3),870,1890); IM.save(B+'assets/tx/st_huts_papers.png'); json.dump(C,open(B+'geo/st_huts_cards.json','w')); print('pictures of the huts written',list(C))
