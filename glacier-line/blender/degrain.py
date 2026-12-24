"""The pictures of a scene get a fine grain from a known seed when they are developed (dark.py). Before a film is made of them it is taken out again exactly: grain costs an encoder a fifth of its data and is smeared anyway. The page draws it fresh on top."""
import numpy as np,cv2
def grain(f,h,w,g=.006): return cv2.GaussianBlur(np.random.default_rng(int(f)).normal(0,1,(h,w)).astype(np.float32),(0,0),.65)*g
def clean(im,f,g=.006,k=.68):                                                                   # k: what whole numbers and the picture file have left of it, measured with share()
    a=im.astype(np.float32); q=a.mean(-1)/255.; return a-(grain(f,*q.shape,g)*k*(.35+2.6*q*(1-q))*255.)[...,None]
def share(im,f,g=.006):
    """how much of the grain of picture f is really in this picture: 1 all of it, 0 none"""
    a=im.astype(np.float32).mean(-1); q=a/255.; n=grain(f,*q.shape,g)*(.35+2.6*q*(1-q))*255.; hp=lambda x:x-cv2.GaussianBlur(x,(0,0),1.); d=hp(a); m=cv2.GaussianBlur(d*d,(0,0),6.)<2.6; e=hp(n); return float((d*e)[m].sum()/max((e*e)[m].sum(),1e-6)) if m.mean()>.01 else float('nan')
