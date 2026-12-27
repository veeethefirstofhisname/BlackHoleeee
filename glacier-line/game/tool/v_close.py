"""every material from half a metre: test viewer against Blender. python v_close.py name lib collections 'pkg,pkg' eye yaw pitch fov [distance]"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/game/tool'); from view import *
import OpenEXR,subprocess,contextlib,io; name,lib,cols,pk=sys.argv[1:5]; E=list(map(float,sys.argv[5:11])); dist=float(sys.argv[11]) if len(sys.argv)>11 else .5; W,H=960,540; O=T+'look/'; B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; w,h=320,200
Scene.FMT=F.rgba32_float; S=Scene(); [S.add(n) for n in pk.split(',')]; A=dict(eye=E[:3],yaw=E[3],pitch=E[4],fov=E[5],W=W,H=H)
def q(*a,**k):
    with contextlib.redirect_stdout(io.StringIO()): return S.draw(None,*a,**k)
n1,p1,m1=(q(**A,mode=m) for m in(1,3,4)); m1=np.round(m1[:,:,0]).astype(int); names={v:k[1] for k,v in S.ids.items()}; C=[]
from numpy.lib.stride_tricks import sliding_window_view as sw
for i in sorted(names,key=lambda i:-(m1==i).sum()):
    k=m1==i
    if k.sum()<150: continue
    for r in(14,7,3):
        g=np.zeros_like(k); g[r:-r,r:-r]=sw(k,(2*r+1,2*r+1)).mean((2,3))>.97
        if g.any(): break
    else: continue
    yx=np.argwhere(g); y,x=yx[len(yx)//2]; P=p1[y,x]; nn=n1[max(y-3,0):y+4,max(x-3,0):x+4].reshape(-1,3).mean(0); nn/=np.linalg.norm(nn); to=np.array(E[:3])-P; to/=np.linalg.norm(to); d=nn*.8+to*.6; d/=np.linalg.norm(d); e=P+d*dist; f=-d; C.append((names[i],[*e.tolist(),float(np.degrees(np.arctan2(f[0],f[1]))),float(np.degrees(np.arcsin(np.clip(f[2],-1,1)))),40.]))
    if len(C)>=16: break
J=dict(lib=lib,cols=cols,W=w,H=h,cams=[[O+'q_%s_%d.exr'%(name,i),*c] for i,(_,c) in enumerate(C)]); json.dump(J,open(O+'q_'+name+'.json','w')); r=subprocess.run([B+'blender-5.2.6-linux-x64/blender','-b','-t','2','--disable-autoexec','-P',T+'tool/v_cycles2.py','--',O+'q_'+name+'.json'],capture_output=True,text=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
if 'CYCLES' not in r.stdout: print(r.stdout[-1500:],r.stderr[-800:]); sys.exit(1)
R=[]
for i,(nm,c) in enumerate(C):
    with OpenEXR.File(O+'q_%s_%d.exr'%(name,i)) as f: L={k:v.pixels for q_ in f.parts for k,v in q_.channels.items()}
    def layer(wd): 
        c_=[(k,v) for k,v in L.items() if wd in k]
        if len(c_)==1: return c_[0][1][:,:,:3]
        d={k.split('.')[-1]:v for k,v in c_}; return np.dstack([d[x] for x in('XYZ' if 'X' in d else 'RGB')])
    n0,p0,d0=layer('Normal'),layer('Position'),layer('Diffuse Color'); a=dict(eye=c[:3],yaw=c[3],pitch=c[4],fov=c[5],W=w,H=h,near=.01); n1,d1,p1,m1=(q(**a,mode=m) for m in(1,2,3,4)); idx=next(k for k,v in names.items() if v==nm); ok=(np.linalg.norm(p1-p0,axis=2)<.0015)&(np.round(m1[:,:,0])==idx)&(np.linalg.norm(n0,axis=2)>.5)
    if ok.sum()<200: print('  few pixels',nm,int(ok.sum())); continue
    na=n0/np.maximum(np.linalg.norm(n0,axis=2,keepdims=True),1e-9); ang=np.degrees(np.arccos(np.clip((na*n1).sum(2),-1,1)))[ok]; fl=lambda x:np.degrees(np.arccos(np.clip((x[ok]*(x[ok].mean(0)/np.linalg.norm(x[ok].mean(0)))).sum(1),-1,1))); R.append((np.median(ang),nm,int(ok.sum()),np.percentile(ang,90),np.percentile(fl(na),50),np.percentile(fl(n1),50)))
    v=lambda x:(np.clip(np.where(ok[:,:,None],x*.5+.5,.15),0,1)*255).astype(np.uint8); cc=lambda x:(np.clip(np.where(ok[:,:,None],np.clip(x,0,1)**(1/2.2),.15),0,1)*255).astype(np.uint8); I.fromarray(np.hstack([v(na),v(n1),cc(d0),cc(d1)])).save(O+'q_%s_%d.png'%(name,i))
print('CLOSE',name,'material, pixels, difference of the direction (half below, 9 of 10 below), how rough the relief is in Blender and here (degrees)')
for a in sorted(R,reverse=True): print('  %-34s %6d  %5.2f %5.2f   %5.2f %5.2f'%(a[1],a[2],a[0],a[3],a[4],a[5]),[i for i,(n_,_) in enumerate(C) if n_==a[1]])
