# the two generated lines -> the sound of the author's own processed recording (spectrum, air above 11 kHz, level, room)
import numpy as np, soundfile as sf, json
from scipy.signal import resample_poly, stft, butter, sosfiltfilt, fftconvolve
from scipy.ndimage import gaussian_filter1d, uniform_filter1d
import pyloudnorm as pyln
AIR=.16; SR=48000; v,_=sf.read("../work/voice_clean.wav"); meter=pyln.Meter(SR); FC=np.array([100,125,160,200,250,315,400,500,630,800,1000,1250,1600,2000,2500,3150,4000,5000,6300,8000,10000,12500,16000])
bp=lambda x,a,b,o=4: sosfiltfilt(butter(o,[a/(SR/2),b/(SR/2)],"bandpass",output="sos"),x); lp=lambda x,f,o=6: sosfiltfilt(butter(o,f/(SR/2),"lowpass",output="sos"),x)
def ltas(x):
    f,t,Z=stft(x,SR,nperseg=4096,noverlap=3072); P=np.abs(Z)**2; e=10*np.log10(P.sum(0)+1e-12); L=P[:,e>e.max()-24].mean(1); return np.array([10*np.log10(L[(f>=c*2**(-1/6))&(f<c*2**(1/6))].sum()+1e-14) for c in FC])
own=np.concatenate([v[int(a*SR):int(b*SR)] for a,b in ((13.85,28.5),(7.05,13.6))]); ref=ltas(own)
def run(take,t0,out,cutin,cutout):
    x,sr=sf.read(take); x=resample_poly(x,2,1); x=x[int(max(0,cutin)*SR):int(cutout*SR)]
    # the codec ends at ~11 kHz: rebuild the air from the 5.5-11 kHz band (level follows the consonants)
    t=np.arange(len(x))/SR; b=bp(x,5500,10600); air=2*b*np.cos(2*np.pi*5200*t); air=sosfiltfilt(butter(8,10700/(SR/2),"highpass",output="sos"),air); x=lp(x,11000)+lp(air,16000,4)*AIR
    d=ref-ltas(x); d-=np.median(d[2:14]); g=np.clip(gaussian_filter1d(d,.8),-7,7); g[FC>9000]=np.clip(d[FC>9000],-9,9)
    n=4096; fq=np.fft.rfftfreq(n,1/SR); H=10**(np.interp(np.log2(np.maximum(fq,20)),np.log2(FC),g)/20); h=np.fft.irfft(H); h=np.roll(h,n//2)*np.hanning(n); x=fftconvolve(x,h)[n//2:n//2+len(x)]
    # phrase level like the neighbours, then the same loudness as the author's phrase right before
    r=np.sqrt(uniform_filter1d(x**2,int(.35*SR))+1e-12); a=20*np.log10(r)>20*np.log10(r.max())-20; tg=np.median(20*np.log10(r[a])); lv=np.clip(np.where(a,tg-20*np.log10(r),0),-3,3); x=x*10**(gaussian_filter1d(lv,int(.12*SR))/20)
    pk=np.abs(x); e=uniform_filter1d(pk,int(.004*SR)); th=10**(-10/20)*np.abs(own).max(); 
    L=meter.integrated_loudness(own); lim=np.percentile(np.abs(own),99.97)
    for _ in range(3): x=x*10**((L-meter.integrated_loudness(x))/20); m=np.abs(x); x=np.sign(x)*np.where(m>lim*.7,lim*.7+lim*.3*np.tanh((m-lim*.7)/(lim*.3)),m)
    k=int(.006*SR); x[:k]*=np.linspace(0,1,k); x[-k*3:]*=np.linspace(1,0,k*3); sf.write(out,x.astype(np.float32),SR,subtype="FLOAT"); q=ltas(x); q=q-np.median((q-ref)[2:14]); print(out,"%.2fs"%(len(x)/SR),"LUFS %.1f (own %.1f)"%(meter.integrated_loudness(x),L),"peak %.2f own %.2f"%(np.abs(x).max(),np.abs(own).max()),"spectrum error dB:",dict(zip(FC.tolist(),(q-ref).round(1).tolist())))
if __name__=="__main__":
    import sys
    if len(sys.argv)>1:
        for k in sys.argv[1:]: run(f"../work/tts/{k}.wav",0,f"../work/tts/p_{k}.wav",0,9)
    else: run("../work/tts/c_1.wav",0,"../work/vo1.wav",.36,8.98); run("../work/tts/VO2.wav",0,"../work/vo2.wav",0,9)
