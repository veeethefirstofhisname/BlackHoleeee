"""the numbers of the houses: where they stand, how large they are, how the ground lies around them. Used by all st_houses_*.py, inside and outside of Blender
Every place has its own frame: x to the right, y to the back as one looks at the plan, the front of the house looks to -y; TURN is anti-clockwise as in town.py"""
import math,numpy as np
B_='/tmp/claude-0/s/952884577171/scratchpad/b3d/'
PLOT=dict(ruedi=(1561.1,1863.1,3.60,170.1),demir=(569.7,2010.1,3.00,140.8),hotel=(-295.,2791.3,2.60,-17.),grave=(-121.,2712.,0.,14.),bakery=(-174.,2681.,6.06,4.))
_g={}
def ground(name,x,y):
    """height of the ground of the valley in the frame of a place (measured once into geo/st_houses_ground.npz)"""
    if not _g: _g.update(np.load(B_+'geo/st_houses_ground.npz'))
    a=_g[name]; x0,y0,s=_g[name+'_f'][3:]; u=np.clip((np.asarray(x,float)-x0)/s,0,a.shape[1]-1.001); v=np.clip((np.asarray(y,float)-y0)/s,0,a.shape[0]-1.001); i,j=np.floor(v).astype(int),np.floor(u).astype(int); p,q=u-j,v-i; return (a[i,j]*(1-p)+a[i,j+1]*p)*(1-q)+(a[i+1,j]*(1-p)+a[i+1,j+1]*p)*q-PLOT[name][2]
# ---- Ruedi: outer faces, thickness of the walls, floor, ceiling, floor above, roof
RX,RY,RT=4.4,3.7,.42; RF,RC,RU=.34,2.60,2.76; RHE,RP=3.60,math.radians(34); RZR=RHE+RX*math.tan(RP); RVF,RVB,RVE=1.05,.75,.80
SX0,SX1,SY0,SY1=-RX+RT,1.02,-RY+RT,1.02                                              # the living room
HX0,HX1=1.12,2.62                                                                    # the hall
WW,WZ,WH=.95,RF+.80,1.20                                                             # windows
RDX,RDW,RDH=1.87,.98,2.04                                                            # front door
SDY0,SDY1,SDH=-1.46,-.56,2.00                                                        # door from the hall to the living room (along y)
RWIN=dict(S=[-2.90,-.50,3.45],W=[-1.95,2.25],E=[-2.0,2.2],N=[-2.2,1.6]); STUBE=dict(S=(-2.90,-.50),W=(-1.95,),E=(),N=())
RST=dict(x0=1.02,x1=2.72,y=-5.75,n=6,rise=.172,tread=.33)                             # steps from the garden to the road
FENCE_Y=-5.50; FENCE_X=7.0
DRAWER=(-.50,-2.52,RF+.80)                                                           # where one stands to open the drawer: middle of its front
# ---- the house of the Demirs: outer faces, net shed, foot bridge
DX0,DX1,DY0,DY1=-5.7,1.5,-3.3,3.3; DF=.30; DHE,DP=4.55,math.radians(38); DB=2.62
NX0,NX1,NY0,NY1=2.3,6.3,-3.4,1.2
BR=dict(x=-1.6,y0=-6.6,y1=-12.4,w=1.35)
# ---- the hotel
OX,OY0,OY1=18.,-6.5,6.; OB=3.6; OF=.12; OG=3.55; OH=2.95; ON=3
TE_Y=13.2; TE_X=19.5                                                                  # the terrace: how far it reaches to the lake
GR=[(-1.35,.75),(0.,.80),(1.42,.72),(2.85,.70),(4.10,.62)]                             # the graves: middle and half width of their plots

KX0,KX1,KY0,KY1,KC=DX0+.4,-1.25,DY0+.4,DY1-.4,2.46                                      # the kitchen of the Demirs: inner faces of its walls, height of its ceiling
