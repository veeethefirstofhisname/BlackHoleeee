"""does everybody fit into the cars? Bodies as round limbs around the joints of the game's own people (st_cars_sit.cpp) against the distance functions of the insides:  st_cars_sit.py
prints per car and place how deep each part of the body goes into each thing (centimetres; a cushion gives way by 2 to 4)"""
from st_cars_kit import *
import subprocess,st_cars_coupe as C,st_cars_jeep as J,st_cars_bus as U
W=os.environ.get('GL_BUILD','/tmp/claude-0/s/952884577171/scratchpad/work/cars/build')+'/'; r=subprocess.run(['g++','-std=c++17','-O2','-I'+H+'../core','-o',W+'sit',H+'st_cars_sit.cpp'],capture_output=True,text=True); assert r.returncode==0,r.stderr[:900]; T=subprocess.run([W+'sit',H+'../data'],capture_output=True,text=True).stdout
LIMB=[('hips','pelvis','pelvis',.105),('trunk','pelvis','chest',.10),('breast','chest','neck',.095),('head','head','head',.10)]+[q for s in 'lr' for q in((s+' thigh',s+'hip',s+'knee',.068),(s+' shin',s+'knee',s+'ankle',.048),(s+' foot',s+'ankle',s+'ball',.040),(s+' arm',s+'shoulder',s+'elbow',.042),(s+' forearm',s+'elbow',s+'hand',.034))]
at=lambda f,o,mx=1:lambda P:f((P-A(o,float)))
def ring(c,a,R,r=.013):
    a=nrm(a); return lambda P:(lambda q:np.hypot(np.linalg.norm(q-(q@a)[:,None]*a,axis=1)-R,q@a)-r)(P-A(c,float))
def hull(P): Q=np.abs(P[:,:1]); Q=np.c_[Q,P[:,1:]]; return np.minimum(np.where(P[:,1]>-.43,np.minimum(np.minimum(C.door_top(Q),C.door_mid(Q)),np.minimum(C.door_low(Q),C.door_arm(Q))),C.quarter(Q)),C.ceiling(P,0))
CO=lambda o:{'cushion':at(C.s_cush,o),'back':at(C.s_back,o)}
def coupe(i):
    d={'wheel':ring((-.42,.38,.72),(0,-.914,.407),.18),'dash':lambda P:np.minimum(C.upper(P),C.lower(P)),'console':C.console,'floor':C.floor,'roof and doors':hull,'pad':lambda P:cyl(P,(-.42,.385,.715),(0,-.914,.407),.07,.03)}
    if i<2: d.update(CO(((-.42,.42)[i],-.14,.215)))
    else: d.update({'cushion':C.bench,'back':C.benchback,'front seat':at(C.s_back,((-.42,.42)[i-2],-.14,.215))}); d.pop('wheel')
    return d
def jeep(i):
    d={'wheel':ring((-.38,.275,1.10),(0,-.788,.616),.19,.011),'dash':J.dash,'floor':J.tub,'roof and doors':lambda P:np.minimum(J.upper(P),np.minimum(J.lower(P),J.roof(P)))}
    if i<2: o=((-.38,.38)[i],-.30,.585); d.update({'cushion':at(J.cush,o),'back':at(J.backr,o)})
    else: d.update({'cushion':lambda P:smax(np.maximum(P[:,2]-.892,.86-P[:,2]),rr2(P[:,0],P[:,1]+1.225,.59,.235,.04),.02),'back':lambda P:(lambda q:smax(np.abs(q[:,1])-.03,rr2(q[:,0],q[:,2],.585,.2,.05),.02))(L(P,(0,-1.475,1.155),A([[1,0,0],[0,.988,.155],[0,-.155,.988]]).T)),'front seat':at(J.backr,((-.38,.38,0)[i-2],-.30,.585))})
    return d
def bus(i,o):
    d={'floor':lambda P:np.minimum(U.floor(P),U.drv(P)),'walls':lambda P:np.minimum(U.upper(P),U.lower(P)),'ceiling':U.ceiling}
    if i==0: d.update({'wheel':ring((-.55,3.62,1.45),(0,-.545,.839),.235,.0155),'desk':U.desk,'binnacle':U.binnacle,'console':U.console,'counter':U.counter,'cushion':lambda P:smax(np.maximum(P[:,2]-1.045,.93-P[:,2]),rr2(P[:,0]+.55,P[:,1]-3.11,.248,.245,.06),.03),'partition':U.partition})
    else: d.update({'cushion':at(lambda P:smax(np.maximum(P[:,2]-.452,.375-P[:,2]),rr2(P[:,0],P[:,1],.213,.215,.06),.03),o),'back':at(lambda P:(lambda q:smax(np.abs(q[:,1])-.030,rr2(q[:,0],q[:,2],.21,.355,.1),.02))(L(P,(0,-.255,.770),A([[1,0,0],[0,.978,.208],[0,-.208,.978]]).T)),o)})
    return d
for l in T.splitlines():
    w=l.split(); car,who,i=w[0],w[1],int(w[2]); G={w[k]:A(w[k+1:k+4],float) for k in range(3,len(w),4)}
    if car=='bus_body' and i>0: o=[(-.86,.62,.5),(-.42,.62,.5),(-.86,-.15,.5),(-.42,-.15,.5),(-.86,-.92,.5),(-.42,-.92,.5),(-.86,-1.69,.5),(-.42,-1.69,.5),(-.86,-2.47,.72),(-.42,-2.47,.72),(-.86,-3.74,.5),(-.42,-3.74,.5),(.83,.76,.5),(.83,-1.55,.5),(.83,-2.4,.72),(.83,-3.74,.5)][i-1]
    else: o=None
    if car=='bus_body' and i in(2,4,6,8): continue
    D=coupe(i) if car=='coupe_blue' else jeep(i) if car=='jeep_body' else bus(i,o); out=[]
    for n,a,b,r in LIMB:
        P=G[a]+(G[b]-G[a])*np.linspace(0,1,9)[:,None]
        if n=='head': P=P[:1]+A((0,.02,.075))
        for k,f in D.items():
            e=r-f(P).min()
            if e>.008 and not(k in('back','cushion') and e<.035) and not(k=='floor' and 'foot' in n and e<.03) and not(k=='wheel' and 'forearm' in n): out.append('%s/%s %.1f'%(n,k,e*100))
    e=(G['leye']+G['reye'])/2; print('%-10s %-6s %2d eye %.2f %.2f knees %.2f %.2f hips %.2f | %s'%(car,who,i,e[1],e[2],G['lknee'][1],G['lknee'][2],G['pelvis'][2],', '.join(out)))
