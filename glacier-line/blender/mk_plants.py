"""plants for the ground: meadow grass, bushes and small broadleaf trees grown here, ferns, flowers and stones from scans"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from mats import *
import glob
reset(); C={}
def col(n): C[n]=bpy.data.collections.new(n); bpy.context.scene.collection.children.link(C[n]); return C[n]
# ------------------------------------------------------------ materials
def blade_mat(name,dry=0.):
    m,t=material(name); h=t('Attribute',attribute_name='h').outputs['Fac']; r=t('Attribute',attribute_name='rnd').outputs['Fac']; oi=t('ObjectInfo').outputs['Random']; P=t('NewGeometry').outputs['Position']
    a=t.ramp(r,[(0,(.055,.105,.018)),(.35,(.085,.150,.026)),(.62,(.135,.185,.036)),(.80,(.205,.215,.058)),(.90,(.34,.29,.12)),(1,(.46,.37,.19))]); a=t.mix(t.math('POWER',h,1.3),t.mix(1,a,(.55,.62,.62),'MULTIPLY'),t.mix(1,a,(1.42,1.30,1.06),'MULTIPLY'))
    big=t('TexNoise',{'Vector':P,'Scale':.11,'Detail':4.}).outputs[0]; a=t.mix(1,a,t.ramp(big,[(.32,(.78,.92,.76)),(.5,(1,1,1)),(.68,(1.30,1.14,.90))]),'MULTIPLY'); a=t.mix(1,a,t.mix(oi,(.84,.90,.84),(1.18,1.10,1.02)),'MULTIPLY')
    b=t('BsdfPrincipled',{'Base Color':a,'Roughness':.48,'Specular IOR Level':.35}); tr=t('BsdfTranslucent',{'Color':t.mix(1,a,(1.25,1.25,.70),'MULTIPLY')}); t.surf(t('MixShader',{0:.38,1:b,2:tr})); return m
def leaf_mat(name,cols):
    m,t=material(name); r=t('Attribute',attribute_name='rnd').outputs['Fac']; oi=t('ObjectInfo').outputs['Random']; a=t.ramp(r,cols); a=t.mix(1,a,t.ramp(oi,[(0,(.78,.92,.80)),(.4,(1,1,1)),(.75,(1.28,1.14,.86)),(1,(.95,.80,.60))]),'MULTIPLY'); bf=t('NewGeometry').outputs['Backfacing']; a2=t.mix(bf,a,t.mix(.35,a,(.30,.36,.20)))
    b=t('BsdfPrincipled',{'Base Color':a2,'Roughness':.42,'Specular IOR Level':.42}); tr=t('BsdfTranslucent',{'Color':t.mix(1,a,(1.35,1.45,.62),'MULTIPLY')}); t.surf(t('MixShader',{0:.42,1:b,2:tr})); return m
def bark_mat(name,c0,c1):
    m,t=material(name); P=t('TexCoord').outputs['Object']; n=noise(t,t('Mapping',{0:P,3:(9,9,2.2)}),1.,6.,.6); t.surf(t('BsdfPrincipled',{'Base Color':t.mix(n,c0,c1),'Roughness':.9,'Normal':t('Bump',{'Height':n,'Strength':.6,'Distance':.02})})); return m
# ------------------------------------------------------------ grass
def grass(name,n,rad,hm,w,seed,coll,mat,stalks=0,sp=.35,lv=4):
    g=np.random.default_rng(seed); r=rad*np.sqrt(g.random(n)); a=g.uniform(0,6.283,n); clump=g.normal(0,.05,(n,2)); x0=np.stack([r*np.cos(a),r*np.sin(a)],1)+clump
    h=hm*np.exp(g.normal(0,sp,n)); d=g.uniform(0,6.283,n); bend=g.uniform(.15,.95,n)*h; w_=w*g.uniform(.6,1.25,n)*np.clip(h/hm,.6,1.5); tw=g.uniform(0,6.283,n); s=np.linspace(0,1,lv)
    dirv=np.stack([np.cos(d),np.sin(d)],1); sd=np.stack([np.cos(tw),np.sin(tw)],1); V=np.zeros((n,lv,2,3)); 
    for i,q in enumerate(s):
        c=x0+dirv*(bend*q**2)[:,None]; z=h*(q-.30*(bend/h)*q**2.2); ww=w_*(1-q**1.6)*.5+.0002
        for j,sg in enumerate((-1,1)): V[:,i,j,:2]=c+sd*(sg*ww)[:,None]; V[:,i,j,2]=z-.015
    v=V.reshape(-1,3); base=np.arange(n)[:,None]*lv*2; f=np.concatenate([base+np.array([[2*i,2*i+1,2*i+3,2*i+2]]) for i in range(lv-1)]); hh=np.broadcast_to(s[None,:,None],(n,lv,2)).reshape(-1); rn=np.repeat(np.clip(g.normal(.42,.22,n),0,.88),lv*2)
    if stalks:
        SV=[];SF=[];SH=[];SR=[];k=len(v)
        for i in range(stalks):
            rr=rad*np.sqrt(g.random()); a_=g.uniform(0,6.28); p=np.array([rr*np.cos(a_),rr*np.sin(a_)]); H=hm*g.uniform(1.7,2.7); b_=g.uniform(0,6.28); bd=g.uniform(.05,.22)*H; zz=np.linspace(0,1,6)
            for ang in (0,1.57):
                q=np.array([[*(p+np.array([np.cos(b_),np.sin(b_)])*bd*u**2+np.array([np.cos(ang),np.sin(ang)])*sg*.0011*(w/.004)),H*u] for u in zz for sg in(-1,1)]); SV.append(q); SF+= [[k+2*j,k+2*j+1,k+2*j+3,k+2*j+2] for j in range(5)]; SH+=[.75]*12; SR+=[.93+.05*g.random()]*12; k+=12
            for u in np.linspace(.74,1.03,16):          # seed head
                c=np.array([*(p+np.array([np.cos(b_),np.sin(b_)])*bd*u**2),H*u]); e=g.normal(0,1,3); e[2]=abs(e[2])+1.2; e/=np.linalg.norm(e); o_=np.cross(e,g.normal(0,1,3)); o_/=np.linalg.norm(o_); L=.022*(1.25-u*.6)*(w/.004)**.5; q=np.array([c,c+e*L*.5+o_*L*.16,c+e*L,c+e*L*.5-o_*L*.16]); SV.append(q); SF.append([k,k+1,k+2,k+3]); SH+=[.9]*4; SR+=[.90+.1*g.random()]*4; k+=4
        v=np.concatenate([v]+SV); f=np.concatenate([f,np.array(SF)]); hh=np.r_[hh,SH]; rn=np.r_[rn,SR]
    return mesh(name,v,f,mat=mat,attrs={'h':hh,'rnd':rn},coll=coll)
GM=blade_mat('blade'); c=col('grass')
for i in range(5): grass(f'gr{i}',520,.62,[.17,.23,.20,.27,.14][i],.0046,11+i,c,GM,stalks=[3,9,5,14,2][i])
c=col('grass_far')
for i in range(4): grass(f'gf{i}',230,.85,[.24,.30,.20,.27][i],.0135,31+i,c,GM,stalks=[2,8,0,5][i],lv=3)
# ------------------------------------------------------------ bushes and small trees
def woody(name,seed,H,spread,stems,leaves,leaf,coll,mats,levels=3,trunk=0.,droop=0.):
    g=np.random.default_rng(seed); seg=[]            # p0,p1,r0,r1,level
    def grow(p,d,L,r,lv):
        n=max(int(L/(.30 if trunk and lv==0 else .18)),3); q=p.copy(); dd=d/np.linalg.norm(d); st=L/n; pts=[q.copy()]; wob=.045 if trunk and lv==0 else .13
        for i in range(n):
            dd=dd+g.normal(0,wob,3)+np.array([0,0,(.05 if lv==0 else .035)-droop*lv*.04]); dd/=np.linalg.norm(dd); q=q+dd*st; pts.append(q.copy()); seg.append((pts[-2],q.copy(),r*(1-i/n*.75),r*(1-(i+1)/n*.75),lv,dd.copy()))
        if lv<levels-1:
            k=int(g.integers(17,23)) if trunk and lv==0 else (int(g.integers(5,8)) if lv==0 or trunk else int(g.integers(4,6)))
            for j in range(k):
                if trunk and lv==0: u=trunk+(1-trunk)*(j+g.random())/k; s_=(u-trunk)/(1-trunk); prof=(np.sin(np.pi*(.12+.80*s_))**.8)*.40
                else: u=g.uniform(.25,1.)
                i=min(int(u*n),n-1); a=g.normal(0,1,3); b=pts[i+1]-pts[i]; b/=np.linalg.norm(b); a-=b*(a@b); a/=np.linalg.norm(a)
                if trunk and lv==0: az=j*2.4+g.normal(0,.3); a=np.array([np.cos(az),np.sin(az),0]); grow(pts[i],a+b*g.uniform(.35,.85),L*prof*g.uniform(.8,1.15),r*.32,1)
                else: grow(pts[i],b*g.uniform(.45,.9)+a*g.uniform(.6,1.),L*g.uniform(.38,.62)*(1.15-u*.45),r*.45,lv+1)
    if trunk: grow(np.zeros(3),np.array([g.normal(0,.04),g.normal(0,.04),1.]),H*.95,.013*H,0)
    else:
        for i in range(stems): a=6.283*i/stems+g.normal(0,.3); s=g.uniform(.25,1.)*spread; grow(np.array([.06*np.cos(a),.06*np.sin(a),-.05]),np.array([np.cos(a)*s,np.sin(a)*s,1.]),H*g.uniform(.65,1.05),.010*H+.004,0)
    # wood
    V=[];F=[];k=0
    for p0,p1,r0,r1,lv,d in seg:
        if lv==levels-1 and r0<.004: continue
        a=np.cross(d,[.3,.5,.8]); a/=np.linalg.norm(a); b=np.cross(d,a); m=5 if lv==0 else 3; an=np.arange(m)*6.283/m; ring=np.cos(an)[:,None]*a+np.sin(an)[:,None]*b; V.append(np.r_[p0+ring*r0,p1+ring*r1]); F+=[[k+i,k+(i+1)%m,k+m+(i+1)%m,k+m+i] for i in range(m)]; k+=2*m
    nw=len(F); wv=np.concatenate(V)
    tw=[s for s in seg if s[4]>=(levels-1 if not trunk else 2)] or seg; P0=np.array([s[0] for s in tw]); P1=np.array([s[1] for s in tw]); D=np.array([s[5] for s in tw]); ln=np.linalg.norm(P1-P0,axis=1); j=g.choice(len(tw),leaves,p=ln/ln.sum()); u=g.random(leaves)[:,None]; c0=P0[j]*(1-u)+P1[j]*u+g.normal(0,leaf*.35,(leaves,3))
    ctr=np.array([0,0,H*.45]); out_=c0-ctr; out_/=np.linalg.norm(out_,axis=1,keepdims=True)+1e-6; ax=D[j]*.5+g.normal(0,.55,(leaves,3))+out_*.35; ax[:,2]-=.15+droop*.4; ax/=np.linalg.norm(ax,axis=1,keepdims=True); nr=g.normal(0,.45,(leaves,3))+np.array([0,0,.95])+out_*.45; sd=np.cross(ax,nr); sd/=np.linalg.norm(sd,axis=1,keepdims=True); nr=np.cross(sd,ax); L=leaf*g.uniform(.6,1.2,leaves)[:,None]; W=L*.33
    lv_=np.stack([c0,c0+ax*L*.38+sd*W+nr*L*.10,c0+ax*L*.72+sd*W*.72+nr*L*.05,c0+ax*L-nr*L*.10,c0+ax*L*.72-sd*W*.72+nr*L*.05,c0+ax*L*.38-sd*W+nr*L*.10],1).reshape(-1,3); b=np.arange(leaves)[:,None]*6+len(wv); lf=np.concatenate([b+np.array([[0,1,2,3]]),b+np.array([[0,3,4,5]])])
    rn=np.r_[np.zeros(len(wv)),np.repeat(np.clip(g.normal(.5,.2,leaves)+(c0[:,2]/H-.5)*.25,0,1),6)]; o=mesh(name,np.concatenate([wv,lv_]),np.concatenate([np.array(F),lf]),mats=mats,mi=np.r_[np.zeros(nw,int),np.ones(len(lf),int)],attrs={'rnd':rn},coll=coll); print(name,len(lf),np.round(lv_.max(0)-lv_.min(0),1)); return o
BK=bark_mat('twig_bark',(.10,.075,.05),(.24,.19,.14)); BB=bark_mat('birch_bark',(.55,.53,.49),(.16,.14,.12))
L1=leaf_mat('leaf_hazel',[(0,(.045,.085,.014)),(.45,(.085,.150,.022)),(.75,(.150,.205,.032)),(1,(.27,.28,.055))]); L2=leaf_mat('leaf_birch',[(0,(.070,.115,.018)),(.45,(.130,.185,.028)),(.75,(.215,.245,.040)),(1,(.40,.34,.060))]); L3=leaf_mat('leaf_rose',[(0,(.040,.070,.018)),(.5,(.080,.120,.026)),(1,(.19,.20,.06))])
c=col('bush'); 
for i,(h,sp,st,n,lf,m) in enumerate([(1.5,.8,11,6500,.075,L1),(2.3,.6,10,9000,.085,L1),(.9,1.1,13,4200,.050,L3),(2.9,.45,9,10000,.080,L2),(1.2,1.0,14,6000,.045,L3),(.55,1.3,14,2600,.038,L3)]): woody(f'bu{i}',50+i,h,sp,st,n,lf,c,[BK,m])
c=col('broad')
for i,(h,n,lf,m,b,tr) in enumerate([(7.5,34000,.085,L2,BB,.20),(10.,46000,.090,L2,BB,.24),(6.0,30000,.100,L1,BK,.14),(9.,44000,.110,L1,BK,.18),(4.2,17000,.080,L2,BB,.12)]): woody(f'br{i}',80+i,h,0,1,n,lf,c,[b,m],levels=4,trunk=tr,droop=.5 if m is L2 else .15)
# ------------------------------------------------------------ scanned plants
def scan(coll,name,pat,n=99,tint=None):
    f=glob.glob(f'{A}models/{name}/**/*.blend',recursive=True)[0]
    with bpy.data.libraries.load(f) as (a,b): b.objects=[o for o in a.objects if pat(o)][:n]
    for o in b.objects:
        if o is None or o.type!='MESH': continue
        o.parent=None; o.location=(0,0,0); o.rotation_euler=(0,0,0); o.name=f'{name}:{o.name}'; coll.objects.link(o)
        for m in o.data.materials:
            if m is None or m.get('lit'): continue
            m['lit']=1; nt=m.node_tree; bs=[q for q in nt.nodes if q.type=='BSDF_PRINCIPLED']
            for q in bs:
                if tint and q.inputs['Base Color'].links:
                    t=NT.__new__(NT); t.t=nt; t.n=nt.nodes; s_=q.inputs['Base Color'].links[0].from_socket; h=t('HueSaturation',{'Hue':tint[0],'Saturation':tint[1],'Value':tint[2],'Color':s_}); nt.links.new(h.outputs[0],q.inputs['Base Color'])
lod0=lambda o:('LOD' not in o or 'LOD0' in o) and 'geo' not in o
scan(col('fern'),'fern_02',lod0,tint=(.5,1.,1.35))
c=col('herbs'); scan(c,'weed_plant_02',lod0,tint=(.5,1,1.2)); scan(c,'dandelion_01',lambda o:lod0(o) and o[-6] in 'cde'); scan(c,'celandine_01',lambda o:'LOD0' in o and 'geonodes' not in o)
c=col('flowers'); scan(c,'periwinkle_plant',lambda o:'LOD0' in o)
c=col('tall'); scan(c,'shrub_03',lod0); scan(c,'shrub_01',lambda o:'LOD0' in o and o[9] in 'abcd'); scan(c,'shrub_04',lod0)
c=col('stones')
for n,p in (('namaqualand_boulder_02','LOD1'),('namaqualand_boulder_03','LOD1'),('namaqualand_boulder_04','LOD1'),('namaqualand_boulder_05','LOD1'),('namaqualand_boulder_06','LOD1')): scan(c,n,lambda o,p=p:p in o,1,tint=(.5,.35,.85))
for n in ('rock_moss_set_01','rock_moss_set_02'): scan(c,n,lambda o:'LOD0' in o or 'LOD' not in o,13,tint=(.5,.8,1.25))
for k,cc in C.items(): print('COLL',k,[(o.name.split(':')[-1],len(o.data.vertices),np.round(max(o.dimensions),2)) for o in sorted(cc.objects,key=lambda o:o.name)])
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/plants.blend')
if 'test' in args():
    from scene import daylight
    cycles(1700,760,48,threads=4); daylight(az=150,el=40); m,t=material('soil'); t.surf(t('BsdfPrincipled',{'Base Color':(.05,.05,.025,1),'Roughness':1.})); bpy.ops.mesh.primitive_plane_add(size=300); bpy.context.object.data.materials.append(m)
    y=0
    for k,dy,sx in (('grass',0,1.6),('grass_far',2.2,2.),('herbs',-1.2,.5),('flowers',-1.9,.5),('fern',-1.9,1.1),('tall',-1.0,.55),('stones',5.5,2.6),('bush',9.5,3.4),('broad',17,6.5)):
        L=sorted(C[k].objects,key=lambda o:o.name); off={'flowers':-6,'herbs':-7,'tall':2.5,'fern':-1.2}.get(k,-len(L)*sx/2)
        for i,o in enumerate(L): o.location=(off+i*sx,dy,0)
    camera((0,-9.5,2.6),(0,4,1.6),fov=74); render(OUT+'plants1.jpg')
