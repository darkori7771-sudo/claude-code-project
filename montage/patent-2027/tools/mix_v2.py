# author's voice + the two voice-over lines + CC0 music (ducked) + the author's sound effects -> master
import numpy as np, soundfile as sf, pyloudnorm as pyln, json, os
from synth import *
from scipy.ndimage import uniform_filter1d
N=S(2414/30); meter=pyln.Meter(SR)
def load(f):
    x,sr=sf.read(f); assert sr==SR; x=x if x.ndim>1 else np.stack([x,x],1); x=x[:N]; return np.pad(x,((0,N-len(x)),(0,0)))
v,m,fx=load("../work/voice_clean.wav"),load("../work/music_v2.wav"),load("../work/sfx_v2.wav")
g=np.ones(N); a,b,c,d=S(16.44),S(16.50),S(28.70),S(28.78); g[a:b]=np.linspace(1,0,b-a); g[b:c]=0; g[c:d]=np.linspace(0,1,d-c); v=v*g[:,None]
for f,t in (("vo1",float(os.environ.get("T1","16.52"))),("vo2",float(os.environ.get("T2","25.15")))): x,_=sf.read(f"../work/{f}.wav"); add(v,np.stack([x,x],1),t)
v=np.tanh(v*1.25)/1.25*1.02; v=v+filt(reverb(v,make_ir(.55,.008,.8,seed=5)),"bandpass",[250,6500])*.055
e=np.sqrt(uniform_filter1d(v.mean(1)**2,S(.05))); act=np.clip((20*np.log10(e+1e-9)+38)/12,0,1); act=np.roll(act,-S(.06)); act=follow(act.copy(),tc(45),tc(380)); act=np.clip(act*1.15,0,1)
MUSIC,DUCK=float(os.environ.get("MUSIC","-5.3")),float(os.environ.get("DUCK","6.8"))
mid=filt(m,"bandpass",[600,4200],1); m2=m-mid*(1-db(-4.5*act))[:,None]; m2=m2*db(MUSIC-DUCK*act)[:,None]
FX=float(os.environ.get("FX","0")); f2=fx*db(FX-1.6*act)[:,None]
x=v*db(1.6)+m2+f2; x=comp(x,-11,1.7,12,160,0,knee=8); T=-14.5
for _ in range(4):
    L=meter.integrated_loudness(x)
    if abs(L-T)<.1 and _: break
    x=x*db(T-L); x,gr=limiter(x,-1.5,3.0,90)
x[-S(.02):]*=np.linspace(1,0,S(.02))[:,None]; sf.write(os.environ.get("OUTW","../work/master_v2.wav"),x.astype(np.float32),SR,subtype="FLOAT")
print("master LUFS %.2f  true peak %.2f dBTP  limiter max %.1f dB, active %.1f%%"%(meter.integrated_loudness(x),true_peak(x),-20*np.log10(gr.min()),100*(gr<.98).mean())); sp=act>.6
print("while speaking: voice %.1f LUFS, music %.1f, effects %.1f | without speech: music %.1f, effects %.1f"%tuple(meter.integrated_loudness(q) for q in (v[sp]*db(1.6),m2[sp],f2[sp],m2[~sp],f2[~sp])))
# how clearly does every effect stand out: its 60 ms level against voice+music at the same moment
L_=json.load(open("../work/sfx_v2_log.json")); bed=uniform_filter1d((v*db(1.6)+m2).mean(1)**2,S(.06)); ef=uniform_filter1d(f2.mean(1)**2,S(.06)); R=[]
for t,w,n,s0,lv in L_: i=S(t); k=slice(max(0,i-S(.05)),i+S(.10)); R.append((round(10*np.log10(ef[k].max()/bed[k].mean()+1e-9),1),t,w))
q=np.array([r[0] for r in R]); print("effect against voice+music, dB: p10 %.1f median %.1f p90 %.1f; hidden (<-14 dB): %s"%(*np.percentile(q,[10,50,90]),[r for r in R if r[0]<-14]))
