"""Final sound: cut voice on the same frames as the picture, duck the music under it, place the user's SFX on real events."""
import json, subprocess, sys, numpy as np, soundfile as sf, scipy.signal as ss, pyloudnorm as pyln
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from timeline import *
import scenes as sc, camera as cam
SR=48000; N=NF*800; M=pyln.Meter(SR)
SK=__import__('os').environ['SFX_ROOT']                  # folder of the sfx-kitobkhona skill
src,_=sf.read(f'{ROOT}/work/voice_proc.wav'); voice=np.zeros(N+2000); h=288
for j,s in enumerate(SEG):                       # identical in/out points as the video, 12 ms equal-gain joins
    a=int(round(s['src']*SR)); n=s['n']*800; o=s['out']*800; x=src[max(0,a-h):a+n+h].copy(); w=np.ones(len(x)); r=np.sin(np.linspace(0,np.pi/2,2*h))**2; w[:2*h]=r; w[-2*h:]=r[::-1]; x*=w; b=o-h
    if b<0: x=x[-b:]; b=0
    voice[b:b+len(x)]+=x
voice=voice[:N]; voice*=10**((-16-M.integrated_loudness(voice))/20)
import os; USER=f'{ROOT}/work/music_user.wav'; MUSIC,DUCK=-27.,-6.5
if os.path.exists(USER):                         # the author's own track, from its first downbeat: bar = 2.478 s, a new layer enters at 19.83 s = WhatsApp icon
    def peq(x,f,g,q):
        A=10**(g/40); w=2*np.pi*f/SR; al=np.sin(w)/(2*q); c=np.cos(w); b=np.array([1+al*A,-2*c,1-al*A]); d=np.array([1+al/A,-2*c,1-al/A]); return ss.lfilter(b/d[0],d/d[0],x,axis=0)
    bed,_=sf.read(USER); k=int(.059*SR); bed=bed[k:k+N]; bed=ss.sosfilt(ss.butter(2,35,'high',fs=SR,output='sos'),bed,axis=0)
    bed=peq(peq(bed,350,-2.5,.9),1900,-4,.8); bed*=10**((-20-M.integrated_loudness(bed))/20); bed[:240]*=np.linspace(0,1,240)[:,None]
    t=np.arange(N)/SR; f=np.clip((DUR-t)/.50,0,1); bed*=(f*f*(3-2*f))[:,None]; MUSIC,DUCK=-24.,-6.0
else: bed,_=sf.read(f'{ROOT}/work/music/bed.wav'); bed=bed[:N]; bed=np.pad(bed,((0,N-len(bed)),(0,0)))
# side-chain: music steps back as soon as he speaks and returns slowly
e=ss.sosfiltfilt(ss.butter(2,[180,4000],'band',fs=SR,output='sos'),voice); e=np.sqrt(np.convolve(e**2,np.ones(960)/960,'same')); act=np.clip((20*np.log10(e+1e-9)+40)/12,0,1)
act=np.concatenate([act[2400:],np.zeros(2400)])  # 50 ms look-ahead
g=np.empty(N); v=0.; ka,kr=np.exp(-1/(.05*SR)),np.exp(-1/(.38*SR))
for i,a in enumerate(act): k=ka if a>v else kr; v=k*v+(1-k)*a; g[i]=v
music=bed*(10**((MUSIC+20)/20)*10**(DUCK*g/20))[:,None]
CAT={i['id']:i for i in json.load(open(f'{SK}/catalog.json'))}; ANCH={'whoosh':'peak','impact':'peak'}
T=sc; CUES=[(.03,'30_bass_drop',-15),(sc.wt(2)+.06,'42_mid_pop',-20),(cam.T_IN[0]+.20,'32_whoosh_2',-12),(T.T_COL+.05,'10_click2',-20),(T.T_LAB+.04,'13_tap',-23),(T.T_D9+.05,'06_click',-20.5),
 (cam.T_OUT[0]+.30,'09_blur_in',-20),(T.T_WA+.09,'34_bubble_pop_up',-17),(T.T_SEND+.16,'send-swoosh',-16),(sc.wt(77)+.10,'44_high_tick',-23),(sc.wt(77)+.60,'45_high_tick_2',-24),(sc.wt(77)+1.10,'44_high_tick',-24),
 (sc.wt(85)+.05,'41_low_pop',-18),(sc.wt(85)+.39,'42_mid_pop',-18.5)]
def dec(p): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ac','2','-ar','48000','-'],capture_output=True).stdout,np.float32).reshape(-1,2).astype(float)
c=np.concatenate([[0],np.cumsum(voice**2)]); w=int(.4*SR); r=10*np.log10((c[w::w//4]-c[:-w:w//4][:len(c[w::w//4])])/w+1e-12); VL=float(np.percentile(r[r>-50],70))
fx=np.zeros((N+SR*3,2))
for t,i,db in CUES:
    q=CAT[i]; x=dec(f"{SK}/{q['file']}")*10**((VL+db-q['level'])/20); st=int(round((t-q[ANCH.get(q['group'],'onset')])*SR))
    if st<0: x=x[-st:]; st=0
    fx[st:st+len(x)]+=x; print(f'{t:6.2f}s {i} {db} dB')
fx=fx[:N]; mix=voice[:,None]+music+fx
def tp(x): return max(np.abs(ss.resample_poly(x[:,c],4,1)).max() for c in range(2))
def limit(x,ceil):
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    p=np.max([np.abs(ss.resample_poly(x[:,c],4,1)).reshape(-1,4).max(1)[:len(x)] for c in range(2)],0); need=np.minimum(1,ceil/np.maximum(p,1e-9)); n=192; m=minimum_filter1d(need,2*n+1); o=np.empty_like(m); k=np.exp(-1/(.09*SR)); s=1.
    for i,t in enumerate(m): s=t if t<s else k*s+(1-k)*t; o[i]=s
    return x*uniform_filter1d(o,n)[:,None],o
TARGET=-14.; gain=10**((TARGET-M.integrated_loudness(mix))/20)
for _ in range(3):
    y,gr=limit(mix*gain,10**(-1.4/20)); l=M.integrated_loudness(y); gain*=10**((TARGET-l)/20)
y[-480:]*=np.linspace(1,0,480)[:,None]
sf.write(f'{ROOT}/work/final_mix.wav',y,SR,subtype='PCM_24'); sf.write(f'{ROOT}/work/stem_voice.wav',voice*gain,SR,subtype='PCM_24'); sf.write(f'{ROOT}/work/stem_music.wav',music*gain,SR,subtype='PCM_24'); sf.write(f'{ROOT}/work/stem_fx.wav',fx*gain,SR,subtype='PCM_24')
print('LUFS %.2f  true peak %.2f dBTP  max limiter GR %.1f dB'%(M.integrated_loudness(y),20*np.log10(tp(y)),-20*np.log10(gr.min())))
L=lambda x:20*np.log10(np.sqrt(np.mean(x**2))+1e-9)
for t in range(0,33,2): a,b=t*SR,min(N,(t+2)*SR); print('%2d-%2ds voice %.1f music %.1f fx %.1f | mix %.1f'%(t,t+2,L(voice[a:b]*gain),L(music[a:b]*gain),L(fx[a:b]*gain),L(y[a:b])))
