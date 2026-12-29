import sys,os,time; sys.path.insert(0,'/work/avia/tools')
import numpy as np, cv2; from mapscene import *
k,n=int(sys.argv[1]),int(sys.argv[2]); out=O+'frames/'; os.makedirs(out,exist_ok=True); E=Earth(); W,H=1080,1920; r=np.random.default_rng(k); t0=time.time()
F=list(range(int(round(T0*FPS)),int(round(T1*FPS))+1))
for i in F[k::n]:
    fn=out+f'{i:04d}.jpg'
    if os.path.exists(fn): continue
    t=i/FPS; sp=5 if 11.05<t<12.35 else (3 if t<9.6 else 2); acc=0
    for j in range(sp):
        tt=t+(j-(sp-1)/2)/sp*.5/FPS; im,_=E.render(cam_at(tt),W,H,SUN,params(t)); acc=acc+im/sp
    im=tone(acc)+r.normal(0,.5/255,(H,W,1)); cv2.imwrite(fn+'.tmp.jpg',(np.clip(im,0,1)[:,:,::-1]*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,97]); os.rename(fn+'.tmp.jpg',fn)
print('done',k,round(time.time()-t0))
