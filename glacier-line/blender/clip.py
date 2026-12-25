"""a moving scene for the page from its finished pictures: closed to a loop with a soft dissolve, in two sizes, and how loud the train is at every moment.
args: folder in out/cut  name on the page  number of pictures  dissolve  first picture of the file [start=288 crf=20 small=24 g=125 (pictures from one full picture to the next: at each of them grass and leaves jump a little) pre=P: pictures 1000-P to 999 are the moments before picture 0; the dissolve goes to the first of them]
first picture of the file: a quiet moment, since players stumble a little where a film starts over; start: the picture that equals the still, where the page begins"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np,cv2,subprocess,json
from layout import *
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; a=[x for x in sys.argv[1:] if '=' not in x]; kv=dict(x.split('=') for x in sys.argv[1:] if '=' in x); src,name=a[0],a[1]; N,K,S=int(a[2]),int(a[3]),int(a[4]); D=B+f'out/cut/{src}/'; O=B+'page/clip/'; os.makedirs(O,exist_ok=True)
from degrain import clean; pic=lambda f:clean(cv2.imread(D+f'{f:04d}.jpg'),f)                     # without the grain, which the page draws fresh
PRE=int(kv.get('pre',0))                                                                        # order: 0 to N-K-1, dissolve into 1000-PRE and on, the rest of the earlier moments
def one(i):
    if PRE:
        if i<N-K: return pic(i)
        if i>=N: return pic(1000-PRE+K+i-N)
        k=(i-N+K+.5)/K; k=k*k*(3-2*k); return pic(i)*(1-k)+pic(1000-PRE+i-N+K)*k
    if i>=K: return pic(i)
    k=(i+.5)/K; k=k*k*(3-2*k); return pic(N-K+i)*(1-k)+pic(i)*k
miss=[f for f in [*range(N),*(range(1000-PRE,1000) if PRE else ())] if not os.path.exists(D+f'{f:04d}.jpg')]; assert not miss,('missing',miss[:9],len(miss))
W,H=1920,1074; n=N+PRE-K if PRE else N-K; P0=(int(kv.get('start',S))-S)%n; ex=['-g',kv.get('g','125'),'-sc_threshold','0','-force_key_frames',f'{P0/25:.3f}','-movflags','+faststart','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-color_range','tv']; sc=lambda w,h:f'scale={w}:{h}:flags=lanczos:out_color_matrix=bt709:out_range=tv'
cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','25','-i','-','-an','-vf',sc(W,H),'-c:v','libx264','-preset',kv.get('preset','medium'),'-crf',kv.get('crf','20'),'-profile:v','high','-level','4.1',*ex,O+name+'.mp4']
if kv.get('small','24')!='0': cmd+=['-an','-vf',sc(1280,716),'-c:v','libx264','-preset',kv.get('preset','medium'),'-crf',kv.get('small','24'),'-profile:v','main','-level','3.1',*ex,O+name+'-small.mp4']
if 'json' not in kv:                                                                            # json=1: only the notes that go with the film
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for j in range(n): p.stdin.write(np.clip(one((S+j)%n)+.5,0,255).astype(np.uint8).tobytes())
    p.stdin.close(); assert p.wait()==0
print(name,n,'pictures',round(n/25,1),'s',{q:os.path.getsize(O+q)//1024 for q in sorted(os.listdir(O)) if q.startswith(name)},'KB')
# ---- what goes with the film: how loud train and cars are, and where to look on a narrow screen
os.environ['OIDN_T']='1'; from cut import CLIPS; import loud,paths
q=None
if src in CLIPS:
    c=CLIPS[src]; V=VIEWS[c['view']]; q=dict(loud.keys(src,c,V,np.r_[np.arange(N),np.arange(1000-PRE,1000)] if PRE else np.arange(N))); w=paths.way(src,c,V,N)
    if w is not None: q['path']=np.r_[np.asarray(w,float),np.full(PRE,float(w[0]))] if PRE else w
elif src=='fly': q={'train':np.clip(np.array([float(loud.train(ridecam('fly',f)[0],RIDES['fly']['dc'],RIDES['fly']['v'],[f])[0]) for f in range(N)])**.8*.55,0,1),'path':paths.smooth([(0,.172),(14,.23),(28,.28),(42,.315),(56,.34),(80,.362),(105,.368),(138,.361),(N-1,.347)],np.arange(N),8)}
elif src in RIDES: q={}
if q is not None:
    def at(v,i):
        if PRE:
            k=np.clip((i-N+K+.5)/K,0,1); return float(v[i]) if i<N-K else float(v[min(i,N-1)]*(1-k)+v[i+K]*k)
        if i>=K: return float(v[i])
        k=(i+.5)/K; k=k*k*(3-2*k); return float(v[N-K+i]*(1-k)+v[i]*k)
    J={k:[[round(min(j,n)/25,2),round(at(v,(S+min(j,n))%n),3)] for j in range(0,n+st,st)] for k,v in q.items() for st in [6 if k!='path' else 8]}; J['start']=round((P0+.4)/25,3) if P0 else 0; json.dump(J,open(O+name+'.json','w'),separators=(',',':')); print('starts at',J.pop('start')); print('keys',{k:(len(v),min(x[1] for x in v),max(x[1] for x in v)) for k,v in J.items()})
