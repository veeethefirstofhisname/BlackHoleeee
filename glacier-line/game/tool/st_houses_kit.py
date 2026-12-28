"""tools and materials for Ruedi's house, the house of the Demirs, the hotel, the bakery and the graves: mouldings, walls with openings, windows that are right from both sides, sheets of paper, doors; and what everything is made of. Imported by the other st_houses_*.py, only inside Blender"""
from st_lib import *; from house import *; import house; from st_houses_base import *; from b_house import wood_h,paint_h,plaster_h,geranium,bw,AT
OWN=['wallp','panel','ceil','oak','floor','gran','conc','rust','dark','leath','chrome','rope','china','coffee','paper','shine','tin','redp','bluep','black','steel','enamw','cream','green','grey','soil','pale','wickr','opal','glow','mortar','kerb','dress','gstone','gdark','gold','larch','white','metal','petal2','redg','greeng','photo','glaze','cream2','tin2','linen2','linen3','shine2','navy','patent','daisy','loden','crumb','water','gravel','bshut2','nett','opal2','glassedge','green2','glass2','white2','white3','dgreen','net','buoy','bread','flour','awn','awn2','cloth','wool','linen','bark2','oldwood','bshut','bframe','fence','seat','deck','asph','slate','curt','marble','boardw','hzinc']
hi.update({n:len(HN)+i for i,n in enumerate(OWN) if n not in hi}); NAME={v:k for k,v in hi.items()}; MAT={}
STONES=B+'geo/st_houses_stone_'; TX=B+'assets/tx/st_houses_'
def box_(s,c,size,R=None,bev=0.,m=None,a=None):
    """HK.box with the narrow faces of its edges the right way round (those of geo.py look inwards), also for mirrored axes"""
    k=Kit(); k.box((0,0,0),size,None,bev); v,q=k.V[0],k.Q[0].copy(); R=np.eye(3) if R is None else np.asarray(R,float); ax=np.argsort(-np.asarray(size,float),kind='stable')
    if len(q)==26: q[6:18]=q[6:18,::-1]
    if np.linalg.det(R)<0: q=np.where((q[:,2]==q[:,3])[:,None],q[:,[1,0,2,2]],q[:,::-1])
    return s.add(v@R.T+np.asarray(c),q,m,a,tc=v[:,ax]+[house.g.uniform(0,60),house.g.uniform(0,60),0])
HK.box=box_
def seed(n): house.g=np.random.default_rng(n); return house.g
# ---- materials
def granite(name,base,tint=(1.,1.,1.),speck=1.,dirt=.35,rough=.78,bump=1.):
    """dressed stone: tone of every block by layer a, grain of the crystals, dirt where the rain does not reach, fine marks of the chisel"""
    m,t=material(name); P=OBJ(t); a=ATT(t,'a'); v=t('VectorMath',{0:P,1:t('CombineXYZ',{0:t.math('MULTIPLY',a,91.),1:t.math('MULTIPLY',a,37.),2:t.math('MULTIPLY',a,13.)})},operation='ADD').outputs[0]
    k=bw(t,tex(t,'rock_boulder_dry','diff',v,.55,True)); c=t.mix(t.ramp(k,[(.08,0),(.50,1)]),tuple(x*.74 for x in base),tuple(min(x*1.16,1) for x in base)); c=t.mix(1,c,t.mix(a,(.86,.88,.90),(1.10,1.06,.98)),'MULTIPLY'); f=noise(t,v,210.,3.,.75); f2=noise(t,v,95.,3.,.7)
    c=t.mix(t.math('MULTIPLY',t.ramp(f,[(.36,1),(.44,0)]),.62*speck),c,tuple(x*.24 for x in base)); c=t.mix(t.math('MULTIPLY',t.ramp(f2,[(.58,0),(.68,1)]),.50*speck),c,tuple(min(x*1.75,1) for x in base)); n=noise(t,P,1.1,7.,.66); c=t.mix(t.math('MULTIPLY',t.ramp(n,[(.44,0),(.70,1)]),dirt),c,tuple(x*.30*y for x,y in zip(base,(1.,.95,.82)))); st=noise(t,t('Mapping',{0:P,3:(3.1,3.1,.22)}),1.,6.,.62); c=t.mix(t.math('MULTIPLY',t.ramp(st,[(.52,0),(.74,1)]),dirt*.8),c,tuple(x*.42 for x in base)); c=t.mix(1,c,tint,'MULTIPLY')
    h=t.math('ADD',t.math('MULTIPLY',noise(t,v,60.,4.,.7),1.),t.math('MULTIPLY',tex(t,'rock_boulder_dry','disp',v,.55,True),1.2)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':t.math('ADD',rough,t.math('MULTIPLY',f,.12)),'Specular IOR Level':.35,'Normal':t('Bump',{'Height':h,'Strength':.55*bump,'Distance':.006})})); return m
def innerwall(name,col,dirt=.30):
    """painted plaster inside: roller marks and old repairs from the scan, grey where backs have leaned"""
    m,t=material(name); P=OBJ(t); k=bw(t,tex(t,'painted_plaster_wall','diff',P,.50,True)); c=t.mix(t.ramp(k,[(.38,0),(.66,1)]),tuple(x*.86 for x in col),tuple(min(x*1.05,1) for x in col)); n=noise(t,P,.9,6.,.62); c=t.mix(t.math('MULTIPLY',t.ramp(n,[(.48,0),(.76,1)]),dirt),c,tuple(x*.62*y for x,y in zip(col,(1.,.95,.84)))); z=t('SeparateXYZ',{0:P}).outputs[2]; hi_=t.ramp(t.math('DIVIDE',t.math('SUBTRACT',z,2.9),.95),[(0,0),(1,.45)]); c=t.mix(t.math('MULTIPLY',hi_,t.ramp(noise(t,P,2.2,5.),[(.3,.3),(.7,1)])),c,tuple(x*.50*y for x,y in zip(col,(1.,.93,.80))))
    t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.80,'Specular IOR Level':.30,'Normal':t('Bump',{'Height':t.math('ADD',tex(t,'painted_plaster_wall','disp',P,.50,True),t.math('MULTIPLY',noise(t,P,42.,3.),.35)),'Strength':.55,'Distance':.006})})); return m
def oak(name='st_oak',dark=(.060,.026,.010),light=(.30,.155,.060),coat=.45,rough=.42,wear=.35):
    """oak under old varnish, the grain along every piece"""
    m,t=material(name); T=AT(t,'tc'); a=ATT(t,'a'); P=OBJ(t); s=t('SeparateXYZ',{0:T}); al,ac=s.outputs[0],s.outputs[1]; sh=t.math('MULTIPLY',a,17.3); v=t('CombineXYZ',{0:t.math('ADD',t.math('MULTIPLY',ac,.9),sh),1:t.math('ADD',t.math('MULTIPLY',al,.55),sh)}).outputs[0]; k=bw(t,tex(t,'oak_veneer_01','diff',v,1.)); pore=noise(t,t('CombineXYZ',{0:t.math('MULTIPLY',al,7.),1:t.math('ADD',t.math('MULTIPLY',ac,190.),sh)}),1.,4.,.7); c=t.mix(t.math('ADD',t.math('MULTIPLY',t.ramp(k,[(.18,0),(.52,1)]),.74),t.math('MULTIPLY',a,.26),clamp=True),dark,light); c=t.mix(t.math('MULTIPLY',t.ramp(pore,[(.34,1),(.46,0)]),.55),c,tuple(x*.45 for x in dark)); n=noise(t,P,2.1,6.,.66); c=t.mix(t.math('MULTIPLY',t.ramp(n,[(.50,0),(.74,1)]),wear),c,tuple(x*.55 for x in dark)); q=t.ramp(noise(t,P,4.6,6.,.7),[(.42,0),(.72,1)])
    b=t('Bump',{'Height':t.math('ADD',pore,t.math('MULTIPLY',k,.6)),'Strength':.16,'Distance':.0025}); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':t.math('ADD',rough,t.math('MULTIPLY',q,.18)),'Specular IOR Level':.42,'Coat Weight':t.math('MULTIPLY',t.math('SUBTRACT',1.,t.math('MULTIPLY',q,.7)),coat),'Coat Roughness':.16,'Normal':b,'Coat Normal':b})); return m
def picture(name,file,rough=.62,spec=.30):
    """a drawn picture on its place (layer UVMap)"""
    m,t=material(name); x=t('TexImage'); x.image=bpy.data.images.load(TX+file+'.png',check_existing=True); P=OBJ(t); t.surf(t('BsdfPrincipled',{'Base Color':x.outputs[0],'Roughness':rough,'Specular IOR Level':spec,'Normal':t('Bump',{'Height':noise(t,P,320.,3.,.6),'Strength':.12,'Distance':.0008})})); return m
def loaf():
    """baked bread: dark ribs, pale cracks, flour in the valleys. layer a: how long it was in the oven"""
    m,t=material('ho_bread'); P=OBJ(t); a=ATT(t,'a'); n=noise(t,P,14.,6.,.66); f=noise(t,P,90.,4.,.7); c=t.mix(t.math('ADD',t.math('MULTIPLY',a,.62),t.math('MULTIPLY',t.math('SUBTRACT',n,.5),.9),clamp=True),(.50,.265,.085),(.115,.038,.011)); z=t('SeparateXYZ',{0:t('NewGeometry').outputs['Normal']}).outputs[2]; w=t.math('MULTIPLY',t.math('MULTIPLY',t.ramp(noise(t,P,26.,5.,.7),[(.44,0),(.62,1)]),t.ramp(z,[(.35,0),(.95,1)])),t.ramp(f,[(.3,.35),(.6,1)])); c=t.mix(t.math('MULTIPLY',w,.55),c,(.72,.66,.54)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.62,'Specular IOR Level':.35,'Normal':t('Bump',{'Height':t.math('ADD',n,t.math('MULTIPLY',f,.5)),'Strength':.6,'Distance':.004})})); return m
def weave(name,col,scan='rough_linen',size=2.,rough=.92,wear=.25):
    """cloth: the threads of a scanned weave in any colour, faded where it is worn"""
    m,t=material(name); P=OBJ(t); k=bw(t,tex(t,scan,'diff',P,size,True)); c=t.mix(t.ramp(k,[(.12,0),(.60,1)]),tuple(x*.52 for x in col),tuple(min(x*1.22,1) for x in col)); n=noise(t,P,3.1,5.,.6); c=t.mix(t.math('MULTIPLY',t.ramp(n,[(.45,0),(.75,1)]),wear),c,tuple(x*.6+.10 for x in col)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':rough,'Specular IOR Level':.22,'Sheen Weight':.15,'Normal':t('Bump',{'Height':tex(t,scan,'disp',P,size,True),'Strength':.7,'Distance':.0025})})); return m
def glaze(name,col):
    """glazed stove tile: the glaze light on the edges, deep in the hollows, fine crazing"""
    m,t=material(name); P=OBJ(t); a=ATT(t,'a'); n=noise(t,P,7.,4.,.6); c=t.mix(t.math('ADD',t.math('MULTIPLY',a,.6),t.math('MULTIPLY',n,.5),clamp=True),tuple(x*.55 for x in col),tuple(min(x*1.55,1) for x in col)); cr=t('TexVoronoi',{'Vector':P,'Scale':120.},feature='DISTANCE_TO_EDGE').outputs[0]; c=t.mix(t.math('MULTIPLY',t.ramp(cr,[(.0,1),(.035,0)]),.35),c,tuple(x*.25 for x in col)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':t.math('ADD',.10,t.math('MULTIPLY',n,.14)),'Specular IOR Level':.55,'Normal':t('Bump',{'Height':noise(t,P,16.,3.),'Strength':.16,'Distance':.004})})); return m
def materials():
    """everything the houses are made of"""
    n=['brass_h','chimney_plaster','copper_green','door_wood','flowerbox','galvanised','gleaf','lace','logend','petal','petal_pink','room','sandstone_trim','stem','step_stone','window_glass','window_paint','wrought_iron','bark_side']; h=dict(zip(n,borrow('houses',*n)))
    n=['ashlar_game','mortar_game','coping_game','concrete','rust_game','steel_game','enamel_white','paint_black','bed_game']; h.update(zip(n,borrow('game',*n))); n=['china','coffee','napkin','cutlery']; h.update(zip(n,borrow('table',*n))); n=['p_net','p_fab_mustard','p_fab_linen','p_leather','p_rope']; h.update(zip(n,borrow('props',*n)))
    MAT.update(plaster=plaster_h('ho_plaster',[(.72,.665,.53)]*3),tile=borrow('houses','tile_h'),paint=h['window_paint'],glass=h['window_glass'],lace=h['lace'],room=h['room'],shutter=paint_h('ho_green',[(.022,.074,.050)],.46,.32),zinc=h['galvanised'],cap=h['chimney_plaster'],box=h['flowerbox'],leaf=h['gleaf'],petal=h['petal'],stem=h['stem'],door=h['door_wood'],cut=h['logend'],bark=h['bark_side'],iron=h['wrought_iron'],step=h['step_stone'],brass=h['brass_h'],sand=h['sandstone_trim'],text=plain('ho_letters',(.74,.74,.72),.30,spec=.5,coat=.2,var=.04),stone=h['ashlar_game'],mort=h['mortar_game'],mortar=h['mortar_game'],copper=h['copper_green'],
      log=wood_h('ho_dark_boards',(.026,.013,.0075),(.125,.060,.029),grey=.26),trim=wood_h('ho_beams',(.030,.015,.009),(.145,.070,.034),grey=.22),board=wood_h('ho_rafters',(.060,.032,.017),(.22,.125,.062),grey=.30),shingle=wood_h('ho_shingle',(.050,.043,.036),(.205,.180,.150),grey=.55),oldwood=wood_h('ho_grey_wood',(.055,.044,.034),(.205,.165,.122),grey=.50),fence=wood_h('ho_fence',(.080,.064,.048),(.260,.215,.165),grey=.55),larch=wood_h('ho_larch',(.17,.082,.034),(.42,.245,.115),grey=.14,contrast=.7,stain=.18),
      wallp=oak('ho_pine',(.205,.105,.042),(.52,.310,.145),.30,.42,.30),ceil=oak('ho_pine_ceiling',(.225,.122,.052),(.54,.335,.165),.12,.55,.30),oak=oak('ho_walnut',(.034,.0145,.0065),(.165,.076,.032),.42,.40,.30),floor=oak('ho_floor',(.130,.072,.035),(.40,.250,.138),.10,.56,.55),panel=innerwall('ho_hall_wall',(.66,.60,.47)),
      gran=granite('ho_granite',(.300,.298,.290)),dress=granite('ho_sandstone',(.345,.330,.270),speck=.28,dirt=.42,rough=.84),gstone=granite('ho_grave_grey',(.235,.240,.238),speck=.75,dirt=.62,rough=.72),gdark=granite('ho_grave_dark',(.045,.048,.050),speck=.9,dirt=.16,rough=.34,bump=.35),marble=granite('ho_marble',(.56,.55,.52),speck=.18,dirt=.62,rough=.55,bump=.6),
      gold=plain('ho_gold',(.62,.42,.14),.38,.9,var=.25,scale=60.),conc=h['concrete'],rust=h['rust_game'],dark=plain('ho_dark',(.012,.011,.010),.8),leath=h['p_leather'],chrome=h['cutlery'],rope=h['p_rope'],net=h['p_net'],china=h['china'],coffee=h['coffee'],paper=plain('ho_paper',(.60,.545,.425),.85,var=.12,scale=40.),shine=plain('ho_brass',(.55,.38,.155),.24,1.,var=.18,scale=60.),tin=plain('ho_tin',(.50,.50,.48),.38,1.,var=.14,scale=50.),redp=plain('ho_red',(.34,.024,.016),.38,spec=.5,coat=.3,var=.16),bluep=paint_h('ho_blue',[(.045,.120,.205)],.50,.36),black=h['paint_black'],steel=h['steel_game'],enamw=h['enamel_white'],cream=plain('ho_cream',(.60,.555,.43),.34,spec=.5,coat=.3,var=.08),green=plain('ho_lamp_green',(.016,.055,.034),.36,spec=.5,coat=.3,var=.14),grey=plain('ho_grey',(.21,.225,.215),.42,spec=.5,coat=.15,var=.12),soil=h['bed_game'],pale=plain('ho_pale',(.78,.73,.62),.9,var=.06,scale=30.),wickr=plain('ho_straw',(.36,.25,.115),.8,var=.35,scale=120.),opal=glow('ho_opal',(1.,.76,.50),3.),glow=glow('ho_bulb',(1.,.72,.42),18.),
      white=plaster_h('ho_white',[(.76,.75,.72)]*3),metal=plain('ho_metal',(.075,.080,.085),.42,.6,var=.10,scale=8.),slate=plain('ho_slate',(.050,.054,.058),.62,var=.25,scale=5.),buoy=plain('ho_orange',(.62,.135,.025),.55,var=.25,scale=9.),bread=loaf(),flour=plain('ho_flour_sack',(.62,.56,.44),.92,var=.12,scale=60.,bump=.25),cloth=h['napkin'],linen=h['p_fab_linen'],awn=h['p_fab_mustard'],kerb=h['coping_game'],hzinc=h['galvanised'],
      bshut=paint_h('ho_blue_shutter',[(.040,.105,.185)],.52,.42),bframe=h['window_paint'],bshut2=wood_h('ho_blue_door',(.030,.075,.130),(.055,.135,.225),grey=.10,contrast=.6,stain=.2),opal2=glow('ho_opal_day',(1.,.86,.68),.6),glassedge=plain('ho_glass_edge',(.05,.16,.12),.2,spec=.6),green2=plain('ho_bottle',(.012,.040,.018),.10,spec=.6,coat=.3),glass2=plain('ho_bottle2',(.16,.095,.030),.10,spec=.6,coat=.3),white3=plain('ho_flag',(.74,.73,.70),.9,var=.04),dgreen=plain('ho_hedge',(.010,.022,.007),.95),nett=plain('ho_net',(.075,.115,.085),.85,var=.3,scale=30.),deck=wood_h('ho_deck',(.115,.090,.066),(.30,.245,.185),grey=.45),curt=weave('ho_curtain',(.50,.43,.29),'rough_linen',1.6,.95,.12),seat=plain('ho_seat',(.115,.128,.120),.9,var=.12,scale=90.,bump=.3))
    MAT['white2']=MAT['text']
    MAT.update(glaze=glaze('ho_glaze',(.022,.082,.050)),cream2=paint_h('ho_cream_boards',[(.50,.47,.355)],.44,.34),tin2=plain('ho_floor_tin',(.17,.165,.155),.46,.9,var=.3,scale=25.),linen2=weave('ho_cushion',(.225,.045,.034),'rough_linen',2.2),linen3=weave('ho_cushion2',(.30,.24,.13),'rough_linen',2.2),shine2=plain('ho_gilt',(.42,.29,.11),.45,.85,var=.35,scale=80.),navy=weave('ho_navy',(.018,.024,.050),'poly_wool_herringbone',3.4,.9,.15),loden=weave('ho_loden',(.050,.058,.040),'poly_wool_herringbone',2.6,.95,.2),patent=plain('ho_patent',(.010,.010,.011),.16,spec=.55,coat=.6),daisy=plain('ho_daisy',(.80,.79,.74),.6,spec=.2),gravel=h['bed_game'],crumb=plain('ho_crumb',(.30,.19,.095),.92,bump=.5,scale=220.,var=.2),water=pane('ho_water',(.93,.96,.94),.8,.01),petal2=h['petal_pink'],pic=picture('ho_papers','papers',.80,.22),photo=picture('ho_photos','photos',.34,.40),rugp=picture('ho_rug','rug',.95,.10),dialp=picture('ho_dial','dial',.45,.35),redg=pane('ho_red_glass',(.75,.03,.015),1.,.05),greeng=pane('ho_green_glass',(.03,.42,.24),1.,.05)); return h
def turned_kit(K,M,k0=0):
    """moves what was put into the kit since k0 (3x4 matrix), turning faces round if the matrix mirrors"""
    M=np.asarray(M,float); neg=np.linalg.det(M[:,:3])<0
    for i in range(k0,len(K.V)):
        K.V[i]=K.V[i]@M[:,:3].T+M[:,3]
        if neg: q=K.Q[i]; K.Q[i]=np.where((q[:,2]==q[:,3])[:,None],q[:,[1,0,2,2]],q[:,::-1])
    return K
def seat_ridge(K):
    """the slopes of house.py end some centimetres before the ridge, one looks under its round tiles: a last row of flat tiles closes the gap, and the ridge is set down on it"""
    T=[i for i,(v,q) in enumerate(zip(K.V,K.Q)) if K.QM[i][0]==hi['tile']]; R_=[i for i in T if len(K.V[i])==40 and len(K.Q[i])==18]; F_=[i for i in T if i not in R_]
    if not R_ or not F_: return
    v=K.V[R_[0]]; d=v[:10].mean(0)-v[10:20].mean(0); d[2]=0; d/=np.linalg.norm(d); s_=np.array([d[1],-d[0],0]); V=np.concatenate([K.V[i] for i in R_]); c=V.mean(0); t=(V-c)@d; P=np.concatenate([K.V[i] for i in F_]); x=(P-c)@s_; e=np.abs(x); k=(e<1.5)&(np.abs((P-c)@d)<np.ptp(t)/2+.1); P,x,e=P[k],x[k],e[k]
    if len(P)<200: return
    for sg in(-1,1):
        h=x*sg>0; lo=e[h].min(); j=np.floor(e[h]/.1).astype(int); q=np.array([(e[h][j==u][P[h][j==u,2].argmax()],P[h][j==u,2].max()) for u in np.unique(j) if u>=np.floor(lo/.1)+1]); m=np.polyfit(*q.T,1); a_=math.atan(-m[0]); e1=lo+.09; e0=.015; n=max(int(np.ptp(t)/.172),1)
        o=s_*sg*math.cos(a_)-np.array([0,0,1.])*math.sin(a_); w=np.cross(d,o); w=w if w[2]>0 else -w; R=np.stack([np.cross(o,w),o,w],1); L=(e1-e0)/math.cos(a_)
        for i in range(n): u=t.min()+(i+.5)*np.ptp(t)/n; ee=(e0+e1)/2; K.box([*(c+d*u+s_*sg*ee)[:2],np.polyval(m,ee)-.011+house.g.normal(0,.0012)],(np.ptp(t)/n-.003,L,.014),R@rot('u',house.g.normal(0,.004)),.004,'tile')
        dz=V.reshape(len(R_),40,3)[:,:20,2].min()-(np.polyval(m,.10)-.042)
    if abs(dz)<.30:
        for i in R_: K.V[i]=K.V[i]-[0,0,dz]
def right(K):
    """closed bodies whose faces look inwards are turned round (boards made by prism() along the wall): Unreal draws only the front of a face"""
    n0=0; turned_=0; more=[]; seat_ridge(K)
    for i,(v,q) in enumerate(zip(K.V,K.Q)):
        n=len(v); w=q-n0; n0+=n
        if n>6000 or not len(w): continue
        _,ix=np.unique(np.round(v,6),axis=0,return_inverse=True); t=ix.ravel()[w]; e=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,3]],t[:,[3,0]]]); e=e[e[:,0]!=e[:,1]]; a=np.sort(e[:,0]*n+e[:,1]); b=np.sort(e[:,1]*n+e[:,0])
        if len(a)!=len(b) or (a!=b).any():
            u=w[:9] if n==40 and len(w)==18 else w
            if K.QM[i][0]==hi['tile']:
                zz=lambda e:np.cross(v[e[:,1]]-v[e[:,0]],v[e[:,2]]-v[e[:,0]]); back=lambda f:np.where((f[:,2]==f[:,3])[:,None],f[:,[1,0,2,2]],f[:,::-1]); Q=q.copy()
                if n==40 and len(w)==18:                                                  # a tile of the ridge: outside, front rim; its hollow side is missing
                    d=v[:10].mean(0)-v[10:20].mean(0); Q[:9]=q[:9] if zz(w[:9])[:,2].sum()>0 else back(q[:9]); Q[9:]=q[9:] if (zz(w[9:])@d).sum()>0 else back(q[9:]); k_=np.arange(9); f=np.stack([k_,k_+1,k_+11,k_+10],1); f=f if zz(f+20)[:,2].sum()<0 else back(f); more.append((v[20:],f,K.T[i][20:]))
                elif zz(w)[:,2].sum()<0: Q=back(q)
                K.Q[i]=Q; turned_+=1
            continue
        x=v-v.mean(0); A,B_,C,D=(x[w[:,k]] for k in range(4)); vol=(A*np.cross(B_,C)).sum()+(A*np.cross(C,D)).sum()
        if vol<-1e-13: K.Q[i]=np.where((q[:,2]==q[:,3])[:,None],q[:,[1,0,2,2]],q[:,::-1]); turned_+=1
    for v,f,t in more: K.add(v,f,'tile',.4,tc=t)
    return turned_
def ears(P):
    """triangles of any simple outline"""
    P=np.asarray(P,float); c2=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); I=list(range(len(P))); s=1 if sum(P[i-1][0]*P[i][1]-P[i][0]*P[i-1][1] for i in I)>0 else -1; T=[]; k=0
    while len(I)>3 and k<4000:
        n=len(I); best=None
        for j in range(n):
            a,b,c=I[j-1],I[j],I[(j+1)%n]; q=c2(P[a],P[b],P[c])*s
            if q<=1e-12: 
                if abs(q)<=1e-12 and best is None: best=(j,None)
                continue
            if any(c2(P[a],P[b],P[o])*s>=-1e-12 and c2(P[b],P[c],P[o])*s>=-1e-12 and c2(P[c],P[a],P[o])*s>=-1e-12 for o in I if o not in(a,b,c)): continue
            best=(j,(a,b,c)); break
        if best is None: break
        if best[1]: T.append(best[1])
        I.pop(best[0]); k+=1
    if len(I)==3: T.append(tuple(I))
    return np.array(T if s>0 else [t[::-1] for t in T])
_prism=house.prism
def prism(K,f,poly,axis,c,th,m,a=None):
    """prism of house.py, also for hollow outlines (its caps are a fan around the middle)"""
    P=np.asarray(poly,float); n=len(P); q=P-P.mean(0); w=q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1)
    if (w>-1e-9).all() or (w<1e-9).all(): return _prism(K,f,poly,axis,c,th,m,a)
    L=[]
    for s_ in(-1,1): X=np.zeros((n,3)); X[:,0 if axis=='u' else 1]=s_*th/2; X[:,1 if axis=='u' else 0]=P[:,0]; X[:,2]=P[:,1]; L.append(X+np.asarray(c,float))
    v=np.vstack(L); t=ears(P); ccw=w.sum()>0; i=np.arange(n); j=(i+1)%n; t=t if ccw else t[:,::-1]; Q=np.concatenate([np.c_[t[:,::-1],t[:,0]],np.c_[t+n,t[:,2]+n],np.stack([i,j,n+j,n+i],1)]) if ccw else np.concatenate([np.c_[t,t[:,2]],np.c_[t[:,::-1]+n,t[:,0]+n],np.stack([j,i,n+i,n+j],1)]); ax=np.argsort(-(v.max(0)-v.min(0)),kind='stable'); K.add(f.pts(v),Q,m,a,tc=v[:,ax]+[house.g.uniform(0,60),house.g.uniform(0,60),0])
house.prism=prism
_room=house.room
def room(K,f,w,h,d=1.7):
    """the dark room behind a window, its walls looking inwards"""
    _room(K,f,w,h,d); K.Q[-1]=K.Q[-1][:,::-1]
house.room=room
CARD={}
def cards():
    if not CARD: CARD.update(json.load(open(B+'geo/st_houses_cards.json')))
    return CARD
def fin(c,name,K,sharp=34):
    """a kit becomes a part of the model c, with only the materials that it uses"""
    right(K); d=K.arrays(); u=np.unique(d['m']); miss=[NAME[i] for i in u if NAME[i] not in MAT]; assert not miss,(name,'has no material',miss); ms=[]; idx={}
    for i in u: m=MAT[NAME[i]]; m.name in [x.name for x in ms] or ms.append(m); idx[i]=[x.name for x in ms].index(m.name)
    d['m']=np.array([idx.get(i,0) for i in range(u.max()+1)],np.int32)[d['m']]; o=kitmesh(name,d,ms,c,sharp=sharp); at_=o.data.attributes.new('tc','FLOAT_VECTOR','POINT'); at_.data.foreach_set('vector',d['t'].astype(np.float32).ravel()); print('  part %-22s %8d triangles'%(name,int(np.where(d['q'][:,3]==d['q'][:,2],1,2).sum())),flush=True); return o
def stones(c,name,sel=None,mats=('stone','gran','mort','dress'),sharp=32):
    """the masonry that st_station_stone.py has laid. sel: only what lies in front of a test on the middle of every triangle"""
    z=np.load(STONES+name+'.npz'); v,f,m,s,t,a=(z[k] for k in('v','f','m','sid','tone','a'))
    if sel is not None: k=sel(v[f].mean(1)); f,m=f[k],m[k]; u=np.unique(f); r=np.zeros(len(v),int); r[u]=np.arange(len(u)); f=r[f]; v,s,t,a=v[u],s[u],t[u],a[u]
    if not len(f): return
    MM=[MAT['stone'],MAT['gran'],bpy.data.materials['mortar_game'],MAT['dress']]; o=mesh(name+'_stones',v,f,mats=MM,mi=m,coll=c,attrs=dict(sid=s,tone=t,a=a)); o.data.set_sharp_from_angle(angle=math.radians(sharp)); print('  part %-22s %8d triangles'%(name+'_stones',len(f)),flush=True); return o
# ---- shapes
def arch(w,z,h,rise,n=12,e=0.):
    """outline of an opening with a flat arch on top, counter-clockwise, from the lower left corner; e widens it"""
    w=w+2*e; R=(w*w/4+rise*rise)/(2*rise); a=math.asin(w/2/R); t=np.linspace(-a,a,n+1)[::-1]; top=np.stack([R*np.sin(t),z+h+e+rise-R+R*np.cos(t)],1); return np.vstack([[[-w/2,z-(e if z>.5 else 0)],[w/2,z-(e if z>.5 else 0)]],top])
def gr(K,X,m,a=.5,flip=False): X=np.asarray(X,float); K.grid(X,m,np.full(X.shape[:2],a),flip)
def grow(L,d):
    """an outline moved inwards by d (outwards if d<0)"""
    L=np.asarray(L,float); e=np.roll(L,-1,0)-L; e/=np.linalg.norm(e,axis=1,keepdims=True); n=np.stack([-e[:,1],e[:,0]],1); p=np.roll(n,1,0); return L+(n+p)/(1+(n*p).sum(1,keepdims=True))*d
def clip(L,axis,lim,keep):
    """the part of an outline on one side of a line; keep=1: where the coordinate is larger"""
    P=[tuple(p) for p in np.asarray(L,float)]; o=[]; s=lambda p:(p[axis]-lim)*keep
    for a,b in zip(P,P[1:]+P[:1]):
        if s(a)>=0: o.append(a)
        if s(a)*s(b)<0: t=s(a)/(s(a)-s(b)); o.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))
    q=[o[0]]; [q.append(p) for p in o[1:] if math.dist(p,q[-1])>1e-4]; return np.array(q if math.dist(q[0],q[-1])>1e-4 else q[:-1])
def mold(K,f,loop,prof,m,a=None,closed=True):
    """a moulding with mitred corners along an outline (u,z), counter-clockwise. prof: closed section (inwards, outwards of the wall)"""
    L=np.asarray(loop,float); n=len(L); pr=np.asarray(prof,float); k=len(pr); d=np.roll(L,-1,0)-L; l=np.linalg.norm(d,axis=1,keepdims=True); d=d/np.maximum(l,1e-9)
    if not closed: d[-1]=d[-2]
    nn=np.stack([-d[:,1],d[:,0]],1); p=np.roll(nn,1,0)
    if not closed: p[0]=nn[0]
    mt=(nn+p)/(1+(nn*p).sum(1,keepdims=True)); V=np.zeros((n,k,3)); V[...,0]=L[:,None,0]+mt[:,None,0]*pr[None,:,0]; V[...,2]=L[:,None,1]+mt[:,None,1]*pr[None,:,0]; V[...,1]=pr[None,:,1]; s=np.r_[0,np.cumsum(l[:,0])][:n]; w=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pr,axis=0),axis=1))]; tc=np.stack(np.broadcast_arrays(s[:,None],w[None],0.),-1).reshape(-1,3)+[house.g.uniform(0,60),house.g.uniform(0,60),0]
    i=np.arange((n if closed else n-1)*k); r,c=divmod(i,k); r2=(r+1)%n; c2=(c+1)%k; q=np.stack([r*k+c,r*k+c2,r2*k+c2,r2*k+c],1); A=(pr[:,0]*np.roll(pr[:,1],-1)-np.roll(pr[:,0],-1)*pr[:,1]).sum(); q=q[:,::-1] if A>0 else q
    if not closed: V=np.concatenate([V.reshape(-1,3),V[0].mean(0)[None],V[-1].mean(0)[None]]); tc=np.concatenate([tc,tc[:2]]); j=np.arange(k); e0=np.stack([j,(j+1)%k,np.full(k,n*k),np.full(k,n*k)],1); e1=np.stack([(n-1)*k+(j+1)%k,(n-1)*k+j,np.full(k,n*k+1),np.full(k,n*k+1)],1); e=np.concatenate([e0,e1]); q=np.concatenate([q,e if A>0 else e[:,[1,0,2,2]]])
    K.add(f.pts(V.reshape(-1,3)),q,m,a,tc=tc)
def sect(w,o0,o1,b=.004): return [(0,o0),(w-b,o0),(w,o0+b),(w,o1-b),(w-b,o1),(0,o1)]                  # a plain section with rounded inner edges
def sheet(K,f,outer,holes=(),m='plwall',o=0.,h=.7,out=1,a=.5):
    """flat face of a wall with openings of any outline; out=1 looks outwards"""
    v,q,_=cdt(outer,holes,h=h); K.add(f.pts(np.c_[v[:,0],np.full(len(v),o),v[:,1]]),q[:,::-1] if out>0 else q,m,a)
def cheek(K,f,loop,o0,o1,m,a=.5,skip=()):
    """inside faces of an opening, from depth o0 to o1. skip: numbers of edges left out"""
    L=np.asarray(loop,float); n=len(L); i=np.array([k for k in range(n) if k not in skip]); j=(i+1)%n; V=np.concatenate([np.c_[L[:,0],np.full(n,o0),L[:,1]],np.c_[L[:,0],np.full(n,o1),L[:,1]]]); q=np.stack([i,j,n+j,n+i],1); v=f.pts(V); c=f.p(*[L[:,0].mean(),(o0+o1)/2,L[:,1].mean()]); p=v[q]; nn=np.cross(p[:,1]-p[:,0],p[:,3]-p[:,0]); K.add(v,q if (nn*(c-p.mean(1))).sum()>0 else q[:,::-1],m,a)
def fan(K,f,loop,o,m,out=1,a=.5,tilt=0.):
    """a flat plate over an outline; tilt: old panes never stand quite true"""
    L=np.asarray(loop,float); n=len(L); c=L.mean(0); tx,tz=house.g.normal(0,tilt,2) if tilt else (0,0); V=np.vstack([L,c]); V=np.c_[V[:,0],o+(V[:,0]-c[0])*tx+(V[:,1]-c[1])*tz,V[:,1]]; i=np.arange(n); q=np.stack([i,(i+1)%n,np.full(n,n),np.full(n,n)],1); K.add(f.pts(V),q[:,[1,0,2,2]] if out>0 else q,m,a)
def plate(K,f,loop,o0,o1,m,bev=.003,a=None):
    """a board of any outline, from o0 to o1, edges rounded on both faces"""
    L=np.asarray(loop,float); I=grow(L,bev); a=house.g.random() if a is None else a; tc=[house.g.uniform(0,60),house.g.uniform(0,60),0]; n=len(L); lo,hi_=min(o0,o1),max(o0,o1); R=[(I,lo),(L,lo+bev),(L,hi_-bev),(I,hi_)]; V=np.concatenate([np.c_[p[:,0],np.full(n,o),p[:,1]] for p,o in R]); i=np.arange(3*n); r,c=divmod(i,n); q=np.stack([r*n+c,(r+1)*n+c,(r+1)*n+(c+1)%n,r*n+(c+1)%n],1); w=np.ptp(L,axis=0); T=V[:,[0,2,1]] if w[0]>w[1] else V[:,[2,0,1]]; K.add(f.pts(V),q,m,a,tc=T+tc); sheet_=lambda P,o,out:(lambda z:K.add(f.pts(np.c_[z[0][:,0],np.full(len(z[0]),o),z[0][:,1]]),z[1][:,::-1] if out else z[1],m,a,tc=(np.c_[z[0],0*z[0][:,0]] if w[0]>w[1] else np.c_[z[0][:,::-1],0*z[0][:,0]])+tc))(poly2d(P)); sheet_(I,hi_,True); sheet_(I,lo,False)
def card(c,name,P,U,V,mat,wave=.0,n=(9,7),curl=0.,seed_=0,uv=(0,0,1,1)):
    """a sheet of paper with a picture: P lower left corner, U to the right, V up (vectors with their length); the face looks to U x V"""
    P,U,V=(np.asarray(x,float) for x in(P,U,V)); r=np.random.default_rng(seed_); s,t=np.meshgrid(np.linspace(0,1,n[0]),np.linspace(0,1,n[1])); N=np.cross(U,V); N/=np.linalg.norm(N); f=r.uniform(0,6.28,4); w=wave*(np.sin(s*5.1+f[0])*np.cos(t*3.7+f[1])+.5*np.sin(s*11+t*7+f[2])); e=np.minimum(np.minimum(s,1-s)*2,1)*0+np.maximum(np.abs(s-.5)*2-.80,0)*5*np.maximum(np.abs(t-.5)*2-.75,0)*4; X=P+s[...,None]*U+t[...,None]*V+N*(np.abs(w)+wave*.6+curl*e*r.uniform(.3,1.,s.shape)*0+curl*e)[...,None]; i=np.arange((n[1]-1)*(n[0]-1)); a,b=divmod(i,n[0]-1); k=n[0]; q=np.stack([a*k+b,a*k+b+1,(a+1)*k+b+1,(a+1)*k+b],1); o=mesh(name,X.reshape(-1,3),q,mat=mat,uv=np.stack([uv[0]+s*(uv[2]-uv[0]),uv[1]+t*(uv[3]-uv[1])],-1).reshape(-1,2),coll=c); return o
def words(K,f,txt,cap,u,z,o,m='text',font=BOLD,sx=1.,space=1.,mid=True,th=0.):
    """letters on a wall, middle at u; th: thickness if they are cut out of a plate"""
    v,q,w=text2d(txt,cap,font,sx=sx,space=space); X=-(v[:,0]-(w/2 if mid else 0))+u; q=np.asarray(q); A=lambda i:np.stack([X[q[:,i]],v[q[:,i],1]],1); d1,d2=A(1)-A(0),A(2)-A(0); q=np.where((d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]<0)[:,None],q[:,::-1],q); K.add(f.pts(np.c_[X,np.full(len(v),o),v[:,1]+z]),q[:,::-1],m,.5)
    if th:
        e=np.sort(np.concatenate([q[:,[0,1]],q[:,[1,2]],q[:,[2,0]]]),1); d=np.concatenate([q[:,[0,1]],q[:,[1,2]],q[:,[2,0]]]); _,ix,ct=np.unique(e,axis=0,return_index=True,return_counts=True); b=d[ix[ct==1]]; n=len(v); V=np.concatenate([np.c_[X,np.full(n,o),v[:,1]+z],np.c_[X,np.full(n,o-th),v[:,1]+z]]); K.add(f.pts(V),np.stack([b[:,0],b[:,1],n+b[:,1],n+b[:,0]],1),m,.5)
    return w
def fielded(K,f,q,o0,o1,b,m,a=None):
    """a panel with a flat field and a broad chamfer around it, as a joiner planes it: from o0 at its edge to o1 on the field"""
    a=house.g.random() if a is None else a; q=np.asarray(q,float); I=grow(q,b); n=len(q); V=np.concatenate([np.c_[q[:,0],np.full(n,o0),q[:,1]],np.c_[I[:,0],np.full(n,o1-.0015),I[:,1]],np.c_[grow(I,.0025)[:,0],np.full(n,o1),grow(I,.0025)[:,1]]]); i=np.arange(2*n); r,c=divmod(i,n); t=[house.g.uniform(0,60),house.g.uniform(0,60),0]; w=np.ptp(q,axis=0); T=(V[:,[0,2,1]] if w[0]>w[1] else V[:,[2,0,1]])+t; K.add(f.pts(V),np.stack([r*n+c,(r+1)*n+c,(r+1)*n+(c+1)%n,r*n+(c+1)%n],1),m,a,tc=T)
    J=grow(I,.0025); K.add(f.pts(np.c_[J[:,0],np.full(n,o1),J[:,1]]),[[0,3,2,1]],m,a,tc=T[2*n:])
FLAT=np.array([[1.,0,0],[0,0,-1.],[0,1.,0]])
def reach(o,z): return max(v.co.z for v in o.data.vertices) if o else z                 # how high it reaches
def screw(K,p,d,r=.004,m='steel'): p,d=np.asarray(p,float),np.asarray(d,float); K.lathe(p,d,[(-.001,r),(.0012,r),(.002,r*.7),(.0022,0.)],12,m)
def turned(K,p0,p1,prof,n=24,m='oak'):
    """a turned piece between two points: prof = (part of the length, radius)"""
    p0,p1=np.asarray(p0,float),np.asarray(p1,float); d=p1-p0; l=np.linalg.norm(d); K.lathe(p0,d/l,[(s*l,r) for s,r in prof],n,m)
def window2(K,f,w,z,h,rise,o=-.15,m='paint',rows=3,leaf=2,handle=True,transom=None,glass='glass',fr=.052,st=.044):
    """a window that is right from both sides: fixed frame, leaves with bars, single panes a little out of true. f: frame of the wall with its zero under the middle of the opening"""
    L=arch(w,z,h,rise); mold(K,f,L,[(-.010,o-.066),(fr-.004,o-.066),(fr,o-.062),(fr,o-.020),(fr-.012,o-.020),(fr-.012,o-.004),(fr-.016,o),(-.010,o)],m); I=grow(L,fr-.010); top=z+h+rise; parts=[I]
    if transom: bx(K,f,(0,o-.030,transom),(w-2*fr+.02,.070,.060),.005,m); bx(K,f,(0,o+.010,transom+.018),(w-2*fr+.02,.022,.022),.006,m); parts=[clip(I,1,transom-.028,-1),clip(I,1,transom+.028,1)]
    for j,P in enumerate(parts):
        lf=leaf if not(transom and j==1) else leaf; u0,u1=P[:,0].min(),P[:,0].max(); us=np.linspace(u0,u1,lf+1)
        for i in range(lf):
            Q=P
            if i>0: Q=clip(Q,0,us[i]+.0015,1)
            if i<lf-1: Q=clip(Q,0,us[i+1]-.0015,-1)
            mold(K,f,Q,[(0,o-.052),(st-.012,o-.052),(st,o-.040),(st,o-.022),(st-.010,o-.012),(0,o-.012)],m); G=grow(Q,st-.004); z0,z1=G[:,1].min(),G[:,1].max(); a,b=G[:,0].min(),G[:,0].max(); nr=rows if not(transom and j==1) else 1; zs=np.linspace(z0,z1-(rise if G[:,1].max()>top-rise-.02 else 0)*.45,nr+1)
            for r in range(nr):
                g_=clip(G,1,zs[r],1) if r else G; g_=clip(g_,1,zs[r+1],-1) if r<nr-1 else g_; fan(K,f,g_,o-.031,glass,tilt=.0035)
                if r: 
                    for q,s_ in((-.018,1),(-.044,-1)): bx(K,f,((a+b)/2,o+q-.0,zs[r]),(b-a,.014,.020),.004,m)
                    bx(K,f,((a+b)/2,o-.031,zs[r]),(b-a,.016,.010),0,m)
        if lf>1:
            for u in us[1:-1]: bx(K,f,(u,o-.006,(P[:,1].min()+top)/2-.02),(.034,.014,top-P[:,1].min()-.10),.004,m); bx(K,f,(u,o-.056,(P[:,1].min()+top)/2-.02),(.030,.010,top-P[:,1].min()-.10),.003,m)
        if handle and j==0: zh=z+min(h*.42,.85); q=f.p(us[len(us)//2],o-.061,zh); bx(K,f,(us[len(us)//2],o-.063,zh),(.026,.005,.120),.002,'shine'); K.lathe(q,-f.un,[(0,.008),(.022,.007),(.030,.012),(.044,.012),(.048,.0)],16,'shine'); K.tube(np.array([q-f.un*.036,q-f.un*.038-[0,0,.05],q-f.un*.036-[0,0,.085]]),np.array([.0065,.0055,.0075]),12,'shine')
def leaf(K,f,w,h,th=.044,glass=True,m='door',low=.86,lock=1,knob='shine'):
    """a door leaf in its own frame: u from 0 (hinges) to w, o from 0 to -th, z from 0"""
    s,t_,b_=.105,.110,.215; P=lambda a,b,c,d:np.array([(a,c),(b,c),(b,d),(a,d)],float); box_=lambda u0,u1,z0,z1:bx(K,f,((u0+u1)/2,-th/2,(z0+z1)/2),(u1-u0,th,z1-z0),.003,m); box_(0,s,0,h); box_(w-s,w,0,h); box_(s,w-s,h-t_,h); box_(s,w-s,0,b_); box_(s,w-s,low-.055,low+.055); q=P(s,w-s,b_,low-.055)
    for o,sg in((-.0,1),(-th,-1)): mold(K,f,q,[(-.002,o-.016*sg),(.020,o-.016*sg),(.014,o-.006*sg),(.004,o+.003*sg),(-.006,o+.003*sg),(-.006,o)],m)
    c=grow(q,.030); plate(K,f,c,-.010,-th+.010,m,bev=.007); plate(K,f,q,-.018,-th+.018,m,bev=.001); g_=P(s,w-s,low+.055,h-t_)
    if glass:
        mold(K,f,g_,[(-.002,-.006),(.012,-.010),(.014,-.018),(.014,-th+.018),(.012,-th+.010),(-.002,-th+.006)],m); u0,u1,z0,z1=s+.012,w-s-.012,low+.067,h-t_-.012; nz=3
        for i in range(1,nz): bx(K,f,((u0+u1)/2,-th/2,z0+(z1-z0)*i/nz),(u1-u0,.026,.024),.005,m)
        bx(K,f,((u0+u1)/2,-th/2,(z0+z1)/2),(.024,.026,z1-z0),.005,m)
        for i in range(nz):
            for a,b in((u0,(u0+u1)/2),((u0+u1)/2,u1)): fan(K,f,P(a,b,z0+(z1-z0)*i/nz,z0+(z1-z0)*(i+1)/nz),-th/2,'glass',tilt=.003)
    else: q=P(s,w-s,low+.055,h-t_); [mold(K,f,q,[(-.002,o-.016*sg),(.020,o-.016*sg),(.014,o-.006*sg),(.004,o+.003*sg),(-.006,o+.003*sg),(-.006,o)],m) for o,sg in((-.0,1),(-th,-1))]; plate(K,f,grow(q,.030),-.010,-th+.010,m,bev=.007); plate(K,f,q,-.018,-th+.018,m,bev=.001)
    if lock:
        for o,sg in((0.,1),(-th,-1)):
            bx(K,f,(w-.055,o+.003*sg,1.02),(.046,.006,.230),.002,knob); p=f.p(w-.055,o+.006*sg,1.075); d=f.un*sg; K.lathe(p,d,[(0,.013),(.005,.013),(.007,.012),(.010,.0095),(.038,.0092),(.041,.0108),(.043,.0114),(.056,.0114),(.0590,.0095),(.0605,.0055),(.0608,0)],20,knob); e=-f.ux; K.tube(np.array([p+d*.0495,p+d*.0495+e*.022,p+d*.0497+e*.045,p+d*.0490+e*.070,p+d*.0470+e*.096,p+d*.0450+e*.118,p+d*.0446+e*.1225,p+d*.0445+e*.1245]),np.array([.0085,.0092,.0086,.0085,.0092,.0098,.0086,.0050]),16,knob); K.cyl(f.p(w-.055,o+.0055*sg,.965),f.p(w-.055,o+.0068*sg,.965),.0055,14,m='dark')
    for z in(.20,h/2,h-.20): K.cyl(f.p(-.004,-th-.004,z-.055),f.p(-.004,-th-.004,z+.055),.0085,14,m='iron'); [K.lathe(f.p(-.004,-th-.004,z+sg*.055),[0,0,sg],[(0,.0085),(.006,.0095),(.014,.004),(.017,0)],14,'iron') for sg in(-1,1)]; bx(K,f,(.050,-th-.002,z),(.090,.004,.085),.001,'iron')

