"""the numbers of the lonely houses: where they stand and how the ground lies around them. Used by all st_huts_*.py, inside and outside of Blender
Every place has its own frame like the houses of st_houses_base.py: x to the right, y to the back, z = 0 at the height given here; TURN is anti-clockwise"""
import math,numpy as np
import st_houses_base as _B
B_=_B.B_
PLOT=dict(fort=(-1118.,862.,340.34,20.),chapel=(-79.,4241.,13.50,-20.),bee=(-609.,717.,347.59,85.),farm=(-769.,4680.,8.94,0.),yard=(-65.,2803.,0.,37.),look=(-71.61,448.68,242.60,0.))
AREA=dict(fort=(-14,14,-16,12),chapel=(-14,14,-16,14),bee=(-12,12,-10,14),farm=(-20,20,-20,16),yard=(-16,18,-8,14),look=(-9,7,-10,9))
_B.PLOT.update({'hut_'+k:v for k,v in PLOT.items()})
def ground(name,x,y):
    """height of the ground of the valley in the frame of a place, measured from its z (st_huts_ground.py)"""
    if 'hut_fort' not in _B._g: _B._g or _B.ground('ruedi',0,0); z=np.load(B_+'geo/st_huts_ground.npz'); _B._g.update({k:z[k] if k[-2:]=='_f' else z[k].astype(float)+_B.PLOT[k][2] for k in z.files})
    return _B.ground('hut_'+name,x,y)
# ---- fort: the hut (outer faces, height of floor and eaves, pitch), the door in its east wall, the yard, the front of the bunker
FX0,FX1,FY0,FY1=-5.9,-1.9,-1.3,3.5; FF,FE,FP=.18,2.42,math.radians(36); FT=.15
FDY,FDW,FDH=1.42,.94,2.02                                                             # door: middle along y, width, height
FWS,FWN,FWW,FWH,FWZ=(-3.75,-3.75,.86,.92,FF+.92)                                      # windows in the south and north wall: x, x, width, height, sill
BKX0,BKX1,BKY,BKH=.35,5.55,-4.55,2.35                                                 # the front of the bunker
POLE=(5.05,2.25)
def mound(x,y):
    """height of the grass over the bunker"""
    x,y=np.asarray(x,float),np.asarray(y,float); g=ground('fort',x,y); dx=np.maximum(np.maximum(BKX0-x,x-BKX1),0); dy=np.maximum(np.maximum(-6.9-y,(y-BKY)*1.9),0); d=np.hypot(dx,dy); n=.10*np.sin(x*1.7+.6)*np.cos(y*1.3)+.06*np.sin(x*3.9+y*2.7)
    s=np.clip(1-d/3.3,0,1); s=s*s*(3-2*s); return np.maximum(g-.10+0*s,g+(BKH+.06+n-np.minimum(g,0))*s-.10*(1-np.clip(s*6,0,1)))
# ---- chapel: the chapel along x (outer faces, eaves, pitch, its door in the east), the cottage north of it, the wall towards the lake
CX0,CX1,CY0,CY1=-6.5,-2.2,-4.7,-1.1; CE,CP=2.95,math.radians(47); CDY=(CY0+CY1)/2
CH0,CH1,CH2=-6.3,-2.45,4.55; CHE,CHP=2.40,math.radians(40); CHD=.62                       # x, x, back; door: middle along y
CWY=-5.02
# ---- bee house: outer faces, eaves, pitch, the table
BX0,BX1,BY0,BY1=-2.85,2.85,2.45,4.65; BE,BP=2.27,math.radians(31); BTX,BTY=3.05,.55
# ---- farm: the house (outer faces, height of the stone base, eaves, pitch), the barn beside it, bench, chess table
AX0,AX1,AY0,AY1=-9.8,-.8,2.3,9.8; AB,AE,AP=2.05,4.72,math.radians(25); ADX=-1.95       # house door: middle along x, in the stone base
SX0,SX1,SY0,SY1=1.3,9.9,3.1,10.0; SB,SE,SP=.95,3.15,math.radians(29); STX,SGX=2.65,6.3  # stable door, barn door
ABX,ACX,ACY=-4.45,-4.45,1.12
# ---- boat yard: shed (posts), eaves, pitch, middle of the boat, the rails of the slip; planks that dry
YX0,YX1,YY0,YY1=-8.2,-2.3,-3.3,2.5; YE,YP=3.25,math.radians(27); YBX,YBY=-3.85,-.35; YR,YG=-6.55,.50; YPX,YPY=4.1,-2.55
# ---- lookout: the platform of slabs under the bench, the bench, the railing (points), the plate
LP=(-2.45,-.75,-.75,1.45); LBX,LBY,LBA=-1.72,.42,math.atan2(-.78,.62); LR=[(1.05,2.7),(1.22,1.25),(1.10,-.05),(1.02,-1.35),(.62,-2.75)]; LPL=(.72,-1.08)
# ---- where no grass, no plant and no stone of the valley may grow (boxes x0,x1,y0,y1 in the frames of the places); the report gives them to the one who thins out the forest and the meadow
CLEAR=dict(yard=[(-8.8,-1.6,-4.0,3.2),(-7.6,-5.5,2.,9.),(1.6,6.6,-3.3,-1.8),(-1.6,1.7,-1.6,1.6)],look=[(-2.6,-.6,-.9,1.6),(.3,1.4,-3.,2.9),(-.9,1.,-1.7,1.5)],farm=[(-10.4,10.6,1.6,10.8),(-6.2,2.0,-1.8,2.4),(5.6,10.6,-2.6,1.6),(-6.6,-3.0,-5.4,-3.4),(-11.6,-6.8,-3.2,1.9),(3.6,6.4,-9.0,3.2)],bee=[(-3.4,3.4,1.7,5.0),(-4.2,-3.2,1.2,4.2),(2.3,4.3,.1,1.1),(-1.6,1.9,-1.5,1.7)],chapel=[(-6.9,-1.6,-5.2,5.0),(-1.8,3.3,-1.6,3.2),(2.5,7.4,.8,6.),(-2.4,6.5,-5.4,-4.7),(1.5,4.0,-4.4,-3.2)],fort=[(-6.3,-1.3,-1.8,4.0),(-1.9,6.5,-4.6,4.0),(-.2,6.1,-7.2,-2.9),(-1.2,2.3,3.6,4.7)])
