import sys,pickle,numpy as np,cv2
D=pickle.load(open(sys.argv[1],'rb')); T,P,PIC=D['T'],D['P'],D['PIC']; print(D.keys(), list(PIC)[:20])
s=T['skin']; v,uv=s['v'],s['uv']; e=(P['eye_l']+P['eye_r'])/2; q=v-e; im=None
for k in PIC:
    if 'skin' in str(k): print(k,type(PIC[k]), getattr(PIC[k],'shape',None))
im=PIC[('skin','colour')] if ('skin','colour') in PIC else PIC['skin']['colour'] if 'skin' in PIC else None
if im is None: sys.exit()
S=im.shape[0]; at=lambda m: im[np.clip(((1-uv[m,1])*S).astype(int),0,S-1),np.clip((uv[m,0]*S).astype(int),0,S-1)][:,:3]
print('eye',e,'v range',v.min(0),v.max(0))
for name,m in dict(forehead=(abs(q[:,0])<.03)&(q[:,2]>.034)&(q[:,2]<.056)&(q[:,1]>-.02),hairline=(abs(q[:,0])<.03)&(q[:,2]>.07)&(q[:,1]>-.05),top=(abs(q[:,0])<.03)&(q[:,2]>.09),crown=(abs(q[:,0])<.03)&(q[:,1]<-.12)&(q[:,2]>.05),side=(abs(q[:,0])>.05)&(q[:,2]>.03)&(q[:,2]<.07),nape=(q[:,1]<-.14)&(q[:,2]<.0)&(q[:,2]>-.05)).items():
    if m.sum(): c=at(m); print('%-9s %5d points, median %s, 10%% %s, 90%% %s'%(name,m.sum(),np.median(c,0).astype(int),np.quantile(c,.1,axis=0).astype(int),np.quantile(c,.9,axis=0).astype(int)))
