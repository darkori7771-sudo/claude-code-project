import numpy as np, subprocess, cv2, sys
k=int(sys.argv[1]); w,h=270,480; lm=np.load('work/lm.npy')/2; o=517*k; N=517 if k<3 else 516
p=subprocess.Popen(['ffmpeg','-v','error','-threads','1','-i',f'work/mezz_{k}.mkv','-vf',f'scale={w}:{h}:flags=area,format=rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE)
cheek=[50,101,118,117,123,187,205,36]; cheek2=[280,330,347,346,352,411,425,266]; fore=[67,109,10,338,297,334,296,336,9,107,66,105]
R=np.zeros((N,9)); 
for i in range(N):
    b=p.stdout.read(w*h*3)
    if len(b)<w*h*3: print('short',k,i); break
    a=np.frombuffer(b,np.uint8).reshape(h,w,3); m=np.zeros((h,w),np.uint8)
    for s in (cheek,cheek2,fore): cv2.fillConvexPoly(m,cv2.convexHull(np.round(lm[o+i,s,:2]).astype(np.int32)),1)
    R[i]=np.r_[a[m>0].mean(0),a[:70].reshape(-1,3).mean(0),a[430:].reshape(-1,3).mean(0)]
np.save(f'work/expo_{k}.npy',R)
