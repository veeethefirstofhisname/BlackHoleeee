# textures and mesh of the real landscape around a chosen origin
import numpy as np,cv2
from lib import *
E0,N0,LAKE=405000,5192000,565.5     # raster corner
z10=None
def load():
    global z10,alb,lake,forest,snow
    z10=np.load(G+'z10.npy'); alb=np.load(G+'alb.npy',mmap_mode='r'); lake=np.load(G+'lake.npy'); forest=np.load(G+'forest.npy'); snow=np.load(G+'snow.npy')
