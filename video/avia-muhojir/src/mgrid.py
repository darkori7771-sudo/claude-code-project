"""beat grid (tempo, phase, downbeat) + per-bar energy map of a track"""
import sys,numpy as np,subprocess; from scipy.signal import stft
def load(f,sr=44100,ch=2): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-map','0:a:0','-ac',str(ch),'-ar',str(sr),'-f','f32le','-'],capture_output=True).stdout,np.float32).reshape(-1,ch).astype(np.float64)
def grid(f,b0):
    x=load(f).mean(1); hop=110; fr,t,Z=stft(x,44100,nperseg=1024,noverlap=1024-hop,boundary=None,padded=False); t=t; M=np.log1p(300*np.abs(Z)); d=np.maximum(M[:,2:]-M[:,:-2],0); lo=d[(fr>30)&(fr<160)].sum(0); hi=d[(fr>=1500)].sum(0); o=lo/lo.std()+hi/hi.std(); o-=np.convolve(o,np.ones(200)/200,'same'); o=np.maximum(o,0); T=(np.arange(len(o))*hop+512+hop)/44100; best=(-1,)
    for b in np.arange(b0-.35,b0+.351,.01):
        P=60/b; ph=(T/P)%1; H=np.bincount((ph*128).astype(int),o,128); H=np.convolve(np.r_[H,H,H],np.hanning(7),'same')[128:256]; k=H.argmax(); s=H.max()/H.mean()
        if s>best[0]: best=(s,b,k/128*P)
    s,b,ph=best; P=60/b; n=int((len(x)/44100-ph)/P); bt=ph+P*np.arange(n)
    # downbeat: harmonic change + bass onset strength per beat position
    C=np.zeros((12,n)); L=np.zeros(n); mg=np.abs(Z)
    pc=np.array([int(round(12*np.log2(q/440)))%12 if q>0 else 0 for q in fr]); sel=(fr>110)&(fr<1800)
    for i in range(n):
        a=np.searchsorted(t,bt[i]+.03); e=np.searchsorted(t,bt[i]+P*.95); q=mg[:,a:max(e,a+1)].mean(1); C[:,i]=np.bincount(pc[sel],q[sel],12); L[i]=lo[max(0,a-14):a+10].max()
    C/=np.linalg.norm(C,axis=0)+1e-9; nov=np.r_[0,1-(C[:,1:]*C[:,:-1]).sum(0)]; D=[nov[k::4].mean()/nov.mean()+.35*L[k::4].mean()/L.mean() for k in range(4)]; db=int(np.argmax(D)); return x,b,ph,db,[round(v,2) for v in D],round(s,2)
if __name__=='__main__':
    for a in sys.argv[1:]:
        f,b0=a.split('@'); x,b,ph,db,D,s=grid(f,float(b0)); P=60/b; t0=ph+db*P; 
        while t0-4*P>-.02: t0-=4*P
        nb=int((len(x)/44100-t0)/(4*P)); from scipy.signal import butter,sosfilt
        E=[]
        for lo,hi in ((35,120),(120,700),(700,4000),(4000,14000)): y=sosfilt(butter(4,[lo,hi],'band',fs=44100,output='sos'),x)**2; E.append([10*np.log10(y[int((t0+k*4*P)*44100) if t0+k*4*P>0 else 0:int((t0+(k+1)*4*P)*44100)].mean()+1e-9) for k in range(nb)])
        print(f"\n{f.split('/')[-1]} BPM {b:.2f} phase {ph*1000:.0f} ms downbeat idx {db} {D} sharp {s} first downbeat {t0:.3f}s bar {4*P:.4f}s bars {nb}"); 
        for n,e in zip(('sub','low','mid','hi '),E): print(n,' '.join(f'{v:4.0f}' for v in e))
