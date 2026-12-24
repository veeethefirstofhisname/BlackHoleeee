"""the showcase film: finished scenes one after the other, each dissolving into the next, with slow moves of the camera and the sound that belongs to every place.
args: list.json out.mp4 [crf=17 preset=slow small=out2.mp4 smallcrf=23 mute=1 only=sheet.jpg workers=2]
list.json: [{"clip":"bridge","dir":"bridge","f0":0,"n":320,"from":[1.03,0,0],"to":[1.06,-0.2,0.1],"horn":[1.2]}, ...]   from/to: scale and where the picture looks, -1 to 1 of the room there is"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import json,subprocess,wave,numpy as np,cv2; from multiprocessing import Pool; from degrain import clean
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; W,H=1920,1080; FPS=25; X=20                                            # length of a dissolve in pictures
a=[q for q in sys.argv[1:] if '=' not in q]; kv=dict(q.split('=',1) for q in sys.argv[1:] if '=' in q); L=json.load(open(a[0])); cv2.setNumThreads(1); t=0
no=lambda f:f if f>=0 else 1000+f                                                               # -100 to -1: the moments before picture 0, stored as 900 to 999
for i,q in enumerate(L): q['at']=t; t+=q['n']-(X if i<len(L)-1 else 0)
N=t
def view(q,k):
    """one picture of a scene as the slowly moving camera sees it"""
    f=no(q['f0']+k); p=B+f"out/cut/{q.get('dir',q['clip'])}/{f:04d}.jpg"; im=cv2.imread(p); assert im is not None,p; im=clean(im,f)
    h,w=im.shape[:2]; u=k/max(q['n']-1,1); e=u+(u*u*(3-2*u)-u)*.5; A,Z=q.get('from',[1.02,0,0]),q.get('to',[1.02,0,0]); s,x,y=[A[i]+(Z[i]-A[i])*e for i in range(3)]; s=max(s,H/h*1.0005)*1.
    m=max(W/w,1.)*s; rx,ry=(w*m-W)/2,(h*m-H)/2; M=np.float32([[m,0,-rx-rx*x+(m-1)/2],[0,m,-ry-ry*y+(m-1)/2]]); return cv2.warpAffine(im,M,(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def picture(n):
    o=None
    for i,q in enumerate(L):
        k=n-q['at']
        if not 0<=k<q['n']: continue
        v=view(q,k).astype(np.float32)
        if o is None: o=v
        else: w=(k+.5)/X; w=w*w*(3-2*w); o=((o/255.)**2*(1-w)+(v/255.)**2*w)**.5*255.                                      # dissolved in light, not in code values
    b=min(1,(n+1)/14,(N-n)/24); return np.clip(o*b*b*(3-2*b)+.5,0,255).astype(np.uint8)
def raw(n): return picture(n).tobytes()
if __name__=='__main__':
    miss=[(q['clip'],f) for q in L for f in range(q['f0'],q['f0']+q['n']) if not os.path.exists(B+f"out/cut/{q.get('dir',q['clip'])}/{no(f):04d}.jpg")]; print('film',N,'pictures',round(N/FPS,1),'s','missing',len(miss),miss[:4]); 
    for q in L: print(f"  {q['at']/FPS:5.1f} s  {q['clip']}  pictures {q['f0']} to {q['f0']+q['n']-1}")
    if 'only' in kv:                                                                                                        # a sheet of what is seen every two seconds
        P=[cv2.resize(picture(n),(480,270),interpolation=cv2.INTER_AREA) for n in range(0,N,int(kv.get('every',50)))]; P+=[np.zeros_like(P[0])]*(-len(P)%5); cv2.imwrite(kv['only'],np.concatenate([np.concatenate(P[i:i+5],1) for i in range(0,len(P),5)],0),[1,90]); sys.exit()
    assert not miss
    wav=None
    if 'mute' not in kv:
        import sound; y=sound.mix([dict(clip=q['clip'],f0=q['f0'],n=q['n'],t=q['at']/FPS,**{k:q[k] for k in('horn','horn_x','bell_at','strokes','bed') if k in q}) for q in L],N/FPS); wav=B+'out/snd/film.wav'; w=wave.open(wav,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sound.SR); w.writeframes((np.clip(y,-1,1)*32767).astype('<i2').tobytes()); w.close(); print('sound: peak',round(float(np.abs(y).max()),2))
    vf='scale=out_color_matrix=bt709:out_range=tv,format=yuv420p'; col=['-colorspace','bt709','-color_primaries','bt709','-color_trc','iec61966-2-1','-color_range','tv','-movflags','+faststart','-g','50']; au=lambda r:(['-map','0:v','-map','1:a','-c:a','aac','-b:a',r] if wav else ['-map','0:v'])
    cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-']+(['-i',wav] if wav else [])+au('192k')+['-vf',vf,'-c:v','libx264','-preset',kv.get('preset','slow'),'-crf',kv.get('crf','17'),'-profile:v','high','-level','4.1',*col,'-shortest',a[1]]
    if 'small' in kv: cmd+=au('128k')+['-vf','scale=1280:720:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset',kv.get('preset','slow'),'-crf',kv.get('smallcrf','23'),'-profile:v','main','-level','3.1',*col,'-shortest',kv['small']]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    with Pool(int(kv.get('workers',2))) as po:
        for i,b in enumerate(po.imap(raw,range(N),chunksize=4)): p.stdin.write(b); i%200==0 and print('picture',i,flush=True)
    p.stdin.close(); assert p.wait()==0; print('film',a[1],os.path.getsize(a[1])//1024,'KB',os.path.getsize(kv['small'])//1024 if 'small' in kv else '')
