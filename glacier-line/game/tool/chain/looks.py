"""new places of the ground from above, several at once: looks.py out.jpg name ..."""
import sys; sys.dont_write_bytecode=True; T='/home/user/BlackHoleeee/glacier-line/game/tool'; sys.path.insert(0,T); A=sys.argv[1:]; sys.argv=['x']; from ground import *; import multiprocessing as mp,cv2,time
SP=dict(hill=(-140,2470,140,2690,.35),station=(-290,2360,-150,2500,.25),hotel=(-345,2750,-245,2840,.2),ruedi=(1520,1815,1610,1905,.2),demir=(520,1960,620,2060,.2),fort=(-1150,810,-1010,920,.25),chapel=(-115,4205,-45,4275,.2),farm2=(-815,4635,-725,4715,.2),boathouse=(60,4220,130,4280,.2),bees=(-645,685,-575,750,.2),main=(-120,2470,-20,2700,.25),vil=(-300,2530,90,2930,.4),gully=(-150,2450,-50,2560,.2),quay=(-300,2720,-200,2800,.2),corner=(10,2830,110,2935,.2),mouth=(80,2590,140,2650,.12),stmouth=(-225,2450,-165,2510,.12),ridge=(-835,2850,-780,2910,.12),ridgeend=(-975,2935,-905,2990,.15),pier=(-160,2360,-90,2410,.15),viewstart=(-180,2280,-20,2430,.25),viewend=(60,960,200,1100,.25),trailend=(-120,240,20,360,.2),trail=(-140,250,0,620,.5),yard=(-215,350,-80,445,.25),ravine=(-110,280,-10,350,.15),viewa=(-90,2250,125,2395,.3),shoreb=(60,4225,130,4285,.15),farmb=(-800,4640,-730,4705,.15),marsh=(-1300,840,-1000,1160,.6),forestend=(-300,600,-200,680,.25))
def one(n):
    x0,y0,x1,y1,st=SP[n]; X,Y,H,M,O=G.patch(x0,y0,int((x1-x0)/st),int((y1-y0)/st),st); im=picture(H,M,st).copy(); h=H[::-1]; lev=np.floor(h); m=(lev!=np.roll(lev,1,0))|(lev!=np.roll(lev,1,1)); im[m]=(im[m]*.72).astype(np.uint8); hole=O[::-1]; im[hole]=(200,30,200); s=760/max(im.shape[:2]); im=cv2.resize(im[:,:,::-1],None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_LINEAR)
    for a in range(int(np.ceil(x0/20)*20),int(x1),20 if x1-x0<200 else 50): px=int((a-x0)/st*s); cv2.line(im,(px,im.shape[0]-1),(px,im.shape[0]-7),(255,255,255),1); cv2.putText(im,str(a),(px-12,im.shape[0]-10),0,.38,(255,255,255),1,cv2.LINE_AA)
    for b in range(int(np.ceil(y0/20)*20),int(y1),20 if y1-y0<200 else 50): py=int((y1-b)/st*s); cv2.line(im,(0,py),(6,py),(255,255,255),1); cv2.putText(im,str(b),(8,py+4),0,.38,(255,255,255),1,cv2.LINE_AA)
    cv2.putText(im,n,(8,18),0,.6,(255,255,255),2,cv2.LINE_AA); return n,im,(float(H.min()),float(H.max()))
if __name__=='__main__':
    cv2.setNumThreads(1); t=time.time(); G=Ground(); print('load',round(time.time()-t,1)); 
    for p in G.net.plots: print('  plot %-10s (%.1f, %.1f) turn %.1f  %.1f x %.1f  z %.2f'%(p.nm,p.x,p.y,p.turn,2*p.hu,2*p.hv,p.z))
    with mp.get_context('fork').Pool(4) as q: R=q.map(one,A[1:],chunksize=1)
    h=max(r[1].shape[0] for r in R); w=max(r[1].shape[1] for r in R); c=min(len(R),2 if len(R)<5 else 3); rows=[]
    pad=lambda a:cv2.copyMakeBorder(a,0,h-a.shape[0],0,w-a.shape[1]+6,cv2.BORDER_CONSTANT,value=(30,30,30))
    for i in range(0,len(R),c): r=[pad(a[1]) for a in R[i:i+c]]; r+=[np.full_like(r[0],30)]*(c-len(r)); rows.append(np.hstack(r))
    cv2.imwrite(A[0],np.vstack(rows),[cv2.IMWRITE_JPEG_QUALITY,90]); print([(r[0],r[2]) for r in R],round(time.time()-t,1),'s')
