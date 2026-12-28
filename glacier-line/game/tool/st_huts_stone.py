"""the stones of the lonely houses, one by one: plinths, steps, terrace walls (the way of laying them is that of st_houses_stone.py)
venv/bin/python st_huts_stone.py [names]   -> geo/st_huts_stone_<name>.npz"""
import sys,os; sys.dont_write_bytecode=True; H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,H); from st_houses_stone import *; from st_huts_base import *
GEO=B_+'geo/st_huts_stone_'
def ring(x0,x1,y0,y1): return along([(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)])
def fort(s):
    e=.05; f=ring(FX0-e,FX1+e,FY0-e,FY1+e); L=f.L; d=L[1]+(FDY-FY0+e); courses(s,f,0,L[-1],(-.42,-.12,.145),corners=list(L[1:4]),gaps=[(d-.66,d+.66)],lo=.30,hi=.70,boss=.05)
    box(s,FX1-.04,FX1+.62,FDY-.66,FDY+.66,-.20,.085,r=.03,boss=.014,cell=.06); box(s,FX1-.05,FX1+.10,FDY-.62,FDY+.62,.0,FF-.012,r=.012,boss=.005,cell=.06)
def chapel(s):
    rows=(-1.55,-1.20,-.86,-.52,-.20,.13); e=.06; x0,x1,y0,y1=CX0,CX1,CY0,CY1; f=along([(CH0-e,y1),(x0-e,y1),(x0-e,y0-e),(x1+e,y0-e),(x1+e,y1)]) if 0 else ring(x0-e,x1+e,y0-e,y1+.02); L=f.L; d=L[1]+CDY-y0+e; courses(s,f,0,L[2],rows,corners=list(L[1:2]),gaps=[],lo=.32,hi=.74,boss=.05); courses(s,f,L[3],L[4],rows,lo=.32,hi=.74,boss=.05)
    f=ring(CH0-e,CH1+e,y1,CH2+e); L=f.L; courses(s,f,L[1]+.03,L[-1]-.02,rows,corners=list(L[2:4]),lo=.32,hi=.74,boss=.05)
    box(s,x1-.02,x1+.62,CDY-.72,CDY+.72,-.25,.085,r=.03,boss=.012,cell=.06); box(s,CH1-.02,CH1+.55,CHD-.62,CHD+.62,-.25,.095,r=.03,boss=.012,cell=.06)
    a,b=CX1-.30,6.35; yo=CWY; f=along([(a,yo-.24),(b,yo-.24)]); courses(s,f,0,b-a,(-1.15,-.88,-.62,-.36,-.12,.12,.37),lo=.26,hi=.62,boss=.07,wob=.02); f=along([(b,yo+.20),(a,yo+.20)]); courses(s,f,0,b-a,(-.14,.12,.37),lo=.26,hi=.62,boss=.06,wob=.02); f=along([(b+.0,yo-.24),(b+.0,yo+.20)]); courses(s,f,0,.44,(-1.15,-.88,-.62,-.36,-.12,.12,.37),lo=.2,hi=.5,boss=.05)
    slabs(s,a-.02,b+.05,.55,1.05,yo-.30,yo+.26,.365,.445,r=.022,boss=.012,cell=.06,gap=.006,jit=.006)
def farm(s):
    rows=(-.45,-.10,.22,.53,.82,1.10,1.38,1.64,1.86,AB-.02); f=ring(AX0,AX1,AY0,AY1); L=f.L; d=ADX-AX0; k=-(AX0)+ABX; w=lambda q:q-AX0; courses(s,f,0,L[1]+5.2,rows,corners=[L[1]],gaps=[(d-.56,d+.56)],lo=.30,hi=.80,boss=.07,wob=.02); courses(s,f,L[3]+2.3,L[4],rows,lo=.30,hi=.80,boss=.07,wob=.02); 
    box(s,ADX-.72,ADX+.72,AY0-.03,AY0+.38,AB-.23,AB-.01,r=.03,boss=.02,cell=.07); box(s,ADX-.75,ADX+.75,AY0-.62,AY0+.05,-.2,.13,r=.03,boss=.015,cell=.07)
    rows=(-.45,-.10,.24,.60,SB); f=ring(SX0,SX1,SY0,SY1); L=f.L; a,b=STX-SX0,SGX-SX0; courses(s,f,0,L[1]+4.6,rows,corners=[L[1]],gaps=[(a-.55,a+.55),(b-1.45,b+1.45)],lo=.30,hi=.85,boss=.07,wob=.02); courses(s,f,L[3]+2.4,L[4],rows,lo=.30,hi=.85,boss=.07,wob=.02); box(s,STX-.62,STX+.62,SY0-.45,SY0+.10,-.2,.07,r=.03,boss=.015,cell=.07)
def look(s):
    x0,x1,y0,y1=LP; ym=(y0+y1)/2; slabs(s,x0,x1,.42,.80,y0,ym,-.75,-.03,r=.035,boss=.022,cell=.07,gap=.012,jit=.010); slabs(s,x0,x1,.46,.86,ym,y1,-.70,-.02,r=.035,boss=.022,cell=.07,gap=.012,jit=.010)
JOBS=dict(look=(look,97),farm=(farm,1788),fort=(fort,431),chapel=(chapel,1711))
if __name__=='__main__':
    for n,(fn,sd) in JOBS.items():
        if len(sys.argv)>1 and n not in sys.argv[1:]: continue
        s=St(sd); fn(s); d=s.arrays(.0012); np.savez(GEO+n+'.npz',**d); print('%-8s stones %4d triangles %7d of %7d'%(n,len(s.V),len(d['f']),sum(len(q) for q in s.F)),d['v'].min(0).round(2),d['v'].max(0).round(2),flush=True)
