"""the persons of the game: who they are, told in plain numbers. gp.py builds them, gp_tailor.py sews what they wear, gp_hair.py grows their hair, gp_skin.py makes skin and eyes.
A new person: copy the entry of somebody similar, change it, run  gp.py -- <who>  and look at the pictures. All settings are explained in the head of gp.py."""
S=lambda **k:k
def age_of(years): return .1875+(years-10)*.3125/15 if years<25 else .5+(years-25)*.5/65          # years -> the scale of the MakeHuman body (.1875: 10 years, .5: 25, 1: 90)
GP={}
GP['tomas']=S(sex=.98,years=22.5,tall=1.81,race=(0,1,0),weight=.50,muscle=.60,height=.62,face=102,smile=.12,shape={'eyes/l-eye-scale-incr':.40,'eyes/r-eye-scale-incr':.40},
    skin='young_caucasian_male',lab=(63.5,13,15.5),blood=.70,shave=.45,freckles=.12,moles=.45,eyes='bluegreen',
    hair=S(kind='short',top=.044,sides=.019,nape=.010,mel=.46,red=.16,n=54000),brows=S(card='eyebrow011',wide=2.9,long=6.4,dark=1.05),
    wear=[S(kind='pants',cut='work',col=(.034,.036,.041),second=(.017,.018,.020),dirt=.25),S(kind='tee',col=(.42,.43,.43)),S(kind='jacket',col=(.021,.038,.053))],
    old=[('toigo_ankle_boots_male',{})])
GP['mira']=S(sex=.02,years=22.5,tall=1.69,race=(0,1,0),weight=.46,muscle=.44,height=.55,face=104,smile=.16,
    shape={'head/head-age-decr':.30,'chin/chin-width-decr':.35,'chin/chin-bones-decr':.25,'chin/chin-jaw-drop-decr':.20,'nose/nose-scale-horiz-decr':.30,'eyes/l-eye-scale-incr':.30,'eyes/r-eye-scale-incr':.30,'head/head-oval':.25,'cheek/l-cheek-volume-incr':.20,'cheek/r-cheek-volume-incr':.20},
    skin='young_caucasian_female2',lab=(66,11.5,15),blood=.60,shave=0.,freckles=.30,moles=.40,eyes='green',
    hair=S(kind='tied',style='bun',mel=.58,red=.24,front=-.007),brows=S(card='eyebrow001',wide=3.0,long=7.0),
    wear=[S(kind='pants',cut='wide',col=(.235,.185,.125),stuff='linen'),S(kind='shirt',col=(.62,.59,.53))],
    old=[('shoes05',{})],things=[S(kind='camera')])
# ------------------------------------------------------------------ the others
JEANS=lambda c=(.040,.066,.118),**k:S(kind='pants',cut='plain',stuff='denim',col=c,stitch=(.42,.25,.09),**{**dict(wash=.5),**k})
PLAIN=lambda c,stuff='twill',**k:S(kind='pants',cut='plain',stuff=stuff,col=c,**k)
SUIT=lambda c,stuff='suiting',**k:S(kind='jacket',stuff=stuff,col=c,pockets=False,zip_=False,collar=(.026,.058,.080),dirt=0.,wash=.12,**k)
KNIT=lambda c,**k:S(kind='jacket',stuff='knit',col=c,pockets=False,zip_=False,collar=(.020,.022,.030),dirt=0.,wash=.2,**k)
CHECK=lambda p,sh,*cl:[(p,p,sh,c) for c in cl]
MAN=dict(sex=.98,race=(0,1,0),muscle=.54,height=.55,skin='young_caucasian_male',lab=(63,13.5,16),blood=.65,shave=.35,freckles=.12,moles=.40,smile=.12,shape={},character=.70)
SOFT={'head/head-oval':.35,'chin/chin-width-decr':.30,'chin/chin-bones-decr':.30,'nose/nose-scale-horiz-decr':.20,'mouth/mouth-upperlip-volume-incr':.30,'mouth/mouth-lowerlip-volume-incr':.25,'eyes/l-eye-scale-incr':.22,'eyes/r-eye-scale-incr':.22,'forehead/forehead-scale-vert-decr':.25,'neck/neck-scale-horiz-decr':.20}
WOMAN=dict(sex=.02,race=(0,1,0),muscle=.44,height=.55,skin='young_caucasian_female2',lab=(65,12,15.5),blood=.60,shave=0.,freckles=.20,moles=.35,smile=.15,shape=SOFT,character=.50)
BR_M=S(card='eyebrow011',wide=2.9,long=6.4,dark=1.05); BR_F=S(card='eyebrow001',wide=3.0,long=7.0); BOOT_M=[('toigo_ankle_boots_male',{})]; LOW=[('shoes05',{})]
GP['jonas']=S(**{**MAN,'years':19,'tall':1.79,'weight':.44,'muscle':.52,'face':45,'lab':(64,13.5,16.5),'shave':.12,'freckles':.18},eyes='brownlight',hair=S(kind='short',top=.052,sides=.027,nape=.015,mel=.64,red=.16,n=56000,front_up=.62),brows=BR_M,
    wear=[JEANS(),S(kind='tee',col=(.26,.29,.24)),S(kind='jacket',col=(.052,.066,.040),stuff='canvas')],old=BOOT_M)
GP['driver']=S(**{**MAN,'years':50,'tall':1.77,'weight':.60,'face':58,'skin':'middleage_caucasian_male','lab':(61,15,18),'shave':.62,'blood':.80,'smile':.06},eyes='grey',hair=S(kind='short',top=.034,sides=.018,nape=.010,mel=.55,red=.14,grey=.45,n=44000,recede=.010),brows=S(card='eyebrow011',wide=3.4,long=8.0,dark=1.1),
    wear=[PLAIN((.055,.057,.063),dirt=.15),S(kind='shirt',stuff='twill',col=(.050,.100,.190),pocket=2,rolled=True)],old=BOOT_M)
GP['aylin']=S(**{**WOMAN,'years':24,'tall':1.72,'weight':.45,'muscle':.58,'face':48,'skin':'young_caucasian_female','lab':(59,12.5,19),'freckles':.05,'smile':.10},eyes='brown',hair=S(kind='tied',style='tail',tail=.26,mel=.93,red=.05,front=-.004),brows=S(card='eyebrow008',wide=3.3,long=7.2,dark=1.15),
    wear=[PLAIN((.050,.060,.052),dirt=.1),S(kind='tee',col=(.38,.37,.34)),S(kind='jacket',stuff='fleece',col=(.022,.095,.105),pockets=False,collar=(.034,.030,.040))],old=[('toigo_ankle_boots_female',{})])
GP['klara']=S(**{**WOMAN,'years':45,'tall':1.67,'weight':.56,'face':27,'skin':'middleage_caucasian_female','lab':(64,13.5,16),'smile':.26},eyes='bluegreen',hair=S(kind='tied',style='bun',mel=.62,red=.26,grey=.12),brows=BR_F,
    wear=[PLAIN((.030,.032,.038)),S(kind='shirt',stuff='poplin',col=(.46,.17,.14),rolled=True)],old=LOW)
GP['nelly']=S(**{**WOMAN,'years':75,'tall':1.59,'weight':.50,'muscle':.36,'face':104,'skin':'old_caucasian_female','lab':(64,12.5,14.5),'smile':.18,'bent':8.},eyes='lightblue',hair=S(kind='short',top=.062,sides=.046,nape=.030,mel=.30,red=.08,grey=.96,n=46000),brows=S(card='eyebrow001',wide=2.6,long=6.0,dark=.8),
    wear=[PLAIN((.060,.058,.066),'wool'),S(kind='shirt',stuff='poplin',col=(.60,.60,.62),rolled=False),KNIT((.20,.060,.085))],old=LOW)
GP['grauholz']=S(**{**MAN,'years':58,'tall':1.81,'weight':.60,'face':3,'skin':'middleage_caucasian_male','lab':(61,14.5,18.5),'shave':.10,'smile':.20},eyes='blue',hair=S(kind='short',top=.070,sides=.034,nape=.018,front_up=.30,ahead=-.6,mel=.42,red=.08,grey=.82,n=52000,recede=.014),brows=S(card='eyebrow011',wide=3.2,long=7.0),
    wear=[PLAIN((.020,.024,.036),'suiting',wash=.1),S(kind='shirt',stuff='poplin',col=(.70,.71,.74),rolled=False,wash=.05),SUIT((.020,.024,.036))],old=[('shoes03',{})])
GP['kobel']=S(**{**MAN,'years':45,'tall':1.94,'weight':.74,'muscle':.74,'height':.72,'face':18,'skin':'middleage_caucasian_male','lab':(60,15.5,17.5),'shave':.85,'blood':.85,'smile':.0},eyes='grey',hair=S(kind='short',top=.0035,sides=.0030,nape=.0028,mel=.62,red=.10,grey=.2,n=60000,recede=.016,mess=.05),brows=S(card='eyebrow011',wide=3.4,long=5.6,dark=1.1),
    wear=[JEANS((.018,.021,.030)),S(kind='tee',col=(.10,.10,.105)),S(kind='jacket',stuff='canvas',col=(.012,.012,.014),dirt=.05)],old=BOOT_M)
GP['sepp']=S(**{**MAN,'years':67,'tall':1.74,'weight':.54,'face':101,'skin':'old_caucasian_male','lab':(56,17,21),'shave':.55,'blood':.95,'smile':.16,'bent':5.},eyes='blue',hair=S(kind='short',top=.040,sides=.026,nape=.018,mel=.38,red=.12,grey=.90,n=38000,recede=.022,mess=.26),brows=S(card='eyebrow011',wide=3.8,long=9.0),
    wear=[S(kind='pants',cut='plain',stuff='corduroy',col=(.085,.055,.030),dirt=.35),S(kind='shirt',stuff='twill',col=(.42,.38,.33),rolled=True,pocket=1,pattern=CHECK(.034,.42,(.30,.022,.020)))],old=BOOT_M)
GP['ruedi']=S(**{**MAN,'years':81,'tall':1.68,'weight':.44,'muscle':.38,'face':102,'skin':'old_caucasian_male','lab':(63,14,15.5),'shave':.18,'smile':.10,'bent':16.},eyes='lightblue',hair=S(kind='short',top=.034,sides=.024,nape=.016,mel=.22,red=.05,grey=1.,n=24000,recede=.030),brows=S(card='eyebrow011',wide=3.6,long=9.5,dark=.7),
    wear=[PLAIN((.070,.064,.058),'wool'),S(kind='shirt',stuff='poplin',col=(.52,.56,.62),rolled=False),KNIT((.095,.070,.042))],old=[('shoes03',{})])
GP['conductor']=S(**{**WOMAN,'years':38,'tall':1.71,'weight':.50,'face':103,'skin':'middleage_caucasian_female','lab':(65,12.5,15.5),'smile':.22},eyes='brownlight',hair=S(kind='tied',style='bun',mel=.78,red=.14),brows=BR_F,
    wear=[PLAIN((.013,.018,.042),'suiting',wash=.1),S(kind='shirt',stuff='poplin',col=(.70,.71,.74),rolled=False,wash=.05),SUIT((.013,.018,.042))],old=LOW)
GP['luca']=S(**{**MAN,'years':9,'tall':1.35,'weight':.46,'muscle':.44,'height':.5,'face':7,'lab':(67,12.5,15.5),'shave':0.,'moles':.15,'freckles':.35,'smile':.10},eyes='blue',hair=S(kind='short',top=.050,sides=.034,nape=.020,mel=.42,red=.14,n=60000,front_up=.30),brows=S(card='eyebrow011',wide=2.4,long=5.0,dark=.9),
    wear=[JEANS((.060,.095,.160)),S(kind='tee',col=(.46,.115,.050))],old=[('shoes01',{})])
GP['guest_1']=S(**{**WOMAN,'years':29,'tall':1.66,'weight':.48,'face':105,'freckles':.75,'lab':(67.5,12.5,14.5)},eyes='green',hair=S(kind='tied',style='tail',tail=.22,mel=.44,red=.72),brows=S(card='eyebrow001',wide=2.8,long=6.6,dark=1.0),
    wear=[PLAIN((.085,.078,.060)),S(kind='tee',col=(.050,.19,.20)),S(kind='jacket',stuff='canvas',col=(.42,.165,.022),pockets=False)],old=[('toigo_ankle_boots_female',{})])
GP['guest_2']=S(**{**MAN,'race':(.85,.15,0),'years':34,'tall':1.84,'weight':.52,'muscle':.62,'face':12,'skin':'mindfront_skin_male_african_middleage','lab':(36,13,17),'blood':.30,'shave':.55,'freckles':0.,'moles':.2,'smile':.20},eyes='brown',hair=S(kind='short',top=.0090,sides=.0050,nape=.0035,mel=.96,red=.03,n=70000,mess=.4),brows=S(card='eyebrow011',wide=3.2,long=5.4,dark=1.1),
    wear=[JEANS((.022,.030,.048)),S(kind='shirt',stuff='twill',col=(.13,.16,.105),rolled=True,pocket=1)],old=BOOT_M)
GP['guest_3']=S(**{**WOMAN,'race':(0,.1,.9),'years':24,'tall':1.65,'weight':.44,'face':33,'skin':'young_asian_female','lab':(67,10,17),'freckles':.05},eyes='brown',hair=S(kind='tied',style='tail',tail=.30,mel=.96,red=.03),brows=S(card='eyebrow009',wide=2.8,long=6.2,dark=1.0),
    wear=[JEANS((.075,.115,.180)),S(kind='shirt',stuff='linen',col=(.30,.40,.44),rolled=True)],old=LOW)
GP['guest_4']=S(**{**MAN,'years':38,'tall':1.76,'weight':.56,'face':64,'skin':'middleage_caucasian_male','lab':(62.5,14.5,17.5),'shave':.95,'smile':.18},eyes='blue',hair=S(kind='short',top=.046,sides=.020,nape=.012,mel=.40,red=.20,n=50000,recede=.012),brows=BR_M,
    wear=[S(kind='pants',cut='work',col=(.090,.085,.066)),S(kind='tee',col=(.040,.065,.115)),S(kind='jacket',stuff='fleece',col=(.150,.150,.155),pockets=False,collar=(.034,.030,.040))],old=BOOT_M)
GP['bus_driver']=S(**{**MAN,'years':54,'tall':1.75,'weight':.66,'face':71,'skin':'middleage_caucasian_male','lab':(61.5,15.5,17.5),'shave':.40,'blood':.85},eyes='bluegreen',hair=S(kind='short',top=.030,sides=.020,nape=.012,mel=.50,red=.10,grey=.60,n=36000,recede=.024),brows=BR_M,
    wear=[PLAIN((.020,.022,.030),wash=.15),S(kind='shirt',stuff='poplin',col=(.33,.44,.60),rolled=True,pocket=2)],old=[('shoes03',{})])
GP['man_1']=S(**{**MAN,'years':37,'tall':1.80,'weight':.55,'face':83,'skin':'middleage_caucasian_male','lab':(62,14,17.5),'shave':.70},eyes='brownlight',hair=S(kind='short',top=.040,sides=.016,nape=.009,mel=.76,red=.12,n=52000),brows=BR_M,
    wear=[PLAIN((.27,.215,.145)),S(kind='shirt',stuff='linen',col=(.085,.120,.185),rolled=True)],old=LOW)
GP['woman_1']=S(**{**WOMAN,'years':42,'tall':1.68,'weight':.52,'face':91,'skin':'middleage_caucasian_female','lab':(64,13,16.5)},eyes='grey',hair=S(kind='tied',style='tail',tail=.18,mel=.50,red=.24,grey=.08),brows=BR_F,
    wear=[S(kind='pants',cut='wide',col=(.110,.120,.140),stuff='linen'),S(kind='shirt',stuff='linen',col=(.52,.50,.40),rolled=True)],old=LOW)
GP['old_man']=S(**{**MAN,'years':74,'tall':1.72,'weight':.55,'muscle':.42,'face':88,'skin':'old_caucasian_male','lab':(62,14.5,17),'shave':.30,'bent':10.},eyes='grey',hair=S(kind='short',top=.032,sides=.024,nape=.014,mel=.30,red=.06,grey=.95,n=30000,recede=.026),brows=S(card='eyebrow011',wide=3.5,long=8.5,dark=.8),
    wear=[PLAIN((.095,.088,.074),'wool'),S(kind='shirt',stuff='poplin',col=(.60,.57,.48),rolled=False),KNIT((.050,.075,.060))],old=[('shoes03',{})])
# ==== letters people: begin
# ------------------------------------------------------------------ the people of the letters in the open valley (their faces stand at the end of gp_face.py, their clothes in gp_wear.py)
OLDM={**MAN,'skin':'old_caucasian_male','muscle':.42}; OLDW={**WOMAN,'skin':'old_caucasian_female','muscle':.36}; HM=S(kind='short',top=.034,sides=.022,nape=.014,mel=.45,red=.08,grey=.9,n=36000); HW=S(kind='tied',style='bun',mel=.5,red=.1,grey=.9); BM=S(card='eyebrow011',wide=3.4,long=8.0)
GP['hess']=S(**{**OLDM,'years':77,'tall':1.79,'weight':.43,'muscle':.40,'bent':9.},eyes='brownlight',hair=HM,brows=BM)
GP['gina']=S(**{**WOMAN,'years':50,'tall':1.61,'weight':.66,'muscle':.46,'skin':'middleage_caucasian_female'},eyes='brown',hair=HW,brows=BR_F)
GP['frei']=S(**{**OLDM,'years':74,'tall':1.76,'weight':.52,'muscle':.52,'bent':0.},eyes='grey',hair=HM,brows=BM)
GP['amsler']=S(**{**MAN,'years':41,'tall':1.86,'weight':.60,'muscle':.70,'height':.60,'skin':'middleage_caucasian_male'},eyes='green',hair=HM,brows=BR_M)
GP['vreni']=S(**{**OLDW,'years':73,'tall':1.57,'weight':.60,'bent':5.},eyes='brown',hair=HM,brows=BR_F)
GP['vogt']=S(**{**OLDM,'years':79,'tall':1.85,'weight':.44,'bent':14.},eyes='blue',hair=HM,brows=BM)
GP['bieri']=S(**{**OLDM,'years':80,'tall':1.69,'weight':.66,'muscle':.50,'bent':10.},eyes='grey',hair=HM,brows=BM)
GP['lauber']=S(**{**OLDM,'years':82,'tall':1.65,'weight':.40,'muscle':.36,'bent':12.},eyes='bluegreen',hair=HM,brows=BM)
GP['aldo']=S(**{**OLDM,'years':70,'tall':1.68,'weight':.59,'muscle':.56,'bent':3.},eyes='brown',hair=HM,brows=BM)
GP['demir']=S(**{**MAN,'years':58,'tall':1.74,'weight':.60,'muscle':.60,'skin':'middleage_caucasian_male'},eyes='brown',hair=HM,brows=BR_M)
GP['marta']=S(**{**OLDW,'years':71,'tall':1.70,'weight':.42,'bent':4.},eyes='grey',hair=HW,brows=BR_F)
GP['rosa']=S(**{**WOMAN,'years':33,'tall':1.66,'weight':.52,'muscle':.50,'skin':'young_caucasian_female'},eyes='brown',hair=HM,brows=BR_F)
GP['ueli']=S(**{**OLDM,'years':68,'tall':1.77,'weight':.70,'muscle':.52,'bent':2.},eyes='lightblue',hair=HM,brows=BM)
GP['egli']=S(**{**OLDM,'years':76,'tall':1.73,'weight':.48,'muscle':.48,'bent':8.},eyes='bluegreen',hair=HM,brows=BM)
GP['rosmarie']=S(**{**OLDW,'years':75,'tall':1.63,'weight':.45,'bent':6.},eyes='blue',hair=HW,brows=BR_F)
# ==== letters people: end
# ==== village people: begin
# ------------------------------------------------------------------ the eight who walk through the village (their faces stand at the end of gp_face.py, their clothes in gp_wear.py)
HV=S(kind='short',top=.034,sides=.022,nape=.014,mel=.55,red=.12,n=50000); HX=S(kind='tied',style='tail',mel=.5,red=.2)
GP['villager_1']=S(**{**MAN,'years':31,'tall':1.83,'weight':.49,'muscle':.52,'height':.60},eyes='grey',hair=HV,brows=BR_M)
GP['villager_2']=S(**{**WOMAN,'years':30,'tall':1.70,'weight':.49,'muscle':.44,'skin':'young_caucasian_female'},eyes='brown',hair=HV,brows=BR_F)
GP['villager_3']=S(**{**MAN,'years':55,'tall':1.75,'weight':.57,'muscle':.60,'skin':'middleage_caucasian_male','bent':2.},eyes='blue',hair=HV,brows=S(card='eyebrow011',wide=3.4,long=8.0))
GP['villager_4']=S(**{**WOMAN,'years':38,'tall':1.67,'weight':.53,'muscle':.48,'skin':'middleage_caucasian_female'},eyes='lightblue',hair=HX,brows=BR_F)
GP['villager_5']=S(**{**WOMAN,'years':15,'tall':1.62,'weight':.43,'muscle':.42,'height':.50,'skin':'young_caucasian_female2','moles':.15},eyes='green',hair=HX,brows=BR_F)
GP['villager_6']=S(**{**MAN,'race':(.40,.42,.18),'years':34,'tall':1.80,'weight':.43,'muscle':.68,'skin':'young_asian_male'},eyes='brown',hair=HV,brows=BR_M)
GP['villager_7']=S(**{**MAN,'years':45,'tall':1.78,'weight':.66,'muscle':.74,'height':.50,'skin':'middleage_caucasian_male'},eyes='brownlight',hair=HV,brows=BR_M)
GP['villager_8']=S(**{**WOMAN,'years':66,'tall':1.63,'weight':.56,'muscle':.40,'skin':'old_caucasian_female','bent':3.},eyes='bluegreen',hair=HV,brows=BR_F)
# ==== village people: end
# ==== band: begin
# ------------------------------------------------------------------ the seven who play with Ueli in the brass band (their faces stand at the end of gp_face.py, their uniform in gp_wear.py)
GP['band_1']=S(**{**WOMAN,'years':34,'tall':1.73,'weight':.50,'muscle':.50,'skin':'young_caucasian_female'},eyes='green',hair=HX,brows=BR_F)
GP['band_2']=S(**{**MAN,'years':17,'tall':1.77,'weight':.42,'muscle':.46,'height':.56},eyes='blue',hair=HV,brows=BR_M)
GP['band_3']=S(**{**WOMAN,'years':53,'tall':1.64,'weight':.60,'muscle':.42,'skin':'middleage_caucasian_female'},eyes='grey',hair=HV,brows=BR_F)
GP['band_4']=S(**{**MAN,'years':47,'tall':1.87,'weight':.50,'muscle':.52,'height':.62,'skin':'middleage_caucasian_male','bent':2.},eyes='brown',hair=HV,brows=BR_M)
GP['band_5']=S(**{**WOMAN,'race':(.10,.55,.35),'years':27,'tall':1.66,'weight':.47,'muscle':.46,'skin':'young_caucasian_female2'},eyes='brown',hair=HX,brows=BR_F)
GP['band_6']=S(**{**MAN,'years':24,'tall':1.74,'weight':.53,'muscle':.62},eyes='bluegreen',hair=HV,brows=BR_M)
GP['band_7']=S(**{**OLDM,'years':64,'tall':1.84,'weight':.72,'muscle':.62,'bent':1.},eyes='brownlight',hair=HM,brows=BM)
# ==== band: end
# hair that is combed to the side or back at the front, not down over the forehead like a cap
for w_,h_ in dict(tomas=dict(ahead=.25,front_up=.90,sweep=.65,mess=.20),jonas=dict(ahead=-.10,front_up=1.0,sweep=.90,mess=.22),man_1=dict(ahead=-.25,front_up=.85,sweep=-.8),guest_4=dict(ahead=.10,front_up=.80,sweep=-.6,mess=.2),driver=dict(ahead=-.3,front_up=.45,sweep=.9),bus_driver=dict(ahead=-.4,front_up=.35,sweep=.8),old_man=dict(ahead=-.4,front_up=.30,sweep=.7),ruedi=dict(ahead=-.3,front_up=.30,sweep=.6,mess=.3),sepp=dict(ahead=-.2,front_up=.5,sweep=-.6),nelly=dict(ahead=-.15,front_up=.55,sweep=.7)).items(): GP[w_]['hair'].update(h_)
GP['tomas'].setdefault('character',.75); GP['mira']['shape']={**GP['mira']['shape'],**SOFT}; GP['mira']['character']=.50; GP['mira']['hair'].update(front=-.004)
for w_,p_ in GP.items():
    if p_['hair']['kind']=='tied': p_['hair'].update(front=-.010,fuzz=.45); p_['brows'].update(arch=.50,span=35.)
GP['mira']['face']=33
for w_,p_ in GP.items():
    b_=p_['brows']=S(**p_['brows'])
    if p_['sex']>.5: b_.update(wide=round(b_['wide']*1.40,2),long=round(b_['long']*1.18,2),n=620,arch=.60,span=40.)      # fuller: a man's brow is 8 to 10 mm high
    else: b_.update(wide=round(b_['wide']*1.12,2),n=520)
# what the two helpers for faces and clothes change goes over the entries above: gp_face.FACE[who] (face, shape, skin, eyes, hair, brows ...), gp_wear.WEAR[who] (wear, old, things)
import gp_face,gp_wear
for w_,p_ in GP.items(): p_.update(gp_face.FACE.get(w_,{})); p_.update(gp_wear.WEAR.get(w_,{}))
