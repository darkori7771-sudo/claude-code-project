"""no graphics may touch the face: compare the finished frame with the clean plate inside the face polygon"""
import sys; sys.path.insert(0,'/work/avia/tools')
import os, numpy as np, cv2, tl as T, comp as K
LM=np.load(T.S+'/work/plate/lm_stab.npy'); OV=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
R=[]; D=T.S+'/work/out/frames/'
rng=[(12,244),(431,640),(818,1100)]
for a,b in rng:
    for i in range(a,b,int(sys.argv[1]) if len(sys.argv)>1 else 6):
        if not os.path.exists(D+f'{i:05d}.png'): continue
        im=cv2.imread(D+f'{i:05d}.png')
        t=i/30; p=K.Plate(t); ref=p.bg.astype(np.float32); al=p.al.astype(np.float32)[...,None]/255; ref=(ref*(1-al)+p.fg*al)[:,:,::-1]; q=LM[p.f][OV]; q=np.stack([p.M[0,0]*q[:,0]+p.M[0,2],p.M[1,1]*q[:,1]+p.M[1,2]],1); m=np.zeros((1920,1080),np.uint8); cv2.fillPoly(m,[np.round(q).astype(np.int32)],1); m=cv2.erode(m,np.ones((9,9)))
        d=np.abs(cv2.GaussianBlur(im.astype(np.float32),(0,0),2)-cv2.GaussianBlur(ref,(0,0),2)).max(-1); R.append((i,100*float(((d>22)&(m>0)).sum())/m.sum()))
bad=[(i,round(v,2)) for i,v in R if v>.6]; print('checked',len(R),'max % of face changed',round(max(v for _,v in R),2),'frames over 0.6%:',bad)
