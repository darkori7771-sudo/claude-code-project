import sys; sys.path.insert(0,'/work/avia/tools')
import numpy as np, soundfile as sf, subprocess, os, pyloudnorm as pyln
from nara_wpe.wpe import wpe_v8 as wpe
from nara_wpe.utils import stft, istft
from scipy.signal import butter, sosfiltfilt, sosfilt
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from pedalboard import Pedalboard, HighpassFilter, PeakFilter, HighShelfFilter, LowShelfFilter, Compressor, Limiter
S='/work/avia'; A=S+'/work/audio/'; SR=48000
x,sr=sf.read(A+'voice_src48.wav'); x=x.mean(1).astype(np.float64); n=len(x); db=lambda v:20*np.log10(max(v,1e-9))
# 1. dereverb (WPE), blended so the voice stays natural
kw=dict(size=1024,shift=256); Y=stft(x[None],**kw).transpose(2,0,1); Z=wpe(Y,taps=12,delay=3,iterations=4,statistics_mode='full').transpose(1,2,0); d=istft(Z,size=1024,shift=256)[0]; d=np.pad(d,(0,max(0,n-len(d))))[:n]; y=.72*d+.28*x
sf.write(A+'v1_wpe.wav',y,SR,subtype='PCM_16')
# 2. neural denoise (mall noise, chatter, background music)
subprocess.run([S+'/tools/deep-filter','-D','--pf','-a','32','-o',A+'df','v1_wpe.wav'],cwd=A,check=True,capture_output=True); y,_=sf.read(A+'df/v1_wpe.wav'); y=np.pad(y,(0,max(0,n-len(y))))[:n]
# check alignment vs source
c=np.fft.irfft(np.fft.rfft(y,2*n)*np.conj(np.fft.rfft(x,2*n))); lag=int(np.argmax(c)); lag=lag if lag<n else lag-2*n; print('lag samples',lag); y=np.roll(y,-lag)
# 3. pauses: gentle expander from the word timing envelope
env=np.sqrt(gaussian_filter1d(y**2,int(.015*SR))); e=maximum_filter1d(env,int(.12*SR)); g=np.clip((20*np.log10(e+1e-9)+52)/14,0,1); g=gaussian_filter1d(.12+.88*g,int(.02*SR)); y=y*g
# 4. EQ
eq=Pedalboard([HighpassFilter(72),HighpassFilter(60),PeakFilter(210,-1.5,.9),PeakFilter(420,-2.2,1.0),PeakFilter(1500,.8,.8),PeakFilter(3300,2.6,.8),HighShelfFilter(8200,4.2,.7)]); y=eq(y.astype(np.float32),SR).astype(np.float64)
# 5. air: a little harmonic excitement above 6 kHz (source is AAC with weak highs)
b=butter(4,[2600,6000],'band',fs=SR,output='sos'); h=butter(4,6200,'high',fs=SR,output='sos'); q=sosfiltfilt(b,y); r=np.sqrt((q**2).mean()); ex=sosfiltfilt(h,np.tanh(q/r*1.4)*r); y=y+ex*.32
# 6. level rider (slow), then two-stage compression
ls=np.sqrt(gaussian_filter1d(y**2,int(.22*SR))); act=ls>10**(-38/20); tgt=np.median(ls[act]); gn=np.clip((tgt/np.maximum(ls,1e-6))**.55,.63,1.6); gn=np.where(act,gn,1.); y=y*gaussian_filter1d(gn,int(.12*SR))
y=y/np.sqrt((y[act]**2).mean())*10**(-20/20)
y=Pedalboard([Compressor(-22,3.2,6,95),Compressor(-17,2.0,25,220)])(y.astype(np.float32),SR).astype(np.float64)
# 7. de-esser: 5.2-10 kHz band ducks when it jumps above the voice body
bs=butter(3,[5200,10500],'band',fs=SR,output='sos'); s=sosfiltfilt(bs,y); es=np.sqrt(gaussian_filter1d(s**2,int(.004*SR))); eb=np.sqrt(gaussian_filter1d(y**2,int(.03*SR))); ratio=20*np.log10(es/(eb+1e-6)+1e-9); red=np.clip((ratio+13.5)*.75,0,9); red=gaussian_filter1d(maximum_filter1d(red,int(.004*SR)),int(.002*SR)); y=y-s*(1-10**(-red/20)); print('de-ess max dB',red[act].max().round(1),'mean',red[act].mean().round(2))
m=pyln.Meter(SR); L=m.integrated_loudness(y); y=y*10**((-16-L)/20); from dsp import limiter; y=limiter(y,-1.5)[:,0]; sf.write(A+'voice_clean.wav',y,SR,subtype='PCM_24')
print('LUFS',m.integrated_loudness(y).round(2),'peak',db(np.abs(y).max()).__round__(2))
def seg(v,a,b): s=v[int(a*SR):int(b*SR)]; return db(np.sqrt((s**2).mean()))
xs=x*10**((-16-m.integrated_loudness(x))/20)
for a,b in((3.42,3.70),(8.33,8.58),(12.83,13.2),(15.73,16.03),(18.72,19.06),(24.03,24.23),(30.16,30.42),(32.8,33.02)): print(f'pause {a}-{b}: source {seg(xs,a,b):.1f} dB -> clean {seg(y,a,b):.1f} dB')
