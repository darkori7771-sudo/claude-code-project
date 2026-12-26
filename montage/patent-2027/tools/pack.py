# crop the 3D sequences to their common bounding box, store as webp + metadata
import cv2, glob, os, json, numpy as np, sys
src="../assets/r/"; dst="../reel/public/r/"; meta={}
for d in sorted(os.listdir(src)):
    fs=sorted(glob.glob(src+d+"/*.png")); 
    if not fs: continue
    ims=[cv2.imread(f,cv2.IMREAD_UNCHANGED) for f in fs]; U=None
    def bb(im):
        a=im[...,3]>8; y=np.flatnonzero(a.any(1)); x=np.flatnonzero(a.any(0)); return (x[0],y[0],x[-1]+1,y[-1]+1)
    B=[bb(i) for i in ims]; x0=max(min(b[0] for b in B)-4,0); y0=max(min(b[1] for b in B)-4,0); x1=min(max(b[2] for b in B)+4,ims[0].shape[1]); y1=min(max(b[3] for b in B)+4,ims[0].shape[0]); w,h=x1-x0,y1-y0
    os.makedirs(dst+d,exist_ok=True)
    for i,im in enumerate(ims): cv2.imwrite(f"{dst}{d}/{i}.webp",im[y0:y1,x0:x1],[cv2.IMWRITE_WEBP_QUALITY,95])
    l=B[-1]; meta[d]=dict(n=len(ims),w=int(w),h=int(h),box=[round((l[0]-x0)/w,4),round((l[1]-y0)/h,4),round((l[2]-x0)/w,4),round((l[3]-y0)/h,4)])
json.dump(meta,open("../reel/src/meta.json","w"),indent=0); print({k:v["n"] for k,v in meta.items()})
