# add single new sequences to the packed sprites without touching the others: pack_v2.py name [name ...]
import cv2, glob, os, json, sys
src="../assets/r/"; dst="../reel/public/r/"; M="../reel/src/meta.json"; meta=json.load(open(M))
def bb(im): a=im[...,3]>8; y=a.any(1).nonzero()[0]; x=a.any(0).nonzero()[0]; return int(x[0]),int(y[0]),int(x[-1])+1,int(y[-1])+1
for d in sys.argv[1:]:
    ims=[cv2.imread(f,cv2.IMREAD_UNCHANGED) for f in sorted(glob.glob(src+d+"/*.png"))]; H,W=ims[-1].shape[:2]; ims=[i if i.shape[:2]==(H,W) else cv2.resize(i,(W,H),interpolation=cv2.INTER_AREA) for i in ims]; B=[bb(i) for i in ims]; x0=max(min(b[0] for b in B)-4,0); y0=max(min(b[1] for b in B)-4,0); x1=min(max(b[2] for b in B)+4,W); y1=min(max(b[3] for b in B)+4,H); w,h=x1-x0,y1-y0; os.makedirs(dst+d,exist_ok=True)
    for i,im in enumerate(ims): cv2.imwrite(f"{dst}{d}/{i}.webp",im[y0:y1,x0:x1],[cv2.IMWRITE_WEBP_QUALITY,95])
    l=B[-1]; meta[d]=dict(n=len(ims),w=w,h=h,box=[round((l[0]-x0)/w,4),round((l[1]-y0)/h,4),round((l[2]-x0)/w,4),round((l[3]-y0)/h,4)]); print(d,meta[d])
json.dump(meta,open(M,"w"),indent=0)
