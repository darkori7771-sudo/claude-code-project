import torch, soundfile as sf, librosa, numpy as np, sys, json
torch.set_num_threads(2); torch.set_grad_enabled(False)
from audiobox_aesthetics.model.aes import AesMultiOutput
import inspect
m=AesMultiOutput.from_pretrained("models/aes").eval(); cfg=json.load(open("models/aes/config.json")); T=cfg.get("target_transform") or m.target_transform
def score(x,sr):
    y=librosa.resample(x,orig_sr=sr,target_sr=16000) if sr!=16000 else x; n=16000*10; seg=[y[a:a+n] for a in range(0,max(1,len(y)-n//2),n)]; seg=[np.pad(s,(0,n-len(s))) for s in seg]; w=torch.tensor(np.stack(seg),dtype=torch.float32)[:,None]; mk=torch.ones_like(w,dtype=torch.bool)
    o=m({"wav":w,"mask":mk}); r={}
    for k,v in o.items(): t=T[k]; r[k[:12]]=round(float((v.squeeze(-1)*t["std"]+t["mean"]).mean()),2)
    return r
if __name__=="__main__":
    for f in sys.argv[1:]: x,sr=sf.read(f,dtype="float32"); x=x if x.ndim==1 else x.mean(1); print(f.split("/")[-1],score(x[:sr*30],sr),flush=True)
