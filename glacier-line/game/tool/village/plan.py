# plans the rounds of the villagers over the walk grid: ways, stops, times; writes the table of gl_village.h
import numpy as np,struct,heapq,sys,json,cv2
from numba import njit
from pic import *
T=720.; ACC=.9; GAME='/home/user/BlackHoleeee/glacier-line/game/'
g=load(); z=g['z']; clear=g['clear']; lane=g['lane']
def line(n): d=open(GAME+'data/%s.line'%n,'rb').read(); c,=struct.unpack_from('<I',d,4); return np.frombuffer(d,'<f8',c*3,24).reshape(-1,3)
import cv2
lane2=cv2.dilate((lane>0).astype(np.uint8),np.ones((5,5),np.uint8))>0
walk=(z>-900)&(clear>0)&(lane<9)
edge=cv2.distanceTransform((z>-900).astype(np.uint8),cv2.DIST_L2,5)*S; solid=cv2.distanceTransform(((clear>0)).astype(np.uint8),cv2.DIST_L2,5)*S
paved=np.zeros((NY,NX),np.uint8)
for n,w in (('lane_main',2.),('lane_left',1.7),('lane_right',1.7),('lane_up',1.7),('lane_water',2.8)):
    p=line(n); cv2.polylines(paved,[np.round(np.c_[(p[:,0]-X0)/S-.5,(p[:,1]-Y0)/S-.5]).astype(np.int32)],False,1,int(round(2*w/S)))
q=(np.arange(NX)+.5)*S+X0; r=(np.arange(NY)+.5)*S+Y0; XX,YY=np.meshgrid(q,r)
paved[(g['tk']==3)|(g['tk']==4)]=1
wood=cv2.distanceTransform(((g['tk']!=5)).astype(np.uint8),cv2.DIST_L2,5)*S
gy,gx=np.gradient(np.where(z<-900,np.nan,z),S); slope=np.nan_to_num(np.hypot(gx,gy),nan=.5)
places=[(a,b,x,y) for a,b,x,y in spots() if X0<x<X0+NX*S and Y0<y<Y0+NY*S]
hold=np.ones((NY,NX),bool)
def held(own):
    hold=np.ones((NY,NX),bool)
    for a,b,x,y in places:
        if a in (own or '').split(): continue
        if b=='person': hold&=np.hypot(XX-x,YY-y)>1.55
        elif b in('thing','spot') and a not in('jetty','band_room','bus_village','cafe_door','football_meadow','river_mouth'): hold&=np.hypot(XX-x,YY-y)>1.3
    return hold
for a,b,x,y in []:
    if b=='person': hold&=np.hypot(XX-x,YY-y)>1.55
    elif b in('thing','spot') and a not in('jetty','band_room','bus_village'): hold&=np.hypot(XX-x,YY-y)>1.3
@njit(cache=True)
def dijkstra(C,Z,si,sj,ti,tj,S):
    ny,nx=C.shape; D=np.full((ny,nx),np.inf); P=np.full((ny,nx),-1,np.int32); D[sj,si]=0.; h=[(0.,si,sj)]
    while h:
        f,i,j=heapq.heappop(h)
        if i==ti and j==tj: break
        d0=D[j,i]
        if f>d0+np.hypot(ti-i,tj-j)*S*1.0+1e-6: continue
        for k in range(8):
            a=i+(1,-1,0,0,1,1,-1,-1)[k]; b=j+(0,0,1,-1,1,-1,1,-1)[k]
            if a<0 or b<0 or a>=nx or b>=ny or C[b,a]>1e6 or abs(Z[b,a]-Z[j,i])>.24: continue
            d=d0+(C[b,a]+C[j,i])*.5*S*(1. if k<4 else 1.41421356)
            if d<D[b,a]-1e-9: D[b,a]=d; P[b,a]=j*nx+i; heapq.heappush(h,(d+np.hypot(ti-a,tj-b)*S*1.0,a,b))
    return P,D[tj,ti]
def cell(x,y): return int((x-X0)/S),int((y-Y0)/S)
def cost(seed,wide,ends):
    n=np.random.default_rng(seed).random((NY//24+2,NX//24+2)).astype(np.float32); n=cv2.resize(n,(NX,NY),interpolation=cv2.INTER_CUBIC)
    c=np.where(paved>0,1.,2.3)+n*.5; c*=np.where(clear==1,4,np.where(clear==2,1.5,1.)); c*=np.where(edge<.8,3,np.where(edge<1.3,1.4,1)); c*=np.where(lane2,16,1); c*=np.where(slope>.45,3,1); c*=np.where(solid<wide,8,1); ok=walk.copy(); h=hold.copy()
    for x,y in ends: h|=np.hypot(XX-x,YY-y)<2.2
    c[~(ok&h)]=1e9; c[lane>0]*=1.0; return c
def height(x,y):
    i,j=cell(x,y); u=z[max(j-1,0):j+2,max(i-1,0):i+2]; d=np.hypot(XX[j-1:j+2,i-1:i+2]-x,YY[j-1:j+2,i-1:i+2]-y); ok=(u>-900)&(abs(u-np.median(u[u>-900]) if (u>-900).any() else 0)<.4) if (u>-900).any() else np.zeros(u.shape,bool)
    if not ok.any(): raise SystemExit('no ground at %.2f,%.2f'%(x,y))
    w=ok/np.maximum(d,.02); return float((np.where(ok,u,0)*w).sum()/w.sum())
def leg(pts,seed,wide,fold=False):
    full=[]; C=cost(seed,wide,[])
    for (a,b) in zip(pts[:-1],pts[1:]):
        s,t=cell(*a),cell(*b)
        for w,q in ((s,a),(t,b)):
            if C[w[1],w[0]]>1e6: raise SystemExit('stands badly: %s clear %d z %.2f hold %d'%(q,clear[w[1],w[0]],z[w[1],w[0]],hold[w[1],w[0]]))
        R,d=dijkstra(C,z,s[0],s[1],t[0],t[1],S)
        if not np.isfinite(d): raise SystemExit('no way from %s to %s'%(a,b))
        o=[]; k=t[1]*NX+t[0]
        while k>=0: o.append((X0+(k%NX+.5)*S,Y0+(k//NX+.5)*S)); k=R[k//NX,k%NX]
        o=np.array(o[::-1]); o[0]=a; o[-1]=b; full+=list(o if not full else o[1:])
    p=np.array(full); d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; n=max(2,int(d[-1]/.4)+1); u=np.linspace(0,d[-1],n); p=np.c_[np.interp(u,d,p[:,0]),np.interp(u,d,p[:,1])]
    again=fold
    while again:                    # a point on the way must not lead into a dead end and back
        again=False
        for i in range(1,len(p)-4):
            for j in range(min(i+20,len(p)-2),i+3,-1):
                if np.hypot(*(p[i]-p[j]))<.55*.4*(j-i): p=np.r_[p[:i+1],p[j:]]; again=True; break
            if again: break
    def at(q): return C[np.clip(((q[:,1]-Y0)/S).astype(int),0,NY-1),np.clip(((q[:,0]-X0)/S).astype(int),0,NX-1)]
    lim=np.maximum(at(p)*1.35,2.0)
    for k in range(400):
        m=p.copy(); m[1:-1]+=.45*(.5*(p[:-2]+p[2:])-p[1:-1]); bad=at(m)>lim; m[bad]=p[bad]; p=m; lim=np.maximum(lim,0)
    return np.c_[p,[height(*q) for q in p]]
def rdp(p,e):
    keep=np.zeros(len(p),bool); keep[[0,-1]]=1; st=[(0,len(p)-1)]
    while st:
        a,b=st.pop()
        if b-a<2: continue
        d=p[b]-p[a]; L=d@d; u=np.clip(((p[a:b+1]-p[a])@d)/max(L,1e-9),0,1); r=np.abs(p[a:b+1]-p[a]-u[:,None]*d)*np.array([1,1,.8]); q=r.max(1); k=int(q.argmax())
        if q[k]>e: keep[a+k]=1; st+=[(a,a+k),(a+k,b)]
    return p[keep]
def away(x,y): i,j=cell(x,y); a,b=np.gradient(cv2.GaussianBlur(solid[j-8:j+9,i-8:i+9],(0,0),2)); return float(np.degrees(np.arctan2(b[8,8],a[8,8])))
# ---- benches: middle of the seat, direction
Zq=np.load('/tmp/claude-0/s/952884577171/scratchpad/b3d/game/place/st_quay.npz'); b0,b1,tr=Zq['story__quay_bench_0'],Zq['story__quay_bench_1'],Zq['story__quay_treeseat']
BENCH=dict(A=b0[0],B=b0[1],C=b0[2],D=b1[0],E=b1[1],F=b1[2],G=b1[3],H=b1[4],T=tr[0])
def bench(n,x):
    M=BENCH[n]; hy,fy=(.05,.80) if n!='T' else (.47,1.36); w=lambda a,b:M[:2,:2]@np.array([a,b])+M[:2,3]; return w(x,hy),w(x,fy),float(np.degrees(np.arctan2(M[0,1],M[1,1])))
exec(open('people.py').read())
def build():
    import hashlib,pickle,os; k=hashlib.md5((repr(ROUTES)+open('plan.py').read().split('def build')[0]).encode()).hexdigest()
    if os.path.exists('legs_%s.pkl'%k): return pickle.load(open('legs_%s.pkl'%k,'rb'))
    o=build_(); pickle.dump(o,open('legs_%s.pkl'%k,'wb')); return o
def build_():
    out=[]
    global hold; bad=0
    for n,R in enumerate(ROUTES):
      try:
        hold=held(R.get('own')); st=[]; via=[]; seq=[]
        for q in R['do']:
            if q[0]=='via': via.append((q[1],q[2])); continue
            if q[0]=='sit': hip,f,yaw=bench(q[1],q[2]); s=dict(at=tuple(f),hip=tuple(hip),yaw=yaw,act=q[3],least=q[4],w=q[5],sit=1,meet=q[6] if len(q)>6 else None)
            else: s=dict(at=(q[1],q[2]),yaw=q[3],act=q[4],least=q[5],w=q[6],sit=0,meet=q[7] if len(q)>7 else None)
            s['via']=via; via=[]; s['yaw']=away(*s['at']) if s['yaw'] is None else s['yaw']; seq.append(s)
        if via: seq[0]['via']=via
        legs=[]
        for i,s in enumerate(seq):
            t=seq[(i+1)%len(seq)]; same=np.hypot(s['at'][0]-t['at'][0],s['at'][1]-t['at'][1])<.01 and not t['via']
            legs.append(np.array([[*s['at'],height(*s['at'])]]*2) if same else leg([s['at'],*t['via'],t['at']],n*31+i*7+R.get('seed',0),.68 if R.get('pair') else .45,R['name']=='jogger'))
        L=[float(np.linalg.norm(np.diff(q,axis=0),axis=1).sum()) for q in legs]; out.append(dict(R=R,stops=seq,legs=legs,len=L)); print('%-10s %4.0f m  %s'%(R['name'],sum(L),' '.join('%.0f'%q for q in L)),flush=True)
      except SystemExit as e: print('!!',R['name'],e); bad+=1
    if bad: sys.exit(1)
    return out

def soft(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def takes(L,v): return 0. if L<.02 else L/v+v/ACC if L>v*v/ACC else 2*np.sqrt(L/ACC)
def went(L,v,t):
    if L<.02: return np.zeros_like(t)
    u=min(v,np.sqrt(L*ACC)); ta=u/ACC; E=takes(L,v); t=np.clip(t,0,E); return np.where(t<ta,.5*ACC*t*t,np.where(t>E-ta,L-.5*ACC*(E-t)**2,.5*u*ta+u*(t-ta)))
def right(d): return np.array([np.cos(np.radians(d)),-np.sin(np.radians(d))])
def slot(s,side): return right(s['yaw'])*side*(.36 if s['sit'] else .45 if 'talk' in s['act'] else .42)
def dense(p):
    arc=lambda p: np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1))]
    a=arc(p)
    if a[-1]>1:
        n=int(np.ceil(a[-1]/.25)); u=a[-1]*np.arange(n+1)/n; p=np.c_[[np.interp(u,a,p[:,k]) for k in range(3)]].T
        for k in range(12): p[1:-1]=p[1:-1]*.5+(p[:-2]+p[2:])*.25
        a=arc(p)
    return p,a
def path(o,i): return way_(o,i)[:2]
def way_(o,i):
    if 'arc' not in o: o['arc']={}
    if i not in o['arc']: q=np.round(rdp(o['legs'][i],.03),2); o['arc'][i]=(*dense(q),q)
    return o['arc'][i]
def onway(o,i,s,side):
    p,a=path(o,i); f=lambda u:np.c_[np.interp(u,a,p[:,0]),np.interp(u,a,p[:,1])]; c=f(s)
    if side==0: return c
    d=f(np.minimum(s+.6,a[-1]))-f(np.maximum(s-.6,0)); d/=np.maximum(np.linalg.norm(d,axis=1),1e-9)[:,None]; b=np.c_[d[:,1],-d[:,0]]*side*.40; S0,S1=o['stops'][i],o['stops'][(i+1)%len(o['stops'])]; L=a[-1]
    u=soft(3,0,s)[:,None]; w=soft(L-3,L,s)[:,None]; b=b*(1-u)+slot(S0,side)*u; return c+b*(1-w)+slot(S1,side)*w
def times(o,rng):
    """how long everybody stays where, so that the round closes and the meetings fit"""
    R=o['R']; P=T/R.get('laps',1); S=o['stops']; n=len(S); go=[takes(path(o,i)[1][-1],R['v']) for i in range(n)]; W=np.array([s['w']*rng.uniform(.5,1.6) for s in S]); m=[i for i in range(n) if s_meet(S[i])]; stay=np.zeros(n)
    if not m:
        free=P-sum(go)-sum(s['least'] for s in S)
        if free<0: raise SystemExit('%s: %.0f s too long'%(R['name'],-free))
        stay=np.array([s['least'] for s in S])+free*W/W.sum(); o['stay'],o['go'],o['start']=stay,go,o.get('phase',0.); return
    for a,b in zip(m,m[1:]+[m[0]]):
        t0=MEET[S[a]['meet']]; t1=MEET[S[b]['meet']][0]; stay[a]=t0[1]; idx=[(a+1+k)%n for k in range((b-a-1)%n)]; gap=(t1-t0[0]-t0[1])%P if len(m)>1 or b!=a else P-t0[1]; free=gap-sum(go[i] for i in [a]+idx)-sum(S[i]['least'] for i in idx)
        if free<0: raise SystemExit('%s: from %s to %s %.0f s too long'%(R['name'],S[a]['meet'],S[b]['meet'],-free))
        w=sum(W[i] for i in idx)
        if w>0:
            for i in idx: stay[i]=S[i]['least']+free*W[i]/w
        else: stay[a]+=free
    s=MEET[S[m[0]]['meet']][0]
    for i in range(m[0]): s-=stay[i]+go[i]
    o['stay'],o['go'],o['start']=stay,go,s%P
def s_meet(s): return s['meet'] is not None
tt=np.arange(0,T,.25)
def track(o,side):
    R=o['R']; P=T/R.get('laps',1); t=(tt-o['start'])%P; r=np.zeros((len(tt),2)); a=0.
    for i,s in enumerate(o['stops']):
        k=(t>=a)&(t<a+o['stay'][i]+1e-9); r[k]=np.array(s['at'])+slot(s,side)*(side!=0)
        if s['sit']: hip=np.array(s['hip'])+slot(s,side)*(side!=0); q=t[k]-a; e=o['stay'][i]-q; N=len(o['stops']); q=q+99*(N>1 and o['stops'][i-1]['sit'] and path(o,i-1)[1][-1]<.02); e=e+99*(N>1 and o['stops'][(i+1)%N]['sit'] and path(o,i)[1][-1]<.02); u=np.minimum(np.clip((q-.8)/1.4,0,1),np.clip((e-.6)/1.4,0,1))[:,None]; r[k]=r[k]*(1-u)+hip*u
        a+=o['stay'][i]; k=(t>=a)&(t<a+o['go'][i]+1e-9)
        if k.any() and path(o,i)[1][-1]>.02: r[k]=onway(o,i,went(path(o,i)[1][-1],R['v'],t[k]-a),side)
        elif k.any(): r[k]=np.array(s['at'])
        a+=o['go'][i]
    return r
def sides(R): return (-1,1) if R.get('pair') else (0,)
def meets(a,b): return bool({s['meet'] for s in a['stops'] if s['meet']}&{s['meet'] for s in b['stops'] if s['meet']})
def close(a,b):
    if bool(a['R'].get('rain'))!=bool(b['R'].get('rain')) or not set(a['R']['when'].split())&set(b['R']['when'].split()): return 0
    n=0
    for x in a['tr']:
        for y in b['tr']: d=np.hypot(*(x-y).T); n+=int((d<(.6 if meets(a,b) else .70)).sum())
    return n
def solve(o,most):
    rng=np.random.default_rng(5)
    for a in o: a['phase']=rng.uniform(0,T/a['R'].get('laps',1)); times(a,rng); a['tr']=[track(a,s) for s in sides(a['R'])]
    for turn in range(most):
        n=[sum(close(a,b) for b in o if b is not a) for a in o]
        if sum(n)==0: break
        k=int(rng.choice(np.where(np.array(n)>0)[0])); a=o[k]; keep={q:a[q] for q in('phase','stay','go','start','tr')}; a['phase']=rng.uniform(0,T/a['R'].get('laps',1)); times(a,rng); a['tr']=[track(a,s) for s in sides(a['R'])]; m=sum(close(a,b) for b in o if b is not a)
        if m>n[k]: a.update(keep)
    for i,a in enumerate(o):
        for b in o[i+1:]:
            if close(a,b): print('   ',a['R']['name'],b['R']['name'],close(a,b),[(round(float(tt[k])),x[k].round(1).tolist()) for x in a['tr'] for y in b['tr'] for k in np.flatnonzero(np.hypot(*(x-y).T)<(.6 if meets(a,b) else .70))[:1]])
    print('turns',turn,'too close',sum(n)//2,[(a['R']['name'],q) for a,q in zip(o,n) if q])
def crossing(o,i):
    p,a=path(o,i); s=np.arange(0,a[-1]+.1,.1); c=onway(o,i,s,0); w=lane2[np.clip(((c[:,1]-Y0)/S).astype(int),0,NY-1),np.clip(((c[:,0]-X0)/S).astype(int),0,NX-1)]; e=np.flatnonzero(np.diff(np.r_[0,w.astype(int),0])); return [(s[x],s[min(y,len(s)-1)]) for x,y in zip(e[::2],e[1::2])]
lane2=cv2.dilate((lane>0).astype(np.uint8),np.ones((5,5),np.uint8))>0
def header(o):
    ids={m:i+1 for i,m in enumerate(MEET)}; P=[]; X=[]; S=[]; R_=[]; role={}
    for a in o:
        R=a['R']; first=len(S); n=len(a['stops'])
        for i,s in enumerate(a['stops']):
            q=way_(a,i)[2]; cr=crossing(a,i); m=ids.get(s['meet'],0); r=0
            if m: r=1 if role.setdefault(m,R['name'])==R['name'] else -1
            hip=s.get('hip',s['at']); S.append('{%.2f, %.2f, %.0f, %.2f, %.2f, %d, %.1f, "%s", %d, %d, %d, %d, %d, %d}'%(*s['at'],s['yaw'],*hip,s['sit'],np.floor(a['stay'][i]*10)/10,s['act'],m,r,len(P)//3,len(q),len(X)//2,len(cr)))
            for w in q: P+= [int(round((w[0]-X0)*100)),int(round((w[1]-Y0)*100)),int(round(w[2]*100))]
            for u in cr: X+=['%.1f'%u[0],'%.1f'%u[1]]
        R_.append('{"%s", %.2f, %.1f, %.1f, %.1f, %.1f, %d, %d, %d, %d}'%(R['name'],R['v'],T/R.get('laps',1),a['start'],*R['hours'],R.get('rain',0),1 if R.get('pair') else 0,first,n))
    wrap=lambda L,k:',\n'.join('    '+', '.join(str(c) for c in L[i:i+k]) for i in range(0,len(L),k))
    assert max(P)<65536 and min(P)>=0; return dict(points=wrap(P,45),cross=wrap(X or ['0','0'],24),stops=wrap(S,2),rounds=wrap(R_,3),numbers=(len(P)//3,len(S),len(R_)))
def write(o):
    h=header(o); t=open('village.in').read()
    for k in('points','cross','stops','rounds'): t=t.replace('@'+k+'@',h[k])
    f=GAME+'core/gl_village.h'; open(f+'.new','w').write(t); import os; os.replace(f+'.new',f); print('written',len(t),h['numbers'])
if __name__=='__main__':
    import pickle; o=build(); solve(o,int(sys.argv[1])); pickle.dump(o,open('ways.pkl','wb'))
    write(o)
    for a in o: print('%-13s start %3.0f stay %s  points %d  on the road %s'%(a['R']['name'],a['start'],' '.join('%.0f'%q for q in a['stay']),sum(len(path(a,i)[0]) for i in range(len(a['legs']))),' '.join('%.0f-%.0f'%q for i in range(len(a['legs'])) for q in crossing(a,i))))
    im=base(g); out,P=crop(im,-235,-25,2560,2815,6.2); cols=[tuple(int(c) for c in cv2.cvtColor(np.uint8([[[int(k*180/len(o)),230,255]]]),cv2.COLOR_HSV2BGR)[0,0]) for k in range(len(o))]
    for k,a in enumerate(o):
        for i in range(len(a['legs'])): q=path(a,i)[0]; cv2.polylines(out,[np.array([P(*w[:2]) for w in q],np.int32)],False,cols[k],1,cv2.LINE_AA)
        for i,s in enumerate(a['stops']):
            c=P(*s['at']); r=right(s['yaw']-90); cv2.circle(out,c,4,cols[k],-1,cv2.LINE_AA); cv2.line(out,c,(int(c[0]+r[0]*10),int(c[1]-r[1]*10)),(255,255,255),1,cv2.LINE_AA)
            if i==0: cv2.putText(out,a['R']['name'],(c[0]+5,c[1]-4),0,.42,(0,0,0),3,cv2.LINE_AA); cv2.putText(out,a['R']['name'],(c[0]+5,c[1]-4),0,.42,cols[k],1,cv2.LINE_AA)
    for k,(a,b,x,y) in enumerate(places):
        if b=='person': cv2.drawMarker(out,P(x,y),(0,0,255),cv2.MARKER_TILTED_CROSS,8,2)
    cv2.imwrite('map.jpg',out,[1,88]); print(out.shape)
