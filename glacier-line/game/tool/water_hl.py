"""moving water, written by hand (everything else is translated from Blender): the texts for Unreal's Custom nodes, the same ones the viewer runs.
Shading model in Unreal: Single Layer Water. Scatter and Absorb are per metre (Unreal wants them per centimetre: x 0.01). Lift goes into World Position Offset.
Inputs as for all other materials (centimetres, Unreal axes) plus Time in seconds. Layers of the meshes: UV0 = metres along and across the current, UV2 = foam, depth, UV3 = speed, how much lake"""
COMMON='''float2 q=float2(UV0.x,1.0-UV0.y);float foam=UV2.x,dep=UV2.y,spd=UV3.x,lake=UV3.y;
'''
DRIFT='''// two copies of the pattern drift with the current and fade in turn, each place at its own moment: nobody sees them start again
float life=1.15,go=Time/life+T_foam.SampleLevel(SS,q/32.0,0.0).a*1.7;float p0=frac(go),p1=frac(go+0.5);float w1=abs(2.0*p0-1.0),w0=1.0-w1;
float2 a0=q-float2(spd*life*(p0-0.5),0.0),a1=q-float2(spd*life*(p1-0.5),0.0)+float2(3.37,1.91);
'''
STREAM='SamplerState SS=%s;\n'+COMMON+'''float dist=length(WR)*0.01,pix=dist*PixelAngle;float3 N0=normalize(WN),T0=normalize(TW-N0*dot(TW,N0)),B0=cross(N0,T0);B0*=dot(B0,BW)<0.0?-1.0:1.0;
'''+DRIFT+'''float2 ka=float2(0.6,1.0)/6.4,kb=float2(2.1,2.7)/6.4;
float4 fa=T_foam.Sample(SS,a0*ka),fb=T_foam.Sample(SS,a1*ka),fc=T_foam.Sample(SS,a0*kb+0.37),fd=T_foam.Sample(SS,a1*kb+0.37);
float4 ra=T_relief.Sample(SS,a0*ka)-0.5,rb=T_relief.Sample(SS,a1*ka)-0.5,rc=T_relief.Sample(SS,a0*kb+0.37)-0.5,rd=T_relief.Sample(SS,a1*kb+0.37)-0.5;
// how much of the surface is white, and where: the pattern is a rank, so a share of 0.3 covers three tenths
float cov=saturate(foam*1.10-0.09+0.16*smoothstep(0.10,0.02,dep)*saturate(spd*0.8)),soft=lerp(0.075,0.55,saturate(pix/0.12)),k=1.0-cov;
float r0=fa.r*0.66+fc.r*0.34,r1=fb.r*0.66+fd.r*0.34;float F=smoothstep(k-soft,k+soft,r0)*w0+smoothstep(k-soft,k+soft,r1)*w1;F=lerp(saturate((F-0.10)/0.75),cov,saturate(pix/0.5))*saturate(cov*14.0);
float bub=(fa.g*0.45+fc.g*0.55)*w0+(fb.g*0.45+fd.g*0.55)*w1,mix_=1.0/sqrt(w0*w0+w1*w1);
// slopes: glassy where the water is slow, rough where it runs and breaks
float2 chop=((ra.zw*w0+rb.zw*w1)*float2(0.6,1.0)+0.6*(rc.zw*w0+rd.zw*w1)*float2(0.8,1.0))*3.0*mix_;float2 crust=((ra.xy*w0+rb.xy*w1)*float2(0.6,1.0)+0.8*(rc.xy*w0+rd.xy*w1)*float2(0.8,1.0))*3.0*mix_;
float amp=lerp(0.09,0.62,saturate(spd*0.20+foam*0.75))*saturate(dep*7.0+0.12);float2 s=chop*amp*(1.0-0.45*F)+crust*F*0.9;
NormalWS=normalize(N0-T0*s.x-B0*s.y);
Roughness=lerp(0.05+0.16*saturate(pix/0.10)*amp,0.62,F);Specular=lerp(0.255,0.30,F);Opacity=F*(0.80+0.20*bub);
// glacier water: a little rock flour makes it green, air makes it milky
float air=saturate(foam*1.3-0.12);Scatter=lerp(float3(0.014,0.060,0.052),float3(0.010,0.095,0.100),lake)+air*float3(0.55,0.72,0.72);Absorb=lerp(float3(0.40,0.120,0.135),float3(0.50,0.190,0.175),lake);
return lerp(float3(0.36,0.46,0.47),float3(0.86,0.90,0.91),saturate(bub*0.70+F*0.42));'''
LIFT='SamplerState SS=%s;\n'+COMMON+DRIFT+'''float2 ka=float2(0.6,1.0)/6.4;float h=(T_foam.SampleLevel(SS,a0*ka,4.0).b-0.5)*w0+(T_foam.SampleLevel(SS,a1*ka,4.0).b-0.5)*w1;
return float3(0,0,h*(1.6+13.0*saturate(foam))*saturate(dep*4.0)*saturate(spd*0.8+0.1));'''          # centimetres
LAKE='SamplerState SS=%s;\n'+'''float2 p=WP.xy*float2(0.01,-0.01);float3 VR=WR*float3(0.01,-0.01,0.01);float dist=length(VR),pix=dist*PixelAngle/max(abs(VR.z)/max(dist,0.001),0.05);float3 Vw=-VR/max(dist,0.001);
// lanes of wind: long soft patches where the water is smoother or rougher
float2 wp=float2(p.x*0.966+p.y*0.259,-p.x*0.259+p.y*0.966);float g=T_foam.Sample(SS,wp/float2(2600.0,760.0)).a*0.60+T_foam.Sample(SS,wp/float2(420.0,88.0)+0.31).a*0.40;g=smoothstep(0.30,0.70,g);float wind=lerp(0.38,1.25,g);
// one loop of real waves in four sizes; four times as long runs half as fast
float4 L=float4(1.9,6.4,21.0,67.0),A=float4(0.0,0.42,-0.31,0.17),W=float4(0.036,0.050,0.044,0.026);float2 s=0;float lost=0;
for(int i=0;i<4;i++){float c=cos(A[i]),d=sin(A[i]);float2 u=float2(wp.x*c+wp.y*d,-wp.x*d+wp.y*c)/L[i];float2 v=(V_wave.Sample(SS,float3(u,Time/(6.4*sqrt(L[i]/6.4)))).rg-0.5)*9.0;s+=float2(v.x*c-v.y*d,v.x*d+v.y*c)*W[i];float fu=saturate(log2(max(pix*256.0/L[i],1.0))/6.0);lost+=W[i]*W[i]*fu;}
s*=wind;lost*=wind*wind;s=float2(s.x*0.966-s.y*0.259,s.x*0.259+s.y*0.966);
// what is smaller than a pixel counts as roughness, and at a low angle one sees mostly the sides that lean towards the eye
s-=Vw.xy*sqrt(lost)*0.9;NormalWS=normalize(float3(-s.x,-s.y,1.0))*float3(1,-1,1);Roughness=clamp(pow(2.0*lost,0.25),0.03,0.42);Specular=0.255;Opacity=0.0;
Scatter=float3(0.010,0.095,0.100);Absorb=float3(0.50,0.190,0.175);
return float3(0.5,0.6,0.6);'''
# waves and foam behind boats and swimmers: core/gl_wake.h reckons them around the eye, T_wake brings them (x, y: how steep to the east and to the north, z: metres, w: foam 0..1). The square is WakeSide metres wide and closes like a ring.
# WakeAt: middle of the square in metres of the rules, and 1 / (half width of the part that lives); 0: there is no wake
WAKE_AT='float2 wq=abs(p-WakeAt.xy)*WakeAt.z;float wf=WakeAt.z>0.0?saturate((1.0-max(wq.x,wq.y))*8.0):0.0;'
WAKE=WAKE_AT+'''float4 wk=T_wake.Sample(SS,p/WakeSide)*wf;float wt=saturate(1.4-pix*1.2),wh=saturate(wk.w*2.5);
// where a boat went by the wind has no ripples for a while, but the water boils, and the foam swirls with it
float2 wb=V_wave.Sample(SS,float3(p*0.61,Time*0.31)).rg-0.5,wo=p+(V_wave.Sample(SS,float3(p*0.21,Time*0.23)).rg-0.5)*1.3*wh+wb*0.25*wh;
float4 f1=T_foam.Sample(SS,wo/4.3+0.21),f2=T_foam.Sample(SS,wo/1.45),f3=T_foam.Sample(SS,wo/0.52+0.6),r2=T_relief.Sample(SS,wo/1.45)-0.5,r3=T_relief.Sample(SS,wo/0.52+0.6)-0.5;
// fresh foam is nearly closed, older foam opens into lace: the pattern is a rank, so 0.3 covers three tenths. thick: how much foam lies there, bub: its bubbles
float wc=saturate(wk.w*1.08),ws=lerp(0.20,0.5,saturate(pix/0.2)),wr=saturate((f1.r*0.40+f2.r*0.34+f3.r*0.26-0.19)/0.62),thick=smoothstep(1.0-wc-ws,1.0-wc+ws,wr)*saturate(wc*9.0),bub=f2.g*0.35+f3.g*0.65,far=saturate(pix/0.6);
float wfoam=lerp(saturate(thick*1.5)*(0.45+0.35*thick+0.30*bub),wc*0.62,far);
s=s*(1.0-0.6*wh)+wk.xy*wt+(wb*1.5*wh+(r2.xy*1.3+r3.xy*1.6)*thick)*saturate(1.2-pix*3.0);lost+=dot(wk.xy,wk.xy)*(1.0-wt*wt)+0.10*thick*saturate(pix*3.0-0.2);
'''
def with_wake(t):
    """the text of the lake, with the wake in it. The game's own text already has foam on the crests of a storm, then both come together"""
    storm='Roughness=lerp(Roughness,0.6,foam);'; tone='lerp(float3(0.36,0.47,0.48),float3(0.84,0.88,0.89),saturate(thick*0.55+bub*0.60))'
    more=[(storm,'foam=max(foam,wfoam);'+storm),('return float3(0.80,0.86,0.87);','return lerp(float3(0.80,0.86,0.87),%s,saturate(wfoam*20.0));'%tone)] if storm in t else [('Specular=0.255;Opacity=0.0;','Roughness=lerp(Roughness,0.6,wfoam);Specular=0.255;Opacity=wfoam;'),('return float3(0.5,0.6,0.6);','return %s;'%tone)]
    for a,b in(('s-=Vw.xy*sqrt(lost)*0.9;',WAKE+'s-=Vw.xy*sqrt(lost)*0.9;'),('Absorb=float3(0.50,0.190,0.175);','Absorb=float3(0.50,0.190,0.175);Scatter+=wk.w*(0.25+0.75*wk.w)*float3(0.42,0.58,0.58);'),*more): assert t.count(a)==1,a; t=t.replace(a,b)
    return t
WAKE_TEX=['T_relief','T_wake']            # what it needs besides the pictures of the lake
FALL='SamplerState SS=%s;\n'+'''float2 q=float2(UV0.x,1.0-UV0.y);float edge=UV1.x,fade=UV1.y,dens=UV2.x,spd=UV2.y,age=UV3.x,open_=UV3.y;float pix=length(WR)*0.01*PixelAngle;
// the picture lies along the time of the fall in seconds: with Time it runs down exactly as fast as falling water, slow at the lip and fast at the foot
float4 A=T_fall.Sample(SS,float2(q.x/1.6,(q.y-Time)/1.2)),B=T_fall.Sample(SS,float2(q.x/0.93+0.37,(q.y-Time*0.98)/1.9+0.21));
float torn=smoothstep(0.05,0.9,age),pulse=0.45+1.1*(A.a*0.5+B.a*0.5),cov=saturate(lerp(0.80,(0.13+0.42*dens)*pulse,torn)*lerp(1.0,edge,0.35+0.65*torn)),r=A.r*0.62+B.r*0.38,soft=lerp(0.07,0.42,saturate(pix/0.04));
Opacity=lerp(smoothstep(1.0-cov-soft,1.0-cov+soft,r),cov,saturate(pix/0.12)*0.7)*fade*saturate(edge*5.0);
float3 N0=normalize(WN),T0=normalize(TW-N0*dot(TW,N0));NormalWS=normalize(N0-T0*((A.b-0.5)*1.7+(B.b-0.5)*0.9));Roughness=lerp(0.18,0.55,torn);Specular=0.28;
float w=saturate(0.10+(A.g*0.55+B.g*0.45)*(0.55+0.55*torn))*lerp(0.45,1.0,open_);float3 c=lerp(float3(0.16,0.25,0.27),float3(0.86,0.90,0.92),w)*lerp(0.55,1.0,open_);Through=c*0.5;return c;'''
# spray: cards that turn to the eye, rise, spread and fade. Corner of the card in UV0; CR, CU: right and up of the camera; Near: centimetres to what stands behind
PUFF='''float rnd=frac(sin(dot(floor(OP.xy),float2(0.0129,0.0782)))*43.7),t=frac(Time/(UV2.y*(0.8+0.4*rnd))+UV2.x+rnd);
'''
MIST='SamplerState SS=%s;\n'+PUFF+'''float4 a=T_puff.Sample(SS,UV0);float k=UV3.y;float v=k<0.5?a.r:k<1.5?a.g:k<2.5?a.b:a.a;Opacity=v*pow(saturate(sin(3.14159*sqrt(t))),1.3)*0.34*saturate(Near/70.0)*saturate(length(WR)/250.0-0.2);return float3(0.86,0.90,0.93);'''
RISE=PUFF+'''float s=1.0/max(length(MX),0.0001),g=UV3.x,w=s*g*(70.0+190.0*sqrt(t));float2 c=float2(UV0.x-0.5,0.5-UV0.y);float an=rnd*6.283+UV3.y*2.1+(rnd-0.5)*1.4*t;c=float2(c.x*cos(an)-c.y*sin(an),c.x*sin(an)+c.y*cos(an));
float3 p=OP+float3(-62.0,44.0,0.0)*t*UV2.y*(0.5+0.5*rnd)*s+float3((frac(rnd*7.3+UV3.y*0.31)-0.5)*90.0,(frac(rnd*3.9+UV3.y*0.57)-0.5)*90.0,(70.0*t-34.0*t*t)*UV2.y*0.55)*s;return p+CR*c.x*w+CU*c.y*w-WP;'''
OUT=[('Roughness',1),('Specular',1),('Opacity',1),('NormalWS',3),('Scatter',3),('Absorb',3)]
class Own:
    """looks like a translated material for the viewer and for the list of materials"""
    def __init__(s,name,text,raw,tex,lift=None,out=None): s.name,s.text,s.raw,s.tex,s.lift,s.out=name,text,raw,tex,lift,out or OUT; s.m=[('water_game',name,'')]; s.par={}; s.S=dict(alpha='1.0')
    def node(s,sampler): return s.text.replace('SamplerState SS=%s','SamplerState SS='+sampler),s.raw,[],s.tex,s.out
PIC=dict(T_wake='water_wake.png',T_fall='water_fall.png',T_puff='water_puff.png',T_foam='water_foam.png',T_relief='water_relief.png',V_wave='water_wave.npz')
ALL={m.name:m for m in(Own('stream_game',STREAM,['WR','WN','TW','BW','PixelAngle','UV0','UV2','UV3','Time'],['T_foam','T_relief'],(LIFT,['UV0','UV2','UV3','Time'],['T_foam'])),Own('lake_game',LAKE,['WP','WR','PixelAngle','Time'],['T_foam','V_wave']),
    Own('fall_game',FALL,['WR','WN','TW','PixelAngle','UV0','UV1','UV2','UV3','Time'],['T_fall'],None,[('Roughness',1),('Specular',1),('Opacity',1),('NormalWS',3),('Through',3)]),Own('mist_game',MIST,['WR','OP','UV0','UV2','UV3','Time','Near'],['T_puff'],(RISE,['WP','OP','MX','CR','CU','UV0','UV2','UV3','Time'],[]),[('Opacity',1)]))}
