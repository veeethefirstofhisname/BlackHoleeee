"""the building blocks of the Blender materials as shader functions (HLSL). Noise, cells and waves follow Blender's Cycles (Apache 2.0),
so that a surface looks the same in Unreal as in the film. Every function is a method, the whole library fits inside one Custom node."""
M=0xffffffff
def _rot(x,k): return ((x<<k)|(x>>(32-k)))&M
def _final(a,b,c):
    c^=b; c=(c-_rot(b,14))&M; a^=c; a=(a-_rot(c,11))&M; b^=a; b=(b-_rot(a,25))&M; c^=b; c=(c-_rot(b,16))&M; a^=c; a=(a-_rot(c,4))&M; b^=a; b=(b-_rot(a,14))&M; c^=b; c=(c-_rot(b,24))&M; return c
def _hash2(x,y):
    import struct
    u=lambda f:struct.unpack('<I',struct.pack('<f',f))[0]; s=(0xdeadbeef+(2<<2)+13)&M; return _final((s+u(x))&M,(s+u(y))&M,s)/M
def offset(seed): return [100+_hash2(float(seed),float(i))*100 for i in range(3)]
F={}; DEP={}
def fn(name,deps,src): F[name]=src.strip(); DEP[name]=deps.split()
fn('h3','','''
uint h3(int3 k){uint a,b,c;a=b=c=0xdeadbeefu+(3u<<2)+13u;c+=uint(k.z);b+=uint(k.y);a+=uint(k.x);
c^=b;c-=(b<<14)|(b>>18);a^=c;a-=(c<<11)|(c>>21);b^=a;b-=(a<<25)|(a>>7);c^=b;c-=(b<<16)|(b>>16);a^=c;a-=(c<<4)|(c>>28);b^=a;b-=(a<<14)|(a>>18);c^=b;c-=(b<<24)|(b>>8);return c;}''')
fn('g3','','''
float g3(uint h,float3 f){h&=15u;float u=h<8u?f.x:f.y;float t=(h==12u||h==14u)?f.x:f.z;float v=h<4u?f.y:t;return ((h&1u)!=0u?-u:u)+((h&2u)!=0u?-v:v);}''')
fn('sn3','h3 g3','''
float sn3(float3 p){p=fmod(p,100000.0);float3 c=floor(p);int3 i=int3(c);float3 f=p-c;float3 u=f*f*f*(f*(f*6.0-15.0)+10.0);
float a=lerp(g3(h3(i),f),g3(h3(i+int3(1,0,0)),f-float3(1,0,0)),u.x);
float b=lerp(g3(h3(i+int3(0,1,0)),f-float3(0,1,0)),g3(h3(i+int3(1,1,0)),f-float3(1,1,0)),u.x);
float d=lerp(g3(h3(i+int3(0,0,1)),f-float3(0,0,1)),g3(h3(i+int3(1,0,1)),f-float3(1,0,1)),u.x);
float e=lerp(g3(h3(i+int3(0,1,1)),f-float3(0,1,1)),g3(h3(i+int3(1,1,1)),f-float3(1,1,1)),u.x);
return 0.982*lerp(lerp(a,b,u.y),lerp(d,e,u.y),u.z);}''')
# octaves finer than a pixel only flicker: w is the size of a pixel on the surface, and what is too fine fades out
fn('fbm','sn3','''
float fbm(float3 p,float det,float ro,float w){float s=0.0,a=1.0,m=0.0,k=1.0;int n=int(floor(det));
[loop] for(int i=0;i<=n;i++){float q=saturate(2.0-2.5*k*w);[branch] if(q>0.0)s+=sn3(k*p)*a*q;m+=a;a*=ro;k*=2.0;}
float r=det-floor(det);float v=0.5*s/m+0.5;if(r>0.0){float q=saturate(2.0-2.5*k*w);float t=q>0.0?sn3(k*p)*a*q:0.0;v=lerp(v,0.5*(s+t)/(m+a)+0.5,r);}return v;}''')
fn('pcg','','''
float3 pcg(int3 v){v=v*1664525+1013904223;v.x+=v.y*v.z;v.y+=v.z*v.x;v.z+=v.x*v.y;v=v^(v>>16);v.x+=v.y*v.z;v.y+=v.z*v.x;v.z+=v.x*v.y;return float3(v&0x7fffffff)*(1.0/2147483647.0);}''')
fn('vf1','pcg','''
float4 vf1(float3 p,float r){float3 c=floor(p);float3 l=p-c;int3 ci=int3(c);float m=1e9;int3 best=int3(0,0,0);
[loop] for(int k=-1;k<=1;k++)for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){int3 o=int3(i,j,k);float3 q=float3(o)+pcg(ci+o)*r-l;float d=dot(q,q);if(d<m){m=d;best=o;}}
return float4(pcg(ci+best),sqrt(m));}''')
fn('vfc','pcg','''
float4 vfc(float3 p,float r){float3 c=floor(p);float3 l=p-c;int3 ci=int3(c);float m=1e9;int3 best=int3(0,0,0);
[loop] for(int k=-1;k<=1;k++)for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){int3 o=int3(i,j,k);float3 q=abs(float3(o)+pcg(ci+o)*r-l);float d=max(q.x,max(q.y,q.z));if(d<m){m=d;best=o;}}
return float4(pcg(ci+best),m);}''')
fn('ved','pcg','''
float ved(float3 p,float r){float3 c=floor(p);float3 l=p-c;int3 ci=int3(c);float m=1e9;float3 b=float3(0,0,0);
[loop] for(int k=-1;k<=1;k++)for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){int3 o=int3(i,j,k);float3 q=float3(o)+pcg(ci+o)*r-l;float d=dot(q,q);if(d<m){m=d;b=q;}}
m=1e9;[loop] for(int k2=-1;k2<=1;k2++)for(int j2=-1;j2<=1;j2++)for(int i2=-1;i2<=1;i2++){int3 o=int3(i2,j2,k2);float3 q=float3(o)+pcg(ci+o)*r-l;float3 e=q-b;if(dot(e,e)>0.0001)m=min(m,dot((b+q)*0.5,normalize(e)));}
return m;}''')
fn('wave','fbm','''
float wave(float n,float3 p,float dis,float det,float ds,float dr,float ph,float w){n+=ph;if(dis!=0.0)n+=dis*(fbm(p*ds,det,dr,w*ds)*2.0-1.0);return 0.5+0.5*sin(n-1.5707963);}''')
fn('lum','','float lum(float3 c){return dot(c,float3(0.2126729,0.7151522,0.0721750));}')
fn('soft','','''float3 soft(float t,float3 a,float3 b){float3 s=1.0-(1.0-b)*(1.0-a);return (1.0-t)*a+t*((1.0-a)*b*a+a*s);}''')
fn('hsv','','''
float3 hsv(float3 c,float h,float s,float v,float f){float mx=max(c.r,max(c.g,c.b)),mn=min(c.r,min(c.g,c.b)),d=mx-mn;float S=mx!=0.0?d/mx:0.0,H=0.0;
if(S!=0.0){float3 q=(mx-c)/d;H=c.r==mx?q.b-q.g:(c.g==mx?2.0+q.r-q.b:4.0+q.g-q.r);H/=6.0;if(H<0.0)H+=1.0;}
H=frac(H+h+0.5);S=saturate(S*s);float V=mx*v;float3 o=float3(V,V,V);
if(S!=0.0){float k=H*6.0;if(k>=6.0)k=0.0;float i=floor(k),g=k-i,p=V*(1.0-S),q2=V*(1.0-S*g),t=V*(1.0-S*(1.0-g));o=i==0.0?float3(V,t,p):i==1.0?float3(q2,V,p):i==2.0?float3(p,V,t):i==3.0?float3(p,q2,V):i==4.0?float3(t,p,V):float3(V,p,q2);}
return max(f*o+(1.0-f)*c,0.0);}''')
fn('fres','','''
float fres(float c,float e){c=abs(c);float g=e*e-1.0+c*c;if(g<=0.0)return 1.0;g=sqrt(g);float A=(g-c)/(g+c);float B=(c*(g+c)-1.0)/(c*(g-c)+1.0);return 0.5*A*A*(1.0+B*B);}''')
fn('boxw','','''
float3 boxw(float3 n,float b){n=abs(n);n/=(n.x+n.y+n.z);float L=0.5*(1.0+b);
if(n.x>L*(n.x+n.y)&&n.x>L*(n.x+n.z))return float3(1,0,0);if(n.y>L*(n.x+n.y)&&n.y>L*(n.y+n.z))return float3(0,1,0);if(n.z>L*(n.x+n.z)&&n.z>L*(n.y+n.z))return float3(0,0,1);
if(b>0.0){float x,o=0.5*(1.0-b);if(n.z<(1.0-L)*(n.y+n.x)){x=saturate((n.x/(n.x+n.y)-o)/b);return float3(x,1.0-x,0);}
if(n.x<(1.0-L)*(n.y+n.z)){x=saturate((n.y/(n.y+n.z)-o)/b);return float3(0,x,1.0-x);}if(n.y<(1.0-L)*(n.x+n.z)){x=saturate((n.x/(n.x+n.z)-o)/b);return float3(x,0,1.0-x);}
return ((2.0-L)*n+(L-1.0))/(2.0*L-1.0);}return float3(1,0,0);}''')
fn('box','boxw','''
float4 box(Texture2D T,SamplerState S,float3 c,float3 dx,float3 dy,float3 n,float b){float3 w=boxw(n,b);float4 r=float4(0,0,0,0);
[branch] if(w.x>0.0){float s=n.x<0.0?-1.0:1.0;r+=w.x*GL_TEX(T,S,float2(n.x<0.0?1.0-c.y:c.y,1.0-c.z),float2(s*dx.y,-dx.z),float2(s*dy.y,-dy.z));}
[branch] if(w.y>0.0){float s=n.y>0.0?-1.0:1.0;r+=w.y*GL_TEX(T,S,float2(n.y>0.0?1.0-c.x:c.x,1.0-c.z),float2(s*dx.x,-dx.z),float2(s*dy.x,-dy.z));}
[branch] if(w.z>0.0){float s=n.z>0.0?-1.0:1.0;r+=w.z*GL_TEX(T,S,float2(n.z>0.0?1.0-c.y:c.y,1.0-c.x),float2(s*dx.y,-dx.x),float2(s*dy.y,-dy.x));}return r;}''')
fn('flat','','float4 flat(Texture2D T,SamplerState S,float2 c,float2 dx,float2 dy){return GL_TEX(T,S,float2(c.x,1.0-c.y),float2(dx.x,-dx.y),float2(dy.x,-dy.y));}')
# the same pictures for a relief: value here (returned) and one step further in two directions (X, Y). A step smaller than one dot of the picture is taken over a whole dot and scaled down, otherwise the steps of the picture show from close
fn('tex3','','''
void tex3(Texture2D T,SamplerState S,float2 c,float2 dx,float2 dy,float2 ex,float2 ey,float w,inout float4 r,inout float4 X,inout float4 Y){float2 z;T.GetDimensions(z.x,z.y);float4 t=GL_TEX(T,S,c,dx,dy);
float a=max(1.0,1.0/max(length(ex*z),0.000001)),b=max(1.0,1.0/max(length(ey*z),0.000001));r+=w*t;X+=w*(t+(GL_TEX(T,S,c+ex*a,dx,dy)-t)/a);Y+=w*(t+(GL_TEX(T,S,c+ey*b,dx,dy)-t)/b);}''')
fn('box3','boxw tex3','''
float4 box3(Texture2D T,SamplerState S,float3 c,float3 dx,float3 dy,float3 n,float b,float3 ex,float3 ey,out float4 X,out float4 Y){float3 w=boxw(n,b);float4 r=float4(0,0,0,0);X=r;Y=r;
[branch] if(w.x>0.0){float s=n.x<0.0?-1.0:1.0;tex3(T,S,float2(n.x<0.0?1.0-c.y:c.y,1.0-c.z),float2(s*dx.y,-dx.z),float2(s*dy.y,-dy.z),float2(s*ex.y,-ex.z),float2(s*ey.y,-ey.z),w.x,r,X,Y);}
[branch] if(w.y>0.0){float s=n.y>0.0?-1.0:1.0;tex3(T,S,float2(n.y>0.0?1.0-c.x:c.x,1.0-c.z),float2(s*dx.x,-dx.z),float2(s*dy.x,-dy.z),float2(s*ex.x,-ex.z),float2(s*ey.x,-ey.z),w.y,r,X,Y);}
[branch] if(w.z>0.0){float s=n.z>0.0?-1.0:1.0;tex3(T,S,float2(n.z>0.0?1.0-c.y:c.y,1.0-c.x),float2(s*dx.y,-dx.x),float2(s*dy.y,-dy.x),float2(s*ex.y,-ex.x),float2(s*ey.y,-ey.x),w.z,r,X,Y);}return r;}''')
fn('flat3','tex3','''
float4 flat3(Texture2D T,SamplerState S,float2 c,float2 dx,float2 dy,float2 ex,float2 ey,out float4 X,out float4 Y){float4 r=float4(0,0,0,0);X=r;Y=r;tex3(T,S,float2(c.x,1.0-c.y),float2(dx.x,-dx.y),float2(dy.x,-dy.y),float2(ex.x,-ex.y),float2(ey.x,-ey.y),1.0,r,X,Y);return r;}''')
# height to normal, as Blender's Bump node does it: hx and hy are the changes of the height from one pixel to the next
fn('bump','','''
float3 bump(float3 n,float hx,float hy,float str,float dis,float3 px,float3 py){float3 rx=cross(py,n),ry=cross(n,px);float det=dot(px,rx);if(abs(det)<1e-20)return n;
float3 g=hx*rx+hy*ry;float3 o=abs(det)*n-dis*(det<0.0?-1.0:1.0)*g;float l=dot(o,o);o=l>0.0?o/sqrt(l):n;return normalize(lerp(n,o,max(str,0.0)));}''')
fn('nmap','','''
float3 nmap(float3 c,float s,float3 t,float3 b,float3 n){c=2.0*c-1.0;c.xy*=s;c.z=lerp(1.0,c.z,saturate(s));return normalize(c.x*t+c.y*b+c.z*n);}''')
def library(names):
    """the needed functions, those they need first"""
    out=[]; seen=set()
    def add(n):
        if n in seen: return
        seen.add(n); [add(d) for d in DEP[n]]; out.append(F[n])
    for n in sorted(names): add(n)
    return '\n'.join(out)
