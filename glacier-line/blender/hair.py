"""real strands that follow the combing painted on a hair mesh"""
from people import *
from PIL import Image
from scipy.ndimage import gaussian_filter,sobel
FL={}
def field(path):
    """direction of the hair in the picture (as doubled angle) and its opacity"""
    if path in FL: return FL[path]
    im=Image.open(path).convert('RGBA'); s=1024/max(im.size); im=im.resize((max(int(im.size[0]*s),8),max(int(im.size[1]*s),8)),Image.LANCZOS); a=np.asarray(im,np.float32)/255; al=a[...,3]; l=a[...,:3].mean(-1); l=l-gaussian_filter(l,9); gx,gy=sobel(l,1),sobel(l,0); w=gaussian_filter(al,2)>.4; gx,gy=gx*w,gy*w
    c=gaussian_filter(gx*gx-gy*gy,7); d=gaussian_filter(2*gx*gy,7); FL[path]=(-c,-d,al); return FL[path]     # rotated by 90 degrees: along the strand
def image_of(o):
    for m in o.data.materials:
        for n in (m.node_tree.nodes if m and m.node_tree else ()):
            if n.type=='TEX_IMAGE' and n.image and 'normal' not in n.image.filepath.lower() and 'bump' not in n.image.filepath.lower(): return bpy.path.abspath(n.image.filepath)
def surface(o,dg):
    e=o.evaluated_get(dg); me=e.to_mesh(); me.calc_loop_triangles(); n=len(me.vertices); v=np.empty(n*3,np.float32); me.vertices.foreach_get('co',v); nn=np.empty(n*3,np.float32); me.vertices.foreach_get('normal',nn); t=len(me.loop_triangles); T=np.empty(t*3,np.int32); me.loop_triangles.foreach_get('vertices',T); L=np.empty(t*3,np.int32); me.loop_triangles.foreach_get('loops',L); uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].uv.foreach_get('vector',uv); M=np.array(e.matrix_world); e.to_mesh_clear(); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]; return v,nn.reshape(-1,3),T.reshape(-1,3),uv.reshape(-1,2)[L].reshape(-1,3,2)
class Hairline:
    """how close a point on the hair is to where hair stops growing: found from the bare skin around it"""
    far=.014
    def __init__(s,o,dg,skin,path):
        from scipy.spatial import cKDTree
        g=np.random.default_rng(1); V,N,T,UV=surface(o,dg); al=field(path)[2]; H,W=al.shape
        def some(V,T,n): a=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1); t=g.choice(len(T),n,p=a/a.sum()); r=g.dirichlet((1,1,1),n); return t,r,(V[T[t]]*r[...,None]).sum(1)
        t,r,q=some(V,T,90000); p=(UV[t]*r[...,None]).sum(1); a=al[np.clip(((1-(p[:,1]%1))*H).astype(int),0,H-1),np.clip(((p[:,0]%1)*W).astype(int),0,W-1)]; hair=cKDTree(q[a>.5])
        me=skin.data; me.calc_loop_triangles(); S=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',S); S=S.reshape(-1,3); F=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',F); F=F.reshape(-1,3); c=S[F].mean(1); F=F[((c>V.min(0)-.06)&(c<V.max(0)+.06)).all(1)]
        q=some(S,F,90000)[2]; s.skin=cKDTree(q); s.bare=cKDTree(q[hair.query(q)[0]>s.far])
    def __call__(s,p,a,b):
        """0 at the hairline, 1 further in; hair that hangs free of the skin counts as further in"""
        f=lambda x:(lambda y:y*y*(3-2*y))(np.clip(x,0,1)); d=s.bare.query(p)[0]-s.far; w=1-f((s.skin.query(p)[0]-.007)/.006); return 1-w*(1-f((d-a)/(b-a)))
    def soften(s,cap,a=.004,b=.017):
        """the painted cap under the strands fades out before the hairline"""
        import bmesh
        me=cap.data; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=2 if len(me.vertices)<4000 else 1,use_grid_fill=True); bm.to_mesh(me); bm.free(); v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); at=me.attributes.new('edge','FLOAT','POINT'); at.data.foreach_set('value',s(v.reshape(-1,3),a,b).astype(np.float32)); me.update()
def strands(o,dg,count,length,step=.005,lift=.004,base=.0015,curl=.0015,seed=0,crown=None,over=.008,down=.0,path=None,line=None,knot=None):
    g=np.random.default_rng(seed); V,N,T,UV=surface(o,dg); c2,s2,al=field(path or image_of(o)); H,W=al.shape
    q=np.concatenate([T.reshape(-1,1).astype(np.int64),np.round(UV.reshape(-1,2)*4096).astype(np.int64)],1); _,k=np.unique(q,axis=0,return_inverse=True); K=k.reshape(-1,3); nt=len(T); E={}
    a=np.concatenate([K[:,[1,2]],K[:,[2,0]],K[:,[0,1]]]); a.sort(1); key=a[:,0].astype(np.int64)*(K.max()+1)+a[:,1]; od=np.argsort(key,kind='stable'); ks=key[od]; adj=np.full(3*nt,-1); same=np.nonzero(ks[1:]==ks[:-1])[0]; adj[od[same]]=od[same+1]%nt; adj[od[same+1]]=od[same]%nt; adj=adj.reshape(3,nt).T     # neighbour across the edge opposite corner i
    e1,e2=UV[:,1]-UV[:,0],UV[:,2]-UV[:,0]; det=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; ok=np.abs(det)>1e-12; det=np.where(ok,det,1.); P1,P2=V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]; Pu=(P1*e2[:,1:]-P2*e1[:,1:])/det[:,None]; Pv=(P2*e1[:,:1]-P1*e2[:,:1])/det[:,None]; ar=np.linalg.norm(np.cross(P1,P2),axis=1)*ok
    def bary(t,p): d=p-UV[t,0]; b=(d[:,0]*e2[t,1]-d[:,1]*e2[t,0])/det[t]; c=(e1[t,0]*d[:,1]-e1[t,1]*d[:,0])/det[t]; return np.stack([1-b-c,b,c],1)
    def px(p): return np.clip(((1-(p[:,1]%1))*H).astype(int),0,H-1),np.clip(((p[:,0]%1)*W).astype(int),0,W-1)
    t=g.choice(nt,int(count*1.8),p=ar/ar.sum()); r=g.dirichlet((1,1,1),len(t)); p=(UV[t]*r[...,None]).sum(1); k=al[px(p)]>g.uniform(.25,.75,len(t)); ed=np.ones(len(t)) if line is None else line((V[T[t]]*r[...,None]).sum(1),-.002,.010); k&=g.random(len(t))<np.maximum(ed,.03); t,p,ed=t[k][:count],p[k][:count],ed[k][:count]; n=len(t); L=length*g.uniform(.55,1.2,n)*np.where(ed<.55,g.uniform(.25,1.,n),1.); m=int(length*1.2/step)+2
    X=np.zeros((n,m,3),np.float32); NN=np.zeros((n,m,3),np.float32); alive=np.ones(n,bool); last=np.zeros(n,int); d3=np.zeros((n,3)); crown=V.max(0) if crown is None else np.asarray(crown)
    for i in range(m):
        b=bary(t,p); x=(V[T[t]]*b[...,None]).sum(1); nn=(N[T[t]]*b[...,None]).sum(1); nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9; X[:,i]=np.where(alive[:,None],x,X[:,i-1] if i else x); NN[:,i]=np.where(alive[:,None],nn,NN[:,i-1] if i else nn); last=np.where(alive,i,last)
        yy,xx=px(p); th=.5*np.arctan2(s2[yy,xx],c2[yy,xx]); du=np.stack([np.cos(th)/W,-np.sin(th)/H],1); D=Pu[t]*du[:,:1]+Pv[t]*du[:,1:]; ln=np.linalg.norm(D,axis=1)+1e-12; D/=ln[:,None]
        ref=d3 if i else (x-crown)*[1,1,1.0]+np.array([0,0,-.02]) if knot is None else (x-knot)*np.where(line.skin.query(x)[0]<.020,-1.,1.)[:,None]; sg=np.where((D*ref).sum(1)<0,-1.,1.); D*=sg[:,None]; d3=D if i==0 else np.where(alive[:,None],D,d3); p2=p+du*(sg*step/ln)[:,None]; t2=t.copy(); lost=np.zeros(n,bool)
        for _ in range(12):
            b=bary(t2,p2); j=b.argmin(1); out=(b[np.arange(n),j]<-1e-6)&~lost
            if not out.any(): break
            nx=adj[t2,j]; lost|=out&(nx<0); mv=out&(nx>=0); t2=np.where(mv,nx,t2)
        lost|=(al[px(p2)]<.12); alive&=~lost&((i+1)*step<L); t=np.where(alive,t2,t); p=np.where(alive[:,None],p2,p)
    # let the tips run a little past the edge, loosen, lift
    I=np.arange(m)[None]; ex=np.clip(I-last[:,None],0,None); ov=np.minimum(over*g.uniform(.2,1.4,n),np.maximum(L-last*step,0)+over*.3)[:,None]; adv=np.minimum(ex*step,ov); X=X+d3[:,None]*adv[...,None]+np.array([0,0,-1.])*(adv**2*18*0+adv*.25)[...,None]
    s=np.minimum(I*step+0.,(last[:,None]*step+ov))/length; root=X[:,0]; cell=np.floor(root/.011).astype(np.int64); h=((cell*[73856093,19349663,83492791]).sum(1)%100003)/100003.; ph=np.stack([h*6.283*f for f in(1,7,13)],1); w=np.stack([np.sin(ph[:,k][:,None]+s*(5+3*k))-np.sin(ph[:,k])[:,None] for k in range(3)],-1); ow=g.normal(0,1,(n,3)); w2=np.stack([np.sin(ow[:,k][:,None]*3+s*(7+2*k))-np.sin(ow[:,k]*3)[:,None] for k in range(3)],-1); fly=(g.random(n)<.05)[:,None]*1.
    X=X+NN*(base*g.uniform(0,2,n)[:,None]+lift*g.uniform(.15,1.3,n)[:,None]*s**1.4*(1+1.6*fly))[...,None]+w*curl+w2*curl*(.55+1.5*fly[...,None]); X[...,2]-=down*s**2
    ha=g.random(n)<.045; X+=(NN*(g.uniform(.25,1.,n)**1.5*min(.24*length,.020))[:,None,None]*s[...,None]**1.25+g.normal(0,1,(n,1,3))*min(.09*length,.007)*s[...,None]**1.2)*ha[:,None,None]      # stray hairs that catch the light around the head
    e=np.minimum(last+np.ceil(ov[:,0]/step).astype(int),m-1); sg_=np.linalg.norm(np.diff(X,axis=1),axis=2); far_=np.linalg.norm(X-X[:,:1],axis=2).max(1); keep=(e>=2)&(sg_.max(1)<step*4+.004)&(far_<length*1.6); X,e=X[keep],e[keep]; return X,e+1
def curves(name,X,e,mat,r0,r1,coll=None):
    m=X.shape[1]; k=np.arange(m)[None]<e[:,None]; P=X[k]; s=(np.arange(m)[None]/np.maximum(e[:,None]-1,1))[k]; c=bpy.data.hair_curves.new(name); c.add_curves(e.tolist()); c.position_data.foreach_set('vector',P.astype(np.float32).ravel()); a=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',(r0+(r1-r0)*s**1.6).astype(np.float32)); c.materials.append(mat); o=bpy.data.objects.new(name,c); (coll or bpy.context.scene.collection).objects.link(o); return o
def hair_mat(name,mel,red=.5,rough=.28,var=.25,grey=0.):
    m,t=material(name); inf=t('HairInfo'); rnd=inf.outputs['Random']; me=t.math('MULTIPLY',mel,t.math('ADD',1-var,t.math('MULTIPLY',rnd,2*var)))
    if grey: me=t.math('MULTIPLY',me,t.math('LESS_THAN',grey,t.math('FRACT',t.math('MULTIPLY',rnd,7.31)))); me=t.math('ADD',me,.010)
    h=t('BsdfHairPrincipled'); h.parametrization='MELANIN'; 
    for k,v in(('Melanin',me),('Melanin Redness',red),('Roughness',rough),('Radial Roughness',.34),('Random Roughness',.2),('Coat',.05)):
        if k in h.inputs:
            if hasattr(v,'node'): t.t.links.new(v,h.inputs[k])
            else: h.inputs[k].default_value=v
    if grey:                                                                          # white strands have no pigment and no tint
        w=t('BsdfHairPrincipled'); w.parametrization='COLOR'
        for k,v in(('Color',(.70,.69,.70,1)),('Roughness',rough),('Radial Roughness',.34),('Random Roughness',.2),('Coat',.05)):
            if k in w.inputs: w.inputs[k].default_value=v
        h=t('MixShader',{0:t.math('LESS_THAN',t.math('FRACT',t.math('MULTIPLY',rnd,7.31)),grey),1:h,2:w})
    t.surf(h); return m
def cap_mat(name,mel,red,grey=0.,path=None):
    """what shows between the strands"""
    m,t=material(name); a=max(mel*(1-grey*.9),.02); c=np.exp(-np.array([.419,.697,1.37])*a*4.2*(1-red*.3))*np.array([.30,.25,.20])+[.004,.003,.002]; kw={'Base Color':(*c,1),'Roughness':.75,'Specular IOR Level':.2}
    if path: im=t('TexImage'); im.image=bpy.data.images.load(path,check_existing=True); kw['Alpha']=t.math('MULTIPLY',t.ramp(im.outputs[1],[(.45,0),(.75,1)]),t('Attribute',attribute_name='edge').outputs['Fac'])
    t.surf(t('BsdfPrincipled',kw)); return m
def skin_tex(n):
    f=asset('skins',n,'mhmat'); q=[l.split(None,1)[1].strip() for l in open(f,errors='ignore') if l.startswith('diffuseTexture')][0]; return os.path.join(os.path.dirname(f),q)
def skin_mat(o,skin,tint=(.80,.68,.63),red=.10,rough=.46,sss=.8,shine=.10,age=.4):
    """scanned skin colour, light scattering under the surface, pores and fine lines"""
    p=skin_tex(skin); m,t=material(o.name+'_skin'); im=t('TexImage'); im.image=bpy.data.images.load(p,check_existing=True); im.interpolation='Cubic'; P=OBJ(t); c=t.mix(1,im.outputs[0],tint,'MULTIPLY'); b=noise(t,P,38.,5.,.6); c=t.mix(t.math('MULTIPLY',t.ramp(b,[(.42,0),(.72,1)]),red),c,(.62,.16,.11)); c=t.mix(t.math('MULTIPLY',t.ramp(noise(t,P,190.,3.),[(.60,0),(.70,1)]),.10*age*2),c,(.20,.085,.045))
    c=t.mix(1,c,t.ramp(noise(t,P,150.,5.,.62),[(.30,(.88,.84,.82)),(.52,(1.,1.,1.)),(.74,(1.09,1.05,1.03))]),'MULTIPLY'); c=t.mix(t.math('MULTIPLY',t.ramp(noise(t,P,11.,3.,.5),[(.45,0),(.75,1)]),.22),c,t.mix(1,c,(1.02,.80,.74),'MULTIPLY'))                 # blotches of blood and tan
    v=t('TexVoronoi',{'Vector':P,'Scale':820.}); v.feature='F1'; por=t.ramp(v.outputs[0],[(.0,0),(.38,1)]); f=noise(t,t('Mapping',{0:P,3:(1.,1.,2.2)}),260.,6.,.62); h=t.math('ADD',t.math('MULTIPLY',por,.55),t.math('MULTIPLY',f,.9+age)); bu=t('Bump',{'Height':t.math('ADD',h,t.math('MULTIPLY',noise(t,P,70.,3.,.55),1.6)),'Strength':.62,'Distance':.00055})
    li=t('Attribute'); li.attribute_name='limb'; li=li.outputs['Fac']; c=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',t.ramp(noise(t,P,24.,6.,.62),[(.38,0),(.70,1)]),.34),li),c,t.mix(1,c,(1.06,.74,.64),'MULTIPLY')); c=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',t.ramp(noise(t,P,130.,3.),[(.61,0),(.68,1)]),.30),li),c,t.mix(1,c,(.66,.46,.34),'MULTIPLY'))      # arms: mottled, a few freckles, less sheen
    r=t.math('ADD',t.math('ADD',rough-.08,t.math('MULTIPLY',li,.13)),t.math('MULTIPLY',noise(t,P,95.,5.,.65),.20)); s=t('BsdfPrincipled',{'Base Color':c,'Roughness':r,'Specular IOR Level':.46,'Subsurface Weight':sss,'Subsurface Radius':(1.,.34,.18),'Subsurface Scale':.0021,'Coat Weight':t.math('MULTIPLY',t.math('SUBTRACT',1.,li),shine),'Coat Roughness':.30,'Normal':bu}); t.surf(s); o.data.materials.clear(); o.data.materials.append(m)
    for q in o.data.polygons: q.material_index=0
    return m
IRIS=dict(grey=(92,101,106),blue=(62,86,110),bluegreen=(74,94,92),lightblue=(86,110,130),brown=(66,40,24),brownlight=(98,70,42),green=(84,92,62))
def eye_tex(col):
    """natural iris colours: the drawing of the fibres stays, colour and brightness follow real eyes, with a dark ring around the iris"""
    import cv2
    q=f'{ROOT}assets/eyes/{col}.png'
    if os.path.exists(q): return q
    os.makedirs(ROOT+'assets/eyes',exist_ok=True); im=cv2.imread(f'{D}eyes/materials/{col}_eye.png',cv2.IMREAD_UNCHANGED).astype(np.float32); H=len(im); yy,xx=np.mgrid[:H,:H].astype(np.float32); out=im.copy(); T=np.array(IRIS[col][::-1],np.float32)
    for cx,cy in((301,719),(725,304)):
        R=np.hypot(xx-cx,yy-cy); L=im[...,:3].mean(-1); ring=(R>40)&(R<108); L=L/L[ring].mean(); ir=np.clip((R-31)/6,0,1)*np.clip((121-R)/9,0,1); c=T*np.clip(L,0,2.2)[...,None]**.75; warm=np.clip((62-R)/26,0,1)[...,None]*(.35 if col in('grey','blue','bluegreen','lightblue','green') else .1); c=c*(1-warm)+warm*np.array([44,72,104],np.float32)*np.clip(L,.3,1.8)[...,None]; c*=(1-.55*np.clip((R-92)/22,0,1))[...,None]; out[...,:3]=out[...,:3]*(1-ir[...,None])+c*ir[...,None]
        w=np.clip((R-116)/10,0,1)*np.clip((300-R)/40,0,1); out[...,:3]*=(1+w*.16)[...,None]
        p=np.clip((37-R)/5,0,1)[...,None]; out[...,:3]=out[...,:3]*(1-p)+p*np.array([4,4,5],np.float32)
    cv2.imwrite(q,np.clip(out,0,255).astype(np.uint8)); return q
def eye_mat(o,col):
    p=eye_tex(col); m,t=material('eye_'+col); im=t('TexImage'); im.image=bpy.data.images.load(p,check_existing=True); a=t('BsdfPrincipled',{'Base Color':im.outputs[0],'Roughness':.6,'Specular IOR Level':0.,'Subsurface Weight':.08,'Subsurface Radius':(1,.4,.3),'Subsurface Scale':.001})
    clear=t('MixShader',{0:t.math('MULTIPLY',t('LayerWeight',{0:.25}).outputs[0],1.),1:t('BsdfTransparent',{'Color':(1,1,1,1)}),2:t('BsdfGlossy',{'Color':(1,1,1,1),'Roughness':.015})}); t.surf(t('MixShader',{0:im.outputs[1],1:clear,2:a})); o.data.materials.clear(); o.data.materials.append(m)
def alpha_mat(o,col=None,gain=1.,rough=.6):
    p=image_of(o); m,t=material(o.name+'_a'); im=t('TexImage'); im.image=bpy.data.images.load(p,check_existing=True); c=im.outputs[0] if col is None else t.mix(1.,im.outputs[0],col,'MIX'); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':rough,'Alpha':t.math('MULTIPLY',im.outputs[1],gain,clamp=True)})); o.data.materials.clear(); o.data.materials.append(m)
def mhmat(kind,n):
    f=asset(kind,n); d=os.path.dirname(f); q=[l.split(None,1)[1].strip() for l in open(f,errors='ignore') if l.startswith('material ')]; m=os.path.join(d,q[0]) if q and os.path.exists(os.path.join(d,q[0])) else sorted(glob.glob(d+'/*.mhmat'))[0]; r={}
    for l in open(m,errors='ignore'):
        p=l.split(None,1)
        if len(p)==2 and p[0].lower() in('diffusetexture','normalmaptexture','bumpmaptexture','bumptexture'): r['d' if 'diff' in p[0].lower() else 'n' if 'normal' in p[0].lower() else 'b']=os.path.join(d,os.path.basename(p[1].strip()))
        if len(p)==2 and p[0]=='diffuseColor': r['c']=tuple(float(x) for x in p[1].split())
    return {k:v for k,v in r.items() if k=='c' or os.path.exists(v)}
def cloth_mat(o,asset_,hue=.5,sat=1.,val=1.,col=None,k=1.,rough=.86,weave=1400.,crease=None,norm=None,logo=False,pat=None,flat=False,tex=None,ink=(.1,.2,.4)):
    """garment: the asset's own picture (re-dyed if wanted) plus weave and folds"""
    A_=mhmat('clothes',asset_); p=A_.get('d'); p=ROOT+f'assets/tee_{tex}.png' if tex else p; m,t=material(o.name+'_c'); P=OBJ(t); 
    if p: im=t('TexImage'); im.image=bpy.data.images.load(p,check_existing=True); c=t('HueSaturation',{'Hue':hue,'Saturation':sat,'Value':val,'Color':im.outputs[0]}).outputs[0]
    else: c=t('RGB').outputs[0]; col=col or (.3,.3,.3)
    if col is not None: g=t('RGBToBW',{0:c}).outputs[0] if p else 1.; c=t.mix(k,c,t.mix(1,col,t.math('MULTIPLY',g,1.5) if p else 1.,'MULTIPLY'))
    if flat: c=t.mix(t.math('MULTIPLY',noise(t,P,14.,4.),.22),(*col,1),tuple(x*.62 for x in col)); c=t.mix(t.math('MULTIPLY',t.ramp(noise(t,P,700.,2.),[(.4,0),(.6,1)]),.18),c,tuple(x*.55 for x in col))
    if pat=='floral': v=t('TexVoronoi',{'Vector':P,'Scale':46.}); v.feature='F1'; d=t.math('ADD',v.outputs[0],t.math('MULTIPLY',noise(t,P,150.,2.),.25)); c=t.mix(t.ramp(d,[(.30,1),(.34,0)]),c,(.62,.52,.40)); c=t.mix(t.ramp(d,[(.17,1),(.20,0)]),c,(.50,.13,.10))
    if pat in('stripe','plaid','tattersall'):                                        # dyed yarn, follows the cut of the garment
        at=t('Attribute'); at.attribute_name='cloth'; sx=t('SeparateXYZ',{0:at.outputs['Vector']}); jit=t.math('MULTIPLY',t.math('SUBTRACT',noise(t,P,260.,2.),.5),.0006); U=t.math('ADD',sx.outputs[0],jit); V=t.math('ADD',sx.outputs[1],jit); on=t.math('GREATER_THAN',sx.outputs[2],.5)
        band=lambda q,per,a,b,sh=0.: t.ramp(t.math('FRACT',t.math('ADD',t.math('DIVIDE',q,per),sh)),[(0.,0),(a,0),(a+.05,1),(b,1),(b+.05,0)])
        if pat=='stripe': c=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',band(U,.0062,.30,.60),on),.86),c,(*ink,1))
        if pat=='plaid':
            for q in(U,V): c=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',band(q,.046,.25,.60),on),.46),c,(*ink,1)); c=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',band(q,.046,.04,.065),on),.40),c,(.42,.36,.22,1))
        if pat=='tattersall':
            for q in(U,V): c=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',band(q,.020,.10,.13),on),.55),c,(*ink,1)); c=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',band(q,.020,.60,.63),on),.45),c,(.03,.05,.09,1))
    if pat=='check': g=lambda ax,sc: t.math('GREATER_THAN',t.math('FRACT',t.math('MULTIPLY',t('SeparateXYZ',{0:P}).outputs[ax],sc)),.62); c=t.mix(t.math('MULTIPLY',t.math('ADD',g(0,17.),g(2,17.)),.36),c,(.55,.50,.42))
    weave=3800. if weave==1400. and any(q in asset_ for q in('casualsuit','elegantsuit','polo','t-shirt','suit_3','jacket')) else weave; w1=t('TexWave',{'Vector':P,'Scale':weave/6.283*1.,'Distortion':.6}); w1.wave_type='BANDS'; f=noise(t,P,22.,4.,.55); h=t.math('ADD',t.math('MULTIPLY',w1.outputs[1],.06),t.math('MULTIPLY',f,1.)); kw={'Base Color':c,'Roughness':rough,'Specular IOR Level':.25,'Sheen Weight':.14,'Sheen Roughness':.5}
    ld=t('TexNoise',{'Vector':t('Mapping',{0:P,3:(7.,7.,3.4)}),'Scale':1.,'Detail':2.,'Distortion':1.1}).outputs[0]; ld=t.math('POWER',t.math('SUBTRACT',1.,t.math('ABSOLUTE',t.math('MULTIPLY',t.math('SUBTRACT',ld,.5),3.4),clamp=True),clamp=True),2.2); crease=crease or (2.6 if any(q in asset_ for q in('casualsuit','elegantsuit','polo','t-shirt')) else .8); l2=t('TexNoise',{'Vector':t('Mapping',{0:P,3:(17.,17.,8.5),2:(.3,.2,.5)}),'Scale':1.,'Detail':3.,'Distortion':1.6}).outputs[0]; l2=t.math('POWER',t.math('SUBTRACT',1.,t.math('ABSOLUTE',t.math('MULTIPLY',t.math('SUBTRACT',l2,.5),4.2),clamp=True),clamp=True),1.8); fb=t('Bump',{'Height':t.math('ADD',ld,t.math('MULTIPLY',l2,.30)),'Strength':min(.10*crease,1.),'Distance':.008})
    b=t('Bump',{'Height':h,'Strength':.35,'Distance':.004,'Normal':fb}); q=[A_['n']] if 'n' in A_ else []
    if q: ni=t('TexImage'); ni.image=bpy.data.images.load(q[0],check_existing=True); ni.image.colorspace_settings.name='Non-Color'; nm_=t('NormalMap',{'Color':ni.outputs[0],'Strength':1.}); t.t.links.new(nm_.outputs[0],fb.inputs['Normal'])
    kw['Normal']=b
    if p and Image.open(p).mode in('RGBA','LA'): kw['Alpha']=im.outputs[1]
    t.surf(t('BsdfPrincipled',kw)); o.data.materials.clear(); o.data.materials.append(m)
def pique(m,w=.0031,h=.0024,dark=.34,deep=.00042,wash=.10):
    """polo shirts are knitted in small raised lozenges: w across and h along the cloth in metres, laid along the threads of the shirt (attribute cloth, see drape.fabric)"""
    nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); t=NT.__new__(NT); t.t=nt; t.n=nt.nodes; P=OBJ(t); at=t('Attribute'); at.attribute_name='cloth'; sx=t('SeparateXYZ',{0:at.outputs['Vector']}); jit=t.math('MULTIPLY',t.math('SUBTRACT',noise(t,P,190.,2.),.5),.0011)
    wave=lambda q,per:t.math('COSINE',t.math('MULTIPLY',t.math('ADD',q,jit),6.28319/per)); k=t.math('MULTIPLY',wave(sx.outputs[0],w),wave(sx.outputs[1],h)); up=t.math('ADD',.5,t.math('MULTIPLY',k,.5)); up=t.math('POWER',up,.7)
    ci,ni=b.inputs['Base Color'],b.inputs['Normal']; c=ci.links[0].from_socket; n=ni.links[0].from_socket if ni.links else None
    c=t.mix(1,c,t.ramp(up,[(0.,(1-dark,)*3),(.55,(1.,)*3),(1.,(1+dark*.42,)*3)]),'MULTIPLY'); c=t.mix(1,c,t.ramp(noise(t,P,17.,5.,.6),[(.30,(1-wash,)*3),(.70,(1+wash,)*3)]),'MULTIPLY')
    q={'Height':up,'Strength':.85,'Distance':deep}; q.update({'Normal':n} if n else {}); nt.links.new(c.outputs[0] if hasattr(c,'outputs') else c,ci); bu=t('Bump',q); nt.links.new(bu.outputs[0],ni); m['pique']=1
def middle_of(o,dg,uv,r=.03):
    """where on the head a point of the hair picture lies, for instance the knot of a pony tail"""
    V,N,T,UV=surface(o,dg); c=UV.mean(1); d=np.linalg.norm((c%1)-np.asarray(uv),axis=1); k=d<max(r,np.sort(d)[min(12,len(d)-1)]); return V[T[k]].mean((0,1))
