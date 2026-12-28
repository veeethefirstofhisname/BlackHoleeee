"""the water pass of the viewer: light that is swallowed and scattered on its way through the water, the bottom seen through it, mirror pictures of the land and the sky. Close to Unreal's Single Layer Water"""
import sys; sys.dont_write_bytecode=True; import numpy as np,slangpy as spy,time,water_hl
TU,F,BU=spy.TextureUsage,spy.Format,spy.BufferUsage; VOL={}
PSW='''
Texture2D<float4> CB;Texture2D<float> DB;
VO vertw(uint id,uint inst){VO o=vert(id,inst,0);%s return o;}
[shader("vertex")]VO vsw(uint id:SV_VertexID,uint inst:SV_InstanceID){return vertw(id,inst);}
float lin(float z){return U[13].z*U[12].w/(z*(U[13].z-U[12].w)+U[12].w);}
float3 at(float2 px,float f){float s=length(U[0].xyz),s2=length(U[1].xyz);float2 n=float2(px.x/U[13].x*2-1,1-px.y/U[13].y*2);return f*(U[3].xyz+normalize(U[0].xyz)*n.x/s+normalize(U[1].xyz)*n.y/s2);}
bool proj(float3 p,out float2 px,out float f){f=dot(U[3].xyz,p);px=0;if(f<0.02)return false;float2 n=float2(dot(U[0].xyz,p),dot(U[1].xyz,p))/f;px=float2(n.x*0.5+0.5,0.5-n.y*0.5)*U[13].xy;return all(px>=0)&&all(px<U[13].xy);}
float3 mirror(float3 o,float3 d){float t=0.25,last=0;for(int i=0;i<72;i++){float3 p=o+d*t;float2 px;float f;if(!proj(p,px,f))break;float z=DB.Load(int3(int2(px),0));float fs=lin(z);if(z>0&&fs<f&&f-fs<max(0.12*t,0.6)){float a=last,b=t;for(int k=0;k<5;k++){float m=(a+b)*0.5;proj(o+d*m,px,f);if(lin(DB.Load(int3(int2(px),0)))<f)b=m;else a=m;}proj(o+d*b,px,f);float2 e=min(px,U[13].xy-px)/U[13].xy;return lerp(sky(d),CB.Load(int3(int2(px),0)).rgb,saturate(min(e.x,e.y)*12));}last=t;t*=1.11;}return sky(d);}
[shader("fragment")]float4 pw(VO v,bool front:SV_IsFrontFace):SV_Target{
float3 wp=v.wr+U[8].xyz;float fo=dot(U[3].xyz,v.wr);float zb=DB.Load(int3(int2(v.pos.xy),0));if(v.pos.z<zb)discard;
float Time=U[12].z;float3 WP=wp*float3(100,-100,100),WR=v.wr*float3(100,-100,100),WN=normalize(v.wn)*float3(1,-1,1);float3 V=normalize(-v.wr);float PixelAngle=U[12].y;float3 TW,BW;{float3 e1=ddx(v.wr),e2=ddy(v.wr);float2 u1=ddx(v.c0.xy),u2=ddy(v.c0.xy);float ud=u1.x*u2.y-u2.x*u1.y;float us=ud<0.0?-1.0:1.0;float3 nn=normalize(v.wn);float3 a=(e1*u2.y-e2*u1.y)*us;float3 b=(e2*u1.x-e1*u2.x)*us;a-=nn*dot(nn,a);b-=nn*dot(nn,b);TW=(dot(a,a)>0.0?normalize(a):float3(1,0,0))*float3(1,-1,1);BW=(dot(b,b)>0.0?normalize(b):float3(0,1,0))*float3(1,-1,1);}float2 UV0=float2(v.c0.x,1.0-v.c0.y),UV1=v.c0.zw,UV2=v.c1.xy,UV3=v.c1.zw;
float Roughness=0.1,Specular=0.25,Opacity=0;float3 NormalWS=WN,Scatter=0,Absorb=0;float3 base=MAT(%s);
float3 N=normalize(NormalWS*float3(1,-1,1)),L=U[9].xyz,sun=U[10].xyz;if(dot(N,V)<0.02)N=normalize(N+V*(0.03-dot(N,V)));float sh=shade(v.wr+float3(0,0,0.05));
float3 R=refract(-V,N,0.75);float gap=zb>0?length(at(v.pos.xy,lin(zb))-v.wr):400;float2 px=v.pos.xy;float f2=0;float3 pb=v.wr-V*gap;{float2 q;proj(v.wr+R*min(gap*0.8,2.5),q,f2);q=clamp(q,float2(0.5,0.5),U[13].xy-0.5);float z=DB.Load(int3(int2(q),0));float fz=lin(z);if(z>0&&fz>fo){px=q;pb=at(q,fz);}else if(z<=0){px=q;pb=v.wr+R*400;}}
float path=length(pb-v.wr),down=max(v.wr.z-pb.z,0);float3 E=Scatter+Absorb,T=exp(-E*path),Tl=exp(-E*down/max(L.z,0.3)*0.8);float3 w=Scatter/max(E,0.0001);float3 body=w*(1-T)*(sun*(0.25+0.75*sh)*0.0796+amb(float3(0,0,1))*0.25);
float3 c=CB.Load(int3(int2(px),0)).rgb*T*Tl+body;float nv=saturate(dot(N,V));float fr=0.02+0.98*pow(1-nv,5)/(1+Roughness*4);float3 r=reflect(-V,N);r.z=max(r.z,0.02);r=normalize(r);float3 env=mirror(v.wr+N*0.05,r);env=lerp(env,sky(r)*0.5+env*0.5,saturate(Roughness*1.5));
float a=max(Roughness*Roughness,0.004);float3 H=normalize(V+L);float nl=saturate(dot(N,L)),nh=saturate(dot(N,H)),vh=saturate(dot(V,H));float dd=nh*nh*(a*a-1)+1;float D_=a*a/(3.14159*dd*dd);float vis=0.5/(nl*sqrt(nv*nv*(1-a*a)+a*a)+nv*sqrt(nl*nl*(1-a*a)+a*a)+1e-5);float3 gl=min(D_*vis*(0.02+0.98*pow(1-vh,5))*nl,40)*sun*sh;
c=c*(1-fr)+env*fr+gl;float3 fm=base*(sun*(saturate(dot(N,L))*0.8+0.2*saturate(L.z))*sh/3.14159+amb(N));c=lerp(c,fm,Opacity);if(U[12].x>1.5)return float4(base*Opacity,1);if(U[12].x>0.5)return float4(N,1);return float4(c,1);}
'''
def volume(D,T):
    """the loop of waves with all its smaller sizes"""
    if 'v' in VOL: return VOL['v']
    q=np.load(T+'packed/water_wave.npz')['a']; a=np.concatenate([q,np.full(q.shape[:3]+(1,),255,np.uint8)],-1); n=int(np.log2(min(a.shape[1],a.shape[2])))-1; t=D.create_texture(type=spy.TextureType.texture_3d,format=F.rgba8_unorm,width=a.shape[2],height=a.shape[1],depth=a.shape[0],mip_count=n,usage=TU.shader_resource); e=D.create_command_encoder()
    for m in range(n):
        e.upload_texture_data(t,0,m,np.ascontiguousarray(a)); b=a.astype(np.float32); b=(b[:,::2,::2]+b[:,1::2,::2]+b[:,::2,1::2]+b[:,1::2,1::2])/4; b=(b[::2]+b[1::2])/2 if b.shape[0]%2==0 and b.shape[0]>1 else b[:max(b.shape[0]//2,1)]; a=(b+.5).astype(np.uint8)
    D.submit_command_buffer(e.finish()); VOL['v']=t; return t
def pipeline(s,D,g,HEAD):
    k=(g.name,'water')
    if k in s.pipe: return s.pipe[k]
    n={1:'float',2:'float2',3:'float3'}; import hl_code; W=dict(hl_code.RAW,Time=1); t,raw,_,tex,out=g.node('SW'); ty=lambda x:'Texture3D' if x=='V_wave' else 'Texture2D'; dec=','.join(['%s %s'%(n[W[r]],r) for r in raw]+['%s %s'%(ty(x),x) for x in tex]+['inout %s %s'%(n[w],o) for o,w in out]); call=','.join([*raw,*[x+'_' for x in tex],*[o for o,_ in out]]); fn='\nfloat3 MAT(%s){\n%s\n}\n'%(dec,t); lift=''
    if g.lift: lt,lr,lx=g.lift; fn+='\nfloat3 LIFT(%s){\n%s\n}\n'%(','.join(['%s %s'%(n[W[r]],r) for r in lr]+['%s %s'%(ty(x),x) for x in lx]),lt%'SW'); lift='{float Time=U[12].z;float3 WP=(o.wr+U[8].xyz)*float3(100,-100,100);float2 UV0=float2(o.c0.x,1.0-o.c0.y),UV2=o.c1.xy,UV3=o.c1.zw;o.wr+=LIFT(%s)*float3(0.01,-0.01,0.01);float4 w=float4(o.wr,1);o.pos=float4(dot(U[0],w),dot(U[1],w),dot(U[2],w),dot(U[3],w));}'%','.join([*lr,*[x+'_' for x in lx]])
    M=D.load_module_from_source('w_'+g.name,HEAD+''.join('%s %s_;'%(ty(x),x) for x in tex)+fn+PSW%(lift,call)); pr=D.link_program([M],[M.entry_point('vsw'),M.entry_point('pw')]); s.pipe[k]=(D.create_render_pipeline(program=pr,input_layout=None,targets=[dict(format=s.FMT)],depth_stencil=dict(format=F.d32_float,depth_test_enable=True,depth_write_enable=True,depth_func=spy.ComparisonFunc.greater),rasterizer=dict(cull_mode=spy.CullMode.none,front_face=spy.FrontFaceMode.counter_clockwise)),[],tex,False); return s.pipe[k]
def draw(s,D,parts,HEAD,UB,W,H,col,dep,shm,sc,sw,st,T,pic):
    """parts: (name, instances, how many, first, triangles, material). Gives back the picture with the water in it"""
    c2=D.create_texture(format=s.FMT,width=W,height=H,usage=TU.render_target|TU.shader_resource|TU.copy_source); d2=D.create_texture(format=F.d32_float,width=W,height=H,usage=TU.depth_stencil); e=D.create_command_encoder()
    with e.begin_render_pass(dict(color_attachments=[dict(view=c2.create_view({}),load_op=spy.LoadOp.clear,store_op=spy.StoreOp.store,clear_value=[0.,0.,0.,0.])],depth_stencil_attachment=dict(view=d2.create_view({}),depth_load_op=spy.LoadOp.clear,depth_store_op=spy.StoreOp.store,depth_clear_value=0.))) as p:
        for name,ib,ni,a,n,g in parts:
            pi=pipeline(s,D,g,HEAD); H_,vb,xb,_,_=s.mesh[name]; cu=spy.ShaderCursor(p.bind_pipeline(pi[0])); cu.U=UB; cu.VB=vb; cu.IB=xb; cu.IN_=ib; cu.first=a*3; cu.CB=col; cu.DB=dep; cu.SH=shm; cu.SC=sc; cu.SW=sw
            for x in pi[2]: cu[x+'_']=volume(D,T) if x=='V_wave' else pic(water_hl.PIC[x])
            p.set_render_state(st(W,H)); p.draw(dict(vertex_count=n*3,instance_count=ni))
    D.submit_command_buffer(e.finish()); D.wait(); a=col.to_numpy().astype(np.float32).reshape(H,W,4)[:,:,:3]; b=c2.to_numpy().astype(np.float32).reshape(H,W,4); return np.where(b[:,:,3:]>.5,b[:,:,:3],a)
PSF='''
Texture2D<float> DB;
VO vertf(uint id,uint inst){VO o=vert(id,inst,0);%s return o;}
[shader("vertex")]VO vsf(uint id:SV_VertexID,uint inst:SV_InstanceID){return vertf(id,inst);}
float lin(float z){return U[13].z*U[12].w/(z*(U[13].z-U[12].w)+U[12].w);}
[shader("fragment")]float4 pf(VO v,bool front:SV_IsFrontFace):SV_Target{
float zb=DB.Load(int3(int2(v.pos.xy),0));if(v.pos.z<zb)discard;float Near=(zb>0?lin(zb)-dot(U[3].xyz,v.wr):1000)*100;float Time=U[12].z,PixelAngle=U[12].y;float3 WR=v.wr*float3(100,-100,100),WN=normalize(v.wn)*float3(1,-1,1),OP=v.op*float3(100,-100,100),TW;{float3 e1=ddx(v.wr),e2=ddy(v.wr);float2 u1=ddx(v.c0.xy),u2=ddy(v.c0.xy);float ud=u1.x*u2.y-u2.x*u1.y;float3 nn=normalize(v.wn);float3 a=(e1*u2.y-e2*u1.y)*(ud<0.0?-1.0:1.0);a-=nn*dot(nn,a);TW=(dot(a,a)>0.0?normalize(a):float3(1,0,0))*float3(1,-1,1);}float2 UV0=float2(v.c0.x,1.0-v.c0.y),UV1=v.c0.zw,UV2=v.c1.xy,UV3=v.c1.zw;
float Roughness=0.5,Specular=0.3,Opacity=1;float3 NormalWS=WN,Through=0;float3 base=MAT(%s);float3 N=normalize(NormalWS*float3(1,-1,1)),L=U[9].xyz,sun=U[10].xyz,V=normalize(-v.wr);float sh=shade(v.wr);float nl=dot(N,L);
float3 c=%s;return float4(c,saturate(Opacity));}
'''
def spray(s,D,parts,HEAD,UB,W,H,dep,shm,sc,sw,st,T,pic,im,U):
    """falling water and spray, blended over the finished picture; the far cards first"""
    n={1:'float',2:'float2',3:'float3'}; import hl_code; WI=dict(hl_code.RAW,Time=1,Near=1,CR=3,CU=3); c2=D.create_texture(format=s.FMT,width=W,height=H,usage=TU.render_target|TU.shader_resource|TU.copy_source); r=U[0,:3]/np.linalg.norm(U[0,:3]); u=U[1,:3]/np.linalg.norm(U[1,:3]); eye=U[8,:3]
    for g in {p[5].name:p[5] for p in parts}.values():
        if (g.name,'spray') in s.pipe: continue
        t,raw,_,tex,out=g.node('SW'); dec=','.join(['%s %s'%(n[WI[q]],q) for q in raw]+['Texture2D '+x for x in tex]+['inout %s %s'%(n[w],o) for o,w in out]); call=','.join([*raw,*[x+'_' for x in tex],*[o for o,_ in out]]); fn='\nfloat3 MAT(%s){\n%s\n}\n'%(dec,t); lift=''
        if g.lift: lt,lr,lx=g.lift; fn+='\nfloat3 LIFT(%s){\n%s\n}\n'%(','.join('%s %s'%(n[WI[q]],q) for q in lr),lt); lift='{float Time=U[12].z;float2 UV0=float2(o.c0.x,1.0-o.c0.y),UV2=o.c1.xy,UV3=o.c1.zw;float3 WP=(o.wr+U[8].xyz)*float3(100,-100,100),OP=o.op*float3(100,-100,100),MX=float3(o.m0.x,-o.m0.y,o.m0.z),CR=normalize(U[0].xyz)*float3(1,-1,1),CU=normalize(U[1].xyz)*float3(1,-1,1);o.wr+=LIFT(%s)*float3(0.01,-0.01,0.01);float4 w=float4(o.wr,1);o.pos=float4(dot(U[0],w),dot(U[1],w),dot(U[2],w),dot(U[3],w));}'%','.join(lr)
        light='base*(sun*(0.30+0.25*pow(saturate(dot(-V,L)),4))*sh/3.14159*1.6+(amb(float3(0,0,1))+amb(float3(0,0,-1)))*0.5)' if g.lift else 'base*(sun*(saturate(nl)*0.75+0.25*saturate(0.5+0.5*nl))*sh/3.14159+amb(N))+Through*(sun*saturate(-nl)*sh/3.14159+amb(-N)*0.5)+spec(N,V,L,(float3)(0.08*Specular),Roughness,sh,sun)'
        M=D.load_module_from_source('s_'+g.name,HEAD+''.join('Texture2D %s_;'%x for x in tex)+fn+PSF%(lift,call,light)); pr=D.link_program([M],[M.entry_point('vsf'),M.entry_point('pf')]); b=dict(src_factor=spy.BlendFactor.src_alpha,dst_factor=spy.BlendFactor.inv_src_alpha,op=spy.BlendOp.add); al=dict(src_factor=spy.BlendFactor.one,dst_factor=spy.BlendFactor.inv_src_alpha,op=spy.BlendOp.add); s.pipe[g.name,'spray']=(D.create_render_pipeline(program=pr,input_layout=None,targets=[dict(format=s.FMT,enable_blend=True,color=b,alpha=al)],rasterizer=dict(cull_mode=spy.CullMode.none,front_face=spy.FrontFaceMode.counter_clockwise)),tex)
    e=D.create_command_encoder(); keep=[]
    with e.begin_render_pass(dict(color_attachments=[dict(view=c2.create_view({}),load_op=spy.LoadOp.clear,store_op=spy.StoreOp.store,clear_value=[0.,0.,0.,0.])])) as p:
        for name,ib,ni,a,k,g in sorted(parts,key=lambda q:q[1] is None or q[5].lift is not None):
            if ni>1: P=next(P for m,P,b in s.items if b is ib); o=np.argsort(-np.linalg.norm(P[:,:,3]-eye,axis=1)); ib=D.create_buffer(element_count=ni*3,struct_size=16,usage=BU.shader_resource,data=P[o].reshape(-1,4).copy()); keep.append(ib)
            pi,tex=s.pipe[g.name,'spray']; _,vb,xb,_,_=s.mesh[name]; cu=spy.ShaderCursor(p.bind_pipeline(pi)); cu.U=UB; cu.VB=vb; cu.IB=xb; cu.IN_=ib; cu.first=a*3; cu.DB=dep; cu.SH=shm; cu.SC=sc; cu.SW=sw
            for x in tex: cu[x+'_']=pic(water_hl.PIC[x])
            p.set_render_state(st(W,H)); p.draw(dict(vertex_count=k*3,instance_count=ni))
    D.submit_command_buffer(e.finish()); D.wait(); b=c2.to_numpy().astype(np.float32).reshape(H,W,4); return b[:,:,:3]+im*(1-b[:,:,3:])
