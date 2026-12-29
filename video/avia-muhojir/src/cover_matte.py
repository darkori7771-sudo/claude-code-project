"""Hair-accurate matte: RVM matte -> trimap -> ViTMatte ; clean foreground colour with multi-level estimation"""
import numpy as np, cv2, torch, time, sys
S='/work/avia'; W,H=1080,1920; t=time.time(); torch.set_num_threads(4)
from transformers import VitMatteForImageMatting
im=cv2.imread(S+'/cover/sdr.png')[...,::-1]; a0=cv2.imread(S+'/work/plate/alpha/1112.png',0).astype(np.float32)/255; lm=np.load(S+'/work/plate/landmarks.npz')['face'][1112][:,:2]
yy,xx=np.mgrid[:H,:W].astype(np.float32); el=lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
solid=(a0>.5).astype(np.uint8); ear=max(lm[234,1],lm[454,1]); print('ear line y',ear,'brow',lm[[105,334],1])
# the narrow strip of wall between collar tip and sleeve at the right edge was glued to the jacket: decide by brightness
strip=np.zeros((H,W),np.uint8); cv2.fillPoly(strip,[np.array([(1003,1383),(1012,1396),(1022,1411),(1033,1429),(1042,1447),(1050,1470),(1056,1492),(1066,1528),(1076,1561),(1080,1573),(1090,1573),(1090,1388),(1080,1389),(1070,1397),(1050,1397),(1026,1389),(1006,1379)],np.int32)],1); solid[cv2.dilate(strip,el(1))>0]=0
def tri(ri,ro): return cv2.erode(solid,el(ri),borderType=cv2.BORDER_CONSTANT,borderValue=1),cv2.dilate(solid,el(ro))
fg_n,bg_n=tri(9,9); fg_h,bg_h=tri(30,46); hair=yy<ear-40
fg=np.where(hair,fg_h,fg_n); un=np.where(hair,bg_h,bg_n); T=np.where(fg>0,255,np.where(un>0,128,0)).astype(np.uint8); T[cv2.dilate(strip,el(6))>0]=128; T[cv2.erode(strip,el(5),borderType=cv2.BORDER_CONSTANT,borderValue=1)>0]=0
cv2.imwrite(S+'/cover/trimap.png',T)
m=VitMatteForImageMatting.from_pretrained(S+'/models/vitmatte').eval(); y0,y1=160,1600; x=torch.from_numpy(im[y0:y1].astype(np.float32)/127.5-1).permute(2,0,1); q=torch.from_numpy(T[y0:y1].astype(np.float32)/255)[None]; inp=torch.cat([x,q])[None]; pw=(-inp.shape[-1])%32; ph=(-inp.shape[-2])%32; inp=torch.nn.functional.pad(inp,(0,pw,0,ph))
with torch.inference_mode(): o=m(pixel_values=inp).alphas[0,0].numpy()[:y1-y0,:W]
al=a0.copy(); al[y0:y1]=o; al[T==255]=1; al[T==0]=0; np.save(S+'/cover/alpha_vm.npy',al.astype(np.float32)); print('matte',round(time.time()-t,1))
from pymatting import estimate_foreground_ml
x=np.load(S+'/cover/lin.npy'); g=np.power(np.clip(x,0,6)/6,1/2.2).astype(np.float64); F=estimate_foreground_ml(g,al.astype(np.float64)); np.save(S+'/cover/fg_lin.npy',(np.power(np.clip(F,0,1),2.2)*6).astype(np.float32)); print('foreground',round(time.time()-t,1))
def show(F,al,col): return (np.clip(F,0,1)*al[...,None]+np.array(col)*(1-al[...,None]))*255
tm=lambda x: np.clip(1.055*np.power(np.clip(x*.62/(1+x*.30),1e-7,None),1/2.4)-.055,0,1); f=tm(np.load(S+'/cover/fg_lin.npy')); old=im/255.
A=[show(old,a0,(.16,.47,.80))[150:800,0:760],show(f,al,(.16,.47,.80))[150:800,0:760],np.repeat(al[150:800,0:760,None]*255,3,2)]; cv2.imwrite(S+'/cover/look/mat.jpg',np.hstack(A).clip(0,255).astype(np.uint8)[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,93])
