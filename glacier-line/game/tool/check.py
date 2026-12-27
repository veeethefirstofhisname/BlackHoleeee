"""runs the translated materials on a graphics driver (in software) and compares every value with what Blender calculated for the same points. check.py library [library ...]"""
import sys; sys.dont_write_bytecode=True; T='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/'; sys.path.insert(0,T+'tool')
import json,time,os,numpy as np,slangpy as spy,hl_gen,hl_code,PIL.Image as I; I.MAX_IMAGE_PIXELS=None
t0=time.time(); D=spy.Device(type=spy.DeviceType.vulkan,enable_debug_layers=False); smp=D.create_sampler(); BU=spy.BufferUsage; TU=spy.TextureUsage; tex={}; INV={}
def picture(lib,name):
    k=(lib,name)
    if k in tex: return tex[k]
    m=INV.setdefault(lib,json.load(open(T+'inv/'+lib+'.json')))['images'][name]; p=m['path'].replace('//','/tmp/claude-0/s/952884577171/scratchpad/b3d/lib/',1) if m['path'].startswith('//') else m['path']
    if m['packed']: p=T+'packed/'+name
    if not os.path.exists(p): print('  picture missing:',name,p); tex[k]=D.create_texture(format=spy.Format.rgba8_unorm,width=1,height=1,usage=TU.shader_resource,data=np.full((1,1,4),255,np.uint8)); return tex[k]
    srgb=m['space']=='sRGB'; im=None
    if p.endswith('.exr'):
        import OpenEXR
        with OpenEXR.File(p) as f: ch=f.channels(); a=next(iter(ch.values())).pixels if len(ch)==1 else np.dstack([ch[c].pixels for c in 'RGB'])
        a=a.astype(np.float32); a=a[:,:,:3] if a.ndim==3 else np.repeat(a[:,:,None],3,2); a=np.concatenate([a,np.ones_like(a[:,:,:1])],2)
    else: im=I.open(p)
    if im is None: pass
    elif im.mode in('I;16','I;16B','I'): a=np.asarray(im).astype(np.float32); a=(a/65535 if a.max()>255 else a/255); a=np.repeat(a[:,:,None],4,2); a[:,:,3]=1
    else: a=np.asarray(im.convert('RGBA')).astype(np.float32)/255
    if srgb: c=a[:,:,:3]; a=np.concatenate([np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4),a[:,:,3:]],2)
    tex[k]=D.create_texture(format=spy.Format.rgba32_float,width=a.shape[1],height=a.shape[0],usage=TU.shader_resource,data=a.astype(np.float32).copy(order='C')); return tex[k]
def program(g):
    ins=hl_code.inputs(g); lib,code,sub=hl_code.body(g,'test'); n={'F':1,'2':2,'V':3,'C':3}; off=0; read=[]; lay=[]; pr=[]; npar=0
    for name,ty,src in ins:
        if src[0]=='par': read.append('%s %s=%s;'%(hl_code.HL[ty],name,'Q[%d].x'%npar if ty=='F' else 'Q[%d].xyz'%npar)); pr.append(name); npar+=1; continue
        read.append('%s %s=%s;'%(hl_code.HL[ty],name,'float%s(%s)'%(n[ty] if n[ty]>1 else '',','.join('A[i*STRIDE+%d]'%(off+k) for k in range(n[ty]))))); lay.append((name,src,n[ty])); off+=n[ty]
    P=g.probes; out='\n'.join('{float3 r=%s;R[i*%d+%d]=r.x;R[i*%d+%d]=r.y;R[i*%d+%d]=r.z;}'%(('(float3)(%s)' if ty=='F' else '%s')%sub(e),3*len(P),3*j,3*len(P),3*j+1,3*len(P),3*j+2) for j,(i,k,ty,e) in enumerate(P))
    src='''StructuredBuffer<float> A;StructuredBuffer<float4> Q;RWStructuredBuffer<float> R;uniform uint count;SamplerState SS;%s
#define STRIDE %d
struct GL{%s
};
[shader("compute")][numthreads(32,1,1)]void main(uint3 id:SV_DispatchThreadID){uint i=id.x;if(i>=count)return;GL G;
%s
%s
%s}'''%(''.join('Texture2D %s;'%t[0] for t in g.tex),max(off,1),lib,'\n'.join(read),code,out)
    return src,lay,pr
def run(lib):
    Z=np.load(T+'truth/'+lib+'.npz'); meta=json.loads(str(Z['meta'])); L,_=hl_gen.build([lib]); by={}; bad=[]; tot=0; worst=0
    for i,m in enumerate(meta): by.setdefault(m['build'],[]).append((i,m))
    for g in L:
        if g.name not in by or not g.probes: continue
        src,lay,pr=program(g)
        try: M=D.load_module_from_source(g.name,src); K=D.create_compute_kernel(D.link_program([M],[M.entry_point('main')]))
        except Exception as e: print('NOT TRANSLATED',g.name,str(e)[:1500]); open(T+'tool/_bad.slang','w').write(src); bad.append(g.name); continue
        for i,m in by[g.name]:
            pre='%04d_'%i; n=m['n']; cols=[]; ok=np.abs(Z[pre+'N']).sum(1)>.5                       # Blender leaves out corners of faces without area
            for name,s,k in lay:
                key=s[1] if s[0]=='geo' else 'at_%s|%s'%(s[1],s[2]); key={'VW':'NW'}.get(key,key); a=Z[pre+key] if pre+key in Z.files else (np.zeros((n,3),np.float32) if key in('BF','VD') else None)
                if a is None: a=np.zeros((n,3),np.float32) if key in('TX','TY') else Z[pre+'N'] if key=='NW' else Z[pre+'P'] if key=='PW' else None
                assert a is not None,(g.name,key); cols.append(a[:,:k])
            A=np.concatenate(cols,1).astype(np.float32) if cols else np.zeros((n,1),np.float32); Q=np.zeros((max(len(pr),1),4),np.float32)
            for j,p in enumerate(pr): v=g.par[p][1][m['member']]; Q[j,:3]=v
            R=D.create_buffer(element_count=n*3*len(g.probes),struct_size=4,usage=BU.unordered_access|BU.shader_resource)
            V=dict(A=D.create_buffer(element_count=A.size,struct_size=4,usage=BU.shader_resource,data=A.reshape(-1).copy()),Q=D.create_buffer(element_count=len(Q),struct_size=16,usage=BU.shader_resource,data=Q),R=R,count=n,SS=smp)
            for tn,_,im in g.tex: V[tn]=picture(lib,im[m['member']])
            K.dispatch([n,1,1],vars=V); r=np.frombuffer(R.to_numpy().tobytes(),np.float32).reshape(n,len(g.probes),3)
            for j,(ni,key,ty,e) in enumerate(g.probes):
                if j in m['miss']: continue
                t=Z[pre+'R%d'%j][ok]; d=np.abs(r[ok,j]-t) if len(t) else np.zeros((1,3)); t=t if len(t) else d; tot+=1; q=float(np.percentile(d,95)); mx=float(d.max()); rng_=max(float(np.ptp(t)),.05); worst=max(worst,q)
                if q>.02*max(1,float(np.abs(t).max())) or not np.isfinite(r[:,j]).all(): bad.append((g.name,m['mat'],g.N[ni]['t'],key,'95%% of points within %.4f, largest %.3f, values %.3f..%.3f'%(q,mx,t.min(),t.max())))
    print('CHECK',lib,'builds',len(by),'values compared',tot,'with a difference',len(bad),'largest usual difference %.4f'%worst,round(time.time()-t0,1),'s',flush=True)
    for b in bad[:int(os.environ.get('SHOW','30'))]: print('   ',b)
if __name__=='__main__':
    for l in sys.argv[1:]: run(l)
