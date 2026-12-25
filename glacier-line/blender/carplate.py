"""the parked white car of the street with its own seats only: the region plate_car.exr goes into plate.exr (once)"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from patchmo import *
D=MO('V1'); q=(.6865,.6927,.8125,.7654); os.makedirs(D+'before',exist_ok=True)
if os.path.exists(D+'before/plate_nocar.exr'): print('was done before'); sys.exit()
O=load(D+'plate.exr'); N=load(D+'plate_car.exr',(q[0],1-q[3],q[2],1-q[1])); print('piece at',N[2:],'in',O[2:]); os.link(D+'plate.exr',D+'before/plate_nocar.exr'); print('patched' if lay(O,N) else 'not touched'); save(O[0],D+'plate.exr')
