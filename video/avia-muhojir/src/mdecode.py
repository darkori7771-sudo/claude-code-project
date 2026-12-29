import torch, sys, soundfile as sf, os
from diffusers import AutoencoderOobleck
S='/work/avia'; torch.set_num_threads(int(os.environ.get('NT','4')))
v=AutoencoderOobleck.from_pretrained(S+'/models/ace/xlturbo/vae',torch_dtype=torch.float32).eval()
for f in sys.argv[1:]:
    x=torch.load(f,map_location='cpu').float(); 
    if x.shape[1]!=64: x=x.transpose(1,2)
    T=x.shape[-1]; ch=256; ov=32; out=None; hop=1920
    with torch.inference_mode():
        for a in range(0,T,ch-2*ov):
            s=max(0,a-ov) if a else 0; e=min(T,s+ch); y=v.decode(x[...,s:e]).sample[0]
            if out is None: out=torch.zeros(y.shape[0],T*hop); hop=y.shape[-1]//(e-s)
            l=0 if s==0 else ov*hop; r=y.shape[-1] if e==T else y.shape[-1]-ov*hop; out[:,s*hop+l:s*hop+r]=y[:,l:r]
            if e==T: break
    p=out.abs().max(); out=out/max(1.,p); sf.write(f.replace('.pt','.wav'),out.T.numpy(),48000,subtype='PCM_24'); print(f,out.shape,'peak',float(p))
