"""test viewer against Blender, pixel by pixel: python v_cmp.py name lib collections 'pkg,pkg' eye yaw pitch fov"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/game/tool'); from view import *
import OpenEXR,subprocess; name,lib,cols,pk=sys.argv[1:5]; E=list(map(float,sys.argv[5:11])); W,H=960,540; O=T+'look/'; B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; ex=O+'c_'+name+'.exr'
if not os.path.exists(ex):
    r=subprocess.run([B+'blender-5.2.6-linux-x64/blender','-b','-t','2','--disable-autoexec','-P',T+'tool/v_cycles.py','--',ex,lib,cols,*map(str,E),str(W),str(H)],capture_output=True,text=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'}); 
    if not os.path.exists(ex): print(r.stdout[-1500:],r.stderr[-800:]); sys.exit(1)
with OpenEXR.File(ex) as f:
    P=f.parts; L={}
    for q in P:
        for k,v in q.channels.items(): L[(q.name() if callable(q.name) else q.name,k)]=v.pixels
ks=list(L); fd=lambda w:next(L[k] for k in ks if w in str(k)); g3=lambda w:(lambda a:a if a.ndim==3 else None)(fd(w))
def layer(w):
    c=[(k,L[k]) for k in ks if w in k[0]+k[1]]
    if len(c)==1 and c[0][1].ndim==3: return c[0][1][:,:,:3]
    d={k[1].split('.')[-1]:v for k,v in c}; return np.dstack([d[x] for x in('XYZ' if 'X' in d else 'RGB')])
n0,p0,d0=layer('Normal'),layer('Position'),layer('Diffuse Color') if any('Diffuse Color' in str(k) for k in ks) else layer('DiffCol')
Scene.FMT=F.rgba32_float; S=Scene(); [S.add(n) for n in pk.split(',')]; A=dict(eye=E[:3],yaw=E[3],pitch=E[4],fov=E[5],W=W,H=H)
n1,d1,p1=(S.draw(None,**A,mode=m) for m in(1,2,3)); ok=np.linalg.norm(p1-p0,axis=2)<.004; ok&=np.linalg.norm(n0,axis=2)>.5; na=n0/np.maximum(np.linalg.norm(n0,axis=2,keepdims=True),1e-9); ang=np.degrees(np.arccos(np.clip((na*n1).sum(2),-1,1))); dc=np.abs(d1-d0).max(2)
print('CMP',name,'compared pixels',int(ok.sum()),'direction: half below %.2f, 9 of 10 below %.2f, 99 of 100 below %.1f degrees'%tuple(np.percentile(ang[ok],[50,90,99])),'colour: %.4f %.4f %.4f'%tuple(np.percentile(dc[ok],[50,90,99])),flush=True)
t=lambda a:(np.clip(a,0,1)*255).astype(np.uint8); v=lambda x:t(np.where(ok[:,:,None],x*.5+.5,.15)); c=lambda x:t(np.where(ok[:,:,None],np.clip(x,0,1)**(1/2.2),.15)); e=t(np.repeat(np.where(ok,ang/20,0)[:,:,None],3,2)); I.fromarray(np.vstack([np.hstack([v(na),v(n1),e]),np.hstack([c(d0),c(d1),t(np.repeat(np.where(ok,dc*8,0)[:,:,None],3,2))])])).save(O+'cmp_'+name+'.jpg',quality=90)
