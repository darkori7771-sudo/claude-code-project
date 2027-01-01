# Lip-sync proof on the delivered file: audio lag per segment (vs the original) and picture frame index per segment
import sys,subprocess; sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import comp; from comp import *
from scipy.signal import butter,sosfiltfilt,correlate
f=sys.argv[1]; SR=48000
dec=lambda p:np.frombuffer(subprocess.run(["ffmpeg","-v","quiet","-i",p,"-vn","-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True).stdout,np.float32).astype(np.float64)
a,b=dec(f),dec(R+"src/video/source.mov"); bp=butter(4,[300,3000],"bandpass",fs=SR,output="sos"); a,b=sosfiltfilt(bp,a),sosfiltfilt(bp,b); pos=0; r=[]
for s0,s1,t in EDL:
    n=(s1-s0)*SR//FPS; x=a[pos+2400:pos+n-2400]; L=2400; y=b[s0*SR//FPS+2400-L:s0*SR//FPS+n-2400+L]; m=min(len(x),SR*2); c=correlate(y[:m+2*L],x[:m],"valid"); k=int(np.argmax(np.abs(c)))-L; r.append(f"{t}:{-k/SR*1000:+.1f}"); pos+=n
print("audio offset vs original, ms:"," ".join(r))
S=Source(); ok=[]
for t in [float(v) for v in sys.argv[2].split(",")]:
    n=int(round(t*FPS)); g=np.frombuffer(subprocess.run(["ffmpeg","-v","quiet","-ss",f"{(n-.5)/FPS:.5f}","-i",f,"-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout,np.uint8).reshape(H,W,3).astype(np.float32)/255
    z,x,y,k,i=cam_at(n); F=np.load(R+"work/faces.npy")[OUT[n]]; cx,cy=(F[10]+F[12])/2,(F[11]+F[13])/2; X,Y=int((cx-x)*z),int((cy-y)*z); e=[]
    for d in (-2,-1,0,1,2):
        im,_=S.get(int(OUT[n])+d); q=warp(im,z,x,y); u=q[Y-110:Y+110,X-150:X+150]; v=g[Y-110:Y+110,X-150:X+150]; u=(u-u.mean())/u.std(); v=(v-v.mean())/v.std(); e.append(float(((u-v)**2).mean()))
    ok.append((t,int(np.argmin(e))-2)); print(f"t={t:5.2f}s src frame {OUT[n]}  mouth-region error for source offset -2..2:",np.round(e,4))
S.close(); print("picture offset (frames):",ok)
