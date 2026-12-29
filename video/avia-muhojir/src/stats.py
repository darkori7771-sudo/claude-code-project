import numpy as np, cv2, subprocess
from concurrent.futures import ProcessPoolExecutor
S='/work/avia'; PL=S+'/work/plate/'; w,h=270,480
F=np.load(PL+'landmarks.npz')['face'][:,:,:2]/4
def job(ab):
    a,b=ab; ss=['-ss',f'{a/30-0.0005:.4f}'] if a else []
    p=subprocess.Popen(['ffmpeg','-v','error','-threads','1',*ss,'-i',S+'/in/src/source.mov','-frames:v',str(b-a),'-vf',f'scale={w}:{h}:flags=area,zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,format=gbrpf32le','-f','rawvideo','-pix_fmt','gbrpf32le','-'],stdout=subprocess.PIPE)
    out=[]
    for i in range(a,b):
        q=np.frombuffer(p.stdout.read(w*h*12),np.float32).reshape(3,h,w); x=np.stack([q[2],q[0],q[1]],-1); al=cv2.resize(cv2.imread(PL+f'alpha/{i:04d}.png',0),(w,h),interpolation=cv2.INTER_AREA)
        m=np.zeros((h,w),np.uint8); lm=F[i]
        for ids in ([67,109,10,338,297,299,9,69],[205,50,118,101,36,203],[425,280,347,330,266,423]): cv2.fillPoly(m,[np.round(lm[ids]).astype(np.int32)],1)
        sk=np.median(x[m>0],0); Y=x@np.array([.2126,.7152,.0722]); bg=(al<3)&(Y>.15)&(Y<1.6); bg[int(h*.6):]=0; bm=np.median(x[bg],0) if bg.sum()>300 else np.full(3,np.nan); out.append(np.r_[sk,bm])
    return out
ch=[(i,min(i+280,1115)) for i in range(0,1115,280)]
with ProcessPoolExecutor(4) as ex: R=np.array(sum(ex.map(job,ch),[]))
np.save(PL+'stats.npy',R); sk,bg=R[:,:3],R[:,3:]
print('skin r/g',np.percentile(sk[:,0]/sk[:,1],[2,50,98]).round(2),'b/g',np.percentile(sk[:,2]/sk[:,1],[2,50,98]).round(2),'Y',np.percentile(sk@[.2126,.7152,.0722],[2,50,98]).round(2))
print('bg r/g',np.nanpercentile(bg[:,0]/bg[:,1],[2,50,98]).round(2),'b/g',np.nanpercentile(bg[:,2]/bg[:,1],[2,50,98]).round(2),'Y',np.nanpercentile(bg@[.2126,.7152,.0722],[2,50,98]).round(2),'nan',np.isnan(bg[:,0]).sum())
