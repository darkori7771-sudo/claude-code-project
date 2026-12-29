"""Cut a real, human-made track to the picture: bar-accurate edits, breath before each number, own ending. Output 48 kHz stereo."""
import sys,os,numpy as np,soundfile as sf,soxr; sys.path.insert(0,'/work/avia/tools'); from mgrid import load
from scipy.signal import butter,sosfiltfilt,fftconvolve
S='/work/avia/'; SR=48000; END=38.80; BPM=105.; Q=60/BPM
# file, own tempo, grid phase; parts = (video time, first bar, beats); hit = (video time, bar, gain dB, beats) layered final chord
T=dict(
 # Art East - Subtropic (tropical house, G major): opens on the first drop, own riser, second drop lands on the number, own ending on the end card
 D=dict(f='mus/hq/1378638.flac',bpm=105.,ph=-.001,parts=[(.012,16.25,16),(9.154857,24.25,4),(11.440571,40.5,5),(14.58,41.75,32),(33.32,49.75,7)],hit=[(37.32,57.5,1.5,6)]),
 # Sevennotes - Inspiration Ambient (corporate pop, D major)
 A=dict(f='mus/hq/1966611.flac',bpm=105.,ph=0.,parts=[(.012,19.75,21),(12.012,31,4),(14.58,32,32),(33.32,40,7)],hit=[(37.32,33,0,1.0),(37.32,24,5,4)]),
 # Sevennotes - Background Tech (airy electronic, C major, 100 -> 105 BPM)
 C=dict(f='mus/hq/1922535.flac',bpm=100.,ph=0.,parts=[(.012,23.75,21),(12.012,35,4),(14.58,36,32),(33.32,44,7)],hit=[(37.32,36,0,1.0),(37.32,60,4,6)]))
def ir(rt=1.7,n=2.4,seed=7):
    """soft plate: decaying stereo noise, darker towards the end"""
    g=np.random.default_rng(seed); t=np.arange(int(n*SR))/SR; x=g.normal(0,1,(len(t),2)); a=sosfiltfilt(butter(2,[180,7500],'band',fs=SR,output='sos'),x,axis=0); b=sosfiltfilt(butter(2,[180,2600],'band',fs=SR,output='sos'),x,axis=0); m=np.clip(t/.7,0,1)[:,None]; y=(a*(1-m)+b*m)*(10**(-3*t/rt))[:,None]*np.minimum(1,t/.012)[:,None]; return y/np.sqrt((y**2).sum(0))
def build(k,src=None,shift=0.):
    c=T[k]; x=load(src or S+c['f']); r=BPM/c['bpm']; y=soxr.resample(x,44100*r,SR,quality='VHQ'); bar=4*Q; ph=c['ph']/r+shift/r; N=int(END*SR); out=np.zeros((N+SR*3,2)); pre=int(.014*SR); xf=int(.005*SR); I=ir(); P=c['parts']
    def cut(b,beats,extra=0.): a=int(round((ph+b*bar)*SR))-pre; n=int(round((beats*Q+extra)*SR))+pre; pad=max(0,-a); z=y[max(a,0):max(a,0)+n-pad]; return np.r_[np.zeros((pad,2)),z,np.zeros((max(0,n-pad-len(z)),2))]
    for j,(v,b,n) in enumerate(P):
        nx=P[j+1][0] if j+1<len(P) else c['hit'][0][0]; end=v+n*Q; gap=nx-end; z=cut(b,n,-.009); fi=np.sin(np.linspace(0,np.pi/2,xf))**2; 
        if v>0: z[:xf]*=fi[:,None]
        s=int(round(v*SR))-pre; w=z.copy(); 
        if gap>.05:   # breath before the number: dry signal closes in 45 ms, its room keeps ringing
            f=int(.045*SR); e=int(round((n*Q-.012)*SR))+pre; w=w[:e]; w[-f:]*=np.cos(np.linspace(0,np.pi/2,f))[:,None]; tail=z[max(0,e-int(1.3*SR)):e]; R=np.stack([fftconvolve(tail[:,q],I[:,q]) for q in(0,1)],1)[len(tail)-f:]; lv=np.sqrt((tail[-int(.4*SR):]**2).mean())/(np.sqrt((R[:int(.25*SR)]**2).mean())+1e-9)*.42; R=R[:int((gap+.10)*SR)]*lv; R[-int(.10*SR):]*=np.linspace(1,0,int(.10*SR))[:,None]; R[:f]*=np.linspace(0,1,f)[:,None]; q=s+e-f; out[q:q+len(R)]+=R
        else: w[-xf:]*=np.cos(np.linspace(0,np.pi/2,xf))[:,None]**2
        a0=max(0,s); w=w[a0-s:]; out[a0:a0+len(w)]+=w
    for v,b,db,n in c['hit']:
        z=cut(b,n,.0); z[:xf]*=(np.sin(np.linspace(0,np.pi/2,xf))**2)[:,None]; g=10**(db/20); s=int(round(v*SR))-pre
        if n<=1.: f=int(.30*SR); z[-f:]*=np.cos(np.linspace(0,np.pi/2,f))[:,None]**2; R=np.stack([fftconvolve(z[:,q],I[:,q]) for q in(0,1)],1); lv=np.sqrt((z[:int(.4*SR)]**2).mean())/(np.sqrt((R[int(.1*SR):int(.5*SR)]**2).mean())+1e-9)*.38; out[s:s+len(R)][:]+=(R*lv*g)[:len(out)-s]
        out[s:s+len(z)]+=(z*g)[:len(out)-s]
    out=out[:N]; out/=np.abs(out).max()/.89; return out
if __name__=='__main__':
    for k in sys.argv[1:]: o=build(k); sf.write(S+f'work/audio/music/track_{k}.wav',o,SR,subtype='PCM_24'); e=[20*np.log10(np.sqrt((o[int(i*Q*2*SR):int((i+1)*Q*2*SR)]**2).mean())+1e-9) for i in range(int(END/(Q*2)))]; print(k,'peak',round(float(np.abs(o).max()),2),'half-bars dB',' '.join(f'{v:.0f}' for v in e))
