# two-layer still of the shop (background plate + presenter) for the parallax photo card
import sys; sys.argv = ["shop", "0", "1"]
import subprocess, numpy as np, cv2, base
from base import *
n=60
r=subprocess.run(["ffmpeg","-v","error","-ss",f"{n/30-.7:.4f}","-copyts","-i","../src/source.mov","-vf",f"select='between(t,{n/30-.005},{n/30+.005})',scale=in_color_matrix=bt2020nc:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int+lanczos,format=gbrp16le,lut3d=../work/hlg709.cube:interp=tetrahedral,format=rgb48le","-frames:v","1","-f","rawvideo","-"],stdout=subprocess.PIPE).stdout
im=np.frombuffer(r,np.uint16).reshape(H,W,3).astype(np.float32)/65535
base.SC["s1"].update(bg=.97,blur=0)
g,al=process(im,n,"s1"); g=np.clip(g+.35*(g-cv2.GaussianBlur(g,(0,0),1.2)),0,1)
y0,y1=345,1065; g8=(g*255+.5).astype(np.uint8)[y0:y1]; a=al[y0:y1]
m=(cv2.dilate(a,np.ones((19,19)))>.04).astype(np.uint8); s=.25; q=cv2.resize(g8,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); mq=cv2.resize(m,(q.shape[1],q.shape[0]),interpolation=cv2.INTER_NEAREST); f=cv2.inpaint(q,mq,9,cv2.INPAINT_TELEA); f=cv2.GaussianBlur(cv2.resize(f,(g8.shape[1],g8.shape[0]),interpolation=cv2.INTER_CUBIC),(0,0),3)
w=cv2.GaussianBlur(m.astype(np.float32),(0,0),4)[...,None]; w=np.where(m[...,None]>0,1,w); bg=g8*(1-w)+f*w
cv2.imwrite("../reel/public/img/shop_bg.jpg",bg.astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,95]); cv2.imwrite("../reel/public/img/shop_fg.webp",np.dstack([g8,(np.clip(a*1.06-.03,0,1)*255).astype(np.uint8)]),[cv2.IMWRITE_WEBP_QUALITY,95]); print("shop",bg.shape)
