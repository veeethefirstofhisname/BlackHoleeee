"""the materials of the small things: the two families of the mail carriage (the same graphs, so that Unreal needs no new shader), everything else is the same with other numbers and pictures
metal(...)   paint, varnish, cast iron, brass, enamel: measured in the space of the model
stuff(...)   wood, cloth, leather, paper: a scanned picture laid along the grain (UV in metres) with wear, dirt and dust; with ink= a drawn picture is printed on it (tc)"""
from st_lib import *
TX=A+'tx/'
DUST=(.255,.225,.185)
def _img(t,f,vec,sc,cs):
    n=t('TexImage'); n.image=bpy.data.images.load(f,check_existing=True); n.image.colorspace_settings.name=cs; mp=t('Mapping',{0:vec}); mp.inputs['Scale'].default_value=sc if isinstance(sc,tuple) else (sc,)*3; t.t.links.new(mp.outputs[0],n.inputs[0]); return n.outputs[0]
def pic(name,kind):
    f=[p for p in glob.glob('%stextures/%s/%s_*'%(A,name,name)) if (kind=='nor' and '_nor_gl.' in p) or (kind=='diff' and p.rsplit('_',1)[1].split('.')[0].lower() in('diffuse','diff'))]; assert f,(name,kind); return f[0]
def _dust(t,nz,wet,n1,n2,n4,up,film):
    """how much dust lies here: a lot on what looks up, a film on the rest, less where it was wiped"""
    M=t.math; d=M('ADD',M('MULTIPLY',t.ramp(nz,[(.10,0),(.55,.55),(.95,1)]),up),M('MULTIPLY',t.ramp(n1,[(.30,.35),(.72,1)]),film)); d=M('MULTIPLY',d,t.ramp(n2,[(.28,.72),(.66,1.12)])); return M('MULTIPLY',M('MULTIPLY',d,t.ramp(n4,[(.25,.80),(.75,1.15)])),M('SUBTRACT',1.,M('MULTIPLY',wet,t.ramp(n2,[(.25,.55),(.60,1)]))),clamp=True)
def metal(name,col,rough=.35,metallic=0.,coat=0.,fade=.10,up=.75,film=.18,streak=0.,low=0.,z0=.9,z1=3.1,chips=.30,chip=(.10,.085,.07),chipm=.4,rust=0.,rustcol=(.115,.048,.020),grime=.6,wave=0.,grain=0.,gs=260.,spec=.5,dust=DUST,lowcol=(.115,.080,.052),scr=0.):
    """paint or bare metal. up/film: dust on what looks up / on the rest; streak: runs under the edge at z1; low: brown dust of the brakes near z0; chips: worn edges; rust: 0 none to 1 all; wave: sheet metal is never flat (metres); grain: rough like cast iron; scr: fine scratches"""
    m,t=material(name); M=t.math; P=OBJ(t); s=t('SeparateXYZ',{0:P}); z=s.outputs[2]; nz=t('SeparateXYZ',{0:t('NewGeometry').outputs['Normal']}).outputs[2]; a,cav,wet=ATT(t,'a'),ATT(t,'cav'),ATT(t,'wet')
    n1=noise(t,P,.85,5.,.6); n2=noise(t,P,8.,6.,.66); n3=noise(t,P,70.,4.,.62); n4=noise(t,P,520.,2.,.6); st=noise(t,t('Mapping',{0:P,3:(11.,11.,.42)}),1.,5.,.62); h=t.ramp(M('DIVIDE',M('SUBTRACT',z,z0),z1-z0),[(0,0),(1,1)])
    c=t.mix(t.ramp(n1,[(.30,0),(.70,1)]),tuple(x*(1-fade) for x in col),tuple(min(x*(1+fade)+fade*.012,1) for x in col)); c=t.mix(M('MULTIPLY',a,.10),c,tuple(x*.72 for x in col))
    edge=t.ramp(cav,[(.56,0),(1,1)]); q=M('ADD',M('ADD',M('MULTIPLY',n2,.55),M('MULTIPLY',n3,.45)),M('MULTIPLY',edge,chips)); k=t.ramp(q,[(.665,0),(.700,1)])                      # paint is gone at worn edges
    c=t.mix(M('MULTIPLY',edge,chips*.35),c,tuple(min(x*1.5+.02,1) for x in col)); c=t.mix(k,c,chip)
    r=t.ramp(M('ADD',M('ADD',M('MULTIPLY',n2,.7),M('MULTIPLY',n3,.3)),M('ADD',rust-.5,M('MULTIPLY',k,rust*.4))),[(.42,0),(.62,1)]); c=t.mix(r,c,t.mix(n3,tuple(x*.45 for x in rustcol),tuple(min(x*1.55,1) for x in rustcol)))
    g=M('MULTIPLY',t.ramp(cav,[(.05,1),(.47,0)]),grime); c=t.mix(g,c,(.030,.026,.021))
    d=_dust(t,nz,wet,n1,n2,n4,up,film); sk=M('MULTIPLY',M('MULTIPLY',t.ramp(st,[(.47,0),(.68,1)]),t.ramp(h,[(.30,.12),(.98,1)])),streak); d2=M('MAXIMUM',d,M('MULTIPLY',sk,M('SUBTRACT',1.,wet)))
    c=t.mix(M('MULTIPLY',M('MULTIPLY',t.ramp(st,[(.36,1),(.52,0)]),t.ramp(h,[(.35,0),(.98,1)])),streak*.8),c,(.022,.020,.017)); c=t.mix(d2,c,t.mix(n4,tuple(x*.80 for x in dust),tuple(min(x*1.16,1) for x in dust)))
    lo=M('MULTIPLY',M('MULTIPLY',t.ramp(h,[(0,1),(.42,0)]),t.ramp(n2,[(.30,.35),(.68,1)])),low); c=t.mix(lo,c,lowcol); al=M('MAXIMUM',M('MAXIMUM',d2,lo),r)
    sc=M('MULTIPLY',t.ramp(noise(t,t('Mapping',{0:P,3:(36.,36.,1500.),2:(.35,.2,.1)}),1.,2.,.5),[(.60,0),(.72,1)]),scr); ro=M('ADD',M('ADD',rough,M('MULTIPLY',M('SUBTRACT',n3,.5),.16)),M('MULTIPLY',sc,.18)); ro=M('ADD',M('MULTIPLY',ro,M('SUBTRACT',1.,al)),M('MULTIPLY',al,.93),clamp=True); me=M('MULTIPLY',M('ADD',M('MULTIPLY',metallic,M('SUBTRACT',1.,k)),M('MULTIPLY',k,chipm)),M('SUBTRACT',1.,al),clamp=True)
    b=t('Bump',{'Height':M('ADD',noise(t,t('Mapping',{0:P,3:(1.7,1.55,1.25)}),1.,1.5,.4),M('MULTIPLY',noise(t,t('Mapping',{0:P,3:(4.4,4.1,3.4)}),1.,1.,.4),.22)),'Strength':1.,'Distance':wave}); b=t('Bump',{'Height':M('ADD',M('MULTIPLY',noise(t,P,gs,3.,.6),grain),M('ADD',M('MULTIPLY',k,-.0004),M('ADD',M('MULTIPLY',n4,M('MULTIPLY',d2,.00045)),M('MULTIPLY',M('ADD',n2,n3),M('MULTIPLY',r,.0006))))),'Strength':1.,'Distance':1.,'Normal':b})
    t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':ro,'Metallic':me,'Specular IOR Level':spec,'Coat Weight':M('MULTIPLY',M('SUBTRACT',1.,M('MAXIMUM',al,k)),coat),'Coat Roughness':.09,'Coat Normal':b,'Normal':b})); return m
def stuff(name,tx,tile,tint=(1,1,1),sat=1.,val=1.,vari=.25,rough=.6,spec=.4,coat=0.,nor=1.,fibre=.12,fs=(7.,240.),wear=(.40,.30,.19),wearing=.5,dirt=(.045,.036,.027),dirty=.35,ds=3.,up=.6,film=.10,dust=DUST,ink=None,inkcol=(.05,.05,.055),inkr=.6,inked=1.,flat=None,rot_=0.,paint=(.5,.45,.35),painted=0.):
    """tx: a scanned picture (name of Poly Haven) or the path of an own one; tile: how many metres it covers. vari: how different the pieces are; fibre: fine lines along the grain; ink: a picture over tc (0..1), white where nothing is printed; painted: how much old paint covers the grain"""
    m,t=material(name); M=t.math; P=OBJ(t); U=t('UVMap').outputs[0]; nz=t('SeparateXYZ',{0:t('NewGeometry').outputs['Normal']}).outputs[2]; a,cav,wet=ATT(t,'a'),ATT(t,'cav'),ATT(t,'wet'); own=os.path.isabs(tx); fd=tx if own else pic(tx,'diff'); fn=(flat or TX+'st_things_flat.png') if own else pic(tx,'nor'); sc=(1./tile,)*3 if not isinstance(tile,tuple) else (1./tile[0],1./tile[1],1.)
    n1=noise(t,P,ds*.4,5.,.6); n2=noise(t,P,ds*3.,6.,.66); n4=noise(t,P,520.,2.,.6); fb=noise(t,t('Mapping',{0:U,3:(fs[0],fs[1],1.)}),1.,3.,.6)
    c=_img(t,fd,U,sc,'sRGB'); c=t('HueSaturation',{'Saturation':sat,'Value':M('ADD',val*(1-vari),M('MULTIPLY',a,val*vari*2)),'Color':c}).outputs[0]; c=t.mix(1.,c,tint,'MULTIPLY'); c=t.mix(fibre,c,t.mix(1.,c,t.ramp(fb,[(.32,.35),(.68,1.5)]),'MULTIPLY')); c=t.mix(M('MULTIPLY',t.ramp(n2,[(.28,.80),(.50,1)]),painted),c,paint)
    edge=M('MULTIPLY',t.ramp(cav,[(.55,0),(1,1)]),t.ramp(n2,[(.30,.25),(.62,1)])); c=t.mix(M('MULTIPLY',edge,wearing),c,wear)
    ro=M('ADD',rough,M('MULTIPLY',M('SUBTRACT',fb,.5),.14))
    if ink: i=_img(t,ink,t('Attribute',attribute_name='tc').outputs['Vector'],1.,'Non-Color'); f=M('MULTIPLY',M('SUBTRACT',1.,t('SeparateColor',{0:i}).outputs[0]),M('MULTIPLY',t.ramp(fb,[(.25,.72),(.55,1)]),inked),clamp=True); c=t.mix(f,c,inkcol); ro=M('ADD',M('MULTIPLY',ro,M('SUBTRACT',1.,f)),M('MULTIPLY',f,inkr))
    g=M('MAXIMUM',M('MULTIPLY',t.ramp(cav,[(.05,1),(.47,0)]),.85),M('MULTIPLY',M('MULTIPLY',t.ramp(n1,[(.38,0),(.70,1)]),t.ramp(n2,[(.34,.25),(.62,1)])),dirty)); c=t.mix(g,c,dirt)
    d=_dust(t,nz,wet,n1,n2,n4,up,film); c=t.mix(d,c,t.mix(n4,tuple(x*.80 for x in dust),tuple(min(x*1.16,1) for x in dust))); ro=M('ADD',M('MULTIPLY',ro,M('SUBTRACT',1.,d)),M('MULTIPLY',d,.94),clamp=True)
    b=t('NormalMap',{'Strength':nor,'Color':_img(t,fn,U,sc,'Non-Color')}).outputs[0]; b=t('Bump',{'Height':M('ADD',M('MULTIPLY',fb,fibre*.0008),M('MULTIPLY',n4,M('MULTIPLY',d,.0004))),'Strength':1.,'Distance':1.,'Normal':b})
    t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':ro,'Specular IOR Level':spec,'Coat Weight':M('MULTIPLY',M('SUBTRACT',1.,M('MAXIMUM',d,edge)),coat),'Coat Roughness':.16,'Normal':b})); return m
def glow(name,col,k):
    """a lamp that burns: k thousand candela per square metre in the middle of the glass, less at its edge"""
    m,t=material(name); g=t('NewGeometry'); q=t('SeparateXYZ',{0:t('VectorMath',{0:g.outputs['Normal'],1:g.outputs['Incoming']},operation='MULTIPLY').outputs['Vector']}); d=t.math('ADD',t.math('ADD',q.outputs['X'],q.outputs['Y']),q.outputs['Z']); t.surf(t('Emission',{0:t.mix(t.ramp(d,[(.2,0),(1,1)]),col,tuple(min(c*1.0+.002*max(col),1) for c in col)),1:k})); return m
PAPERS=['letters_1','letters_2','letters_3','letters_4','letters_5','envelopes_1','envelopes_2','docs','photos','night']
MET=['black','grey','galv','iron','steel','brass','chrome','alu','copper','hammer','red','blue','enamel','rubber','lacq','cast','concrete','lens','cream','greenp']
STU=['oak','pine','mahogany','teak','leather','canvas','strap','kraft','raw','felt']
NAMES=['th_'+n for n in MET+STU+PAPERS+['map','pay']]+['th_glow_red','th_glow_green','th_glow_lamp','window_glass']
class I: pass
for i,n in enumerate(NAMES): setattr(I,n[3:] if n[:3]=='th_' else 'glass',i)
def library():
    """all of them, in the order of NAMES"""
    G=metal; q=lambda n,*a,**k:metal('th_'+n,*a,**k); s=lambda n,*a,**k:stuff('th_'+n,*a,**k)
    q('black',(.0105,.0105,.011),.44,0.,.18,.14,up=.55,film=.14,chips=.24,chip=(.12,.12,.12),chipm=.6,rust=.07,grain=.00012,gs=500.,scr=.3)
    q('grey',(.145,.155,.155),.46,0.,.10,.12,up=.60,film=.20,streak=.35,z0=-1.,z1=4.,chips=.24,chip=(.20,.19,.18),chipm=.6,rust=.12,grain=.0002,gs=420.)
    q('galv',(.42,.435,.44),.50,.78,0.,.22,up=.50,film=.16,chips=0.,rust=.04,grime=.65,grain=.00012,gs=140.,scr=.4)
    q('iron',(.070,.066,.062),.50,.55,0.,.2,up=.50,film=.16,chips=.20,chip=(.22,.21,.20),chipm=.9,rust=.30,grain=.0004,gs=330.)
    q('steel',(.55,.55,.545),.29,1.,0.,.12,up=.30,film=.05,chips=0.,rust=.05,grime=.75,scr=.9)
    q('brass',(.60,.39,.14),.26,1.,0.,.16,up=.40,film=.07,chips=0.,rust=.08,rustcol=(.085,.060,.028),grime=.85,scr=.8)
    q('chrome',(.66,.655,.64),.16,1.,0.,.05,up=.22,film=.04,chips=0.,rust=.02,grime=.6,scr=1.1)
    q('alu',(.62,.625,.63),.38,1.,0.,.10,up=.40,film=.08,chips=0.,rust=0.,grime=.7,scr=.9,grain=.00015,gs=300.)
    q('copper',(.86,.40,.22),.20,1.,0.,.05,up=.0,film=.0,chips=0.,rust=0.,grime=.2)
    q('hammer',(.105,.135,.125),.28,.30,.5,.10,up=.55,film=.12,streak=.35,z0=-.3,z1=.35,chips=.30,chip=(.30,.29,.27),chipm=.8,rust=.06,grain=.0009,gs=130.,grime=.6)
    q('red',(.42,.022,.014),.30,0.,.5,.10,up=.45,film=.10,chips=.22,rust=.05,scr=.4)
    q('blue',(.012,.048,.115),.22,0.,.8,.12,up=.55,film=.10,chips=.30,chip=(.42,.42,.41),chipm=.7,grime=.6,scr=.8,wave=.0006)
    q('enamel',(.80,.79,.74),.15,0.,.5,.04,up=.40,film=.06,chips=.22,chip=(.022,.018,.022),chipm=.2,rust=.02,grime=.5)
    q('rubber',(.020,.0195,.019),.60,0.,0.,.14,up=.50,film=.14,chips=.16,chip=(.07,.068,.064),chipm=0.,grain=.0002,gs=500.,spec=.35)
    q('lacq',(.0095,.0085,.008),.18,0.,.6,.1,up=.35,film=.07,chips=.16,chip=(.06,.042,.030),chipm=0.,grime=.4,scr=.5)
    q('cast',(.20,.20,.195),.55,.35,0.,.16,up=.50,film=.14,chips=.12,chip=(.36,.35,.34),chipm=.9,rust=.05,grain=.0006,gs=260.,grime=.8)
    q('concrete',(.36,.345,.315),.90,0.,0.,.25,up=.50,film=.10,chips=.35,chip=(.44,.42,.38),chipm=0.,grain=.0014,gs=170.,spec=.3,grime=.5)
    q('lens',(.030,.031,.034),.07,0.,1.,.1,up=.35,film=.07,chips=0.,grime=.3,spec=.8)
    q('cream',(.62,.55,.40),.32,0.,.4,.08,up=.45,film=.10,chips=.28,chip=(.16,.13,.10),chipm=.3,rust=.05,scr=.5)
    q('greenp',(.022,.070,.040),.34,0.,.4,.14,up=.55,film=.12,chips=.30,chip=(.18,.16,.13),chipm=.4,rust=.06)
    s('oak','okoume_veneer',1.,(.66,.47,.28),.95,.58,.14,.40,.5,.34,.6,.26,(6.,520.),(.42,.28,.15),.50,(.030,.019,.011),.30,3.,.45,.05)
    s('pine','coated_pine',.74,(.84,.68,.50),.72,1.05,.20,.50,.45,.18,.8,.16,(7.,520.),(.36,.23,.115),.55,(.030,.021,.013),.35,3.,.50,.05)
    s('mahogany','okoume_veneer',1.,(.62,.26,.14),1.1,.58,.14,.20,.5,.80,.4,.22,(6.,520.),(.40,.22,.12),.45,(.030,.016,.010),.30,3.,.40,.04)
    s('teak','weathered_planks',1.6,(.86,.78,.66),.55,.80,.18,.74,.35,0.,.8,.28,(7.,420.),(.44,.37,.28),.40,(.045,.036,.026),.40,3.,.45,.08)
    s('leather','brown_leather',.32,(.64,.44,.31),.80,1.05,.10,.44,.45,.12,1.,0.,(30.,30.),(.27,.150,.075),.80,(.020,.013,.009),.42,5.,.40,.06)
    s('canvas','rough_linen',.27,(.34,.40,.30),.20,.60,.05,.66,.3,0.,.8,0.,(30.,30.),(.22,.23,.17),.40,(.035,.034,.026),.40,2.5,.50,.12)
    s('strap','rough_linen',.09,(.70,.60,.42),.10,.62,.10,.80,.3,0.,1.,0.,(30.,30.),(.42,.36,.25),.40,(.040,.032,.022),.45,6.,.40,.08)
    s('kraft',TX+'st_mail_kraft.png',.32,(1,1,1),1.,1.,.10,.72,.35,0.,0.,.05,(60.,60.),(.42,.30,.17),.30,(.16,.105,.055),.26,5.,.40,.06)
    s('raw','raw_plank_wall',2.5,(.86,.74,.58),.70,.78,.24,.74,.3,0.,1.,.30,(7.,420.),(.42,.31,.19),.40,(.040,.030,.021),.45,3.,.55,.10)
    s('felt','rough_linen',.16,(.10,.17,.12),.7,.62,.05,.90,.2,0.,.7,0.,(30.,30.),(.16,.20,.16),.20,(.030,.030,.026),.20,4.,.25,.05)
    for n in PAPERS: s(n,TX+'st_things_%s.png'%n,(1.,1.),(1,1,1),1.,1.,.03,.34 if n in('photos','night') else .78,.45 if n in('photos','night') else .3,0.,0.,.02,(60.,60.),(.66,.58,.44),.14,(.26,.19,.11),.05,7.,.08,.01)
    s('map',TX+'st_station_sheet_7.png',(1.,1.),(1,1,1),1.,1.,.03,.80,.3,0.,0.,.02,(60.,60.),(.62,.54,.40),.18,(.26,.19,.11),.08,7.,.10,.02)
    s('pay',TX+'st_mail_sheets.png',(1.,1.),(1,1,1),1.,1.,.03,.80,.3,0.,0.,.02,(60.,60.),(.62,.54,.40),.18,(.26,.19,.11),.08,7.,.10,.02)
    glow('th_glow_red',(1.,.0035,.0015),20.); glow('th_glow_green',(.002,1.,.030),14.); glow('th_glow_lamp',(.92,.96,1.),60.); borrow('houses','window_glass'); return [bpy.data.materials[n] for n in NAMES]
