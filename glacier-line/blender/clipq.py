"""quality of a finished clip against its pictures: file folder first-picture [number skip] : steps between pictures, jump at the key pictures, difference to the clean picture (skip = pictures at the start that lie in the dissolve)"""
import sys,cv2,numpy as np,subprocess; sys.path.insert(0,'./py'); from degrain import clean
B='./'; f,D,S=sys.argv[1],sys.argv[2],int(sys.argv[3]); N=int(sys.argv[4]) if len(sys.argv)>4 else 110; SK=int(sys.argv[5]) if len(sys.argv)>5 else 0; cv2.setNumThreads(2)
keys=[round(float(x)*25) for x in subprocess.run(['ffprobe','-v','error','-select_streams','v','-skip_frame','nokey','-show_entries','frame=pts_time','-of','csv=p=0',B+f],capture_output=True,text=True).stdout.replace(',','').split()]
c=cv2.VideoCapture(B+f); last=None; d=[]; e=[]
for k in range(N):
    q=c.read()[1]; s=q[::2,::2].astype(np.int16)
    if last is not None: d.append(float(np.abs(s-last).mean()))
    last=s
    if k%5==0 and k>=SK: o=clean(cv2.imread(B+f'out/cut/{D}/{S+k:04d}.jpg'),S+k); e.append(float(((q.astype(np.float32)-o)**2).mean()))
print(f,'key pictures at',keys,'step usually %.2f'%np.median(d),'at keys',[round(d[k-1],2) for k in keys if 0<k<N],'psnr %.2f'%(10*np.log10(255**2/np.mean(e))))
