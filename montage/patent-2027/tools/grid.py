import soundfile as sf, numpy as np, librosa, sys
from scipy.signal import butter, sosfiltfilt
f=sys.argv[1]; x,sr=sf.read(f); m=x.mean(1); hop=48; 
def env(s): e=np.sqrt(np.convolve(s**2,np.ones(192)/192,"same")[::hop]); return e
lo=env(sosfiltfilt(butter(4,[35/(sr/2),130/(sr/2)],"bandpass",output="sos"),m)); hi=env(sosfiltfilt(butter(4,[3000/(sr/2),12000/(sr/2)],"bandpass",output="sos"),m)); d=lambda e: np.maximum(np.diff(np.log(e+.003)),0); fr=sr/hop
o=d(hi)[:int(240*fr)]; best=max(((np.abs(np.sum(o*np.exp(-2j*np.pi*np.arange(len(o))/fr*b/60*1))),b) for b in np.arange(94,105,.005))); b=best[1]; per=60/b; ph=np.angle(np.sum(o*np.exp(-2j*np.pi*np.arange(len(o))/fr*b/60))); off=(-ph/(2*np.pi)*per)%per; print("BPM %.3f beat %.5f s phase %.4f"%(b,per,off))
# strength of low / high onsets per beat position to find the downbeat and the sections
n=int((len(m)/sr-off)/per); L=[];H=[];R=[]
for k in range(n):
    a=int((off+k*per)*fr); w=slice(max(0,a-12),a+40); L.append(d(lo)[w].max() if a+40<len(lo) else 0); H.append(d(hi)[w].max() if a+40<len(hi) else 0); s=m[int((off+k*per)*sr):int((off+(k+1)*per)*sr)]; R.append(20*np.log10(np.sqrt((s**2).mean())+1e-6))
L,H,R=map(np.array,(L,H,R)); 
for q in range(4): print("beat pos",q,"low %.2f high %.2f"%(L[16:380][q::4].mean(),H[16:380][q::4].mean()))
print("beat rms:"); [print("%5.1fs"%(off+k*per),k," ".join("%3d"%v for v in R[k:k+16])) for k in range(0,n,16)]
