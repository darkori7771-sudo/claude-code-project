# Edit decision list, time mapping and virtual camera (all in frames @30 fps)
import numpy as np
from scipy.ndimage import gaussian_filter1d
R=__import__("os").environ.get("REEL_DIR",".")+"/"
FPS=30
# (source start frame, source end frame[excl], tag)
EDL=[(3,68,"A"),(77,220,"B"),(224,360,"C"),(367,388,"D"),(393,452,"E"),(457,582,"F"),(590,624,"G1"),(630,861,"G2"),(867,911,"H"),(932,1014,"I"),(1023,1050,"J"),(1054,1139,"K"),(1144,1207,"L"),(1212,1309,"M"),(1314,1373,"N"),(1378,1403,"O"),(1472,1592,"P"),(1598,1744,"Q")]
TAIL=27                                   # settling frames after the last word
OUT=[]; START={}
for a,b,t in EDL: START[t]=len(OUT); OUT+=list(range(a,b))
NB=len(OUT); OUT+= [EDL[-1][1]-1]*TAIL; N=len(OUT); OUT=np.array(OUT)
def o(src):                               # source seconds -> output seconds (snaps into the nearest kept segment)
    f=src*FPS; acc=0
    for a,b,t in EDL:
        if f<a: return acc/FPS
        if f<b: return (acc+f-a)/FPS
        acc+=b-a
    return acc/FPS
def ease(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def eio(x): x=np.clip(x,0,1); return np.where(x<.5,4*x**3,1-(-2*x+2)**3/2)
def eo(x,p=3): x=np.clip(x,0,1); return 1-(1-x)**p
T_=np.arange(N)/FPS
# shots: (start s, end s, z0, z1, easing)   -- continuous push inside a shot, hard change between shots
def shots():
    g=lambda src:o(src)
    S=[(0.0,START["B"]/FPS,1.08,1.22,"out"),
       (START["B"]/FPS,START["C"]/FPS,1.12,1.15,"lin"),
       (START["C"]/FPS,START["F"]/FPS,1.11,1.14,"lin"),
       (START["F"]/FPS,START["G2"]/FPS,1.23,1.28,"lin"),
       (START["G2"]/FPS,g(25.70),1.11,1.16,"lin"),
       (g(25.70),START["H"]/FPS,1.23,1.28,"lin"),
       (START["H"]/FPS,START["I"]/FPS,1.11,1.13,"lin"),
       (START["I"]/FPS,START["L"]/FPS,1.13,1.13,"lin"),
       (START["L"]/FPS,START["M"]/FPS,1.23,1.27,"lin"),
       (START["M"]/FPS,START["N"]/FPS,1.11,1.14,"lin"),
       (START["N"]/FPS,START["P"]/FPS,1.20,1.24,"lin"),
       (START["P"]/FPS,o(50.60),1.11,1.13,"lin"),
       (o(50.60),o(54.42),1.20,1.25,"lin"),
       (o(54.42),o(56.02),1.11,1.13,"lin"),
       (o(56.02),N/FPS,1.17,1.28,"io")]
    return S
def camera():
    F=np.load(R+"work/faces.npy"); pts=F[:,4:14].reshape(-1,5,2); c=pts.mean(1)
    c=np.stack([gaussian_filter1d(c[:,i],1.3) for i in (0,1)],1)          # remove detector noise
    f=c[OUT]; z=np.zeros(N); shot=np.zeros(N,int)
    for k,(a,b,z0,z1,e) in enumerate(shots()):
        i0,i1=int(round(a*FPS)),int(round(b*FPS)); u=np.linspace(0,1,max(1,i1-i0)); u={"lin":u,"out":eo(u,2.2),"io":ease(u)}[e]; z[i0:i1]=z0+(z1-z0)*u; shot[i0:i1]=k
    # follow path: smooth track per shot, made continuous over invisible cuts inside a shot
    cam=np.zeros((N,2))
    for k in np.unique(shot):
        m=np.where(shot==k)[0]; s=f[m].copy()
        # remove steps at cuts inside the shot for the slow track
        for ax in (0,1):
            lp=gaussian_filter1d(s[:,ax],14,mode="nearest"); hf=s[:,ax]-lp
            cam[m,ax]=lp*0.75+np.median(s[:,ax])*0.25+0.5*hf
    return z,shot,f,cam
TY=855; MX=26        # wanted face height on screen; free margin kept at the left edge for horizontal stabilisation
def crops():
    z,shot,f,cam=camera(); w,h=1080/z,1920/z
    x0=np.zeros(N); y0=cam[:,1]-TY/z
    for k in np.unique(shot):
        m=shot==k; tx=min(470.0,(np.median(cam[m,0])-MX)*np.median(z[m])); x0[m]=cam[m,0]-tx/z[m]
        ty=max(TY,np.median((cam[m,1]-(1920-h[m]-20))*z[m])); y0[m]=cam[m,1]-ty/z[m]
    def soft(v,lo,hi,m=14):                     # soft clamp keeps the motion smooth near the frame edge
        v=np.maximum(v,lo+m*np.exp(np.minimum((v-lo-m)/m,0))) if True else v; v=np.minimum(v,hi-m*np.exp(np.minimum((hi-v-m)/m,0))); return np.clip(v,lo,hi)
    x0=soft(x0,np.zeros(N),1080-w); y0=soft(y0,np.zeros(N),1920-h)
    return z,x0,y0,f,shot
if __name__=="__main__":
    print("frames",N,"sec",N/FPS); print({t:round(v/FPS,3) for t,v in START.items()})
    z,x0,y0,f,shot=crops(); sx=(f[:,0]-x0)*z; sy=(f[:,1]-y0)*z
    def jit(v): return np.mean([ (v[shot==k]-gaussian_filter1d(v[shot==k],12)).std() for k in np.unique(shot)])
    print("face jitter on screen x",jit(sx).round(1),"y",jit(sy).round(1),"| without stabilisation",jit(f[:,0]*z).round(1),jit(f[:,1]*z).round(1))
    for k,(a,b,z0,z1,e) in enumerate(shots()):
        m=shot==k; F=np.load(R+"work/faces.npy")[OUT[m]]; chin=(F[:,1]+F[:,3]+85-y0[m])*z[m]; top=(F[:,1]-205-y0[m])*z[m]
        print(f"shot{k:2d} {a:5.2f}-{b:5.2f} z {z0}-{z1} face x {np.median(sx[m]):4.0f} y {np.median(sy[m]):4.0f} hair top {np.percentile(top,5):4.0f}..{np.percentile(top,95):4.0f} beard bottom p95 {np.percentile(chin,95):4.0f} x0 {x0[m].min():.0f}-{x0[m].max():.0f} y0 {y0[m].min():.0f}-{y0[m].max():.0f}")
