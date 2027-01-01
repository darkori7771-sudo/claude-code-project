import numpy as np, cv2, time
N,H,W=2067,960,540
g=np.memmap('work/gray540.raw',dtype=np.uint8,mode='r',shape=(N,H,W)); lm=np.load('work/lm.npy')
# face similarity (translation, log-scale, rotation) per frame from stable upper-face landmarks relative to a template
idx=[10,67,297,109,338,151,9,8,168,6,197,195,5,33,263,133,362,70,300,107,336,54,284]  # forehead, nose bridge, eye corners
T=lm[:, idx,:2]; ref=T.mean(0)
def sim(A,B):
    ma,mb=A.mean(0),B.mean(0); a=A-ma;b=B-mb; d=(a*a).sum()
    c=(a*b).sum()/d; s=(a[:,0]*b[:,1]-a[:,1]*b[:,0]).sum()/d
    return c,s,ma,mb
face=np.array([(lambda r:(r[3][0],r[3][1],np.hypot(r[0],r[1]),np.degrees(np.arctan2(r[1],r[0]))))(sim(ref,T[i])) for i in range(N)])
# background camera motion, frame to frame, by sparse flow outside the person
t=time.time(); bg=np.zeros((N,4)); inl=np.zeros(N)
prev=np.asarray(g[0]); 
for i in range(1,N):
    cur=np.asarray(g[i])
    if (i-1)%4==0 or len(pts)<60:
        mask=np.zeros((H,W),np.uint8); mask[:620,:]=255
        f=lm[i-1]; x0,x1=f[:,0].min()-45,f[:,0].max()+45; y0=f[:,1].min()-130
        mask[int(max(0,y0)):,int(max(0,x0)):int(min(W,x1))]=0
        pts=cv2.goodFeaturesToTrack(prev,160,0.01,9,mask=mask)
        pts=np.zeros((0,1,2),np.float32) if pts is None else pts
    nx,st,_=cv2.calcOpticalFlowPyrLK(prev,cur,pts,None,winSize=(21,21),maxLevel=3)
    bk,st2,_=cv2.calcOpticalFlowPyrLK(cur,prev,nx,None,winSize=(21,21),maxLevel=3)
    ok=(st[:,0]==1)&(st2[:,0]==1)&(np.abs(bk-pts).reshape(-1,2).max(1)<0.5)
    a,b=pts[ok].reshape(-1,2),nx[ok].reshape(-1,2)
    Mx,inm=cv2.estimateAffinePartial2D(a,b,method=cv2.RANSAC,ransacReprojThreshold=0.8)
    if Mx is not None:
        c=np.array([W/2,H/2,1]); d=Mx@c-c[:2]; bg[i]=(d[0],d[1],np.log(np.hypot(Mx[0,0],Mx[1,0])),np.degrees(np.arctan2(Mx[1,0],Mx[0,0]))); inl[i]=inm.mean()
    pts=nx[ok].reshape(-1,1,2); prev=cur
np.save('work/face.npy',face); np.save('work/bg.npy',bg)
print('time',round(time.time()-t,1),'inliers',inl[1:].mean().round(2))
from scipy.ndimage import gaussian_filter1d as gf
def jit(v,s): return v-gf(v,s,mode='nearest')
for n,v in [('face x',face[:,0]),('face y',face[:,1]),('bg x',np.cumsum(bg[:,0])),('bg y',np.cumsum(bg[:,1]))]:
    v=v*2   # to 1080-wide pixels
    print(n,'range',(v.max()-v.min()).round(1),'jitter RMS  s=6fr',jit(v,6).std().round(2),' s=15fr',jit(v,15).std().round(2),' s=30fr',jit(v,30).std().round(2),' s=60fr',jit(v,60).std().round(2))
print('rot bg jitter deg',jit(np.cumsum(bg[:,3]),30).std().round(3),'face rot',jit(face[:,3],30).std().round(3),'face scale range',face[:,2].min().round(3),face[:,2].max().round(3))
