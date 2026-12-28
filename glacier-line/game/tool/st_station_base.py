"""the numbers of the station: where its walls, doors and windows are. Used by all st_station_*.py, inside and outside of Blender
The frame of the station: zero = beside the track at metre 4500, height = top of the platform; +y away from the track, +x uphill (east), the middle of the track is y 0, the rails lie at z -.35"""
import math,numpy as np
S0=(-220.555,2387.587,26.35,1.891)                                                   # x y z yaw for at(): the frame in the valley
EDGE=1.48; XW,XE=-40.2,49.0; RW,RE=2.8,3.0; LOW=-.35; NS,RISE,TREAD=5,.16,.28         # edge of the platform, its level part, ramps, steps at the ends
def ramp(x): x=np.asarray(x,float); return LOW*np.clip((XW-x)/RW,0,1)+LOW*np.clip((x-XE)/RE,0,1)
def back(x): return np.interp(x,[-44,-40,-26,-21,-8.5,-7.4,30.9,31.1,49.],[3.35,3.45,3.72,3.72,3.72,4.60,4.60,4.48,4.48])        # where the platform ends to the north
X0,X1,Y0,Y1=-6.5,9.5,6.0,14.2; T=.45; YM=(Y0+Y1)/2; AX=1.5; FLOOR=.16; CEIL=3.76       # the house: outer faces, thickness, ridge, middle, floor and ceiling of the hall
HX0,HX1,HY0,HY1=-2.3,5.3,Y0+T,Y1-T; PART=.15                                          # the hall inside
BX0,BX1,BY=5.75,8.65,4.35                                                            # the glazed bay of the signal box
AXES=[AX-5.7,AX-2.85,AX,AX+2.85,AX+5.7]; GY=[8.2,12.0]                               # axes of the windows on the long and on the short sides
WIN=dict(w=1.15,z=1.05,h=1.80,rise=.18); DOOR=dict(w=1.50,z=FLOOR,h=2.61,rise=.18); BACKDOOR=dict(w=.98,z=FLOOR,h=2.14,rise=.10); UP=dict(w=1.0,z=4.95,h=1.45); ATT_=dict(w=.62,z=7.22,h=.95)
HE=6.75; PITCH=math.radians(36); OVE,OVG=1.0,1.1; ZR=HE+(Y1-Y0)/2*math.tan(PITCH); HIP=8.60; HP=math.radians(50)       # roof: height at the wall, slope, overhang at eaves and gables, ridge, where the cut-off gable begins
SIDES=dict(S=((0,Y0,0),(0,-1,0)),N=((0,Y1,0),(0,1,0)),E=((X1,0,0),(1,0,0)),W=((X0,0,0),(-1,0,0)))
def U(side,q): return -q if side in 'SE' else q                                       # place along a wall (x or y of the station) -> u of its frame
OPEN=dict(S=[(AXES[0],'win'),(AXES[1],'win'),(AXES[2],'door'),(AXES[3],'win')],N=[(AXES[0],'win'),(AXES[1],'win'),(AXES[2],'door'),(AXES[3],'win'),(AXES[4],'win')],E=[(GY[0],'win'),(GY[1],'win')],W=[(GY[0],'win'),(GY[1],'back')])
KIND=dict(win=WIN,door=DOOR,back=BACKDOOR)
def arch(w,z,h,rise,n=12,e=0.):
    """outline of an opening with a flat arch on top, counter-clockwise, from the lower left corner; e widens it"""
    w=w+2*e; R=(w*w/4+rise*rise)/(2*rise); a=math.asin(w/2/R); t=np.linspace(-a,a,n+1)[::-1]; top=np.stack([R*np.sin(t),z+h+e+rise-R+R*np.cos(t)],1); return np.vstack([[[-w/2,z-(e if z>.5 else 0)],[w/2,z-(e if z>.5 else 0)]],top])
DX0,DX1,DY0,DY1,DZ=-20.8,-8.5,3.72,10.5,.70                                           # the loading dock
SX0,SX1,SY0,SY1=-20.0,-9.6,5.35,10.25; SHE=DZ+3.35; SP=math.radians(30)               # the goods shed on it
MASTS=[(34.0,2.78),(-12.0,2.75)]                                                      # masts of the overhead line that stand in the platform
CY0,CY1,CZ0,CZ1=3.05,Y0,3.16,3.98; CX0,CX1=X0-.8,X1+.8; BR=[AX+2.85*(k-2.5) for k in range(6)]        # the roof over the platform: front, wall, heights of its underside, ends, axes of the brackets
def canopy(y): return CZ0+(CZ1-CZ0)*(np.asarray(y,float)-CY0)/(CY1-CY0)
