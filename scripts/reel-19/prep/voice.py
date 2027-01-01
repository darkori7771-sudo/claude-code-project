import numpy as np, soundfile as sf, scipy.signal as ss, pyloudnorm as pyln
SR=48000
def biq(kind,f,g=0,q=.707):
    A=10**(g/40); w=2*np.pi*f/SR; al=np.sin(w)/(2*q); c=np.cos(w)
    if kind=='peak': b=[1+al*A,-2*c,1-al*A]; a=[1+al/A,-2*c,1-al/A]
    if kind=='hs':
        s=2*np.sqrt(A)*al; b=[A*((A+1)+(A-1)*c+s),-2*A*((A-1)+(A+1)*c),A*((A+1)+(A-1)*c-s)]; a=[(A+1)-(A-1)*c+s,2*((A-1)-(A+1)*c),(A+1)-(A-1)*c-s]
    if kind=='ls':
        s=2*np.sqrt(A)*al; b=[A*((A+1)-(A-1)*c+s),2*A*((A-1)-(A+1)*c),A*((A+1)-(A-1)*c-s)]; a=[(A+1)+(A-1)*c+s,-2*((A-1)+(A+1)*c),(A+1)+(A-1)*c-s]
    b=np.array(b)/a[0]; a=np.array(a)/a[0]; return np.concatenate([b,a])[None]
def env(x,att,rel):
    ga,gr=np.exp(-1/(att*SR)),np.exp(-1/(rel*SR)); e=np.empty_like(x); v=0.
    for i,s in enumerate(np.abs(x)):
        v=ga*v+(1-ga)*s if s>v else gr*v+(1-gr)*s; e[i]=v
    return e
def comp(x,thr,ratio,knee=6,att=.006,rel=.12,key=None,maxgr=99):
    L=20*np.log10(env(x if key is None else key,att,rel)+1e-9); o=L-thr
    g=np.where(o<-knee/2,0,np.where(o>knee/2,o*(1-1/ratio),(1-1/ratio)*(o+knee/2)**2/(2*knee))); g=np.minimum(g,maxgr)
    return x*10**(-g/20),g
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from dfn import enhance
_m,_=sf.read('work/orig_stereo.wav'); x=enhance(_m.mean(1),20)
m,_=sf.read('work/orig_stereo.wav'); m=m.mean(1)
c=ss.correlate(x[48000:480000],m[48000:480000],'full',method='fft'); print('denoiser delay, samples:',int(np.argmax(c))-(432000-1))
y=ss.sosfilt(ss.butter(4,92,'high',fs=SR,output='sos'),x)
for f in (biq('peak',300,-2.2,.9),biq('peak',950,-1.0,1.0),biq('peak',3000,3.2,.7),biq('hs',5200,5.0,.7)): y=ss.sosfilt(f,y)
# soft downward expansion between phrases (max 7 dB), so pauses stay natural but quiet
_e=20*np.log10(env(y,.003,.09)+1e-9); _d=np.clip((-46-_e)*.9,0,7)
from scipy.ndimage import uniform_filter1d
y=y*10**(-uniform_filter1d(_d,960)/20)
# gentle level riding (phrase level), then compression, then de-essing
fast,g1=comp(y,-27,2.6,8,.005,.14); 
ess=ss.sosfilt(ss.butter(4,[5200,9500],'band',fs=SR,output='sos'),fast); _,ge=comp(ess,-36,4,6,.001,.05,key=ess,maxgr=7)
z=fast-ess*(1-10**(-ge/20))
M=pyln.Meter(SR); l=M.integrated_loudness(z); z*=10**((-16.0-l)/20)
print('compression: mean GR on speech %.1f dB, max %.1f ; de-ess max %.1f dB'%(g1[g1>0.5].mean(),g1.max(),ge.max()))
# soft limiter on voice peaks (look-ahead 3 ms)
def limit(v,ceil_db=-2.0,look=.003,rel=.08):
    c=10**(ceil_db/20); n=int(look*SR); need=np.minimum(1,c/np.maximum(np.abs(v),1e-9))
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    g=minimum_filter1d(need,2*n+1); k=np.exp(-1/(rel*SR)); o=np.empty_like(g); s=1.
    for i,t in enumerate(g): s=t if t<s else k*s+(1-k)*t; o[i]=s
    return v*uniform_filter1d(o,n)
z=limit(z,-2.5)
# breaths between phrases stay, but step back by 8 dB
ge2=np.zeros(len(z))
for a,b in [(0,.69),(2.83,3.13),(5.27,5.51),(10.02,10.33),(14.45,14.79),(17.67,17.97),(20.28,20.57),(23.63,23.96),(27.85,28.17),(29.05,29.28),(31.97,32.38),(34.02,40)]: ge2[int(a*SR):int(b*SR)]=8
ge2=uniform_filter1d(uniform_filter1d(ge2,1600),1600); z=z*10**(-ge2/20)
sf.write('work/voice_proc.wav',z,SR,subtype='FLOAT')
f,Pa=ss.welch(m[int(5.5*SR):int(20*SR)],SR,nperseg=4096); f,Pb=ss.welch(z[int(5.5*SR):int(20*SR)],SR,nperseg=4096)
ref=lambda P:10*np.log10(P[(f>200)&(f<800)].mean())
for a,b in [(80,160),(160,315),(315,630),(630,1250),(1250,2500),(2500,5000),(5000,10000),(10000,16000)]:
    k=(f>=a)&(f<b); print(f'{a}-{b}: before {10*np.log10(Pa[k].mean())-ref(Pa):6.1f}  after {10*np.log10(Pb[k].mean())-ref(Pb):6.1f}')
q=[(0.05,0.55),(2.90,3.08),(10.04,10.30),(14.48,14.76),(27.9,28.14),(32.0,32.34)]
r=lambda v:20*np.log10(np.sqrt(np.mean(np.concatenate([v[int(a*SR):int(b*SR)] for a,b in q])**2)))
print('LUFS',M.integrated_loudness(z).round(2),'peak',20*np.log10(np.abs(z).max()).round(2),'noise floor in pauses dBFS',r(z).round(1))
st=[20*np.log10(np.sqrt(np.mean(z[int(t*SR):int((t+1)*SR)]**2))+1e-9) for t in range(0,34)]; print('per-second level',np.round(st,1))
