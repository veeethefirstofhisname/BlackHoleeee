"""skin as it is measured on people: every face gets a real colour (the skin pictures alone are far too orange), blood in cheeks, nose and ears,
the grey shadow of a shaved beard, moles and freckles. used when people are made (cast.py) and when they are loaded (train.py)"""
import os,numpy as np
from mats import *
# middle colour of the face in each skin picture, linear light
FACE_OF={'young_caucasian_male':(.791,.429,.258),'middleage_caucasian_male':(.672,.376,.227),'old_caucasian_male':(.784,.413,.227),'young_caucasian_female':(.753,.485,.337),'young_caucasian_female2':(.768,.445,.309),'middleage_caucasian_female':(.694,.413,.275),'old_caucasian_female':(.680,.413,.283),'mindfront_skin_male_african_middleage':(.165,.060,.032),'middleage_african_female':(.138,.041,.020),'young_asian_male':(.638,.366,.235),'young_asian_female':(.776,.468,.305),'cutoff3d_indian_female_skin':(.604,.309,.191),'onlytheghosts_middle_aged_eurasian_female':(.730,.440,.292)}
# skin measured on the forehead and cheek: lightness, red, yellow (CIE Lab); then blood, beard shadow, freckles, moles, age
P_=lambda lab,blood=.6,beard=0.,freck=0.,mole=.35,age=.3:(lab,blood,beard,freck,mole,age)
WHO={'p00':P_((66,11,15),.55),'p01':P_((62,14,16),.95,.18,.12,.6,.9),'p02':P_((65,12,15),.7,0,.10,.6,.9),'p03':P_((65,10,16.5),.45),'p04':P_((41,12.5,16.5),.30),'p05':P_((51,12.5,19),.35),'p06':P_((67,11.5,14.5),.65,0,.25),'p07':P_((64,10.5,16.5),.45,mole=.5,age=.5),'p08':P_((65,12.5,15),.75,0,.12,.6,1.),
'p09':P_((64,13,15.5),.75,.62,.30,.5),'p10':P_((38,11,14.5),.28,.42),'p11':P_((61,11,18),.40,.32),'p12':P_((62,14,15.5),.80,.50,.05,.5,.6),'p13':P_((59,11.5,18.5),.40,.40),'p14':P_((66,14,14),.95,.35,.65,.3,.5),'p15':P_((64,12.5,15.5),.75,.12,.10,.6,1.),'p16':P_((66,12.5,14.5),.70,0,.50),'p17':P_((60,13,17),.60,.85,0.,.5,.5),'driver':P_((60,14,17),.75,.85,.05,.5,.5)}
def lab(L,a,b):
    fy=(L+16)/116; f=np.array([fy+a/500,fy,fy-b/200]); d=6/29; return np.array([[3.2406,-1.5372,-.4986],[-.9689,1.8758,.0415],[.0557,-.2040,1.0570]])@(np.where(f>d,f**3,3*d*d*(f-4/29))*np.array([.95047,1.,1.08883]))
def complexion(name,path,who):
    """name of the material, the skin picture, whose skin"""
    (L_,a_,b_),blood,beard,freck,mole,age=WHO[who]; ref=np.array(FACE_OF[os.path.basename(os.path.dirname(path))]); tint=tuple(float(v) for v in lab(L_,a_,b_+(1.3 if L_>55 else .5))*1.03/ref); m,t=material(name)
    im=t('TexImage'); im.image=bpy.data.images.load(path,check_existing=True); im.interpolation='Cubic'; P=OBJ(t); c=t.mix(1,im.outputs[0],tint,'MULTIPLY')
    def zone(f): i=t('TexImage'); i.image=bpy.data.images.load(ROOT+'assets/'+f,check_existing=True); i.image.colorspace_settings.name='Non-Color'; return i.outputs[0]
    z=t('SeparateColor',{0:zone('zones.png')}); red,brd,eye=z.outputs[0],z.outputs[1],z.outputs[2]; oil=zone('zones2.png'); dark=L_<48; face=t.math('MAXIMUM',red,t.math('MULTIPLY',oil,.7)); mul=lambda f,x,col:t.mix(f,x,t.mix(1,x,col,'MULTIPLY')); amt=lambda f,k:t.math('MULTIPLY',f,k,clamp=True)
    # blood under the skin comes in clouds, small and large
    n1=t.ramp(noise(t,P,30.,5.,.62),[(.36,.45),(.66,1.)]); c=mul(amt(t.math('MULTIPLY',red,n1),blood),c,(1.05,.74,.70) if not dark else (1.02,.80,.80)); c=mul(amt(t.ramp(noise(t,P,14.,3.,.5),[(.45,0),(.75,1)]),.13*blood),c,(1.02,.80,.76)); c=mul(amt(t.ramp(noise(t,P,42.,5.,.6),[(.42,0),(.72,1)]),.16*blood),c,(1.02,.84,.80))
    c=mul(amt(eye,.42+.3*age),c,(.80,.70,.78))
    if beard: st=t.ramp(noise(t,P,620.,2.,.5),[(.36,.55),(.62,1.)]); c=mul(amt(t.math('MULTIPLY',brd,st),beard),c,(.50,.53,.60) if not dark else (.42,.42,.44))
    c=t.mix(1,c,t.ramp(noise(t,P,150.,5.,.62),[(.30,(.90,.87,.85)),(.52,(1.,1.,1.)),(.74,(1.07,1.05,1.04))]),'MULTIPLY')
    li=t('Attribute'); li.attribute_name='limb'; li=li.outputs['Fac']
    if freck: c=mul(amt(t.math('MULTIPLY',t.ramp(noise(t,P,330.,3.,.5),[(.58,0),(.68,1)]),t.math('ADD',t.math('MULTIPLY',face,.9),t.math('MULTIPLY',li,.45),clamp=True)),freck),c,(.62,.42,.30))
    v=t('TexVoronoi',{'Vector':P,'Scale':13.}); v.feature='F1'; vc=t('SeparateColor',{0:v.outputs[1]}); size=t.math('ADD',.007,t.math('MULTIPLY',vc.outputs[1],.011)); spot=t.math('MULTIPLY',t.math('LESS_THAN',v.outputs[0],size),t.math('LESS_THAN',vc.outputs[0],mole)); c=t.mix(t.math('MULTIPLY',spot,.72),c,t.mix(1,c,(.34,.20,.14),'MULTIPLY'))
    c=mul(amt(t.ramp(noise(t,P,190.,3.),[(.60,0),(.70,1)]),.16*age),c,(.52,.36,.27))                                                             # age spots
    c=mul(t.math('MULTIPLY',t.math('MULTIPLY',t.ramp(noise(t,P,24.,6.,.62),[(.38,0),(.70,1)]),.15),li),c,(1.04,.82,.76))                              # arms: hardly mottled
    por=t('TexVoronoi',{'Vector':P,'Scale':820.}); por.feature='F1'; por=t.ramp(por.outputs[0],[(.0,0),(.38,1)]); f=noise(t,t('Mapping',{0:P,3:(1.,1.,2.2)}),260.,6.,.62); h=t.math('ADD',t.math('MULTIPLY',por,.55),t.math('MULTIPLY',f,.9+age)); bu=t('Bump',{'Height':t.math('ADD',h,t.math('MULTIPLY',noise(t,P,70.,3.,.55),1.6)),'Strength':.62,'Distance':.00055})
    r=t.math('ADD',t.math('ADD',.44,t.math('MULTIPLY',li,.10)),t.math('MULTIPLY',noise(t,P,95.,5.,.65),.20)); r=t.math('SUBTRACT',r,t.math('MULTIPLY',oil,.17)); s=t('BsdfPrincipled',{'Base Color':c,'Roughness':r,'Specular IOR Level':.40,'Subsurface Weight':.8,'Subsurface Radius':(1.,.34,.18) if not dark else (1.,.42,.26),'Subsurface Scale':.0021 if not dark else .0013,'Coat Weight':t.math('MULTIPLY',oil,.16),'Coat Roughness':.30,'Normal':bu}); t.surf(s); return m
def renew(coll,base={}):
    """gives everybody in a loaded collection the new skin; the clothes and the layer under them stay as they are"""
    for o in coll.all_objects:
        if o.type!='MESH' or not o.name.split('.')[0].endswith('_skin_f'): continue
        k=o.name.split('_skin_f')[0]; who=base.get(k,k); m=o.data.materials
        if who not in WHO or not m or not m[0] or m[0].name.startswith('real_'): continue
        q=[n.image.filepath for n in m[0].node_tree.nodes if n.type=='TEX_IMAGE' and n.image]; assert len(m)>1 and m[1].name.startswith('underlayer'),o.name; m[0]=complexion('real_'+k,bpy.path.abspath(q[0]),who)
