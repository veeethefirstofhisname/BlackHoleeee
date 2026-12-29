"""gp_wear.py: what the persons of the game wear and carry (wear, old, things); goes over the entries of gp_cast.py, a named setting replaces the old one as a whole.
The order in `wear` is from the skin outwards: what comes later lies over what came before (a shirt that comes before the trousers is tucked in). Pieces: gp_tailor.py (tee shirt jacket pants) and gp_sew.py (shoes socks knit fleece blazer apron braces tie waist); things: gp_things.py (hat glasses backpack rope bag watch pen camera).
Nobody wears the colours of somebody else."""
S=lambda **k:k
CHECK=lambda p,sh,*cl:[(p,p,sh,c) for c in cl]
SHOES=lambda style,col,**k:S(kind='shoes',style=style,col=col,**k)
HIKE=lambda col,**k:SHOES('boot',col,**{**dict(stuff='suede',wear=.3,dirt=.35),**k})
SNEAK=lambda col,**k:SHOES('sneaker',col,**{**dict(stuff='canvas',sole=(.62,.61,.57),stitch=(.5,.5,.48),wear=.15,dirt=.18,metal=(.5,.5,.5)),**k})
LEATHER=lambda col,**k:SHOES('low',col,**{**dict(second=None,wear=.12,dirt=.04,rough=.30,stitch=(.05,.03,.02)),**k})
FLAT=lambda col,**k:SHOES('flat',col,**{**dict(wear=.15,dirt=.05,rough=.42,stitch=(.05,.04,.035)),**k})
SLIM=dict(legs=(.61,.44,.375),ease=(.008,.055),longer=.012)
JEANS=lambda col,**k:S(kind='pants',cut='plain',stuff='denim',col=col,stitch=(.42,.25,.09),**{**dict(wash=.5),**SLIM,**k})
PLAIN=lambda col,stuff='twill',**k:S(kind='pants',cut='plain',stuff=stuff,col=col,**{**dict(longer=.014),**k})
SHIRT=lambda col,stuff='poplin',**k:S(kind='shirt',stuff=stuff,col=col,**k)
PRESS=dict(tailor=.85,crease=.0035,longer=.008)          # pressed trousers of a suit
UNDER=dict(arm=(.075,.065,.055),longer=(.006,.010),cuffease=.045,tailor=.7)          # a shirt below a jacket: narrow, calm sleeves
TUCKED=lambda col,stuff='poplin',**k:SHIRT(col,stuff,tuck=True,**k)
WEAR=dict(
 tomas=S(old=[],wear=[SHOES('work',(.075,.045,.026),second=(.055,.032,.019),wear=.55,dirt=.5),S(kind='pants',cut='work',col=(.034,.036,.041),second=(.017,.018,.020),dirt=.25,longer=.022,legs=(.64,.48,.44)),S(kind='tee',col=(.42,.43,.43)),S(kind='jacket',col=(.021,.038,.053))],things=[]),
 mira=S(old=[],wear=[FLAT((.23,.125,.065)),S(kind='pants',cut='wide',col=(.235,.185,.125),stuff='linen',legs=(.70,.68,.70),longer=.0,hem=.040),SHIRT((.62,.59,.53),'linen')],things=[S(kind='camera')]),
 jonas=S(old=[],wear=[HIKE((.105,.085,.058),second=(.045,.043,.040),lace=(.30,.07,.03)),JEANS((.040,.066,.118)),S(kind='tee',col=(.26,.29,.24)),S(kind='jacket',col=(.052,.066,.040),stuff='canvas')],things=[S(kind='backpack')]),
 driver=S(old=[],wear=[SHOES('work',(.026,.024,.023),second=(.022,.020,.019),wear=.25,dirt=.12,rough=.40,stitch=(.06,.06,.06),lace=(.015,.015,.015)),TUCKED((.050,.100,.190),'twill',pocket=2,rolled=True),PLAIN((.085,.088,.095),dirt=.08),S(kind='waist',col=(.020,.017,.015))],things=[S(kind='pen')]),
 aylin=S(old=[],wear=[HIKE((.095,.100,.105),second=(.030,.032,.034),lace=(.02,.24,.26)),PLAIN((.060,.054,.044),'canvas',dirt=.12,legs=(.60,.46,.375),longer=.02),S(kind='fleece',col=(.022,.095,.105),trim=(.012,.030,.034),hem=.080,ease=(.12,.14,.035))],things=[S(kind='rope',col=(.42,.095,.022),fleck=(.55,.50,.38))]),
 klara=S(old=[],wear=[FLAT((.028,.022,.020)),PLAIN((.030,.032,.038),longer=.012),SHIRT((.46,.17,.14),rolled=True),S(kind='apron',col=(.42,.40,.35))],things=[]),
 nelly=S(old=[],wear=[FLAT((.060,.028,.026)),PLAIN((.060,.058,.066),'wool',longer=.008,tailor=.7,crease=.0015),SHIRT((.60,.60,.62),rolled=False),S(kind='knit',col=(.20,.060,.085),open_=True,vee=.13)],things=[S(kind='glasses',style='round',col=(.10,.055,.030))]),
 grauholz=S(old=[],wear=[LEATHER((.020,.013,.010)),TUCKED((.70,.71,.74),rolled=False,wash=.05,**UNDER),PLAIN((.150,.152,.158),'suiting',wash=.08,**PRESS),S(kind='waist',col=(.018,.012,.009)),S(kind='blazer',col=(.150,.152,.158),vee=.30,nb=2)],things=[S(kind='watch')]),
 kobel=S(old=[],wear=[LEATHER((.012,.011,.011),dirt=.10,rough=.36),JEANS((.018,.021,.030),wash=.25),S(kind='knit',col=(.055,.056,.060),vee=0.,high=.055,fall=.046),S(kind='jacket',stuff='wool',col=(.012,.012,.014),dirt=.05,wide=.030)],things=[]),
 sepp=S(old=[],wear=[SHOES('work',(.050,.036,.026),wear=.7,dirt=.95,shaft=.175),TUCKED((.42,.38,.33),'twill',rolled=True,pocket=1,pattern=CHECK(.034,.42,(.30,.022,.020))),S(kind='pants',cut='plain',stuff='corduroy',col=(.085,.055,.030),dirt=.35,longer=.018),S(kind='braces',col=(.045,.050,.036))],things=[S(kind='hat',style='felt')]),
 ruedi=S(old=[],wear=[LEATHER((.055,.030,.017),wear=.4,dirt=.15,rough=.45),TUCKED((.52,.56,.62),rolled=False),PLAIN((.070,.064,.058),'wool',tailor=.7,crease=.0015),S(kind='knit',col=(.095,.070,.042),sleeve=0.,vee=.17)],things=[]),
 conductor=S(old=[],wear=[FLAT((.014,.014,.016),rough=.32),TUCKED((.70,.71,.74),rolled=False,wash=.05,**UNDER),PLAIN((.013,.018,.042),'suiting',wash=.1,**PRESS),S(kind='blazer',col=(.013,.018,.042),vee=.17,nb=4,metal=True,chest='flaps')],things=[S(kind='hat',style='uniform',col=(.013,.018,.042),band=(.010,.012,.020)),S(kind='bag')]),
 luca=S(old=[],wear=[S(kind='socks',high=.125),SNEAK((.60,.58,.54),second=(.040,.090,.20),lace=(.65,.64,.60)),S(kind='pants',cut='plain',stuff='twill',col=(.105,.125,.095),legs=(.62,.50,.47),hem=.34,longer=.0,ease=(.010,.07)),S(kind='tee',col=(.46,.115,.050))],things=[S(kind='hat',style='cap',col=(.030,.060,.145),second=(.030,.060,.145))]),
 guest_1=S(old=[],wear=[HIKE((.135,.075,.040),second=(.060,.036,.022),lace=(.32,.10,.05)),PLAIN((.085,.078,.060),legs=(.60,.45,.375)),S(kind='tee',col=(.30,.31,.33)),S(kind='jacket',stuff='canvas',col=(.42,.165,.022),pockets=False)],things=[]),
 guest_2=S(old=[],wear=[SNEAK((.045,.046,.050),second=(.10,.10,.105),lace=(.55,.55,.53)),JEANS((.022,.030,.048)),SHIRT((.13,.16,.105),'twill',rolled=True,pocket=1)],things=[S(kind='watch',strap=(.02,.02,.02),dial=(.02,.02,.025))]),
 guest_3=S(old=[],wear=[SNEAK((.64,.63,.60),second=(.52,.50,.46)),JEANS((.075,.115,.180)),SHIRT((.30,.40,.44),'linen',rolled=True)],things=[S(kind='backpack',col=(.26,.105,.060),second=(.07,.045,.03),size=(.24,.36,.115))]),
 guest_4=S(old=[],wear=[HIKE((.070,.075,.050),second=(.030,.030,.028)),S(kind='pants',cut='work',col=(.090,.085,.066),longer=.02,legs=(.64,.49,.44)),S(kind='tee',col=(.040,.065,.115)),S(kind='jacket',stuff='fleece',col=(.150,.150,.155),pockets=False,collar=(.034,.030,.040))],things=[]),
 bus_driver=S(old=[],wear=[LEATHER((.016,.014,.013),dirt=.08,rough=.36),TUCKED((.33,.44,.60),rolled=True,buttons=.03),PLAIN((.020,.022,.030),wash=.15,**PRESS),S(kind='tie',col=(.085,.018,.024),length=.30),S(kind='knit',col=(.030,.034,.050),sleeve=0.,vee=.19)],things=[]),
 man_1=S(old=[],wear=[SNEAK((.22,.155,.095),second=(.12,.075,.045),lace=(.45,.40,.32)),PLAIN((.27,.215,.145),**SLIM),SHIRT((.085,.120,.185),'linen',rolled=True)],things=[]),
 woman_1=S(old=[],wear=[FLAT((.40,.33,.24)),S(kind='pants',cut='wide',col=(.110,.120,.140),stuff='linen',legs=(.68,.62,.62),longer=.0,hem=.040),SHIRT((.52,.50,.40),'linen',rolled=True)],things=[S(kind='hat',style='straw',col=(.52,.42,.27),band=(.06,.05,.045))]),
 old_man=S(old=[],wear=[LEATHER((.085,.062,.042),wear=.35,dirt=.2,rough=.5),TUCKED((.60,.57,.48),rolled=False),PLAIN((.095,.088,.074),'wool',tailor=.7,crease=.0015),S(kind='knit',pad=(.3,.001,.6),col=(.050,.075,.060),open_=True,vee=.17)],things=[S(kind='glasses',style='square',col=(.05,.05,.055))]))
# only what has been built and looked at on the game figure is used by everybody; GP_WEAR=all takes the rest too (for trials)
READY=set(WEAR)
# ==== letters people: begin
# ------------------------------------------------------------------ the people of the letters in the open valley
WOOL=lambda col,**k:PLAIN(col,'wool',**{**dict(tailor=.7,crease=.0015),**k})
CORD=lambda col,**k:PLAIN(col,'corduroy',**{**dict(dirt=.25,longer=.018),**k})
WEAR.update(
 hess=S(old=[],wear=[HIKE((.080,.055,.035),second=(.050,.036,.026),lace=(.10,.06,.03)),TUCKED((.42,.47,.52),'twill',rolled=False,pattern=CHECK(.026,.34,(.060,.115,.200))),CORD((.095,.066,.040),dirt=.12),S(kind='jacket',pad=(.85,.0035,.7),stuff='canvas',col=(.300,.255,.175),dirt=.12,wash=.4)],things=[]),
 gina=S(old=[],wear=[SNEAK((.62,.61,.58),second=(.55,.54,.52)),PLAIN((.055,.055,.060),longer=.010),SHIRT((.62,.60,.56),rolled=True,every=1.,pattern=[(.012,0,.30,(.17,.24,.34))]),S(kind='apron',col=(.105,.022,.026))],things=[]),
 frei=S(old=[],wear=[SHOES('work',(.028,.024,.021),second=(.024,.021,.019),wear=.35,dirt=.15,rough=.38,lace=(.015,.015,.014)),TUCKED((.36,.36,.29),'poplin',rolled=False,**UNDER),PLAIN((.105,.108,.100),'twill',dirt=.10,**PRESS),S(kind='waist',col=(.030,.024,.018)),S(kind='knit',pad=(.3,.001,.6),col=(.068,.074,.042),sleeve=1.95,vee=.115,melange=.15)],things=[S(kind='watch',strap=(.05,.045,.03))]),
 amsler=S(old=[],wear=[SHOES('work',(.105,.070,.040),second=(.080,.052,.030),wear=.65,dirt=.55),S(kind='pants',cut='work',col=(.150,.130,.095),second=(.105,.088,.062),dirt=.35,longer=.022,legs=(.64,.49,.45)),S(kind='tee',col=(.090,.125,.165),melange=.45),S(kind='apron',col=(.120,.075,.038),stuff='canvas',long=.36,wash=.55)],things=[]),
 vreni=S(old=[],wear=[SNEAK((.10,.13,.09),second=(.08,.10,.07),lace=(.30,.30,.26),dirt=.45),PLAIN((.110,.105,.120),'twill',dirt=.15,longer=.008),SHIRT((.66,.56,.55),rolled=True,every=1.,pattern=[(.031,.031,.13,(.46,.10,.14))]),S(kind='apron',col=(.050,.090,.045),stuff='canvas',long=.50,wash=.5)],things=[S(kind='hat',style='straw',col=(.44,.31,.15),band=(.07,.11,.06))]),
 vogt=S(old=[],wear=[LEATHER((.060,.034,.020),wear=.35,dirt=.12,rough=.42),TUCKED((.40,.50,.62),rolled=False),WOOL((.085,.086,.090)),S(kind='knit',pad=(.3,.001,.6),col=(.145,.150,.158),sleeve=0.,vee=.16)],things=[S(kind='glasses',style='square',col=(.12,.075,.035))]),
 bieri=S(old=[],wear=[SHOES('work',(.042,.032,.025),wear=.8,dirt=.9,shaft=.175),TUCKED((.34,.40,.30),'twill',rolled=False,pattern=CHECK(.038,.40,(.040,.085,.045))),CORD((.062,.056,.048),dirt=.35),S(kind='jacket',pad=(.85,.0035,.7),stuff='wool',col=(.080,.064,.048),dirt=.18,wide=.028)],things=[]),
 lauber=S(old=[],wear=[FLAT((.090,.045,.028)),TUCKED((.60,.60,.56),rolled=False,pattern=[(.016,0,.22,(.20,.28,.36))]),WOOL((.125,.115,.098)),S(kind='knit',pad=(.3,.001,.6),col=(.190,.066,.026),open_=True,vee=.16)],things=[S(kind='glasses',style='round',col=(.32,.26,.16),metal=.8)]),
 aldo=S(old=[],wear=[SNEAK((.055,.056,.060),second=(.50,.49,.46),lace=(.58,.58,.56),wear=.4,dirt=.4),PLAIN((.030,.036,.058),'twill',legs=(.62,.50,.45),wash=.3),S(kind='tee',col=(.60,.59,.55)),S(kind='jacket',pad=(.85,.0035,.7),stuff='twill',col=(.210,.022,.024),pockets=False,dirt=.05,collar=(.034,.030,.040))],things=[]),
 demir=S(old=[],wear=[SHOES('work',(.050,.045,.040),second=(.040,.036,.032),wear=.55,dirt=.45,shaft=.17),TUCKED((.105,.165,.175),'twill',rolled=True,pocket=2,pattern=CHECK(.044,.38,(.020,.038,.060))),PLAIN((.085,.080,.062),'canvas',dirt=.22,longer=.02),S(kind='waist',col=(.040,.026,.016))],things=[]),
 marta=S(old=[],wear=[FLAT((.120,.095,.070)),S(kind='pants',cut='wide',col=(.036,.050,.085),stuff='linen',legs=(.68,.62,.62),longer=.0,hem=.040),SHIRT((.66,.64,.58),rolled=False),S(kind='knit',pad=(.3,.001,.6),col=(.240,.310,.330),open_=True,vee=.14,melange=.15)],things=[]),
 rosa=S(old=[],wear=[HIKE((.115,.075,.042),second=(.060,.042,.028),lace=(.30,.24,.10)),JEANS((.050,.080,.130),wash=.65,dirt=.1),S(kind='tee',col=(.075,.135,.075)),S(kind='jacket',pad=(.85,.0035,.7),stuff='canvas',col=(.44,.385,.275),wash=.35,dirt=.08)],things=[]),
 ueli=S(old=[],wear=[LEATHER((.014,.012,.011)),TUCKED((.70,.71,.72),rolled=False,wash=.05,**UNDER),PLAIN((.016,.017,.020),'suiting',wash=.08,**PRESS),S(kind='tie',col=(.260,.180,.045),length=.46),S(kind='blazer',col=(.024,.075,.046),stuff='wool',vee=.25,nb=3,metal=True)],things=[]),
 egli=S(old=[],wear=[SHOES('work',(.040,.046,.034),second=(.034,.038,.028),wear=.6,dirt=.6,shaft=.19),TUCKED((.50,.48,.42),'twill',rolled=False,pattern=[(.022,0,.18,(.10,.14,.20))]),PLAIN((.074,.082,.066),'canvas',dirt=.30,longer=.02),S(kind='knit',pad=(.3,.001,.6),col=(.030,.050,.085),open_=True,vee=.19,wash=.4)],things=[S(kind='hat',style='knit',col=(.110,.040,.026))]),
 rosmarie=S(old=[],wear=[FLAT((.014,.013,.014),rough=.34),S(kind='pants',cut='wide',col=(.018,.018,.021),stuff='wool',legs=(.68,.62,.62),longer=.0,hem=.036),SHIRT((.215,.215,.240),rolled=False),S(kind='knit',pad=(.3,.001,.6),col=(.017,.017,.019),open_=True,vee=.13,melange=.05,button=(.03,.03,.032))],things=[]))
READY=set(WEAR)
# ==== letters people: end
# ==== village people: begin
# ------------------------------------------------------------------ the eight who walk through the village
WEAR.update(
 villager_1=S(old=[],wear=[SNEAK((.36,.34,.29),second=(.30,.27,.22),lace=(.60,.59,.55)),JEANS((.080,.120,.180),wash=.60),SHIRT((.63,.62,.57),'linen',rolled=True,pattern=[(.019,0,.10,(.10,.24,.25))])],things=[S(kind='camera',strap=(.075,.040,.022),edge=(.14,.13,.12))]),
 villager_2=S(old=[],wear=[SNEAK((.68,.67,.64),second=(.60,.59,.56),lace=(.70,.70,.68),dirt=.10),PLAIN((.200,.078,.045),**{**SLIM,'legs':(.61,.48,.42)}),S(kind='tee',col=(.62,.60,.54),pattern=[(0,.021,.30,(.030,.040,.075))],melange=.05),S(kind='knit',col=(.370,.330,.265),open_=True,vee=.22,wash=.1,melange=.15)],things=[S(kind='glasses',style='thin',col=(.26,.17,.10),metal=.9),S(kind='bag',col=(.060,.022,.014),printer=False,size=(.20,.15,.060))]),
 villager_3=S(old=[],wear=[HIKE((.095,.060,.034),second=(.042,.036,.030),lace=(.35,.06,.03),wear=.5,dirt=.55),SHIRT((.44,.46,.46),'twill',rolled=False,pattern=CHECK(.030,.36,(.050,.095,.150)),**UNDER),PLAIN((.092,.088,.078),'canvas',dirt=.18,longer=.02,legs=(.62,.49,.42)),S(kind='jacket',stuff='fleece',col=(.255,.070,.022),pockets=False,collar=(.034,.030,.040))],things=[S(kind='backpack',col=(.075,.090,.050),second=(.030,.030,.026)),S(kind='hat',style='cap',clear=.008,col=(.300,.255,.175),second=(.300,.255,.175))]),
 villager_4=S(old=[],wear=[FLAT((.105,.058,.034)),JEANS((.028,.042,.075),wash=.35),S(kind='knit',col=(.560,.500,.430),vee=0.,melange=.20),S(kind='jacket',stuff='twill',col=(.190,.245,.300),dirt=.04)],things=[S(kind='bag',col=(.028,.050,.036),printer=False,size=(.26,.22,.075),left=False)]),
 villager_5=S(old=[],wear=[SNEAK((.030,.030,.034),second=(.028,.028,.032),lace=(.66,.65,.62)),JEANS((.115,.170,.245),wash=.75),S(kind='tee',col=(.600,.440,.150)),S(kind='jacket',stuff='denim',col=(.034,.040,.060),stitch=(.30,.26,.18),dirt=.03,wash=.5)],things=[S(kind='backpack',col=(.155,.105,.215),second=(.055,.042,.075),size=(.23,.33,.115))]),
 villager_6=S(old=[],wear=[S(kind='socks',high=.150),SNEAK((.40,.42,.44),second=(.55,.13,.03),lace=(.70,.70,.68)),S(kind='pants',cut='plain',stuff='twill',col=(.018,.021,.028),legs=(.62,.54,.53),hem=.485,longer=.0,ease=(.012,.08),loops=False),S(kind='tee',col=(.330,.440,.075),melange=.10)],things=[S(kind='hat',style='cap',clear=.008,col=(.016,.018,.022),second=(.016,.018,.022)),S(kind='watch',strap=(.015,.015,.016),dial=(.015,.02,.02))]),
 villager_7=S(old=[],wear=[SHOES('work',(.125,.075,.036),second=(.085,.050,.026),wear=.75,dirt=.75),SHIRT((.250,.265,.270),'twill',rolled=False,**UNDER),S(kind='pants',cut='work',col=(.052,.055,.058),second=(.026,.027,.029),dirt=.45,longer=.022,legs=(.66,.51,.46)),S(kind='jacket',stuff='canvas',col=(.205,.120,.052),dirt=.35,wash=.45)],things=[S(kind='hat',style='cap',clear=.008,col=(.045,.060,.050),second=(.045,.060,.050))]),
 villager_8=S(old=[],wear=[FLAT((.300,.185,.095)),S(kind='pants',cut='wide',col=(.540,.490,.400),stuff='linen',legs=(.68,.60,.60),longer=.0,hem=.042),SHIRT((.500,.560,.680),'linen',rolled=False)],things=[S(kind='hat',style='straw',col=(.600,.500,.330),band=(.030,.045,.110)),S(kind='glasses',style='round',col=(.260,.030,.032)),S(kind='bag',col=(.290,.175,.085),printer=False,size=(.29,.23,.085))]))
READY=set(WEAR)
# ==== village people: end
# ==== band: begin
# ------------------------------------------------------------------ the uniform of the brass band, as Ueli wears it, with the cap
GREEN=(.024,.075,.046); CAP=lambda **k:S(kind='hat',style='uniform',col=GREEN,band=(.010,.030,.019),**k)
BANDSMAN=lambda shoes=None,vee=.25,tie=.46,things=[]:S(old=[],wear=[shoes or LEATHER((.014,.012,.011)),TUCKED((.70,.71,.72),rolled=False,wash=.05,**UNDER),PLAIN((.016,.017,.020),'suiting',wash=.08,**PRESS),S(kind='tie',col=(.260,.180,.045),length=tie),S(kind='blazer',col=GREEN,stuff='wool',vee=vee,nb=3,metal=True)],things=[CAP(),*things])
WEAR.update(band_1=BANDSMAN(FLAT((.014,.013,.013),rough=.34),.24,.42),band_2=BANDSMAN(LEATHER((.015,.013,.012),wear=.25,dirt=.08)),band_3=BANDSMAN(FLAT((.016,.014,.014),rough=.36),.23,.40,[S(kind='glasses',style='round',col=(.055,.016,.018))]),band_4=BANDSMAN(vee=.27,tie=.50),band_5=BANDSMAN(FLAT((.013,.013,.014),rough=.33),.24,.41),
 band_6=BANDSMAN(LEATHER((.013,.012,.011),wear=.20)),band_7=BANDSMAN(LEATHER((.016,.013,.011),wear=.30,dirt=.08),.27,.50))
READY=set(WEAR)
WEAR['ueli']['things']=[CAP()]                                                   # Ueli plays the tuba with them
# ==== band: end
import os
if os.environ.get('GP_WEAR')!='all': WEAR={k:v for k,v in WEAR.items() if k in READY}
