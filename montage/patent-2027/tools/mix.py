# voice + music (ducked) + effects -> master
import numpy as np, soundfile as sf, pyloudnorm as pyln, json
from synth import *
from scipy.ndimage import uniform_filter1d, gaussian_filter1d
N=S(2414/30)
def load(f):
    x,sr=sf.read(f); x=x if x.ndim>1 else np.stack([x,x],1); x=x[:N]; return np.pad(x,((0,N-len(x)),(0,0)))
v,m,fx=load("../work/voice_clean.wav"),load("../work/music.wav"),load("../work/sfx.wav"); t=np.arange(N)/SR; meter=pyln.Meter(SR)
# the wrong legal statement is muted: 16.66 s ... 28.72 s (the insert carries the corrected text)
g=np.ones(N); a,b,c,d=S(16.62),S(16.70),S(28.70),S(28.78); g[a:b]=np.linspace(1,0,b-a); g[b:c]=0; g[c:d]=np.linspace(0,1,d-c); v=v*g[:,None]
v=np.tanh(v*1.25)/1.25*1.02
# a little of the room back, so that the dry microphone sits in the picture
v=v+filt(reverb(v,make_ir(.55,.008,.8,seed=5)),"bandpass",[250,6500])*.055
# ducking: speech presence envelope with look-ahead, broadband + extra dip in the speech band
e=np.sqrt(uniform_filter1d(v.mean(1)**2,S(.05))); act=np.clip((20*np.log10(e+1e-9)+38)/12,0,1); act=np.roll(act,-S(.06)); act=follow(act.copy(),tc(45),tc(420)); act=np.clip(act*1.15,0,1)
MUSIC=float(__import__("os").environ.get("MUSIC","0.2")); DUCK=float(__import__("os").environ.get("DUCK","8.4"))
band=filt(m,"bandpass",[700,4200],1); m2=m-band*(1-db(-4.5*act))[:,None]; mg=db(MUSIC-DUCK*act)[:,None]; m2=m2*mg
# effects: slightly lower while a word is being spoken, impacts stay
fg=db(-1.5-2.2*act)[:,None]; f2=fx*fg
bus=m2+f2; x=v*db(1.6)+bus
x=comp(x,-11,1.7,12,160,0,knee=8)
L=meter.integrated_loudness(x); T=-14.6; x=x*db(T-L); x,gr=limiter(x,-1.5,3.0,90)
for _ in range(3):
    L=meter.integrated_loudness(x); 
    if abs(L-T)<.12: break
    x=x*db(T-L); x,gr=limiter(x,-1.5,3.0,90)
x[-S(.02):]*=np.linspace(1,0,S(.02))[:,None]
sf.write("../work/master.wav",x.astype(np.float32),SR,subtype="FLOAT")
print("master LUFS %.2f  true peak %.2f dBTP  limiter max %.1f dB, active %.1f%%"%(meter.integrated_loudness(x),true_peak(x),-20*np.log10(gr.min()),100*(gr<.98).mean()))
sp=act>.6
print("while speaking: voice %.1f LUFS, music %.1f, effects %.1f | without speech: music %.1f"%tuple(meter.integrated_loudness(q) for q in (v[sp]*db(1.6),m2[sp],f2[sp],m2[~sp])))
r=[]
for s in range(0,int(N/SR)):
    q=x[S(s):S(s+1)]; r.append("%d:%.0f"%(s,20*np.log10(np.sqrt((q**2).mean())+1e-9)))
print("RMS per second:"," ".join(r))
json.dump(dict(act=[round(float(z),2) for z in act[::1600]]),open("../work/duck.json","w"))
