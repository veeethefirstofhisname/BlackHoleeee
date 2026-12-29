"""All sounds of the game, made from numbers: there are no recordings that we may use.
Every loop is computed on a circle (noise, filters, events and slow changes all close after the length of the file), so there is no seam that would have to be hidden.
use: sounds.py                    make everything, write sounds.json, measure
     sounds.py make rain stream   only these (sounds.json is written again as a whole)
     sounds.py check [names]      measure the files and compare them with what is known about the real thing (LIST below); exit code 1 if something is off
     sounds.py draw folder names  pictures of the spectrum over time, to look at"""
import sys,os,json,wave,zlib,numpy as np
from scipy.fft import rfft,irfft,rfftfreq
from scipy.ndimage import uniform_filter1d
SR=48000; C=343.; HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,'..','sounds'); TAU=2*np.pi
dB=lambda v:10**(np.asarray(v)/20.)
sec=lambda T:int(round(T*SR))
clock=lambda n:np.arange(n)/SR
# ---------------------------------------------------------------- filters: functions of the frequency, all causal (nothing rings before the blow)
def lp(c,k=2): return lambda f:1/(1+1j*f/c)**k
def hp(c,k=2): return lambda f:(1j*f/c/(1+1j*f/c))**k
def bp(c,q,a=1.): return lambda f:a/(1+1j*q*(f/c-c/np.maximum(f,1e-3)))
def tilt(d): return lambda f:(np.maximum(f,20)/1000.)**(d/6.02)                                                                    # dB per octave
def bank(*M,dry=0.): return lambda f:dry+sum(a*(-1)**i/(1+1j*q*(f/c-c/np.maximum(f,1e-3))) for i,(c,q,a) in enumerate(M))           # resonances side by side
def pipe(L,r,c=900.): return lambda f:1/(1+r*np.exp(-1j*TAU*f*2*L/430.)/(1+1j*f/c))                                                  # hot pipe, closed at the valves and open at its end: quarter waves
def far(d): return lambda f:dB(-5.*(f/1000.)**1.4*d/1000.)                                                                          # what the air swallows on d metres
def filt(x,*H):
    """filters one after the other; an array is taken as an answer to a blow. On the circle of the length of x"""
    n=x.shape[0]; X=rfft(x,axis=0); f=rfftfreq(n,1/SR)
    for h in H:
        if callable(h): h=h(f)
        else:
            if len(h)>n: h=np.pad(h,(0,-len(h)%n)).reshape(-1,n).sum(0)
            h=rfft(h,n)
        X=X*(h[:,None] if x.ndim>1 else h)
    return irfft(X,n,axis=0)
def aw(f): f2=np.maximum(f,1.)**2; return 12194.**2*f2**2/((f2+20.6**2)*np.sqrt((f2+107.7**2)*(f2+737.9**2))*(f2+12194.**2))*1.2589     # the ear: A curve
def kw(f): r=(f/1500.)**2; return np.where(f>0,(1+1.585*r)/(1+r)*(f/38.)**2/(1+(f/38.)**2),0)                                          # the ear for loudness: K curve, near enough
def ear(y): return y/np.sqrt((filt(y,aw)**2).mean()+1e-20)                                                                           # level 1 for the ear
def mixed(*P): return sum(ear(y)*dB(v) for y,v in P)                                                                                  # (sound, level in dB)
# ---------------------------------------------------------------- noise, slow changes, tones
def hiss(g,n,lo,hi,t=0.,k=2): y=filt(g.normal(size=n),hp(lo,k),lp(hi,k),tilt(t)); return y/y.std()
def wander(g,n,hz,cut=2.2): y=filt(g.normal(size=n),lambda f:np.exp(-(f/hz)**2)*(f>0)); return np.clip(y/y.std(),-cut,cut)            # a slow number around 0, closes at the end
def swell(g,n,hz,d): return dB(d*wander(g,n,hz))                                                                                      # a level that wanders by d dB
def phase(n,f0,dev=None):
    """turning angle: whole number of turns on the length of the file; dev: change of the frequency in Hz"""
    p=TAU*max(round(f0*n/SR),1)*np.arange(n)/n
    return p if dev is None else p+TAU*np.cumsum(dev-dev.mean())/SR
def howl(g,n,f0,dev,wide):
    """narrow noise around a frequency that moves: air that sings on an edge, a wire or a gap"""
    a,b=(filt(g.normal(size=n),lambda f:np.exp(-(f/wide)**2)) for _ in(0,1)); p=phase(n,f0,dev); return (a*np.cos(p)+b*np.sin(p))/a.std()
# ---------------------------------------------------------------- blows and grains
def modes(M,d=None,soft=0.):
    """things that ring: (Hz, strength, seconds until 60 dB less). soft: length of the blow in seconds, a soft blow does not wake high tones"""
    d=d or max(q for _,_,q in M)*1.05; t=clock(sec(d)); y=np.zeros(len(t))
    for i,(f,a,q) in enumerate(M): y+=a*np.exp(-6.9*t/q)*np.sin(TAU*f*t+(.0 if i%2 else .4))/(1+(f*soft)**2)
    return y*np.minimum(t/.0002,1)
def clack(f,turns=2.2): t=clock(sec(turns*2.2/f)+24); return np.exp(-2.3*t*f/turns)*np.sin(TAU*f*t)                                       # two stones touch: hardly more than one pulse
def puff(g,d,lo,hi,t=0.): n=sec(d*4); return hiss(g,n,lo,hi,t)*np.exp(-clock(n)/d)*np.minimum(clock(n)/.0008,1)
def both(a,b): n=max(len(a),len(b)); return np.pad(a,(0,n-len(a)))+np.pad(b,(0,n-len(b)))
def pulses(n,t,a):
    """blows at exact moments (between the samples), closed to a circle"""
    p=np.asarray(t).ravel()*SR; a=np.broadcast_to(a,np.shape(t)).ravel(); i=np.floor(p).astype(np.int64); r=p-i; return np.bincount(i%n,a*(1-r),n)+np.bincount((i+1)%n,a*r,n)
def moments(g,n,rate,env=None):
    k=g.poisson(rate*n/SR)
    if env is None: return g.uniform(0,n/SR,k)
    c=np.cumsum(np.maximum(env,0)); return np.interp(g.uniform(0,c[-1],k),c,clock(n))
def grains(g,n,rate,shapes,heavy=.6,env=None,t=None,a=None):
    """many small blows at random moments. heavy: how unequal they are (few loud ones, many weak ones)"""
    t=moments(g,n,rate,env) if t is None else np.asarray(t); a=np.exp(heavy*g.normal(size=len(t))) if a is None else np.asarray(a); w=g.integers(0,len(shapes),len(t)); X=0; f=None
    for k,h in enumerate(shapes): X=X+rfft(pulses(n,t[w==k],a[w==k]))*rfft(h[:n],n)
    return irfft(X,n)
def drops(g,n,rate,r0,r1,power=1.6,rise=.1,env=None,heavy=.7,K=40):
    """bubbles in water: a bubble of radius r rings at 3.26/r Hz, and its damping is known too. Some rise to the surface and climb in pitch"""
    R=np.geomspace(r0,r1,K); w=R**-power; w/=w.sum(); t=moments(g,n,rate,env); c=g.choice(K,len(t),p=w); X=0
    for k,r in enumerate(R):
        d=.13/r+.0072*r**-1.5; T=clock(sec(min(7./d,.3))); f=3.26/r; s=rise*d*(k%3==0); y=np.sin(TAU*f*(T+s*T*T/2))*np.exp(-d*T)*np.minimum(T*f*2,1); u=t[c==k]; X=X+rfft(pulses(n,u,np.exp(heavy*g.normal(size=len(u)))*(r/r0)**.75))*rfft(y,n)
    return irfft(X,n)
def creak(g,T,rate,M):
    """two things that stick and let go: a row of small jerks (rate in Hz over the time 0..1) that wakes the tones of the body: (Hz, sharpness, strength)"""
    n=sec(T); u=np.linspace(0,1,n); q=np.cumsum(np.maximum(rate(u)*(1+.12*wander(g,n,9.)),1))/SR; k=np.arange(1,int(q[-1])); t=np.interp(k+.10*g.normal(size=len(k)),q,clock(n)); return grains(g,n,0,[modes([(f*g.uniform(.99,1.01),a,2.2*s/f) for f,s,a in M]) for _ in range(3)],.3,t=t,a=np.sin(np.pi*t/T)**.7*np.exp(.35*g.normal(size=len(t))))
def put(O,y,t,a=1.,loop=False):
    i=sec(t)
    if loop: np.add.at(O,(i+np.arange(len(y)))%len(O),y*a)
    elif i<len(O): O[i:i+len(y)]+=y[:len(O)-i]*a
def bump(t,t0,up,down): u=t-t0; return np.where(u<0,0,np.minimum(u/up,1)*np.exp(-np.maximum(u-up,0)/down))
def bell_curve(t,m,s): return np.exp(-((t-m)/s)**2)
# ---------------------------------------------------------------- rooms and mountains
def room(g,y,d,wet,first=.004,dark=2500.,early=6,size=.02):
    """single reflections of the walls, then a tail whose high tones die first. d: seconds until 60 dB less"""
    n=sec(d*1.1+first); t=clock(n); h=sum(hiss(g,n,a,b)*np.exp(-6.9*np.maximum(t-first,0)/(d*q))*(t>first) for a,b,q in((40,400,1.),(400,2000,.8),(2000,9000,.45))); h/=np.sqrt((h**2).sum())
    for _ in range(early): i=sec(first+g.uniform(0,size)); h[i]+=g.choice((-1,1))*g.uniform(.15,.4)
    return y+filt(y,h,lp(dark,1))*wet
def valley(g,y,walls,tail=0.,tail_s=2.5):
    """echo of the mountains: (seconds, level in dB); a rough wall smears the echo, the air makes it dark"""
    O=y.copy(); n=len(y)
    for s,v in walls: m=sec(.05+.03*s); h=g.normal(size=m)*np.hanning(m); h/=np.sqrt((h**2).sum()); O+=filt(y,np.r_[np.zeros(sec(s)),h][:n],far(s*343*1.6),lp(2600/(1+.4*s),1))*dB(v)
    if tail: T=clock(sec(tail_s*1.2)); h=g.normal(size=len(T))*np.exp(-6.9*T/tail_s)*np.minimum(T/.35,1); O+=filt(y,h/np.sqrt((h**2).sum()),far(900),lp(1300,1))*dB(tail)
    return O
def wide(make,g,n,cut=300.):
    """two ears: the deep tones are the same on both sides, the high ones have nothing to do with each other"""
    a,b=make(g,n),make(g,n); b=filt(b,hp(cut,2)); return np.stack([a+b,a-b],1)/np.sqrt(2)
# ================================================================ railway. Line speed of the file 40 km/h = 11.11 m/s
V40=40/3.6
WHEEL=((412,.5,1.3),(1085,.8,1.1),(1965,1.,.9),(2960,.8,.7),(4030,.55,.5),(5120,.3,.4))                                                 # steel wheel 0.84 m across: tones with 2, 3, 4 .. node lines, ratios as measured on wheels of this size
def rail_roll(g):
    n=sec(10); y=np.zeros(n); t=clock(n)
    for i in range(6):                                                                                                                 # six wheels nearby, each with its own size and its own unevenness round the rim
        p=phase(n,V40/(np.pi*g.uniform(.815,.845))); e=1+sum(.16/k*np.sin(k*p+g.uniform(0,6)) for k in(1,2,3,5)); s=1+.18*np.sin(phase(n,V40/.62)+g.uniform(0,6))        # sleepers every 0.62 m
        y+=mixed((hiss(g,n,55,330,-2)*s,-7),(filt(hiss(g,n,300,1500,-1),bank((520,2.,.6),(830,2.5,1.),(1280,3.,.7),dry=.25)),0),(filt(hiss(g,n,900,6000,-3),bank(*[(f,28,a) for f,a,_ in WHEEL[1:]],dry=.12)),-9))*e
    flat=modes([(74,1.,.09),(230,.6,.05),(610,.5,.035),(1085,.35,.05),(1965,.25,.05)],soft=.0004); k=round(10*V40/(np.pi*.83)); y=ear(y)*swell(g,n,.6,.9)+ear(grains(g,n,0,[flat],t=(np.arange(k)+.3)*10/k,a=1+.25*g.normal(size=k)))*dB(-15)                           # one wheel with a small flat spot
    return y
def joint(g,s=1.): return both(modes([(58,1.5*s,.16),(92,1.2*s,.13),(168,1.,.10),(305,.8,.08),(540,.75,.055),(880,.6,.045),(1290,.45,.05),(2080,.3,.05),(3300,.14,.035)],.2,soft=.00025)*g.uniform(.94,1.06),puff(g,.012,300,4200,-3)*.25)
def one_joint(g,hard=False):
    """one wheel over one joint. hard: points or the end of a bridge, the gap is wider and the other wheel of the axle comes a moment later"""
    n=sec(.9 if hard else .6); y=np.zeros(n); put(y,joint(g,1.25 if hard else 1.),.003)
    if hard: put(y,joint(g,1.1),.003+g.uniform(.030,.042),.8); put(y,modes([(705,1.,.09),(1490,.7,.07),(2370,.45,.05)],soft=.0002),.004,.30)
    return room(g,y,.22 if hard else .16,.10,.004,1800)
def buffer_bang(g):
    """62 tons run into the buffers of a standing carriage: springs, plates, and everything loose in the old wooden body jumps"""
    n=sec(2.2); y=np.zeros(n); C=modes([(38,2.2,.30),(61,1.9,.26),(104,1.5,.24),(187,1.1,.26),(331,.9,.30),(612,.7,.32),(1040,.5,.26),(1790,.32,.18)],soft=.0006); L=[modes([(f,1.,.07),(f*1.83,.6,.05),(f*2.9,.3,.03)]) for f in(420,690,960,1500)]
    put(y,C,.004); put(y,puff(g,.02,120,1800,-4),.004,.35); put(y,C,.105,.45); put(y,C,.23,.18)
    for t in np.cumsum(g.uniform(.018,.07,16))+.03: put(y,L[g.integers(4)],t,g.uniform(.05,.25)*np.exp(-t*2.2))
    y=room(g,y,.8,.14,.008,1200); return np.tanh(y/(np.abs(y).max()*.22))
def rail_joints(g):
    """a joint every 15 m. Two axles 2.2 m apart make the double knock; the next bogie stands 5.9 m ahead in the other coach, the other one of the same coach 13 m behind"""
    k=12; n=sec(k*15/V40); y=np.zeros(n); J=[joint(g) for _ in range(5)]
    for i in range(k):
        a=g.uniform(.65,1.1)                                                                                                            # every joint is worn in its own way
        for off,q in((0,1.),(-5.9,.45),(13.,.34)):
            for ax in(0,2.2): put(y,filt(np.pad(J[g.integers(5)],(0,200)),lp(9000*q,1)),((i*15+off+ax)/V40+.35+g.normal()*.002)%(n/SR),a*q*g.uniform(.82,1.)*(1. if ax else .9),True)
    return ear(y)+ear(hiss(g,n,60,900,-4))*dB(-28)
def sing(g,n,f,on,wob=.0012,h=(1.,.22,.12)):                                                                                             # steel that is rubbed: the tone begins a little high, settles and is never quite still
    p=phase(n,f,f*(wob*wander(g,n,5.)+wob*3*wander(g,n,.8)+wob*8*filt(1-np.clip(on*3,0,1),lp(3.,1)))); return on*sum(a*np.sin((k+1)*p+k) for k,a in enumerate(h))
def gate_level(g,n,hz,share): x=wander(g,n,hz,3.); return np.clip((x-np.quantile(x,1-share))/.55,0,1)**1.4                              # is there only for a part of the time
def rail_squeal(g):
    n=sec(12); y=0
    for f,v,q in((1965,0,.62),(1978,-3,.5),(2960,-7,.45),(1085,-8,.35),(4030,-13,.35),(1093,-11,.3)): y=y+sing(g,n,f,gate_level(g,n,.9,q)*swell(g,n,14.,1.6))*dB(v)
    rub=hiss(g,n,1800,9000,-1)*gate_level(g,n,1.3,.8)*swell(g,n,20,1.5); return mixed((y,0),(rub,-17),(hiss(g,n,200,1500,-3)*swell(g,n,2,1.5),-24))
def loco_hum(g):
    """standing engine under a wire with 16.7 Hz: the iron of the transformer hums at twice that, 33.3 Hz, and its multiples; the blowers add blades and air"""
    n=sec(9); y=sum(a*np.sin(phase(n,100/3*k)+k*k)*(1+.05*wander(g,n,.5)) for k,a in((1,.5),(2,.7),(3,1.),(4,.55),(6,.75),(8,.3),(9,.35),(12,.25),(15,.13),(18,.1),(24,.05)))
    y=filt(y,bank((100,3,1.),(210,4,.8),(395,5,.6),dry=.4)); blow=sum(a*np.sin(phase(n,24.4*9*k,.35*k*wander(g,n,.7))) for k,a in((1,1.),(2,.45),(3,.2)))+sum(np.sin(phase(n,f,.3*wander(g,n,.6))) for f in(24.4,213.))*.3
    return mixed((y,0),(blow,-8),(filt(hiss(g,n,160,2600,-4),bank((330,2,1.),(760,2,.6),dry=.4))*swell(g,n,2.,.5),-3))
def loco_motor(g):
    """at 40 km/h: wheels of 1.07 m turn 3.3 times a second, 93 teeth on the axle give 307 Hz, the slots of the motor 727 Hz; both beat with the 33.3 Hz of the current"""
    n=sec(10); y=0
    for i in range(4):
        w=V40/(np.pi*(1.062+.005*i)); p=phase(n,w,w*.0012*wander(g,n,.8)); m=1+.35*np.sin(phase(n,100/3)+i)+.15*np.sin(5*p+i); u=g.uniform(0,6,8)
        y=y+(sum(a*np.sin(93*k*p+u[k]+.5*np.sin(p+i)) for k,a in((1,1.),(2,.6),(3,.3),(4,.14)))*(1+.12*np.sin(5*p))+.45*np.sin(220*p+u[5])+.2*np.sin(440*p+u[6])+.3*np.sin(110*p+u[7]))*m
    return mixed((filt(y,bank((330,2.5,1.),(640,3,.7),(980,3,.5),dry=.35)),0),(hiss(g,n,60,420,-3)*(1+.3*np.sin(phase(n,100/3))),-8),(hiss(g,n,400,3500,-4)*swell(g,n,3,.6),-7))
def loco_brake_air(g):
    n=sec(8); return mixed((filt(hiss(g,n,900,11000,1.),bank((2600,1.2,1.),(5200,1.5,.9),dry=.5))*swell(g,n,3.,1.)*swell(g,n,35.,.7),0),(filt(hiss(g,n,250,1800),bank((620,6,1.),(1380,8,.7),dry=.1))*swell(g,n,6,1.2),-13))
def brake_squeal(g):
    n=sec(11); ch=1+.55*np.sin(phase(n,46,3*wander(g,n,1.2)))*np.clip(.5+.5*wander(g,n,.8),0,1); y=0                                           # the blocks chatter
    for f,v,q in((815,-7,.5),(1490,-2,.55),(1512,-5,.45),(2360,0,.6),(3440,-6,.5),(4700,-13,.4)): y=y+sing(g,n,f,gate_level(g,n,1.1,q)*swell(g,n,22,2.2),.0025,(1.,.3,.15))*dB(v)
    return mixed((y,0),(filt(hiss(g,n,250,5200,-2),bank((420,2,.8),(1100,2,1.),(2700,2,.7),dry=.3))*ch*swell(g,n,3,1.2),-5))
def coach_inside(g):
    """inside at about 40 km/h: the floor drones, the air hisses softly, a window and a lamp rattle now and then"""
    n=sec(15); w=wide(lambda g,n:mixed((filt(hiss(g,n,32,260,-4),bank((47,3,1.),(82,4,.9),(131,4,.6),dry=.3))*swell(g,n,1.2,.9),-3),(filt(hiss(g,n,200,1300,-5),bank((310,2,1.),(560,3,.6),dry=.3))*swell(g,n,.8,.6),-2),(hiss(g,n,900,6500,-4),-9)),g,n,220.)
    R=[modes([(f,1.,.02),(f*1.63,.6,.015),(f*2.4,.4,.01)]) for f in(620,860,1240,1720)]
    for s,q in((-.6,.35),(.5,.25)):
        e=gate_level(g,n,.45,.16); r=filt(grains(g,n,34,R,.8,env=e+1e-6),lp(4200)); r=r/np.abs(r).max()*np.abs(w).std()*2.6*q; w+=np.stack([r*np.sqrt((1-s)/2),r*np.sqrt((1+s)/2)],1)
    for m,s in((3.1,.3),(9.4,-.4),(13.8,.1)): c=creak(g,.5,lambda u:26+30*u,[(390,8,1.),(720,10,.7),(1180,12,.4)])*.05; [put(w[:,k],c*q,m,np.abs(w).std()*18,True) for k,q in((0,np.sqrt((1-s)/2)),(1,np.sqrt((1+s)/2)))]
    return w
def tunnel_rumble(g):
    """the noise of the own wheels, sent back and forth by the lining: 4.6 m between the walls give 37 Hz and its multiples, the tail is long"""
    n=sec(10); x=hiss(g,n,45,1700,-4)*(1+.2*np.sin(phase(n,V40/.62)))*swell(g,n,1.5,1.2); T=clock(sec(2.6)); h=sum(filt(g.normal(size=len(T)),hp(a),lp(b))*np.exp(-6.9*T/d) for a,b,d in((25,300,2.6),(300,1200,1.7),(1200,5000,.8)))
    y=filt(x,h); return mixed((filt(y,bank((37,5,1.),(56,5,.9),(74,6,.8),(111,6,.6),(186,5,.5),dry=.45)),0),(filt(hiss(g,n,300,2600,-3),h),-9))
# ================================================================ motors
def firing(g,n,turns,cyl,uneven=.07,scatter=.05,late=.004,loop=True):
    """moments and strength of every combustion of a four stroke motor. Cylinders differ a little for ever (uneven), and every time anew (scatter, late)"""
    T=n/SR; off=g.normal(size=cyl)*late; amp=1+uneven*g.normal(size=cyl)
    if loop: c=round(T*turns/120); p=(np.arange(c)[:,None]+np.arange(cyl)/cyl+off+late*.6*g.normal(size=(c,cyl))); t=p*T/c; t=t+np.interp(t%T,clock(n),wander(g,n,.7))*T/c*.05
    else: q=np.cumsum(turns/120)/SR; c=int(q[-1]); p=(np.arange(c)[:,None]+np.arange(cyl)/cyl+off+late*.6*g.normal(size=(c,cyl))); t=np.interp(p,q,clock(n)); t[p>=q[-1]]=-1
    a=amp*(1+scatter*g.normal(size=t.shape)); a[t<0]=0; return np.maximum(t,0),a
def motor(g,n,turns,cyl,exhaust=((2.6,.55),(.7,.35)),soft=230.,muffler=620.,block=((420,6,1.),(860,7,.9),(1450,8,.7),(2300,9,.45)),knock=-9.,gas=-12.,valves=-19.,whine=(),air=-14.,uneven=.07,scatter=.05,late=.004,loop=True,swing=None):
    """every combustion sends a pulse of gas into the exhaust and a blow into the iron. exhaust: (length m, reflection); levels of the parts in dB against the exhaust; whine: (Hz, dB)"""
    t,a=firing(g,n,turns,cyl,uneven,scatter,late,loop); s=1. if swing is None else swing; x=pulses(n,t,a*(1 if swing is None else np.interp(t,clock(n),swing))); lope=filt(x,lp(soft,3)); lope=lope/lope.max()
    y=ear(filt(x,lp(soft,3),*[pipe(L,r) for L,r in exhaust],hp(110,1),lp(muffler,2)))
    y=y+ear(hiss(g,n,260,3200,-2)*np.clip(lope,0,1)**1.3)*dB(gas)
    B=[both(modes([(f,a_,q/f*2.2) for f,q,a_ in block],soft=.00012),puff(g,.004,500,5000,-2)*.5) for _ in range(6)]; y=y+ear(grains(g,n,0,[b*g.uniform(.8,1.2) for b in B],t=t.ravel(),a=a.ravel()*np.exp(.18*g.normal(size=a.size))*(1 if swing is None else np.interp(t.ravel(),clock(n),swing))))*dB(knock)
    c=t.shape[0]*cyl*2; K=[modes([(f*g.uniform(.95,1.05),1.,.012),(f*1.7,.5,.008)]) for f in(2300,2900,3600)]; e=.6+.4*g.random(cyl*2); tv=(np.arange(c)+.37)*(n/SR)/c if loop else np.repeat(t.ravel(),2)+np.tile((.0012,.0041),t.size); y=y+ear(grains(g,n,0,K,t=tv,a=np.resize(e,len(tv))*np.exp(.2*g.normal(size=len(tv)))*(1 if swing is None else np.interp(tv,clock(n),swing))))*dB(valves)
    y=y+ear(filt(hiss(g,n,180,2400,-4),bank((380,2,1.),(900,2,.6),dry=.3))*s*(1+.25*lope))*dB(air)
    for f,v in whine: y=y+ear(np.sin(phase(n,f,f*.0015*wander(g,n,.8)))*(1+.2*wander(g,n,1.5)))*dB(v)
    return y
def car_idle(g): n=sec(10); return motor(g,n,850,4,soft=150,muffler=420,knock=-7,gas=-13,valves=-12,air=-5,uneven=.10,scatter=.13,late=.012,whine=((850/60*1.1*7,-13),(850/60*2.7*6,-22)))*swell(g,n,.9,.5)
def car_engine(g): n=sec(8.16); return motor(g,n,2500,4,soft=260,muffler=760,knock=-6,gas=-9,valves=-15,air=-8,uneven=.09,whine=((2500/60*2.7*6,-26),))*swell(g,n,.8,.4)
def jeep_engine(g): n=sec(9); return motor(g,n,2000,4,exhaust=((3.1,.5),(.9,.3)),soft=240,muffler=700,block=((520,5,.8),(1050,7,1.),(1750,8,1.),(2700,9,.7),(3600,9,.35)),knock=-1,gas=-12,valves=-13,air=-8,uneven=.12,scatter=.07,late=.006,whine=((2000/60*2.3*12,-22),))*swell(g,n,.8,.5)
def bus_engine(g): n=sec(60/7); return motor(g,n,1400,6,exhaust=((4.2,.55),(1.2,.35)),soft=240,muffler=520,block=((310,5,1.),(640,6,1.),(1120,7,.9),(1850,8,.6),(2700,9,.3)),knock=-2,gas=-11,valves=-15,air=-4,uneven=.09,scatter=.05,late=.005,whine=((1400/60*1.6*11,-14),(5200,-27)))*swell(g,n,.7,.5)
def boat_motor(g):
    """outboard motor, three cylinders at 3000 turns: the gas leaves through the hub of the propeller, so the water gurgles in every pulse"""
    n=sec(9.2); y=motor(g,n,3000,3,exhaust=((.6,.5),(.35,.3)),soft=330,muffler=520,block=((480,5,.9),(980,6,1.),(1700,8,.8),(2900,9,.5)),knock=-4,gas=-8,valves=-14,air=-7,uneven=.12,scatter=.10,late=.008,whine=((3000/60/1.85*13*3,-22),))
    b=drops(g,n,900,.0022,.011,1.2)*swell(g,n,6,2.); return mixed((y*swell(g,n,2.2,.7),0),(b*(1+.5*np.sin(phase(n,3000/60/1.85*3))),-9))                              # three blades behind a gear of 1.85
# ================================================================ road
def car_roll(g):
    """tyres on asphalt at 60 km/h: strongest around 800 to 1000 Hz, where blocks of the tread hit and the wedge between tyre and road works as a horn; the air in the tyre rings at 215 Hz"""
    n=sec(10); x=filt(hiss(g,n,60,9000,-3),bank((215,14,.6),(480,2,.6),(900,1.4,1.6),(1500,2,.7),dry=.25)); tr=howl(g,n,16.67/.031,3*wander(g,n,.6),14.); r=1+.07*np.sin(phase(n,16.67/2.0))
    return mixed((x*r*swell(g,n,.9,.8),0),(tr,-13),(hiss(g,n,38,160,-2)*swell(g,n,1.8,1.5),-17))
def tyre_skid(g):
    """rubber that sticks and lets go some hundred times a second"""
    n=sec(7); y=0
    for f,v in((905,0),(842,-3),(1010,-5),(760,-8)):
        p=phase(n,f,f*(.03*wander(g,n,1.6)+.012*wander(g,n,45.))); rough=np.clip(1+.55*wander(g,n,75.),.05,3); s=np.tanh(1.6*np.sin(p)+.5*np.sin(2*p+1)+.5*hiss(g,n,200,3000)); y=y+s*rough*swell(g,n,1.4,2.)*dB(v)
    return mixed((filt(y,bank((880,2.5,1.),(1750,3,.6),(2700,3,.4),dry=.25),hp(350)),0),(hiss(g,n,500,6000,-3)*swell(g,n,9,1.5),-7))
STONES=lambda g,lo,hi,k=10:[clack(f,g.uniform(1.4,3.2)) for f in np.geomspace(lo,hi,k)]
def gravel_roll(g):
    """25 km/h on gravel: stones are pressed aside, some jump against the wheel arch"""
    n=sec(11); e=swell(g,n,3.,2.); arch=[modes([(f,1.,.10),(f*1.52,.7,.08),(f*2.31,.5,.06),(f*3.4,.35,.04)],soft=.0002) for f in(260,340,430,590)]
    return mixed((grains(g,n,1500,STONES(g,2200,7500),.8,e),0),(grains(g,n,260,STONES(g,900,2600),.8,e),-3),(grains(g,n,7,arch,.6,e),-9),(hiss(g,n,300,5000,-2)*e,-6),(hiss(g,n,45,220,-2)*swell(g,n,4,2.),-14))
# ================================================================ water
def boat_wash(g):
    """a motor boat under way, about 25 km/h: spray, foam and the slap of small waves under the floor"""
    n=sec(12); s=np.zeros(n); t=0.; hit=modes([(88,1.,.12),(141,.9,.10),(236,.6,.08),(390,.35,.05)],soft=.001)
    while t<11.7: put(s,hit,t,g.uniform(.3,1.)**1.5,True); t+=g.uniform(.35,.85)
    e=1+1.3*filt(np.abs(s),lp(3.,2)); e/=e.mean(); return mixed((hiss(g,n,350,8000,-3)*e*swell(g,n,5,1.),0),(drops(g,n,2200,.0007,.006,1.8,env=e),-3),(hiss(g,n,90,500,-2)*swell(g,n,3,1.6),-9),(s,-12))
def water_lap(g):
    n=sec(17); y=np.zeros(n); t=clock(n); e=np.zeros(n); b=np.zeros(n); s=.6
    while s<16.2: a=g.uniform(.45,1.); u=(t-s)%17; e+=a*bump(u,0,g.uniform(.18,.35),g.uniform(.22,.4)); b+=a*bump(u,.22,.12,g.uniform(.35,.6)); s+=g.uniform(1.5,2.9)
    y=hiss(g,n,260,1500,-4)*(e+.04); z=hiss(g,n,1200,6000,-3)*(b**1.5+.01)
    return mixed((y,-2),(z,-8),(drops(g,n,60,.0016,.0062,1.0,.14,b+.03,.8),0),(drops(g,n,5,.005,.012,.5,.16,b+.06,.5),-7),(hiss(g,n,120,500,-3)*swell(g,n,.8,2),-16))
def stream(g):
    """a mountain stream between stones. Five places, each with bubbles of its own size and its own unrest"""
    n=sec(11); y=0
    for r0,r1,v,q in((.0006,.002,-3,500),(.0009,.004,0,420),(.0016,.006,0,220),(.0026,.009,1,70),(.0005,.0014,-6,600)): e=swell(g,n,g.uniform(1.5,5.),2.); y=y+ear(drops(g,n,q,r0,r1,1.5,.12,e))*dB(v)*swell(g,n,1.,1.)
    return mixed((y,0),(hiss(g,n,300,3800,-3.5)*swell(g,n,4,1.),-6),(hiss(g,n,70,420,-2)*swell(g,n,6,1.8),-13))
def waterfall(g):
    n=sec(12); return mixed((filt(hiss(g,n,60,7500,-3.5),bank((140,1.5,.7),(420,1.2,.7),dry=.8))*swell(g,n,2.,.35),0),(drops(g,n,5200,.0008,.009,1.5)*swell(g,n,5,.7),-4),(grains(g,n,2600,STONES(g,1500,9000),.7,swell(g,n,7,1.5)),-10),(hiss(g,n,28,120,0)*swell(g,n,3,1.2),-17))
def swim(g):
    """one stroke every 1.6 s: hands dive in, push, water runs off"""
    k=8; T=12.8; n=sec(T); y=np.zeros(n); t=clock(n); e=np.zeros(n); b=np.zeros(n); d=np.zeros(n)
    for i in range(k): s=i*1.6+g.normal()*.05+.2; a=g.uniform(.7,1.05); u=(t-s)%T; e+=a*bump(u,0,.03,.09)+a*.55*bump(u,.32,.25,.22); b+=a*(bump(u,.05,.05,.16)+.5*bump(u,.4,.2,.3)); d+=a*bump(u,.85,.1,.25)
    return mixed((filt(hiss(g,n,180,3500,-4),bank((420,1.5,1.),(900,1.5,.6),dry=.3))*e,0),(drops(g,n,240,.0014,.008,1.1,.12,b),-1),(drops(g,n,22,.0006,.0018,1.,.1,d),-12),(hiss(g,n,150,900,-4)*swell(g,n,1,1.5),-20))
# ================================================================ air and weather
def gusts(g,n,B,hz,own=1.):
    """wind: when it grows, every band grows by its own measure, the high ones most. B: (Hz, level dB, dB for one step of the wind)"""
    u=wander(g,n,hz)+.35*wander(g,n,hz*5); return u,sum(ear(filt(g.normal(size=n),bp(f,1.1),bp(f,.8)))*dB(v+s*u)*swell(g,n,hz*7,own) for f,v,s in B)
def wind_trees(g):
    """spruces: thin needles sing where the wind passes, 0.2 * wind / thickness: 5 m/s on 1 mm = 1000 Hz, so many needles make a soft roar"""
    n=sec(18); u,y=gusts(g,n,((260,-9,2.),(620,-3,3.),(1080,0,3.6),(1850,-3,4.4),(3300,-9,5.2)),.13); tw=[clack(f,3.) for f in(900,1500,2300)]; return ear(y)+ear(grains(g,n,3,tw,.8,dB(6*u)))*dB(-26)+ear(hiss(g,n,2500,9000,-2)*dB(5.5*u)*swell(g,n,6,1.5))*dB(-13)
def wind_open(g):
    n=sec(15); u,y=gusts(g,n,((95,-14,2.2),(190,-6,2.6),(360,0,3.2),(680,-4,4.),(1300,-12,4.8)),.15); return ear(y)+ear(hiss(g,n,2200,8000,-2)*dB(5*u))*dB(-17)
def wind_head(g):
    """the head stands in the wind: whirls at the ears, deep and restless, different on both sides"""
    n=sec(14); u=wander(g,n,.18); L=[]
    for k in(0,1):
        fl=.75*u+.65*wander(g,n,1.3)+.35*wander(g,n,6.); L.append(sum(ear(filt(g.normal(size=n),bp(f,1.),bp(f,.8)))*dB(v+s*fl) for f,v,s in((70,-17,5.),(150,-4,4.6),(310,0,4.2),(640,-5,4.8),(1250,-11,5.6),(2600,-19,6.)))+ear(howl(g,n,540+60*k,45*fl,30.)*dB(4*fl))*dB(-13))
    return np.stack(L,1)
def storm_wind(g):
    """storm around rocks and houses: roar, and gaps and edges that howl higher when it blows harder"""
    n=sec(15); u=wander(g,n,.16)+.3*wander(g,n,.8); L=[]; H=[(312,1.),(455,.8),(690,.5)]
    for k in(0,1):
        w=u+.3*wander(g,n,1.6); y=sum(ear(filt(g.normal(size=n),bp(f,1.),bp(f,.8)))*dB(v+s*w) for f,v,s in((75,-17,3.),(160,-6,3.2),(340,0,3.6),(720,-1,4.4),(1500,-6,5.),(3200,-13,5.6))); L.append(ear(y))
    y=np.stack(L,1)
    for i,(f,a) in enumerate(H): h=ear(howl(g,n,f,f*(.10*u+.02*wander(g,n,2.)),7.)*dB(5*u)*gate_level(g,n,.3,.75))*dB(-7)*a; s=(.35,-.5,.1)[i]; y+=np.stack([h*np.sqrt((1-s)/2),h*np.sqrt((1+s)/2)],1)*1.41
    return y
def rain(g):
    """steady rain in the open: thousands of far drops melt into a hiss, near ones are single, puddles answer with small bubbles, leaves dull"""
    n=sec(12); f=lambda g,n:mixed((hiss(g,n,900,11000,-1.5)*swell(g,n,.8,.4),0),(grains(g,n,420,STONES(g,1800,9500),.9),-4),(drops(g,n,45,.0004,.0016,.6,.05),-9),(grains(g,n,26,[clack(q,2.5) for q in(420,650,900,1300,1700)],.7),-9),(hiss(g,n,180,900,-2),-15)); c=.45*f(g,n); return np.stack([f(g,n)+c,f(g,n)+c],1)
def rain_roof(g):
    """under a thin roof of sheet metal: every drop is a blow on a plate"""
    n=sec(12); P=[modes([(f*q,a,d) for q,a,d in((1.,1.,.045),(1.58,.8,.035),(2.24,.7,.03),(3.4,.45,.02),(5.1,.3,.012))]) for f in(310,385,460,540,660,790)]
    f=lambda g,n:mixed((grains(g,n,520,P,.75),0),(filt(hiss(g,n,300,6000,-2),bank((420,2,1.),(980,2,.8),(2100,2,.6),dry=.3))*swell(g,n,.9,.5),-3),(grains(g,n,150,STONES(g,1500,5000),.9),-9),(drops(g,n,14,.0009,.003,.6),-17)); c=.6*f(g,n); return np.stack([f(g,n)+c,f(g,n)+c],1)
# ================================================================ animals
def whistle(f,d,a=1.,edge=.25,h=.06,am=0.,amf=0.):
    """one note of a bird. f: list of frequencies that it runs through"""
    n=sec(d); u=np.linspace(0,1,n); q=np.interp(u,np.linspace(0,1,len(f)),f); m=max(int(n*.12),2); q=np.convolve(np.pad(q,m,mode='edge'),np.ones(2*m+1)/(2*m+1),'valid'); p=TAU*np.cumsum(q)/SR; e=np.clip(np.minimum(u,1-u)/edge,0,1); e=e*e*(3-2*e); return a*e*(np.sin(p)+h*np.sin(2*p))*(1-am*(.5+.5*np.sin(TAU*amf*u*d)))
def row(N):
    """notes one after the other: (pause before, note)"""
    n=sum(sec(max(p,0))+len(y) for p,y in N); O=np.zeros(n+10); i=0
    for p,y in N: i+=sec(max(p,0)); O[i:i+len(y)]+=y; i+=len(y)
    return O
def chaffinch(g):
    k=g.uniform(.96,1.04); N=[(g.uniform(.045,.055),whistle([5200*k,3900*k-60*i,3500*k],.075,.55+.05*i)) for i in range(5)]+[(.04,whistle([4300*k,3100*k-40*i,2700*k],.07,.8)) for i in range(5)]+[(.03,whistle([3300*k,2500*k],.05,.9)) for _ in range(3)]
    return row(N+[(.02,whistle([2700*k,4600*k,5100*k],.09,1.)),(.01,whistle([4900*k,3000*k,2300*k],.17,1.))])
def great_tit(g): k=g.uniform(.95,1.05); m=int(g.integers(4,8)); return row([x for _ in range(m) for x in((.05,whistle([5100*k,4850*k,4800*k],.085,.8,.2)),(.035,whistle([3650*k,3600*k],.13,1.,.2)))])
def chiffchaff(g): k=g.uniform(.97,1.03); return row([(.155*g.uniform(.93,1.07),whistle([6300*k,f*k,f*k*.98],.11,g.uniform(.8,1.),.12)) for f in g.choice((3450,3950,4300),int(g.integers(8,14)))])
def blackbird(g):
    N=[]; f=g.uniform(1900,2300)
    for _ in range(int(g.integers(4,7))): q=float(np.clip(f*g.choice((.84,.94,1.06,1.19,1.26)),1550,2900)); N.append((g.uniform(.02,.09),whistle([f,q*1.02,q,q*g.uniform(.93,1.05)],g.uniform(.12,.34),g.uniform(.7,1.),.15,.1))); f=q
    return row(N+[(.03,whistle(list(g.uniform(3800,7200,5)),g.uniform(.05,.1),.22,h=.02)) for _ in range(int(g.integers(3,7)))])
def redstart(g):
    k=g.uniform(.95,1.05); m=sec(.7); crush=hiss(g,m,3000,7500)*np.clip(1+1.2*np.sin(TAU*31*clock(m)),0,3)*np.hanning(m)*.16
    return row([(.045,whistle([3300*k,4400*k,3700*k],.055,.6)) for _ in range(7)]+[(.5,crush)]+[(.05,whistle([4700*k,3600*k],.09,.8)) for _ in range(4)])
def robin(g): return row([(g.uniform(.0,.08),whistle(list(g.uniform(2700,6800,int(g.integers(2,5)))),d,g.uniform(.4,1.),.2,.03)) for d in g.choice((.045,.06,.09,.16,.26),int(g.integers(9,15)))])
def thrush(g):
    N=[]
    for _ in range(int(g.integers(2,4))): M=[(g.uniform(.02,.06),list(g.uniform(2000,4600,int(g.integers(2,4)))),g.uniform(.07,.18)) for _ in range(int(g.integers(2,4)))]; N+=[(p+(.1 if i==0 else 0),whistle(f,d,.9,.2,.08)) for _ in range(3) for i,(p,f,d) in enumerate(M)]
    return row(N)
def cuckoo(g): return row([x for _ in range(int(g.integers(4,7))) for x in((.72,whistle([640,672,665],.13,1.,.3,.12)),(.14,whistle([540,532,520],.24,.9,.3,.12)))])
def crow(g):
    O=[]
    for _ in range(int(g.integers(2,4))): n=sec(g.uniform(.26,.36)); u=np.linspace(0,1,n); p=TAU*np.cumsum(520+90*np.sin(np.pi*u)+18*wander(g,n,60))/SR; y=sum(np.sin(k*p+k*k)*np.exp(-((k*540-1500)/900)**2) for k in range(1,9)); O.append((g.uniform(.25,.4),filt((y+.7*hiss(g,n,900,3000))*np.sin(np.pi*u)**.6,bank((1300,3,1.),(1900,4,.8),dry=.2))*.5))
    return row(O)
def choir(g,T,B,back):
    """birds at their places: (kind, metres, seconds between the songs, level dB). The wood behind them answers a little"""
    n=sec(T); O=np.zeros(n)
    for f,d,every,v in B:
        y=np.zeros(n); k=max(round(T/every),1); s=g.uniform(0,every); [put(y,x/np.abs(x).max(),(s+(i+g.uniform(-.22,.22))*T/k)%T,g.uniform(.6,1.),True) for i in range(k) for x in[f(g)]]
        O+=room(g,filt(y,far(d)),1.1,.10+d/260.,.012+d/6000.,3500.,5,.05)*dB(v)
    return O/np.abs(O).max()+ear(hiss(g,n,300,3000,-5)*swell(g,n,.3,2))*dB(back)*.25
def birds_day(g): return choir(g,24,((chaffinch,18,9.,0),(chaffinch,60,11.,-9),(great_tit,30,9.,-4),(chiffchaff,45,13.5,-7),(redstart,35,13.5,-6),(blackbird,70,13.5,-9),(cuckoo,320,27.,-21),(crow,220,27.,-14),(robin,40,13.5,-10)),-30)
def birds_evening(g): return choir(g,24,((blackbird,20,6.7,0),(blackbird,75,9.,-10),(robin,28,9.,-5),(thrush,55,13.5,-5),(blackbird,130,13.5,-15),(cuckoo,420,27.,-22)),-31)
def cowbells(g):
    """a herd at some distance. Two kinds: bells cast of bronze (clear) and forged of sheet steel (clack and short). Each cow grazes in her own rhythm: some strokes, then a pause"""
    T=23; n=sec(T); O=np.zeros(n)
    for i in range(9):
        cast=i%3!=1; f=g.uniform(620,1450) if cast else g.uniform(340,620); R=((1.,1.,1.1),(1.19,.35,.8),(1.51,.3,.6),(2.,.8,.55),(2.52,.4,.4),(3.01,.35,.3),(4.17,.3,.2),(5.43,.15,.12)) if cast else ((1.,1.,.32),(1.47,.8,.28),(2.09,.7,.22),(2.56,.6,.2),(3.39,.45,.14),(4.4,.3,.1))
        B=[modes([(f*r*g.uniform(.998,1.002),a*g.uniform(.6,1.4),q*(700/f)**.4) for r,a,q in R],soft=.00015) for _ in range(4)]; y=np.zeros(n); t0=g.uniform(0,T); t=0.
        while t<T-1.:
            for _ in range(int(g.integers(3,12))): put(y,B[g.integers(4)],(t0+t)%T,g.uniform(.25,1.)**1.5,True); t+=g.choice((.17,.33,.38,.45,.62))*g.uniform(.85,1.15)
            t+=g.exponential(2.2)+.5
        d=g.uniform(25,140); O+=room(g,filt(y/np.abs(y).max(),far(d)),1.3,.12+d/500.,.02,2500.,5,.08)*(30/d)**.8
    return O
def crickets(g):
    """field crickets: 4.6 kHz, groups of four strokes of the wing, 28 ms apart, about three groups a second; behind them a meadow full of them and some grasshoppers"""
    T=12; n=sec(T); O=np.zeros(n)
    for f,rate,a in((4620,2.86,1.),(4470,2.57,.55),(4790,3.21,.4),(4380,2.71,.3),(4900,2.93,.22)):
        k=round(rate*T); s=g.uniform(0,1); y=np.zeros(n); W=[whistle([f*1.015,f,f*.985],d,1.,.35,.05) for d in(.011,.015,.017,.018)]
        for i in range(k):
            t=(i+s+g.normal()*.05)*T/k; b=g.uniform(.8,1.)
            for j in range(4): put(y,W[j],(t+j*.028)%T,b*(.45,.75,.95,1.)[j],True)
        O+=y*a
    e=np.clip(1+.6*wander(g,n,18),0,3); y=ear(room(g,O,.5,.12,.01,6000))+ear(howl(g,n,4600,90*wander(g,n,3.),130.)*e)*dB(-13); t=clock(n)
    gr=sum(bump((t-s)%T,0,d,.35)*(((t*r)%1)<.55) for s,r,d in((.7,21,.8),(4.9,19,.35),(7.1,22,1.1))); return y+ear(hiss(g,n,6000,15000)*(gr+1e-4))*dB(-17)+ear(hiss(g,n,300,2500,-4))*dB(-27)
# ================================================================ things that go on
def gong(f,d): return modes([(f,1.,d),(f*1.004,.5,d*.9),(f*2.71,.6,d*.45),(f*4.95,.35,d*.25),(f*7.6,.15,d*.12)],soft=.00006)
def phone_ring(g):
    """an old telephone: current of 25 Hz throws the clapper between two brass gongs, 1 s ring and 4 s silence as in Switzerland"""
    n=sec(10); y=np.zeros(n)
    for s in(.15,5.15): t=s+np.arange(50)*.02+g.normal(size=50)*.0006; a=(1-np.exp(-np.arange(50)/2.))*g.uniform(.85,1.1,50); y+=grains(g,n,0,[gong(1180,.85)],t=t[::2],a=a[::2])+grains(g,n,0,[gong(1475,.8)],t=t[1::2],a=a[1::2])+grains(g,n,0,[modes([(560,1.,.02),(3100,.6,.008)])],t=t,a=a*.35)
    return room(g,filt(y,bank((640,3,.5),(1400,1.2,.6),dry=.6)),.45,.12,.003,4000)
def concrete_pump(g):
    """truck with a pump: diesel at 1400 turns, two pistons change every 2.5 s, a swinging pipe clanks in between, the grid shakes, wet gravel slides"""
    T=12.5; n=sec(T); t=clock(n); u=(t%2.5); w=np.clip(u/.35,0,1)*np.clip((2.32-u)/.12,0,1); m=motor(g,n,1400,6,exhaust=((3.4,.5),(1.,.3)),soft=180,muffler=620,block=((330,5,1.),(690,6,1.),(1180,7,.9),(1900,8,.6)),knock=-3,gas=-10,valves=-16,air=-4,uneven=.1,whine=((1400/60*9,-10),))*(1+.18*w)
    hy=sum(a*np.sin(phase(n,210*k,(6*w+1.5*wander(g,n,2))*k)) for k,a in((1,1.),(2,.7),(3,.4),(5,.2)))*(.35+w); cl=np.zeros(n); C=modes([(64,1.3,.22),(118,1.,.2),(205,.9,.2),(372,.7,.25),(655,.6,.22),(1090,.4,.18),(1720,.25,.12)],soft=.0006)
    for i in range(5): put(cl,C,i*2.5+2.36+g.normal()*.02,g.uniform(.8,1.),True); put(cl,C,i*2.5+2.47+g.normal()*.01,g.uniform(.35,.5),True)
    return mixed((m,0),(hy,-10),(cl,-8),(grains(g,n,900,STONES(g,700,3500),.7,.15+w),-10),(drops(g,n,60,.004,.012,.8,.1,.1+w),-14))
def telegraph_hum(g):
    """wires of 3 mm in a wind of 3 to 5 m/s sing at 0.2 * wind / thickness = 200 to 330 Hz, the wooden post makes it loud"""
    n=sec(13); u=wander(g,n,.12); y=0
    for i,(f,v) in enumerate(((262,0),(228,-3),(301,-4),(341,-9))):
        e=dB(3.5*wander(g,n,.3)+2.*u); dev=f*(.030*u+.006*wander(g,n,.4)); s=int(g.integers(1<<30)); y=y+sum(howl(np.random.default_rng(s),n,f*k,dev*k,.5*k)*a for k,a in((1,1.),(2,.45),(3,.22),(4,.1)))*e*dB(v)
    return mixed((filt(y,bank((150,3,.6),(270,3,1.),(520,3,.6),(890,4,.3),dry=.2)),0),(hiss(g,n,150,1500,-4)*dB(3*u),-15))
# ================================================================ once: railway
def horn(g,n,d,F,top,edge=.05):
    """air presses a membrane open and shut: short pulses, so many multiples; the tone climbs a little at the start"""
    t=clock(n); e=np.clip(t/edge,0,1)**.7*np.exp(-np.maximum(t-d,0)/.045); y=0
    for f,a in F: p=TAU*np.cumsum(f*(1-.035*np.exp(-t/.05)-.02*np.clip((t-d)/.1,0,1)))/SR; y=y+a*sum(np.sin(k*p+.6*k*k)/k**.55/(1+(k*f/top)**4)**.5 for k in range(1,28))
    return (ear(y)+ear(hiss(g,n,900,7000,-2))*dB(-24))*e
def loco_horn(g):
    """the two horns of European engines, 370 and 660 Hz, together for 1.1 s; then the valley answers from both sides"""
    n=sec(6.); return valley(g,horn(g,n,1.1,((370,1.),(660,.75)),2300.),((1.35,-19),(2.1,-23),(3.3,-29)),-24,3.)
def air_release(g):
    n=sec(1.7); t=clock(n); e=np.minimum(t/.012,1)*(np.exp(-t/.20)+.10*np.exp(-t/.5)); y=mixed((filt(hiss(g,n,500,12000,.5),bank((1900,1.1,1.),(4300,1.4,.9),dry=.4)),0),(hiss(g,n,120,900,-2),-9))*e; put(y,modes([(180,1.,.05),(640,.7,.04),(1500,.4,.03)],soft=.0003),0,1.5); put(y,modes([(410,1.,.04),(1350,.6,.03),(2700,.4,.02)]),1.02,.35); return y
def coupling(g):
    """two heavy pieces of steel meet, bounce once, a link swings and rattles"""
    n=sec(1.7); y=np.zeros(n); C=modes([(72,1.6,.22),(141,1.3,.25),(263,1.1,.32),(437,1.,.42),(702,.9,.45),(1130,.8,.40),(1710,.6,.33),(2540,.45,.25),(3650,.3,.18)],soft=.00016); L=[modes([(f,1.,.16),(f*1.71,.7,.12),(f*2.63,.4,.08)]) for f in(1240,1530,1890)]
    put(y,C,.004); put(y,puff(g,.006,300,6000,-2),.004,1.2); put(y,C,.118,.42); put(y,C,.196,.16)
    for t in np.cumsum(g.uniform(.045,.11,8))+.17: put(y,L[g.integers(3)],t,g.uniform(.05,.22)*np.exp(-t*1.2))
    return room(g,y,.5,.10,.006,2600)
def coach_room(g,y,wet=.13): return room(g,y,.32,wet,.004,3500,8,.018)
def door_chime(g):
    """two struck tones from a small loudspeaker in the ceiling"""
    n=sec(2.2); y=np.zeros(n)
    for t,f in((.01,784),(.46,622)): put(y,modes([(f,1.,1.5),(f*2,.28,.9),(f*3.01,.14,.5),(f*5.4,.07,.16)],1.7,soft=.0004),t)
    return coach_room(g,filt(y,hp(320),lp(5200),bank((900,1.2,.6),(2400,2,.3),dry=.7)))
def door_slide(g):
    n=sec(2.1); t=clock(n); v=np.clip(t-.18,0,None)*np.clip(1.52-t,0,None); v=np.where(t<1.52,v/.45,0)
    y=mixed((hiss(g,n,1200,9000)*bump(t,.02,.02,.10),-7),(filt(hiss(g,n,90,1800,-3),bank((165,3,1.),(410,3,.8),(980,3,.5),dry=.3))*v*(1+.25*np.sin(TAU*17*t)),-3),(grains(g,n,55,[modes([(f,1.,.03),(f*1.8,.6,.02)]) for f in(520,810,1300)],.6,v+1e-6)*v,-10)); y*=.42/np.abs(y).max()
    put(y,modes([(82,1.4,.10),(155,1.,.09),(290,.6,.06),(720,.3,.04)],soft=.0012),1.5,.9); put(y,modes([(1150,1.,.03),(2300,.7,.02),(3500,.4,.015)]),1.56,.35); return coach_room(g,y)
def switch_click(g):
    n=sec(.16); y=np.zeros(n); K=lambda f:modes([(f,1.,.012),(f*1.62,.8,.009),(f*2.7,.5,.006),(f*.31,.5,.018)]); put(y,K(2350),.002,.35); put(y,K(2050),.011); put(y,modes([(330,1.,.03),(610,.5,.02)],soft=.0005),.011,.45); return y
def lever_click(g):
    """the driver's lever falls into the next notch: a spring presses a roll over a tooth"""
    n=sec(.28); y=np.zeros(n); put(y,modes([(940,1.,.03),(1720,.8,.03),(2900,.5,.02),(4400,.3,.012)]),.002,.4); put(y,modes([(210,1.2,.06),(430,1.,.05),(860,.9,.045),(1580,.7,.035),(2700,.4,.02)],soft=.0001),.021); put(y,modes([(1310,1.,.05),(2480,.5,.03)]),.048,.18); return coach_room(g,y,.06)
# ---------------------------------------------------------------- once: road
def car_door(g):
    n=sec(.75); y=np.zeros(n); put(y,modes([(57,1.7,.17),(96,1.5,.13),(142,1.1,.10),(215,.8,.08),(335,.5,.07),(520,.25,.05),(760,.14,.04)],soft=.0011),.012); put(y,filt(puff(g,.022,120,1600,-3),lp(900)),.012,.35)
    for t,a in((.004,.22),(.026,.30),(.041,.14)): put(y,modes([(1480,1.,.02),(2600,.8,.016),(4100,.5,.010)]),t,a)
    return y
def start_up(g,n,crank,cyl,back,high,idle,gear,**k):
    """the starter turns the motor (slow whenever a cylinder presses its air together), it catches, runs up and falls back to idling"""
    t=clock(n); s=np.clip(t-crank,0,None); turns=np.where(t<crank,250.,idle+(high-idle)*(1-np.exp(-s/.10))*np.exp(-np.maximum(s-.22,0)/back)); w=1-.22*np.cos(TAU*np.cumsum(turns*(t<crank))/60*cyl/2/SR); on=np.clip(t/.02,0,1)*np.clip((crank+.05-t)/.05,0,1)
    p=TAU*np.cumsum(250/60*gear*w)/SR; st=filt(sum(np.sin(j*p+j*j)/j**.8 for j in range(1,7))+.8*hiss(g,n,300,5000,-1),bank((610,3,1.),(1250,3,.9),(2300,3,.6),dry=.3))*w*on; m=motor(g,n,np.maximum(turns,250.),cyl,loop=False,swing=np.clip(s/.06,0,1)*(.45+.9*np.clip((turns-idle)/(high-idle),0,1))+.03,**k)
    y=ear(st)*dB(-3)+ear(m)+ear(hiss(g,n,60,700,-3)*w*on)*dB(-9); K=modes([(420,1.,.05),(980,.9,.04),(2100,.7,.03)]); put(y,K,.0,np.abs(y).max()*.6); put(y,K,crank+.04,np.abs(y).max()*.25); return y
def car_start(g): return start_up(g,sec(3.),.72,4,.35,1750.,900.,130,soft=190,muffler=560,knock=-7,gas=-11,valves=-13,air=-6,uneven=.10,scatter=.10,late=.010)
def motor_starts(g): return start_up(g,sec(3.2),.85,3,.5,2600.,900.,96,exhaust=((.6,.5),(.35,.3)),soft=300,muffler=520,knock=-4,gas=-8,valves=-14,air=-8,uneven=.13,scatter=.14,late=.012)
def car_horn(g): n=sec(.95); return room(g,filt(horn(g,n,.55,((415,1.),(498,.9)),3600.,.018),bank((2700,2.5,1.1),(1100,1.5,.5),dry=.45),hp(300)),.5,.06,.012,3000)
# ---------------------------------------------------------------- once: water
def splash_of(g,n,t0,size,slow_=1.):
    t=clock(n); e=bump(t,t0,.012,.10*slow_)+.45*bump(t,t0+.09*slow_,.10*slow_,.20*slow_); b=bump(t,t0+.05*slow_,.08*slow_,.24*slow_); d=bump(t,t0+.35*slow_,.15,.28*slow_)
    return mixed((filt(hiss(g,n,140/size**.3,6500,-3.5),bank((420/size**.5,1.2,1.),(1500,1.2,.6),dry=.4))*e,0),(drops(g,n,520,.0012*size**.5,.0065*size**.5,1.2,.12,b),-1),(drops(g,n,160,.0005,.0022,1.,.05,d),-8))
def splash(g): n=sec(1.6); y=splash_of(g,n,.004,1.); put(y,modes([(95,1.,.10),(190,.6,.07)],soft=.002),.004,np.abs(y).max()*.8); return y
def boat_slam(g):
    """the floor of the boat falls on the water: a hollow drum, then spray"""
    n=sec(1.7); y=splash_of(g,n,.012,2.); y/=np.abs(y).max(); B=modes([(47,1.7,.24),(78,1.6,.22),(121,1.3,.19),(186,1.,.16),(290,.7,.12),(455,.45,.09),(720,.25,.06)],soft=.0012); y*=.30; put(y,B/np.abs(B).max(),.004,2.); put(y,B/np.abs(B).max(),.115,.5); return np.tanh(1.3*y)
# ---------------------------------------------------------------- once: sky and bells
def thunder(g,D,T,strokes,echo):
    """the channel of the lightning is a crooked line of some kilometres; every piece of it sends a short N wave, and the ear gets them one after the other, the far ones later, weaker and darker"""
    n=sec(T); P=[np.array([D*.55,D*.83,0.])]; h=np.array([0.,0.,1.])
    while P[-1][2]<4200 and len(P)<2600: h=h*.86+g.normal(size=3)*.36+np.array([0,0,.10]); h/=np.linalg.norm(h); P.append(P[-1]+h*4.*np.array([1.,1.,.8]))
    P=np.array(P); r=np.sqrt((P**2).sum(1)); v=np.diff(P,axis=0,append=P[-1:]); c=np.abs((v*P).sum(1))/(np.linalg.norm(v,axis=1)*r+1e-9); a=np.exp(.45*np.repeat(g.normal(size=len(P)//12+1),12)[:len(P)])*(1.15-c)**1.5/r                                                 # a piece seen from its side is louder
    t0=r.min()/C; t=[]; q=[]; w=0.
    for s in range(strokes): t.append(r/C-t0+.02+w); q.append(a*(1. if s==0 else g.uniform(.3,.7))); w+=g.uniform(.045,.11)
    t,q,R=np.concatenate(t),np.concatenate(q),np.tile(r,strokes); k=t<T-.1; t,q,R=t[k],q[k],R[k]; y=0; B=np.geomspace(R.min(),R.max()*1.001,10)
    for lo,hi in zip(B,B[1:]):
        m=(R>=lo)&(R<hi); d=.0045+.0028*(lo/1000)**.5; u=np.linspace(-1,1,max(sec(d*2),8)); N=-u*np.minimum((1-np.abs(u))*sec(d)/3,1)
        if m.any(): y=y+filt(pulses(n,t[m],q[m]),N,far(lo*2.2),lp(9000/(1+lo/500.),1))
    y=valley(g,y/np.abs(y).max(),((.55,-11),(1.2,-14),(2.0,-17)),echo,4.5); y/=np.abs(y).max(); return np.tanh(5.*y)                # so near the limit the ear itself presses the loudest moments together
def thunder_1(g): return thunder(g,280.,8.,3,-10)
def thunder_2(g): return thunder(g,1700.,9.,3,-6)
def thunder_3(g): return thunder(g,4800.,10.,2,-3)
BELL=((.5,.55,1.),(1.,.62,.42),(1.183,.75,.50),(1.506,.22,.22),(2.,1.,.24),(2.514,.38,.12),(2.662,.32,.11),(3.011,.55,.12),(4.166,.42,.07),(5.433,.28,.045),(6.796,.18,.03),(8.215,.10,.02))                       # tones of a church bell against its strike note: hum, prime, minor third, fifth, octave and above, as measured on a real one; the last number is how long they last
def bell(g,n,f,d,soft):
    y=np.zeros(n)
    for r,a,q in BELL: w=g.uniform(.0004,.0014); m=modes([(f*r*(1-w),a,d*q),(f*r*(1+w),a*g.uniform(.25,.6),d*q*.95)],n/SR,soft=soft); y[:len(m)]+=m[:n]                                                                                    # a bell is never quite round: every tone is a pair that beats
    return y+np.pad(puff(g,.004,900,8000,-1),(0,n))[:n]*.25
def church_bell(g): n=sec(9.); return valley(g,bell(g,n,220.,24.,.00022),((.42,-17),(.95,-21)),-22,2.5)
def bell_hour(g): n=sec(6.); return valley(g,bell(g,n,330.,15.,.00014),((.42,-17),(.95,-21)),-22,2.5)
# ---------------------------------------------------------------- once: feet. Heel, rolling over the sole, toes
def thump(f,d,s=.0025): return modes([(f,1.,d),(f*1.8,.55,d*.75),(f*2.9,.25,d*.5)],soft=s)
def step(g,kind):
    n=sec(.62); t=clock(n); h=.008; o=h+g.uniform(.105,.145); q=g.uniform(.45,.8); y=np.zeros(n); up=lambda a:a/np.abs(a).max()
    roll=lambda a,b,c:bump(t,h,.006,a)+b*bell_curve(t,(h+o)/2+.01,.035)+q*bump(t,o,.012,c)
    def knock(M,hs=1.,s=.0002,to=.55): M=[(f,a*np.exp(.4*g.normal()),d) for f,a,d in M]; put(y,up(modes(M,soft=s)),h,hs); put(y,up(modes([(f*g.uniform(.9,1.12),a,d) for f,a,d in M],soft=s*2.2)),o,q*to)
    v=lambda f:f*g.uniform(.9,1.11)
    if kind=='gravel': e=roll(.028,.30,.045); y+=up(mixed((grains(g,n,330,STONES(g,1500,6500),.75,e),0),(grains(g,n,80,STONES(g,700,1700),.6,e),-3),(hiss(g,n,700,7000,-2)*e,-6))); put(y,thump(v(105),.06),h,.45)
    elif kind=='grass': e=roll(.030,.55,.06); y+=up(mixed((hiss(g,n,900,7500,-3)*e*swell(g,n,40,2.5),0),(grains(g,n,130,STONES(g,2200,6000,6),.7,e),-9))); put(y,thump(v(82),.07,.004),h,1.1); put(y,thump(v(95),.05,.004),o,.4*q)
    elif kind=='stone': knock([(v(410),.8,.030),(v(930),1.,.022),(v(1750),.8,.016),(v(3100),.45,.010)],1.); y+=up(hiss(g,n,1200,8000,-2)*roll(.010,.10,.025))*.22; put(y,thump(v(120),.05),h,.5)
    elif kind=='asphalt': knock([(v(290),1.,.028),(v(640),.8,.020),(v(1300),.5,.013),(v(2400),.25,.008)],1.,.0003); y+=up(hiss(g,n,900,6000,-3)*roll(.012,.20,.03))*.34; y+=up(grains(g,n,45,STONES(g,2500,7000,6),.8,roll(.02,.3,.03)))*.16; put(y,thump(v(110),.05),h,.6)
    elif kind=='wood': knock([(v(118),1.2,.13),(v(205),1.,.11),(v(330),.8,.09),(v(520),.6,.07),(v(840),.4,.045),(v(1500),.25,.02)],1.,.0004,.7); y+=up(hiss(g,n,800,5000,-3)*roll(.010,.12,.025))*.12; put(y,creak(g,.22,lambda u:60+50*u,[(480,9,1.),(910,11,.6)]),h+.05,g.choice((0.,0.,.05)))
    elif kind=='metal': knock([(v(182),1.,.22),(v(334),.9,.26),(v(571),.8,.24),(v(905),.7,.20),(v(1390),.5,.16),(v(2140),.35,.12),(v(3300),.2,.08)],1.,.00025,.6); y+=up(hiss(g,n,1500,8000,-2)*roll(.008,.08,.02))*.12
    elif kind=='snow': e=roll(.035,.75,.075); y+=up(mixed((grains(g,n,1500,STONES(g,900,4200),.55,e*(1+.6*np.sin(TAU*np.cumsum(150+90*t)/SR))),0),(hiss(g,n,500,3500,-3)*e,-5),(howl(g,n,v(1150),60*wander(g,n,12.),40.)*bell_curve(t,o,.05),-13))); put(y,thump(v(70),.08,.005),h,.8)
    elif kind=='mud': e=roll(.03,.35,.04); y+=up(mixed((hiss(g,n,140,1700,-4)*e,0),(drops(g,n,70,.0028,.009,.7,.18,e+.8*bump(t,o+.10,.05,.06)),0),(howl(g,n,430,190*np.sin(np.pi*np.clip((t-o-.06)/.14,0,1)),60.)*bump(t,o+.08,.05,.03),-9))); put(y,thump(v(75),.08,.004),h,.9)
    elif kind=='forest':
        e=roll(.035,.5,.06); y+=up(mixed((grains(g,n,260,STONES(g,1800,5500),.8,e),0),(hiss(g,n,600,5000,-3)*e,-1))); put(y,thump(v(68),.09,.005),h,1.1)
        for _ in range(int(g.integers(0,3))): put(y,up(modes([(v(1900),1.,.012),(v(3300),.8,.009),(v(780),.6,.02)])),g.uniform(h+.01,o+.05),g.uniform(.3,.75))
    elif kind=='water': y+=up(splash_of(g,n,h,.8,.55)); y+=up(splash_of(g,n,o,.5,.45))*q*.7; put(y,thump(v(85),.07,.003),h,.5)
    return y
def land(g):
    """a jump ends: both feet, then the knees and the clothes"""
    n=sec(.7); t=clock(n); y=np.zeros(n)
    for s,a in((.006,1.),(.006+g.uniform(.012,.035),.8)): put(y,thump(g.uniform(56,72),.13,.003),s,a*1.5); put(y,modes([(g.uniform(240,320),1.,.05),(g.uniform(560,700),.6,.03),(1500,.3,.012)],soft=.0004),s,a*.45)
    c=mixed((hiss(g,n,500,5000,-3)*(bump(t,.006,.006,.03)+.35*bump(t,.10,.05,.07)),0),(grains(g,n,120,STONES(g,1500,5000,6),.7,bump(t,.006,.006,.05)),-6)); return y+c/np.abs(c).max()*.28
# ---------------------------------------------------------------- once: hands and menu
def paper(g):
    """a sheet is unfolded: hundreds of tiny folds jump over, each a click, in three moves of the hands"""
    n=sec(1.05); t=clock(n); e=bell_curve(t,.13,.07)+.8*bell_curve(t,.42,.10)+.5*bell_curve(t,.74,.08); return mixed((grains(g,n,900,[puff(g,.0007,a,b) for a,b in((1500,6000),(2500,9000),(1000,4000),(3500,12000))],1.1,e**1.5),0),(filt(hiss(g,n,900,9000,-1),bank((1700,2,1.),(3800,2,.8),dry=.3))*e*swell(g,n,30,3.),-4))*np.clip((1.02-t)/.1,0,1)
def pick_up(g): n=sec(.42); t=clock(n); y=hiss(g,n,350,4500,-3)*(bump(t,.03,.05,.05)+.5*bell_curve(t,.22,.05))*swell(g,n,30,2.); y/=np.abs(y).max(); put(y,modes([(190,1.,.05),(420,.7,.04),(930,.4,.025),(2100,.2,.012)],soft=.0005),.008,.8); return y
def note(g):
    """a pencil writes two strokes into a notebook"""
    n=sec(.75); t=clock(n); v=np.clip(np.sin(np.pi*(t-.03)/.20),0,1)*(t>.03)*(t<.23)+.9*np.clip(np.sin(np.pi*(t-.33)/.27),0,1)*(t>.33)*(t<.60); y=filt(hiss(g,n,700,9000,-1)*swell(g,n,160,3.)*v,bank((1450,3,1.),(3100,2.5,.9),dry=.3)); y/=np.abs(y).max()
    for s,a in((.03,.6),(.33,.7)): put(y,modes([(310,1.,.025),(780,.8,.018),(2300,.5,.008)],soft=.0002),s,a)
    return y
def menu_move(g): n=sec(.12); y=np.zeros(n); put(y,modes([(940,1.,.045),(2350,.35,.020),(4300,.15,.010),(260,.4,.03)],soft=.0002),.001); return y
def menu_ok(g): n=sec(.32); y=np.zeros(n); put(y,modes([(620,1.,.09),(1560,.4,.04),(3000,.15,.015),(190,.6,.05)],soft=.0002),.001,.8); put(y,modes([(930,1.,.13),(2330,.35,.05),(4200,.12,.015)],soft=.0002),.070); return y
def camera_click(g):
    """mirror up, shutter open and shut, mirror down, a spring rings"""
    n=sec(.36); y=np.zeros(n); K=lambda f,d:modes([(f,1.,d),(f*1.57,.8,d*.8),(f*2.45,.6,d*.6),(f*4.1,.3,d*.4)]); put(y,K(980,.022),.001,.8); put(y,K(2400,.010),.038,.6); put(y,K(2650,.010),.055,.5); put(y,K(760,.030),.098,1.); put(y,modes([(2180,1.,.13),(3370,.4,.09)]),.10,.08); put(y,puff(g,.010,700,6000,-1),.098,.35); return y
def gate(g):
    """an iron gate: the hinges complain, then it falls into its lock"""
    n=sec(2.6); y=np.zeros(n); c=creak(g,1.55,lambda u:34+95*np.sin(np.pi*u*.9)**2,[(540,16,.8),(870,22,1.),(1430,26,.9),(2150,26,.6),(3300,22,.3)]); put(y,c/np.abs(c).max(),.03,.55); G=modes([(118,1.2,.30),(212,1.,.42),(371,.9,.55),(598,.85,.6),(944,.7,.55),(1462,.55,.45),(2180,.4,.35),(3240,.25,.22)],soft=.0002); G/=np.abs(G).max(); put(y,G,1.62); put(y,G,1.705,.35); put(y,puff(g,.005,600,7000,-1),1.62,.35); return y
def hatch(g):
    """a heavy steel door in rock: lever, hinge, and the plate falls shut in an empty room"""
    n=sec(3.4); y=np.zeros(n); L=modes([(260,1.,.10),(540,.9,.12),(1080,.8,.10),(1960,.5,.07),(3200,.3,.04)]); L/=np.abs(L).max(); put(y,L,.004,.35); put(y,L,.13,.25); c=creak(g,.95,lambda u:22+40*u,[(230,9,1.),(415,12,.9),(760,14,.6),(1320,14,.3)]); put(y,c/np.abs(c).max(),.28,.30)
    P=modes([(43,1.7,.45),(69,1.6,.55),(112,1.3,.6),(173,1.1,.55),(262,.9,.5),(398,.7,.42),(610,.5,.33),(980,.3,.22),(1600,.18,.12)],soft=.0005); P/=np.abs(P).max(); put(y,P,1.34); put(y,puff(g,.012,150,2500,-3),1.34,.3); return room(g,y,1.8,.22,.008,1500,8,.03)
def lamp_on(g): n=sec(.2); y=np.zeros(n); put(y,modes([(1650,1.,.012),(2900,.7,.009),(5200,.4,.005)]),.001,.45); put(y,modes([(480,.8,.025),(1250,1.,.018),(2450,.8,.012),(4300,.4,.006)],soft=.0001),.017); return y
# ---------------------------------------------------------------- once: the story asks for these by name
def cup_breaks(g):
    n=sec(1.25); y=np.zeros(n); put(y,modes([(1350,1.,.05),(2480,1.,.045),(3920,.9,.035),(5900,.6,.025),(8100,.35,.015),(420,.6,.03)]),.002,1.); put(y,puff(g,.007,1500,12000),.002,.6); S=[modes([(f,1.,.09),(f*1.63,.7,.06),(f*2.31,.4,.04)]) for f in np.geomspace(2300,6800,9)]
    for t in np.r_[g.exponential(.05,16),.12+g.exponential(.20,16)]: put(y,S[g.integers(9)],.012+t,g.uniform(.08,.5)*np.exp(-t*2.6))
    return room(g,y,.4,.08,.004,5000)
def chain_falls(g):
    """a chain and its lock fall on stone, link after link"""
    n=sec(1.7); y=np.zeros(n); S=[modes([(f,1.,.05),(f*1.59,.8,.045),(f*2.42,.5,.03),(f*3.6,.3,.02)]) for f in np.geomspace(1300,3400,9)]
    for t in np.sort(g.beta(1.5,2.2,70))*1.0: put(y,S[g.integers(9)],.01+t,g.uniform(.12,.6)*(1-.5*t))
    put(y,modes([(180,1.,.06),(390,.9,.06),(820,.9,.07),(1470,.8,.08),(2650,.5,.05)]),.62,.9); put(y,modes([(200,1.,.05),(840,.8,.06),(1500,.6,.06)]),.74,.35); return y
# ---------------------------------------------------------------- the watch, rooms and people
def watch_tick(g):
    """a wrist watch of 1974 close to the ear, 18000 blows an hour: every tick is three small blows within 9 ms (the pallet lets go, the impulse, the drop), tick and tock differ, and the case rings with them"""
    n=sec(10); y=np.zeros(n); k=50; a=1+.07*g.normal(size=k); s=.0006*np.sin(np.arange(k)*TAU/50*3)
    A,B=([modes([(f*q,w,d) for f,w,d in((3350,.7,.008),(4900,1.,.006),(6700,.8,.004),(9200,.35,.003))],soft=.00001) for q in Q] for Q in((1.,1.07,1.02),(.93,1.01,.97))); case=modes([(1480,1.,.012),(2350,.7,.009)],soft=.0001)
    for i in range(k):
        t=i*.2+.05+(.0035 if i%2 else 0)+s[i]; H=B if i%2 else A
        for h,d,v in zip(H,(0.,.0036,.0088+.0004*(i%2)),(.32,.42,1.)): put(y,h,t+d,v*a[i],True)
        put(y,case,t+.0088,.30*a[i],True)
    return y
def wall_clock(g):
    """a clock with a pendulum in a wooden case on the wall, one blow a second, tick higher than tock; the room answers softly"""
    n=sec(12); y=np.zeros(n); M=lambda q:modes([(f*q,w,d) for f,w,d in((205,.8,.045),(390,.9,.040),(760,1.,.030),(1430,.9,.018),(2500,.6,.010),(4100,.3,.006))],soft=.00008); T=[M(1.08),M(.94)]; wheel=modes([(2900,1.,.006),(4700,.6,.004)])
    for i in range(12): t=i*1.+.1+(.030 if i%2 else 0.); a=1+.06*g.normal(); put(y,wheel,t-.026,.14*a,True); put(y,T[i%2],t,a,True); put(y,T[i%2],t+.011,.16*a,True)
    return room(g,y,.45,.10,.005,2600)
def fountain(g):
    """the village fountain: a jet as thick as a finger falls out of an iron pipe 40 cm down into a full trough of granite"""
    n=sec(14); e=swell(g,n,1.1,.9)*swell(g,n,6,.7); return mixed((drops(g,n,900,.0011,.0065,1.25,.18,e,.8),0),(filt(hiss(g,n,300,5200,-3)*e,bank((640,2.5,.8),(1350,2.,.6),dry=.5)),-6),(drops(g,n,26,.005,.013,.7,.20,e,.6),-7),(hiss(g,n,110,420,-2)*swell(g,n,2,1.5),-14))
def stove(g):
    """a fire behind the iron door of a tiled stove: soft draught, small cracks, now and then a loud one"""
    n=sec(19); e=swell(g,n,.35,2.4); K=[modes([(f,1.,.010),(f*1.9,.6,.006),(f*.42,.5,.018)],soft=.00004) for f in(1250,1750,2300,3100)]; P=[both(modes([(f,1.,.035),(f*2.3,.6,.018),(f*4.1,.3,.010)],soft=.0001),puff(g,.006,900,6000,-2)*.5) for f in(420,560,690)]
    y=mixed((filt(hiss(g,n,60,900,-4)*e*swell(g,n,7,1.4),bank((130,2.,1.),(310,2.5,.6),dry=.4)),-4),(grains(g,n,5.5,K,.95,e**2),0),(grains(g,n,.55,P,.5,e),2.5)); return room(g,y,.35,.10,.005,2200)
def moorings(g):
    """boats at their ropes beside a landing stage on a quiet lake: hemp that creaks, wood against wood, water that gurgles under the floors"""
    n=sec(21); y=np.zeros(n)
    for t in(1.2,6.1,8.7,13.4,17.6): d=g.uniform(.5,1.1); r=g.uniform(24,46); put(y,filt(creak(g,d,lambda u,r=r:r*(1+.5*np.sin(np.pi*u)),[(f,q,a) for f,q,a in((310,6,1.),(560,8,.8),(1050,10,.5),(1900,12,.2))]),lp(2600)),t,g.uniform(.10,.22),True)
    k=[thump(f,.09,.0018)+0 for f in(118,141,166)]; y=ear(y)*dB(-5); z=np.zeros(n)
    for t in(2.9,4.6,9.9,11.2,15.3,19.4): put(z,room(g,np.pad(k[g.integers(3)],(0,sec(.2))),.18,.12,.003,1200),t,g.uniform(.4,1.),True)
    b=np.clip(wander(g,n,.45),0,None)+.12; return y+mixed((z,-7),(drops(g,n,34,.0022,.0095,.9,.16,b,.8),0),(hiss(g,n,240,1300,-4)*b,-9))
VOICE=lambda who:sorted(e['file'] for e in json.load(open(os.path.join(OUT,'sounds.json')))['sounds'] if e['name'].startswith('voice_') and e['about']==who)
def talker(g,n,who,busy,pitch):
    """somebody talks far off and nobody can understand a word: our own recorded voices (voices.py), cut between the syllables, mixed up and joined again with the pauses of a talk. The noise and the melody of speech stay, the words are gone"""
    from scipy.signal import resample_poly
    F=VOICE(who); S=[]
    for f in g.choice(F,min(len(F),7),replace=False):
        w=wave.open(os.path.join(OUT,f),'rb'); x=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768.; x=resample_poly(x,int(200/pitch),100); e=np.sqrt(uniform_filter1d(x*x,sec(.03))); loud_=e.max()*.10; m=sec(.09); a=0
        cut=[i for i in range(m,len(e)-m,sec(.01)) if e[i]<=e[i-m//2:i+m//2].min()+1e-9]+[len(e)-1]
        for c in cut:
            if c-a>sec(.10):
                p=x[a:c].copy()
                if e[a:c].max()>loud_: h=min(sec(.018),len(p)//3); p[:h]*=np.linspace(0,1,h); p[-h:]*=np.linspace(1,0,h); S.append((p/np.sqrt((p**2).mean()+1e-9),float(np.mean(e[a:c]))))
                a=c
    y=np.zeros(n); t=g.uniform(0,2.); T=n/SR; top=np.median([a for _,a in S]); order=[]
    while t<T-1.2:
        m=int(g.integers(4,15))
        for i in range(m):
            if not order: order=list(g.permutation(len(S)))
            p,a=S[order.pop()]; p=p[:sec(.34)]; put(y,p*np.r_[np.ones(len(p)-sec(.02)),np.linspace(1,0,sec(.02))],t,np.clip(a/top,.4,1.6)*(1.12-.35*i/m),True); t+=len(p)/SR-.018
            if t>T-.6: break
        t+=g.exponential(1.)*(1-busy)*4.+.35
    return np.roll(ear(y),int(g.integers(n)))          # everybody pauses somewhere else, not all of them where the loop closes
def crowd_murmur(g):
    """fifty people wait beside a railway in the open and talk with their neighbours, 5 to 25 m away"""
    n=sec(26); y=0; W='klara ruedi gina frei vreni bieri lauber hess marta rosa aldo demir ueli vogt amsler rosmarie luca sepp'.split()
    for i in range(30): d=g.uniform(4,24); x=talker(g,n,W[i%len(W)],.42,g.uniform(.90,1.12)); y=y+filt(x,far(d*14),lp(6500/(1+d/16),1))*dB(-20*np.log10(d/5)*.85)
    h=[puff(g,.03,300,2500,-3) for _ in range(4)]; y=ear(room(g,ear(y),.5,.22,.02,1500))+ear(grains(g,n,3.,h,.7))*dB(-19); return y
def cafe_room(g):
    """a small café in the afternoon: three tables talk quietly, a cup is put down, somebody stirs, a drawer, a chair"""
    n=sec(27); v=0; z=np.zeros(n); C=[modes([(f,1.,.16),(f*1.47,.7,.11),(f*2.33,.5,.07),(f*3.4,.25,.04)],soft=.00004) for f in(2350,2720,3180)]; S=[modes([(f,1.,.05),(f*1.62,.6,.035),(f*2.6,.35,.02)],soft=.00003) for f in(3900,4400,5100)]; D=thump(190,.05,.0008)
    for i,(w,b) in enumerate((('vreni',.35),('lauber',.25),('rosmarie',.45),('hess',.2),('marta',.3),('bieri',.2))): v=v+filt(talker(g,n,w,b,g.uniform(.93,1.08)),lp(1900+300*i,1),hp(140,1))*dB((0,-2,-4,-3,-5,-6)[i])
    for t in(.9,4.8,7.7,12.1,16.4,18.2,22.6): a=g.uniform(.35,1.); put(z,C[g.integers(3)],t,a,True); put(z,C[g.integers(3)],t+g.uniform(.03,.08),.35*a,True); put(z,D/np.abs(D).max(),t,.5*a,True)
    for t0,m in((2.4,9),(13.5,12),(20.1,7)):
        for i in range(m): put(z,S[(i+m)%3],t0+i*.215+g.uniform(-.025,.025),g.uniform(.12,.30),True)
    c=filt(creak(g,.35,lambda u:90+30*u,[(260,5,1.),(520,7,.7),(980,8,.4)]),lp(1800)); put(z,c/np.abs(c).max(),10.2,.35,True); return room(g,mixed((v,0),(z,-7),(hiss(g,n,90,500,-4),-22)),.55,.24,.006,2400)
def crowd_hush(g):
    """many people draw their breath in at once, and then nobody says a word"""
    n=sec(2.6); t=clock(n); y=np.zeros(n)
    for i in range(26): s=.05+abs(g.normal())*.16; d=g.uniform(.42,.8); f=g.uniform(.85,1.2); u=np.clip((t-s)/d,0,1); y+=filt(g.normal(size=n)*np.sin(np.pi*u**.75)**1.3*(u<1),bank((900*f,3,.8),(1750*f,3.5,1.),(2900*f,4,.7),(4300*f,3,.35)),hp(350),lp(6500))*g.uniform(.3,1.)
    for i in range(5): put(y,ear(filt(talker(g,sec(1.6),('gina','frei','vreni','ueli','marta')[i],.9,1.)[:sec(.45)]*np.linspace(1,0,sec(.45))**2,lp(1700)))*np.abs(y).max()*.05,.0+.03*i)
    return room(g,y,.5,.12,.015,1800)
def hands(g):
    """two hands meet: the air between them is pushed out, a short hollow blow between 700 and 2000 Hz. Every pair of hands has its own colour"""
    f=g.uniform(760,1250); return lambda:both(filt(np.pad(puff(g,.0045,350,6500,-1.5),(0,sec(.05))),bank((f*g.uniform(.95,1.05),2.6,1.),(f*2.1,3.5,.55),(f*3.6,4,.25),dry=.18)),modes([(f*.36,.12,.02),(f,.10,.012)],soft=.0002))
def clap(g): n=sec(.55); y=np.zeros(n); h=hands(g)(); put(y,h/np.abs(h).max(),.003); return room(g,y,.4,.045,.012,1800,4,.03)
def clap_all(g):
    """forty people clap, each at his own pace: nobody keeps time with his neighbour"""
    n=sec(13); y=np.zeros(n)
    for i in range(40):
        H=hands(g); h=[H() for _ in range(4)]; d=g.uniform(3,20); k=int(round(13*g.uniform(2.9,4.6))); t=(np.arange(k)+.12*wander(g,k*8,SR/8/6.)[::8][:k]+.05*g.normal(size=k)+g.random())*13/k; x=grains(g,n,0,[q/np.abs(q).max() for q in h],.16,t=t%13); y+=filt(x,lp(9000/(1+d/12),1))*(5/d)**.8
    return room(g,y,.6,.06,.02,1600)
def engine_stop(g):
    """the ignition is switched off: the last turns get slower, the motor shakes once on its rubber and stands"""
    n=sec(1.3); t=clock(n); s=np.clip(t-.10,0,None); turns=np.maximum(850*np.exp(-s/.34)-170,1.); w=np.clip(turns/680,0,1)
    y=ear(motor(g,n,np.maximum(turns,30.),4,loop=False,swing=w**.7*(1-.55*np.clip(s/.05,0,1)),soft=140,muffler=400,knock=-6,gas=-14,valves=-11,air=-8,uneven=.12,scatter=.16,late=.012))*np.clip(1.25*w,0,1); q=np.abs(y).max(); put(y,modes([(1900,1.,.012),(3300,.6,.008)]),.03,.25*q); put(y,thump(46,.16,.004),.62,.9*q); put(y,thump(61,.12,.004),.75,.45*q); put(y,modes([(310,1.,.05),(640,.7,.04),(1180,.4,.03)],soft=.0005),.63,.22*q); return y
def hand_brake(g):
    """the lever between the seats is pulled: a pawl jumps over six teeth, the cable comes tight"""
    n=sec(.75); y=np.zeros(n); t=.02
    for i in range(6): put(y,modes([(1650*g.uniform(.97,1.03),1.,.012),(2700,.8,.009),(4300,.45,.006),(620,.5,.02)],soft=.00004),t,.55+.09*i); t+=.052+.005*i
    put(y,thump(150,.05,.0012),t,.5); put(y,creak(g,.12,lambda u:140-40*u,[(540,7,1.),(980,9,.6)]),t-.10,.05); return room(g,y,.12,.10,.002,3000,4,.006)
def gear_shift(g):
    """a gear lever goes out of one gate and into the next"""
    n=sec(.5); y=np.zeros(n)
    for t,a,f in((.012,.55,210.),(.155,1.,175.)): put(y,modes([(f,1.,.040),(f*2.2,.8,.030),(f*4.3,.55,.020),(f*8.1,.30,.010),(f*14,.15,.006)],soft=.0003),t,a); put(y,puff(g,.006,500,4500,-3),t,.12*a)
    put(y,hiss(g,sec(.14),250,2200,-4)*np.hanning(sec(.14)),.02,.035); return room(g,y,.12,.08,.002,2600,4,.006)
def loco_horn_tunnel(g):
    """the same two horns deep in the mountain: no valley answers, the bare tube sings after them for four seconds and loses its high tones first"""
    n=sec(5.6); return room(g,horn(g,n,1.1,((370,1.),(660,.75)),2100.),4.2,.36,.010,1300,10,.09)
# ================================================================ the list: maker, loudness wanted in the game (dB below full, K weighted, loudest quarter of a second), what it is, and what a listener would notice.
# mid: middle of the spectrum as the ear weighs it (Hz); oct: width of it in octaves (between 10 and 90 percent); tone: strongest line between the two numbers of the search range; line: by how many dB it stands out;
# rate: strongest rhythm of the loudness (per second); fade: seconds until 20 dB less; wave: how much the loudness wanders (dB); again: how alike the two most alike pieces of two seconds are (0 to 1), slow gusts taken away; near: tones of the two ears alike (0 to 1)
def T(m,lo,hi,why='',a=None,b=None): return m,lo,hi,why,a,b
TICK=(T('fade',.0,.09,'small hard parts are silent at once'),)
STEP=dict(gravel=((1800,4600),'stones of 1 to 3 cm click at some kHz'),grass=((900,3600),'soft brushing, no click'),stone=((700,2600),'hard heel, short click below 2 kHz'),asphalt=((500,2300),'like stone, duller and rougher'),wood=((250,1100),'boards ring hollow between 100 and 500 Hz'),metal=((500,2000),'a plate rings on after the step'),snow=((900,2700),'grains break with a dry crunch around 1 to 3 kHz'),mud=((250,1200),'dull, it sucks when the shoe comes out'),forest=((1000,3600),'needles and small twigs'),water=((700,2600),'splash and bubbles'))
LIST=dict(
 rail_roll=(rail_roll,-25,'loop: wheels rolling on the rail at 40 km/h, heard beside the coach. Pitch and volume follow the speed',T('mid',600,1500,'rolling noise is strongest at 500 to 1600 Hz at this speed'),T('oct',1.2,4.5,'broad noise'),T('wave',.1,1.8,'even'),T('again',0,.6)),
 rail_joints=(rail_joints,-21,'loop: wheels knock over a rail joint every 15 m at 40 km/h, double knock of a bogie. Pitch follows the speed: 1.0 is 40 km/h',T('mid',250,1100,'blow of an unsprung wheel, dull'),T('pair',.18,.215,'2.2 m between the axles at 11.1 m/s = 0.198 s'),T('beat',1.28,1.42,'15 m at 11.1 m/s = 1.35 s')),
 rail_squeal=(rail_squeal,-23,'loop: flanges squeal in a tight bend. Only volume should follow the bend, pitch stays near 1',T('tone',1000,4200,'a wheel sings in one of its own tones',800,6000),T('line',18,70,'very clear tone'),T('wave',1.5,9,'comes and goes'),T('mid',1500,3800)),
 loco_hum=(loco_hum,-33,'loop: engine 614 standing: transformer and blowers, heard some metres beside it',T('tone',99,101,'current of 16.7 Hz: multiples of 33.3 Hz',60,140),T('line',8,60),T('mid',150,900,'deep hum with soft air'),T('wave',0,1.2,'steady')),
 loco_motor=(loco_motor,-26,'loop: motors and gears of the engine pulling at 40 km/h. Pitch follows the speed (1.0 = 40 km/h), volume follows the pull',T('tone',303,311,'93 teeth * 3.3 turns = 307 Hz',220,420),T('line',10,60),T('mid',300,1000),T('wave',0,2.)),
 loco_brake_air=(loco_brake_air,-30,'loop: air flows through the brake valve in the cab, as long as the brake lever moves',T('mid',2500,7000,'jet of air: most above 2 kHz'),T('wave',.2,2.5),T('again',0,.6)),
 brake_squeal=(brake_squeal,-24,'loop: iron brake blocks grind and squeal on the wheels, below about 25 km/h. Volume follows the brake',T('tone',780,3600,'tones of the wheel, rough',600,5000),T('line',8,60),T('mid',1000,3200),T('wave',.8,6)),
 coach_inside=(coach_inside,-32,'loop, stereo: inside the closed coach at about 40 km/h: floor, air, a rattle now and then',T('mid',120,900,'walls keep the high tones out'),T('low',.45,1.,'most of the power lies below 200 Hz'),T('near',.1,.95,'deep tones the same in both ears'),T('again',0,.65)),
 tunnel_rumble=(tunnel_rumble,-25,'loop: the noise of the own train sent back by the tunnel wall at 40 km/h',T('mid',150,900,'dark, the lining swallows the high tones'),T('low',.4,1.),T('wave',.1,2.2),T('again',0,.7)),
 car_idle=(car_idle,-35,'loop: petrol engine with four cylinders idling at 850 turns per minute',T('tone',28,28.7,'850/60*2 = 28.3 combustions a second',22,36),T('mid',250,1700),T('wave',0,1.8,'runs evenly')),
 car_engine=(car_engine,-27,'loop: the same engine pulling at 2500 turns per minute. Pitch = turns / 2500',T('tone',82.5,84.2,'2500/60*2 = 83.3',60,115),T('line',12,70),T('mid',250,1300),T('wave',0,1.2)),
 car_roll=(car_roll,-28,'loop: tyres on asphalt at 60 km/h. Pitch may follow the speed a little (0.8 to 1.2), volume with the speed',T('mid',700,1500,'known peak of tyre noise at 800 to 1000 Hz'),T('oct',.9,3.),T('wave',.1,1.8),T('again',0,.6)),
 tyre_skid=(tyre_skid,-22,'loop: tyres slide on dry asphalt. Volume follows the slip',T('tone',600,1200,'squeal of rubber: 500 to 1200 Hz',400,3000),T('mid',800,2300),T('wave',.5,4)),
 gravel_roll=(gravel_roll,-27,'loop: tyres on gravel at 25 km/h with stones against the wheel arch. Volume with the speed',T('mid',1500,4500,'clicking stones'),T('crest',12,40,'single stones stand out'),T('wave',.4,3.5),T('again',0,.6)),
 bus_engine=(bus_engine,-25,'loop: diesel of the post bus, six cylinders at 1400 turns per minute. Pitch = turns / 1400',T('tone',69.3,70.7,'1400/60*3 = 70',50,95),T('mid',300,1500,'knocks in the iron around 1 kHz'),T('wave',0,1.2)),
 jeep_engine=(jeep_engine,-25,'loop: diesel of the jeep, four cylinders at 2000 turns per minute. Pitch = turns / 2000',T('tone',66,67.4,'2000/60*2 = 66.7',48,92),T('mid',600,2400,'harder knock than the bus'),T('wave',0,1.2)),
 boat_motor=(boat_motor,-24,'loop: outboard motor with three cylinders at 3000 turns per minute. Pitch = turns / 3000',T('tone',74.2,75.8,'3000/60*1.5 = 75',55,100),T('mid',300,1500),T('wave',.1,2)),
 boat_wash=(boat_wash,-27,'loop: bow wave and spray of the motor boat at about 25 km/h. Volume with the speed',T('mid',900,3600,'white water'),T('wave',.6,4.5,'waves pass under the floor'),T('again',0,.6)),
 water_lap=(water_lap,-36,'loop: small waves reach the shore of the lake, one about every two seconds',T('mid',450,1800,'bubbles of some millimetres: 500 to 2000 Hz'),T('rate',.33,.75,'waves of a calm lake',.25,1.2),T('wave',3,14,'comes and goes'),T('again',0,.75)),
 stream=(stream,-30,'loop: mountain stream between stones, heard from the bank',T('mid',900,3200,'bubbles of 1 to 6 mm'),T('oct',1.,4.),T('wave',.1,1.8),T('again',0,.6)),
 waterfall=(waterfall,-22,'loop: the waterfall from about 20 m',T('mid',700,2300,'broad and deep roar'),T('oct',1.8,5.),T('wave',0,1.,'perfectly even'),T('again',0,.6)),
 wind_trees=(wind_trees,-33,'loop: wind of about 5 m/s in spruces. Volume with the wind',T('mid',900,2400,'0.2 * 5 m/s / 1 mm needle = 1000 Hz and above'),T('wave',1.5,8,'gusts'),T('again',0,.8)),
 wind_open=(wind_open,-37,'loop: light wind over open meadows and rock',T('mid',300,1200),T('wave',1.2,8,'gusts'),T('again',0,.8)),
 wind_head=(wind_head,-31,'loop, stereo: wind at the own ears: head out of the window, open boat, bridge. Volume with the wind of the ride',T('mid',250,1000,'whirls at the ears are deep'),T('low',.3,1.),T('near',0,.45,'both ears have their own whirls'),T('wave',1.5,9)),
 rain=(rain,-31,'loop, stereo: steady rain in the open',T('mid',2500,6000,'drops on ground and leaves: 2 to 8 kHz'),T('near',0,.3),T('wave',0,1.2,'even'),T('again',0,.6)),
 rain_roof=(rain_roof,-29,'loop, stereo: rain on a thin roof, heard from below (coach, car, boathouse)',T('mid',600,2200,'plates ring at 300 to 2000 Hz'),T('near',0,.4),T('wave',0,1.5),T('again',0,.6)),
 storm_wind=(storm_wind,-24,'loop, stereo: storm around houses and rocks, with a howl. Add to the rain',T('mid',350,1300),T('wave',2,10,'heavy gusts'),T('near',0,.6),T('again',0,.85)),
 birds_day=(birds_day,-37,'loop: birds of a mountain wood in the morning: chaffinch, great tit, chiffchaff, black redstart, robin, a far cuckoo and a crow',T('mid',2500,5200,'small songbirds sing at 2 to 7 kHz'),T('wave',3,30,'songs and pauses')),
 birds_evening=(birds_evening,-37,'loop: birds in the evening: blackbirds, robin, song thrush, a far cuckoo',T('mid',1800,4600,'a blackbird is deeper than a finch'),T('wave',3,30)),
 cowbells=(cowbells,-36,'loop: a herd with cast and forged bells on a meadow, 25 to 140 m away',T('mid',600,2800,'bells of 10 to 20 cm'),T('wave',1.5,14,'irregular')),
 crickets=(crickets,-39,'loop: field crickets and some grasshoppers on a warm meadow, day and evening',T('tone',4300,4950,'field cricket: 4.3 to 4.9 kHz',2000,9000),T('rate',2.4,3.4,'about three chirps a second at 25 degrees',1.5,8.),T('mid',3800,6800)),
 swim=(swim,-32,'loop: the player swims, one stroke every 1.6 s',T('mid',450,2000),T('rate',.6,.65,'1 / 1.6 s',.4,1.1),T('wave',3,20)),
 phone_ring=(phone_ring,-24,'loop: old telephone with two gongs, rings 1 s and pauses 4 s. Starts with the ring',T('rate',48,52,'25 Hz current, two gongs: 50 blows a second',35,70),T('mid',1300,3600,'brass gongs of 6 cm'),T('beat',4.8,5.2,'1 s ring and 4 s pause')),
 concrete_pump=(concrete_pump,-22,'loop: truck pumps concrete into the tunnel: diesel, two pistons change every 2.5 s with a clank',T('tone',69.3,70.7,'six cylinders at 1400 turns',50,95),T('beat',2.4,2.6,'pistons'),T('mid',350,1700)),
 telegraph_hum=(telegraph_hum,-41,'loop: telegraph wires sing in the wind, heard at the post',T('tone',190,360,'0.2 * 4 m/s / 3 mm = 267 Hz',120,900),T('line',10,60),T('mid',220,700),T('wave',.8,8)),
 loco_horn=(loco_horn,-13,'both horns of the engine for 1.1 s, then the echo of the valley. In the tunnel add tunnel echo instead of more volume',T('tone',360,380,'European engines: 370 and 660 Hz',300,450),T('line',20,80),T('mid',700,2300),T('fade',.05,1.6,'echo 20 dB and more below the call'),T('late',-34,-17,'the echo after 1.3 s is heard, but well below the call')),
 air_release=(air_release,-25,'the brake lets its air go',T('mid',2200,6500),T('fade',.3,1.,'a pipe of this size is empty in half a second')),
 **{f'joint_{i}':(one_joint,-23.5,f'one wheel knocks over a rail joint, version {i} of 5. Played for every axle, so the rhythm is right at every speed',T('mid',120,1100,'blow of an unsprung wheel, dull'),T('fade',.02,.4)) for i in(1,2,3,4,5)},
 **{f'joint_hard_{i}':(lambda g:one_joint(g,True),-21,f'one wheel over points or the end of a bridge, version {i} of 2: a double blow',T('mid',120,1300),T('fade',.03,.5)) for i in(1,2)},
 buffer_bang=(buffer_bang,-16,'the engine runs too fast into the buffers of the lost carriage, or both into the end of the siding',T('mid',60,900,'heavy steel on springs'),T('fade',.1,.9)),
 coupling=(coupling,-20,'heavy coupling closes or falls open',T('mid',300,1500),T('fade',.12,.6)),
 door_chime=(door_chime,-29,'two tones in the coach before the doors close',T('tone',600,800,'',500,950),T('fade',.4,1.4)),
 door_slide=(door_slide,-29,'door of the coach: air, rolling, soft end after 1.5 s',T('mid',400,2200),T('last',1.4,1.8,'the door arrives')),
 switch_click=(switch_click,-36,'switch in the cab or on a wall',T('mid',1200,4200),*TICK),
 lever_click=(lever_click,-36,"the driver's lever falls into the next notch",T('mid',900,3000),*TICK),
 car_door=(car_door,-27,'car door falls shut',T('mid',90,800,'a good door sounds dull: most below 200 Hz'),T('low',.5,1.),T('fade',.03,.25)),
 car_start=(car_start,-27,'starter for 0.7 s, engine catches, runs up and falls to idling; then play car_idle',T('mid',400,1900),T('len',2.3,3.2)),
 car_horn=(car_horn,-17,'car horn with two tones, a short press',T('tone',400,510,'usual pair of 415 and 500 Hz',350,560),T('mid',1200,3400,'sharp, most between 2 and 4 kHz'),T('fade',.3,.7,'held for half a second')),
 boat_slam=(boat_slam,-18,'the floor of the boat hits a wave',T('mid',90,900,'hollow drum'),T('low',.5,1.),T('fade',.1,.9,'drum, then the spray falls')),
 splash=(splash,-24,'something or somebody falls into the water',T('mid',500,2300),T('fade',.2,1.,'the hole closes, then foam')),
 thunder_1=(thunder_1,-14,'thunder of a stroke about 300 m away: crack and roll. Play 0.8 s after the flash',T('mid',150,2200,'a near stroke cracks'),T('fade',1.,8.)),
 thunder_2=(thunder_2,-16,'thunder about 1.8 km away. Play 5 s after the flash',T('mid',60,600,'the air has eaten the high tones'),T('fade',2.,9.)),
 thunder_3=(thunder_3,-21,'far thunder, about 5 km away, only a rumble. Play 14 s after the flash',T('mid',40,300,'far thunder lies below 100 to 200 Hz'),T('low',.7,1.),T('fade',2.5,10.)),
 church_bell=(church_bell,-19,'one stroke of the great church bell, strike note a (220 Hz)',T('tone',215,225,'strike note, or the octave above',180,250),T('mid',350,1200),T('fade',1.5,9.,'a bell of 1.4 tons rings for many seconds')),
 bell_hour=(bell_hour,-22,'one stroke of the small bell for the hour, strike note e (330 Hz). Play once for every hour, 1.6 s apart',T('tone',322,338,'',280,370),T('mid',500,1900),T('fade',.9,6.)),
 **{f'step_{k}_{i}':((lambda g,k=k:step(g,k)),dict(snow=-37,grass=-39,forest=-38,water=-33,metal=-33,wood=-34).get(k,-36),f'step on {k}, version {i} of 5, walking pace',T('mid',*m,why),T('fade',*((.05,.6) if k in('metal','water','mud') else (.01,.4)))) for k,(m,why) in STEP.items() for i in range(1,6)},
 **{f'land_{i}':(land,-29,f'landing after a jump, version {i} of 3. Mix with a step of the ground',T('mid',80,1600),T('low',.4,1.,'weight of the body'),T('fade',.02,.4)) for i in(1,2,3)},
 paper=(paper,-37,'a letter or a map is unfolded',T('mid',2200,6500,'folds jump: 2 to 8 kHz'),T('crest',12,40,'crackles')),
 pick_up=(pick_up,-39,'a hand takes a small thing',T('mid',350,2500),T('fade',.02,.4)),
 note=(note,-39,'a pencil writes two strokes: something new in the notebook',T('mid',1300,5000)),
 menu_move=(menu_move,-40,'menu: small wooden tap, next line',T('mid',600,2500),*TICK),
 menu_ok=(menu_ok,-38,'menu: two wooden taps, chosen',T('mid',450,1900),T('fade',.02,.25)),
 camera_click=(camera_click,-33,'old camera: mirror, shutter, mirror',T('mid',1000,3600),T('last',.08,.12,'the mirror comes back after a tenth of a second')),
 gate=(gate,-26,'iron gate creaks for 1.6 s and falls into its lock',T('mid',500,2400),T('last',1.5,1.8,'it falls shut')),
 hatch=(hatch,-20,'steel door in the rock: lever, hinge, shut after 1.3 s, empty room behind',T('mid',80,900),T('last',1.2,1.5),T('fade',.2,1.4)),
 lamp_on=(lamp_on,-38,'switch of a hand lamp',T('mid',1100,4000),*TICK),
 cup_breaks=(cup_breaks,-26,'story: a cup falls on a stone floor and breaks',T('mid',2200,6500,'thin pottery rings above 2 kHz'),T('fade',.03,.8)),
 chain_falls=(chain_falls,-26,'story: chain and lock fall from the gate',T('mid',1000,3800),T('fade',.05,1.2)),
 motor_starts=(motor_starts,-24,'story: outboard motor is started, runs up and falls to idling; then boat_motor with pitch 0.3',T('mid',350,1900),T('len',2.5,3.4)),
 watch_tick=(watch_tick,-37,'loop, story: the watch of Jakob Steiner, 18000 blows an hour. Soft in the pocket, louder near a trace (gl_ears.h)',T('mid',3800,8500,'steel and jewels of a few milligrams'),T('beat',.195,.205,'five ticks a second'),T('wave',0,1.9,'regular')),
 wall_clock=(wall_clock,-41,'loop: clock with a pendulum in a wooden case, one blow a second; with pitch .6 the works of the church clock',T('mid',600,2400),T('beat',.95,1.05,'one blow a second')),
 fountain=(fountain,-35,'loop: the village fountain, a jet falls from an iron pipe into a full trough',T('mid',800,2600,'bubbles of 1 to 6 mm'),T('wave',.2,2.5,'nearly even'),T('again',0,.6)),
 stove=(stove,-43,'loop: fire in a tiled stove',T('mid',400,2400),T('crest',12,45,'cracks'),T('wave',1.,9)),
 moorings=(moorings,-41,'loop: boats at their ropes beside the landing stage: hemp, wood, water below them',T('mid',300,1500),T('wave',2,14,'comes and goes'),T('again',0,.8)),
 cafe_room=(cafe_room,-41,'loop: cups, spoons and low voices without words in a small café',T('mid',500,2400,'voices, porcelain'),T('wave',.8,6),T('again',0,.8)),
 crowd_murmur=(crowd_murmur,-33,'loop, story: many people wait and talk with their neighbours, no word can be understood',T('mid',500,1600,'far voices'),T('wave',.3,2.6,'nearly even'),T('again',0,.7)),
 crowd_hush=(crowd_hush,-34,'story: the whole crowd draws its breath in, then silence',T('mid',900,3200,'breath'),T('fade',.3,1.6)),
 **{f'clap_{i}':(clap,-30,f'one pair of hands, version {i} of 3',T('mid',900,2800,'air between two hands'),T('fade',.004,.12)) for i in(1,2,3)},
 clap_all=(clap_all,-27,'loop, story: forty people clap, each at his own pace. Volume brings it in and takes it out',T('mid',900,3000),T('wave',.05,1.2,'many hands'),T('again',0,.6)),
 engine_stop=(engine_stop,-33,'the motor of a car is switched off and shakes once',T('mid',150,1500),T('fade',.05,.9)),
 hand_brake=(hand_brake,-35,'the hand brake of a car is pulled: six teeth',T('mid',1200,3600),T('fade',.02,.6)),
 gear_shift=(gear_shift,-38,'a gear lever goes into its gate',T('mid',250,1700),T('fade',.01,.3)),
 loco_horn_tunnel=(loco_horn_tunnel,-14,'both horns of the engine deep in a tunnel, without the echo of the valley',T('tone',360,380,'370 and 660 Hz',300,450),T('mid',500,2000),T('fade',.6,3.6,'the tube sings after it')))
LOOPS='rail_roll rail_joints rail_squeal loco_hum loco_motor loco_brake_air brake_squeal coach_inside tunnel_rumble car_idle car_engine car_roll tyre_skid gravel_roll bus_engine jeep_engine boat_motor boat_wash water_lap stream waterfall wind_trees wind_open wind_head rain rain_roof storm_wind birds_day birds_evening cowbells crickets swim phone_ring concrete_pump telegraph_hum watch_tick wall_clock fountain stove moorings cafe_room crowd_murmur clap_all'.split()
# ================================================================ files
def finish(name,y):
    """nothing below 22 Hz, rare points are rounded off, peak -3 dB; what is played once ends in silence"""
    y=np.asarray(y,float); loop=name in LOOPS; n=len(y)
    if not loop: y=np.pad(y,((0,SR//2),)+((0,0),)*(y.ndim-1))
    y=filt(y,hp(22 if loop else 26,2)); y=y/np.sqrt((y**2).mean()); top=np.abs(y).max(); k=np.quantile(np.abs(y),.9999 if loop else .9995); k=max(k,top*.55); y=np.where(np.abs(y)>k,np.sign(y)*(k+(top-k)*.5*np.tanh((np.abs(y)-k)/(top-k+1e-9)*1.2)),y) if top>k*1.02 else y
    if not loop:
        y=y[:n]; e=np.abs(y); last=np.nonzero(e>e.max()*10**(-55/20))[0][-1]+1; y=y[:min(last+200,n)].copy(); m=min(int(len(y)*.18),SR*2); w=.5+.5*np.cos(np.linspace(0,np.pi,m)); y[-m:]*=w; y[:24]*=np.linspace(0,1,24)
    return y*(dB(-3)/np.abs(y).max())
def save(name,y): q=np.round(y*32767).astype('<i2'); f=os.path.join(OUT,name+'.wav'); w=wave.open(f+'.new','wb'); w.setnchannels(1 if y.ndim==1 else 2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(q.tobytes()); w.close(); os.replace(f+'.new',f)          # a new file: whoever has a link to the old one keeps it
def load(name): w=wave.open(os.path.join(OUT,name+'.wav'),'rb'); assert (w.getframerate(),w.getsampwidth())==(SR,2),name; c=w.getnchannels(); y=np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768.; return y if c==1 else y.reshape(-1,2)
def loud(y):
    """K weighted level in dB, loudest quarter of a second"""
    z=np.pad(y,((0,sec(.25)),)+((0,0),)*(y.ndim-1)); p=filt(z,kw)**2; p=p if p.ndim==1 else p.mean(1); c=np.cumsum(np.r_[0,p]); m=sec(.25); return 10*np.log10((c[m:]-c[:-m]).max()/m+1e-12)
def make(name): return finish(name,LIST[name][0](np.random.default_rng(zlib.crc32(name.encode()))))
def table():
    J=[]
    for k,(f,want,about,*_) in LIST.items():
        if os.path.exists(os.path.join(OUT,k+'.wav')): J.append(dict(name=k,file=k+'.wav',loop=k in LOOPS,gain=round(float(np.clip(dB(want-loud(load(k))),.01,1)),3),about=about))
    old=os.path.join(OUT,'sounds.json')
    if os.path.exists(old): J+=[s for s in json.load(open(old))['sounds'] if s['name'].startswith(('voice_','music_'))]                           # the voices belong to voices.py, the music to music.py
    with open(os.path.join(OUT,'sounds.json'),'w') as o: o.write('{ "sounds": [\n'+',\n'.join('  '+json.dumps(j) for j in J)+'\n] }\n')
    return J
# ================================================================ measuring
def third(y,m=4096):
    """level in 27 thirds of an octave for pieces of m samples: (pieces, bands) in dB"""
    k=len(y)//(m//2)-1; X=np.lib.stride_tricks.sliding_window_view(y,m)[::m//2][:k]; P=np.abs(np.fft.rfft(X*np.hanning(m),axis=1))**2; f=rfftfreq(m,1/SR); E=50*2**(np.arange(28)/3.); return 10*np.log10(np.stack([P[:,(f>=a)&(f<max(b,a+SR/m))].sum(1) for a,b in zip(E,E[1:])],1)+1e-9)
def seam(y):
    """how the step from the last to the first sample compares with all other steps: value, slope (1 = like a big one of the usual steps), and the change of colour over the seam against the usual change"""
    z=np.r_[y,y[:4]]; d=np.abs(np.diff(z)); e=np.abs(np.diff(z,2)); n=len(y); a=d[n-1]/np.quantile(d,.999); b=max(e[n-2],e[n-1])/np.quantile(e,.999); w=sec(.2); roll=lambda i:np.abs(third(np.roll(y,w-i)[:w],4096).mean(0)-third(np.roll(y,-i)[:w],4096).mean(0)).mean(); q=[roll(int(i)) for i in np.linspace(0,n,60,endpoint=False)[1:]]; return a,b,roll(0)/np.quantile(q,.98)
def measure(name,y,want=()):
    loop=name in LOOPS; M={}; st=y.ndim==2; m=y.mean(1)*np.sqrt(2) if st else y; mono=y[:,0] if st else y; n=len(m); f=rfftfreq(max(n,SR*2),1/SR); P=np.abs(np.fft.rfft(mono,max(n,SR*2)))**2; A=P*aw(f)**2; c=np.cumsum(A)/A.sum(); M['mid']=(f*A).sum()/A.sum(); M['oct']=np.log2(f[np.searchsorted(c,.9)]/f[max(np.searchsorted(c,.1),1)]); K=P*kw(f)**2; M['low']=K[f<200].sum()/K.sum()
    p=mono**2; M['crest']=20*np.log10(np.abs(mono).max()/np.sqrt(p.mean())); M['len']=n/SR; b=np.convolve(filt(mono,aw)**2,np.ones(sec(.004))/sec(.004),'same')
    if loop: k=n//sec(.25); L=10*np.log10((filt(m,kw)**2)[:k*sec(.25)].reshape(k,-1).mean(1)+1e-9); M['wave']=L.std()
    else:
        i=int(np.argmax(p)); r=np.cumsum(p[::-1])[::-1]; j=np.nonzero(r<r[i]*.01)[0]; M['fade']=(j[0]-i)/SR if len(j) else (n-i)/SR; e=np.sqrt(b); M['last']=(np.argmax(np.where(np.arange(n)>n*.35,e,0)))/SR
        if n>sec(1.6): M['late']=10*np.log10(p[sec(1.3):sec(2.2)].mean()/p[:sec(1.)].mean()+1e-12)
    if st: M['near']=abs(np.corrcoef(filt(y[:,0],aw),filt(y[:,1],aw))[0,1])
    for q in want:
        if q[0]=='tone': k=(f>q[4])&(f<q[5]); M['tone']=f[k][np.argmax(P[k])]; w=(np.abs(np.log2(np.maximum(f,1)/M['tone']))<.17); Q=np.abs(np.fft.rfft(np.stack([np.pad(mono,(0,SR))[i:i+SR]*np.hanning(SR) for i in range(0,max(n-SR//2,1),SR//2)]),axis=1))**2; h=np.arange(int(q[4]),int(q[5])+1); M['line']=np.mean([10*np.log10(v[h].max()/np.median(v[int(j/1.19):int(j*1.19)+3])+1e-9) for v in Q if v.max()>Q.max()*1e-3 for j in[h[0]+np.argmax(v[h])]])                 # against what lies next to it, second by second
        if q[0] in('rate','pair','beat'):
            h=np.sqrt(b)[::48]; h=h-h.mean(); g=np.abs(np.fft.rfft(h*np.hanning(len(h)),1<<18))**2; fr=np.fft.rfftfreq(1<<18,.001)
            if q[0]=='rate': k=(fr>q[4])&(fr<q[5]); M['rate']=fr[k][np.argmax(g[k])]
            else: ac=irfft(np.abs(rfft(h))**2); lo,hi=(.1,.4) if q[0]=='pair' else (q[1]*.6,q[2]*1.5); k=slice(int(lo*1000),int(hi*1000)); M[q[0]]=(k.start+np.argmax(ac[k]))/1000.
    if loop: E=third(filt(m,aw),4800); E=E[:,E.max(0)>E.max()-35]; E=E-uniform_filter1d(E,11,axis=0,mode='wrap'); s=40; L=np.arange(0,len(E)-s,4); B=np.stack([E[i:i+s] for i in L]); B=(B-B.mean(1,keepdims=True)-B.mean(2,keepdims=True)).reshape(len(L),-1); k=len(L); B=B/np.linalg.norm(B,axis=1,keepdims=True); S=B@B.T; u=np.abs(np.arange(k)[:,None]-np.arange(k)); M['again']=S[(u*4>=s)].max(); M['seam']=seam(mono)
    return M
def check(names):
    bad=[]; total=0
    for k in names:
        y=load(k); W=LIST[k][3:]; M=measure(k,y,W); s=M.pop('seam',None); err=[]
        for m,lo,hi,why,*_ in W:
            if not lo<=M[m]<=hi: err.append(f'{m} {M[m]:.3g} not in {lo}..{hi} ({why})')
        if not -3.3<20*np.log10(np.abs(y).max())<-2.8: err.append('peak')
        if s and (s[0]>1.05 or s[1]>1.05 or s[2]>1.25): err.append('seam')
        if k in LOOPS and not 6<=len(y)/SR<=30: err.append('length')
        if (y.ndim==2)!=(k in('coach_inside','wind_head','rain','rain_roof','storm_wind')): err.append('channels')
        g=dB(LIST[k][1]-loud(y))
        if g>1.0: err.append(f'too quiet for its place, gain {g:.2f}')
        total+=os.path.getsize(os.path.join(OUT,k+'.wav')); print(f'{k:16}',' '.join(f'{a} {b:.3g}' for a,b in M.items()),f'gain {min(g,1):.3f}',('seam %.2f %.2f %.2f'%s) if s else '','   OFF: '+'; '.join(err) if err else ''); bad+=[k]*bool(err)
    print(len(names),'sounds,',round(total/1e6,1),'MB,',len(bad),'off:',' '.join(bad)); return bad
def draw(folder,names):
    from PIL import Image,ImageDraw
    os.makedirs(folder,exist_ok=True)
    for k in names:
        y=load(k); y=y if y.ndim==1 else y[:,0]; m=2048; h=max(len(y)//1400,24); z=np.pad(y,(m//2,m)); X=np.lib.stride_tricks.sliding_window_view(z,m)[::h][:len(y)//h]; P=20*np.log10(np.abs(np.fft.rfft(X*np.hanning(m),axis=1))+1e-6); f=np.geomspace(40,20000,420); Q=np.stack([np.interp(f,rfftfreq(m,1/SR),r) for r in P],1)[::-1]; Q=np.clip((Q-Q.max()+75)/75,0,1); im=np.stack([np.clip(Q*2.2-.6,0,1),np.clip(Q*1.6-.7,0,1)**1.2,np.clip(np.sin(Q*np.pi*.9),0,1)*.7],2); I=Image.fromarray((im*255).astype(np.uint8)); d=ImageDraw.Draw(I)
        for q in(100,300,1000,3000,10000): v=int(420*(1-np.log(q/40)/np.log(500))); d.line([(0,v),(12,v)],fill=(255,255,255)); d.text((15,v-6),str(q),fill=(255,255,255))
        d.text((60,4),f'{k}  {len(y)/SR:.2f} s',fill=(255,255,255)); I.save(os.path.join(folder,k+'.png'))
if __name__=='__main__':
    a=sys.argv[1:]; os.makedirs(OUT,exist_ok=True); names=[k for k in (a[2:] if a[:1]==['draw'] else a[1:]) if k in LIST]
    if a[:1]==['draw']: draw(a[1],names); sys.exit()
    names=names or list(LIST)
    if a[:1]!=['check']:
        import time
        for k in names: t=time.time(); y=make(k); save(k,y); print(f'{k} {len(y)/SR:.2f} s, made in {time.time()-t:.1f} s',flush=True)
        table()
    sys.exit(1 if check(names) else 0)
