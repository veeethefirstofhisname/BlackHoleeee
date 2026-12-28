"""what the signs are made of: the two families of the small things (metal, stuff) and the stone of the quay (hewn), all with other numbers, so that Unreal needs no new shader"""
import st_things_mat as TM; from st_things_mat import metal,stuff,glow; from st_lib import *
MOSS=(.052,.062,.018); LICH=(.30,.30,.22); SOOT=(.020,.018,.016)
def hewn(name,base,speck=1.,tone=.30,stain=.35,moss=1.,rough=.80,bump=1.,warm=.0,lich=.5):
    """the stone of the quay (copied from st_quay_mat.py, the same graph): layers a, edge dirt, path rust, wet damp and algae, mead moss"""
    m,t=material(name); P=OBJ(t); a=ATT(t,'a'); M=lambda x,y:t.math('MULTIPLY',x,y); v=t('VectorMath',{0:P,1:t('CombineXYZ',{0:M(a,91.),1:M(a,37.),2:M(a,13.)})},operation='ADD').outputs[0]; col=lambda k,q=(1,1,1):tuple(min(x*k*y,1) for x,y in zip(base,q))
    from b_house import bw
    from scene import tex
    k=bw(t,tex(t,'rock_boulder_dry','diff',v,.55,True)); c=t.mix(t.ramp(k,[(.08,0),(.50,1)]),col(.70),col(1.20)); c=t.mix(1,c,t.mix(a,(1-tone,1-tone*.95,1-tone*.85),(1+tone*.6,1+tone*(.6-warm),1+tone*(.55-2*warm))),'MULTIPLY')
    f,f2=noise(t,v,230.,3.,.75),noise(t,v,105.,3.,.7); c=t.mix(M(t.ramp(f,[(.36,1),(.44,0)]),.60*speck),c,col(.22)); c=t.mix(M(t.ramp(f2,[(.58,0),(.68,1)]),.45*speck),c,col(1.7))
    n=noise(t,v,1.7,7.,.68); c=t.mix(M(t.ramp(n,[(.42,0),(.72,1)]),stain),c,col(.38,(1.,.94,.80))); n2=noise(t,v,7.,6.,.7)
    li=noise(t,v,19.,5.,.62); c=t.mix(M(M(t.ramp(li,[(.60,0),(.66,1)]),t.ramp(n2,[(.48,0),(.60,1)])),lich),c,(.40,.41,.34)); e=ATT(t,'edge'); c=t.mix(M(t.ramp(t.math('ADD',e,M(t.math('SUBTRACT',n2,.5),.9)),[(.15,0),(1.05,1)]),.80),c,(.052,.043,.030))
    r=ATT(t,'path'); c=t.mix(M(t.ramp(t.math('ADD',r,M(t.math('SUBTRACT',n2,.5),.6)),[(.12,0),(.75,1)]),.75),c,(.190,.074,.022)); w=ATT(t,'wet'); d=t.ramp(w,[(.05,0),(.45,1)]); al=t.ramp(t.math('ADD',w,M(t.math('SUBTRACT',n2,.5),.35)),[(.60,0),(.92,1)]); c=t.mix(M(d,.62),c,(.030,.028,.022)); g=t.mix(t.ramp(li,[(.35,0),(.65,1)]),(.026,.034,.010),(.085,.090,.028)); c=t.mix(M(al,.86),c,g)
    mo=noise(t,P,46.,5.,.75); mk=t.ramp(t.math('ADD',ATT(t,'mead'),t.math('ADD',M(t.math('SUBTRACT',n2,.5),1.1),M(t.math('SUBTRACT',mo,.5),.5))),[(.46,0),(.72,1)]); mk=M(mk,moss); c=t.mix(mk,c,t.mix(t.ramp(mo,[(.32,0),(.66,1)]),(.022,.030,.007),(.115,.125,.028)))
    h=t.math('ADD',t.math('ADD',M(noise(t,v,60.,4.,.7),.8),M(tex(t,'rock_boulder_dry','disp',v,.55,True),1.2)),M(t.math('MULTIPLY',mk,mo),2.2)); ro=t.math('SUBTRACT',t.math('ADD',rough,M(f,.12)),M(d,.42)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':ro,'Specular IOR Level':.36,'Normal':t('Bump',{'Height':h,'Strength':.6*bump,'Distance':.006})})); return m
MET='galv zinc iron rust head black white cream red yellow blue green grey enam enamb rubber brass alu lens refl'.split(); STU='beam plank board post wood pole table'.split(); STO='conc concd gran'.split()
NAMES=['sg_'+n for n in MET+STU+STO]+['sg_glow_red','sg_glow_lamp','window_glass']
class I: pass
for i_,n_ in enumerate(NAMES): setattr(I,n_[3:] if n_[:3]=='sg_' else 'glass',i_)
STONY=(I.conc,I.concd,I.gran)
DRY=()
def library():
    """all of them, in the order of NAMES. Outside the dust of the rooms is something else: grey green lichen on what looks up, moss at the foot"""
    def q(n,*a,**k): return metal('sg_'+n,*a,**{**dict(up=.55,film=.10,dust=LICH,low=.75,z0=-.05,z1=1.0,lowcol=MOSS),**k})
    def s(n,*a,**k): return stuff('sg_'+n,*a,**{**dict(dust=LICH),**k})
    q('galv',(.36,.375,.38),.52,.72,0.,.24,up=.35,film=.10,chips=.10,chip=(.16,.070,.030),chipm=0.,rust=.10,rustcol=(.17,.080,.034),grime=.70,grain=.00012,gs=140.,scr=.4)
    q('zinc',(.30,.31,.315),.58,.55,0.,.24,up=.40,film=.14,chips=.0,rust=.05,grime=.7,wave=.0012,scr=.4)
    q('iron',(.060,.052,.046),.58,.45,0.,.22,up=.30,film=.08,chips=.30,chip=(.19,.17,.15),chipm=.8,rust=.42,rustcol=(.135,.058,.024),grain=.0005,gs=300.,low=.25)
    q('rust',(.090,.047,.027),.80,.10,0.,.30,up=.22,film=.06,chips=.14,chip=(.20,.15,.11),chipm=.5,rust=.72,rustcol=(.150,.062,.024),grain=.0009,gs=230.,low=.5)
    q('head',(.30,.27,.25),.42,.75,0.,.20,up=.0,film=.0,chips=0.,rust=.36,rustcol=(.17,.072,.028),grain=.0003,gs=260.,low=0.)
    q('black',(.014,.014,.0145),.46,0.,.10,.14,up=.50,film=.12,chips=.30,chip=(.105,.048,.022),chipm=0.,rust=.10,grain=.00012,gs=420.,scr=.3,low=.12)
    q('white',(.66,.655,.62),.46,0.,.10,.10,up=.55,film=.10,streak=.40,z0=-.05,z1=2.6,chips=.34,chip=(.125,.058,.026),chipm=0.,rust=.08,grime=.9,scr=.3,low=.45)
    q('cream',(.55,.49,.36),.52,0.,.05,.12,up=.50,film=.12,streak=.35,z1=2.6,chips=.34,chip=(.20,.165,.12),chipm=0.,rust=.03,grime=.9)
    q('red',(.33,.026,.017),.46,0.,.10,.20,up=.50,film=.12,streak=.25,z1=2.6,chips=.32,chip=(.10,.050,.026),chipm=0.,rust=.07,grime=.8,scr=.3)
    q('yellow',(.60,.345,.016),.42,0.,.15,.14,up=.50,film=.09,streak=.22,z1=2.8,chips=.22,chip=(.34,.33,.30),chipm=.5,rust=.0,grime=.8,scr=.5,low=0.)
    q('blue',(.016,.060,.160),.40,0.,.2,.16,up=.50,film=.12,streak=.3,z1=2.8,chips=.30,chip=(.12,.055,.026),chipm=0.,rust=.06,grime=.7,scr=.4,low=0.)
    q('green',(.026,.062,.040),.50,0.,.08,.24,up=.45,film=.12,streak=.45,z0=-.3,z1=4.2,chips=.44,chip=(.120,.054,.024),chipm=0.,rust=.26,rustcol=(.15,.064,.026),grime=.8,grain=.0003,gs=300.,low=.55,lowcol=(.105,.050,.024),wave=.004)
    q('grey',(.21,.22,.215),.48,0.,.08,.14,up=.50,film=.12,streak=.4,z1=2.4,chips=.32,chip=(.115,.052,.024),chipm=0.,rust=.12,grime=.8,grain=.0002,gs=380.)
    q('enam',(.72,.71,.66),.17,0.,.5,.06,up=.45,film=.05,streak=.22,z0=-.4,z1=3.2,chips=.30,chip=(.050,.026,.016),chipm=0.,rust=.02,grime=.7,low=0.)
    q('enamb',(.012,.030,.085),.18,0.,.5,.08,up=.45,film=.06,streak=.20,z0=-.4,z1=3.2,chips=.30,chip=(.050,.026,.016),chipm=0.,rust=.02,grime=.6,low=0.)
    q('rubber',(.022,.021,.020),.70,0.,0.,.14,up=.45,film=.12,chips=.16,chip=(.07,.068,.064),chipm=0.,grain=.0003,gs=400.,spec=.35)
    q('brass',(.42,.28,.11),.38,.9,0.,.20,up=.35,film=.10,chips=0.,rust=.16,rustcol=(.070,.070,.040),grime=.85,scr=.8,low=0.)
    q('alu',(.56,.565,.57),.44,.92,0.,.12,up=.40,film=.10,chips=0.,rust=0.,grime=.7,scr=.8,grain=.00015,gs=300.,low=0.)
    q('lens',(.16,.006,.004),.10,0.,1.,.1,up=.35,film=.08,chips=0.,grime=.4,spec=.8,low=0.)
    q('refl',(.50,.30,.030),.22,.15,.6,.1,up=.35,film=.10,chips=0.,grime=.5,spec=.8,low=0.,grain=.0006,gs=420.)
    s('beam','old_wooden_floor_01',1.2,(.40,.34,.28),.55,.52,.30,.86,.3,0.,1.,.34,(7.,300.),(.24,.17,.11),.55,(.018,.014,.010),.60,2.6,.40,.10)
    s('plank','raw_plank_wall',1.9,(.72,.70,.67),.38,.80,.30,.84,.3,0.,1.,.32,(7.,420.),(.36,.31,.25),.45,(.045,.040,.030),.42,2.4,.62,.10,dust=(.150,.160,.085))
    s('board','coated_pine',.74,(.66,.52,.38),.75,.74,.24,.72,.35,0.,.9,.28,(7.,420.),(.34,.24,.15),.45,(.035,.027,.019),.40,2.6,.45,.08)
    s('post','raw_plank_wall',1.9,(.70,.66,.60),.35,.66,.30,.88,.25,0.,1.2,.36,(7.,300.),(.33,.29,.24),.45,(.040,.036,.026),.50,2.6,.75,.14,dust=(.135,.150,.060))
    s('wood','coated_pine',.74,(.70,.56,.40),.75,.86,.22,.70,.35,.05,.9,.22,(7.,420.),(.32,.24,.155),.50,(.030,.023,.015),.42,2.8,.45,.08)
    s('pole','coated_pine',.74,(1.0,.95,.85),.35,.72,.26,.82,.3,0.,1.,.30,(7.,340.),(.36,.33,.29),.45,(.036,.032,.025),.45,2.8,.55,.12,dust=(.150,.160,.085))
    s('table',TM.TX+'st_signs_table.png',(1.,1.),(1,1,1),1.,1.,.02,.72,.3,0.,0.,.02,(60.,60.),(.60,.54,.42),.10,(.26,.21,.13),.10,6.,.05,.02,dust=(.40,.38,.32))
    hewn('sg_conc',(.330,.318,.285),speck=.30,tone=.16,stain=.40,rough=.86,bump=1.1,lich=.65); hewn('sg_concd',(.215,.200,.172),speck=.22,tone=.18,stain=.55,rough=.84,bump=1.0,lich=.30,moss=.45); hewn('sg_gran',(.315,.312,.300),speck=1.,tone=.22,stain=.36,rough=.80,bump=.9,lich=.6)
    glow('sg_glow_red',(1.,.012,.004),3.5); glow('sg_glow_lamp',(1.,.60,.20),4.2); borrow('houses','window_glass'); return [bpy.data.materials[n] for n in NAMES]
