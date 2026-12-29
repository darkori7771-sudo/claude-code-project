"""The customer's own two tracks cut to the picture: original tempo and pitch are kept, every join is on a beat, drops land on the numbers."""
import sys,numpy as np,soundfile as sf; sys.path.insert(0,'/work/avia/tools'); from marr2 import ir,S,SR,END; from scipy.signal import fftconvolve
# ph = attack time of beat 0; parts = (video time, first beat, beats); hit = (video time, beat, beats, gain dB, reverb)
T={'U1':dict(f='mus/user/u1.wav',bpm=96.8318,ph=.0690,parts=[(.012,129,15),(None,192,1),(None,249,7),(14.58,256,28),(None,254,2),(33.32,384,6)],hit=[(None,384,1,0.,True),(None,448,3,1.0,False)]),
   'U2':dict(f='mus/user/u2.wav',bpm=101.6399,ph=.1393,parts=[(.012,119.3224,16.6776),(None,64,8),(14.58,72,31.745),(33.32,120,7)],hit=[(None,128,1,0.,True),(None,192,2.3,4.,False)])}
def build(k):
    c=T[k]; y,sr=sf.read(S+c['f']); assert sr==SR; q=60/c['bpm']; N=int(END*SR); out=np.zeros((N+3*SR,2)); pre=int(.010*SR); xf=int(.005*SR); I=ir(); P=[]; v=0.
    for a,b,n in c['parts']: v=a if a is not None else v; P.append((v,b,n)); v+=n*q
    vend=v; fi=(np.sin(np.linspace(0,np.pi/2,xf))**2)[:,None]
    def cut(b,n,extra): a=int(round((c['ph']+b*q)*SR))-pre; L=int(round((n*q+extra)*SR))+pre; z=y[a:a+L]; return np.r_[z,np.zeros((L-len(z),2))]
    for j,(v,b,n) in enumerate(P):
        nx=P[j+1][0] if j+1<len(P) else vend; gap=nx-(v+n*q); z=cut(b,n,-.005 if gap<.03 else -.008); z[:xf]*=fi; s=int(round(v*SR))-pre
        if gap<.03: z[-xf:]*=1-fi
        else:   # stop before the number: dry sound closes, only its room rings on
            f=int(.040*SR); e=len(z); tail=z[-int(1.3*SR):].copy(); R=np.stack([fftconvolve(tail[:,m],I[:,m]) for m in(0,1)],1)[len(tail)-f:]; lv=np.sqrt((tail[-int(.4*SR):]**2).mean())/(np.sqrt((R[:int(.25*SR)]**2).mean())+1e-9)*.36; R=R[:int((gap+.10)*SR)]*lv; R[-int(.1*SR):]*=np.linspace(1,0,int(.1*SR))[:,None]; R[:f]*=np.linspace(0,1,f)[:,None]; z[-f:]*=np.cos(np.linspace(0,np.pi/2,f))[:,None]; out[s+e-f:s+e-f+len(R)]+=R
        a0=max(0,-s); out[s+a0:s+len(z)]+=z[a0:]
    for v,b,n,db,rv in c['hit']:
        v=vend if v is None else v; z=cut(b,n,0.); z[:xf]*=fi; g=10**(db/20); s=int(round(v*SR))-pre
        if rv: f=int(.32*SR); z[-f:]*=(np.cos(np.linspace(0,np.pi/2,f))**2)[:,None]; R=np.stack([fftconvolve(z[:,m],I[:,m]) for m in(0,1)],1); lv=np.sqrt((z[:int(.4*SR)]**2).mean())/(np.sqrt((R[int(.1*SR):int(.5*SR)]**2).mean())+1e-9)*.36; out[s:s+len(R)]+=(R*lv*g)[:len(out)-s]
        out[s:s+len(z)]+=(z*g)[:len(out)-s]
    out=out[:N]; return out/np.abs(out).max()*.89,P,vend
if __name__=='__main__':
    for k in sys.argv[1:]:
        o,P,ve=build(k); sf.write(S+f'work/audio/music/track_{k}.wav',o,SR,subtype='PCM_24'); q=60/T[k]['bpm']; print(k,'parts',[(round(v,3),b,n,'ends',round(v+n*q,3)) for v,b,n in P],'final hit',round(ve,3)); m=o.mean(1)
        def st(t): a=int(t*SR); d=np.abs(np.diff(m[max(0,a-960):a+960])); return round(float(d.max()),2)
        print('   peak step at cuts',[(round(v,2),st(v)) for v,_,_ in P]+[(round(ve,2),st(ve))],'typical beats',[st(P[0][0]+i*q) for i in (2,3,4,6)],'| gap level dB',[round(20*np.log10(np.sqrt((m[int((t-.12)*SR):int((t-.02)*SR)]**2).mean())+1e-6)) for t in (14.58,33.32)],'groove',round(20*np.log10(np.sqrt((m[15*SR:20*SR]**2).mean()))))
