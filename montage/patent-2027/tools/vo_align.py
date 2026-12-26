# word times of the generated voice-over (MMS CTC forced alignment); usage: vo_align.py take.wav
import torch, numpy as np, soundfile as sf, json, sys, librosa
from transformers import Wav2Vec2ForCTC, AutoProcessor
from align import ctc_align, vocab, blank
torch.set_num_threads(3)
W="дар мактуби худ фаҳмондааст, ки дар ҳолати зикршуда барои моҳҳои пешакӣ супоридашуда аз сабаби тағйир ёфтани коэффитсиенти дефлятор доплата лозим набуд.".split()
W2="барои соли 2027 шартҳои навро аниқ кунед.".split()
def run(f,W=W):
    x,sr=sf.read(f,dtype="float32"); x=librosa.resample(x,orig_sr=sr,target_sr=16000); d="models/mms"; p=AutoProcessor.from_pretrained(d,target_lang="tgk"); m=Wav2Vec2ForCTC.from_pretrained(d,target_lang="tgk",ignore_mismatched_sizes=True).eval()
    with torch.no_grad(): lp=torch.log_softmax(m(p(x,sampling_rate=16000,return_tensors="pt").input_values).logits[0],-1).numpy()
    seq=[];own=[]
    for i,w in enumerate(W):
        if i: seq.append(vocab["|"]); own.append(-1)
        for c in w.lower().strip(",."):
            if c in vocab: seq.append(vocab[c]); own.append(i)
            else: print("no vocab",c)
    sp,sc=ctc_align(lp,seq); k=len(x)/16000/lp.shape[0]; out=[]
    for i,w in enumerate(W): fr=[sp[j] for j in range(len(seq)) if own[j]==i]; out.append(dict(w=w,s=round(fr[0][0]*k,3),e=round((fr[-1][1]+1)*k,3)))
    print("score %.3f"%sc," ".join(f"{o['s']:.2f}-{o['e']:.2f}:{o['w']}" for o in out)); return out
if __name__=="__main__":
    for f in sys.argv[1:]: json.dump(run(f,W2 if "/d_" in f or "VO2" in f or "/e_" in f else W),open(f.replace(".wav",".json"),"w"),ensure_ascii=False)
