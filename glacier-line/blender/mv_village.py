"""what moves in the village (runs inside motion.py). clip: ov = the view over the roofs"""
import traffic,roads; from traffic import Drive,Stroll; from roads import Way,lane
clip=kv.get('clip','ov'); L_=[]
def dropped(q):                                                                         # drop=w1,w5: walkers left out of a job that shows only a part of the picture
    if 'drop' not in kv or q.W.root.name[5:] not in kv['drop'].split(','): return False
    for o in q.W.C.objects: o.hide_render=True
    print('left out',q.W.root.name); return True
if clip=='ov':
    D_=roads.DOWN; y0=D_.near(-193.5,2129.); L_=[Drive('bus_body',D_,y0,6.2,seed=1),Drive('coupe_blue',D_,y0+47,7.4,seed=2,guests=[('p16',0)]),Drive('coupe_silver',Way(roads.PROM[::-1],off=.75),Way(roads.PROM[::-1],off=.75).near(-158,2253),7.6,seed=3,driver='p12')]
    R_=Way([(-196.6,2184),(-190.5,2174.6),*lane('right')[1:]],off=.20); L_.append(Drive('jeep_body',R_,R_.near(-176,2171.0),5.6,seed=4,driver='p14'))
    cam=Way([(-214,2070),(-209,2082),(-206.8,2090),(-205.6,2097),(-204.9,2102.7),(-203.0,2108),(-198,2113),(-190,2119)],smooth=1.5); st=Way(lane('main'),off=-3.0); q1=Way(roads.PROM,off=-3.6); q2=Way(roads.PROM[::-1],off=4.0); S_=[Stroll('w0',cam,cam.near(-207.0,2088.2)+7.2,.95),Stroll('w3',cam,cam.near(-205.7,2092.2)+5.4,.95),Stroll('w2',st,st.near(-204,2163),.92),Stroll('w4',Way(lane('main'),off=-2.2),Way(lane('main'),off=-2.2).near(-204,2163.2),.98),Stroll('w1',q1,q1.near(-236,2240),1.),Stroll('w6',q2,q2.near(-181,2243),1.),Stroll('w7',Way(roads.PROM[::-1],off=3.2),Way(roads.PROM[::-1],off=3.2).near(-180.6,2243),1.02),Stroll('w5',Way(lane('right',True),off=1.9),Way(lane('right',True),off=1.9).near(-160,2177),1.)]
    [q.add(MOV,UPD) for q in S_ if not dropped(q)]
if clip=='s1':                                                                         # the coupe comes up from the lake, the farmer turns out of the side lane and drives down
    U_=Way([*roads.PROM[:3],(-216,2235.9),(-208.4,2233.6),(-206.2,2227),*lane('main',True)[2:],(-134,2024)],off=.30); J_=Way([(-262,2192),(-258,2172),(-243,2158),(-222,2150.3),(-211.5,2147.4),(-206.4,2149.2),(-203.75,2155.2),(-198.6,2168),(-196.5,2175.5),(-195.2,2183),(-196.0,2194),(-199.6,2202),(-202.7,2210),(-205.0,2219),(-205.6,2228)],off=.25)
    L_=[Drive('coupe_blue',U_,U_.near(-197.5,2186.),8.4,near=True,seed=2,guests=[('p16',0)]),Drive('jeep_body',J_,J_.near(-229,2152.5)-9.,5.6,near=True,seed=4,driver='p14')]
    st=Way(lane('main'),off=-2.30); u2=Way(lane('main',True),off=-2.62); u3=Way(lane('main',True),off=-1.84); S_=[Stroll('w2',st,st.near(-206,2160),.92),Stroll('w4',st,st.near(-206,2160)+1.55,1.042),Stroll('w0',u2,u2.near(-194,2184),1.),Stroll('w3',u3,u3.near(-194,2183.6),.925),Stroll('w1',Way(roads.PROM,off=-3.4),Way(roads.PROM,off=-3.4).near(-222,2240),1.)]
    [q.add(MOV,UPD) for q in S_]
if clip=='s2':                                                                         # the bus comes along the lake and turns up into the street
    U_=Way([*roads.PROM[:2],(-236,2236.0),(-218,2235.4),(-210.4,2233.4),(-206.4,2227.4),(-205.4,2219.),*lane('main',True)[2:],(-134,2024)],off=.55); Q_=Way(roads.PROM[::-1],off=.75)
    d1=U_.near(-240,2236.5)+11.+6.*113/25; U2,dj=roads.turn(U_,d1-2.62,(-219.,2235.7),8.5,13.)          # on the road all the way round the corner, slower in the bend
    L_=[Drive('bus_body',U2,0.,roads.pace([(0,5.6),(28,4.9),(58,4.1),(84,4.4),(113,6.),(400,6.)],113,dj+2.62),near=True,seed=1),Drive('coupe_silver',Way(roads.PROM,off=.25),Way(roads.PROM,off=.25).near(-203,2236)-45.,6.9,seed=3,driver='p12')]
    b_=Way(roads.PROM[::-1]); q1=Way(roads.PROM,off=-2.85); q2=Way(roads.PROM[::-1],off=[(0.,3.2),(b_.near(-196.6,2236.4),3.2),(b_.near(-199.0,2236.2),4.05),(b_.near(-203.5,2235.9),4.05),(b_.len,3.6)]); st=Way(lane('main'),off=2.6); S_=[Stroll('w6',q1,q1.near(-214,2240),1.),Stroll('w7',Way(roads.PROM,off=-2.05),Way(roads.PROM,off=-2.05).near(-214.5,2240),1.02),Stroll('w5',q2,q2.near(-188,2242),1.),Stroll('w0',st,st.near(-202.5,2211.5),.95),Stroll('w3',Way(lane('main'),off=3.45),Way(lane('main'),off=3.45).near(-202.5,2211.2),.97)]          # w5 steps aside where the others come towards him
    [q.add(MOV,UPD) for q in S_]
[q.add(MOV) for q in L_]
