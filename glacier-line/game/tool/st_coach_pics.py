"""the drawn pictures of the train: the open pages of the old timetable with the paper band of the bank, and the note below the strap of the watch.
venv/bin/python st_coach_pics.py   writes assets/tx/st_coach_*.png (st_coach.py calls it when a picture is missing or older than this script).
R[name]=(u0,v0,u1,v1): where a thing lies on the sheet 'book' (v grows upwards); measures in millimetres stand in MM"""
import sys,os,math,numpy as np; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
TX='/tmp/claude-0/s/952884577171/scratchpad/b3d/assets/tx/st_coach_'; W,H=2048,1792; D=8.                    # dots on a millimetre
MM=dict(left=(0,0,120,174),right=(124,0,120,174),band=(0,178,164,24),edge=(170,178,40,24),cloth=(214,178,30,24))      # x, y (from above), width, height
R={k:(x*D/W,1-(y+h)*D/H,(x+w)*D/W,1-y*D/H) for k,(x,y,w,h) in MM.items()}
STOPS=[('0,0','Summit','20.52','40',0),('2,4','Upper tunnel','21.02','55',22),('4,1','Forest halt','21.11','60',35),('5,3','Signal box','21.24','60',28),('5,6','Great bridge','21.26','60',18),('6,2','Lower tunnel','21.29','60',30),('8,0','Lake shore','21.38','45',12),('9,1','Station','21.48','25',0)]
def main():
    import st_mail_pic as SM,cv2; from PIL import Image; SM.TX=TX; Sheet,F,hand,noise=SM.Sheet,SM.F,SM.hand,SM.noise            # the same hand as on the wall of the mail carriage: it is the same woman
    s=Sheet(W,H,(.80,.74,.60)); px=lambda q:tuple(int(round(v*D)) for v in q); ink=(.115,.105,.10); red=(.46,.10,.07); blue=(.10,.14,.34); pencil=(.24,.24,.25)
    # ---- two pages, brown at the edges, darker towards the back of the book, spots of tea and oil
    for k,seed in(('left',3),('right',9)):
        x,y,w,h=px(MM[k]); s.paper((x,y,w,h),(.83,.765,.60),seed,.55,1.2); g=np.linspace(0,1,w) if k=='right' else np.linspace(1,0,w); s.a[y:y+h,x:x+w]*=(1-.22*np.exp(-g/.07))[None,:,None]
        c=np.zeros((h,w),np.float32); q=np.random.default_rng(seed+50)
        for _ in range(5): cv2.circle(c,(int(q.uniform(.1,.95)*w),int(q.uniform(.1,.95)*h)),int(q.uniform(10,46)),float(q.uniform(.05,.16)),-1,cv2.LINE_AA)
        s.ink(cv2.GaussianBlur(c,(0,0),3.),(.42,.29,.13),x,y)
    cup=np.zeros((H,W),np.float32); cv2.circle(cup,(int(212*D),int(140*D)),int(33*D),.30,9,cv2.LINE_AA); cup*=np.clip(noise((H,W),(9,10),4,3)*2.4-.62,0,1); cup[:,:int(124*D)]=0; cup[int(174*D):]=0; s.ink(cv2.GaussianBlur(cup,(0,0),2.2),(.38,.24,.10))            # ring of a coffee pot
    # ---- left page: the train
    im,d=s.layer(); rd,r_=s.layer(); T=lambda dr,x,y,t,size,k='r',a='l',f=235: dr.text((x*D,y*D),t,font=F(k,int(size*D)),fill=f,anchor={'l':'ls','c':'ms','r':'rs'}[a]); L=lambda dr,x0,y0,x1,y1,w=1.6,f=215: dr.line([(x0*D,y0*D),(x1*D,y1*D)],fill=f,width=max(int(w*D/8*2),1))
    T(d,14,13,'GLACIER LINE',3.3,'rb'); T(d,108,13,'Winter 1973 / 74',3.3,'ri',a='r'); L(d,14,15,108,15); T(d,61,25,'NIGHT TRAIN 614',7.0,'rb','c'); T(d,61,31,'Post and passengers. Runs every day.',3.4,'ri','c'); L(d,14,34.5,108,34.5,2.4); L(d,14,35.6,108,35.6,.8)
    X=(16,29,82,104); [T(d,x,41,t,3.1,'rb',a) for x,t,a in zip(X,('km','Place','leaves','km/h'),('l','l','r','r'))]; L(d,14,43.2,108,43.2,1.)
    for i,(km,name,t,v,_) in enumerate(STOPS):
        y=52+i*11.2; [T(d,x,y,q,4.6 if j!=1 else 5.0,'rb' if j==1 and i in(0,7) else 'r',a) for j,(x,q,a) in enumerate(zip(X,(km,name,t,v),('l','l','r','r')))]
        if i<7: L(d,29,y+3.5,108,y+3.5,.5,120)
    for x in(26,66,86): L(d,x,37,x,134,.5,130)
    L(d,14,135,108,135,2.4); T(d,14,141,'The carriages are counted before every departure.',3.3,'ri'); T(d,14,146,'In frost the points are swept at the signal box.',3.3,'ri'); T(d,61,166,'27',3.6,'r','c')
    # ---- right page: the line, its slopes and the rules
    o=124; T(d,o+61,14,'THE LINE',5.6,'rb','c'); T(d,o+61,19.5,'Slope in thousandths, bends, speed',3.2,'ri','c'); L(d,o+12,22.5,o+108,22.5,1.8); km=[float(q[0].replace(',','.')) for q in STOPS]; sl=[q[4] for q in STOPS]; u=lambda k:o+14+k/9.1*92; z=[54.]; 
    for a,b,q in zip(km,km[1:],[22,35,28,18,30,12,6]): z.append(z[-1]-(b-a)*q*.20)
    z=np.array(z); z=62-(z-z.min())/(z.max()-z.min())*30; [L(d,u(a),b,u(c),e,1.7) for a,b,c,e in zip(km,z,km[1:],z[1:])]; L(d,o+14,68,o+106,68,.9)
    for i,(a,b) in enumerate(zip(km,z)): L(d,u(a),b,u(a),68,.5,150); T(d,u(a)+{3:-1.6,4:1.8}.get(i,0),71.6,STOPS[i][0],2.3,'r','c')
    for a,b,q in zip(km,km[1:],(22,35,28,18,30,12,6)):
        if b-a>.5: T(d,(u(a)+u(b))/2,66.4,str(q),2.5,'ri','c')
    [d.rectangle([u(a)*D,68*D,u(b)*D,69.4*D],fill=215) for a,b in((2.4,4.0),(6.2,7.7))]; T(d,u(3.2),75.6,'tunnel',2.5,'ri','c'); T(d,u(6.95),75.6,'tunnel',2.5,'ri','c')
    T(d,o+14,84,'RULES FOR THE DRIVER',4.0,'rb')
    for i,t in enumerate(('1. Whistle before every tunnel.','2. On the great bridge nobody brakes hard.','3. Air is for when it must be. Use the electric brake.','4. At a red signal: stop, wait, telephone.','5. If nobody answers: walking pace, and a man goes','    ahead with a lamp.','6. Look back in every bend.')): T(d,o+14,90.5+i*6.0,t,3.65)
    T(d,o+61,166,'28',3.6,'r','c'); s.put(im,ink,.92,.42,31,.7)
    # ---- what Jakob wrote into it: blue ink, pencil. Upright letters that do not hang together
    B=np.zeros((H,W),np.float32); P=np.zeros((H,W),np.float32); w=lambda A,x,y,t,h,k,seed,sl=-.05: hand(A,t,x*D,y*D,h*D,k,sl,seed,1.,.62,1.35,False)
    w(P,55.5,74.6,'goats',2.0,3.0,5); w(P,87.0,63.4,'ice 40',1.9,3.0,7); w(B,84.0,101.8,'21.30',2.6,3.6,11); w(B,107.4,99.0,'two.',2.7,4.0,12); cv2.line(B,(int(107.2*D),int(100.7*D)),(int(117.4*D),int(100.1*D)),.9,4,cv2.LINE_AA)
    w(P,138,140.5,'bend 7: look back, always',2.05,3.0,21); w(B,138,150.5,'Sunday Beat. Bend 7 again.',2.15,3.3,22); w(B,138,157.0,'He never forgets the pot lid.',2.0,3.3,23)
    n=np.clip(.55+1.1*noise((H,W),(H/7,W/7),17,2),0,1); s.ink(np.clip(P*n,0,1),pencil,k=.85); s.ink(np.clip(B*(.70+.4*n),0,1),blue,k=.92)
    # ---- the paper band of the bank: thin brown paper, two red lines, print, a stamp, one tear, the crease of the bundle
    x,y,wd,h=px(MM['band']); s.paper((x,y,wd,h),(.80,.71,.52),77,.35,.8); im,d=s.layer(); rd,r_=s.layer(); T(d,5,188.4,'CANTONAL BANK',7.2,'sb'); T(d,5,196.6,'One hundred notes of one hundred francs',4.7,'s'); s.put(im,(.12,.10,.16),.90,.30,41,.6)
    [L(r_,0,q,164,q,2.0,225) for q in(179.6,200.4)]; s.put(rd,red,.85,.35,42,.6); st=Image.new('L',(int(62*D),int(13*D)),0); from PIL import ImageDraw; q=ImageDraw.Draw(st); q.rounded_rectangle([5,5,st.width-6,st.height-6],12,outline=235,width=5); q.text((st.width/2,st.height/2),'13 FEBRUARY 1974',font=F('mb',int(5.4*D)),fill=240,anchor='mm'); st=st.rotate(2.2,expand=True,resample=Image.BICUBIC); m=np.asarray(st,np.float32)/255.*np.clip(noise((st.height,st.width),(st.height/12,st.width/12),43,3)*2.0-.25,0,1); s.ink(cv2.GaussianBlur(m,(0,0),.8),(.42,.08,.10),int(98*D),int(183.0*D),.92)
    for q in(40.,83.,126.): a=int(q*D); s.a[y:y+h,a-2:a+1]*=.86; s.a[y:y+h,a+1:a+4]*=1.05
    # ---- cut edge of the pages, cloth of the cover
    x,y,wd,h=px(MM['edge']); g=np.random.default_rng(8); l=cv2.GaussianBlur(g.uniform(.55,1.,(h,1)).astype(np.float32),(1,3),.7)*np.ones((1,wd),np.float32); l*=.88+.24*noise((h,wd),(3,9),12,4); s.a[y:y+h,x:x+wd]=np.array((.74,.66,.49),np.float32)*l[...,None]
    x,y,wd,h=px(MM['cloth']); yy,xx=np.mgrid[:h,:wd]; l=.80+.10*np.sin(xx*2*np.pi/6)+.10*np.sin(yy*2*np.pi/6); wear=np.clip(noise((h,wd),(5,6),13,5)*2.6-1.15,0,1); s.a[y:y+h,x:x+wd]=(np.array((.075,.105,.080),np.float32)*(1-wear[...,None])+np.array((.30,.27,.20),np.float32)*wear[...,None])*l[...,None]; s.save('book')
    # ---- the note: a leaf from a small pad, folded twice, written with a pencil in the hand of the wall in the mail carriage
    w_,h_=1024,768; n=Sheet(w_,h_,(1,1,1)); n.paper((0,0,w_,h_),(.90,.87,.76),101,.22,.6); a=np.zeros((h_,w_),np.float32); [hand(a,t,80,190+i*178,46,8.2,.17,60+i,.95,.62,1.) for i,t in enumerate(('He told the truth.','Look in the mountain.','Sunset is too late.'))]; gr=np.clip(.55+1.1*noise((h_,w_),(h_/3.,w_/3.),7,2),0,1); [n.a.__setitem__((slice(i*178+212,i*178+215),slice(0,w_)),n.a[i*178+212:i*178+215]*np.array((.80,.86,.95),np.float32)) for i in range(-1,4) if 0<=i*178+212<h_]; n.ink(a*gr,(.17,.17,.19),k=.93)
    for c in(512,): n.a[:,c-3:c]*=.88; n.a[:,c:c+3]*=1.05
    for r in(384,): n.a[r-3:r]*=.90; n.a[r:r+3]*=1.05
    n.save('note'); print('PICTURES',W,H,w_,h_)
def watch():
    """the colours of the scanned pocket watch (Poly Haven, CC0) made over: tarnished silver instead of brass, no word on the dial. Its relief and roughness carry two names of others: taken out, the letters J. S. and the year engraved instead"""
    import cv2; src='/tmp/claude-0/s/952884577171/scratchpad/b3d/assets/models/vintage_pocket_watch/textures/vintage_pocket_watch_diff_2k.jpg'; a=cv2.imread(src)[:,:,::-1].astype(np.float32)/255.; lin=np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4); Y=lin@np.array((.2126,.7152,.0722),np.float32); sat=(a.max(2)-a.min(2))/np.maximum(a.max(2),1e-3)
    n=len(a)/900.; yy,xx=np.mgrid[:len(a),:a.shape[1]]/n; r=np.hypot(xx-622.,yy-638.); face=r<146.5; ring=face&(sat>.27)&(r<86); k=np.clip((Y/.30)**.70,0,1.42)[...,None]; silver=np.clip(np.array((.60,.585,.555),np.float32)*k,0,.93); warm=np.clip((.30-Y)/.25,0,1)[...,None]*.5; silver=silver*(1-warm)+np.array((.20,.165,.12),np.float32)*warm; m=cv2.GaussianBlur((~face|ring).astype(np.float32),(0,0),.9)[...,None]; out=lin*(1-m)+silver*m
    rr=np.hypot(xx-625.,yy-637.); an=np.arctan2(yy-637.,xx-625.); ok=np.abs(np.abs(an)-np.pi)>1.25; b=np.clip((rr/1.5).astype(int),0,400); w=ok&(rr<60); num=np.bincount(b[w],minlength=401); prof=np.stack([np.bincount(b[w],lin[...,c][w],minlength=401)/np.maximum(num,1) for c in range(3)],1); g=np.clip((58.-rr)/3.,0,1); hide=(g*(~ok))[...,None]; hide=cv2.GaussianBlur(hide.astype(np.float32),(0,0),3.)[...,None]; new=np.stack([np.interp(rr/1.5-.5,np.arange(401),prof[:,c]) for c in range(3)],-1).astype(np.float32); out=out*(1-hide)+new*hide
    # relief and roughness. The back of the case lies in the picture turned by half a right angle: u, v = A (right, up) as one reads it, in metres
    import OpenEXR; from PIL import Image,ImageDraw,ImageFont; read=lambda k:(lambda f:np.asarray(next(iter(f.channels().values())).pixels if len(f.channels())==1 else np.dstack([f.channels()[q].pixels for q in 'RGB']),np.float32))(OpenEXR.File(src.replace('_diff_2k.jpg',k))); no,ro=read('_nor_gl_2k.exr'),read('_rough_2k.exr'); N=len(a)
    A=np.array([[6.1610627,-7.50626749],[7.51059317,6.16417512]]); z0=np.array([.29664103,.69921205]); py,px=np.mgrid[:N,:N]; uv=np.stack([(px+.5)/N-z0[0],1-(py+.5)/N-z0[1]],-1); st=uv@np.linalg.inv(A).T; S_,T_=st[...,0],st[...,1]          # right and up on the back, metres
    box=(np.abs(S_)<.0175)&(np.abs(T_)<.0066); dark=box&(ro-cv2.medianBlur((np.clip(ro,0,1)*255).astype(np.uint8),41).astype(np.float32)/255.<-.075); slope=np.abs(no-cv2.GaussianBlur(no,(0,0),9)).max(2); hid=cv2.dilate(((dark&(slope>.02))|(box&(slope>.09))).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13)))
    no=np.dstack([cv2.inpaint(no[...,c].copy(),hid,6,cv2.INPAINT_NS) for c in range(3)]); ro=cv2.inpaint(ro.copy(),hid,6,cv2.INPAINT_NS); g_=np.random.default_rng(3); ro=np.clip(ro+hid*cv2.GaussianBlur(g_.normal(0,1,(N,N)).astype(np.float32),(0,0),1.1)*.075,0,1)
    disc=np.hypot(px-1421.,py-1450.); q=np.clip((134.-disc)/6.,0,1)[...,None]; no=no*(1-q)+np.array((.5,.5,1.),np.float32)*q
    M=80000; W_,H_=int(.034*M),int(.026*M); im=Image.new('L',(W_,H_)); d=ImageDraw.Draw(im); F='/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf'
    for t,cap,y in(('J. S.',.0072,.0040),('1961.',.0046,-.0066)): f=ImageFont.truetype(F,int(round(cap/.655*M))); b0=d.textbbox((0,0),t,font=f,anchor='ls'); d.text((W_/2-(b0[0]+b0[2])/2,H_/2-(y-cap/2)*M),t,font=f,anchor='ls',fill=255)
    for y,l in((-.0012,.0062),): d.line([(W_/2-l*M,H_/2-y*M),(W_/2+l*M,H_/2-y*M)],fill=255,width=int(.00016*M)); d.ellipse([W_/2-.00042*M,H_/2-(y+.00042)*M,W_/2+.00042*M,H_/2-(y-.00042)*M],fill=255)
    fill=np.asarray(im).astype(np.float32)/255.; deep=np.minimum(cv2.distanceTransform((fill>.5).astype(np.uint8),cv2.DIST_L2,5)/M,.00026); h=cv2.GaussianBlur(-deep*.95,(0,0),2.2); gx,gy=np.gradient(h*M,axis=1),-np.gradient(h*M,axis=0); k=4; sm=lambda q:cv2.resize(q,(W_//k,H_//k),interpolation=cv2.INTER_AREA); fill,gx,gy=map(sm,(fill,gx,gy)); mx=((S_*M+W_/2)/k-.5).astype(np.float32); my=((H_/2-T_*M)/k-.5).astype(np.float32); f_,gx,gy=(cv2.remap(q.astype(np.float32),mx,my,cv2.INTER_LINEAR,borderValue=0.) for q in(fill,gx,gy)); near=(np.hypot(S_,T_)<.017); f_,gx,gy=f_*near,gx*near,gy*near
    R_=A/np.linalg.norm(A[:,0]); gu,gv=R_[0,0]*gx+R_[0,1]*gy,R_[1,0]*gx+R_[1,1]*gy; v=no*2-1; v=np.stack([v[...,0]/np.maximum(v[...,2],.05)-gu,v[...,1]/np.maximum(v[...,2],.05)-gv,np.ones_like(gu)],-1); keep=(np.abs(gu)+np.abs(gv)>1e-5)[...,None]; v/=np.linalg.norm(v,axis=2,keepdims=True); no=np.where(keep,v*.5+.5,no); ro=ro*(1-f_)+.58*f_; out=out*(1-f_[...,None]*np.array((.80,.83,.87),np.float32))
    for y0,y1,k_ in((225,262,-60),(636,708,84)): no[y0:y1,1743:1781]=no[y0+k_:y1+k_,1743:1781]          # scraps of the same name on the inner rim
    # the hands: twenty to seven, thirteen seconds. Blued steel, painted on the dial with their shadow (as bodies they are too fine for the packed model)
    D_=np.array([[-2.27330754,7.4830868],[-7.49167587,-2.26926434]]); xy=(np.stack([(px+.5)/N-.69398463,1-(py+.5)/N-.29177564],-1)@np.linalg.inv(D_).T)*1000.; x_,y_=xy[...,0],xy[...,1]; one=N*np.linalg.norm(D_[:,0])/1000.; cov=lambda d:np.clip(.5-d*one,0,1)
    def blade(q,r0,r1,w0,w1): q=np.radians(q); t=x_*np.sin(q)+y_*np.cos(q); u=np.abs(x_*np.cos(q)-y_*np.sin(q)); return cov(np.maximum(u-np.interp(t,[r0,r1],[w0/2,w1/2]),np.maximum(r0-t,t-r1)))
    def moon(q,r,a_,b_): q=np.radians(q); e=np.hypot(x_-r*np.sin(q),y_-r*np.cos(q)); return cov(np.maximum(e-a_,b_-e)),cov(e-b_)
    H=np.zeros((N,N))
    for q,l,w0,w1,rm,ra,rb,tail in((200.,5.45,.46,.17,3.70,.74,.45,1.25),(240.,7.65,.37,.12,5.65,.62,.39,1.50)): ring_,hole=moon(q,rm,ra,rb); H=np.maximum(H*(1-hole*0),np.maximum(blade(q,-tail,l,w0*1.15,w1)*(1-hole),ring_))
    H=np.maximum(H,np.maximum(blade(78.,-2.3,7.40,.15,.085),cov(np.hypot(x_,y_)-.78))); pin=cov(np.hypot(x_,y_)-.26); sh=cv2.GaussianBlur(np.roll(H,(3,3),(0,1)).astype(np.float32),(0,0),2.0)*(np.hypot(x_,y_)<8.1); H=H.astype(np.float32)[...,None]; out=out*(1-.42*sh[...,None]); out=out*(1-H)+np.array((.010,.015,.042),np.float32)*H; out=out*(1-pin[...,None])+np.array((.42,.41,.39),np.float32)*pin[...,None]; ro=ro*(1-H[...,0])+.38*H[...,0]
    cv2.imwrite(TX+'watch_n.png',(np.clip(no[:,:,::-1],0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,9]); cv2.imwrite(TX+'watch_r.png',(np.clip(ro,0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,9])
    out=np.clip(out,0,1); out=np.where(out<.0031308,out*12.92,1.055*np.maximum(out,1e-6)**(1/2.4)-.055); cv2.imwrite(TX+'watch.png',(out[:,:,::-1]*255+.5).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,9]); print('WATCH',out.shape)
if __name__=='__main__': main(); watch()
