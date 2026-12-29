"""the instruments of the brass band of the village: trumpet (silver, and one in lacquered brass), clarinet, trombone and its slide, horn, tuba, snare drum with its sling, stick, bass drum with its sling, mallet, and a sheet of music in a holder.
Wind instruments: zero point where the lips touch the mouthpiece, +y the way the air goes there, +z up, +x to the player's right. Drums: see there. Where the hands take hold stands in core/gl_band.h, which moves everything.
Measures are those of real instruments; every tube leads somewhere. Shapes: st_things_kit.py; materials: st_things_mat.py (the same graphs)
  st.sh band                 build, dump, pack, check            python3 st_band.py art          the printed sheet of music alone"""
import sys,os,math; sys.path.insert(0,__file__.rsplit('/',1)[0])
if len(sys.argv)>1 and sys.argv[1]=='art':
    # the march as it stands on the little sheet: our own tune, written from core/gl_march.h
    import re; from PIL import Image,ImageDraw,ImageFont; import numpy as np
    s=open(__file__.rsplit('/',1)[0]+'/../core/gl_march.h').read().split('// trumpet\n')[1].split('\n')[0]; q=np.array([int(x) for x in s.replace(' ','').strip(',').split(',')]).reshape(-1,5); W,H=1320,1000; im=Image.new('L',(W,H),250); d=ImageDraw.Draw(im); F=lambda n,z:ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSerif-%s.ttf'%n,z)
    d.text((W/2,58),'SIX ONE FOUR',font=F('Bold',62),fill=15,anchor='mm'); d.text((W/2,112),'March for the opening of the dam',font=F('Italic',32),fill=25,anchor='mm'); d.text((60,100),'Tempo di marcia',font=F('Bold',26),fill=20,anchor='lm'); step=lambda k:[0,.5,1,1.5,2,3,3.5,4,4.5,5,5.5,6][k%12]//1+7*(k//12-5)
    beat=60/115.2*500; per=6; g=9.; row=0
    for r in range(8):
        y=185+r*100; [d.line([(55,y+i*2*g),(W-55,y+i*2*g)],fill=40,width=2) for i in range(5)]; d.arc([62,y+6,92,y+58],20,330,fill=10,width=5); d.line([(80,y-16),(74,y+88)],fill=10,width=4); d.arc([66,y-22,90,y+20],180,40,fill=10,width=4); d.ellipse([64,y+78,78,y+92],fill=10)
        [d.text((102+i*11,y+[8,30][i]),'b',font=F('Italic',34),fill=15,anchor='mm') for i in range(2)]
        for b in range(per+1): x=130+(W-185)*b/per; d.line([(x,y),(x,y+8*g)],fill=30,width=2 if b<per else 3)
        for b in range(per):          # a bar in which he counts
            if not np.any((q[:,0]/beat/4+.02>=r*per+b)&(q[:,0]/beat/4+.02<r*per+b+1)): x=130+(W-185)*(b+.5)/per; d.rectangle([x-15,y+2*g,x+15,y+3*g+1],fill=12)
        for t,l,k,v,h in q:
            b=t/beat; bar=b/4-r*per
            if not 0<=bar+.02<per: continue
            x=130+(W-185)*(max(bar,0)/per)+20; p=y+8*g-(step(int(k)+2)-2)*g; long=l/beat; full=long<1.6; d.ellipse([x-10,p-7,x+10,p+7],fill=10 if full else 250,outline=10,width=4); up=p>y+4*g; sx=x+9 if up else x-9; e=p-56 if up else p+56; d.line([(sx,p),(sx,e)],fill=10,width=3)
            if long<.45: d.line([(sx,e),(sx+14,e+(22 if up else -22))],fill=10,width=5)
            for z in range(int(y+10*g),int(p)+3,int(2*g)): d.line([(x-16,z),(x+16,z)],fill=30,width=2)
    a=np.asarray(im,float)/255; n=np.random.default_rng(3); import cv2; b=cv2.resize(n.normal(0,1,(26,34)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC); yy,xx=np.mgrid[0:H,0:W]; e=np.minimum(np.minimum(xx,W-xx),np.minimum(yy,H-yy)); tone=.93-.035*np.clip(b,-1,2)-.10*np.exp(-e/28.)-.10*np.exp(-np.hypot(xx-W*.94,yy-H*.93)/110); a=cv2.GaussianBlur(a,(0,0),.7)
    c=np.stack([(.10+.86*a)*tone,(.095+.83*a)*tone*.985,(.10+.74*a)*tone*.95],-1); Image.fromarray((np.clip(c,0,1)*255).astype(np.uint8)).save(sys.argv[2]); sys.exit()
from st_lib import *
TX=B+'assets/tx/st_band_'
MAT='silver lacquer bare steel black pearl felt white wood green skin cord strap cork sheet back hickory'.split(); N={n:i for i,n in enumerate(MAT)}
SIL,LAC,BAR,STE,BLK,PEA,FEL,WHI,WOO,GRE,SKI,COR,STR,CRK,SHE,BAC,HIC=range(len(MAT))
def library():
    from st_things_mat import metal,stuff
    q=lambda n,*a,**k:metal('bd_'+n,*a,**{**dict(up=.06,film=.03,grime=.45),**k}); s=lambda n,*a,**k:stuff('bd_'+n,*a,**k)
    q('silver',(.86,.845,.80),.115,1.,0.,.05,chips=.0,film=.055,grime=.70,spec=.5,scr=.45,wave=.00003); q('lacquer',(.83,.585,.215),.125,1.,.35,.06,chips=.34,chip=(.50,.335,.135),chipm=.92,grime=.62,scr=.40,wave=.00003)
    q('bare',(.62,.43,.19),.27,1.,0.,.14,chips=0.,rust=.06,rustcol=(.10,.070,.030),grime=.85,scr=.7); q('steel',(.62,.615,.60),.17,1.,0.,.05,chips=0.,grime=.7,scr=.6)
    q('black',(.0125,.0105,.0100),.27,0.,.25,.16,chips=.10,chip=(.035,.028,.024),chipm=0.,grain=.00005,gs=900.); q('pearl',(.80,.78,.73),.16,0.,.6,.08,chips=0.,grime=.8); q('felt',(.70,.675,.61),.95,0.,0.,.10,chips=0.,grime=.8,grain=.0007,gs=900.,spec=.15); q('white',(.78,.765,.715),.44,0.,.15,.05,chips=.16,chip=(.52,.49,.43),chipm=0.,grime=.8,grain=.00006,gs=900.)
    s('wood','okoume_veneer',.55,(.62,.34,.17),1.05,.72,.12,.26,.5,.75,.35,.30,(9.,420.),(.55,.36,.19),.45,(.035,.022,.014),.35,6.,.08,.03); s('hickory','okoume_veneer',.40,(1.10,.83,.52),1.0,.74,.10,.30,.5,.75,.35,.30,(9.,420.),(.62,.47,.29),.35,(.16,.10,.055),.30,6.,.08,.03); q('green',(.012,.052,.030),.24,0.,.7,.08,chips=.26,chip=(.40,.29,.17),chipm=0.); q('skin',(.80,.775,.70),.46,0.,.10,.05,chips=0.,film=.05,grime=.75,grain=.00004,gs=700.,spec=.35)
    q('cord',(.70,.685,.63),.85,0.,0.,.1,chips=0.,grime=.9,grain=.0003,gs=1500.,spec=.2); s('strap','brown_leather',.32,(.90,.86,.78),.10,3.1,.06,.46,.45,.12,.9,0.,(30.,30.),(.80,.76,.67),.45,(.060,.050,.038),.45,5.,.10,.05); q('cork',(.42,.27,.15),.80,0.,0.,.15,chips=0.,grain=.0002,gs=700.,spec=.25)
    s('sheet',TX+'notes.png',(1.,1.),(1,1,1),1.,1.,0.,.78,.25,0.,0.,.02,(60.,60.),(.66,.60,.48),.10,(.30,.24,.16),.05,7.,.02,.0); s('back',TX+'notes_back.png',(1.,1.),(1,1,1),1.,1.,0.,.80,.25,0.,0.,.02,(60.,60.),(.66,.60,.48),.2,(.30,.24,.16),.12,7.,.02,.0)
    return [bpy.data.materials['bd_'+n] for n in MAT]
A=lambda *p:np.asarray(p,float)
def spl(P,r=None,n=60):
    """a smooth line through these points, and the radius along it"""
    from scipy.interpolate import CubicSpline as CS,PchipInterpolator as PI
    P=np.asarray(P,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; t=np.linspace(0,s[-1],n); return CS(s,P)(t) if r is None else (CS(s,P)(t),PI(s,np.asarray(r,float))(t))
def frames(P):
    T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; u=np.array([0,0,1.]) if abs(T[0][2])<.8 else np.array([1.,0,0]); U=[]
    for d in T: u=u-d*(u@d); u=u/np.linalg.norm(u); U.append(u)
    U=np.array(U); return T,U,np.cross(T,U)
def flare(K,P,r,m,n=64,t=.0005,bead=.0019,deep=1.,m_in=None):
    """a bell: outside, the wire in its rim, inside down to `deep` of its length. P runs from the narrow end to the mouth"""
    P,r=np.asarray(P,float),np.asarray(r,float); T,U,V=frames(P); a=np.linspace(0,2*np.pi,n+1); ci=np.cos(a),np.sin(a); ringat=lambda p,u,v,q:p+(u[None]*ci[0][:,None]+v[None]*ci[1][:,None])*q; O=[ringat(p,u,v,q) for p,u,v,q in zip(P,U,V,r)]
    for g in np.radians([-120,-60,0,60,120,170]): O.append(ringat(P[-1]+T[-1]*(bead*math.sin(g)*.9),U[-1],V[-1],r[-1]+bead*math.cos(g)+bead*.6))
    k=int(len(P)*(1-deep)); I=[ringat(p,u,v,max(q-t,.001)) for p,u,v,q in zip(P[k:][::-1],U[k:][::-1],V[k:][::-1],r[k:][::-1])]; c=np.repeat(np.r_[np.full(len(P),.5),np.full(6,.72),np.linspace(.52,.10,len(I))],n+1)
    if m_in is None: K.grid(np.array(O+I),m=m,c=c)
    else: K.grid(np.array(O),m=m,c=c[:len(O)*(n+1)]); K.grid(np.array(O[-1:]+I),m=m_in,c=c[(len(O)-1)*(n+1):])
def pipe(K,P,r,m,R=.02,n=18,c=.5): return K.tube(bend(P,R,9),r,n,m,c=c)
def cuff(K,p,d,r,l=.009,h=.0008,m=SIL):
    """the ring where one tube ends in another"""
    d=np.asarray(d,float)/np.linalg.norm(d); K.lathe(A(*p)-d*l/2,d,[(0,r-.0003),(0,r+h),(l*.25,r+h),(l*.33,r+h*.55),(l*.67,r+h*.55),(l*.75,r+h),(l,r+h),(l,r-.0003)],24,m,.00025)
def brace(K,p,q,m,r=.0018,f=.0052):
    p,q=A(*p),A(*q); d=(q-p)/np.linalg.norm(q-p); L=np.linalg.norm(q-p); K.lathe(p,d,[(0,f),(.0009,f*.95),(.0022,r*1.3),(L*.40,r),(L*.46,r*1.9),(L*.5,r*2.2),(L*.54,r*1.9),(L*.60,r),(L-.0022,r*1.3),(L-.0009,f*.95),(L,f)],16,m,.0003)
def slide(K,a,d,l,w,r,m,mi,pull=.004,knob=True,n=16):
    """a tuning slide: two tubes from the points a and a+w along d, l long, with a bow. pull: how far it is drawn out (the inner tubes show)"""
    a,d,w=A(*a),A(*d)/np.linalg.norm(d),A(*w); h=np.linalg.norm(w)/2; W=w/2/h; e=l-h-pull
    for s in(a,a+w): K.rod(s,s+d*e*.62,r,n,m); cuff(K,s+d*e*.60,d,r,.007,.0008,m); K.rod(s+d*e*.5,s+d*(e+pull),r-.0007,n,mi); cuff(K,s+d*(e+pull+.002),d,r-.0004,.006,.0009,m)
    c=a+w/2+d*(e+pull); g=np.linspace(0,np.pi,15); K.tube(np.stack([c-W*h*math.cos(x)+d*h*math.sin(x) for x in g]),r-.0002,n,m)
    if knob: K.lathe(c+d*(h+r*.7),d,[(0,.0022),(.0025,.0020),(.0040,.0036),(.0055,.0038),(.0068,.0024),(.0070,0)],14,m,.0003)
def spit(K,p,up,along,m):
    """a water key: cup with cork, lever, spring"""
    p,u,d=A(*p),A(*up),A(*along); K.lathe(p,u,[(-.002,.0040),(.0015,.0036),(.0018,.0030)],14,m,.0002); K.lathe(p+u*.0018,u,[(0,.0030),(.0012,.0032)],14,CRK); K.lathe(p+u*.0030,u,[(0,.0040),(.0014,.0040),(.0020,.0026),(.0021,0)],14,m,.0003); K.tube(line([p+u*.0045,p+u*.0058+d*.010,p+u*.0050+d*.022,p+u*.0090+d*.032],16),np.linspace(.0016,.0026,16),8,m); x=np.cross(u,d); K.rod(p+u*.0050+d*.014-x*.0045,p+u*.0050+d*.014+x*.0045,.0013,8,STE)
def mouth(K,s=1.,l=.086,shank=.0048,m=SIL):
    """a mouthpiece: cup, rim, throat, shank"""
    K.lathe((0,0,0),(0,1,0),[(.013*s,0),(.0095*s,.0045*s),(.0030*s,.0081*s),(.0004,.0092*s),(0,.0108*s),(.0011*s,.0131*s),(.0045*s,.0133*s),(.0110*s,.0122*s),(.0200*s,.0086*s),(.0265*s,.0062*s),(.0290*s,.0066*s),(.0310*s,.0060*s),(l*.55,shank*1.10),(l,shank)],44,m,.0006)
def piston(K,x,y,z0,z1,m,r=.0104,top=.0165):
    """one valve: casing with its caps, stem and finger button"""
    K.lathe((x,y,z0),(0,0,1),[(.004,r-.001),(z1-z0-.003,r-.001)],32,m); K.lathe((x,y,z0-.002),(0,0,1),[(-.0035,0),(-.0035,.0030),(-.0022,.0036),(0,r*.80),(.0005,r+.0006),(.0080,r+.0008),(.0085,r-.0008)],32,m,.0004,c=[.4,.6,.5,.8,.6,.5,.3]); K.lathe((x,y,z1-.0075),(0,0,1),[(0,r-.0008),(0,r+.0008),(.0070,r+.0006),(.0082,r*.7),(.0085,.0030)],32,m,.0004)
    [K.lathe((x,y,z),(0,0,1),[(0,r-.001),(0,r+.0011),(.0011,r+.0011),(.0011,r-.001)],32,m,.0002) for z in(z0+.0070,z1-.0085)]; K.rod((x,y,z1),(x,y,z1+top-.002),.0019,12,STE); K.lathe((x,y,z1+.0008),(0,0,1),[(0,.0044),(.0016,.0044)],16,FEL); K.lathe((x,y,z1+top-.003),(0,0,1),[(0,.0025),(.0008,.0070),(.0024,.0074),(.0030,.0066),(.0028,.0056)],24,m,.0003); K.lathe((x,y,z1+top-.0004),(0,0,1),[(0,.0057),(.0007,.0040),(.0009,0)],22,PEA)
def trumpet(K,m=SIL):
    """B flat trumpet, 54 cm with its mouthpiece. Left hand: round the valves (-.021,.247,-.030), along z; right hand: finger tips on the buttons (-.021, .222/.2475/.273, .055)"""
    mouth(K); x=-.0215; V=(.222,.2475,.273); K.lathe((0,.056,0),(0,1,0),[(0,.0058),(0,.0078),(.004,.0076),(.006,.0068),(.028,.0064),(.030,.0074),(.034,.0074),(.036,.0061)],28,m,.0004)
    pipe(K,[(0,.080,0),(0,.352,0)],.0058,m); [cuff(K,(0,.345,z),(0,1,0),.0060,.010,.0010,m) for z in(0,-.053)]; [K.rod((0,.350,z),(0,.386,z),.0053,16,BAR if m==LAC else SIL) for z in(0,-.053)]; [cuff(K,(0,.388,z),(0,1,0),.0056,.008,.0010,m) for z in(0,-.053)]
    g=np.linspace(0,np.pi,21); K.tube(np.stack([0*g,.391+.0265*np.sin(g),-.0265+.0265*np.cos(g)],1),.0057,18,m); spit(K,(0,.4175,-.0265-.0055),(0,.35,-.94),(0,-.94,-.35),m); pipe(K,[(0,.345,-.053),(-.002,.300,-.053),(-.012,.278,-.053)],.0058,m,.012); brace(K,(0,.366,-.005),(0,.366,-.048),m,.0014,.0042)
    for y in V: piston(K,x,y,-.089,.034,m)
    [K.box((x,(V[i]+V[i+1])/2,z),(.006,.0060,.012),r=.001,m=m) for i in(0,1) for z in(-.070,.010)]
    # the bell: out of the first valve, back towards the player, round the bow and away
    P=[(x-.004,.214,-.074),(-.038,.198,-.074),(-.044,.170,-.074)]; b=np.linspace(-np.pi/2,np.pi/2,15); bow=[(-.044,.142-.037*math.cos(q),-.037+.037*math.sin(q)) for q in b]; ys=(.180,.25,.32,.38,.43,.47,.500,.520,.532,.5375); rs=(.0068,.0080,.0098,.0125,.0170,.0245,.0350,.0470,.0575,.0615); L=np.concatenate([line(P+bow[:1],10),bow[1:],[(-.044,y,0) for y in np.linspace(.150,.537,54)]]); L[:,1]=L[:,1]
    from scipy.interpolate import PchipInterpolator as PI; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))]; k0=len(L)-54; r=np.r_[np.linspace(.0056,.0066,k0),PI((.150,)+ys,(.0066,)+rs)(L[k0:,1])]; flare(K,L,r,m,64,deep=.45); cuff(K,(-.044,.142,-.074),(0,1,0),.0060,.012,.0009,m); cuff(K,(-.044,.142,0),(0,1,0),.0066,.012,.0009,m)
    brace(K,(-.0055,.172,0),(-.0375,.172,0),m); brace(K,(-.0055,.325,0),(-.0345,.325,0),m); K.box((-.0105,.236,.002),(.009,.022,.010),r=.0015,m=m)
    slide(K,(x+.002,.214,-.032),(0,-1,0),.072,(0,0,-.023),.0056,m,BAR if m==LAC else SIL,.003); slide(K,(x-.004,.283,-.030),(0,1,0),.104,(0,0,-.040),.0056,m,BAR if m==LAC else SIL,.010); slide(K,(x+.009,.2475,-.043),(1,0,0),.034,(0,0,-.020),.0054,m,BAR if m==LAC else SIL,.002,False)
    g=np.linspace(0,2*np.pi,25)[:-1]; K.tube(np.stack([x-.004+0*g,.338+.0118*np.cos(g),-.0124+.0118*np.sin(g)],1),.0013,8,m,close=True)                                                 # ring for the third finger
    K.tube(line([(0,.300,.0058),(.0005,.306,.0125),(.0005,.319,.0170),(0,.332,.0145),(0,.335,.0100)],22),np.linspace(.0024,.0017,22),10,m); K.tube(line([(x+.002-.004,.176,-.026),(x-.006,.170,-.019),(x+.012,.170,-.019),(x+.008,.176,-.026)],16),.0014,8,m); spit(K,(x-.004,.370,-.0755),(0,0,-1),(0,-1,0),m); holder(K,(-.044,.300,.0088),m)
def holder(K,p,m):
    """the small clamp for the sheet of music: the sheet's zero point stands .012 above p"""
    x,y,z=p; K.lathe((x,y,z-.001),(0,0,1),[(0,.0052),(.0020,.0046),(.0030,.0030),(.012,.0028),(.012,0)],14,m,.0004); K.lathe((x+.0028,y,z+.007),(1,0,0),[(0,.0014),(.004,.0014),(.0042,.0036),(.0070,.0036),(.0072,0)],12,m,.0003)
def notes(K):
    """the sheet of music, 165 x 125 mm in a clip of wire. Zero point: the foot of the clip; the printed side looks to -y, to the player"""
    K.rod((0,0,-.002),(0,.002,.030),.0018,10,SIL); K.tube(line([(0,.0022,.028),(-.030,.0030,.034),(-.052,.0040,.052),(-.056,.0050,.085)],30),.0014,8,SIL); K.tube(line([(0,.0022,.028),(.030,.0030,.034),(.052,.0040,.052),(.056,.0050,.085)],30),.0014,8,SIL); K.box((0,-.0010,.0325),(.050,.0022,.0055),r=.0008,m=SIL)
    x=np.linspace(-.5,.5,34); y=np.linspace(0,1,26); X,Y=np.meshgrid(x,y); D=.0010-.010*X**2-.006*Y**2*np.sin(3*X+.6)-.0055*np.clip((X-.30)/.2,0,1)**2*np.clip((Y-.55)/.45,0,1); P=np.stack([X*.165,D,.029+Y*.125],-1); uv=np.stack([X+.5,Y],-1); c=np.where((np.abs(X)>.487)|(Y>.985)|(Y<.015),.85,.5); K.grid(P,uv,m=SHE,a=.5,c=c); K.grid(P+[0,.0005,0],np.stack([.5-X,Y],-1),m=BAC,a=.5,c=c,flip=True)
def clarinet(K):
    """B flat clarinet, 66 cm: five pieces of black wood, silver rings and keys. Holes on +z. Left hand (0,.255,.004), right hand (0,.430,.004), both along the tube"""
    a=np.linspace(0,2*np.pi,37); rows=[]                                                                                                                                             # the beak
    for y,w,up,lo in((-.0080,.0060,.0004,.0008),(-.0078,.0064,.0010,.0012),(.004,.0082,.0040,.0028),(.018,.0104,.0078,.0052),(.034,.0122,.0118,.0085),(.040,.0128,.0128,.0100),(.066,.0136,.0136,.0125),(.074,.0140,.0140,.0140)): rows.append(np.stack([w*np.cos(a),0*a+y,np.where(np.sin(a)>0,up,lo)*np.sin(a)],1))
    K.grid(np.array(rows)[:,::-1],m=BLK); K.box((0,.028,-.0098),(.0125,.066,.0022),r=.0008,R=rot((1,0,0),-7),m=CRK); [K.lathe((0,y,0),(0,1,0),[(0,.0134),(0,.0150),(.006,.0151),(.006,.0134)],32,STE,.0004) for y in(.034,.050)]; K.box((0,.045,.0146),(.004,.022,.0016),r=.0005,m=STE); [(K.box((0,y,-.0158),(.0120,.0060,.0050),r=.001,m=STE),K.rod((-.010,y,-.0160),(.017,y,-.0160),.0014,10,STE),K.lathe((.015,y,-.0160),(1,0,0),[(0,.0030),(.006,.0034),(.0065,0)],14,STE,.0003)) for y in(.037,.053)]
    K.lathe((0,0,0),(0,1,0),[(.074,.0110),(.074,.0156),(.079,.0158),(.082,.0150),(.108,.0154),(.134,.0150),(.138,.0157),(.140,.0157),(.140,.0118)],44,BLK,.0008); K.lathe((0,0,0),(0,1,0),[(.1402,.0118),(.1402,.0146),(.150,.0140),(.170,.0132),(.345,.0136),(.352,.0148),(.3555,.0148),(.3555,.012)],44,BLK,.0006); K.lathe((0,0,0),(0,1,0),[(.3558,.012),(.3558,.0152),(.364,.0150),(.374,.0139),(.540,.0146),(.566,.0152),(.5745,.0168),(.5745,.013)],44,BLK,.0006)
    K.lathe((0,0,0),(0,1,0),[(.560,.0080),(.575,.0100),(.575,.0182),(.586,.0184),(.600,.0186),(.625,.0225),(.645,.0290),(.660,.0368),(.6655,.0392),(.668,.0385),(.667,.0360),(.650,.0268),(.630,.0195),(.605,.0140),(.58,.0110)],52,BLK,.0008); [K.lathe((0,y,0),(0,1,0),[(0,r-.0016),(0,r+.0004),(l,r+.0004),(l,r-.0016)],44,STE,.0004) for y,r,l in((.0735,.0158,.0050),(.1350,.0158,.0050),(.3490,.0150,.0064),(.3560,.0154,.0056),(.5690,.0170,.0055),(.5752,.0186,.0065),(.6630,.0389,.0040))]
    hole=lambda y,x=0.,r=.0044,z=.0133:(K.lathe((x,y,z-.0030),(0,0,1),[(0,r+.0016),(.0036,r+.0011),(.0036,r),(.0004,r*.95),(0,0)],20,BLK,.0003),K.tube([(x+(r+.0030)*math.cos(q),y+(r+.0030)*math.sin(q),z+.0004) for q in np.linspace(0,2*np.pi,21)[:-1]],.0011,8,STE,close=True))
    cup=lambda y,x,z,r,d=(0,0,1):K.lathe(A(x,y,z)-A(*d)*.0025,d,[(0,r*.9),(.0010,r),(.0024,r*.98),(.0034,r*.72),(.0040,r*.30),(.0040,0)],22,STE,.0005)
    [hole(y) for y in(.2230,.2530,.2850)]; [hole(y,0,.0048,.0140) for y in(.4080,.4390,.4700)]
    for x,y0,y1 in((.0115,.196,.342),(-.0115,.205,.342),(.0122,.380,.560),(-.0122,.380,.560),(.0150,.372,.470)):                                                                    # the long axles on their posts
        z=.0120 if abs(x)<.0149 else .0050; K.rod((x,y0,z),(x,y1,z),.0016,10,STE); [(K.lathe((x*.72,y,z*.72),(x,0,z),[(0,.0028),(.0012,.0018),(.0048,.0016),(.0050,.0026),(.0085,.0026),(.0090,0)],12,STE,.0002)) for y in np.linspace(y0,y1,4)]
    for y,x,z,r in((.176,0,.0146,.0052),(.204,.0040,.0144,.0050),(.238,-.0095,.0125,.0042),(.268,.0098,.0125,.0044),(.306,0,.0150,.0056),(.330,-.006,.0145,.0050),(.392,.0105,.0135,.0050),(.489,0,.0166,.0090),(.516,0,.0170,.0102),(.544,0,.0172,.0108)): cup(y,x,z,r); K.tube(line([(x,y,z+.0008),(x*.5+.006*np.sign(x+.001),y+.008,z+.0014),((.0115 if x>=0 else -.0115),y+.012,.0128)],10),.0013,8,STE)
    for i,(y,x) in enumerate(((.488,-.0165),(.499,-.0185),(.488,.0165),(.499,.0180),(.350,.0165),(.362,.0165),(.374,.0160))): K.box((x,y,.0118 if i<4 else .0070),(.0062,.0098 if i<4 else .0085,.0016),r=.0007,m=STE,R=rot((0,1,0),math.degrees(math.copysign(.55 if i<4 else 1.1,x))))
    cup(.206,0,-.0142,.0042,(0,0,-1)); K.tube(line([(0,.206,-.0155),(0,.225,-.0168),(0,.248,-.0160)],12),.0016,8,STE); K.box((0,.251,-.0156),(.0075,.0110,.0016),r=.0007,m=STE); K.box((0,.432,-.0158),(.012,.020,.0022),r=.0008,m=STE); K.tube(line([(-.006,.424,-.016),(-.006,.4215,-.026),(.006,.4215,-.026),(.006,.424,-.016)],16),.0017,8,STE); holder(K,(0,.3525,.0154),STE)
def trombone(K):
    """tenor trombone without its slide, 1.0 m. Left hand: at the brace (-.0275,.100,-.034), along (.63,0,.78). The two inner tubes of the slide run from y = .12 to .72 at x,z = 0,0 and -.055,-.068"""
    m=LAC; o=A(-.055,0,-.068); mouth(K,1.32,.088,.0062); K.lathe((0,.055,0),(0,1,0),[(0,.0070),(0,.0092),(.005,.0090),(.008,.0080),(.032,.0078),(.034,.0094),(.052,.0094),(.054,.0080)],28,m,.0004)
    for p in(A(0,0,0),o): K.rod(p+[0,.085,0],p+[0,.125,0],.0088,22,m); cuff(K,p+[0,.122,0],(0,1,0),.0088,.008,.0009,SIL); K.rod(p+[0,.110,0],p+[0,.722,0],.0067,20,SIL)
    e=o/np.linalg.norm(o); brace(K,e*.0085+[0,.097,0],o-e*.0085+[0,.097,0],m,.0034,.0085); K.box(o*.5+[0,.110,0],(.010,.016,.007),R=frame(e),r=.002,m=m)
    K.lathe(o+[0,.052,0],(0,1,0),[(0,.0085),(0,.0118),(.004,.0124),(.013,.0124),(.017,.0118),(.017,.0086),(.036,.0086)],28,m,.0006); [K.box(o+A(math.cos(q)*.0124,.0605,math.sin(q)*.0124),(.0012,.010,.0012),r=.0004,m=m) for q in np.linspace(0,2*np.pi,19)[:-1]]
    w=A(-.150,0,.118); b=o+w; pipe(K,[o+[0,.056,0],o+[0,-.130,0]],.0078,m); [cuff(K,p+[0,-.075,0],(0,1,0),.0080,.012,.0010,SIL) for p in(o,b)]; [K.rod(p+[0,-.070,0],p+[0,-.128,0],.0074 if p is o else .0092,20,SIL) for p in(o,b)]; h=np.linalg.norm(w)/2; g=np.linspace(0,np.pi,31); c=o+w/2+[0,-.130,0]; u=w/2/h
    K.tube(np.stack([c-u*h*math.cos(x)+A(0,-h*.98*math.sin(x),0) for x in g]),np.linspace(.0082,.0102,31),24,m); [cuff(K,p+[0,-.132,0],(0,1,0),r,.010,.0010,SIL) for p,r in((o,.0083),(b,.0102))]; brace(K,c-u*(h-.009)+[0,-.010,0],c+u*(h-.011)+[0,-.010,0],m,.0026,.0075); K.lathe(c+A(0,-h*.98-.030,0),(0,1,0),[(0,0),(0,.0190),(.004,.0215),(.018,.0215),(.022,.0190),(.022,0)],36,m,.0015)
    ys=np.linspace(-.080,.352,70); from scipy.interpolate import PchipInterpolator as PI; r=PI((-.08,0,.08,.15,.21,.26,.295,.320,.338,.348,.352),(.0102,.0122,.0156,.0202,.0265,.0355,.0465,.0600,.0790,.0990,.1080))(ys); flare(K,np.stack([b[0]+0*ys,ys,b[2]+0*ys],1),r,m,80,deep=.55,bead=.0023); K.lathe((b[0],.232,b[2]),(0,1,0),[(0,.0292),(.0005,.0308),(.010,.0330),(.0105,.0322)],60,SIL,.0003)
    brace(K,o+u*.008+[0,.020,0],b-u*.0125+[0,.020,0],m,.0030,.0085); brace(K,o+u*.008+[0,-.055,0],b-u*.0108+[0,-.055,0],m,.0026,.0075); holder(K,(b[0],.055,b[2]+.0140),m)
def tslide(K):
    """the outer slide, closed: the same zero point as the trombone, moves along +y. Right hand: at its brace (-.0275,.146,-.034)"""
    m=LAC; o=A(-.055,0,-.068); e=o/np.linalg.norm(o)
    for p in(A(0,0,0),o): K.lathe(p+[0,.128,0],(0,1,0),[(0,.0070),(0,.0094),(.012,.0094),(.014,.0084),(.030,.0082)],24,SIL,.0004); K.lathe(p+[0,.150,0],(0,1,0),[(0,.0070),(0,.0079),(.572,.0079),(.572,.0070)],22,m); cuff(K,p+[0,.716,0],(0,1,0),.0079,.016,.0011,SIL)
    brace(K,e*.0085+[0,.146,0],o-e*.0085+[0,.146,0],SIL,.0034,.0080); h=np.linalg.norm(o)/2; g=np.linspace(0,np.pi,25); c=o/2+[0,.724,0]; K.tube(np.stack([c-e*h*math.cos(x)+A(0,h*math.sin(x),0) for x in g]),.0082,22,m); brace(K,e*.0085+[0,.705,0],o-e*.0085+[0,.705,0],m,.0022,.0065); K.lathe(c+A(0,h+.006,0),(0,1,0),[(0,.0035),(.004,.0040),(.008,.0060),(.012,.0058),(.0135,0)],16,BLK,.0006); spit(K,c+e*(h*.62)+A(0,h*.80,-.006),(0,.2,-.98),(0,-.98,-.2),m)
def horn(K):
    """double horn. Left hand: finger tips on the levers (-.048,.150,-.098); right hand in the bell (.140,.128,-.330). The bell looks back and to the right"""
    m=LAC; mouth(K,.80,.064,.0040); cx,cy,cz=.012,.190,-.205; ringp=lambda r,x,a0,a1,n=40:np.stack([np.full(n,x),cy+r*np.cos(np.radians(np.linspace(a0,a1,n))),cz+r*np.sin(np.radians(np.linspace(a0,a1,n)))],1)
    # leadpipe: over the top of the body into the change valve
    L=line([(0,.050,-.001),(0,.085,-.006),(-.002,.130,-.020),(-.004,.180,-.044),(-.006,.240,-.065),(-.006,.290,-.100),(-.006,.318,-.150),(-.006,.324,-.205)],50); K.tube(L,np.linspace(.0042,.0062,50),18,m); K.lathe((0,.044,-.0005),(0,1,-.10),[(0,.0046),(0,.0062),(.006,.0060),(.020,.0050)],22,SIL,.0004)
    # the bell branch: the front of the circle, round below and out to the right
    P=[(.006,.140,-.078),(.010,.200,-.066),(.014,.262,-.085),(.016,.308,-.132),(.016,.326,-.195),(.018,.312,-.262),(.030,.272,-.312),(.056,.224,-.334),(.093,.180,-.338),(.128,.145,-.336),(.150,.123,-.334),(.166,.107,-.333)]; r=(.0068,.0074,.0084,.0098,.0118,.0148,.0200,.0290,.0480,.0820,.1180,.1540); C,R=spl(P,r,96); flare(K,C,R,m,84,deep=.42,bead=.0024); K.lathe((.006,.144,-.0782),(0,1,.1),[(0,.0070),(0,.0082),(.012,.0082),(.012,.0070)],24,SIL,.0003)
    # the coils of the long and the short horn
    K.tube(ringp(.121,-.006,-60,205),.0063,18,m); K.tube(ringp(.106,.006,-95,190),.0063,18,m); K.tube(ringp(.121,.022,20,215),.0063,18,m); pipe(K,[(-.006,.250,-.310),(.004,.200,-.300),(.010,.170,-.262)],.0062,m,.03); pipe(K,[(-.006,.080,-.256),(-.010,.104,-.236),(-.010,.128,-.214)],.0062,m,.02); pipe(K,[(.006,.086,-.224),(.000,.108,-.208),(-.004,.130,-.196)],.0062,m,.02); pipe(K,[(.022,.091,-.274),(.020,.130,-.292),(.012,.180,-.270)],.0062,m,.03); pipe(K,[(.022,.304,-.164),(.012,.270,-.160),(.004,.236,-.176)],.0062,m,.02); pipe(K,[(-.006,.324,-.205),(-.008,.306,-.240),(-.010,.262,-.236),(-.010,.240,-.214)],.0062,m,.02)
    # four rotary valves in a row, their levers and slides
    V=[A(-.010,.140+.036*i,-.196-.010*i) for i in range(4)]
    for i,p in enumerate(V):
        K.lathe(p-[.020,0,0],(1,0,0),[(0,0),(0,.0050),(.0010,.0150),(.0035,.0172),(.0050,.0162),(.0350,.0162),(.0365,.0172),(.0390,.0150),(.0400,.0050),(.0400,0)],36,m,.0005); K.lathe(p-[.0215,0,0],(1,0,0),[(-.0050,0),(-.0050,.0040),(0,.0044)],16,SIL,.0003)
        t=A(-.050,.128+.021*i,-.094-.002*i); K.box(t,(.0100,.0175,.0016),R=rot((0,1,0),-24),r=.0007,m=SIL,ce=1.); K.tube(line([t+[.004,0,-.001],t+[.012,.002,-.018],A(-.034,.134+.024*i,-.138),A(-.034,.136+.028*i,-.150)],18),.0019,10,SIL); K.rod((-.034,.136+.028*i,-.150),p+[-.026,-.010,.012],.0014,8,SIL); K.lathe(p+[-.026,-.010,.012],(1,0,0),[(-.002,0),(-.002,.0026),(.003,.0026),(.003,0)],12,SIL,.0002)
        for j,(x,dz) in enumerate(((-.022,.0),(.024,.0))):
            if i<3: slide(K,p+A(x*.5,.006*(1-i),-.014),(0,.35*(i-1),-1),(.060,.076,.066)[i],(0,.0150,0),.0056,m,SIL,.005,True,14)
            break
        if i<3: slide(K,p+A(.012,-.004,.014),(0,(-.55,-.1,.35)[i],1),(.052,.038,.056)[i],(0,.0145,0),.0054,m,SIL,.004,True,14)
    K.rod((-.034,.118,-.139),(-.034,.216,-.143),.0024,12,SIL); [K.lathe((-.034,y,-.140),(1,0,0),[(-.004,0),(-.004,.0034),(.018,.0034)],12,SIL,.0003) for y in(.120,.214)]; K.tube(line([(-.012,.232,-.118),(-.034,.236,-.108),(-.050,.226,-.096),(-.052,.212,-.092)],20),.0022,10,SIL)          # hook for the little finger
    brace(K,(-.006,.300,-.128),(.013,.300,-.128),m); brace(K,(-.006,.150,-.068),(.004,.150,-.070),m,.0016,.004); brace(K,(.022,.200,-.084),(.010,.200,-.074),m,.0016,.004); brace(K,(.022,.258,-.300),(.024,.278,-.300),m,.0018,.004); brace(K,(-.002,.205,-.052),(.004,.205,-.060),m,.0016,.004); K.rod((-.006,.320,-.176),(-.006,.334,-.176),.0030,12,m); holder(K,(-.006,.334,-.178),m)
def tuba(K):
    """B flat tuba with four rotary valves, 97 cm. The bell stands to the left of the head. Left hand: outside on the great bow (-.262,.100,-.430); right hand: finger tips on the levers (.036,.212,-.285), which lie one below the other"""
    m=LAC; mouth(K,1.62,.070,.0068); y=.100; Y=lambda P:[(a,y+d,b) for a,b,d in P]
    P=Y([(.012,-.180,0),(.011,-.300,0),(.008,-.420,0),(-.006,-.500,0),(-.044,-.556,0),(-.098,-.574,0),(-.152,-.556,0),(-.190,-.500,0),(-.204,-.420,0),(-.212,-.300,0),(-.222,-.180,0),(-.233,-.060,0),(-.244,.060,0),(-.253,.150,0),(-.259,.215,0),(-.264,.262,0),(-.268,.292,0)]); r=(.0330,.0350,.0380,.0410,.0440,.0465,.0490,.0510,.0530,.0565,.0610,.0670,.0760,.0900,.1130,.1480,.1900); C,R=spl(P,r,130); flare(K,C,R,m,96,deep=.40,bead=.0034)
    for i,(p,q) in enumerate((((.008,-.420),.0384),((-.204,-.420),.0532))): cuff(K,(p[0],y,p[1]),(0.02,0,1),q,.020,.0014,SIL)
    P=Y([(.012,-.182,0),(.010,-.130,0),(-.004,-.090,.002),(-.032,-.072,.004),(-.062,-.086,.006),(-.078,-.128,.006),(-.080,-.200,.006),(-.082,-.330,.006),(-.080,-.420,.006),(-.066,-.462,.006),(-.040,-.474,.006),(-.018,-.456,.008),(-.010,-.410,.012)]); C,R=spl(P,np.linspace(.0326,.0150,len(P)),110); K.tube(C,R,32,m); cuff(K,(.0118,y,-.186),(0,0,1),.0330,.016,.0012,SIL); cuff(K,(-.0805,y+.006,-.300),(0,0,1),.0235,.014,.0011,SIL)
    K.lathe((-.098,y,-.622),(0,0,1),[(0,0),(0,.010),(.003,.012),(.012,.010),(.014,.006)],20,SIL,.0006); g=np.linspace(-62,62,30); K.tube([(-.098+.158*math.sin(math.radians(q)),y,-.470-.156*math.cos(math.radians(q))) for q in g],.0032,10,SIL)          # wire that takes the knocks below
    # leadpipe: round the front of the inner branch down to the valves
    K.lathe((0,.056,0),(0,1,-.25),[(0,.0080),(0,.0108),(.006,.0104),(.026,.0094)],26,SIL,.0005); K.tube(line([(0,.060,-.001),(.004,.100,-.014),(.020,.140,-.042),(.034,.158,-.086),(.032,.164,-.130),(.012,.166,-.166),(-.016,.166,-.182)],50),np.linspace(.0078,.0098,50),20,m); brace(K,(.004,.112,-.030),(-.012,.104,-.056),m,.0026,.007)
    V=[A(-.022,.168,-.196-.047*i) for i in range(4)]
    for i,p in enumerate(V):
        K.lathe(p-[0,.024,0],(0,1,0),[(0,0),(0,.006),(.0012,.0190),(.004,.0218),(.006,.0206),(.044,.0206),(.0462,.0218),(.049,.0190),(.050,.007),(.050,0)],40,m,.0006); K.lathe(p+[0,.026,0],(0,1,0),[(0,.0060),(.006,.0056),(.006,0)],18,SIL,.0004)
        t=A(.034,.206,-.214-.0245*i-.010); K.box(t,(.024,.0022,.0190),r=.0009,m=SIL,ce=1.); K.tube(line([t-[.010,0,0],t+[-.024,-.002,.002],A(-.012,.205,p[2]*.55+t[2]*.45),p+[.010,.034,.010]],20),.0023,10,SIL); K.rod(p+[.010,.034,.010],p+[.0,.034,.0],.0018,8,SIL); K.lathe(p+[.010,.031,.010],(0,1,0),[(0,.0030),(.006,.0030),(.006,0)],12,SIL,.0003)
        if i<3: K.rod(p-[0,0,.018],V[i+1]+[0,0,.018],.0098,18,m)
    K.rod((-.004,.206,-.205),(-.004,.206,-.318),.0026,12,SIL); [K.rod((-.004,.206,z),(-.010,.186,z),.0022,10,SIL) for z in(-.210,-.312)]
    # the slides of the valves lie before the bell, the third one goes round twice
    slide(K,(-.040,.176,-.186),(-1,0,.10),.130,(0,0,-.040),.0098,m,SIL,.008); slide(K,(-.040,.184,-.248),(-1,0,0),.070,(0,0,-.030),.0098,m,SIL,.005); slide(K,(-.040,.176,-.300),(-1,0,-.10),.165,(0,0,-.046),.0098,m,SIL,.010); slide(K,(-.022,.180,-.356),(-.18,0,-1),.165,(-.046,0,.006),.0100,m,SIL,.012); pipe(K,[(-.022,.166,-.355),(-.018,.150,-.392),(-.010,.116,-.412)],.0105,m,.03)
    brace(K,(-.100,.110,-.200),(-.158,.104,-.200),m,.0034,.010); brace(K,(-.103,.110,-.400),(-.152,.104,-.400),m,.0034,.010); brace(K,(-.060,.108,-.250),(-.022,.112,-.250),m,.0034,.010); brace(K,(-.160,.166,-.206),(-.200,.150,-.206),m,.0028,.009); brace(K,(-.180,.166,-.335),(-.198,.148,-.335),m,.0028,.009); K.tube(line([(.040,.112,-.330),(.052,.150,-.320),(.050,.190,-.300),(.044,.204,-.270),(.050,.190,-.244),(.050,.150,-.232),(.044,.112,-.236)],40),.0030,12,SIL); holder(K,(-.036,.104,-.044),m)          # ring for the thumb
def frame_of(at,up,fwd=(0,1,0)):
    """from the frame of the person (x right, y ahead, z up) to the frame of the thing"""
    u=A(*up)/np.linalg.norm(up); f=A(*fwd)-u*(A(*fwd)@u); f/=np.linalg.norm(f); M=np.stack([np.cross(f,u),f,u],1); return lambda P:(np.asarray(P,float)-A(*at))@M
SNARE=dict(at=(-.030,.372,.930),up=(.05,-.12,.99)); BASS=dict(at=(0.,.480,1.020),up=(0,0,1))                                                                                            # the same numbers as in core/gl_band.h
BELT=dict(
 band_6=([(0.0880,0.2036,-0.0752),(0.0920,0.2015,0.0091),(0.0960,0.1939,0.0683),(0.0980,0.1748,0.1152),(0.0980,0.1475,0.1466),(0.0960,0.1282,0.1786),(0.0900,0.1053,0.2186),(0.0800,0.0668,0.2350),(0.0491,0.0406,0.2535),(0.0337,0.0236,0.2530),(0.0000,0.0165,0.2505)],[(0.00,0.62,-0.79),(0.00,0.83,-0.56),(0.00,0.97,-0.24),(0.00,0.99,0.14),(0.00,0.87,0.50),(0.00,0.62,0.79),(0.00,0.31,0.95),(0.00,0.00,1.00),(0.77,-0.41,0.48),(0.54,-0.69,0.48),(0.00,-0.88,0.48)]))
BELT.setdefault('band_7',BELT['band_6'])
def sling(K,to,hooks,on,w=.040):
    """a white leather belt from two hooks over both shoulders and round the neck. on: its way over the clothes of the player, from the chest to the middle of the neck, from the bone spine_05 (tool/band_belt.py measures it on the finished figure)"""
    Q,Nq=on; Q=[(a,b-.02,c+1.275) for a,b,c in Q]; l,r=A(*hooks[0]),A(*hooks[1]); m=lambda q:(-q[0],q[1],q[2]); P=[l]+[m(q) for q in Q]+Q[:-1][::-1]+[r]; Nn=[(0,1,.05)]+[m(q) for q in Nq]+Nq[:-1][::-1]+[(0,1,.05)]
    c=line(P,90); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.asarray(P),axis=0),axis=1))]; t=np.linspace(0,s[-1],90); n=np.stack([np.interp(t,s,np.asarray(Nn,float)[:,k]) for k in range(3)],1); o=to(A(0,0,0)); K.sweep(rect(w,.0032,.0012),to(c),up=to(n)-o,m=STR); return to(l),to(r)
def drum(K,R,h,m,lugs,hoop,rods,axis=(0,0,1)):
    """shell, two heads, two hoops, lugs and screws; its middle at the zero point, along z"""
    K.lathe((0,0,-h/2),(0,0,1),[(0,R-.004),(0,R),(h,R),(h,R-.004)],96,m,.001)
    for s in(1,-1):
        K.push(rot((1,0,0),0 if s>0 else 180)); K.lathe((0,0,h/2),(0,0,1),[(.0075,0),(.0076,R*.30),(.0076,R*.62),(.0074,R*.93),(.0060,R*.985),(-.004,R+.0022),(-.008,R+.0024)],96,SKI,.0006,c=[.24,.34,.47,.50,.42,.30,.3]); hoop(K,R,h/2); K.pop()
    rods(K,R,h)
def snare(K):
    """snare drum, 14 inches, with its white belt. Zero point: the middle of the upper head, +z out of it"""
    R=.1780; h=.140; K.push(E3(),(0,0,-h/2-.0076))
    def hoop(K,R,z): K.lathe((0,0,z),(0,0,1),[(-.004,R+.0030),(-.0045,R+.0105),(-.0025,R+.0110),(-.002,R+.0050),(.0120,R+.0048),(.0135,R+.0095),(.0150,R+.0090),(.0138,R+.0032),(-.002,R+.0030)],96,STE,.0006)
    def rods(K,R,h):
        for i in range(8):
            q=(i+.5)*math.pi/4; d=A(math.cos(q),math.sin(q),0); F=frame(d,(0,0,1)); K.box(d*(R+.0075),(.050,.0125,.013),R=F,r=.004,m=STE,seg=2); [K.lathe(d*(R+.0090)+[0,0,s*.024],(0,0,s),[(0,.0055),(.006,.0052),(.008,.0040)],14,STE,.0004) for s in(-1,1)]; K.rod(d*(R+.0095)+[0,0,-h/2+.004],d*(R+.0095)+[0,0,h/2+.006],.0024,10,STE); [K.lathe(d*(R+.0095)+[0,0,s*(h/2+.0015)],(0,0,s),[(-.002,.0058),(0,.0058),(.0012,.0046),(.0070,.0034),(.0095,.0034),(.0098,0)],12,STE,.0003) for s in(-1,1)]
        K.box((-R-.0085,0,.004),(.014,.030,.060),r=.003,m=STE); K.tube(line([(-R-.014,0,.012),(-R-.024,0,.022),(-R-.024,0,.050)],14),.0032,10,STE); K.box((R+.007,0,-.040),(.010,.030,.030),r=.003,m=STE); [K.rod((-R*.80,(i-9.5)*.0019,-h/2-.0100),(R*.80,(i-9.5)*.0019,-h/2-.0100),.0006,6,STE) for i in range(20)]; [K.box((s*R*.82,0,-h/2-.0100),(.014,.042,.0014),r=.0005,m=STE) for s in(-1,1)]; [K.box((s*R*.98,0,-h/2-.0070),(.060,.014,.0008),r=.0003,m=STR,R=rot((0,1,0),s*14)) for s in(-1,1)]
        K.box((0,-R-.0085,h/2-.018),(.060,.010,.012),r=.003,m=STE); [K.tube(line([(s*.022,-R-.012,h/2-.020),(s*.022,-R-.024,h/2-.012),(s*.022,-R-.022,h/2+.006),(s*.022,-R-.013,h/2+.002)],18),.0021,8,STE) for s in(-1,1)]
    drum(K,R,h,WOO,8,hoop,rods); K.pop(); to=frame_of(**SNARE); u=A(*SNARE['up']); back=lambda s:A(*SNARE['at'])+A(s*.022,-R-.022,-.006); sling(K,to,(back(-1),back(1)),BELT['band_6'],.038); holder(K,(-.060,R*.965,.0060),STE)
def bassdrum(K):
    """bass drum, 22 inches, worn on the chest. Zero point: its middle; the heads look to -x and +x, the right one is struck at (.137,0,0)"""
    R=.2790; h=.260; K.push(rot((0,1,0),90))
    def hoop(K,R,z): K.lathe((0,0,z),(0,0,1),[(-.012,R+.0030),(-.012,R+.0120),(.022,R+.0120),(.022,R+.0030),(-.010,R+.0028)],110,GRE,.0022)
    def rods(K,R,h):
        for i in range(8):
            q=(i+.5)*math.pi/4; d=A(math.cos(q),math.sin(q),0); F=frame(d,(0,0,1)); K.rod(d*(R+.0170)+[0,0,-h/2-.020],d*(R+.0170)+[0,0,h/2+.020],.0030,10,STE); K.box(d*(R+.0090),(.036,.018,.016),R=F,r=.005,m=STE,seg=2)
            for s in(-1,1): K.box(d*(R+.0150)+[0,0,s*(h/2+.006)],(.036,.016,.0035),R=F,r=.0012,m=STE); K.box(d*(R+.0060)+[0,0,s*(h/2+.0235)],(.0035,.016,.022),R=F,r=.0012,m=STE); K.lathe(d*(R+.0170)+[0,0,s*(h/2+.010)],(0,0,s),[(0,.0060),(.008,.0052),(.012,.0034),(.014,.0034)],12,STE,.0004); t=np.cross(d,[0,0,1.]); K.rod(d*(R+.0170)+[0,0,s*(h/2+.026)]-t*.014,d*(R+.0170)+[0,0,s*(h/2+.026)]+t*.014,.0028,10,STE)
    drum(K,R,h,WHI,8,hoop,rods); K.pop(); to=frame_of(**BASS); q=math.radians(118); hk=lambda s:A(*BASS['at'])+A(s*.075,(R+.010)*math.cos(q),(R+.010)*math.sin(q)); l,r=sling(K,to,(hk(-1),hk(1)),BELT['band_7'],.050); [(K.box(p,(.056,.016,.020),r=.004,m=STE),K.lathe(p-[0,.002,.006],(0,-.4,-.9),[(0,.008),(.012,.007),(.014,0)],14,STE,.0006)) for p in(l,r)]; holder(K,(.050,.02,R+.0125),STE)
def stick(K):
    """drumstick of hickory, 40 cm. Zero point: where the hand holds it, 10 cm from its thick end; the tip at (0,.300,0)"""
    K.lathe((0,-.102,0),(0,1,0),[(0,0),(.0008,.0045),(.004,.0072),(.270,.0072),(.340,.0052),(.383,.0031),(.388,.0033),(.394,.0050),(.400,.0050),(.4045,.0030),(.4055,0)],20,HIC,.0010,c=[.6,.7,.5,.5,.5,.5,.5,.6,.7,.7,.7])
def mallet(K):
    """the mallet of the bass drum. Zero point: the grip; the middle of its felt head at (0,.250,0), 38 mm thick"""
    K.lathe((0,-.090,0),(0,1,0),[(0,0),(.001,.0060),(.006,.0095),(.090,.0088),(.150,.0068),(.330,.0062)],20,HIC,.0015); K.lathe((0,.250,0),(0,1,0),[(-.036,0),(-.036,.012),(-.030,.0245),(-.012,.0335),(.012,.0335),(.030,.0245),(.036,.012),(.036,0)],40,FEL,.007); K.lathe((0,.286,0),(0,1,0),[(-.001,.0085),(.0010,.0080),(.0025,.0035),(.0026,0)],20,STE,.0005); K.tube([(.0068*math.cos(q*40),-.030-.050*q,.0068*math.sin(q*40)) for q in np.linspace(0,1,2)],.0001,6,STR)
def shapes(): return dict(band_trumpet=trumpet,band_trumpet_2=lambda K:trumpet(K,LAC),band_clarinet=clarinet,band_trombone=trombone,band_trombone_slide=tslide,band_horn=horn,band_tuba=tuba,band_snare=snare,band_stick=stick,band_bassdrum=bassdrum,band_mallet=mallet,band_notes=notes)
def build():
    global rot,rect,line,bend,fil,frame,E3
    import st_things_kit as kit; rot,rect,line,bend,fil,frame=kit.rot,kit.rect,kit.line,kit.bend,kit.fil,kit.frame; E3=lambda:np.eye(3); PY=B+'venv/bin/python'
    if not os.path.exists(TX+'notes.png'): subprocess.run([PY,'-W','ignore',H+'st_band.py','art',TX+'notes.png'],check=True)
    if not os.path.exists(TX+'notes_back.png'): subprocess.run([PY,'-c',"import sys,numpy as np,cv2;from PIL import Image;g=np.random.default_rng(5);b=cv2.resize(g.normal(0,1,(9,12)).astype(np.float32),(512,384),interpolation=cv2.INTER_CUBIC);a=.90-.03*b+g.normal(0,.008,b.shape);Image.fromarray((np.clip(np.stack([a*.95,a*.905,a*.80],-1),0,1)*255).astype(np.uint8)).save(sys.argv[1])",TX+'notes_back.png'],check=True)
    M=library(); only=[a for a in sys.argv if a.startswith('band_')]
    for i,(n,f) in enumerate(shapes().items()):
        if only and n not in only: continue
        K=kit.MK(80+i); f(K); kit.put(model(n),n,K,M); v=np.concatenate([l[0] for l in K.L]); print('  %-20s %7d faces  %s %s'%(n,sum(len(l[1]) for l in K.L),np.round(v.min(0),4).tolist(),np.round(v.max(0),4).tolist()),flush=True)
def place(b):
    for n in shapes(): b.model(n,'thing',[])
    b.slots(dry=['bd_sheet','bd_back']); b.J['pictures'].update({'st_band_notes':'the march Six One Four, our own tune, written out by our own program','st_band_notes_back':'the empty back of that sheet'})
if __name__=='__main__': run('band',build,place)
