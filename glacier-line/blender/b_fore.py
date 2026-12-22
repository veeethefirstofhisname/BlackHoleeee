"""dry summer grass, green tufts, rosebay willowherb and yellow hawkbit for the foreground of the locomotive picture -> lib/fore.blend"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from scene import *; from mats import *
reset(); g=np.random.default_rng(5); C={n:bpy.data.collections.new(n) for n in('dry','green','fire','hawk')}
for c in C.values(): bpy.context.scene.collection.children.link(c)
def leafmat(name,ra,rough=.5,tr=.35):
    m,t=material(name); a=t('Attribute',attribute_name='c').outputs['Fac']; r=t('ObjectInfo').outputs['Random']; c=t.ramp(a,ra); c=t('HueSaturation',{'Hue':t.math('ADD',.488,t.math('MULTIPLY',r,.024)),'Saturation':t.math('ADD',.85,t.math('MULTIPLY',r,.25)),'Value':t.math('ADD',.80,t.math('MULTIPLY',r,.40)),'Color':c}).outputs[0]; t.surf(t('MixShader',{0:tr,1:t('BsdfPrincipled',{'Base Color':c,'Roughness':rough,'Specular IOR Level':.35}),2:t('BsdfTranslucent',{'Color':t.mix(1,c,(1.2,1.25,.75),'MULTIPLY')})})); return m
DRY=leafmat('fg_dry',[(0,(.085,.115,.022)),(.30,(.230,.215,.060)),(.62,(.420,.320,.130)),(1,(.560,.440,.230))]); GRN=leafmat('fg_green',[(0,(.030,.075,.010)),(.5,(.075,.150,.022)),(1,(.170,.230,.050))],.42); PUR=leafmat('fg_fire',[(0,(.360,.050,.300)),(.6,(.520,.110,.430)),(1,(.640,.230,.560))],.55,.45); YEL=leafmat('fg_yellow',[(0,(.620,.340,.010)),(1,(.800,.560,.020))],.5,.4); STM=leafmat('fg_stem',[(0,(.120,.030,.030)),(1,(.150,.160,.040))],.5,.1)
class M:
    def __init__(s): s.v=[];s.f=[];s.c=[];s.m=[];s.n=0
    def add(s,v,f,c,m): v=np.asarray(v,float).reshape(-1,3); f=np.asarray(f,int); s.v.append(v); s.f.append(f+s.n); s.c.append(np.broadcast_to(np.asarray(c,float),len(v))); s.m.append(np.full(len(f),m)); s.n+=len(v)
    def out(s,name,mats,coll): return mesh(name,np.concatenate(s.v),np.concatenate(s.f),mats=mats,mi=np.concatenate(s.m),attrs={'c':np.concatenate(s.c).astype(np.float32)},coll=coll)
def blade(K,b,az,L,w,lean,curl,c0,c1,m=0,n=6,tw=.0):
    """flat blade rising from b, bending over in direction az"""
    t=np.linspace(0,1,n); th=lean+curl*t**1.4; ds=L/(n-1); r=np.r_[0,np.cumsum(np.sin((th[1:]+th[:-1])/2)*ds)]; z=np.r_[0,np.cumsum(np.cos((th[1:]+th[:-1])/2)*ds)]; p=b+np.stack([r*np.cos(az),r*np.sin(az),z],1); a=az+np.pi/2+tw*t; sd=np.stack([np.cos(a),np.sin(a),np.zeros(n)],1); W=w*np.minimum(1,(1-t)*2.6+.04)*(.65+.35*np.minimum(1,t*5)); v=np.stack([p-sd*W[:,None]/2,p+sd*W[:,None]/2],1).reshape(-1,3); i=np.arange(n-1)*2; K.add(v,np.stack([i,i+1,i+3,i+2],1),np.repeat(c0+(c1-c0)*t,2),m); return p,th
def ell(K,c,d,l,w,col,m,k=4):
    d=np.asarray(d,float); d/=np.linalg.norm(d)+1e-9; u=np.cross(d,[.3,.5,.81]); u/=np.linalg.norm(u); q=np.cross(d,u); a=np.arange(k)*2*np.pi/k; R=np.cos(a)[:,None]*u+np.sin(a)[:,None]*q; v=np.concatenate([[c-d*l/2],c-d*l*.12+R*w/2,[c+d*l/2]]); f=[(0,1+(j+1)%k,1+j,1+j) for j in range(k)]+[(k+1,1+j,1+(j+1)%k,1+(j+1)%k) for j in range(k)]; K.add(v,f,col,m)
def stalk(K,b,az,H,lean,col,m,r=.0016,n=8):
    t=np.linspace(0,1,n); th=lean*t**1.5; ds=H/(n-1); rr=np.r_[0,np.cumsum(np.sin(th[1:])*ds)]; z=np.r_[0,np.cumsum(np.cos(th[1:])*ds)]; p=b+np.stack([rr*np.cos(az),rr*np.sin(az),z],1); k=3; a=np.arange(k)*2*np.pi/k; w=r*(1.25-.75*t); v=(p[:,None]+np.stack([np.cos(a),np.sin(a),np.zeros(k)],1)[None]*w[:,None,None]).reshape(-1,3); i=np.arange((n-1)*k); y,x=divmod(i,k); K.add(v,np.stack([y*k+x,y*k+(x+1)%k,(y+1)*k+(x+1)%k,(y+1)*k+x],1),col,m); return p
# tufts of dry grass with seed heads
for s in range(6):
    K=M()
    for j in range(int(g.integers(170,230))):
        r=.17*np.sqrt(g.random()); a=g.uniform(0,6.283); b=np.array([r*np.cos(a),r*np.sin(a),-.01]); az=a+g.normal(0,.7); q=np.clip(g.normal(.58,.24),0,1); blade(K,b,az,g.uniform(.16,.46),g.uniform(.0030,.0058),abs(g.normal(.10,.12)),g.uniform(.35,1.75),q*.55,min(1,q*1.15),0,7,g.normal(0,.9))
    for j in range(int(g.integers(13,24))):
        r=.14*np.sqrt(g.random()); a=g.uniform(0,6.283); H=g.uniform(.38,.74); q=g.uniform(.6,1.); p=stalk(K,np.array([r*np.cos(a),r*np.sin(a),0]),a+g.normal(0,.8),H,g.uniform(.10,.55),q,0); d=p[-1]-p[-2]; d/=np.linalg.norm(d); n=int(g.integers(12,24)); L=g.uniform(.055,.115)
        for i in range(n): u=i/n; e=g.normal(0,1,3); e-=d*(e@d); e/=np.linalg.norm(e); ell(K,p[-1]-d*L*(.25-u)+e*(.0035+.006*np.sin(np.pi*min(1,u*1.1))),d+e*.45,.0085,.0030,q*.95+g.normal(0,.05),0,3)
    K.out(f'dry{s}',[DRY],C['dry'])
for s in range(5):
    K=M()
    for j in range(int(g.integers(150,210))):
        r=.14*np.sqrt(g.random()); a=g.uniform(0,6.283); b=np.array([r*np.cos(a),r*np.sin(a),-.01]); q=np.clip(g.normal(.5,.22),0,1); blade(K,b,a+g.normal(0,.7),g.uniform(.14,.40),g.uniform(.0040,.0078),abs(g.normal(.10,.12)),g.uniform(.4,1.6),q*.5,q,0,7,g.normal(0,.9))
    K.out(f'gre{s}',[GRN],C['green'])
# rosebay willowherb
def petal(K,c,n,az,l,w,col,m):
    n=n/np.linalg.norm(n); u=np.cross(n,[.2,.1,.97]); u/=np.linalg.norm(u)+1e-9; v=np.cross(n,u); d=np.cos(az)*u+np.sin(az)*v; sd=np.cross(n,d); K.add([c,c+d*l*.55-sd*w/2+n*l*.12,c+d*l+n*l*.05,c+d*l*.55+sd*w/2+n*l*.12],[(0,1,2,3)],[col*.6,col,col,col],m)
for s in range(5):
    K=M(); 
    for j in range(int(g.integers(2,5))):
        a=g.uniform(0,6.283); H=g.uniform(.62,1.02); b=np.array([.07*np.cos(a),.07*np.sin(a),0]); p=stalk(K,b,g.uniform(0,6.283),H,g.uniform(.04,.22),.4,0,.0032,14); P=lambda t:np.array([np.interp(t,np.linspace(0,1,14),p[:,i]) for i in range(3)])
        for i in range(46): t=.10+.56*i/46; az=i*2.4+g.normal(0,.2); blade(K,P(t),az,g.uniform(.055,.105)*(1.15-.5*t),.0125,g.uniform(.75,1.1),g.uniform(.2,.8),.25,.65,1,5,g.normal(0,.3))
        for i in range(44):
            t=.64+.30*i/44; az=i*2.4; o=np.array([np.cos(az),np.sin(az),.25]); q=P(t); c=q+o*.024*(1.25-t*.6); K.add([q,q+[0,0,.0012],c+[0,0,.0012],c],[(0,1,2,3)],.3,0); e=g.uniform(.0095,.0125)*(1.35-.7*(t-.64)/.3)
            for k in range(4): petal(K,c,o+g.normal(0,.12,3),k*np.pi/2+.3,e,e*.95,g.uniform(.35,1.),2)
        for i in range(26): t=.94+.075*i/26; az=i*2.4; o=np.array([np.cos(az),np.sin(az),.9-1.2*(1-i/26)]); q=P(min(t,1.))+[0,0,max(0,t-1)*H]; ell(K,q+o*.009*(1.1-i/30),o,.0095,.0032,.1,2,3)
    K.out(f'fire{s}',[STM,GRN,PUR],C['fire'])
for s in range(4):
    K=M()
    for i in range(9): blade(K,np.zeros(3),i*2.4,g.uniform(.05,.10),.014,1.05,.5,.3,.7,1,5)
    for j in range(int(g.integers(2,5))):
        p=stalk(K,np.zeros(3),g.uniform(0,6.283),g.uniform(.16,.30),g.uniform(.1,.5),.9,0,.0013); n=p[-1]-p[-2]; n/=np.linalg.norm(n)
        for ring,(l,k) in enumerate(((.0145,15),(.0105,12),(.006,8))):
            for i in range(k): petal(K,p[-1]+n*.0016*ring,n+g.normal(0,.10,3),i*6.283/k+ring*.3,l*g.uniform(.9,1.1),.0042,g.uniform(.4,1),2)
    K.out(f'hawk{s}',[STM,GRN,YEL],C['hawk'])
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/fore.blend'); print('SAVED fore',{n:[len(o.data.vertices) for o in c.objects] for n,c in C.items()})
if 'test' in args():
    cycles(1300,500,24,threads=4); daylight(az=160,el=37,view=90); m,t=material('soil'); t.surf(t('BsdfPrincipled',{'Base Color':(.10,.08,.05,1),'Roughness':1.})); bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(m)
    x=-1.6
    for n in('dry','green','fire','hawk'):
        for o in list(C[n].objects)[:3]: o.location=(x,0,0); x+=.34 if n!='hawk' else .22
    bpy.context.scene.view_settings.exposure=.4; camera((.1,-2.6,.75),(.1,0,.42),fov=62); render(OUT+'fore.jpg')
