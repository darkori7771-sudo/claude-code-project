# Voice clean-up + level riding + cut; user's music with ducking; effects cut straight from the user's zip
import sys; sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import numpy as np,soundfile as sf,subprocess,pyloudnorm as pyln
from scipy.signal import butter,sosfilt,sosfiltfilt,lfilter,resample_poly
from scipy.ndimage import gaussian_filter1d,maximum_filter1d
from dfn import enhance
from timeline import *
SR=48000; R=__import__("os").environ.get("REEL_DIR",".")+"/"; M=pyln.Meter(SR); L_OUT=N*SR//FPS
db=lambda v:20*np.log10(np.maximum(v,1e-9)); lin=lambda d:10**(np.asarray(d)/20)
def biquad(kind,f,g=0,q=.8):
    A=10**(g/40); w=2*np.pi*f/SR; c,s=np.cos(w),np.sin(w); al=s/(2*q)
    if kind=="peak": b=[1+al*A,-2*c,1-al*A]; a=[1+al/A,-2*c,1-al/A]
    if kind=="hs": r=2*np.sqrt(A)*al; b=[A*((A+1)+(A-1)*c+r),-2*A*((A-1)+(A+1)*c),A*((A+1)+(A-1)*c-r)]; a=[(A+1)-(A-1)*c+r,2*((A-1)-(A+1)*c),(A+1)-(A-1)*c-r]
    return np.array(b)/a[0],np.array(a)/a[0]
def env_follow(x_db,att,rel,step):
    y=np.empty_like(x_db); s=x_db[0]; a,r=np.exp(-step/att),np.exp(-step/rel)
    for i,v in enumerate(x_db): k=a if v>s else r; s=k*s+(1-k)*v; y[i]=s
    return y
def rms_db(x,b): n=len(x)//b; return db(np.sqrt((x[:n*b].reshape(n,b)**2).mean(1)))
def up(g,b,n): t=(np.arange(len(g))+.5)*b; return np.interp(np.arange(n),t,g)
def comp(x,thr,ratio,att,rel,knee=6):
    b=48; e=env_follow(rms_db(x,b),att,rel,b/SR); o=e-thr; gr=np.where(o<-knee/2,0,np.where(o>knee/2,o*(1-1/ratio),(o+knee/2)**2/(2*knee)*(1-1/ratio))); return x*lin(-up(gr,b,len(x))),gr
PH=[(0.18,2.17),(2.63,7.24),(7.54,11.94),(12.31,15.03),(15.37,19.35),(19.77,20.8),(21.05,22.99),(23.05,25.54),(25.83,28.65),(28.97,30.31),(31.16,33.75),(34.18,37.93),(38.22,40.19),(40.49,43.6),(43.89,46.7),(49.17,50.42),(50.64,54.25),(54.51,55.83),(56.16,57.99)]
def voice():
    x,_=sf.read(R+"work/a48k.wav",dtype="float32"); x=x.mean(1); v=enhance(x,0,atten_db=24).astype(np.float64)
    v=sosfilt(butter(4,78,"highpass",fs=SR,output="sos"),v)
    for k,f,g,q in (("peak",290,-2.2,.9),("peak",2700,2.8,.75),("peak",4600,1.5,.9),("hs",8500,2.4,.7)): b,a=biquad(k,f,g,q); v=lfilter(b,a,v)
    # phrase-level riding
    g=np.zeros(len(v)//480+1); Ls=[M.integrated_loudness(np.tile(v[int(p*SR):int(q*SR)],4)) for p,q in PH]; T=np.median(Ls); ride=[float(np.clip((T-l)*.58,-5,5)) for l in Ls]
    edges=[(p,q,r) for (p,q),r in zip(PH,ride)]; t=np.arange(len(g))/100
    g=np.interp(t,[v_ for p,q,_ in edges for v_ in (p-.06,q+.06)],[r for _,_,r in edges for _ in (0,1)]); g=gaussian_filter1d(g,4); v=v*lin(up(g,480,len(v)))
    v,g1=comp(v,-25,1.8,.015,.20); v,g2=comp(v,-19,2.2,.005,.08)
    # de-esser
    s=sosfiltfilt(butter(3,[5200,9500],"bandpass",fs=SR,output="sos"),v); e=env_follow(rms_db(s,48),.002,.05,.001); full=env_follow(rms_db(v,48),.01,.12,.001); r=np.clip(e-(full-13),0,7)*.7; v=v-s*(1-lin(-up(r,48,len(v))))
    print("phrase LUFS before",np.round(Ls,1)); print("ride dB",np.round(ride,1),"| comp GR p95",np.percentile(g1,95).round(1),np.percentile(g2,95).round(1))
    o=np.zeros(L_OUT+SR); f=int(.006*SR); pos=0
    for a,b,t in EDL:
        i0,i1=a*SR//FPS,b*SR//FPS; s0,s1=max(0,i0-f),min(len(v),i1+f); seg=v[s0:s1].copy(); d0=i0-s0
        if d0: seg[:2*f]*=np.linspace(0,1,2*f)
        else: seg[:2*f]*=np.linspace(0,1,2*f)
        if t!="Q": seg[-2*f:]*=np.linspace(1,0,2*f)
        else: z=int(.07*SR); seg[-z:]*=np.linspace(1,0,z)**1.5
        at=pos-d0
        if at<0: seg=seg[-at:]; seg[:480]*=np.linspace(0,1,480); at=0
        o[at:at+len(seg)]+=seg; pos+=i1-i0
    o=o[:L_OUT]; return o*lin(-15.6-M.integrated_loudness(o))
def speech_activity(v):
    e=rms_db(v,480); a=(maximum_filter1d(e,9)>-38).astype(float); return a
DROP_OUT=START["N"]/FPS
def find_drop(m,a,b):
    "first strong kick after the breakdown"
    lo=sosfiltfilt(butter(3,[40,110],"bandpass",fs=SR,output="sos"),m.mean(1)[int((a-1)*SR):int((b+1)*SR)])[SR:-SR]; e=rms_db(lo,240); ref=np.percentile(e,97); i=int(np.argmax(e>ref-5)); return a+i*240/SR
def music(v):
    m,_=sf.read(R+"work/music48.wav",dtype="float64"); d=find_drop(m,157.5,159.5); s=d-DROP_OUT; print("music drop at",round(d,3),"-> music starts at",round(s,3))
    y=m[int(s*SR):int(s*SR)+L_OUT].copy()
    b,a=biquad("peak",2200,-4.0,.6); y=lfilter(b,a,y,axis=0); y=sosfilt(butter(2,45,"highpass",fs=SR,output="sos"),y,axis=0)
    y*=lin(-30.6-M.integrated_loudness(y[:int(38*SR)]))           # bed level under speech
    act=env_follow(speech_activity(v)*6.0,.09,.45,.01); g=6.0-act # up to +6 dB when nobody speaks
    t=np.arange(len(g))/100; au=np.zeros(len(g))
    def seg(x0,x1,d,f=.5): return d*np.clip((t-x0)/f,0,1)*np.clip((x1-t)/f,0,1)
    th0,th1=o(25.6),o(28.8); au+=seg(th0,th1,-3.5,.6)              # softer on the words of thanks
    lou=env_follow(np.interp(t,np.arange(0,L_OUT/SR,.5),[0]*len(np.arange(0,L_OUT/SR,.5))),.1,.1,.01)
    sec=DROP_OUT; au+=np.where(t>sec,-3.0,0)+np.where(t<1.45,-2.0,0)  # drum sections are louder by themselves
    au+=seg(o(56.0),60,-1.5,.5)
    au+=6.5*np.clip((t-o(57.98))/.30,0,1)                         # the track breathes out after the last word
    end=L_OUT/SR; fo=np.clip((end-.02-t)/.75,0,1)**1.2; fi=np.clip(t/.05,0,1)
    return y*(lin(up(gaussian_filter1d(g+au,6),480,len(y)))*up(fo*fi,480,len(y)))[:,None]
# effect name: (file, start, length) -- positions inside the user's own zip
LIB={"woosh":("reference_1",14.75,1.13),"whoosh2":("reference_3",1.94,.58),"inertia":("reference_2",5.17,1.58),"shine":("reference_2",4.12,1.02),"sparkle":("reference_4",6.27,1.11),"open":("reference_4",4.92,.48),"pop":("reference_4",.27,.33),"counter":("reference_4",1.62,1.02),"bass":("reference_3",.04,.66),"thump":("reference_7",6.20,.26),"tick":("reference_7",7.88,.225),"gear":("reference_2",1.93,.765)}
def sfx(name):
    f,a,l=LIB[name]; x,sr=sf.read(R+f"src/sfx_zip/{f}.wav",dtype="float64"); x=x[int(a*sr):int((a+l)*sr)]; x=resample_poly(x,160,147,axis=0); n=int(.004*SR); x[:n]*=np.linspace(0,1,n)[:,None]; q=int(.04*SR); x[-q:]*=np.linspace(1,0,q)[:,None]
    e=np.sqrt((x**2).mean(1)); w=int(.05*SR); r=np.convolve(e**2,np.ones(w)/w,"same")**.5; return x/r.max(),int(np.argmax(r))/SR
CUES=[  # (time of the visual event, effect, level vs voice dB)
 (o(1.24)+.10,"bass",-12),(o(3.42)+.16,"woosh",-15),(o(7.40)+.30,"whoosh2",-19),(o(12.16)+.36,"inertia",-19),(o(13.66)+.10,"shine",-16),
 (o(16.02)+.30,"open",-14),(o(18.58)+.05,"sparkle",-15),(START["I"]/FPS-.12,"whoosh2",-20),(START["I"]/FPS+.50,"counter",-19),(o(36.14)+.05,"thump",-12),(o(36.14)+.12,"shine",-18),(o(44.42)+.10,"bass",-13)]
def effects(vr):
    y=np.zeros((L_OUT+3*SR,2))
    for t,n,d in CUES:
        x,pk=sfx(n); i=max(0,int((t-pk)*SR)); off=max(0,-int((t-pk)*SR)); s=x[off:]*lin(vr+d); y[i:i+len(s)]+=s
    return y[:L_OUT]
def limiter(x,ceil=-1.3):
    u=resample_poly(x,4,1,axis=0); p=np.abs(u).max(1); p=p[:len(p)//4*4].reshape(-1,4).max(1); c=lin(ceil); need=np.minimum(1,c/np.maximum(p,1e-9)); la=int(.004*SR)
    g=-maximum_filter1d(-need,2*la+1); g=np.minimum(g,1); 
    e=np.empty(len(g)); s=1.; r=np.exp(-1/(.09*SR))
    for i,v in enumerate(g): s=v if v<s else s*r+v*(1-r); e[i]=s
    e=np.convolve(np.pad(e,(la//2,la-la//2-1),"edge"),np.ones(la)/la,"valid"); e=np.minimum(e,g*1.0+1e-3); print("limiter max GR dB",round(float(-db(e.min())),2)); return x[:len(e)]*e[:,None]
if __name__=="__main__":
    v=voice(); vr=float(np.percentile(rms_db(v,4800),80)); print("voice RMS p80",round(vr,1)); mu=music(v); fx=effects(vr)
    st=np.repeat(v[:,None],2,1); mix=st+mu+fx; g=-14.2-M.integrated_loudness(mix); mix=limiter(mix*lin(g)); g2=-14.0-M.integrated_loudness(mix); mix=mix*lin(min(g2,.3))
    for n,y in (("voice",st*lin(g)),("music",mu*lin(g)),("sfx",fx*lin(g)),("mix",mix)): sf.write(R+f"work/out_{n}.wav",y,SR,subtype="PCM_24")
    tp=db(np.abs(resample_poly(mix,4,1,axis=0)).max()); print("MIX LUFS",round(M.integrated_loudness(mix),2),"true peak",round(float(tp),2),"| voice",round(M.integrated_loudness(st*lin(g)),2),"music",round(M.integrated_loudness(mu*lin(g)),2))
