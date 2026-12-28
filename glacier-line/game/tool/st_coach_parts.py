"""the moving parts of the train: where they hang and how far they go, as numbers and as a function. For the rules and for Unreal; my own pictures use the same numbers.
loco(state) and coach(state) give [(model, x, y, z, yaw, pitch, roll)], all in the frame of the vehicle, angles as at() in st_lib.py reads them: yaw 0 looks along +y, 90 along +x; pitch lifts the front; roll lowers the right side.
venv/bin/python st_coach_parts.py   prints the table"""
import math
# ---- pantograph: height of the wire above the rails -> pitch of the lower arm, pitch of the upper arm, knee (y,z), hinge of the head (y,z). The first row is the folded collector (head at 4.193 m), then it rises. Between two rows: straight lines
WIRE=[(4.193,3.018,-2.071,-3.788,4.142,-2.029,4.078),(4.380,3.595,3.512,-3.787,4.157,-2.030,4.265),(4.570,4.181,9.220,-3.786,4.173,-2.049,4.455),(4.760,4.768,15.022,-3.785,4.189,-2.085,4.645),(4.95,5.354,20.988,-3.783,4.205,-2.140,4.835),(5.20,8.114,27.263,-3.774,4.279,-2.210,5.085),(5.45,11.398,33.394,-3.759,4.366,-2.290,5.335),(5.70,15.797,38.809,-3.731,4.482,-2.360,5.585),(5.95,20.943,43.927,-3.688,4.614,-2.420,5.835)]
FOOT=(0.,-2.240,4.060); LOW,TOP=1.550,1.760                                           # hinge of the lower arm on the roof; lengths of the arms
def panto(wire):
    """three models for the height of the wire. The knee and the head are worked out from the two angles, so that the arms never part"""
    w=min(max(wire,WIRE[0][0]),WIRE[-1][0]); i=max(j for j in range(len(WIRE)-1) if WIRE[j][0]<=w); a,b=WIRE[i],WIRE[i+1]; k=(w-a[0])/(b[0]-a[0]); p,q=(a[c]+(b[c]-a[c])*k for c in(1,2)); y=FOOT[1]-LOW*math.cos(math.radians(p)); z=FOOT[2]+LOW*math.sin(math.radians(p)); u=y+TOP*math.cos(math.radians(q)); v=z+TOP*math.sin(math.radians(q))
    return [('loco_panto_low',*FOOT,180.,p,0.),('loco_panto_top',0.,y,z,0.,q,0.),('loco_panto_head',0.,u,v,0.,0.,0.)]
# ---- cab: numbers of the front one; the rear one is the same, turned by half a circle
dial=lambda v,lo,hi:-135.+270.*(min(max(v,lo),hi)-lo)/(hi-lo)
def cab(power=0.,electric=0.,air=0.,direction=0,speed=0.,pipe=5.,cylinder=0.,force=0.,handbrake=0.,wiper=0.):
    """power, electric, air, handbrake, wiper 0 .. 1; direction 1 forwards, 0, -1 backwards; speed km/h, pipe and cylinder bar, force kN (pulls: +)"""
    lever=lambda v:25.-70.*v; N=-40.; D=((-.6915,5.6003,2.3284),(-.568,5.6003,2.3284),(-.272,5.6003,2.3284))
    return [('loco_lever_air',-.795,5.430,2.203,0.,lever(air),0.),('loco_lever_power',-.068,5.430,2.203,0.,lever(power),0.),('loco_lever_brake',.042,5.430,2.203,0.,lever(electric),0.),('loco_reverser',.170,5.421,2.2145,-48.*direction,0.,0.),('loco_handbrake',.815,4.1085,2.260,0.,0.,-1080.*handbrake),
        ('loco_needle_speed',-.420,5.5920,2.3185,0.,N,dial(speed,0,120)),('loco_needle',*D[0],0.,N,dial(pipe,0,8)),('loco_needle',*D[1],0.,N,dial(cylinder,0,6)),('loco_needle',*D[2],0.,N,dial(force,-200,200)),
        ('loco_wiper_right',.3929,6.0146,3.433,3.408,8.501,WIPE[0]*wiper),('loco_wiper_left',-.6528,5.9998,3.433,-3.408,8.501,WIPE[1]*wiper)]
WIPE=(-50.,35.)                                                                       # end of the swing of the right and of the left wiper; 0 is their rest
turned=lambda L:[(n,-x,-y,z,yaw+180.,p,r) for n,x,y,z,yaw,p,r in L]
def loco(wire=5.95,way=0.,front={},rear={}):
    """way: metres rolled towards +y"""
    r=-math.degrees(way/.535)%360.; return [('loco',0.,0.,0.,0.,0.,0.)]+[('loco_bogie',0.,y,0.,0.,0.,0.) for y in(3.10,-3.10)]+[('loco_wheels',0.,y,.535,0.,r,0.) for y in(4.25,1.95,-1.95,-4.25)]+panto(wire)+cab(**front)+turned(cab(**rear))
def coach(way=0.,right=0.,left=0.,end_front=0.,end_rear=0.,inner_front=0.,inner_rear=0.):
    """0 closed .. 1 open. right: entrance at the front on the right, left: entrance at the back on the left. An entrance first comes out (first .12 of the way), then it slides back along the wall"""
    r=-math.degrees(way/.375)%360.; side=lambda k:(.055*min(k/.12,1.),-.80*max((k-.12)/.88,0.)); a,b=side(right); c,d=side(left)
    L=[('coach',0.,0.,0.,0.,0.,0.)]+[('coach_bogie',0.,6.5,0.,0.,0.,0.),('coach_bogie',0.,-6.5,0.,180.,0.,0.)]+[('coach_wheels',0.,y,.375,0.,r,0.) for y in(7.4,5.6,-5.6,-7.4)]+[('coach_side_door',a,7.43+b,0.,0.,0.,0.),('coach_side_door',-c,-7.43-d,0.,180.,0.,0.)]
    for y,k in((9.041,end_front),(-9.041,end_rear)): L+=[('coach_end_door',-.235-.45*k,y,1.020,0.,0.,0.),('coach_end_door',.235+.45*k,y,1.020,180.,0.,0.)]
    return L+[('coach_inner_door',.82*inner_front,6.78,1.020,0.,0.,0.),('coach_inner_door',-.82*inner_rear,-6.78,1.020,180.,0.,0.)]
if __name__=='__main__':
    for t,L in(('engine, wire at 5.95 m, everything at rest',loco()),('coach, doors closed',coach())):
        print(t); [print('  %-18s x %8.4f  y %8.4f  z %7.4f   yaw %7.2f  pitch %7.2f  roll %7.2f'%q) for q in L]
    for w in[r[0] for r in WIRE]: print('wire %.2f'%w,' '.join('%s y %.3f z %.3f pitch %.3f'%(n[11:],y,z,p) for n,x,y,z,yaw,p,r in panto(w)))
