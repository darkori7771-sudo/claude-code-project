"""Clean cut-out of the speaker's own finger for the tap (one frame, contour traced at 5x)."""
import numpy as np, cv2, sys; sys.path.insert(0,'/work/avia/tools')
from hand import mask, S
F=433; X0,Y0=480,1210; a,im=mask(F); k=8
def poly(pts):
    m=np.zeros((400*k,360*k),np.uint8); q=np.round((np.array(pts,np.float32)-[X0,Y0])*k).astype(np.int32); cv2.fillPoly(m,[q],255); return cv2.resize(m,(360,400),interpolation=cv2.INTER_AREA).astype(np.float32)/255
tip=[(660,1289),(650,1281),(640,1273),(630,1265),(620,1256.5),(610,1249.5),(597,1244),(590,1239),(582,1232),(575,1227.5),(569,1225.6),(562,1226.4),(556,1227.6),(550.8,1231.4),(547.4,1238),(546.3,1246),(546.4,1256),(548,1266),(550,1275.5),(554,1284.5),(559,1292.5),(565,1299.5),(573,1306.5),(582,1314),(595,1325),(608,1337),(620,1349),(660,1349)]
gap=[(600,1380),(655,1397),(672,1418),(700,1441.5),(712,1454),(719.5,1462.5),(725.5,1471),(729.5,1479),(720,1481),(708,1485),(699,1488.5),(680,1499.5),(662,1511),(600,1511)]
al=a[Y0:,X0:].copy(); h,w=al.shape; P,G=poly(tip),poly(gap); yy,xx=np.mgrid[0:400,0:360]; yy+=Y0; xx+=X0
s=al[:400,:360]; near=(yy<1349)&(xx+yy*.95<1880); w_=np.clip((1346-yy)/26,0,1)*near; s=s*(1-w_)+P*w_; s=np.minimum(s,1-G); al[:400,:360]=s
dk=((cv2.cvtColor(im[Y0:,X0:],cv2.COLOR_BGR2GRAY)<40)&(al>.02)).astype(np.uint8); ed=cv2.dilate((al<.5).astype(np.uint8),np.ones((9,9),np.uint8)); nn,LL,ss,_=cv2.connectedComponentsWithStats(dk); kill=np.zeros_like(dk)
for q in range(1,nn):
    if ss[q,1]>440 and (ed[LL==q]>0).any(): kill|=(LL==q).astype(np.uint8)
print('dark leftovers',int(kill.sum())); al=al*(1-np.clip(cv2.GaussianBlur(cv2.dilate(kill,np.ones((5,5),np.uint8)).astype(np.float32),(0,0),.8)*1.2,0,1)); al=cv2.GaussianBlur(al,(0,0),.7); al=np.clip((al-.30)/.62,0,1); c=im[Y0:,X0:].astype(np.float32)
# edge colour comes from inside the finger, so nothing of the jacket or the neck is left in the rim
sol=cv2.erode((al>.995).astype(np.uint8),np.ones((3,3),np.uint8),iterations=2).astype(np.float32); n=cv2.GaussianBlur(c*sol[...,None],(0,0),2.6); d=cv2.GaussianBlur(sol,(0,0),2.6)[...,None]; e=n/np.maximum(d,1e-3); t=np.clip(sol[...,None]+np.clip((d-.55)/.35,0,1),0,1); c=np.where(d>1e-3,c*t+e*(1-t),c)
o=np.dstack([np.clip(c+.5,0,255).astype(np.uint8),(al*255+.5).astype(np.uint8)]); cv2.imwrite(S+'/work/ui/hand.png',o); print(o.shape)
bg=np.array([250,190,110],np.float32); v=o[...,:3]*al[...,None]+bg*(1-al[...,None]); cv2.imwrite(S+'/work/look/hand2.jpg',np.hstack([cv2.resize(v[:330,40:340],None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC),cv2.resize(v,(int(w*990/h),990))]).clip(0,255).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,95])
