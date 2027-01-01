"""Original instrumental bed written for this cut (104-ish BPM, 14 bars = length of the reel), rendered with FluidSynth."""
import mido, subprocess, numpy as np, soundfile as sf, sys
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from timeline import *
BARS=14; BPM=BARS*4*60/DUR; TPB=480; BT=60/BPM
SF2='/usr/share/sounds/sf2/FluidR3_GM.sf2'; rng=np.random.default_rng(11)
# progression in D major, warm and calm: Bm7 - Gmaj7 - D(add9) - Asus4 ...; ends on the tonic
CH=[('Bm7',[47,54,57,62,66]),('Gmaj9',[43,54,57,59,66]),('Dadd9',[50,54,57,64,66]),('Asus4',[45,52,57,62,64]),
    ('Bm7',[47,54,57,62,66]),('Gmaj9',[43,54,57,59,66]),('Dadd9',[50,54,57,64,66]),('A/C#',[49,52,57,61,64]),
    ('Gmaj9',[43,54,57,59,66]),('Dadd9',[50,54,57,64,66]),('Em9',[40,55,59,62,66]),('Asus4',[45,52,57,62,64]),
    ('Gmaj9',[43,54,57,59,66]),('Dadd9',[38,54,57,62,64,69])]
# pluck motif: (beat, chord tone index, octave)
MOT=[[(0,4,12),(1.5,3,12),(2.5,2,12)],[(0.5,4,12),(1.5,2,12),(3,3,12)],[(0,3,12),(1,4,12),(2.5,2,12),(3.5,3,12)],[(0.5,3,12),(2,4,12),(3,2,12)]]
def track(events,prog,ch,out,gain=.7,cc=()):
    m=mido.MidiFile(ticks_per_beat=TPB); t=mido.MidiTrack(); m.tracks.append(t); t.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(BPM))); t.append(mido.Message('program_change',program=prog,channel=ch))
    for c,v in cc: t.append(mido.Message('control_change',control=c,value=v,channel=ch))
    ev=[]
    for b,d,n,v in events: ev+= [(b,1,n,v),(b+d,0,n,0)]
    last=0
    for b,on,n,v in sorted(ev,key=lambda e:(e[0],e[1])): tk=int(round(b*TPB)); t.append(mido.Message('note_on' if on else 'note_off',note=int(n),velocity=int(v),time=max(0,tk-last),channel=ch)); last=max(last,tk)
    mid=out.replace('.wav','.mid'); m.save(mid); subprocess.run(['fluidsynth','-ni','-q','-g',str(gain),'-r','48000','-O','float','-T','wav','-o','synth.reverb.active=1','-o','synth.reverb.room-size=0.62','-o','synth.reverb.level=0.55','-o','synth.reverb.damp=0.35','-o','synth.chorus.active=1','-F',out,SF2,mid],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
h=lambda s=.012: float(rng.normal(0,s))               # human timing
pad=[];keys=[];pl=[];bass=[];perc=[];gtr=[]; ARP=[1,3,2,4,3,2,4,3]
for b,(n,c) in enumerate(CH):
    o=b*4; last=b==BARS-1
    pad+=[(o,4.05,p,46) for p in c[1:4]]
    if b>=0: keys+=[(o+h()+.02*i,3.6 if last else 2.6,p,50-3*i) for i,p in enumerate(c[1:])]
    if not last and b%2==1: keys+=[(o+2.5+h(),1.2,p,34) for p in c[2:4]]
    if 1<=b<BARS-1: pl+=[(o+x+h(),.9,min(c[min(i,len(c)-1)]+oc,90),44+6*(x==0)) for x,i,oc in MOT[b%4]]
    if last: pl+=[(o,2.5,74,48),(o+.5,2.5,78,42),(o+1,3,81,38)]
    if 1<=b<BARS-1: gtr+=[(o+k/2+h(.010),1.1,c[min(ARP[k],len(c)-1)]+12*(c[min(ARP[k],len(c)-1)]<60),40+8*(k%4==0)+int(rng.integers(-3,4))) for k in range(8)]
    if last: gtr+=[(o+.12*i,3.4,p,40) for i,p in enumerate((62,66,69,74))]
    if b>=2: bass+=[(o+h(),1.8 if not last else 3.8,c[0]-12 if c[0]>=45 else c[0],60)]+([] if last else [(o+2.5+h(),1.2,(c[0]-12 if c[0]>=45 else c[0]),48)])
    if 2<=b<BARS-1:
        perc+=[(o+k,.2,36,44) for k in (0,2.5)]+[(o+k+h(.008),.2,37,26) for k in (1,3)]+[(o+k/2+h(.008),.1,70,20 if k%2 else 29) for k in range(8)]
D=f'{ROOT}/work/music'; import os; os.makedirs(D,exist_ok=True)
track(pad,89,0,f'{D}/pad.wav'); track(keys,4,1,f'{D}/keys.wav'); track(pl,12,2,f'{D}/pluck.wav'); track(bass,33,3,f'{D}/bass.wav'); track(perc,0,9,f'{D}/perc.wav'); track(gtr,24,4,f'{D}/gtr.wav')
import scipy.signal as ss, pyloudnorm as pyln
N=int(round(DUR*48000)); M=pyln.Meter(48000); mix=np.zeros((N,2))
def flt(x,hp=None,lp=None):
    if hp: x=ss.sosfilt(ss.butter(2,hp,'high',fs=48000,output='sos'),x,axis=0)
    if lp: x=ss.sosfilt(ss.butter(2,lp,'low',fs=48000,output='sos'),x,axis=0)
    return x
for n,lu,hp,lp in (('pad',-25,170,5200),('keys',-23.5,150,6500),('pluck',-24.5,300,9500),('gtr',-23.5,260,9500),('bass',-27.5,38,900),('perc',-30.5,60,11000)):
    x,_=sf.read(f'{D}/{n}.wav'); x=flt(x,hp,lp); y=np.zeros((N,2)); k=min(N,len(x)); y[:k]=x[:k]; l=M.integrated_loudness(y); y*=10**((lu-l)/20); mix+=y; print(n,'raw LUFS %.1f'%l,'len %.2f'%(len(x)/48000))
# leave room for the voice, soft glue, gentle entry and a clean final ring-out
def peq(x,f,g,q):
    A=10**(g/40); w=2*np.pi*f/48000; al=np.sin(w)/(2*q); c=np.cos(w); b=np.array([1+al*A,-2*c,1-al*A]); a=np.array([1+al/A,-2*c,1-al/A]); return ss.lfilter(b/a[0],a/a[0],x,axis=0)
mix=peq(mix,1900,-1.5,.8); mix=peq(mix,4200,3.5,.7); mix=peq(mix,350,-2,.9); mix=np.tanh(mix*1.2)/1.2
t=np.arange(N)/48000; mix*=np.clip(t/.25,0,1)[:,None]; f=np.clip((DUR-t)/.55,0,1)[:,None]; mix*=f*f*(3-2*f)
mix*=10**((-20-M.integrated_loudness(mix))/20); sf.write(f'{D}/bed.wav',mix,48000,subtype='FLOAT'); print('BPM %.2f bar %.3f s'%(BPM,BT*4),'peak %.1f dB'%(20*np.log10(abs(mix).max())))
