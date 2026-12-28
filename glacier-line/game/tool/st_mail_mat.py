"""the materials of the mail carriage: two families, everything else is the same with other numbers and pictures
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
    m,t=material(name); M=t.math; P=OBJ(t); U=t('UVMap').outputs[0]; nz=t('SeparateXYZ',{0:t('NewGeometry').outputs['Normal']}).outputs[2]; a,cav,wet=ATT(t,'a'),ATT(t,'cav'),ATT(t,'wet'); own=os.path.isabs(tx); fd=tx if own else pic(tx,'diff'); fn=(flat or TX+'st_mail_flat.png') if own else pic(tx,'nor'); sc=(1./tile,)*3 if not isinstance(tile,tuple) else (1./tile[0],1./tile[1],1.)
    n1=noise(t,P,ds*.4,5.,.6); n2=noise(t,P,ds*3.,6.,.66); n4=noise(t,P,520.,2.,.6); fb=noise(t,t('Mapping',{0:U,3:(fs[0],fs[1],1.)}),1.,3.,.6)
    c=_img(t,fd,U,sc,'sRGB'); c=t('HueSaturation',{'Saturation':sat,'Value':M('ADD',val*(1-vari),M('MULTIPLY',a,val*vari*2)),'Color':c}).outputs[0]; c=t.mix(1.,c,tint,'MULTIPLY'); c=t.mix(fibre,c,t.mix(1.,c,t.ramp(fb,[(.32,.35),(.68,1.5)]),'MULTIPLY')); c=t.mix(M('MULTIPLY',t.ramp(n2,[(.28,.80),(.50,1)]),painted),c,paint)
    edge=M('MULTIPLY',t.ramp(cav,[(.55,0),(1,1)]),t.ramp(n2,[(.30,.25),(.62,1)])); c=t.mix(M('MULTIPLY',edge,wearing),c,wear)
    ro=M('ADD',rough,M('MULTIPLY',M('SUBTRACT',fb,.5),.14))
    if ink: i=_img(t,ink,t('Attribute',attribute_name='tc').outputs['Vector'],1.,'Non-Color'); f=M('MULTIPLY',M('SUBTRACT',1.,t('SeparateColor',{0:i}).outputs[0]),M('MULTIPLY',t.ramp(fb,[(.25,.72),(.55,1)]),inked),clamp=True); c=t.mix(f,c,inkcol); ro=M('ADD',M('MULTIPLY',ro,M('SUBTRACT',1.,f)),M('MULTIPLY',f,inkr))
    g=M('MAXIMUM',M('MULTIPLY',t.ramp(cav,[(.05,1),(.47,0)]),.85),M('MULTIPLY',M('MULTIPLY',t.ramp(n1,[(.38,0),(.70,1)]),t.ramp(n2,[(.34,.25),(.62,1)])),dirty)); c=t.mix(g,c,dirt)
    d=_dust(t,nz,wet,n1,n2,n4,up,film); c=t.mix(d,c,t.mix(n4,tuple(x*.80 for x in dust),tuple(min(x*1.16,1) for x in dust))); ro=M('ADD',M('MULTIPLY',ro,M('SUBTRACT',1.,d)),M('MULTIPLY',d,.94),clamp=True)
    b=t('NormalMap',{'Strength':nor,'Color':_img(t,fn,U,sc,'Non-Color')}).outputs[0]; b=t('Bump',{'Height':M('ADD',M('MULTIPLY',fb,fibre*.0008),M('MULTIPLY',n4,M('MULTIPLY',d,.0004))),'Strength':1.,'Distance':1.,'Normal':b})
    t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':ro,'Specular IOR Level':spec,'Coat Weight':M('MULTIPLY',M('SUBTRACT',1.,M('MAXIMUM',d,edge)),coat),'Coat Roughness':.16,'Normal':b})); return m
def library():
    """all of them, by name"""
    M={}; reg=lambda m:M.__setitem__(m.name,m)
    green=(.0145,.0470,.0240)
    # outside
    reg(metal('mail_green',green,.24,0.,.85,.16,up=.85,film=.13,streak=.50,low=.55,z0=.95,z1=3.06,chips=.26,chip=(.105,.045,.026),chipm=.1,wave=.0042,scr=.5))
    reg(metal('mail_cream',(.58,.47,.27),.34,0.,.6,.08,up=.85,film=.24,streak=.50,low=.55,z0=.95,z1=3.06,chips=.22,chip=(.05,.07,.045),chipm=0.,wave=.0042,scr=.3))
    reg(metal('mail_roof',(.155,.158,.155),.62,0.,0.,.14,up=.92,film=.35,streak=.30,z0=2.6,z1=3.5,chips=.22,chip=(.25,.24,.22),rust=.13,wave=.006,grain=.0003,gs=900.))
    reg(metal('mail_black',(.021,.020,.019),.44,.0,.12,.18,up=.80,film=.17,dust=(.205,.170,.130),low=.5,z0=.05,z1=1.1,chips=.30,chip=(.085,.048,.030),chipm=.3,rust=.20,grain=.00025,gs=420.,scr=.2))
    reg(metal('mail_grey',(.092,.094,.090),.42,.0,.15,.14,up=.80,film=.30,chips=.30,rust=.10,grain=.0002,gs=420.))
    reg(metal('mail_red',(.36,.020,.014),.36,0.,.3,.14,up=.75,film=.24,chips=.34,rust=.10))
    reg(metal('mail_worn',(.42,.40,.37),.30,.95,0.,.12,up=.55,film=.10,chips=.0,rust=.17,grime=.8,scr=.8))
    reg(metal('mail_rusty',(.15,.130,.115),.55,.80,0.,.2,up=.60,film=.14,rustcol=(.082,.043,.026),dust=(.205,.170,.130),chips=.0,rust=.78,grime=.7,grain=.00035,gs=300.))
    reg(metal('mail_grease',(.013,.0110,.009),.32,.1,.4,.2,up=.80,film=.20,dust=(.165,.130,.095),chips=.0,rust=.05,grain=.0012,gs=120.))
    reg(metal('mail_rubber',(.020,.019,.018),.62,0.,0.,.14,up=.70,film=.30,chips=.25,chip=(.09,.085,.078),chipm=0.,grain=.0002,gs=500.,spec=.35))
    # inside
    reg(metal('mail_iron',(.050,.049,.048),.46,.45,0.,.2,up=.55,film=.20,z0=1.05,z1=2.0,chips=.07,chip=(.105,.098,.092),chipm=.7,rust=.21,grain=.0007,gs=330.))
    reg(metal('mail_post',(.52,.45,.29),.38,0.,.35,.10,up=.55,film=.10,z0=1.05,z1=3.4,streak=.10,chips=.32,chip=(.11,.075,.05),chipm=.2,rust=.05,scr=.4))
    reg(metal('mail_brass',(.60,.39,.14),.27,1.,0.,.16,up=.55,film=.10,chips=0.,rust=.10,rustcol=(.085,.060,.028),grime=.85,scr=.8))
    reg(metal('mail_steel',(.50,.49,.47),.26,1.,0.,.10,up=.50,film=.08,chips=0.,rust=.09,grime=.8,scr=1.))
    reg(metal('mail_alu',(.66,.66,.65),.34,1.,0.,.08,up=.50,film=.08,chips=0.,rust=0.,grime=.7,scr=1.4))
    reg(metal('mail_enamel',(.74,.72,.66),.14,0.,.5,.05,up=.55,film=.07,chips=.34,chip=(.022,.018,.022),chipm=.2,rust=.03,grime=.5))
    reg(metal('mail_enamelb',(.018,.036,.105),.13,0.,.5,.08,up=.55,film=.07,chips=.34,chip=(.020,.017,.020),chipm=.2,rust=.03,grime=.5))
    reg(metal('mail_lino',(.060,.016,.011),.36,0.,.10,.16,up=.42,film=.08,chips=.25,chip=(.16,.09,.05),chipm=0.,grain=.00012,gs=700.,scr=1.2))
    reg(metal('mail_coal',(.010,.010,.011),.48,.0,.15,.4,up=.35,film=.08,chips=0.,grain=.004,gs=60.))
    reg(metal('mail_wax',(.70,.62,.44),.42,0.,.2,.06,up=.30,film=.05,chips=0.,grime=.3,spec=.5))
    reg(metal('mail_seal',(.24,.016,.013),.32,0.,.3,.10,up=.35,film=.05,chips=0.,grime=.5))
    reg(metal('mail_enamelg',(.010,.046,.030),.15,0.,.5,.08,up=.60,film=.08,chips=.30,chip=(.020,.017,.020),chipm=.2,rust=.03,grime=.5))
    reg(metal('mail_hammer',(.022,.060,.046),.24,.35,.6,.10,up=.50,film=.07,chips=.30,chip=(.30,.29,.27),chipm=.8,grain=.0011,gs=115.,grime=.5))
    reg(metal('mail_tin',(.40,.41,.41),.40,.92,0.,.16,up=.42,film=.10,z0=1.05,z1=2.6,chips=0.,rust=.13,grime=.7,scr=.6,wave=.003))
    reg(metal('mail_tinb',(.092,.095,.103),.42,.60,.05,.2,up=.50,film=.20,z0=1.05,z1=3.4,chips=.24,chip=(.20,.19,.18),chipm=.8,rust=.24,grime=.6,wave=.002))
    reg(metal('mail_bark',(.060,.043,.030),.88,0.,0.,.35,up=.40,film=.12,chips=.2,chip=(.15,.095,.055),chipm=0.,grain=.0045,gs=52.,spec=.25))
    reg(metal('mail_sand',(.30,.245,.17),.92,0.,0.,.15,up=.30,film=.1,chips=0.,grain=.0016,gs=420.,spec=.25))
    reg(metal('mail_dry',(.30,.205,.085),.84,0.,0.,.35,up=.25,film=.08,chips=.2,chip=(.16,.095,.040),chipm=0.,spec=.25))
    reg(metal('mail_goldb',(.40,.27,.075),.42,.65,0.,.15,up=.40,film=.10,chips=0.,rust=.03,rustcol=(.085,.060,.028),grime=.8))
    reg(metal('mail_lead',(.20,.20,.205),.48,.85,0.,.12,up=.35,film=.06,chips=0.,rust=0.,grime=.9,scr=.8))
    reg(metal('mail_lacq',(.011,.010,.010),.16,0.,.7,.1,up=.50,film=.10,chips=.25,chip=(.07,.05,.035),chipm=0.,grime=.4))
    # wood: boards take one plank of the picture each
    reg(stuff('mail_varnish','wood_floor_worn',2.,(.78,.68,.52),.92,.72,.17,.36,.5,.45,.7,.16,(8.,420.),(.30,.17,.075),.45,(.030,.019,.011),.38,2.2,.45,.05))
    reg(stuff('mail_floor','wood_floor_worn',2.,(.66,.60,.52),.42,.62,.20,.66,.35,0.,1.,.30,(8.,420.),(.23,.185,.135),.55,(.026,.021,.016),.62,2.2,.46,.05))
    reg(stuff('mail_oak','okoume_veneer',1.,(.70,.50,.30),.95,.62,.16,.38,.5,.38,.6,.26,(6.,520.),(.42,.28,.15),.60,(.030,.019,.011),.30,3.,.50,.05))
    reg(stuff('mail_pine','coated_pine',.74,(.90,.74,.56),.72,1.10,.20,.44,.45,.25,.8,.16,(7.,520.),(.36,.23,.115),.65,(.030,.021,.013),.35,3.,.50,.05))
    reg(stuff('mail_raw','raw_plank_wall',2.5,(.86,.74,.58),.70,.78,.24,.74,.3,0.,1.,.30,(7.,420.),(.42,.31,.19),.40,(.040,.030,.021),.45,3.,.55,.10))
    reg(stuff('mail_leather','brown_leather',.32,(.72,.52,.38),.80,1.05,.10,.44,.45,.12,1.,0.,(30.,30.),(.27,.150,.075),.80,(.020,.013,.009),.42,5.,.40,.06))
    reg(stuff('mail_wool','poly_wool_herringbone',.20,(.10,.125,.185),.25,.95,.05,.92,.2,0.,1.2,0.,(30.,30.),(.052,.056,.070),.35,(.020,.020,.022),.20,4.,.42,.10))
    reg(stuff('mail_blanket','poly_wool_herringbone',.20,(.40,.37,.33),.35,.95,.05,.94,.2,0.,1.4,0.,(30.,30.),(.24,.22,.19),.30,(.040,.034,.028),.35,4.,.40,.10))
    reg(stuff('mail_tarp','rough_linen',.27,(.40,.40,.26),.15,.52,.05,.70,.3,0.,.8,0.,(30.,30.),(.20,.20,.145),.40,(.035,.032,.024),.40,2.5,.62,.16))
    reg(stuff('mail_strap','rough_linen',.09,(.70,.60,.42),.10,.62,.10,.80,.3,0.,1.,0.,(30.,30.),(.42,.36,.25),.40,(.040,.032,.022),.45,6.,.40,.08))
    reg(stuff('mail_paper',TX+'st_mail_papers.png',(1.,1.),(1,1,1),1.,1.,.05,.78,.3,0.,0.,.03,(60.,60.),(.62,.54,.40),.18,(.24,.17,.095),.16,7.,.34,.04))
    reg(stuff('mail_sheet',TX+'st_mail_sheets.png',(1.,1.),(1,1,1),1.,1.,.03,.80,.3,0.,0.,.03,(60.,60.),(.62,.54,.40),.18,(.26,.19,.11),.14,7.,.26,.04))
    reg(stuff('mail_kraft',TX+'st_mail_kraft.png',.32,(1,1,1),.74,.94,.14,.72,.35,0.,0.,.05,(60.,60.),(.42,.30,.17),.30,(.16,.105,.055),.26,5.,.50,.08))
    reg(stuff('mail_card',TX+'st_mail_kraft.png',.22,(.42,.25,.15),1.,1.,.06,.44,.45,.15,0.,.05,(60.,60.),(.36,.25,.15),.75,(.030,.019,.012),.35,5.,.50,.08))
    reg(stuff('mail_pages',TX+'st_mail_kraft.png',.32,(1.20,1.30,1.60),.55,1.05,.05,.80,.3,0.,0.,.55,(3.,2600.),(.60,.50,.35),.25,(.24,.17,.10),.30,7.,.40,.06))
    reg(stuff('mail_cover','rough_linen',.16,(.070,.085,.125),.6,.85,.12,.74,.3,0.,.6,0.,(30.,30.),(.24,.22,.19),.65,(.030,.026,.020),.30,6.,.50,.08))
    reg(stuff('mail_cover2','rough_linen',.16,(.20,.050,.036),.9,.85,.12,.70,.3,0.,.6,0.,(30.,30.),(.36,.24,.17),.65,(.030,.022,.016),.30,6.,.50,.08))
    reg(stuff('mail_tick',TX+'st_mail_tick.png',.28,(1,1,1),.85,.86,.05,.84,.25,0.,1.,0.,(30.,30.),(.46,.40,.30),.35,(.055,.043,.030),.50,3.,.46,.09,flat=pic('rough_linen','nor')))
    reg(stuff('mail_rag','rough_linen',.16,(.92,.66,.20),.35,.80,.05,.86,.25,0.,1.,0.,(30.,30.),(.62,.50,.24),.30,(.10,.075,.040),.40,6.,.12,.03))
    # the same with something printed or written on it
    reg(stuff('mail_board','wood_floor_worn',2.,(1.,.95,.80),.10,1.42,.05,.52,.45,.22,.55,.10,(8.,420.),(.34,.255,.155),.42,(.105,.078,.046),.34,2.4,.45,.07,paint=(.60,.515,.365),painted=.74,ink=TX+'st_mail_pencil.png',inkcol=(.036,.036,.041),inkr=.34))
    reg(stuff('mail_canvas','rough_linen',.27,(.74,.64,.45),.08,.70,.09,.86,.25,0.,1.,0.,(30.,30.),(.46,.39,.28),.35,(.060,.046,.030),.42,4.,.42,.08,ink=TX+'st_mail_stencil.png',inkcol=(.022,.022,.026),inkr=.80,inked=.88))
    reg(stuff('mail_crate','raw_plank_wall',2.5,(.80,.66,.48),.72,.74,.20,.78,.3,0.,1.,.30,(7.,420.),(.42,.31,.19),.45,(.040,.030,.021),.45,3.,.60,.12,ink=TX+'st_mail_stencil.png',inkcol=(.020,.020,.022),inkr=.75,inked=.85))
    return M
