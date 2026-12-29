# pass over the clip: neutral SDR preview -> face/hand landmarks + RVM matte
import subprocess, numpy as np, sys, json, time, cv2, os
import mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision
S='/work/avia'
SRC=S+'/in/src/source.mov'; W,H=1080,1920
vf="zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=pc,format=rgb24"
p=subprocess.Popen(['ffmpeg','-v','error','-i',SRC,'-vf',vf,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
face=vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpp.BaseOptions(model_asset_path=S+'/models/face_landmarker.task'),running_mode=vision.RunningMode.VIDEO,num_faces=1))
hand=vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(base_options=mpp.BaseOptions(model_asset_path=S+'/models/hand_landmarker.task'),running_mode=vision.RunningMode.VIDEO,num_hands=1,min_hand_detection_confidence=0.35,min_tracking_confidence=0.35))
F=[];HD=[];gray=[]
t0=time.time();i=0
os.makedirs('sdr',exist_ok=True)
while True:
    b=p.stdout.read(W*H*3)
    if len(b)<W*H*3: break
    im=np.frombuffer(b,np.uint8).reshape(H,W,3)
    cv2.imwrite(f'sdr/{i:04d}.jpg',im[:,:,::-1],[cv2.IMWRITE_JPEG_QUALITY,97])
    mi=mp.Image(image_format=mp.ImageFormat.SRGB,data=im.copy())
    r=face.detect_for_video(mi,int(i*1000/30))
    F.append(np.array([[q.x*W,q.y*H,q.z*W] for q in r.face_landmarks[0]],np.float32) if r.face_landmarks else np.full((478,3),np.nan,np.float32))
    r=hand.detect_for_video(mi,int(i*1000/30))
    HD.append(np.array([[q.x*W,q.y*H] for q in r.hand_landmarks[0]],np.float32) if r.hand_landmarks else np.full((21,2),np.nan,np.float32))
    i+=1
    if i%200==0: print(i,round(time.time()-t0,1),flush=True)
np.savez('landmarks.npz',face=np.stack(F),hand=np.stack(HD)); print('frames',i,'face miss',int(np.isnan(np.stack(F)[:,0,0]).sum()),'hand frames',np.where(~np.isnan(np.stack(HD)[:,0,0]))[0].tolist())
