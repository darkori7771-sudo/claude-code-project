# DeepFilterNet3 inference in numpy around the ONNX graph (STFT, features, ERB gains, deep filtering, synthesis)
import glob,numpy as np,onnxruntime as ort
D=glob.glob(__import__("os").environ.get("REEL_DIR",".")+"/models/hf/hub/models--soniqo--DeepFilterNet3-ONNX/snapshots/*")[0]
aux=np.fromfile(D+"/deepfilter-auxiliary.bin","<f4"); FB=aux[:481*32].reshape(481,32); IFB=aux[481*32:2*481*32].reshape(32,481); WIN=aux[2*481*32:]
S=ort.InferenceSession(D+"/deepfilter.onnx",providers=["CPUExecutionProvider"])
H,N=480,960
def enhance(x,shift=0,atten_db=None):
    x=np.asarray(x,np.float32); L=len(x); y=np.concatenate([np.zeros(H,np.float32),x,np.zeros(N+H-(L%H),np.float32)])
    T=(len(y)-N)//H+1; fr=np.lib.stride_tricks.sliding_window_view(y,N)[::H][:T]
    X=np.fft.rfft(fr*WIN,axis=1)/N
    a=.99
    e=10*np.log10((np.abs(X)**2)@FB+1e-10); st=np.linspace(-60,-90,32); fe=np.empty_like(e)
    for t in range(T): st=e[t]*(1-a)+st*a; fe[t]=(e[t]-st)/40
    st=np.linspace(.001,.0001,96); fs=np.empty((T,96),complex); A=np.abs(X[:,:96])
    for t in range(T): st=A[t]*(1-a)+st*a; fs[t]=X[t,:96]/np.sqrt(st)
    if shift:
        fe=np.concatenate([fe[shift:],np.zeros((shift,32))]); fs=np.concatenate([fs[shift:],np.zeros((shift,96))])
    m,c=S.run(None,{"feat_erb":fe[None,None].astype(np.float32),"feat_spec":np.stack([fs.real,fs.imag])[None].astype(np.float32)})
    m=m[0,0]; c=c[0]; c=c[...,0]+1j*c[...,1]      # (5,T,96)
    Y=X*(m@IFB)
    Xp=np.concatenate([np.zeros((2,96)),X[:,:96],np.zeros((2,96))]); Y[:,:96]=sum(c[i]*Xp[i:i+T] for i in range(5))
    if atten_db is not None: lim=10**(-atten_db/20); Y=X*lim+Y*(1-lim)
    o=np.fft.irfft(Y*N,n=N,axis=1)*WIN; out=np.zeros(len(y)); 
    for t in range(T): out[t*H:t*H+N]+=o[t]
    return out[H:H+L].astype(np.float32)
if __name__=="__main__":
    import soundfile as sf
    x,sr=sf.read(__import__("os").environ.get("REEL_DIR",".")+"/work/a48k.wav",dtype="float32"); x=x.mean(1)[:sr*12]
    def sisdr(r,e): r=r-r.mean();e=e-e.mean(); s=(e@r)/(r@r)*r; return 10*np.log10((s@s)/((e-s)@(e-s)))
    rng=np.random.default_rng(0); nz=rng.standard_normal(len(x)); nz=np.convolve(nz,np.ones(40)/40,"same"); nz*=np.sqrt((x@x)/(nz@nz))*10**(-5/20)
    print("identity test",sisdr(x,x+1e-9)); print("noisy",round(sisdr(x,x+nz),2))
    for s in (0,2): print("shift",s,"SI-SDR",round(sisdr(x,enhance((x+nz).astype(np.float32),s)),2))
    import time; t=time.time(); e=enhance(x,0); print("clean-in SI-SDR",round(sisdr(x,e),2),"time",round(time.time()-t,2))
