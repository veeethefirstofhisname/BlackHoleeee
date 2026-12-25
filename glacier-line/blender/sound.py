"""sound for the film, made from nothing but numbers: every noise is as loud, and comes from as far left or right, as its source stands in the picture.
use: mix(shots) with shots = [dict(clip=, f0=, n=, t=)] (first picture, number of pictures, start in the film in seconds) -> stereo float array at 48 kHz"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np
from layout import *
from scipy.ndimage import uniform_filter1d
import paths,loud
SR=48000; FPS=25.; rng=np.random.default_rng(11)
def band(n,lo,hi,tilt=-3.,seed=None):
    """noise between two frequencies, tilt in dB per octave, level 1 (rms)"""
    g=np.random.default_rng(seed) if seed is not None else rng; f=np.fft.rfftfreq(n,1/SR); X=np.fft.rfft(g.normal(size=n)); fc=np.sqrt(lo*hi); w=(np.maximum(f,1)/fc)**(tilt/6.02); w=w/(1+(lo/np.maximum(f,1))**4)/(1+(np.maximum(f,1)/hi)**4); y=np.fft.irfft(X*w,n); return (y/np.sqrt((y**2).mean()+1e-12)).astype(np.float32)
def slow(n,hz,depth=.5,seed=None):
    """a level that wanders around 1"""
    g=np.random.default_rng(seed) if seed is not None else rng; k=max(int(n/SR*hz*2)+4,6); x=np.interp(np.arange(n)/SR*hz*2,np.arange(k),g.normal(size=k)); x=uniform_filter1d(uniform_filter1d(x,int(SR/hz/4)|1,mode='nearest'),int(SR/hz/6)|1,mode='nearest'); return np.clip(1+x*depth,.05,3).astype(np.float32)
def env(v,n): v=np.asarray(v,float); return np.interp(np.arange(n)/SR*FPS,np.arange(len(v)),v).astype(np.float32)
def pan(y,x):
    """x: -1 left .. 1 right, one number or one per picture; what comes from the side is still heard a little by the other ear"""
    x=np.clip(env(x,len(y)) if np.ndim(x) else x,-1,1); x=x/(1+.6*np.abs(x)); a=(x+1)*np.pi/4; return np.stack([y*np.cos(a),y*np.sin(a)],1)*1.2
def put(O,y,t):
    i=int(t*SR); a,b=max(i,0),min(i+len(y),len(O))
    if b>a: O[a:b]+=y[a-i:b-i]
def room(y,ms,decay,wet,seed=5):
    """echo of the valley or of a room"""
    n=int(decay*3*SR); g=np.random.default_rng(seed); t=np.arange(n)/SR; h=g.normal(size=(n,2))*np.exp(-t/decay)[:,None]; d=int(ms*SR/1000); h=np.concatenate([np.zeros((d,2)),h]); f=np.fft.rfftfreq(len(h),1/SR); H=np.fft.rfft(h,axis=0)*(1/(1+(f/2200.)**2))[:,None]; h=np.fft.irfft(H,len(h),axis=0); h/=np.sqrt((h**2).sum(0)); m=len(y)+len(h); X=np.fft.rfft(y,m,axis=0)*np.fft.rfft(h,m,axis=0); return y+np.fft.irfft(X,m,axis=0)[:len(y)]*wet
# ---------------------------------------------------------------- single sounds
def click(f,d,seed): n=int(d*4*SR); g=np.random.default_rng(seed); t=np.arange(n)/SR; y=band(n,f*.55,f*1.7,-2.,seed)*np.exp(-t/d)*np.minimum(t/.002,1); return y+np.sin(2*np.pi*f*.42*t)*np.exp(-t/(d*1.3))*.8
def horn(d=1.5):
    """two tones of an engine horn"""
    n=int((d+.4)*SR); t=np.arange(n)/SR; e=np.clip(t/.05,0,1)*np.clip((d-t)/.16+1,0,1); y=0
    for f,a in((311.,1.),(370.,.85)):
        for k,b in enumerate((1,.75,.55,.42,.26,.16,.1),1): y=y+a*b*np.sin(2*np.pi*f*k*(1+.0012*np.sin(2*np.pi*5.1*t))*t+k*.7)
    return (y/4.2*e).astype(np.float32)
def ring(f=233.,d=6.):
    """church bell: hum, prime, minor third, fifth, octave and what lies above, each fading in its own time"""
    n=int(d*SR); t=np.arange(n)/SR; y=0
    for k,a,q in((.5,.55,1.),(1.,.6,.62),(1.19,.55,.5),(1.5,.28,.36),(2.,.75,.34),(2.52,.24,.2),(2.67,.2,.18),(3.01,.26,.15),(4.02,.22,.10),(5.4,.12,.06)): y=y+a*np.sin(2*np.pi*f*k*t+k)*np.exp(-t/(d*.42*q))
    return (y*np.minimum(t/.003,1)/3.2).astype(np.float32)
def bird(seed):
    g=np.random.default_rng(seed); k=int(g.integers(3,9)); b=g.uniform(2900,4700); step=g.uniform(.07,.16); y=np.zeros(int((k*step+.3)*SR),np.float32)
    for i in range(k):
        m=int(g.uniform(.04,.10)*SR); t=np.arange(m)/m; f=b*(1+g.uniform(-.12,.16)+g.uniform(-.22,.22)*t+.03*np.sin(t*40)); q=np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*t)**1.4; j=int((i*step+g.uniform(0,.01))*SR); y[j:j+m]+=q*g.uniform(.5,1.)
    return y
def step(seed): n=int(.16*SR); t=np.arange(n)/SR; return band(n,500,5200,-2.,seed)*(np.exp(-t/.018)*.7+np.exp(-((t-.055)/.022)**2)*.5)
# ---------------------------------------------------------------- loudness as the ear weighs it
def aw(f): f2=np.maximum(f,1.)**2; return 12194.**2*f2**2/((f2+20.6**2)*np.sqrt((f2+107.7**2)*(f2+737.9**2))*(f2+12194.**2))*1.2589
def weigh(y): y=np.asarray(y,float); m=y.mean(1) if y.ndim>1 else y; n=len(m); return np.fft.irfft(np.fft.rfft(m)*aw(np.fft.rfftfreq(n,1/SR)),n)
def one(y,win=None):
    """level 1 for the ear: over its whole length, or in its loudest moment of win seconds"""
    w=weigh(y)**2; r=w.mean() if win is None else uniform_filter1d(w,max(int(win*SR),1),mode='constant').max(); return (y/np.sqrt(r+1e-14)).astype(np.float32)
dB=lambda v:10**(v/20.)
# ---------------------------------------------------------------- what is heard in every scene, in decibels below full
BED=dict(bridge=dict(wind=-43,stream=-41,fall=-47,birds=-34),loco=dict(wind=-42,birds=-35,stream=-50),stream=dict(stream=-27,fall=-31,birds=-36,wind=-50),village=dict(lap=-45,wind=-46,birds=-33,bells=-27),street=dict(wind=-46,birds=-33,bells=-35),quay=dict(lap=-36,wind=-46,birds=-35),coach=dict(inside=-30),window=dict(wind=-36,birds=-46),fly=dict(wind=-38,stream=-43,fall=-46))
def scene(q,stems=None):
    from cut import CLIPS
    name,f0,n=q['clip'],q['f0'],q['n']; S=int(round(n/FPS*SR)); O=np.zeros((S,2),np.float32); b={**BED[name],**q.get('bed',{})}; g=np.random.default_rng(hash_(name)); F=np.arange(f0,f0+n+1)
    def add(tag,y):
        nonlocal O; O+=y[:S]
        if stems is not None: stems[tag]=stems.get(tag,0)+y[:S]
    hs=hash_(name)%97*100; two=lambda lo,hi,tilt,sd:np.stack([one(band(S,lo,hi,tilt,hs+sd)),one(band(S,lo,hi,tilt,hs+sd+1))],1)
    if 'wind' in b: add('wind',one(two(140,900,-4.5,31)*slow(S,.35,.45,32)[:,None]+two(900,4200,-5,33)*slow(S,.5,.6,34)[:,None]*.30)*dB(b['wind']))
    if 'stream' in b: add('stream',one(two(420,6500,-3.,41)*slow(S,2.2,.28,42)[:,None]+two(180,700,-2.,43)*slow(S,4.5,.6,44)[:,None]*.55)*dB(b['stream']))
    if 'fall' in b: add('fall',one(two(90,2600,-3.6,51)*slow(S,1.2,.15,52)[:,None])*dB(b['fall']))
    if 'lap' in b: w=np.clip(slow(S,.75,1.1,62)-.55,0,2.2); add('lap',one(two(260,1900,-4.,61)*w[:,None]+two(900,5200,-4.,63)*np.clip(slow(S,1.6,1.2,64)-1.,0,2)[:,None]*.35)*dB(b['lap']))
    if 'birds' in b:
        t=g.uniform(.2,1.2); Y=np.zeros_like(O)
        while t<n/FPS: put(Y,room(pan(one(bird(int(g.integers(1e6))),.06)*dB(b['birds']-g.uniform(0,9)),g.uniform(-.9,.9)),30,.35,.35),t); t+=g.exponential(1.1)+.35
        add('birds',Y)
    if 'bells' in b:
        t=q.get('bell_at',.7); Y=np.zeros_like(O)
        for k in range(q.get('strokes',4)): put(Y,room(pan(one(ring(196. if k%2 else 233.),.3),-.15),60,.8,.30)*dB(b['bells']-2*(k%2)),t); t+=1.55
        add('bells',Y)
    if 'inside' in b: add('inside',one(two(45,190,-5.,71)*slow(S,1.1,.2,72)[:,None]+two(200,900,-6.,73)*.30+two(1200,5200,-4.,75)*.10)*dB(b['inside']))
    c=CLIPS.get(name,{}); V=VIEWS[c['view']] if c else None
    if c and 'train' in c:
        d0,v=c['train']; L=loud.train(V['eye'],d0,v,F); x,_,z=paths.train(V,d0,v,F); x1,_,z1=paths.train(V,d0,v,F,2); X=np.where(z>2,np.clip(np.nan_to_num(x)*2-1,-1,1),np.nan_to_num(np.where(z1>2,np.clip(np.nan_to_num(x1)*2-1,-1,1),-.7))); X=np.convolve(np.pad(X,12,mode='edge'),np.ones(25)/25,'valid'); l=np.clip(L,0,4.)       # l is 1 for a train about 15 m away
        y=one(band(S,42,240,-3.,81))*env(l**.9,S)*dB(-27.)+one(band(S,240,1500,-4.,82))*env(l**1.15,S)*slow(S,6.,.22,83)*dB(-23.)+one(band(S,1500,6500,-3.,84))*env(l**1.45,S)*dB(-29.); add('train',pan(y,X))
        E=np.array(V['eye'],float); JP=np.arange(-6.,330.,15.); jp=rail(JP)[0]; r=np.sqrt(((np.c_[jp[:,:2],np.full(len(JP),RZ+.2)]-E)**2).sum(1)); jx,_,jz=paths.seen(V,np.c_[jp[:,:2],np.full(len(JP),RZ+.2)]); Y=np.zeros_like(O)
        bog=[-3.1,3.1]+[-15.9-18.9*k+s for k in range(8) for s in(-6.5,6.5)]; CL=[one(click(215+18*k,.028,900+k),.04) for k in range(-2,3)]
        for i,p in enumerate(JP):                                                          # rail joints: every bogie knocks twice as it passes over
            a=(15./max(r[i],6.))**1.1*(.25 if p<0 else 1.)
            if a<.04: continue
            for off in bog:
                for ax in(-1.1,1.1):
                    f=(p-off-ax-d0)/v; t=(f-f0)/FPS+r[i]/340.
                    if -.1<t<n/FPS: put(Y,pan(CL[int(g.integers(5))],float(np.clip(np.nan_to_num(jx[i],nan=-.5)*2-1,-1,1)) if jz[i]>1 else -.8)*dB(-20.)*a*g.uniform(.7,1.1),t)
        add('joints',Y); Y=np.zeros_like(O)
        for t in q.get('horn',()): put(Y,room(pan(one(horn(1.1),.4),q.get('horn_x',.6)),160,1.1,.9)*dB(-24.),t)
        if q.get('horn'): add('horn',Y)
    if name in('fly','window'):                                                            # the ear flies along beside the train
        q_=RIDES[name]; v=q_['v']; d0=VIEWS[name]['d']-v*q_['still']; E=[ridecam(name,f)[:2] for f in F]; L=np.array([float(loud.train(e,d0,v,np.array([f]))[0]) for (e,_),f in zip(E,F)]); l=np.clip(L,0,4.)*(.3 if name=='window' else 1.); at=np.array([rail([d0+v*f])[0][0] for f in F]); X=np.array([np.clip(np.sin(np.arctan2(p[0]-e[0],p[1]-e[1])-np.radians(y))*1.3,-1,1) for (e,y),p in zip(E,at)]); X=X*0-.35 if name=='window' else X
        y=one(band(S,42,240,-3.,81))*env(l**.9,S)*dB(-27.)+one(band(S,240,1500,-4.,82))*env(l**1.15,S)*slow(S,6.,.22,83)*dB(-23.)+one(band(S,1500,6500,-3.,84))*env(l**1.45,S)*dB(-29.); add('train',pan(y,X)); Y=np.zeros_like(O); CL=[one(click(215+18*k,.028,900+k),.04) for k in range(-2,3)]
        for p in np.arange(0.,330.,15.):
            for off in[-3.1,3.1]+[-15.9-18.9*k+s for k in range(4 if name=='fly' else 8) for s in(-6.5,6.5)]:
                for ax in(-1.1,1.1):
                    f=(p-off-ax-d0)/v; t=(f-f0)/FPS
                    if not -.1<t<n/FPS: continue
                    e,yw=ridecam(name,float(np.clip(f,0,q_['n'])))[:2]; w=np.array([*rail([p])[0][0],RZ+.2])-e; r=np.linalg.norm(w); a=(15./max(r,6.))**1.1; put(Y,pan(CL[int(g.integers(5))],float(np.clip(np.sin(np.arctan2(w[0],w[1])-np.radians(yw))*1.3,-1,1)))*dB(-20.)*a*g.uniform(.7,1.1),t+r/340.)
        add('joints',Y); Y=np.zeros_like(O)
        for t in q.get('horn',()): put(Y,room(pan(one(horn(1.1),.4),q.get('horn_x',-.2)),160,1.1,.9)*dB(-23.),t)
        if q.get('horn'): add('horn',Y)
    if name=='coach':
        Y=np.zeros_like(O)
        for i in range(60): t=.3+i*1.0+g.uniform(-.01,.01); [put(Y,pan(one(click(120.,.035,int(g.integers(1e6))),.05),g.uniform(-.2,.2))*dB(-27.),t+k) for k in(0,.146)]
        add('joints',Y)
    if c and 'clip' in c:
        P=loud.cars(c['clip'],V['eye'],F)
        for i,(nm,m,ty,W) in enumerate(P):
            x,_,z=paths.seen(V,W); X=np.where(z>1,np.clip(np.nan_to_num(x)*2-1,-1.,1.),np.sign(((W-np.array(V['eye']))@np.array([np.cos(np.radians(V['yaw'])),-np.sin(np.radians(V['yaw'])),0]))+1e-6)); X=np.convolve(np.pad(X,6,mode='edge'),np.ones(13)/13,'valid'); r=np.sqrt(((W-np.array(V['eye'],float))**2).sum(1)); dop=1-np.gradient(r)*FPS/340.
            f=dict(bus_body=27.,jeep_body=31.).get(nm,44.)*env(dop,S)*(1+.02*slow(S,.5,.8,90+i)); ph=2*np.pi*np.cumsum(f)/SR; y=0
            for k,a in((1,.5),(2,1.),(3,.45),(4,.7),(6,.4),(8,.22),(10,.12)): y=y+a*np.sin(ph*k+k*.9+.25*np.sin(ph*.5+k))
            u=6./np.maximum(r,2.6); w=dict(bus_body=3.,jeep_body=1.).get(nm,-2.); y=one(one(y)+one(band(S,60,420,-4.,95+i))*.8)*env(u,S)*dB(-27.+w)+one(band(S,500,2600,-3.5,97+i))*env(u**1.2,S)*slow(S,5.,.2,98+i)*dB(-26.+w*.6); add(nm,pan(y.astype(np.float32),X))
        import moves; Y=np.zeros_like(O); ST=[one(step(700+k),.05) for k in range(9)]
        for o in moves.load(c['clip']):                                                    # footsteps of the people close by
            if isinstance(o,moves.Drive): continue
            p=np.array([o.at(f)[:3,3] for f in F]); r=np.sqrt(((p-np.array(V['eye'],float))**2).sum(1))
            if r.min()>16: continue
            x,_,z=paths.seen(V,p); per=o.S/o.v/2; t=g.uniform(0,per)
            while t<n/FPS: k=min(int(t*FPS),n); put(Y,pan(ST[int(g.integers(9))]*dB(-31.)*(6./max(r[k],4.))**1.2*g.uniform(.65,1.1),float(np.clip(np.nan_to_num(x[k])*2-1,-1,1))),t); t+=per*g.uniform(.985,1.015)
        add('steps',Y)
    return O
def hash_(s): return sum(ord(c)*(i+7) for i,c in enumerate(s))
GAIN=3.
def kweigh(y):
    """weighed as loudness meters do (ITU-R BS.1770)"""
    from scipy.signal import freqz
    n=len(y); w=np.fft.rfftfreq(n)*2*np.pi; H=freqz([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],worN=w)[1]*freqz([1,-2,1],[1,-1.99004745483398,.99007225036621],worN=w)[1]; return np.fft.irfft(np.fft.rfft(y,axis=0)*H[:,None],n,axis=0)
def loudness(y,win=.4): return -.691+10*np.log10(uniform_filter1d((kweigh(y)**2).sum(1),int(win*SR),mode='nearest')+1e-12)
def whole(y): L=loudness(y)[::SR//10]; L=L[L>-70]; m=lambda q:10*np.log10((10**(q/10)).mean()); return m(L[L>m(L)-10])
def level(O,aim=-16.,knee=-26.,ratio=2.6):
    """a hand on the fader: what is loud for a while is turned down slowly, so that quiet places stay audible and nothing distorts; then the whole gets the usual loudness"""
    L=loudness(O); g=-np.maximum(L-knee,0)*(1-1/ratio); g=uniform_filter1d(uniform_filter1d(g,int(.9*SR),mode='nearest'),int(.6*SR),mode='nearest'); O=O*dB(g)[:,None]; O=O*dB(aim-whole(O)); m=.62; return np.where(np.abs(O)>m,np.sign(O)*(m+(.89-m)*np.tanh((np.abs(O)-m)/(.89-m))),O)
def mix(shots,total,cross=.8,fade=1.2):
    """scenes one after the other, each fading softly into the next"""
    O=np.zeros((int(total*SR),2),np.float32)
    for i,q in enumerate(shots):
        y=scene(q); n=len(y); t=np.arange(n)/SR; d=n/SR; w=np.ones(n)
        if i: w*=np.sin(np.clip(t/cross,0,1)*np.pi/2)
        if i<len(shots)-1: w*=np.sin(np.clip((d-t)/cross,0,1)*np.pi/2)
        put(O,(y*w[:,None]).astype(np.float32),q['t'])
    t=np.arange(len(O))/SR; O*=(np.clip(t/fade,0,1)*np.clip((total-t)/(fade*1.6),0,1))[:,None]; O=level(O*dB(GAIN)); O*=(np.clip(t/.05,0,1)*np.clip((total-t)/.2,0,1))[:,None]; return O.astype(np.float32)
if __name__=='__main__':                                                                  # one scene: clip f0 n out.wav; tells how loud its parts are for the ear, second by second
    import wave,time; n_,f0,n,o=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; t=time.time(); Q=dict(clip=n_,f0=f0,n=n,t=0.,horn=(1.2,) if n_=='bridge' else ()); y=mix([Q],n/FPS); w=wave.open(o,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y*32767).astype('<i2').tobytes()); w.close(); T={}; scene(Q,T); T['ALL']=y/dB(GAIN)
    print(n_,'seconds',round(len(y)/SR,1),'made in',round(time.time()-t,1),'s, peak',round(float(np.abs(y).max()),2))
    for k,v in T.items(): a=weigh(v); print(f'{k:>12}',' '.join(f'{20*np.log10(np.sqrt((a[i:i+SR]**2).mean())+1e-6)+GAIN:4.0f}' for i in range(0,len(a)-SR//2,SR)))
