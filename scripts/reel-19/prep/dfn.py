# DeepFilterNet3 (ONNX graph + own DSP), applied with an attenuation limit so the voice keeps its natural air
import numpy as np, onnxruntime as ort, soundfile as sf, sys
SR,N,H=48000,960,480
aux=np.fromfile('models/dfn/deepfilter-auxiliary.bin',dtype='<f4')
fwd=aux[:481*32].reshape(481,32); inv=aux[481*32:2*481*32].reshape(32,481); win=aux[2*481*32:2*481*32+960]
def enhance(x,atten_db):
    L=len(x); x=np.concatenate([x,np.zeros(960*2+(-L)%H)]).astype(np.float64)
    pad=np.concatenate([np.zeros(H),x]); T=(len(pad)-N)//H+1
    idx=np.arange(N)[None]+H*np.arange(T)[:,None]
    S=np.fft.rfft(pad[idx]*win,axis=1)*(1.0/N)
    P=(np.abs(S)**2)@fwd; E=10*np.log10(P+1e-10)
    a=.99; st=np.linspace(-60,-90,32); fe=np.zeros((T,32)); us=np.linspace(.001,.0001,96); fs=np.zeros((T,96),complex)
    for t in range(T):
        st=E[t]*(1-a)+st*a; fe[t]=(E[t]-st)/40
        us=np.abs(S[t,:96])*(1-a)+us*a; fs[t]=S[t,:96]/np.sqrt(us)
    s=ort.InferenceSession('models/dfn/deepfilter.onnx',providers=['CPUExecutionProvider'])
    m,c=s.run(['erb_mask','df_coefs'],{'feat_erb':fe[None,None].astype(np.float32),'feat_spec':np.stack([fs.real,fs.imag])[None].astype(np.float32)})
    M=m[0,0]@inv; Y=S*M
    co=c[0,...,0]+1j*c[0,...,1]                # [5,T,96]
    Sp=np.pad(S[:,:96],((2,2),(0,0))); D=sum(Sp[o:o+T]*co[o] for o in range(5)); Y[:,:96]=D
    lim=10**(-atten_db/20); Y=S*lim+Y*(1-lim)
    y=np.fft.irfft(Y*N,n=N,axis=1)*win; out=np.zeros(len(pad)); 
    for t in range(T): out[t*H:t*H+N]+=y[t]
    return out[H:H+L]
if __name__=='__main__':
    x,sr=sf.read('work/orig_stereo.wav'); assert sr==SR
    m=x.mean(1)
    for at in (100,14):
        y=enhance(m,at); sf.write(f'work/voice_dfn{at}.wav',y,SR,subtype='FLOAT')
        q=[(0.05,0.60),(2.90,3.10),(10.04,10.30),(14.48,14.76),(20.3,20.55),(27.9,28.14),(32.0,32.34)]; sp=[(0.72,2.78),(5.6,9.9),(10.4,14.3),(24.0,27.7)]
        r=lambda v,S:10*np.log10(np.mean(np.concatenate([v[int(a*SR):int(b*SR)] for a,b in S])**2))
        print(at,'noise in/out',r(m,q).round(1),r(y,q).round(1),'speech in/out',r(m,sp).round(1),r(y,sp).round(1),'lag check',int(np.argmax(np.correlate(y[48000:48000+9600],m[48000-240:48000+9600-240+480][:9600+0],'same')))-4800)
