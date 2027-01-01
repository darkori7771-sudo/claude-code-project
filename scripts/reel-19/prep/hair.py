import numpy as np, mediapipe as mp, subprocess, cv2, sys
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
p=int(sys.argv[1]); w,h=540,960; step=4
seg=vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=mpp.BaseOptions(model_asset_path='models/selfie_multiclass.tflite'),running_mode=vision.RunningMode.IMAGE,output_category_mask=True))
q=subprocess.Popen(['ffmpeg','-v','error','-threads','1','-i',f'work/mezz_{p}.mkv','-vf',f"select='not(mod(n,{step}))',scale={w}:{h}:flags=area,format=rgb24",'-fps_mode','passthrough','-f','rawvideo','-'],stdout=subprocess.PIPE)
R=[];n=0
while True:
    b=q.stdout.read(w*h*3)
    if len(b)<w*h*3: break
    a=np.frombuffer(b,np.uint8).reshape(h,w,3).copy(); m=seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB,data=a)).category_mask.numpy_view(); m=np.asarray(m).reshape(h,w)
    head=((m==1)|(m==3)).astype(np.uint8); head[720:]=0; c,l,s,_=cv2.connectedComponentsWithStats(head); k=1+np.argmax(s[1:,4]); H=(l==k); xs=np.where(H.sum(0)>3)[0]; ys=np.where(H.sum(1)>3)[0]
    up=H[220:300]; ux=np.where(up.sum(0)>3)[0]
    R.append((517*p+n*step,xs[0]*2,xs[-1]*2,ys[0]*2,ux[-1]*2)); n+=1
np.save(f'work/hair_{p}.npy',np.array(R,float))
