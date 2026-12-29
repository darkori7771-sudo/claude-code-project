"""Real-ESRGAN general-x4v3 (compact) on 9:16 crops of the stock clips -> 1080x1920 PNG/JPG sequences"""
import torch, torch.nn as nn, cv2, numpy as np, sys, os, time
S='/work/avia'; torch.set_num_threads(int(os.environ.get('NT','4')))
class Net(nn.Module):
    def __init__(s,f=64,n=32,up=4):
        super().__init__(); s.body=nn.ModuleList([nn.Conv2d(3,f,3,1,1),nn.PReLU(f)]+sum([[nn.Conv2d(f,f,3,1,1),nn.PReLU(f)] for _ in range(n)],[])+[nn.Conv2d(f,3*up*up,3,1,1)]); s.up=nn.PixelShuffle(up); s.u=up
    def forward(s,x):
        o=x
        for l in s.body: o=l(o)
        return s.up(o)+nn.functional.interpolate(x,scale_factor=s.u,mode='nearest')
a=torch.load(S+'/models/realesr-general-x4v3.pth',map_location='cpu')['params']; b=torch.load(S+'/models/realesr-general-wdn-x4v3.pth',map_location='cpu')['params']; w=float(os.environ.get('DN','0.5')); net=Net(); net.load_state_dict({k:a[k]*w+b[k]*(1-w) for k in a}); net.eval()
# name src t0 n_frames speed cx(0..1 crop centre) zoom
name,src,t0,n,speed,cx,zoom=sys.argv[1],sys.argv[2],float(sys.argv[3]),int(sys.argv[4]),float(sys.argv[5]),float(sys.argv[6]),float(sys.argv[7]); mix=float(sys.argv[8]) if len(sys.argv)>8 else .75
out=S+f'/work/broll/{name}/'; os.makedirs(out,exist_ok=True); c=cv2.VideoCapture(src); fps=c.get(5); t=time.time()
for i in range(n):
    fn=out+f'{i:03d}.jpg'
    if os.path.exists(fn): continue
    c.set(1,int(round((t0+i*speed/30)*fps))); ok,f=c.read()
    if not ok: print('end of clip',i); break
    H,W=f.shape[:2]; h=int(H/zoom); wd=int(round(h*9/16)); x0=int(np.clip(cx*W-wd/2,0,W-wd)); y0=(H-h)//2; q=f[y0:y0+h,x0:x0+wd]
    if q.shape[0]>1100: q=cv2.resize(q,(608,1080),interpolation=cv2.INTER_AREA)
    with torch.inference_mode(): o=net(torch.from_numpy(q[:,:,::-1].copy()).permute(2,0,1)[None].float()/255)[0].permute(1,2,0).clamp(0,1).numpy()[:,:,::-1]
    o=cv2.resize(o,(1080,1920),interpolation=cv2.INTER_AREA); u=cv2.resize(q,(1080,1920),interpolation=cv2.INTER_CUBIC).astype(np.float32)/255; o=o*mix+u*(1-mix); cv2.imwrite(fn,(np.clip(o,0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,96])
    if i==0: print('first',round(time.time()-t,1),flush=True)
print('SR DONE',name,round(time.time()-t,1))
