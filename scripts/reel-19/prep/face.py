import numpy as np, mediapipe as mp, time
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
N=2067; W,H=540,960
g=np.memmap('work/gray540.raw',dtype=np.uint8,mode='r',shape=(N,H,W))
opt=vision.FaceLandmarkerOptions(base_options=mpp.BaseOptions(model_asset_path='models/face_landmarker.task'),running_mode=vision.RunningMode.VIDEO,num_faces=1,output_face_blendshapes=True)
lm=vision.FaceLandmarker.create_from_options(opt)
L=np.full((N,478,3),np.nan,np.float32); J=np.full((N,3),np.nan,np.float32); t=time.time()
for i in range(N):
    f=np.repeat(np.asarray(g[i])[...,None],3,2)
    r=lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=f.copy()),int(round(i*1000/60)))
    if r.face_landmarks:
        L[i]=[(p.x*W,p.y*H,p.z*W) for p in r.face_landmarks[0]]
        b={c.category_name:c.score for c in r.face_blendshapes[0]}
        J[i]=(b.get('jawOpen',0),b.get('mouthClose',0),b.get('eyeBlinkLeft',0))
np.save('work/lm.npy',L); np.save('work/jaw.npy',J)
print('missing',int(np.isnan(L[:,0,0]).sum()),'time',round(time.time()-t,1))
x0=np.nanmin(L[...,0],1);x1=np.nanmax(L[...,0],1);y0=np.nanmin(L[...,1],1);y1=np.nanmax(L[...,1],1)
print('face box range x',x0.min(),x1.max(),'y',y0.min(),y1.max()); 
for s in range(0,N,120): print(round(s/60,1), 'x',int(x0[s]),int(x1[s]),'y',int(y0[s]),int(y1[s]),'jaw',J[s].round(2))
