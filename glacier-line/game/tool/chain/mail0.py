# a first simple inside of the mail carriage, until its builder makes the real one
import sys; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool'); from st_lib import *
S=Solid(); X,Y,Z0,Z1=1.20,6.35,1.05,3.25; o=1.30
S.box((-o,-6.5,Z0-.12),(o,6.5,Z0),'wood'); S.box((-o,-6.5,Z1),(o,6.5,Z1+.12),'metal'); S.box((-o,-6.5,Z0),(-X,6.5,Z1),'wood'); S.box((-o,Y,Z0),(o,6.5,Z1),'wood'); S.box((-o,-6.5,Z0),(o,-Y,Z1),'wood')
S.box((X,-6.5,Z0),(o,-.05,Z1),'wood'); S.box((X,1.45,Z0),(o,6.5,Z1),'wood'); S.box((X,-.05,Z0+2.0),(o,1.45,Z1),'wood'); S.box((1.25,.25,.50),(1.55,1.15,.56),'wood')
os.makedirs(SO,exist_ok=True); np.savez(SO+'story__mail_1974.npz',**S.arrays())
