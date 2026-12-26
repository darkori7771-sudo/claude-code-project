# Soundtrack of version 2: a CC0 hip-hop instrumental (exactly 100 BPM: one beat = 18 video frames), cut on its own beat grid.
# Every edit sits on a beat; the drops land on 115-FZ, "+50 %" and "БЕПУЛ"; nothing is stretched or pitched.
import numpy as np, soundfile as sf
from scipy.signal import resample_poly, butter, sosfiltfilt
import pyloudnorm as pyln
SR=48000; x,sr=sf.read("../work/music/full_246_1.flac"); assert sr==44100; x=resample_poly(x,160,147,axis=0); db=lambda g:10**(g/20)
BEAT=.6; T=lambda k: .3583+BEAT*k                       # time of beat k in the source; bar lines: k = 15 + 4n
f=lambda n:n/30; DUR=2414/30+.4; out=np.zeros((int(DUR*SR),2)); PRE=.012; XF=.010
def seg(v0,v1,s0,g=0.,fin=None,fout=None):
    """video v0..v1 <- source from s0; the cut is 12 ms ahead of the beat, 10 ms equal-power joins unless a fade is given"""
    a=int(round((v0-PRE)*SR)); n=int(round((v1-v0)*SR)); b=int(round((s0-PRE)*SR)); fi=int((fin or XF)*SR); fo=int((fout or XF)*SR); y=x[b:b+n+fo].copy()*db(g); y[:fi]*=np.sin(np.linspace(0,np.pi/2,fi))[:,None]; y[-fo:]*=np.cos(np.linspace(0,np.pi/2,fo))[:,None]
    if a<0: y=y[-a:]; a=0
    m=min(len(y),len(out)-a); out[a:a+m]+=y[:m]
drop=f(211); UP=8.5
seg(0,drop-4.8,T(3),UP,fin=.004); seg(drop-4.8,drop-.155,T(7),UP,fout=.018)             # intro: guitar sample alone, 0.15 s of silence before the cut
seg(drop,drop+9.6,T(15))                                                                  # 115-FZ: full beat, 4 bars
seg(drop+9.6,f(859),T(143))                                                               # the letter: bass + claps only, room for the voice-over, 5 bars
seg(f(859),38.66,T(207-18),fout=.05)                                                      # 2027: build and the producer's own break ...
seg(f(1178),f(1178)+3.6,T(207))                                                           # ... drop on +50 %
seg(f(1178)+3.6,62.125,T(271+2),fout=.020)                                                # services, route: brighter section with the lead
seg(f(1870),f(1870)+15.6,T(335))                                                          # БЕПУЛ after 0.2 s of silence: the fullest section
seg(f(1870)+15.6,DUR-.02,T(399),7.5,fout=1.15)                                            # final card: the guitar sample rings out
hp=butter(2,30/(SR/2),"highpass",output="sos"); out=sosfiltfilt(hp,out,axis=0)
L=pyln.Meter(SR).integrated_loudness(out); out*=db(-14-L); pk=np.abs(out).max(); print("source LUFS %.1f -> -14, peak %.2f"%(L,pk))
if pk>.98: m=np.abs(out); out=np.where(m>.8,np.sign(out)*(.8+.18*np.tanh((m-.8)/.18)),out)
sf.write("../work/music_v2.wav",out.astype(np.float32),SR,subtype="FLOAT")
e=lambda a,b:20*np.log10(np.sqrt((out[int(a*SR):int(b*SR)]**2).mean())+1e-9)
print("levels:",{n:round(e(a,b),1) for n,a,b in (("intro",.3,6.8),("gap1",6.9,7.01),("115",7.1,16.5),("letter",16.8,28.5),("build",28.8,36),("break",36.6,38.5),("gap2",38.8,39.2),("+50",39.3,42.6),("services",43,48),("route",49,58),("gap3",62.16,62.31),("bepul",62.4,68),("docs",69,77),("end",78,80))})
