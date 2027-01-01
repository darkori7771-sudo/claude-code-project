# Picture pipeline for one output frame: graded source + matte -> background treatment -> stabilised virtual camera -> sharpening
import sys; sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import numpy as np,cv2,subprocess
cv2.setNumThreads(1)
R=__import__("os").environ.get("REEL_DIR",".")+"/"; W,H=1080,1920
LUMA=np.array([.2126,.7152,.0722],np.float32)
def src_stream(a,n):
    "graded 16-bit RGB frames straight from the clean master through the LUT"
    return subprocess.Popen(["ffmpeg","-v","quiet","-threads","1","-ss",f"{max(0,(a-.5)/30):.6f}","-i",R+"work/clean.mkv","-frames:v",str(n),"-vf",f"scale=in_color_matrix=bt2020nc:in_range=tv:out_range=pc:flags=bicubic+accurate_rnd+full_chroma_int,format=gbrp16le,lut3d=file={R}work/grade.cube:interp=tetrahedral,format=rgb48le","-f","rawvideo","-"],stdout=subprocess.PIPE,bufsize=10**7)
def matte_stream(a,n):
    return subprocess.Popen(["ffmpeg","-v","quiet","-threads","1","-ss",f"{max(0,(a-.5)/30):.6f}","-i",R+"work/matte.mkv","-frames:v",str(n),"-f","rawvideo","-pix_fmt","gray","-"],stdout=subprocess.PIPE,bufsize=10**7)
class Source:
    "sequential reader with small forward skips, re-seeks on jumps"
    def __init__(s): s.p=None;s.pos=-10;s.cache={}
    def get(s,f):
        if f in s.cache: return s.cache[f]
        if s.p is None or f<s.pos or f-s.pos>12:
            s.close(); n=1744-f; s.p=src_stream(f,n); s.m=matte_stream(f,n); s.pos=f
        while s.pos<=f:
            a=s.p.stdout.read(W*H*6); b=s.m.stdout.read(W*H); s.pos+=1
        im=np.frombuffer(a,np.uint16).reshape(H,W,3).astype(np.float32)/65535; al=np.frombuffer(b,np.uint8).reshape(H,W).astype(np.float32)/255
        s.cache={f:(im,al)}; return s.cache[f]
    def close(s):
        if s.p is not None:
            for q in (s.p,s.m): q.stdout.close(); q.kill(); q.wait()
        s.p=None
def fix_matte(al):
    "the body always reaches the bottom edge: fill below the shoulders"
    al=al.copy(); sol=(al[1380:]>.92); run=np.maximum.accumulate(cv2.blur(sol.astype(np.float32),(1,25))>.98,axis=0); al[1380:][run]=1.0
    return al
yy=np.linspace(0,1,H,dtype=np.float32)[:,None]
def treat(im,al,blur=3.0,bg_ev=-.22,bg_sat=1.05,top=.14):
    "returns (foreground colour, alpha, treated background)"
    al=np.clip((al-.10)/.86,0,1); al=cv2.erode(al,np.ones((3,3),np.uint8))*.6+al*.4
    w=1-cv2.resize(al,(W//2,H//2),interpolation=cv2.INTER_AREA); h=cv2.resize(im,(W//2,H//2),interpolation=cv2.INTER_AREA); hw=h*w[...,None]
    sm=cv2.resize(hw,(W//8,H//8),interpolation=cv2.INTER_AREA); sw=cv2.resize(w,(W//8,H//8),interpolation=cv2.INTER_AREA)
    a2=cv2.GaussianBlur(sm,(0,0),8); b2=cv2.GaussianBlur(sw,(0,0),8); far=cv2.resize(a2/np.maximum(b2,1e-3)[...,None],(W//2,H//2),interpolation=cv2.INTER_LINEAR)
    num=cv2.GaussianBlur(hw,(0,0),blur/2); den=cv2.GaussianBlur(w,(0,0),blur/2); t=np.clip(den*4,0,1)[...,None]
    bg=num/np.maximum(den,1e-3)[...,None]*t+far*(1-t)
    n2=cv2.GaussianBlur(hw,(0,0),4.4); d2=cv2.GaussianBlur(w,(0,0),4.4); t2=np.clip(d2*6,0,1)[...,None]; est=n2/np.maximum(d2,1e-3)[...,None]*t2+far*(1-t2)
    gain=(2**bg_ev*(1-top*(1-np.clip(yy[::2]/.30,0,1))))[...,None]**(1/2.2); g=np.clip(bg,0,1)*gain
    y=(g@LUMA)[...,None]; g=y+(g-y)*bg_sat; g=cv2.resize(g,(W,H),interpolation=cv2.INTER_CUBIC)
    fg=im.copy(); e=(al>.01)&(al<.985)
    if e.any():
        es=cv2.resize(est,(W,H),interpolation=cv2.INTER_LINEAR); A=al[e][:,None]; fg[e]=np.clip((im[e]-(1-A)*es[e])/np.maximum(A,.10),0,1)
    return fg,al,g
def clarity(x,al,amt=.10):
    y=x@LUMA; g=cv2.GaussianBlur(cv2.resize(y,(W//4,H//4),interpolation=cv2.INTER_AREA),(0,0),9); g=cv2.resize(g,(W,H),interpolation=cv2.INTER_LINEAR)
    d=(y-g)*amt*(1-np.abs(2*y-1)**3)*(.35+.65*al); return x+d[...,None]
def warp(x,z,x0,y0,size=(W,H),flag=cv2.INTER_LANCZOS4,border=cv2.BORDER_REPLICATE):
    M=np.array([[1/z,0,x0+.5/z-.5],[0,1/z,y0+.5/z-.5]],np.float32)
    return cv2.warpAffine(x,M,size,flags=flag|cv2.WARP_INVERSE_MAP,borderMode=border)
def sharpen(x,amt=.55,s=1.15):
    y=x@LUMA; d=y-cv2.GaussianBlur(y,(0,0),s); d=np.clip(d,-.06,.06)*amt; return x+d[...,None]
gx=np.linspace(-1,1,W,dtype=np.float32)[None]; gy=np.linspace(-1,1,H,dtype=np.float32)[:,None]
VIG=(1-.13*np.clip((gx**2*.75+gy**2*.85)-.35,0,1.2)**1.3)[...,None].astype(np.float32)
_r=np.random.default_rng(7); _NZ=[(_r.standard_normal((H+64,W+64),dtype=np.float32)*.0032)[...,None] for _ in range(3)]
def to8(x,seed):
    "dithered 8-bit conversion (fine noise keeps the sky free of banding)"
    dy,dx=(seed*37)%64,(seed*53)%64; y=x+_NZ[seed%3][dy:dy+H,dx:dx+W]; np.clip(y,0,1,out=y); y*=255; y+=.5; return y.astype(np.uint8)
