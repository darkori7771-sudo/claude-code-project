"""Frame access to the graded working copy, delicate skin retouch, exposure levelling and the final warp."""
import numpy as np, cv2, subprocess
from scipy.ndimage import gaussian_filter1d as gf
from timeline import *
cv2.setNumThreads(1)
MW,MH,MS=1512,2688,1.4
LM15=np.load(f'{ROOT}/work/lm.npy')[...,:2]*2.8
LMS=gf(LM15,1.6,axis=0,mode='nearest')                         # calmer landmarks for masks
_e=np.load(f'{ROOT}/work/expo.npy'); _y=gf(_e[:,:3]@np.array([.2126,.7152,.0722]),40,mode='nearest')
GAIN=np.clip((181.0/_y)**.85,.93,1.08)                         # slow exposure levelling on the face
class Mezz:
    def __init__(s): s.p=None; s.part=-1; s.next=-1
    def _open(s,i):
        if s.p: s.p.stdout.close(); s.p.kill(); s.p.wait()
        s.part=i//517; l=i-517*s.part
        s.p=subprocess.Popen(['ffmpeg','-v','error','-threads','2','-ss','%.5f'%max(0,(l-.5)/60),'-i',f'{ROOT}/work/mezz_{s.part}.mkv','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int','-pix_fmt','rgb48le','-f','rawvideo','-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,bufsize=1<<20); s.next=i
    def get(s,i):
        if s.p is None or i//517!=s.part or i<s.next or i>s.next+25: s._open(i)
        n=MW*MH*6
        while True:
            b=s.p.stdout.read(n); assert len(b)==n,(i,s.next,len(b)); j=s.next; s.next+=1
            if j==i: return np.frombuffer(b,np.uint16).reshape(MH,MW,3)
OVAL=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
LE=[33,246,161,160,159,158,157,173,133,155,154,153,145,144,163,7]; RE=[362,398,384,385,386,387,388,466,263,249,390,373,374,380,381,382]
LB=[70,63,105,66,107,55,65,52,53,46]; RB=[300,293,334,296,336,285,295,282,283,276]; NOSE=[98,97,2,326,327,294,278,344,1,45,275,64,48,115]
def _hull(m,p,grow,v):
    h=cv2.convexHull(np.round(p).astype(np.int32)); c=h.mean(0); cv2.fillConvexPoly(m,np.round(c+(h-c)*grow).astype(np.int32),v)
def retouch(img,i,strength=1.0):
    """img: float32 RGB 0..1 (working-copy size). Evens small red spots and blotches; skin texture stays untouched."""
    L=LMS[i]; D=2
    x0,y0=np.floor(L.min(0)-[30,230]).astype(int); x1,y1=np.ceil(L.max(0)+[30,10]).astype(int)
    x0,y0=max(0,x0)//D*D,max(0,y0)//D*D; x1,y1=min(MW,x1),min(MH,y1); x1-=(x1-x0)%D; y1-=(y1-y0)%D
    c=img[y0:y1,x0:x1]; s=cv2.resize(c,((x1-x0)//D,(y1-y0)//D),interpolation=cv2.INTER_AREA)
    P=(L-[x0,y0])/D; h,w=s.shape[:2]; m=np.zeros((h,w),np.uint8)
    ov=P[OVAL].copy(); cen=P.mean(0); u=P[10]-P[168]; pr=np.clip(((ov-P[168])@u)/(u@u),0,1); ov=ov+(.50*np.clip((pr-.25)/.6,0,1))[:,None]*u   # reach the hairline
    cv2.fillPoly(m,[np.round(cen+(ov-cen)*.965).astype(np.int32)],255)
    for q,gk in ((LE,1.35),(RE,1.35),(LB,1.22),(RB,1.22),(NOSE,1.05)): _hull(m,P[q],gk,0)
    # leave moustache, lips and beard alone: nothing below the nostrils between the cheeks
    yl=P[2,1]-2; m[int(yl):, int(P[61,0]-.10*w):int(P[291,0]+.10*w)]=0; m[int(P[61,1]-6):]=0
    a=cv2.GaussianBlur(cv2.erode(m,np.ones((7,7),np.uint8)).astype(np.float32)/255,(0,0),6)
    Y=s@np.array([.2126,.7152,.0722],np.float32); Cr=s[...,0]-Y; Cb=s[...,2]-Y
    hair=(Y<.42).astype(np.float32); ok=cv2.GaussianBlur(np.clip((m>0)*(1-hair),0,1).astype(np.float32),(0,0),1.6)
    def nb(v,sg): return cv2.GaussianBlur(v*ok,(0,0),sg)/np.maximum(cv2.GaussianBlur(ok,(0,0),sg),1e-3)
    dCr=nb(Cr,.8)-nb(Cr,22); dY=nb(Y,2.0)-nb(Y,15); dCb=nb(Cb,.8)-nb(Cb,22)
    sp=np.clip((cv2.GaussianBlur(dCr,(0,0),3)-.010)/.018,0,1)            # clearly red spots get a firmer correction
    cCr=-np.where(dCr>0,(.72+.26*sp)*np.maximum(dCr-.0015,0),.18*dCr); cY=-np.where(dY<0,(.42+.38*sp)*np.maximum(dY,-.08),.12*np.minimum(dY,.04)); cCb=-(.35+.4*sp)*dCb
    k=(a*ok*strength)[...,None]; corr=np.stack([cY+cCr,cY-(.2126*cCr+.0722*cCb)/.7152,cY+cCb],-1)*k
    out=img.copy(); out[y0:y1,x0:x1]=c+cv2.resize(corr.astype(np.float32),(x1-x0,y1-y0),interpolation=cv2.INTER_LINEAR); return out
_rng=np.random.default_rng(7); NOISE=(_rng.random((1920+64,1080+64,3),dtype=np.float32)+_rng.random((1920+64,1080+64,3),dtype=np.float32)-1)*.5
_yy=np.linspace(0,1919,1920,dtype=np.float32)
def _sm(a,b): t=np.clip((_yy-a)/(b-a),0,1); return t*t*(3-2*t)
SHADE=(1-.24*_sm(1290,1900))[:,None,None]                      # quiet the shiny jacket under the captions
def prepare(raw,i): return retouch(raw.astype(np.float32)/65535.,i)*np.float32(GAIN[i])
def pyramid(img,s):
    """pick an area-averaged level so that minification stays clean"""
    r=s/MS; L=1
    while r*(L+1)<=1.02 and L<4: L+=1
    return (img if L==1 else cv2.resize(img[:MH//L*L,:MW//L*L],(MW//L,MH//L),interpolation=cv2.INTER_AREA)),L
def warp(img,s,x0,y0,w,h,ox=0,oy=0):
    """screen = s*(src1080-(x0,y0)); returns the w x h block whose top-left is screen (ox,oy)"""
    p,L=pyramid(img,s); r=s/MS*L                              # level px -> screen px
    M=np.array([[r,0,-s*x0-ox+.5*r-.5],[0,r,-s*y0-oy+.5*r-.5]],np.float64)
    return cv2.warpAffine(p,M,(int(w),int(h)),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
def to8(f,k,shade=True):
    h,w=f.shape[:2]
    if shade and h==1920: f=f*SHADE
    a,b=(k*37)%64,(k*23)%64
    return np.clip(f*255+NOISE[a:a+h,b:b+w]+.5,0,255).astype(np.uint8)
