"""the ground around the boathouse: heights of the valley, taken from the tiles of the land, and the strip of scree between the walls and the hill.
  python3 st_boathouse_hill.py FOLDER     writes FOLDER/hill.npy: heights on a net of 25 cm, in the axes of the building"""
import sys,os,math; sys.dont_write_bytecode=True; H=os.path.dirname(os.path.abspath(__file__))+'/'; B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; sys.path.insert(0,H); import numpy as np
from st_boathouse_stone import bank,WX,BY
X0,Y0,STEP,NX,NY=-10.,-10.,.25,81,85; WORK='/tmp/claude-0/s/952884577171/scratchpad/work/st_boathouse/cache/'; NET=[None]
def write(folder):
    import glm,json; from scipy.interpolate import LinearNDInterpolator
    P=[]
    for n,(a,b,s,*r) in json.load(open(B+'game/pkg/land/index.json')).items():
        if a<=120 and a+s>=72 and b<=4274 and b+s>=4222: h,v,*_=glm.read(B+'game/pkg/land/'+n+'.glm'); v=v+np.array(h['at'])-np.array([96,4247.5,0]); P.append(v[(np.abs(v[:,0])<20)&(np.abs(v[:,1])<22)])
    P=np.concatenate(P); f=LinearNDInterpolator(P[:,:2],P[:,2]); x,y=np.meshgrid(X0+STEP*np.arange(NX),Y0+STEP*np.arange(NY)); np.save(folder+'hill.npy',f(x,y).astype(np.float32)); print('hill',len(P),'points')
def hill(x,y):
    """height of the valley, places in the axes of the building"""
    if NET[0] is None:
        if not os.path.exists(WORK+'hill.npy'): os.makedirs(WORK,exist_ok=True); write(WORK)
        NET[0]=np.load(WORK+'hill.npy')
    a=min(max((x-X0)/STEP,0),NX-1.001); b=min(max((y-Y0)/STEP,0),NY-1.001); i,j=int(a),int(b); u,v=a-i,b-j; Z=NET[0]; return float((Z[j,i]*(1-u)+Z[j,i+1]*u)*(1-v)+(Z[j+1,i]*(1-u)+Z[j+1,i+1]*u)*v)
soft=lambda t:(lambda q:q*q*(3-2*q))(min(max(t,0.),1.))
WAY=[(-WX+.03,-6.5),(-WX+.03,BY+.03),(WX-.03,BY+.03),(WX-.03,-6.5)]                 # along the feet of the walls, from the lake round the back to the lake
def way(step):
    """places along the walls and the directions away from them"""
    P=[]
    for (ax,ay),(bx,by) in zip(WAY[:-1],WAY[1:]): n=max(int(math.hypot(bx-ax,by-ay)/step),1); P+=[(ax+(bx-ax)*i/n,ay+(by-ay)*i/n) for i in range(n)]
    P=np.array(P+[WAY[-1]]); d=np.gradient(P,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True); return P,np.stack([-d[:,1],d[:,0]],1)
def strip(p,q,t,n1=0.,n2=0.):
    """height of the scree at the distance t from the place p at the wall. Outside, and in front of the building, it dives under the ground of the valley"""
    x=np.asarray(p)+np.asarray(q)*t; z=3.18 if p[1]>5.5 else bank(min(max(p[1],-5.5),6.2)); z+=.07*n1+.022*n2+.05*math.exp(-t/.25)+.20*max(t-.3,0)**1.3-.05*math.exp(-((t-.45)/.2)**2); w=max(soft((t-.35)/1.7),soft((-4.55-p[1])/1.15)); return z*(1-w)+min(z,hill(x[0],x[1])-.12)*w
if __name__=='__main__': write(sys.argv[1])
