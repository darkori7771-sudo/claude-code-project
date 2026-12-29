"""Chosen frame of the talking head: linear light, temporal denoise from its neighbours, 8-bit SDR copy for matting"""
import numpy as np, cv2, subprocess
S='/work/avia'; W,H=1080,1920; REF=219; A,B=214,225
def rd(vf,fmt,n):
    p=subprocess.run(['ffmpeg','-v','error','-ss',f'{A/30-.0005:.4f}','-i',S+'/in/src/source.mov','-frames:v',str(B-A),'-vf',vf,'-f','rawvideo','-pix_fmt',fmt,'-'],capture_output=True); return p.stdout
L=np.frombuffer(rd('zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,format=gbrpf32le','gbrpf32le',0),np.float32).reshape(-1,3,H,W); L=np.stack([L[:,2],L[:,0],L[:,1]],-1); print(L.shape)
tm=lambda x: np.clip(1.055*np.power(np.clip(x*.62/(1+x*.30),1e-7,None),1/2.4)-.055,0,1)      # simple display curve for flow and matting
G=[(tm(q)*255).astype(np.uint8) for q in L]; r=REF-A; g0=cv2.cvtColor(G[r],cv2.COLOR_RGB2GRAY); dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); yy,xx=np.mgrid[:H,:W].astype(np.float32)
acc=L[r].copy(); wt=np.ones((H,W,1),np.float32); ref=cv2.GaussianBlur(G[r].astype(np.float32),(0,0),1.6)
for k in range(len(L)):
    if k==r: continue
    f=dis.calc(g0,cv2.cvtColor(G[k],cv2.COLOR_RGB2GRAY),None); mx,my=xx+f[...,0],yy+f[...,1]; q=cv2.remap(L[k],mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); d=cv2.GaussianBlur((tm(q)*255).astype(np.float32),(0,0),1.6)-ref; e=np.sqrt((d**2).mean(-1)); w=np.exp(-(cv2.GaussianBlur(e,(0,0),2.)/3.2)**2)[...,None]*.8; acc+=q*w; wt+=w
X=acc/wt; np.save(S+'/cover2/lin.npy',X.astype(np.float32)); np.save(S+'/cover2/lin1.npy',L[r]); print('mean number of merged frames',float(wt.mean()).__round__(2),'noise before/after',[round(float((tm(q)[1500:1700,420:560]-cv2.GaussianBlur(tm(q),(0,0),2)[1500:1700,420:560]).std()*255),2) for q in (L[r],X)])
cv2.imwrite(S+'/cover2/sdr.png',(tm(X)*255+.5).astype(np.uint8)[...,::-1])
