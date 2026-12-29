import sys; sys.path.insert(0,'/work/avia/tools')
from earth import fbm, smooth
import numpy as np, cv2
S='/work/avia'; O=S+'/work/ui/clouds/'
def grab(v,t): c=cv2.VideoCapture(S+f'/in/broll/clips/{v}.mp4'); c.set(1,int(t*c.get(5))); ok,f=c.read(); return f[:,:,::-1].astype(np.float32)/255
# real cloud matte from the aerial plates (white over dark-blue sea)
for k,(v,t,flip) in enumerate((('8953694',1.0,0),('8953694',9.0,1),('8953708',2.0,0))):
    f=grab(v,t); mn=f.min(-1); L=f@np.array([.3,.5,.2],np.float32); a=smooth(.30,.62,mn) if v=='8953694' else smooth(.25,.55,mn); a=cv2.GaussianBlur(a,(0,0),1.2); col=np.clip((f-.30)/.62,0,1)**.92; col=col*np.array([1.0,1.0,1.0])+(1-col)*np.array([.36,.56,.86])*.55; col=np.clip(col,0,1)
    if flip: col,a=col[:,::-1],a[:,::-1]
    cv2.imwrite(O+f'r{k}.png',(np.dstack([col[...,::-1],a])*255).clip(0,255).astype(np.uint8))
# soft vapour sheets for the 4-6 frame wipes
for k in range(3):
    h,w=1400,1600; y,x=np.mgrid[:h,:w].astype(np.float32); f=fbm(h,w,520,7,40+k,.52); g=fbm(h,w,150,6,60+k,.5); r=np.hypot((x-w/2)/(w*.5),(y-h/2)/(h*.5)); a=smooth(.30,.78,f*.75+g*.35+(1-r)*.62-.34)*smooth(1.0,.55,r); sh=smooth(.2,.8,f*.6+g*.4+(.5-y/h)*.35); col=np.array([176,206,242],np.float32)+(np.array([255,253,249],np.float32)-np.array([176,206,242],np.float32))*sh[...,None]; cv2.imwrite(O+f'v{k}.png',np.dstack([col[...,::-1],cv2.GaussianBlur(a,(0,0),3)*255]).clip(0,255).astype(np.uint8))
def show(n): c=cv2.imread(O+n,-1).astype(np.float32); a=c[...,3:]/255; o=np.array([190,95,28],np.float32)*(1-a)+c[...,:3]*a; return cv2.resize(o.astype(np.uint8),(int(640*o.shape[1]/o.shape[0]),640),interpolation=cv2.INTER_AREA)
cv2.imwrite(O+'prev.jpg',np.hstack([show(f'r{k}.png') for k in range(3)]+[show(f'v{k}.png') for k in range(2)]))
