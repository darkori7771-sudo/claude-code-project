"""bar-accurate re-arrangement of the generated track to the picture"""
import sys; sys.path.insert(0,'/work/avia/tools')
from dsp import *; from scipy.signal import stft
S='/work/avia'; src=sys.argv[1] if len(sys.argv)>1 else 'A11'; x=load(S+f'/work/audio/music/{src}.wav'); m=x.mean(1)
# precise kick onsets
lo=filt(st(m),'band',(38,110))[:,0]; e=np.sqrt(np.maximum(uniform_filter1d(lo**2,int(.006*SR)),0)); d=np.maximum(np.gradient(gaussian_filter1d(e,.002*SR)),0); d/=d.max(); pk=[]; i=0
from scipy.signal import find_peaks
p,_=find_peaks(d,height=.12,distance=int(.40*SR)); p=p/SR
def fit(p):
    best=(9,)
    for bpm in np.arange(103.5,106.5,.02):
        per=60/bpm; ph=np.angle(np.exp(2j*np.pi*p/per).mean())/(2*np.pi)*per; r=(p-ph+per/2)%per-per/2; s=np.median(np.abs(r)); best=min(best,(s,bpm,ph))
    return best
s,bpm,ph=fit(p[(p>1)&(p<36)]); per=60/bpm; print('bpm',round(bpm,2),'phase',round(ph%per,3),'median error ms',round(s*1000,1),'kicks',len(p))
def beat(t): k=round((t-ph)/per); return ph+k*per
D=beat(18.29); O=beat(36.57); print('drop',round(D,3),'outro',round(O,3))
# last chord onset after 40 s
hi=np.sqrt(np.maximum(uniform_filter1d(filt(st(m),"high",300)[:,0]**2,int(.01*SR)),0)); g=np.maximum(np.gradient(gaussian_filter1d(hi,.004*SR)),0); a,b=int(40.2*SR),int(41.6*SR); C=(a+g[a:b].argmax())/SR; print('last chord',round(C,3))
# original airy bell motif written on the track's own harmony (D | Bm | G | A, D major)
HZ=dict(A4=440.,B4=493.88,D5=587.33,E5=659.26,Fs5=739.99,A5=880.,B5=987.77,Cs6=1108.73,D6=1174.66,E6=1318.51,Fs6=1479.98,A6=1760.)
def bell(f,v,dur=1.5):
    n=int(dur*SR); t=np.arange(n)/SR; y=np.zeros((n,2))
    for c,dt in((0,.9977),(1,1.0023)):
        for h,a,d in((1,1.,3.1),(2.001,.34,5.2),(3.004,.13,8.),(4.21,.055,13.),(.5,.10,3.6)): y[:,c]+=a*np.sin(2*np.pi*f*dt*h*t)*np.exp(-t*d)
    ns=np.random.default_rng(int(f)).normal(size=(n,2))*np.exp(-t*90)[:,None]*.05; y=(y+filt(ns,'high',3500))*np.minimum(1,t/.0035)[:,None]*np.minimum(1,(dur-t)/.05)[:,None]; return y*v
MOT={'D':['A5 - D6 - E6 - Fs6 A5','- Fs6 - E6 D6 - A5 -'],'Bm':['B5 - D6 - Fs6 - E6 D6','- B5 - D6 - Fs6 - -'],'G':['D6 - B5 - A5 - B5 D6','- D6 - E6 - D6 B5 -'],'A':['E6 - Cs6 - A5 - Cs6 E6','- E6 - Fs6 E6 - Cs6 -']}
PROG={-7:('D',1),-6:('D',0),-5:('D',1),-4:('G',0),-3:('G',1),-2:('A',0),-1:('A',1),0:('D',0),1:('D',1),2:('Bm',0),3:('Bm',1),4:('G',0),5:('G',1),6:('A',0),7:('A',1)}
bl=np.zeros((len(x)+3*SR,2)); BAR=4*per
for k,(ch,h) in PROG.items():
    for j,nt in enumerate(MOT[ch][h].split()):
        if nt=='-' : continue
        if k<0 and j%4==1: continue
        v=(.80 if k<0 else 1.)*(1. if j%4==0 else .72); t0=D+k*BAR+j*per/2; 
        if t0<0: continue
        y=bell(HZ[nt],v); i=int(t0*SR); bl[i:i+len(y)]+=y[:max(0,len(bl)-i)]
for j,nt in enumerate(('D5','A5','D6','Fs6','A6')): y=bell(HZ[nt],1.0-.08*j,2.4); i=int((C+.02+.105*j)*SR); bl[i:i+len(y)]+=y[:len(bl)-i]
dl=int(per*.75*SR); w=bl.copy(); q=bl.copy()
for r in range(1,5): q=np.roll(q,dl,0)[:,::-1]*.40; q[:dl]=0; w+=q*np.array([1.,.55]) if r%2 else q*np.array([.55,1.])
w=reverb(filt(w,'high',420),2.4,.42,.03,3,9000)[:len(x)]; mr=np.sqrt((filt(x[int(18.5*SR):int(36*SR)],'band',(400,4000))**2).mean()); wr=np.sqrt((w[int(18.5*SR):int(36*SR)]**2).mean()); x=x+w*(mr/wr)*lin(-3.5)
N=int(38.8*SR); o=np.zeros((N,2)); T1=14.585; T2=33.325; TE=37.09
def seg(t0,t1,m0,fi=.004,fo=.02):
    n=int((t1-t0)*SR); y=x[int(m0*SR):int(m0*SR)+n].copy(); a_,b_=int(fi*SR),int(fo*SR); y[:a_]*=np.sin(np.linspace(0,np.pi/2,a_))[:,None]; y[-b_:]*=np.cos(np.linspace(0,np.pi/2,b_))[:,None]; s=int(t0*SR); y=y[:max(0,N-s)]; o[s:s+len(y)]+=y
seg(0,14.20,D-T1,.012,.10); seg(T1-.006,32.98,D-.006,.004,.22)
m3=beat(33.143); seg(T2-.006,TE+.02,m3-.006,.004,.05); print('seg3 outro lands at',round(T2+(O-m3),3)); seg(TE-.004,38.8,C-.004,.003,.35)
# tone: open the top end, clear the mud, keep subs mono
from pedalboard import Pedalboard, HighShelfFilter, PeakFilter, HighpassFilter, Compressor
o=Pedalboard([HighpassFilter(32),PeakFilter(230,-2.6,.8),PeakFilter(700,-1.8,.8),PeakFilter(2600,3.0,.7),HighShelfFilter(5200,8.0,.7),Compressor(-16,1.8,18,140)])(o.T.astype(np.float32),SR).T.astype(np.float64)
ls=filt(o,'low',130); o=o-ls+ls.mean(1,keepdims=True); mid=o.mean(1,keepdims=True); sd=(o-o[:,::-1])/2; o=mid+sd*1.22; o/=max(1,np.abs(o).max()/.98); sf.write(S+'/work/audio/music/final.wav',o,SR,subtype='PCM_24')
