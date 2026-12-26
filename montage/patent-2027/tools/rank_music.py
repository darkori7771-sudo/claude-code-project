import torch, numpy as np, soundfile as sf, json, glob, os, sys, librosa, time
from transformers import ClapModel, ClapProcessor
torch.set_grad_enabled(False); torch.set_num_threads(int(os.environ.get("TH","3")))
m=ClapModel.from_pretrained("models/clap2").eval(); P=ClapProcessor.from_pretrained("models/clap2")
POS=["premium corporate hip hop instrumental beat, confident and modern, deep bass, crisp drums, piano","modern documentary background music with a steady beat, soft piano and deep bass","minimal cinematic trap beat, luxury, clean professional production","uplifting commercial background music for a business video, positive groove","professional studio quality instrumental beat"]
NEG=["amateur low quality lo-fi noisy recording","solo acoustic guitar folk song","aggressive heavy metal or hard rock","ambient drone without drums","orchestral classical music","childish toy video game chiptune","singing voice"]
def T(q): o=m.get_text_features(**P(text=q,return_tensors="pt",padding=True)); o=getattr(o,"pooler_output",o); return torch.nn.functional.normalize(o,dim=-1)
tp,tn=T(POS),T(NEG)
def A(xs): o=m.get_audio_features(**P(audio=xs,sampling_rate=48000,return_tensors="pt")); o=getattr(o,"pooler_output",o); return torch.nn.functional.normalize(o,dim=-1)
if __name__=="__main__":
    info={r[0]:r for r in json.load(open("../work/music/scan.json")) if r[1]!="ERR"}; R=[]; t=time.time()
    F=[i for i,r in info.items() if r[4]>=62]; a_,b_=int(sys.argv[1]),int(sys.argv[2]); F=F[a_::b_]; print(len(F),"tracks longer than a minute")
    for k in range(0,len(F),8):
        X=[];own=[]
        for i in F[k:k+8]:
            x,sr=sf.read(f"../work/music/scan/{i}.flac",dtype="float32")
            for a in (6,20):
                q=x[a*sr:(a+10)*sr]
                if len(q)>5*sr and np.abs(q).max()>1e-3: X.append(q); own.append(i)
        e=A(X); s=(e@tp.T).numpy(); n=(e@tn.T).numpy()
        for i in F[k:k+8]:
            j=[q for q,o in enumerate(own) if o==i]
            if j: R.append((round(float(s[j].mean()-.7*n[j].mean()),3),i,[round(float(v),2) for v in s[j].mean(0)],[round(float(v),2) for v in n[j].mean(0)]))
    R.sort(reverse=True); json.dump(R,open(f"../work/music/rank{a_}.json","w")); print(round(time.time()-t),"s")
    for r in R[:0]: print(r[0],r[1],"dur",info[r[1]][4],r[2],"|",info[r[1]][5][:110])
