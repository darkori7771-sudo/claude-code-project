import numpy as np, cv2, shutil, os
S='/work/avia/work/plate/'; LM=np.load(S+'lm_stab.npy'); J=[cv2.IMWRITE_JPEG_QUALITY,98,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]
os.makedirs(S+'orig_kf',exist_ok=True)
def ycc(d,f): return cv2.cvtColor(cv2.imread(S+f'{d}/{f:04d}.jpg').astype(np.float32)/255,cv2.COLOR_BGR2YCrCb)
for f in (120,240,480,600,840,960,1080):
    for d in('fg','bg'):
        src=S+f'{d}/{f:04d}.jpg'; b=S+f'orig_kf/{d}_{f:04d}.jpg'
        if not os.path.exists(b): shutil.copy(src,b)
        c=cv2.cvtColor(cv2.imread(b).astype(np.float32)/255,cv2.COLOR_BGR2YCrCb); acc=0
        for g in(f-1,f+1):
            q=ycc(d,g); 
            if d=='fg': # carry the neighbour colour along with the head movement
                M,_=cv2.estimateAffinePartial2D(LM[g].astype(np.float32),LM[f].astype(np.float32)); q=cv2.warpAffine(q,M,(1080,1920),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            acc=acc+q/2
        # low-frequency luma of the defective frame also follows the neighbours; fine luma detail stays its own
        Y=c[...,0]; dl=cv2.GaussianBlur(acc[...,0]-Y,(0,0),26); out=np.dstack([Y+dl*.8,cv2.GaussianBlur(acc[...,1:],(0,0),1.2)]); cv2.imwrite(src,(cv2.cvtColor(out.astype(np.float32),cv2.COLOR_YCrCb2BGR).clip(0,1)*255+.5).astype(np.uint8),J)
print('fixed')
