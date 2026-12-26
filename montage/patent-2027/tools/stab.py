# global (background) motion per scene from half-res proxies; the presenter is masked out
import cv2, numpy as np, sys, json, os
cv2.setNumThreads(1)
a,b,nm=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
face=np.load("../work/face_raw.npy")
def load(n): return cv2.imread(f"../work/proxy/{n:05d}.jpg",0)
def mask(n):
    m=np.full((960,540),255,np.uint8); p=f"../work/matte/{n:05d}.png"
    if os.path.exists(p):
        q=cv2.resize(cv2.imread(p,0),(540,960),interpolation=cv2.INTER_AREA); m[cv2.dilate(q,np.ones((25,25)))>20]=0
    else:
        x,y,w,h=face[n]/2; m[int(max(y-60,0)):,int(max(x-w*1.3,0)):int(x+w*2.3)]=0
    return m
prev=load(a); T=[np.eye(3)]
for n in range(a+1,b):
    cur=load(n); p0=cv2.goodFeaturesToTrack(prev,500,.01,9,mask=mask(n-1)); M=np.eye(3)
    if p0 is not None and len(p0)>20:
        p1,st,_=cv2.calcOpticalFlowPyrLK(prev,cur,p0,None,winSize=(21,21),maxLevel=3); pb,s2,_=cv2.calcOpticalFlowPyrLK(cur,prev,p1,None,winSize=(21,21),maxLevel=3)
        ok=(st[:,0]==1)&(s2[:,0]==1)&(np.abs(p0-pb).reshape(-1,2).max(1)<.7)
        if ok.sum()>15:
            m,_=cv2.estimateAffinePartial2D(p0[ok],p1[ok],method=cv2.RANSAC,ransacReprojThreshold=1.2,maxIters=3000,confidence=.995)
            if m is not None: M=np.vstack([m,[0,0,1]])
    T.append(M@T[-1]); prev=cur
T=np.array(T); s=np.hypot(T[:,0,0],T[:,1,0]); r=np.degrees(np.arctan2(T[:,1,0],T[:,0,0])); c=np.array([270,480,1.]); P=(T@c)[:,:2]-c[:2]
np.savez(f"../work/stab_{nm}.npz",s=s,r=r,p=P*2,a=a)
d=np.diff(P*2,axis=0); print(nm,"scale %.3f..%.3f rot %.2f..%.2f dx %.0f..%.0f dy %.0f..%.0f  jitter px/frame %.2f"%(s.min(),s.max(),r.min(),r.max(),P[:,0].min()*2,P[:,0].max()*2,P[:,1].min()*2,P[:,1].max()*2,np.abs(d-np.array([np.convolve(d[:,i],np.ones(15)/15,"same") for i in (0,1)]).T).mean()))
